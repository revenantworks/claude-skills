"""vaultscribe living-source snapshot and drift check. Python 3 stdlib only; no network.

A living source is a document that keeps changing after it is filed (a repo's README, a team
handbook page kept in a clone). The vault never cites the live file: it cites a dated copy under
raw/snapshots/<date>/. This script makes those copies and tells when they have gone stale.

Usage
  python vault_snapshot.py --root SOURCES_ROOT [--vault VAULT] [--list FILE] [--ref REF] [--date YYYY-MM-DD] [--dry-run]
  python vault_snapshot.py --check --root SOURCES_ROOT [--vault VAULT] [--list FILE] [--ref REF] [--expect a,b]

The list (default VAULT/tools/snapshot-sources.txt) holds one `<group>:<path>` per line, `#` for a
comment. <group> is a folder under SOURCES_ROOT (a repo clone such as `team/handbook`); <path> is
relative to it. A line that is absolute, or climbs out with `..` or a link, is refused, never copied.

`--ref origin/main` reads every group that is a git clone at that commit, not from its working files,
and prints `from: <group> <ref> at <commit>`; a group that is no clone is read from its folder, and its
line says so. It does not fetch: run `git fetch` in each clone first. A clone without that ref is a
usage error, and nothing is copied. Without the option every group is read from its folder.

Copy: writes VAULT/raw/snapshots/<date>/<group>/<path> for every listed file, byte for byte. It
never overwrites: a second run on the same date adds only the listed files that folder lacks (none:
refused), and older snapshots stay as they are.
Check (`--check`) writes nothing. It compares the newest snapshot with the originals and prints
  CHANGED: <line>           the original differs from its snapshot (line endings set aside)
  NOT-IN-SNAPSHOT: <line>   a listed source the newest snapshot lacks
  GONE: <line>              a listed source no longer exists under SOURCES_ROOT (or at the ref)
  NEW-REPO: <group>         a group named in --expect that no list line covers
Exit codes: copy 0 done, 1 refused (nothing to add to the date folder), 2 usage error (an unsafe list line
or a bad ref included); check 0 fresh, 1 stale, 2 usage error, 3 NOT-RUN (no snapshot yet: nothing to compare).
Reference: references/refresh.md.
"""
import argparse
import datetime
import os
import pathlib
import subprocess
import sys

SNAPSHOT_DIR = ("raw", "snapshots")
GIT_PLACES = ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY", "GIT_NAMESPACE", "GIT_INDEX_FILE")


class UsageError(Exception):
    pass


def entries(list_file):
    """Yield (line, group, relpath) for every list line; raise UsageError on an unsafe one."""
    if not list_file.is_file():
        raise UsageError(f"no source list at {list_file.as_posix()}")
    try:
        text = list_file.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as e:
        raise UsageError(f"{list_file.name} is not UTF-8 text; save it as UTF-8") from e
    for n, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        group, sep, rel = line.partition(":")
        parts = (group + "/" + rel).replace("\\", "/").split("/")
        if (not sep or not group or not rel or group.startswith(("/", "\\")) or rel.startswith(("/", "\\"))
                or ".." in parts or ":" in rel or (len(group) > 1 and group[1] == ":")):
            raise UsageError(f"list line {n} is not a safe <group>:<relative path> line: {line!r}")
        yield line, group.strip("/"), rel.strip("/")


def git(folder, *args, feed=b""):
    """(exit code, output) of git in one clone: never the repo around it, never the network."""
    folder = folder.resolve()
    env = {k: v for k, v in os.environ.items() if k.upper() not in GIT_PLACES}
    env.update(GIT_CEILING_DIRECTORIES=str(folder.parent), GIT_NO_LAZY_FETCH="1")
    no_window = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}
    try:
        done = subprocess.run(["git", *args], cwd=folder, env=env, input=feed, capture_output=True, **no_window)
    except OSError as e:
        raise UsageError(f"--ref needs git, which did not start in {folder.name}: {e.strerror or e}") from e
    return done.returncode, done.stdout


def commits(root, groups, ref):
    """{group: commit}, None for a group that is no clone; {} without a ref. Raise on a ref a clone lacks."""
    found = {}
    for group in dict.fromkeys(groups) if ref is not None else ():
        found[group] = None
        if (root / group / ".git").exists():
            code, out = git(root / group, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
            if code or not out.strip():
                raise UsageError(f"{group} has no commit {ref!r}; fetch it, or name a ref every clone has")
            found[group] = out.decode().strip()
    return found


def origins(found, ref):
    return [f"from: {group} " + (f"{ref} at {commit[:12]}" if commit else "its folder (no git clone)")
            for group, commit in found.items()]


def original(root, group, rel, found):
    """The bytes of a listed source, or None when there is no such file."""
    if not found.get(group):
        src = root / group / rel
        if not src.is_file():
            return None
        if not src.resolve().is_relative_to((root / group).resolve()):
            raise UsageError(f"{group}:{rel} is a link that leads out of {group}; nothing outside it is read")
        return src.read_bytes()
    path = pathlib.PurePosixPath(rel.replace("\\", "/"))
    code, out = git(root / group, "cat-file", "--batch", "--follow-symlinks", feed=f"{found[group]}:{path}\n".encode())
    if code:
        raise UsageError(f"git could not read {group}:{path} at {found[group][:12]}")
    head, _, body = out.partition(b"\n")
    if head.endswith(b" missing"):  # no such path, or a partial clone that has not fetched the file
        code, row = git(root / group, "--literal-pathspecs", "ls-tree", found[group], "--", str(path))
        if code or row.strip():
            raise UsageError(f"{group}:{path} at {found[group][:12]} is not in this partial clone; "
                             "read it there once with git show, or clone in full")
    kind, size = [b"", *head.split(b" ")][-2:]
    return body[:int(size)] if kind == b"blob" and size.isdigit() else None


def same(a, b):
    """Equal text once line endings are set aside (git may check either side out with CRLF)."""
    return a.replace(b"\r\n", b"\n") == b.replace(b"\r\n", b"\n")


def snapshots(vault):
    base = vault.joinpath(*SNAPSHOT_DIR)
    return sorted(p for p in base.glob("????-??-??") if p.is_dir()) if base.is_dir() else []


def check(vault, root, list_file, expect, ref=None):
    dates = snapshots(vault)
    if not dates:
        return ["NOT-RUN: no snapshot yet under raw/snapshots/ (run a copy first)"], 3
    newest = dates[-1]
    stale, listed = [], set()
    rows = list(entries(list_file))
    found = commits(root, [group for _, group, _ in rows], ref)
    for line, group, rel in rows:
        listed.add(group)
        src, snap = original(root, group, rel, found), newest / group / rel
        if src is None:
            stale.append(f"GONE: {line}")
        elif not snap.is_file():
            stale.append(f"NOT-IN-SNAPSHOT: {line}")
        elif not same(src, snap.read_bytes()):
            stale.append(f"CHANGED: {line}")
    stale += [f"NEW-REPO: {g}" for g in sorted(set(expect) - listed)]
    return origins(found, ref) + stale + [f"snapshot {newest.name}: {len(stale)} stale"], (1 if stale else 0)


def copy(vault, root, list_file, day, dry_run, ref=None):
    out = vault.joinpath(*SNAPSHOT_DIR, day)
    rel_out = out.relative_to(vault).as_posix()
    todo, missing, kept = [], [], 0
    rows = list(entries(list_file))
    found = commits(root, [group for _, group, _ in rows], ref)
    for line, group, rel in rows:
        src, dst = original(root, group, rel, found), out / group / rel
        if src is None:
            missing.append(line)
            continue
        if dst.exists():
            kept += 1
            continue
        todo.append((dst, src))
    for dst, src in () if dry_run else todo:  # only now, so a refused line above leaves nothing behind
        dst.parent.mkdir(parents=True, exist_ok=True)
        with dst.open("xb") as new:  # x: a copy that appeared meanwhile is never overwritten
            new.write(src)
    copied = [dst.relative_to(vault).as_posix() for dst, _ in todo]
    if out.exists() and not copied:
        return origins(found, ref) + [f"missing: {m}" for m in missing] + [
            f"refused: nothing to add to {rel_out}; snapshots are never overwritten"], 1
    lines = origins(found, ref) + [f"copied: {p}" for p in copied] + [f"missing: {m}" for m in missing]
    tail = (f", {kept} kept" if kept else "") + (" (dry run)" if dry_run else "")
    lines.append(f"{len(copied)} copied, {len(missing)} missing{tail}")
    return lines, 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Snapshot living sources into a vault, or check them for drift.",
                                 epilog="Example: python tools/vault_snapshot.py --check --root ~/clones")
    ap.add_argument("--root", required=True, help="the folder that holds every <group> named in the list")
    ap.add_argument("--vault", default=".", help="the vault root (default: the current folder)")
    ap.add_argument("--list", help="the source list (default: VAULT/tools/snapshot-sources.txt)")
    ap.add_argument("--date", help="YYYY-MM-DD for the new snapshot folder (default: today)")
    ap.add_argument("--ref", help="read each group that is a git clone at this commit, for example origin/main")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--expect", default="", help="comma-separated groups the list must cover")
    a = ap.parse_args(argv)
    # `~` is expanded here: PowerShell passes it to a program unexpanded.
    vault, root = pathlib.Path(a.vault).expanduser(), pathlib.Path(a.root).expanduser()
    list_file = pathlib.Path(a.list).expanduser() if a.list else vault / "tools" / "snapshot-sources.txt"
    try:
        if not root.is_dir():
            raise UsageError(f"--root {root.as_posix()} is not a folder")
        if not (vault / "raw").is_dir():
            raise UsageError(f"{vault.as_posix()} has no raw/ folder; pass the vault root")
        if a.check:
            expect = [g.strip() for g in a.expect.split(",") if g.strip()]
            lines, code = check(vault, root, list_file, expect, a.ref)
        else:
            day = (datetime.date.fromisoformat(a.date) if a.date else datetime.date.today()).isoformat()
            lines, code = copy(vault, root, list_file, day, a.dry_run, a.ref)
    except UsageError as e:
        print(f"usage error: {e}")
        return 2
    except OSError as e:
        print(f"usage error: cannot read or write {e.filename}: {e.strerror or e}")
        return 2
    except ValueError:
        print(f"usage error: --date {a.date!r} is not YYYY-MM-DD")
        return 2
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
