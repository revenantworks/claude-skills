#!/usr/bin/env python3
"""identity_check.py: which name and email will git put on a commit here (stdlib only).

It prints rule names, commit ids and where a setting comes from. It never prints an email
address: every output string passes a redaction step, and a crash prints only the exception type.

  identity  [--repo DIR] [--range R] [--root DIR [--depth N]] [--allow-email REGEX]
            The git identity a folder will use and the config file that decides it;
            with --range, author, committer and every trailer on every commit in the range;
            with --root, the folder check for every repo under a root.

An address is fine when it is the host's no-reply form (<number>+<name>@users.noreply.<host>,
noreply@github.com); in a trailer any noreply@ address is fine. --allow-email adds one more
pattern and can be given twice.

Example: python identity_check.py identity --repo . --range origin/main..HEAD

Exit codes: 0 no findings, 1 findings, 3 bad input (folder, repo, range, pattern), 4 internal
error (type name only, never the message).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
TRAILER_RE = re.compile(r"^([A-Za-z][A-Za-z0-9-]*):[ \t]*(.+)$")
ALLOWED = (r"^(\d+[+-])?[A-Za-z0-9_.-]+@users\.noreply\.[A-Za-z0-9.-]+$", r"^noreply@github\.com$")
ALLOWED_TRAILER = (r"^(no-?reply|donotreply)@[A-Za-z0-9.-]+$",)
NO_WINDOW = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW: no console pops up


class InputError(Exception):
    """Bad input. The message is authored here and never carries a value."""


class Allowed:
    def __init__(self, extra: list[str]):
        try:
            self.author = [re.compile(p, re.I) for p in (*ALLOWED, *extra)]
        except re.error:
            raise InputError("--allow-email is not a valid pattern")
        self.trailer = self.author + [re.compile(p, re.I) for p in ALLOWED_TRAILER]

    def ok(self, addr: str, trailer: bool = False) -> bool:
        return any(p.search(addr) for p in (self.trailer if trailer else self.author))


def finding(rule: str, where: str, field: str, commit: str = "", severity: str = "error", **extra) -> dict:
    row = {"rule": rule, "severity": severity, "where": where, "field": field}
    if commit:
        row["commit"] = commit
    row.update(extra)
    return row


# ---------------------------------------------------------------- git

def git(repo: str, *args: str, check: bool = True) -> str:
    try:
        r = subprocess.run(["git", "-C", repo, *args], capture_output=True, creationflags=NO_WINDOW)
    except FileNotFoundError:
        raise InputError("git not found on PATH")
    if check and r.returncode != 0:
        raise InputError(f"git {args[0]} failed (exit {r.returncode})")  # stderr never echoed
    return r.stdout.decode("utf-8", errors="replace") if r.returncode == 0 else ""


def commits(repo: str, rng: str) -> list[dict]:
    """One row per commit. Only NUL separates: no name or message can hold it."""
    keys = ("sha", "an", "ae", "cn", "ce", "body")
    out = git(repo, "log", "--no-color", "-z", "--format=%H%x00%an%x00%ae%x00%cn%x00%ce%x00%B", rng).split("\0")
    return [dict(zip(keys, out[i:i + 6])) for i in range(0, len(out) - 5, 6)]


def metadata_rows(allowed: Allowed, c: dict) -> list[dict]:
    sid, rows = c["sha"][:12], []
    for who, addr in (("author", c["ae"]), ("committer", c["ce"])):
        if not allowed.ok(addr):
            rows.append(finding(f"non-noreply-{who}", sid, f"{who}-email", sid))
    for ln in c["body"].splitlines():
        t = TRAILER_RE.match(ln.strip())
        for addr in EMAIL_RE.findall(t.group(2)) if t else []:
            if not allowed.ok(addr, trailer=True):
                rows.append(finding("trailer-email-not-allowed", sid, f"trailer:{t.group(1).lower()}", sid))
    return rows


def folder_identity(allowed: Allowed, repo: str, label: str) -> list[dict]:
    if git(repo, "rev-parse", "--is-inside-work-tree", check=False).strip() != "true":
        raise InputError("not a git work tree")
    rows: list[dict] = []
    eff = git(repo, "config", "--show-scope", "--show-origin", "--get", "user.email", check=False).strip()
    glob_origin = git(repo, "config", "--global", "--no-includes", "--show-origin", "--get", "user.email",
                      check=False).strip()
    uco = git(repo, "config", "--type=bool", "--get", "user.useConfigOnly", check=False).strip() == "true"
    includes = []
    for ln in git(repo, "config", "--show-origin", "--get-regexp", r"^includeif\.", check=False).splitlines():
        key = ln.split("\t", 1)[-1].split(" ", 1)[0]
        includes.append(re.sub(r"^includeif\.|\.path$", "", key, flags=re.I))
    if not eff:
        rows.append(finding("no-identity", label, "user.email",
                            severity="warn" if uco else "error", use_config_only=uco))
        return rows
    scope, origin, value = (eff.split("\t") + ["", "", ""])[:3]
    source = "local" if scope in ("local", "worktree", "command") else (
        "global-default" if glob_origin and glob_origin.split("\t")[0] == origin else f"{scope}-include")
    info = {"scope": scope, "source": source, "origin": origin.replace("file:", "", 1),
            "use_config_only": uco, "include_conditions": includes}
    if source == "global-default":
        rows.append(finding("no-local-identity", label, "user.email", severity="error",
                            fix='git -C <repo> config --local user.email "<noreply-address>"',
                            **info))
    if not allowed.ok(value):
        rows.append(finding("identity-email-not-allowed", label, "user.email", **info))
    # GIT_AUTHOR_EMAIL, GIT_COMMITTER_EMAIL and author.email / committer.email win over user.email. With no
    # identity to print, git refuses the commit too.
    for who in ("author", "committer"):
        used = re.search(r"<([^<>]*)>", git(repo, "var", f"GIT_{who.upper()}_IDENT", check=False))
        if used and used.group(1) != value and not allowed.ok(used.group(1)):
            env = f"GIT_{who.upper()}_EMAIL"
            rows.append(finding("identity-email-not-allowed", label, f"{who}-email",
                                source=env if os.environ.get(env) else f"{who}.email"))
    if not uco:
        rows.append(finding("use-config-only-off", label, "user.useConfigOnly", severity="warn",
                            fix="git -C <repo> config --local user.useConfigOnly true"))
    if not rows:
        rows.append(finding("identity-ok", label, "user.email", severity="info", **info))
    return rows


def find_repos(root: Path, depth: int) -> list[Path]:
    found: list[Path] = []
    root = root.resolve()
    for dirpath, dirnames, _files in os.walk(root, followlinks=False):
        here = Path(dirpath)
        rel_depth = len(here.relative_to(root).parts)
        if (here / ".git").exists():
            found.append(here)
            dirnames[:] = []
            continue
        is_junction = getattr(os.path, "isjunction", lambda _p: False)
        dirnames[:] = [d for d in dirnames if rel_depth < depth and not d.startswith(".")
                       and not is_junction(os.path.join(dirpath, d))]
    return sorted(found)


# ---------------------------------------------------------------- mode

def mode_identity(allowed: Allowed, args) -> list[dict]:
    rows: list[dict] = []
    if args.root:
        root = Path(args.root)
        if not root.is_dir():
            raise InputError("root is not a folder")
        repos = find_repos(root, args.depth)
        if not repos:
            raise InputError("no git repo under the root; nothing was checked")
        for repo in repos:
            rows += folder_identity(allowed, str(repo), repo.relative_to(root.resolve()).as_posix() or ".")
        return rows
    rows += folder_identity(allowed, args.repo, ".")
    if args.range:
        for c in commits(args.repo, args.range):
            rows += metadata_rows(allowed, c)
    return rows


# ---------------------------------------------------------------- output

def redact(text: str) -> str:
    text = EMAIL_RE.sub("<email>", text)
    home = str(Path.home())
    for h in {home, home.replace("\\", "/"), home.replace("\\", "\\\\")}:
        if h and len(h) > 3:
            text = text.replace(h, "~")
    return text


def emit(obj: dict) -> None:
    sys.stdout.write(redact(json.dumps(obj, indent=1, ensure_ascii=False)) + "\n")


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="identity_check.py", description="which email will git put on a commit here",
                                 epilog="example: python identity_check.py identity --repo . --range origin/main..HEAD")
    sp = ap.add_subparsers(dest="mode", required=True).add_parser("identity")
    sp.add_argument("--repo", default=".")
    sp.add_argument("--range", help="also check every commit in this range")
    sp.add_argument("--root", help="check every repo under this folder")
    sp.add_argument("--depth", type=int, default=3)
    sp.add_argument("--allow-email", action="append", default=[], metavar="REGEX",
                    help="an address that is fine to publish, such as a project's own contact address")
    return ap


def main(argv: list[str] | None = None) -> int:
    try:
        args = build_parser().parse_args(argv)
        rows = mode_identity(Allowed(args.allow_email), args)
        bad = [r for r in rows if r["severity"] in ("error", "warn")]
        emit({"mode": args.mode, "findings": rows,
              "summary": {"findings": len(bad), "errors": sum(r["severity"] == "error" for r in bad)}})
        return 1 if bad else 0
    except InputError as e:
        emit({"error": "input", "detail": str(e)})
        return 3
    except SystemExit as e:  # argparse usage errors
        return 3 if e.code not in (0, None) else 0
    except Exception as e:  # never the message: it may carry a value
        sys.stdout.write(json.dumps({"error": "internal", "type": type(e).__name__}) + "\n")
        return 4


if __name__ == "__main__":
    sys.exit(main())
