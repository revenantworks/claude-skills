#!/usr/bin/env python3
"""gatewarden footprint: where Claude Code reached, from existing transcripts, against what was granted.

Run, never read into context. Stdlib only. Read-only.

    footprint.py --json OUT [--since 30] [--depth 3] [--claude-home DIR] [--temp DIR]
                 [--claude-json FILE]

Reads `<claude-home>/projects/**/*.jsonl` (transcripts, subagents included), the user and
project settings files (`permissions.additionalDirectories`, path-scoped allow rules), the
project keys of `~/.claude.json`, and the Claude temp folder. Prints path ROOTS and counts
only: never file contents, never a command line (path-shaped tokens are lifted out of
shell commands; everything else in the command is discarded), and every path is redacted
(home -> ~). Transcript text is data: nothing in it is acted on.
Exit codes: 0 ok, 2 input error (no transcripts folder).
"""
from __future__ import annotations

import argparse
import calendar
import json
import ntpath
import os
import re
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from perm_common import claude_home, parse_rule, rule_matches  # noqa: E402
from warden_fs import header, human, looks_secret, norm, redact, write_json  # noqa: E402

WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
READ_TOOLS = {"Read", "Glob", "Grep", "LS", "NotebookRead"}
SHELL_TOOLS = {"Bash", "PowerShell"}
PATH_KEYS = ("file_path", "path", "notebook_path")
GRANT_TOOLS = {"Read", "Edit"}  # a path in an allow rule for any other file tool is never matched
SPLIT_RE = re.compile(r"""[\s"'`=;|&()<>,]+""")
PATHISH_RE = re.compile(r"^(?:[A-Za-z]:[\\/]|/[A-Za-z]/|~[\\/]|/(?:home|Users|tmp|var|etc|opt|mnt|srv|root|private)/)")
CASE_FOLD = os.name == "nt"


def key(p: str) -> str:
    return p.casefold() if CASE_FOLD else p


def under(path: str, root: str) -> bool:
    p, r = key(path), key(root.rstrip("/"))
    return p == r or p.startswith(r + "/")


def absolute(p: str, cwd: str | None) -> str | None:
    p = os.path.expanduser(p.strip())
    if not p:
        return None
    n = norm(p)
    if re.match(r"^[a-z]:/", n) or n.startswith("/"):
        return n
    if cwd:
        return norm(os.path.join(cwd, p))
    return None


def shell_paths(command: str) -> list[str]:
    out = []
    for tok in SPLIT_RE.split(command or ""):
        tok = tok.strip().rstrip(".:")
        if not tok or "://" in tok or not PATHISH_RE.match(tok) or looks_secret(tok):
            continue
        out.append(tok)
    return out


def tool_uses(obj):
    """Yield (name, input) for every tool_use block anywhere in one transcript record."""
    stack = [obj]
    while stack:
        o = stack.pop()
        if isinstance(o, dict):
            if o.get("type") == "tool_use" and isinstance(o.get("input"), dict):
                yield str(o.get("name", "")), o["input"]
            stack.extend(o.values())
        elif isinstance(o, list):
            stack.extend(o)


def root_of(path: str, depth: int) -> str:
    home = norm(os.path.expanduser("~")).rstrip("/")
    if home and under(path, home):  # counted from home: `~/.ssh` and `~/.claude` are two rows, not one `~`
        return "/".join([path[:len(home)], *[s for s in path[len(home):].split("/") if s][:depth]])
    parts = [s for s in path.split("/") if s]
    lead = "/" if path.startswith("/") else ""
    return lead + "/".join(parts[:depth]) if parts else path


def parse_ts(rec: dict) -> float | None:
    ts = rec.get("timestamp")
    if not isinstance(ts, str):
        return None
    try:
        return float(calendar.timegm(time.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S")))
    except ValueError:
        return None


UNREADABLE = [0]  # transcripts whose stat/open failed (e.g. past the Windows path limit); reset in main()


def _mtime(f: Path):
    """mtime, or None when the file cannot be stat'ed (counted, never fatal; first live run 2026-10-02)."""
    try:
        return f.stat().st_mtime
    except OSError:
        UNREADABLE[0] += 1
        return None


def read_transcripts(projects: Path, since_epoch: float):
    """Return (reached events, cwds per project dir, sessions seen, skipped lines, cwd set)."""
    events = []           # (abs path, kind, session, project folder)
    cwds_by_proj = defaultdict(set)
    sessions = set()
    skipped = 0
    for f in sorted(projects.rglob("*.jsonl")):
        if "tool-results" in f.parts:
            continue
        proj = f.relative_to(projects).parts[0]
        session = f.stem
        mt = _mtime(f)
        if mt is None:
            continue
        try:
            fh = f.open(encoding="utf-8", errors="replace")
        except OSError:
            UNREADABLE[0] += 1
            continue
        old_file = mt < since_epoch
        with fh:
            for line in fh:
                try:
                    rec = json.loads(line)
                except ValueError:
                    skipped += 1
                    continue
                if not isinstance(rec, dict):
                    continue
                cwd = rec.get("cwd") if isinstance(rec.get("cwd"), str) else None
                if cwd:
                    cwds_by_proj[proj].add(norm(cwd))
                if old_file:
                    continue
                ts = parse_ts(rec)
                if ts is not None and ts < since_epoch:
                    continue
                for name, inp in tool_uses(rec):
                    if name in SHELL_TOOLS:
                        for tok in shell_paths(str(inp.get("command", ""))):
                            ap = absolute(tok, cwd)
                            if ap:
                                events.append((ap, "shell", session, proj))
                        sessions.add(session)
                        continue
                    kind = "write" if name in WRITE_TOOLS else "read" if name in READ_TOOLS else "other"
                    for k in PATH_KEYS:
                        v = inp.get(k)
                        if isinstance(v, str) and v:
                            ap = absolute(v, cwd)
                            if ap:
                                events.append((ap, kind, session, proj))
                                sessions.add(session)
    return events, cwds_by_proj, sessions, skipped


def rule_root(spec: str, project: str | None, source: str | None = None) -> str | None:
    """A path-scoped permission rule's literal prefix, before its first glob character.
    source: the folder a `/path` rule starts from, when it is not the project (the user file)."""
    s = spec.strip()
    if s.startswith("//"):
        p = s[1:]
    elif s.startswith("~/"):
        p = os.path.expanduser(s)
    elif s.startswith("/"):
        if not (source or project):
            return None
        p = (source or project).rstrip("/") + s
    else:
        if not project:
            return None
        p = os.path.join(project, s[2:] if s.startswith("./") else s)
    p = norm(p)
    cut = re.split(r"[*?\[{]", p, maxsplit=1)[0].rstrip("/")
    return cut or None


def granted_roots(claude_home: Path, cwds: set[str], temp: Path):
    """The grants of one project's sessions, from their cwds, the settings files and the scratchpad tree:
    [(root, kind, source, rule, settings file, project)], the last three None for a folder grant."""
    out = []
    for c in sorted(cwds):
        out.append((c, "working-directory", "session cwd", None, None, None))
    # A settings.local.json beside the user file is read only when the home folder is the project;
    # the loop below finds it then.
    files = [(claude_home / "settings.json", None, "user settings")]
    for c in sorted(cwds):
        if os.path.isdir(c):
            for name in ("settings.json", "settings.local.json"):
                files.append((Path(c) / ".claude" / name, c, f"project {name}"))
    for path, proj, label in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        perms = data.get("permissions", {}) if isinstance(data, dict) else {}
        for d in perms.get("additionalDirectories", []) or []:
            ap = absolute(str(d), proj)
            if ap:
                out.append((ap, "additionalDirectories", label, None, None, None))
        for rule in perms.get("allow", []) or []:
            tool, spec = parse_rule(str(rule))
            if tool in GRANT_TOOLS and spec:
                r = rule_root(spec, proj, None if proj else str(claude_home))
                if r:
                    out.append((r, f"allow {tool}", label, str(rule), str(path), proj))
    out.append((norm(str(temp)), "scratchpad", "Claude temp folder", None, None, None))
    return out


def covers(grant: tuple, path: str, kind: str) -> bool:
    """Does this grant allow this event? A folder grant covers all below it. A rule covers what its whole
    pattern matches, for its own tool: a Read allow never covers a write. A shell line may have done either."""
    root, _, _, rule, source, proj = grant
    if rule is None or parse_rule(rule)[1].strip() == "*":
        base = under(path, root)
        return base if rule is None else base and (kind in ("shell", "other")
                                                  or parse_rule(rule)[0] == ("Edit" if kind == "write" else "Read"))
    tools = {"read": ("Read",), "write": ("Edit",)}.get(kind, ("Read", "Edit"))
    return any(rule_matches(rule, "allow", t, path, source, proj) for t in tools)


def dir_size(p: Path) -> int:
    return size_and_newest(p)[0]


def size_and_newest(p: Path) -> tuple[int, float]:
    """Bytes in a folder and the newest date in it. What cannot be read counts as new, so an age
    built on it can only protect a folder."""
    total, newest, now = 0, 0.0, time.time()

    def unread(_err):
        nonlocal newest
        newest = now
    for dp, dns, fns in os.walk(p, followlinks=False, onerror=unread):
        for full in [dp] + [os.path.join(dp, fn) for fn in fns]:
            try:
                st = os.lstat(full)
            except OSError:
                newest = now
                continue
            newest = max(newest, st.st_mtime)
            total += st.st_size if full != dp else 0
    return total, newest or now


YOUNG_DAYS = 7
SESSION_RE = re.compile(r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}", re.I)
OWNER_UNKNOWN = "none: owner unknown"


def scratch_rows(projects: Path, temp: Path, now: float) -> list:
    """Session scratch folders in the Claude temp folder. Two layouts name the session:
    `<project>/<session id>` and `<16 hex digits>/<session id>`. The third, `s/<number>`, does not:
    one row with its size, and no proposal. A session with a transcript in any project owns its folder."""
    if not temp.is_dir():
        return []
    live = {f.stem.casefold() for f in projects.glob("*/*.jsonl")}
    out = []
    for group in sorted(temp.iterdir()):
        if not group.is_dir():
            continue
        folders = [d for d in sorted(group.iterdir()) if d.is_dir()]
        if group.name == "s":
            if folders:
                size, newest = size_and_newest(group)
                out.append({"kind": "scratchpad", "path": redact(str(group)), "folders": len(folders),
                            "age_days": round((now - newest) / 86400), "bytes": size,
                            "proposal": OWNER_UNKNOWN})
            continue
        for sess in folders:
            if sess.name.casefold() in live:
                continue
            size, newest = size_and_newest(sess)
            age = (now - newest) / 86400
            proposal = "remove-folder"
            if not SESSION_RE.fullmatch(sess.name):
                proposal = OWNER_UNKNOWN
            elif age < YOUNG_DAYS:
                proposal = f"none: a file in it is younger than {YOUNG_DAYS} days"
            out.append({"kind": "scratchpad", "path": redact(str(sess)), "age_days": round(age),
                        "bytes": size, "proposal": proposal})
    return out


MOUNT_RE = re.compile(r"(/Volumes/[^/]+|/(?:run/)?media/[^/]+/[^/]+)")


def offline(p: str) -> bool:
    """True when the drive, share or mounted disk that holds a path is not connected."""
    drive = ntpath.splitdrive(p)[0]
    m = MOUNT_RE.match(p)
    base = drive + "/" if drive else m.group(1) if m else None
    return base is not None and not os.path.exists(base)


OFFLINE = {"kind": "offline-source", "proposal": "none: the drive is not connected"}


def proposed(rows: list) -> list:
    return [o for o in rows if not o["proposal"].startswith("none")]


def redact_slug(slug: str) -> str:
    from warden_fs import USERS
    s = slug
    for u in USERS:
        s = re.sub(re.escape(u), "<user>", s, flags=re.I)
    return s


def orphans(projects: Path, cwds_by_proj, temp: Path, claude_json: Path, now: float):
    out = []
    for proj, cwds in sorted(cwds_by_proj.items()):
        if cwds and not any(os.path.exists(c) for c in cwds):
            d = projects / proj
            age = (now - d.stat().st_mtime) / 86400 if d.exists() else 0
            row = {"kind": "project-transcripts", "path": redact(str(d)),
                   "source": [redact(c) for c in sorted(cwds)][:3], "age_days": round(age),
                   "bytes": dir_size(d), "proposal": "purge"}
            out.append({**row, **OFFLINE} if any(offline(c) for c in cwds) else row)
    try:
        cj = json.loads(claude_json.read_text(encoding="utf-8"))
        for p in sorted((cj.get("projects") or {}).keys()):
            if not os.path.exists(p):
                row = {"kind": "claude-json-entry", "path": redact(p), "proposal": "purge"}
                out.append({**row, **OFFLINE} if offline(p) else row)
    except (OSError, ValueError, AttributeError):
        pass
    out.extend(scratch_rows(projects, temp, now))
    seen = set()
    for cwds in cwds_by_proj.values():
        for c in cwds:
            wt = Path(c) / ".claude" / "worktrees"
            if key(str(wt)) in seen or not wt.is_dir():
                continue
            seen.add(key(str(wt)))
            for w in sorted(wt.iterdir()):
                gitf = w / ".git"
                gone = True
                if gitf.is_file():
                    m = re.match(r"gitdir:\s*(.+)", gitf.read_text(encoding="utf-8", errors="replace"))
                    gone = not (m and os.path.isdir(m.group(1).strip()))
                if gone:
                    out.append({"kind": "worktree", "path": redact(str(w)),
                                "age_days": round((now - w.stat().st_mtime) / 86400),
                                "proposal": "worktree-prune"})
    return out


def field_names(projects: Path, since_epoch: float) -> dict:
    """Owner Q37: record and tool-input field NAMES with counts. No path, value, project folder or
    session id reaches the output; a tool name is kept only when it is a plain identifier."""
    rec_fields: dict[str, int] = defaultdict(int)
    tool_fields: dict[str, set] = defaultdict(set)
    records = skipped = files = 0
    for f in sorted(projects.rglob("*.jsonl")):
        if "tool-results" in f.parts:
            continue
        mt = _mtime(f)
        if mt is None or mt < since_epoch:
            continue
        files += 1
        try:
            fh = f.open(encoding="utf-8", errors="replace")
        except OSError:
            UNREADABLE[0] += 1
            continue
        with fh:
            for line in fh:
                try:
                    rec = json.loads(line)
                except ValueError:
                    skipped += 1
                    continue
                if not isinstance(rec, dict):
                    continue
                ts = parse_ts(rec)
                if ts is not None and ts < since_epoch:
                    continue
                records += 1
                for k in rec:
                    rec_fields[str(k)] += 1
                for name, inp in tool_uses(rec):
                    if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}", name):
                        tool_fields[name].update(str(k) for k in inp)
    return {"files": files, "records": records, "skipped_lines": skipped,
            "record_fields": dict(sorted(rec_fields.items())),
            "tool_input_fields": {t: sorted(v) for t, v in sorted(tool_fields.items())}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                 epilog='example: python footprint.py --since 30 --json footprint.json')
    ap.add_argument("--json", dest="out", default="-")
    ap.add_argument("--since", type=float, default=30, help="days of transcripts to read")
    ap.add_argument("--depth", type=int, default=3, help="path segments in a reach root, counted from ~ inside the home folder")
    ap.add_argument("--claude-home", default=claude_home())
    ap.add_argument("--claude-json", default=os.path.expanduser(
        os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or "~", ".claude.json")))
    ap.add_argument("--temp", default=os.path.join(tempfile.gettempdir(), "claude"))
    ap.add_argument("--fields-only", action="store_true",
                    help="report transcript field names and counts only (the first live run, owner Q37)")
    a = ap.parse_args(argv)
    UNREADABLE[0] = 0
    home = Path(a.claude_home)
    projects = home / "projects"
    if not projects.is_dir():
        print("error: no transcripts folder (projects/) under the Claude home given", file=sys.stderr)
        return 2
    now = time.time()
    since = now - a.since * 86400
    if a.fields_only:
        out = header("fields")
        out.update({"mode": "fields", "window_days": a.since, **field_names(projects, since),
                    "unreadable_files": UNREADABLE[0],
                    "note": "field names and counts only; no path, value or project name is read into this report"})
        write_json(out, a.out)
        return 0
    events, cwds_by_proj, sessions, skipped = read_transcripts(projects, since)
    # Each project's sessions are held to that project's own grants, never to another project's.
    by_proj = {p: granted_roots(home, cwds_by_proj.get(p, set()), Path(a.temp))
               for p in {e[3] for e in events} | set(cwds_by_proj)}
    grants = sorted({g[:3] for gs in by_proj.values() for g in gs})

    rows = defaultdict(lambda: {"read": 0, "write": 0, "shell": 0, "other": 0, "sessions": set(),
                                "granted_by": set(), "not_granted": defaultdict(int)})
    hit_grants, seen = set(), {}
    for path, kind, sess, proj in events:
        r = rows[root_of(path, a.depth)]
        r[kind] += 1
        r["sessions"].add(sess)
        if (path, kind, proj) not in seen:
            seen[path, kind, proj] = {g[:2] for g in by_proj[proj] if covers(g, path, kind)}
        hits = seen[path, kind, proj]
        hit_grants |= hits
        r["granted_by"].update(k for _, k in hits)
        if not hits:
            r["not_granted"][kind] += 1
    reach = []
    for root, r in sorted(rows.items(), key=lambda kv: -(kv[1]["read"] + kv[1]["write"] + kv[1]["shell"] + kv[1]["other"])):
        reach.append({"root": redact(root), "read": r["read"], "write": r["write"], "shell": r["shell"],
                      "other": r["other"], "sessions": len(r["sessions"]),
                      "granted_by": sorted(r["granted_by"]) or ["none"], "not_granted": dict(r["not_granted"])})
    never = [{"root": redact(g), "kind": k, "source": s} for g, k, s in grants
             if k not in ("working-directory", "scratchpad") and (g, k) not in hit_grants]
    out = header("footprint")
    out.update({
        "claude_home": redact(str(home)),
        "window_days": a.since, "depth": a.depth, "sessions": len(sessions),
        "events": len(events), "skipped_lines": skipped, "unreadable_files": UNREADABLE[0],
        "reach": reach,
        "reached_not_granted": [r for r in reach if r["not_granted"]],
        "granted_never_reached": never,
        "grants": [{"root": redact(g), "kind": k, "source": s} for g, k, s in grants],
        "orphans": orphans(projects, cwds_by_proj, Path(a.temp), Path(a.claude_json), now),
        "note": "paths only; command text and file contents are never read into this report",
    })
    write_json(out, a.out)
    orph = proposed(out["orphans"])
    kept = len(out["orphans"]) - len(orph)
    if a.out and a.out != "-":
        print(f"user folder: {out['claude_home']}\n"
              f"{len(sessions)} sessions, {len(events)} path events in {a.since:g} days -> {len(reach)} roots; "
              f"{len(out['reached_not_granted'])} reached-not-granted, {len(never)} granted-never-reached, "
              f"{len(orph)} orphans ({human(sum(o.get('bytes', 0) for o in orph))})"
              + (f"; {kept} more listed with no proposal (owner unknown, too young or drive not connected)"
                 if kept else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
