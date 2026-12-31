#!/usr/bin/env python3
"""worktree_remove.py: remove a linked git worktree without following a link inside it.

    python worktree_remove.py <worktree>            dry run: list its links, change nothing
    python worktree_remove.py <worktree> --apply    unlink every link, check, then `git worktree remove`

A junction or symlink is a common way to share an install (`node_modules`) between worktrees, and a
link can just as well point at another worktree or a main clone. A recursive delete that follows one
empties the folder behind it for every tree. That
has emptied a shared install and removed a worktree's `.git` file. So this script:

1. refuses the main worktree, a folder that is not a worktree root, a tree with uncommitted changes
   (the links themselves aside) and a tree with a link that git tracks, before it touches anything;
2. finds every link (any reparse point on Windows, a symlink elsewhere) without walking into one, and
   names a link whose target is a git checkout: that shape can delete another tree's `.git` file;
3. with --apply, unlinks each one with a call that cannot recurse (`os.rmdir` on a junction or a
   directory link, `os.unlink` on a file link), searches again, and refuses the removal while any
   link is left;
4. runs `git worktree remove` (never --force) from the common git dir, and checks that every link's
   target still resolves.

Exit 0 done (or dry run), 2 refused, 1 git failed. Stdlib only; no window opens.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
REPARSE = 0x400  # FILE_ATTRIBUTE_REPARSE_POINT


def git(cwd: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)


def is_link(entry: os.DirEntry) -> bool:
    if entry.is_symlink():
        return True
    try:
        return bool(getattr(entry.stat(follow_symlinks=False), "st_file_attributes", 0) & REPARSE)
    except OSError:
        return False


def find_links(root: str) -> list[str]:
    """Every link under root, never walking into one."""
    found, stack = [], [root]
    while stack:
        here = stack.pop()
        try:
            entries = list(os.scandir(here))
        except OSError:
            continue
        for e in entries:
            if is_link(e):
                found.append(e.path)
            elif e.is_dir(follow_symlinks=False):
                stack.append(e.path)
    return sorted(found)


def unlink(path: str) -> bool:
    """Remove the link itself. True when it is gone. Neither call can recurse into the target."""
    try:
        try:
            os.rmdir(path)  # a junction or a directory link: removes the link, not the folder behind it
        except (NotADirectoryError, OSError):
            os.unlink(path)  # a file link
    except OSError:
        pass
    return not os.path.lexists(path)


def target_of(path: str) -> str:
    try:
        t = os.readlink(path)
    except OSError:
        return "?"
    return t[4:] if t.startswith("\\\\?\\") else t


def is_checkout(target: str) -> bool:
    return target != "?" and os.path.lexists(os.path.join(target, ".git"))


def norm(p: str) -> str:
    return os.path.normcase(os.path.normpath(os.path.abspath(p)))


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="worktree_remove.py", description=(__doc__ or "").split("\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="example:\n  python worktree_remove.py ../shop-u2            (lists links, changes nothing)\n"
                                        "  python worktree_remove.py ../shop-u2 --apply    (removes it)")
    ap.add_argument("worktree")
    ap.add_argument("--apply", action="store_true", help="unlink and remove; without it, list only")
    a = ap.parse_args(argv)
    wt = os.path.abspath(a.worktree)
    if not os.path.isdir(wt):
        print(f"worktree_remove: {wt} is not a folder", file=sys.stderr)
        return 2
    r = git(wt, "rev-parse", "--path-format=absolute", "--git-dir", "--git-common-dir", "--show-toplevel")
    lines = r.stdout.splitlines()
    if r.returncode != 0 or len(lines) < 3 or norm(lines[2]) != norm(wt):
        print(f"worktree_remove: refused: {wt} is not the root of a git worktree", file=sys.stderr)
        return 2
    gitdir, common = lines[0], lines[1]
    if norm(gitdir) == norm(common):
        print(f"worktree_remove: refused: {wt} is the main worktree (the clone itself); only a linked "
              "worktree is removed", file=sys.stderr)
        return 2
    links = find_links(wt)
    rel = {os.path.relpath(p, wt).replace(os.sep, "/").rstrip("/") for p in links}
    st = git(wt, "status", "--porcelain")
    dirty = [ln for ln in st.stdout.splitlines() if ln[3:].strip('"').rstrip("/") not in rel]
    if st.returncode != 0 or dirty:
        shown = "; ".join(ln[3:] for ln in dirty[:4]) or st.stderr.strip()
        print(f"worktree_remove: refused: {wt} has uncommitted changes ({shown}); commit or keep it",
              file=sys.stderr)
        return 2
    # Unlinking a tracked link would make the tree dirty, and git would then refuse a half-changed tree.
    ls = git(wt, "ls-files", "-z")
    tracked = sorted(rel & set(ls.stdout.split("\0")))
    if ls.returncode != 0 or tracked:
        print("worktree_remove: refused: git tracks these links, so nothing was changed: "
              + ("; ".join(tracked) or ls.stderr.strip()), file=sys.stderr)
        return 2
    for p in links:
        t = target_of(p)
        warn = "  <- points at a git checkout: a delete that follows it removes that tree's .git" \
            if is_checkout(t) else ""
        print(f"link: {os.path.relpath(p, wt)} -> {t}{warn}")
    if not a.apply:
        print(f"worktree_remove: dry run: {len(links)} link(s) to unlink, then `git worktree remove {wt}`; "
              "add --apply to do it")
        return 0
    targets = [target_of(p) for p in links]
    stuck = [p for p in links if not unlink(p)]
    stuck += [p for p in find_links(wt) if p not in stuck]
    if stuck:
        print("worktree_remove: refused: these links did not unlink, so the worktree stays: "
              + "; ".join(stuck), file=sys.stderr)
        return 2
    rm = git(common, "worktree", "remove", wt)
    if rm.returncode != 0:
        print(f"worktree_remove: git worktree remove failed: {rm.stderr.strip()}", file=sys.stderr)
        return 1
    gone = [t for t in targets if t != "?" and not os.path.isdir(t)]
    for t in gone:
        print(f"worktree_remove: WARNING: a link target no longer resolves: {t}", file=sys.stderr)
    print(f"worktree_remove: removed {wt}; {len(links)} link(s) unlinked first"
          + ("; every link target still resolves" if links and not gone else ""))
    return 1 if gone else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
