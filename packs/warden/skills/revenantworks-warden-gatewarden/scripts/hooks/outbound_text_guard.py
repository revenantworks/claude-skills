#!/usr/bin/env python3
"""outbound_text_guard.py: PreToolUse hook (matcher Bash|PowerShell|mcp__.*) that refuses text bound
for a GitHub page when it holds an entry of the private names list (observation 0561).

The pii_guard git hook reads commits only. A PR title, a PR body, an issue or a comment goes out
through `gh` or a GitHub MCP tool and never meets it, and GitHub keeps a body's edit history, so a
scrub after posting undoes nothing. One harness attribution template put the owner's display name
and login into a PR body that way. This hook checks the text before it is sent.

Checked:
  - a shell line with `gh pr|issue create|edit|comment|review`, `gh release create|edit` or
    `gh api` (any method): the whole line, heredoc bodies included, plus the file a
    `--body-file`/`--notes-file`/`-F` flag names when it exists;
  - a GitHub MCP tool that writes text or files (create_pull_request, update_pull_request,
    add_issue_comment, issue_write, update_issue_comment, add_reply_to_pull_request_comment,
    add_comment_to_pending_review, pull_request_review_write, create_or_update_file, push_files,
    create_repository): every string in its input. The two file tools commit on the host, so
    pii_guard never sees them either.

The names list is pii_guard's: `WARDEN_NAMES_FILE`, else `~/.warden/wordlist.txt`. An entry matches
case-insensitively as a whole word. A byte order mark at the start of the file is stripped. The
whole list is one compiled pattern, so a list of thousands of entries costs one pass over the text.
The refusal never prints the entry it matched.

Fail mode: closed for a hit (rule `outbound_text_guard`, hard: the text is published the moment
the call runs). With `WARDEN_NAMES_FILE` unset and no `~/.warden/wordlist.txt` the guard is off:
it allows with a "not checked" warning. A configured list that is missing, unreadable, empty or
comments only, an unreadable event that reads like a writer, a crash, or a missing or broken
hooklib refuses an outward writer and allows every other tool, so a crash never blocks every call
(red-team R16 and S8-06/S8-07, 2026-12-18). Where even the tool cannot be told (a crash before the
event was read, or in the writer test itself) the call is refused. Every path ends in exit 0 or 2.
"""
from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import hooklib as hl  # noqa: E402
except Exception:  # S8-06: a missing or broken hooklib still ends in a decision (see run())
    hl = None

RULE = "outbound_text_guard"
NAMES_VAR = "WARDEN_NAMES_FILE"
GH_TEXT = re.compile(r"(?i)(?:^|[\s;&|(`'\"])gh(?:\.exe)?\s+(?:(?:pr|issue)\s+(?:create|edit|comment|review)"
                     r"|release\s+(?:create|edit)|api)\b")
BODY_FILE = re.compile(r"(?:--body-file|--notes-file|-F)[=\s]+(['\"]?)([^\s'\"]+)\1")
MCP_WRITERS = ("create_pull_request", "update_pull_request", "add_issue_comment", "issue_write",
               "update_issue_comment", "add_reply_to_pull_request_comment", "add_comment_to_pending_review",
               "pull_request_review_write", "create_or_update_file", "push_files", "create_repository")
REASON = ("outbound text holds an entry of the private names list ({where}). PR and issue titles, "
          "bodies and comments are published, and GitHub keeps their edit history: remove the name "
          "(write \"the owner\"), drop any attribution line that names the owner or the account, and "
          "send again (observation 0561).")
MISSING = ("outbound_text_guard: names list not found ({var} or ~/.warden/wordlist.txt), so this "
           "PR or comment text was not checked for names.")
LIST_MISSING = ("outbound_text_guard: the configured names list ({var}) is missing or unreadable, so "
                "this text bound for GitHub cannot be checked and was refused. Restore the list, or "
                "unset {var} to turn the check off.")
UNREADABLE = ("outbound_text_guard: the hook input could not be read, and it looks like text bound "
              "for GitHub, so it was refused to be safe; send the call again.")
CRASH = ("outbound_text_guard: the check could not finish on text bound for GitHub, so it was "
         "refused to be safe; send the call again.")
LIST_EMPTY = ("outbound_text_guard: the configured names list ({var}) has no entries (empty or comments "
              "only), so this text bound for GitHub cannot be checked and was refused. Fill the list, or "
              "unset {var} to turn the check off.")
NO_HELPER = ("outbound_text_guard: the check could not run (its helper module hooklib is missing or "
             "broken), so this call, bound for GitHub or not told apart, was refused to be safe.")
EMPTY = "empty"  # load_names(): a configured list with no entries (S8-07)


def names_pattern(entries: list[str]) -> re.Pattern:
    """One compiled pattern for the whole list (S8-06): the entries as a prefix tree, so each text
    position costs the length of the longest shared prefix, not one search per entry. Each entry still
    matches case-insensitively as a whole word, exactly as one `re.escape(entry)` pattern did."""
    trie: dict = {}
    for e in entries:
        node = trie
        for ch in e:
            node = node.setdefault(ch, {})
        node[""] = {}

    def emit(node: dict) -> str:
        end = "" in node
        alts = [re.escape(ch) + emit(child) for ch, child in sorted(node.items()) if ch]
        if not alts:
            return ""
        body = alts[0] if len(alts) == 1 else "(?:" + "|".join(alts) + ")"
        if end:
            return ("(?:" + body + ")?") if len(alts) == 1 else body + "?"
        return body

    return re.compile(r"(?i)(?<![A-Za-z0-9])(?:" + emit(trie) + r")(?![A-Za-z0-9])")


def load_names() -> re.Pattern | str | None:
    """The compiled list; None when missing or unreadable; EMPTY when it has no entries."""
    path = os.environ.get(NAMES_VAR) or os.path.join(os.path.expanduser("~"), ".warden", "wordlist.txt")
    try:
        with open(path, encoding="utf-8-sig") as f:  # S8-07: a byte order mark is stripped
            entries = [s.strip() for s in f if s.strip() and not s.strip().startswith("#")]
    except (OSError, UnicodeError, ValueError):  # R16: unreadable counts as missing
        return None
    if not entries:
        return EMPTY
    return names_pattern(entries)


def hits(text: str, names: re.Pattern) -> bool:
    return bool(names.search(text or ""))


def strings_of(value) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for v in value.values() for s in strings_of(v)]
    if isinstance(value, list):
        return [s for v in value for s in strings_of(v)]
    return []


def shell_where(cmd: str, cwd: str, names: list[re.Pattern]) -> str:
    """Where a names-list hit sits in a gh line bound for GitHub, or '' when none."""
    if not GH_TEXT.search(cmd or ""):
        return ""
    if hits(cmd, names):
        return "in the command or its heredoc"
    for m in BODY_FILE.finditer(cmd):
        path = m.group(2)
        full = path if os.path.isabs(path) else os.path.join(cwd or ".", path)
        try:
            with open(full, encoding="utf-8", errors="replace") as f:
                if hits(f.read(), names):
                    return f"in the body file {os.path.basename(path)}"
        except OSError:
            continue
    return ""


def mcp_writer(tool: str) -> bool:
    low = tool.lower()
    return low.startswith("mcp__") and "github" in low and any(low.endswith("__" + w) for w in MCP_WRITERS)


def raw_writer(raw: str) -> bool:
    """An unreadable event that still reads like an outward writer (R16)."""
    low = (raw or "").lower()
    return bool(GH_TEXT.search(raw or "")) or ("mcp__" in low and "github" in low
                                                and any(w in low for w in MCP_WRITERS))


def outward(ev) -> bool:
    """Is this event an outward writer? Kept apart from hooklib so a crash there cannot hide it."""
    if not isinstance(ev, dict):
        return raw_writer(_RAW)
    tool = str(ev.get("tool_name") or "")
    ti = ev.get("tool_input")
    cmd = ti.get("command") if isinstance(ti, dict) else None
    if tool in ("Bash", "PowerShell"):
        return bool(GH_TEXT.search(cmd if isinstance(cmd, str) else str(ti or "")))
    return mcp_writer(tool)


_SEEN = None  # the event main() read, for the crash path
_RAW = ""
_READ = False  # S8-06: False until the event was read; a crash before that cannot tell the tool


def main() -> None:
    global _SEEN, _RAW, _READ
    ev, _RAW = hl.read_event()
    _SEEN, _READ = ev, True
    if ev is None:  # R16: unreadable, so refuse it when it reads like an outward writer
        if raw_writer(_RAW):
            hl.block(UNREADABLE, rule=RULE, hard=True)
        hl.allow()
        return
    tool = str(ev.get("tool_name") or "")
    ti = ev.get("tool_input") or {}
    shell = tool in hl.SHELL_TOOLS and bool(GH_TEXT.search(hl.command_of(ev)))
    mcp = mcp_writer(tool)
    if not (shell or mcp):
        hl.allow()
        return
    names = load_names()
    if names is EMPTY:  # S8-07: a configured list with no entries checks nothing, so it refuses
        if os.environ.get(NAMES_VAR):
            hl.block(LIST_EMPTY.format(var=NAMES_VAR), rule=RULE, hard=True)
        hl.allow()  # the default list, unconfigured, keeps its old verdict
        return
    if names is None:
        if os.environ.get(NAMES_VAR):  # R16: a list was configured, so its loss is not "off"
            hl.block(LIST_MISSING.format(var=NAMES_VAR), rule=RULE, hard=True)
        hl.allow(context=MISSING.format(var=NAMES_VAR))
        return
    if shell:
        where = shell_where(hl.command_of(ev), str(ev.get("cwd") or ""), names)
    else:
        where = "in the tool input" if any(hits(s, names) for s in strings_of(ti)) else ""
    if where:
        hl.block(REASON.format(where=where), rule=RULE, hard=True)
    hl.allow()


def no_helper() -> None:
    """S8-06: hooklib is missing or broken. Read the event here; refuse an outward writer, or any
    call whose tool cannot be told; allow the rest. Always ends in exit 0 or 2."""
    global _RAW
    try:
        _RAW = sys.stdin.read()
        try:
            ev = json.loads(_RAW)
        except ValueError:
            ev = None
        refuse = outward(ev if isinstance(ev, dict) else None)
    except Exception:
        refuse = True
    if not refuse:
        sys.exit(0)
    sys.stderr.write(NO_HELPER + "\n")
    sys.exit(2)


def run() -> None:
    if hl is None:
        no_helper()
    try:
        main()
    except SystemExit:
        raise
    except Exception:  # R16: a crash refuses an outward writer and lets every other tool through
        try:  # S8-06: a crash before the event was read, or one in outward(), cannot tell: refuse
            refuse = outward(_SEEN) if _READ else True
        except Exception:
            refuse = True
        if not refuse:
            sys.exit(0)
        try:
            hl.block(CRASH, rule=RULE, hard=True)
        except SystemExit:
            raise
        except Exception:
            pass
        sys.stderr.write(CRASH + "\n")
        sys.exit(2)


if __name__ == "__main__":
    run()
