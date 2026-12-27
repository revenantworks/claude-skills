#!/usr/bin/env python3
"""hooklib.py: shared helpers for gatewarden's PreToolUse hooks. Stdlib only.

Contract every hook keeps (Claude Code hooks reference, read 2026-10-01):
  - the event arrives as JSON on stdin; tool calls inside subagents carry
    `agent_id` and `agent_type`;
  - exit 0 allows; JSON on stdout may add `additionalContext` (for Claude) and
    `systemMessage` (for the person watching);
  - exit 2 blocks the call, and stderr is the reason Claude reads.
A hook never exits 1: Claude Code treats 1 as a non-blocking error, so a crash
would fail open by accident. Each hook states its own fail mode instead.

Modes (owner 2026-10-08: enforcement starts light and is earned by evidence):
  - watch  — the call runs; the would-be block is logged, nobody is interrupted.
  - nudge  — the call runs; Claude reads the reason (additionalContext), you see nothing.
  - guard  — exit 2, as before.
A rule marked hard (irreversible or outward: a force or delete push, destroying a VM,
going live) is guard in every mode: no modes-file entry, snooze or GATEWARDEN_MODE changes
it. Every other rule starts in watch. warden_review.py reads the log and suggests promotions.

Time budget (verifier V-K8w F5): Claude Code reads a hook timeout or crash as allow, so a hard-rule
hook that runs long would fail open. Each hard-rule hook starts `start_budget()`: past BUDGET seconds
(GATEWARDEN_BUDGET, default 20, under the 30 s hook timeout) it stops and refuses when the command, or
a script it read, names what the hook guards, and allows otherwise. Subprocess timeouts shrink to fit.

Copy this file beside the hooks; they import it from their own folder.
"""
from __future__ import annotations

import bisect
import collections
import functools
import itertools
import json
import math
import os
import re
import subprocess
import sys
import time

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
SHELL_TOOLS = {"Bash", "PowerShell"}

# Claude Code sends the event and reads hook output as UTF-8. On Windows Python uses the console code page
# (cp1252) by default: an em dash printed as `â€”`, a glyph outside cp1252 crashed the write, and with
# PYTHONIOENCODING set one odd byte lost the whole event, which let a refused line through.
for _stream in (sys.stdin, sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


# ------------------------------------------------------------ notes (what the person and Claude read)
# One shape for every note and refusal: a header `<glyph> <hook> · <verdict>`, then indented lines:
# free text, aligned `label  value` rows, item lines (commits), and on a refusal one `fix:` line.
GLYPHS = {"cleared": "✓", "refused": "✗", "warning": "!", "nudge": "!", "weekly": "·"}
NOTE_LINES = 8
NOTE_WIDTH = 100
_IMPERATIVE = re.compile(r"^(?:Run|Write|Record|Tell|Print|Split|Use|Hand|Change|Commit|Follow|Give|Put|Pass|"
                         r"Finish|Stop|Read|Launch|Ask|Re-run|Remove|cd|Check)\b")


def clip(text: str, width: int = NOTE_WIDTH) -> str:
    """One line, at most `width` characters, cut at a word boundary with an ellipsis."""
    text = re.sub(r"\s*[\r\n]+\s*", " ", str(text)).strip()
    if len(text) <= width:
        return text
    cut = text[:width - 1]
    space = cut.rfind(" ")
    return (cut[:space] if space > width // 2 else cut).rstrip(" ,;:") + "…"


def note(hook: str, verdict: str, why: str = "", rows=(), items=(), fix: str = "",
         limit: int = NOTE_LINES) -> str:
    """A short, aligned note: at most `limit` lines; items (commit lines) give way first."""
    import textwrap
    head = f"{GLYPHS.get(verdict, '!')} {hook} · {verdict}"
    rows = [(str(k), str(v)) for k, v in rows if str(v).strip()]
    pad = max((len(k) for k, _ in rows), default=0)
    row_lines = [f"  {k.ljust(pad)}  {clip(v, NOTE_WIDTH - pad - 4)}" for k, v in rows]
    fix_lines = [f"  fix: {' '.join(fix.split())}"] if fix else []  # never clipped: it is a command
    why_lines = [f"  {w}" for w in textwrap.wrap(" ".join(why.split()), NOTE_WIDTH - 2,
                                                 break_on_hyphens=False, break_long_words=False)]
    room = limit - 1 - len(row_lines) - len(fix_lines)
    why_lines = why_lines[:max(1, room)] if why_lines else []
    if why_lines and len(textwrap.wrap(" ".join(why.split()), NOTE_WIDTH - 2)) > len(why_lines):
        why_lines[-1] = "  " + clip(why_lines[-1].strip() + " …", NOTE_WIDTH - 2)
    room -= len(why_lines)
    items = [f"  {clip(i, NOTE_WIDTH - 2)}" for i in items]
    if len(items) > max(room, 0):
        keep = max(room - 1, 0)
        items = items[:keep] + [f"  … {len(items) - keep} more"] if room > 0 else []
    return "\n".join([head, *why_lines, *row_lines, *items, *fix_lines])


def _sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.;])\s+(?=[A-Z`(])", text.strip()) if s]


def as_note(text: str, verdict: str) -> str:
    """A plain `hook: reason. Fix.` text in the note shape. A text already in it passes unchanged."""
    text = (text or "").strip()
    if not text or text[:1] in GLYPHS.values():
        return text
    m = re.match(r"^([a-z][a-z -]{1,30}?): (.*)$", text, re.S)
    hook, body = (m.group(1), m.group(2)) if m else (hook_name().replace("_", " "), text)
    first, _, rest = body.partition("\n")
    items = [x for x in rest.split("\n") if x.strip()]
    fix = ""
    b = re.search(r"\bBlocked(?: to be safe)?[;.]\s*", first)
    if b:
        after, first = _sentences(first[b.end():]), first[:b.start()].strip()
        if after:
            fix, first = after[0], " ".join([first, *after[1:]]).strip()
    if not fix:
        parts = _sentences(first)
        for k in range(len(parts) - 1, 0, -1):
            if _IMPERATIVE.match(parts[k]):
                fix = parts.pop(k)
                break
        first = " ".join(parts)
    if fix and fix[:1].islower():
        fix = fix[0].upper() + fix[1:]
    return note(hook, verdict, why=first, items=items, fix=fix)


_EVENT: dict = {}


def read_event() -> tuple[dict | None, str]:
    """Return (event or None, raw stdin text). Never raises."""
    try:
        raw = sys.stdin.read()
    except Exception:
        return None, ""
    try:
        ev = json.loads(raw)
        ev = ev if isinstance(ev, dict) else None
    except Exception:
        ev = None
    if ev:
        _EVENT.clear()
        _EVENT.update(ev)
    return ev, raw


def command_of(ev: dict) -> str:
    ti = ev.get("tool_input") or {}
    cmd = ti.get("command") if isinstance(ti, dict) else None
    return cmd if isinstance(cmd, str) else ""


MODES = ("watch", "nudge", "guard")
EVENTS_MAX_BYTES = 1_000_000
_SECRETISH = re.compile(r"(?i)(ghp_|gho_|github_pat_|sk-|xox[abp]-|AKIA)[A-Za-z0-9_\-]{6,}|[A-Za-z0-9+/_\-]{32,}|https?://[^\s@]+@")


def hook_name() -> str:
    return os.path.splitext(os.path.basename(sys.argv[0] or "hook"))[0]


def modes_path() -> str:
    return os.environ.get("GATEWARDEN_MODES") or os.path.join(state_dir(), "modes.json")


def events_path() -> str:
    return os.environ.get("GATEWARDEN_EVENTS") or os.path.join(state_dir(), "events.jsonl")


def load_modes() -> dict:
    try:
        cfg = load_json(modes_path())
        return cfg if isinstance(cfg, dict) else {}
    except (OSError, ValueError):
        return {}


def entry_mode(value, now: float) -> str | None:
    """A modes-file rule entry: "watch" (no expiry), or {"mode": m, "until": epoch} (ignored once past)."""
    if isinstance(value, str):
        return value if value in MODES else None
    if isinstance(value, dict) and value.get("mode") in MODES:
        try:
            until = float(value.get("until", 0))
        except (TypeError, ValueError):
            return None
        # A non-finite date (Infinity, NaN in a hand-edited file) never counts as live (V-K8w F12).
        return value["mode"] if math.isfinite(until) and until > now else None
    return None


def mode_for(rule: str, hard: bool = False) -> str:
    """Hard (guard, always), then the per-rule entry, then the per-hook entry, then a live snooze
    (watch), then GATEWARDEN_MODE, then the file's default, then watch.

    A hard rule reads no entry at all (owner 2026-10-08: a force or delete push, a Hyper-V destroy and
    an OBS go-live refuse in every mode). The modes file sits where tools Claude runs can write it, so
    an entry that could relax a hard rule would be a switch Claude could flip (warden audit K7-4-02)."""
    if hard:
        return "guard"
    cfg = load_modes()
    rules = cfg.get("rules") if isinstance(cfg.get("rules"), dict) else {}
    hook = rule.split(".", 1)[0]
    now = time.time()
    for key in (rule, hook):
        m = entry_mode(rules.get(key), now)
        if m:
            return m
    snooze = cfg.get("snooze") if isinstance(cfg.get("snooze"), dict) else {}
    for key in (rule, hook):
        try:
            until = float(snooze.get(key, 0))
        except (TypeError, ValueError):
            continue
        if math.isfinite(until) and until > now:
            return "watch"
    env = os.environ.get("GATEWARDEN_MODE", "")
    if env in MODES:
        return env
    return cfg.get("default") if cfg.get("default") in MODES else "watch"


_TOKEN = re.compile(r"(?<![A-Za-z0-9])(?:ghp_|gho_|ghs_|ghu_|ghr_|github_pat_|glpat-|sk-|xox[abprs]-|AKIA)"
                    r"[A-Za-z0-9_\-]{6,}|(?<=://)[^\s/@]+(?=@)")


KEYED_ALGORITHM = "hmac-sha256"


def keyed(key: str, text: str, n: int = 12) -> str:
    """The hooks' one keyed-mask door: HMAC-SHA-256 of text under key, first n hex. Hooks are
    installed alone into the hooks folder, so they carry this copy of the warden pack's
    warden_keyed.mask rather than import it."""
    import hashlib
    import hmac
    return hmac.new(key.encode("utf-8", "replace"), (text or "").encode("utf-8", "replace"),
                    hashlib.sha256).hexdigest()[:n]


_MEMORY_KEYS: dict = {}


def hooks_key_path() -> str:
    return os.path.join(state_dir(), "hooks.key")


def hooks_key() -> str:
    """The hooks' per-install key: 256 random bits in the state folder, made on first use with
    O_EXCL and mode 0600. If the file can't be written, a key held in memory for this run."""
    path = hooks_key_path()
    try:
        with open(path, encoding="utf-8") as fh:
            k = fh.read().strip()
        if k:
            return k
    except OSError:
        pass
    import secrets
    k = secrets.token_hex(32)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(k)
        return k
    except FileExistsError:  # another hook made it first: use theirs
        try:
            with open(path, encoding="utf-8") as fh:
                return fh.read().strip() or _MEMORY_KEYS.setdefault(path, k)
        except OSError:
            return _MEMORY_KEYS.setdefault(path, k)
    except OSError:
        return _MEMORY_KEYS.setdefault(path, k)


# The push gate's stamps (ci-pass.json, push-intent.json) are signed through keyed() so a plain file
# write can't clear the gate (red-team R6, 2026-12-18). The MAC covers every other field in one
# canonical form (sorted keys, compact, ASCII) plus the stamp's kind, so an intent can't pass as a
# CI stamp. Format 1 is the only one: a stamp with no signature is no stamp.
STAMP_FORMAT = 1


def _stamp_text(kind: str, data: dict) -> str:
    body = {k: v for k, v in data.items() if k != "mac"}
    return f"gatewarden-stamp:{kind}:" + json.dumps(body, sort_keys=True, separators=(",", ":"),
                                                     ensure_ascii=True)


def sign_stamp(kind: str, data: dict) -> dict:
    """The stamp to write: data plus its format, its algorithm's name and the MAC under hooks.key."""
    out = {k: v for k, v in data.items() if k not in ("mac", "mac_alg", "stamp_format")}
    out["stamp_format"] = STAMP_FORMAT
    out["mac_alg"] = KEYED_ALGORITHM
    out["mac"] = keyed(hooks_key(), _stamp_text(kind, out), 64)
    return out


def read_hooks_key() -> str:
    """Read only: the key file's value, or "" when there is none. A gate checks with this; it never
    makes a key, so a missing key file is a stamp nobody can check."""
    try:
        with open(hooks_key_path(), encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError:
        return ""


def load_signed(path: str, kind: str):
    """(data, why). data is the stamp only when its MAC checks under this install's key (constant-time
    compare); else None, and why is "absent", "unreadable", "unsigned or altered" or "no hooks key"."""
    try:
        data = load_json(path)
    except FileNotFoundError:
        return None, "absent"
    except (OSError, ValueError):
        return None, "unreadable"
    if not isinstance(data, dict):
        return None, "unsigned or altered"
    mac = data.get("mac")
    if data.get("stamp_format") != STAMP_FORMAT or data.get("mac_alg") != KEYED_ALGORITHM \
            or not isinstance(mac, str):
        return None, "unsigned or altered"
    key = read_hooks_key()
    if not key:
        return None, "no hooks key"
    import hmac
    want = keyed(key, _stamp_text(kind, data), 64)
    if not hmac.compare_digest(mac.encode("utf-8", "replace"), want.encode("ascii")):
        return None, "unsigned or altered"
    return data, ""


def command_fingerprint(cmd: str) -> str:
    """A command's fingerprint for the event log: keyed, so a guessed command can't be checked."""
    return keyed(hooks_key(), cmd) if cmd else ""


def event_fingerprint(ev: dict) -> str:
    """The event's fingerprint: the command's for a shell tool; for a file tool, the keyed hash of
    its normalised path (`/` separators, resolved from cwd, `.` and `..` folded, case folded), never
    the path itself. "path:" keeps a path from matching the same text run as a command. Permission
    review 2026-12-17: file-tool rows carried a blank fingerprint, so one nudge covered every file."""
    cmd = command_of(ev)
    if cmd:
        return command_fingerprint(cmd)
    ti = ev.get("tool_input")
    ti = ti if isinstance(ti, dict) else {}
    p = ti.get("file_path") or ti.get("notebook_path")
    if not isinstance(p, str) or not p.strip():
        return ""
    import posixpath
    p = os.path.expanduser(p.strip()).replace("\\", "/")
    base = str(ev.get("cwd") or "").replace("\\", "/")
    if not (p.startswith("/") or (len(p) > 1 and p[1] == ":")) and base:
        p = base.rstrip("/") + "/" + p
    return keyed(hooks_key(), "path:" + posixpath.normpath(p).casefold())


def _legacy_fingerprint(cmd: str) -> str:
    """Read only: the unkeyed form rows carried before the keyed one (no fingerprint_alg field)."""
    import hashlib
    return hashlib.sha256(cmd.encode("utf-8", "replace")).hexdigest()[:12] if cmd else ""


def mask(text: str) -> str:
    """Every line kept, token-shaped values and URL credentials masked: for echoed logs, where
    scrub()'s 32-character rule would hide commit ids and test names."""
    return _TOKEN.sub("[redacted]", text or "")


def scrub(text: str) -> str:
    """One line, no secret-shaped values, nothing after a quoted command."""
    lines = (text or "").strip().split("\n")
    line = lines[0]
    if line[:1] in GLYPHS.values() and len(lines) > 1:  # a note: the header and its first detail line
        line = f"{line[2:]}: {lines[1].strip()}"
    line = re.split(r",? read from:", line, maxsplit=1)[0]
    return _SECRETISH.sub("[redacted]", line)[:160]


def log_event(rule: str, mode: str, outcome: str, reason: str, hard: bool) -> None:
    """Append one line to the event log. Never the command text or a file path: a keyed
    fingerprint only (event_fingerprint)."""
    import time
    try:
        path = events_path()
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        if os.path.exists(path) and os.path.getsize(path) > EVENTS_MAX_BYTES:
            os.replace(path, path + ".1")
        row = {
            "at": time.time(), "hook": rule.split(".", 1)[0], "rule": rule, "mode": mode,
            "outcome": outcome, "hard": hard, "tool": str(_EVENT.get("tool_name") or ""),
            "where": os.path.basename(str(_EVENT.get("cwd") or "").rstrip("/\\")),
            "fingerprint": event_fingerprint(_EVENT) if _EVENT else "", "fingerprint_alg": KEYED_ALGORITHM,
            "session": str(_EVENT.get("session_id") or "")[:12], "reason": scrub(reason),
        }
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")
    except Exception:
        pass  # The log is evidence, never a reason to fail the call.


def _nudged_before(rule: str) -> bool:
    """One nudge per rule, command (or file, for a file tool) and session: a repeated warning
    stops being read."""
    cmd = command_of(_EVENT) if _EVENT else ""
    fp = event_fingerprint(_EVENT) if _EVENT else ""
    old_fp = _legacy_fingerprint(cmd)  # rows written before the keyed fingerprint are still read
    sess = str(_EVENT.get("session_id") or "")[:12]
    try:
        with open(events_path(), encoding="utf-8") as fh:
            tail = fh.readlines()[-500:]
    except OSError:
        return False
    for line in tail:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("outcome") != "nudged" or r.get("rule") != rule or r.get("session") != sess:
            continue
        want = fp if r.get("fingerprint_alg") == KEYED_ALGORITHM else old_fp
        if r.get("fingerprint") == want:
            return True
    return False


def block(reason: str, rule: str = "", hard: bool = False) -> None:
    """Refuse, nudge or log, by the rule's mode. `hard` marks an irreversible or outward act."""
    rule = rule or hook_name()
    mode = mode_for(rule, hard)
    if mode == "guard":
        log_event(rule, mode, "blocked", reason, hard)
        sys.stderr.write(as_note(reason, "refused") + "\n")
        sys.stderr.flush()
        sys.exit(2)
    if mode == "nudge" and not _nudged_before(rule):
        log_event(rule, mode, "nudged", reason, hard)
        text = as_note(reason, "refused").split("\n")
        head = text[0].rsplit(" · ", 1)[0] + " · nudge"
        allow(context="\n".join([GLYPHS["nudge"] + head[1:], *text[1:NOTE_LINES - 1],
                                 f"  (nudge mode: {rule} let this call run. Follow the rule from here "
                                 "unless the owner says otherwise.)"]))
    log_event(rule, mode, "logged", reason, hard)
    sys.exit(0)


def allow(context: str = "", message: str = "") -> None:
    out: dict = {}
    if context:
        out["hookSpecificOutput"] = {"hookEventName": "PreToolUse",
                                     "additionalContext": as_note(context, "warning")}
    if message:
        out["systemMessage"] = as_note(message, "warning")
    if out:
        sys.stdout.write(json.dumps(out) + "\n")
    sys.exit(0)


# gatewarden's own hook-test batteries (observation 0375): any `test_hooks*.py` directly in the member's
# `scripts/` folder holds fixtures that name what the hooks block. One rule, not a file list, so a new
# battery file needs no hook change. A lookalike folder, `scripts/hooks/`, or another name is not exempt.
HOOK_TESTS = re.compile(r"(?i)(?:^|[\\/])revenantworks-warden-gatewarden[\\/]+scripts[\\/]+test_hooks[^\\/]*\.py$")


def hook_test_file(path: str) -> bool:
    """True when `path` is one of gatewarden's hook-test battery files (HOOK_TESTS)."""
    return bool(path) and bool(HOOK_TESTS.search(path.strip()))


def segments(command: str, ps: bool | None = None) -> list[str]:
    """Split a shell line on ; && || | and newlines. Quotes are respected
    roughly (a separator inside quotes does not split).

    Comments are dropped first: a `#` that starts a word (line start or after
    whitespace or a separator) runs to the end of the line in sh, bash and
    PowerShell alike and never executes. PowerShell's `<# … #>` block is NOT
    stripped: in bash `<#` is a redirect plus a line comment, so treating the
    block as dead text would hide the bash lines after it. Before 2026-10-04 one apostrophe in a comment
    ("this machine's") opened a quote that swallowed the lines after it, so a
    plain `git push origin HEAD:main` was read inside a merged segment and
    refused as a delete push (observation 0327)."""
    return [s for s, _ in split_ops(command, ps=ps)]


def split_ops(command: str, escapes: bool = False, ps: bool | None = None) -> list[tuple[str, str]]:
    """segments() with the separator after each one (`;`, `|`, `||`, `&&`, a newline, or "").

    `escapes=True` applies bash's backslash rules (observation 0410): outside quotes a backslash keeps
    the next character literal (`a\\|b` is no pipe), and inside double quotes it does so for `"`, `\\`,
    `$` and a backtick (`"x \\" | y"` is one word). Only expand() passes it, for text it knows is not
    PowerShell; the hooks' own segment checks keep the plain split, which never merges segments.
    `ps` says whether the text is PowerShell (None: the event's tool), which decides whether the `#`
    characters of a `<# … #>` block are blanked (strip_comments): a .ps1 script run from the Bash tool gets
    that, a .sh script run from the PowerShell tool does not."""
    command = strip_comments(command, ps)
    out, cur, quote = [], [], None
    i = 0
    while i < len(command):
        ch = command[i]
        if escapes and ch == "\\" and i + 1 < len(command) and quote != "'" and \
                (quote is None or command[i + 1] in "\"\\$`"):
            cur.append(command[i:i + 2])
            i += 2
            continue
        if quote:
            cur.append(ch)
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
            cur.append(ch)
        elif ch in ";|\n" or command.startswith("&&", i):
            sep = command[i:i + 2] if command.startswith(("&&", "||"), i) else ch
            out.append(("".join(cur), sep))
            cur = []
            i += len(sep) - 1
        else:
            cur.append(ch)
        i += 1
    out.append(("".join(cur), ""))
    return [(s.strip(), sep) for s, sep in out if s.strip()]


class LineIndex:
    """The lines of a text, and where a heredoc's end word next stands alone on one. They are cut once, however
    many marks ask."""

    def __init__(self, lines: list[str]) -> None:
        self.lines = lines
        self.places: dict[str, list[int]] | None = None

    def find(self, word: str, start: int) -> int:
        """The first line from `start` on that holds only the word; the number of lines when none does."""
        if self.places is None:
            self.places = {}
            for n, line in enumerate(self.lines):
                self.places.setdefault(line.strip(), []).append(n)
        found = self.places.get(word, [])
        k = bisect.bisect_left(found, start)
        return found[k] if k < len(found) else max(start, len(self.lines))


# A line continuation joins two lines into one command (V-K8w F1): `git push \<newline> --force` in
# sh and bash, `` git push `<newline> --force `` in PowerShell. Joined once, before any split or match.
# An even run of backslashes (or backticks) before the newline is an escaped character, not a join.
# Which of them join is shell_reading()'s answer.
CONT_SH = re.compile(r"(?<!\\)((?:\\\\)*)\\\r?\n")
CONT_PS = re.compile(r"(?<!`)((?:``)*)`\r?\n")


def is_powershell() -> bool:
    return _EVENT.get("tool_name") == "PowerShell"


def join_lines(text: str, ps: bool | None = None) -> str:
    """The text with its line continuations joined, as its own shell joins them: backslash-newline in bash,
    backtick-newline in PowerShell, and neither at the end of a comment. In PowerShell a backslash-newline is
    joined only in the quoted text or here-string that a bash, sh, zsh or wsl on the same line is handed:
    anywhere else it ends the command. Joined everywhere, `cd ..\\x\\<newline>git push --force` was one `cd` and
    the push passed unread, and so was a push on the line behind a comment that ends in a folder name (found
    2026-12-24). A lone carriage return ends a PowerShell line and comes back as a newline."""
    ps = is_powershell() if ps is None else ps
    if ps and not text.endswith(_PLAIN):
        text = _LONE_CR.sub("\n", text)
    if not any(mark in text for mark in ("\\\n", "\\\r\n") + (("`\n", "`\r\n") if ps else ())):
        return text
    return shell_reading(text, bool(ps)).joined


# ------------------------------------------------------------ time budget (V-K8w F5)
BUDGET = 20.0
_CLOCK: dict = {}


def start_budget(rule: str, reason: str, hit) -> None:
    """Fail closed on time. `hit()` says whether the command or a file read so far names what this hook
    guards; past the budget the hook refuses (exit 2) when it does and allows when it does not. A timer
    thread is the backstop for code that never reaches check_budget()."""
    import threading
    try:
        secs = float(os.environ.get("GATEWARDEN_BUDGET") or BUDGET)
    except ValueError:
        secs = BUDGET
    if not math.isfinite(secs) or secs <= 0:
        secs = BUDGET
    _CLOCK.update(deadline=time.monotonic() + secs, secs=secs, rule=rule, reason=reason, hit=hit)
    t = threading.Timer(secs + 0.5, _over_budget)
    t.daemon = True
    t.start()


def remaining() -> float:
    return _CLOCK["deadline"] - time.monotonic() if _CLOCK else 1e9


def check_budget() -> None:
    if _CLOCK and time.monotonic() > _CLOCK["deadline"]:
        _over_budget()


def budget_hit() -> bool:
    """Whether the started budget's hit() fires: the command, despliced, or a file read so far names what
    the hook guards. A crash path asks this too, so a spliced word (`git pu`sh`) that raised mid-check
    (a git call past its timeout on a loaded machine) is refused as the budget path would, never allowed
    because the raw text lacks the plain word. No budget started, or a hit() that fails, counts as a hit."""
    if not _CLOCK:
        return True
    try:
        return bool(_CLOCK["hit"]()) or runs_unread_text()
    except Exception:
        return True


_A_SHELL = r"(?<![\w.-])(?:(?:ba|z|da|k|fi|a)?sh|pwsh|powershell|cmd|wsl)(?:\.exe)?[\"']?(?![\w.-])"
_RUNS_UNREAD = re.compile(
    r"(?i)(?<![\w-])(?:eval|iex|invoke-expression)(?![\w-])|\[scriptblock\]::create|-enc(?:odedcommand)?\b"
    r"|b64decode|base64\.decode|frombase64string|(?<![\w-])(?:base64|base32|openssl|xxd|certutil)(?![\w-])[^\n;|&]{0,200}?\s-"
    r"|" + _A_SHELL + r"[^\n;|&]{0,200}?\s[-/]\w*c\w*(?![\w-])|" + _A_SHELL + r"[ \t]*<"
    r"|\|&?\s*(?:[\w./\\-]{1,80}[ \t]+){0,4}(?:[\w.:/\\-]{0,200}[/\\])?" + _A_SHELL)


def runs_unread_text() -> bool:
    """Whether the command, or a file read so far, decodes text, or hands text to a shell. The word a hook guards
    may then stand in it encoded, or in parts, so a check that did not reach its end proves nothing."""
    cmd = command_of(_EVENT)
    return any(_RUNS_UNREAD.search(t) for text in [cmd, *FILES_READ] for t in (text, despliced(text)))


def _over_budget() -> None:
    hit = budget_hit()
    if hit:
        try:
            log_event(_CLOCK["rule"], "guard", "blocked", "time budget", True)
            size = max(map(len, [command_of(_EVENT), *FILES_READ]))
            why = ("The text is too long to read in the" if size > 10_000 else "The check ran past its") + (
                f" {_CLOCK['secs']:g} s time budget, and it names what this hook guards or runs text that was not read. "
                "Blocked to be safe; ") + (
                # One sentence, so the whole of it is the fix line, which no wrap breaks (0970).
                "a shorter command or a script file helps; one plain command was not judged: run the same line once "
                "more when the machine or the network is less busy." if size > 10_000 else
                "split a line that holds several commands. One plain command was not judged: run the same line once "
                "more when the machine or the network is less busy.")
            sys.stderr.write(as_note(f"{_CLOCK['reason'].rstrip()} {why}", "refused") + "\n")
            sys.stderr.flush()
        finally:
            os._exit(2)
    os._exit(0)


# ------------------------------------------------------------ the text as its shell reads it
# Plain quote counting reads most lines right, but one odd quote that is only text turns it round for all that
# follows, and a hook then takes the next commands for quoted words (found 2026-12-24, every hook):
#   a comment that is none: `echo "$(echo "a # b")"; X`, `echo "a\" # b"; X`, `echo it\'s 'a # b'; X`
#   a line that goes on although it does not: `cd ..\x\<newline>X` in PowerShell, `# see ..\x\<newline>X`
#   an apostrophe in a here-string: `git commit -m @'<newline>don't<newline>'@<newline>X<newline>echo 'done'`
#   a heredoc mark that opens none: `git commit -m "see <<'EOF'"<newline>X<newline>EOF`
# shell_reading() walks the text once with the shell's own rules. strip_comments() drops a `#` only when it and
# the plain reading both call it a comment, join_lines() joins what the shell joins, and every reader also reads
# the calm text when plain counting splits it at other places.
# The walk names what it cannot tell (`sure`): a quote, bracket, heredoc, here-string or block comment with no end,
# an end word that is no plain name, a `#` right behind a bracket or a quote, a backslash at a line's end in
# PowerShell. There the hooks read the text a second time by plain counting alone (plain_text), and refuse when
# either reading holds the command: a wrong guess of the walk may add a refusal, and takes none away.
COMMENT_AFTER = " \t\n;|&("
_COMMENT_PLAIN = re.compile(r"(?:\A|(?<=[ \t\n;|&(]))#")  # what plain counting takes for a comment, outside quotes
# The end of a text that plain counting alone reads: blanks, so no reader sees a word more, and new in each run.
_PLAIN = "\n" + "".join("\x0b\x0c\x1c\x1d"[b % 4] for b in os.urandom(12))
_LONE_CR = re.compile(r"\r(?!\n)")
_DQ = {False: '"', True: '"\u201c\u201d\u201e'}  # PowerShell takes the typographic quotes for quotes too
_SQ = {False: "'", True: "'\u2018\u2019\u201a\u201b"}
_MARKS = {False: re.compile(r"\[\[(?=\s)|\]\](?=[\s;|&)]|\Z)|[\\`'\"#$(){}<>\n]"),
          True: re.compile(f"--%|\\\\\r?\n|[`{_DQ[True]}{_SQ[True]}#$()@<]")}
_BACKTICKS = re.compile(r"`(?:[^`\\]|\\.)*`", re.S)  # the first bare backtick ends it, inside quotes too
# A heredoc's end word: these parts, tried in this order, then an end. As one pattern, `(?:...)+`, a word of many quoted
# parts with no end behind it took for ever: `'a'` fits two parts and `$'a'` three, so it tried every split (CodeQL,
# 2026-12-27), and the budget's thread cannot speak while a pattern runs. _here_doc tries each place once.
_HERE_PARTS = tuple(re.compile(p) for p in (
    r"\\.", r"\$?'(?:[^'\\\n]|\\.)*'", r"'[^'\n]*'", r'\$?"(?:[^"\\\n]|\\.)*"', r"\$\([^()\n]*\)", r"`[^`\n]*`",
    r"""[^\s;|&<>()'"\\`]"""))
_HERE_END = re.compile(r"[\s;|&<>)]|\Z")
_BLANKS = re.compile(r"[ \t]*")
_END_WORD = re.compile(r"""(?s)\\(.)|\$'((?:[^'\\]|\\.)*)'|'([^']*)'|\$?"((?:[^"\\]|\\.)*)\"""")
_TO_SH = re.compile(r"(?i)(?<![\w-])(?:bash|sh|zsh|dash|ksh|wsl)(?:\.exe)?(?![\w.-])")  # it is handed the quoted text
_SHIFT = re.compile(r"<<-?[ \t]*\d")  # arithmetic, no heredoc
_HERE_STRING = re.compile(f"@[{_DQ[True]}{_SQ[True]}][ \t]*\r?\n")
_VERBATIM = re.compile(r'--%(?:[^"|&\n]|"[^"\n]*(?:"|(?=\n|\Z))|&(?!&))*')
_CASE = re.compile(r"(?<![\w-])(?:case|esac)(?![\w-])")
_CASE_AT = re.compile(r"(?:^|[;&|({\n!]|(?<![\w-])(?:do|then|else|elif|if|while|until|time))[ \t]*$")
_PAIRS = re.compile(r"'[^']*'|\"[^\"]*\"")
_PAIRS_SH = re.compile(r"""\\.|'[^']*'|"(?:\\["\\$`]|\\(?!["\\$`])|[^"\\])*\"""", re.S)  # with bash's escapes
_MARK = re.compile(r"<<<|<<")


def _here_doc(t: str, i: int) -> tuple[bool, str, int] | None:
    """The heredoc mark at `i`: whether it is `<<-`, its end word as written, and where that ends. None when it is none."""
    if not t.startswith("<<", i):
        return None
    for dash in (True, False) if t.startswith("-", i + 2) else (False,):
        start = _BLANKS.match(t, i + 2 + dash).end()  # type: ignore[union-attr]
        if t.startswith("#", start):
            continue
        seen, walk = {start}, [(start, iter(_HERE_PARTS))]
        while walk:
            at, parts = walk[-1]
            for part in parts:
                m = part.match(t, at)
                if m and m.end() not in seen:
                    seen.add(m.end())
                    walk.append((m.end(), iter(_HERE_PARTS)))
                    break
            else:
                if at > start and _HERE_END.match(t, at):
                    return dash, t[start:at], at
                walk.pop()
    return None


# comments: the position of each `#` that starts one · joined: the text with its line continuations joined ·
# calm: the text, as long as before, with the quotes and heredoc marks that are only text replaced (_quiet) ·
# inner: what each outermost `$( )`, `<( )`, `>( )` and backtick pair runs · sure: nothing in it was a guess
Reading = collections.namedtuple("Reading", "comments joined calm inner sure")


_OPEN = re.compile(_PAIRS.pattern + r"|(['\"])")
_OPEN_SH = re.compile(_PAIRS_SH.pattern + r"|(['\"])", re.S)


def _even(text: str, ps: bool) -> bool:
    """Whether plain quote counting stands outside quotes at the end of the text, bash's escapes read or not."""
    return not any(re.search("['\"]", pairs.sub("", text)) for pairs in ((_PAIRS,) if ps else (_PAIRS, _PAIRS_SH)))


def _pair_up(text: str, ps: bool) -> str:
    """A body whose quotes do not pair up, made to. What stands before the first quote that never closes stays as
    it is: a shell would run it. Behind that quote each line that does not pair up by itself loses its quotes."""
    at = len(text)
    for _ in range(4):
        if _even(text[:at], ps):
            break
        at = min([m.start() for pairs in ((_OPEN,) if ps else (_OPEN, _OPEN_SH))
                  for m in [next((m for m in pairs.finditer(text[:at]) if m.group(1)), None)] if m])
    else:
        at = 0
    text = text[:at] + "\n".join(line if _even(line, ps) else re.sub("['\"]", "_", line) for line in text[at:].split("\n"))
    return text if _even(text, ps) else re.sub("['\"]", "_", text)


def _quiet(kind: str, text: str, ps: bool, depth: int) -> str:
    """A span of the calm text, as long as before. A comment or an escaped character (`#`) loses its quotes and
    marks. A quoted word (its quote) loses the quotes that would end it for plain counting, a typographic quote
    that opens or closes one (`=`) becomes a plain one. A body (`body`) is read as a text of its own, and its
    quotes are made to pair up (_pair_up). A heredoc mark stays where its end line stands behind it."""
    if kind == "#":
        return re.sub("['\"<]", "_", text)
    if kind[0] == "=":
        return kind[1]
    if kind == '"':
        text = text.replace('"', "'")
    elif kind == "$'":
        text = text.replace("'", "_")
    elif kind == "body" and re.search("['\"]", text):
        text = _read(text, ps, depth + 1).calm if depth < 3 else text
        text = text if _even(text, ps) else _pair_up(text, ps)
    if "<<" not in text:
        return text
    last, at = {}, 0
    for line in text.split("\n"):
        last[line.strip()] = at  # where the last such line starts
        at += len(line) + 1

    def ended(m: re.Match) -> str:
        here = HEREDOC_MARK.match(text, m.start())
        return m.group() if m.group() == "<<<" or here and last.get(here[3], -1) > m.start() else "__"
    return _MARK.sub(ended, text)


@functools.lru_cache(maxsize=16)
def shell_reading(text: str, ps: bool) -> Reading:
    """How the shell reads the text (_read), kept for the next caller."""
    if text.endswith(_PLAIN):
        return Reading(frozenset(m.start() for m in _COMMENT_PLAIN.finditer(text)), text, text, (), True)
    return _read(text, ps, 0)


def _end_word(word: str) -> str:
    """A bash word without its quotes and backslashes, a `$'…'` decoded: the end line a heredoc's word asks for,
    and the text a program is handed."""
    def bare(m: re.Match) -> str:
        if m[1] is not None:
            return m[1]
        if m[2] is not None:
            return ANSI_CHAR.sub(_ansi_char, m[2])
        return m[3] if m[3] is not None else re.sub(r"\\([\\\"$`])", r"\1", m[4])
    return _END_WORD.sub(bare, word)


class _EndLines:
    """Where a heredoc's end line stands. Each text is cut into its lines once, however many marks ask."""

    def __init__(self) -> None:
        self.tables: dict[tuple[bool, bool], dict[str, list[tuple[int, int]]]] = {}

    def find(self, text: str, literal: bool, tabs: bool, name: str, start: int) -> tuple[int, int] | None:
        table = self.tables.get((literal, tabs))
        if table is None:
            table, at = {}, 0
            for line in text.split("\n"):
                bare = line[:-1] if line.endswith("\r") else line
                table.setdefault(bare.lstrip("\t") if tabs else bare, []).append((at, at + len(line)))
                at += len(line) + 1
            self.tables[literal, tabs] = table
        found = table.get(name, ())
        k = bisect.bisect_left(found, (start, 0))
        return found[k] if k < len(found) else None


def _read(text: str, ps: bool, depth: int) -> Reading:
    """One walk over the text with every line continuation taken out; one that joins nothing is put back."""
    if ps:
        text = _LONE_CR.sub("\n", text)
    spans = [(m.end(1), m.end()) for m in (CONT_PS if ps else CONT_SH).finditer(text)]
    slashes = {m.end(1): m.end() for m in CONT_SH.finditer(text)} if ps else {}
    order = list(slashes)
    cuts, parts, at, size = [], [], 0, 0
    for a, b in spans:
        parts.append(text[at:a])
        size += a - at
        cuts.append(size)  # where in t each one was
        at = b
    t = "".join(parts) + text[at:]
    ends = [b for _, b in spans]
    gone = [0, *itertools.accumulate(b - a for a, b in spans)]
    found, kept, quoted = set(), set(), []  # comments; continuations that join nothing; PowerShell's `\` in quotes
    hushed: list[tuple[int, int, str]] = []  # where a quote is only text, and what stands there (_quiet)
    inner: list[tuple[int, int]] = []
    heres: list[tuple[str, bool, bool]] = []  # the heredocs whose bodies the next line starts
    # [what is open: ' " $' ( { [[, the open `case` words in it, PowerShell's $( ), its start, a pattern's bracket]
    stack: list[list] = []
    i, blind, fresh, escaped, dq, sq = 0, 0, 0, -1, _DQ[ps], _SQ[ps]
    sure, whole = not slashes, False
    quotes, doubles, runs, first_quote = 0, 0, 0, 0  # how many ' and ", how many " and how many $( are open
    closed = quoted_end = -1  # the last bracket that ended a `( )`, the last quote that ended a word
    ends_of = _EndLines()
    to_sh: dict[int, bool] = {}

    def raw(k: int) -> int:
        return k + gone[bisect.bisect_right(cuts, k)]

    def back(k: int) -> int:
        return k - gone[bisect.bisect_right(ends, k)]

    def hush(a: int, b: int, kind: str = "body") -> None:
        hushed.append((raw(a), raw(b), kind))

    def enter(kind: str, start: int = -1, pattern: bool = False) -> None:
        nonlocal blind, quotes, doubles, runs, first_quote
        stack.append([kind, 0, ps and start > 0 and t[start - 1:start + 1] == "$(", start, pattern])
        blind += stack[-1][2]
        if kind in ("'", '"'):
            first_quote = first_quote if quotes else start
            quotes += 1
            doubles += kind == '"'
        runs += kind == "(" and start > 0

    def leave() -> None:
        nonlocal blind, quotes, doubles, runs, closed, quoted_end
        kind, _, unsure, start, pattern = stack.pop()
        blind -= unsure
        if kind in ("'", '"', "$'"):
            quotes -= kind != "$'"
            doubles -= kind == '"'
            quoted_end = i
            if not quotes:  # the outermost quotes are the ones plain counting needs
                hush(start, i, kind)
                for k in (start - 1, i):
                    if t[k] not in "'\"":
                        hush(k, k + 1, "=" + kind)
        elif kind == "(" and start > 0:
            runs -= 1
            if not runs:
                inner.append((raw(start + 1), raw(i)))
        elif kind == "(" and not pattern:
            closed = i

    def handed_to_sh(start: int, behind: int = -1) -> bool:
        """Whether the command around a quoted text gives it to a bash, sh, zsh or wsl."""
        if start not in to_sh:
            low = max(0, start - 400)
            head = t[max(low, *(t.rfind(c, low, start) + 1 for c in "\n;|")):start]
            tail = re.match(r"[^\n;]{0,400}", t[behind:behind + 400])[0] if behind > 0 else ""
            to_sh[start] = bool(_TO_SH.search(head) or "|" in tail and _TO_SH.search(tail[tail.index("|"):]))
        return to_sh[start]

    def comment_at(k: int) -> bool:
        """Whether the `#` at k, outside quotes, starts a comment."""
        nonlocal sure
        before, pattern = t[k - 1:k], bool(stack) and stack[-1][4]
        if k == escaped:
            return False
        if pattern or stack and stack[-1][0] == "[[" and before in ("|", "("):  # `=~ (a| #)`, `== @(#*|b)`
            sure = False
            return not pattern and before == "|" and t[k - 2:k] == "||"
        if k in (0, fresh) or before in COMMENT_AFTER:
            sure = sure and before != "("
            return True
        if before in (*"()[]{}'\"", *((*"=,@", *dq, *sq) if ps else ())):
            sure = False
        if ps and before == "=":  # `$a =#b` is a comment, the argument `a=#b` is one word
            word = re.search(r"[^\s;|&(){}=,]*$", t[max(0, k - 200):k - 1]).group()
            return not word or word[0] in "$["
        if ps:
            return before in tuple(")}]{,") or k - 1 == quoted_end
        return before == ")" and k - 1 == closed

    def keep(line: int) -> None:
        """The continuation right before this line of the text joins nothing."""
        k = bisect.bisect_right(ends, line) - 1
        if k >= 0 and ends[k] == line:
            kept.add(k)

    def bodies(k: int) -> int:
        """Behind the bodies of the open heredocs, whose first line starts at k; -1 when an end is missing."""
        for name, tabs, literal in heres:
            src, start = (text, raw(k)) if literal else (t, k)
            last = ends_of.find(src, literal, tabs, name, start)
            if not last:
                return -1
            if literal:
                keep(last[0])
                hushed.append((start, last[0], "body"))
            else:
                hush(k, last[0])
            k = back(last[1]) if literal else last[1]
        heres.clear()
        return k

    def line_end(k: int, stop: int, kind: str) -> int:
        """Where text that no continuation carries on, a comment say, ends: at the first one, else at stop."""
        nonlocal fresh
        n = bisect.bisect_right(cuts, k)
        stop = len(t) if stop < 0 else stop
        if n < len(cuts) and cuts[n] <= stop:
            kept.add(n)
            fresh = cuts[n]
            hush(k, fresh, kind)
            return bodies(fresh)
        hush(k, stop, kind)
        return stop

    while i >= 0 and (m := _MARKS[ps].search(t, i)):
        gap, i, ch, top = i, m.start(), m.group(), stack[-1][0] if stack else ""
        if top == "(" and not ps:
            words = list(_CASE.finditer(t, gap, i))  # a pattern's `)` closes no `$(`
            before = [t[max(0, w.start() - 80):w.start()] for w in words]
            if any(b.rstrip(" \t").endswith(")") for b in before):  # an argument or a branch: not sure
                break
            for w, b in zip(words, before):
                if _CASE_AT.search(b):
                    stack[-1][1] = max(0, stack[-1][1] + (1 if w.group() == "case" else -1))
        if ps and len(ch) > 1 and ch != "--%":  # a line that ends in a backslash
            if top in ("'", '"') and raw(i) in slashes and handed_to_sh(first_quote):
                quoted.append((raw(i), slashes[raw(i)]))
            i += len(ch)
            continue
        if top == "'":
            if ch in sq:
                leave()
        elif ch == ("`" if ps else "\\"):
            hush(i + 1, i + 2, "#")
            i = escaped = i + 2
            continue
        elif top == "$'":
            if ch == "'":
                leave()
        elif t.startswith("${", i):
            if ps:  # a braced variable name, read to its end
                stop = t.find("}", i)
                if stop < 0:
                    break
                hush(i, stop)
                i = stop
            else:
                enter("{")
                i += 1
        elif t.startswith("$(", i):
            enter("(", i + 1)
            i += 1
        elif ch == "`":
            m = _BACKTICKS.match(t, i)
            if not m:
                break
            hush(i + 1, m.end() - 1)
            inner.append((raw(i + 1), raw(m.end() - 1)))
            i = m.end() - 1
        elif top == '"':
            if ch in dq:
                leave()
        elif top == "{" and ch == "'" and doubles:
            break  # inside "${ }" an apostrophe is text or a quote, as the operator has it
        elif ch in dq:
            enter('"', i + 1)
        elif ch in sq:
            enter("$'" if not ps and t[i - 1:i] == "$" else "'", i + 1)
        elif top == "{":
            if ch == "}":
                leave()
        elif ch == "(":  # in bash a pattern's bracket holds no comment: `@(#*|b)`, and `=~ (#|a)` inside `[[ ]]`
            here = t[i - 1:i]
            enter("(", pattern=not ps and bool(stack and stack[-1][4] or here and here in "@?*+!" or top == "[[" and (
                here not in ("", *" \t\n(") or re.search(r"=~[ \t]*\Z", t[max(0, i - 40):i]))))
        elif ch == ")":
            if top == "(" and not stack[-1][1]:
                leave()
            else:  # a `case` pattern's
                closed = i
        elif ch == "[[":
            if _CASE_AT.search(t[max(0, i - 80):i]):
                enter("[[")
            i += 1
        elif ch == "]]":
            if top == "[[":
                stack.pop()
            elif top == "(" and any(f[0] == "[[" for f in stack[-40:]):
                break  # its brackets do not pair up
            i += 1
        elif ch == "#":
            if comment_at(i):
                stop = t.find("\n", i)
                if not blind:
                    found.add(raw(i))
                    i = line_end(i, stop, "#")
                    continue
                if _MARKS[ps].search(t, i + 1, len(t) if stop < 0 else stop):
                    break
        elif ch == "\n":
            i = bodies(i + 1)
            continue
        elif ch == "<" and ps:
            if t.startswith("<#", i):
                stop = t.find("#>", i) if t[i - 1:i] in ("", *" \t\r\n;|&(){},") else -1
                if stop < 0:  # no end, or inside a word, where it opens no comment
                    break
                hush(i, stop)
                i = stop + 1
        elif ch in "<>" and t.startswith("(", i + 1):  # a process substitution
            enter("(", i + 1)
            i += 1
        elif ch == "<" and t.startswith("<<<", i):
            i += 2
        elif ch == "<" and t.startswith("<<", i):
            doc = None if runs and _SHIFT.match(t, i) else _here_doc(t, i)
            if doc:
                dash, word, end = doc
                heres.append((_end_word(word), dash, bool(re.search(r"['\"\\]", word))))
                sure = sure and bool(re.fullmatch(r"(['\"]?)[A-Za-z_]\w*\1", word))  # the end HEREDOC_MARK reads
                i = end - 1
            elif _SHIFT.match(t, i):
                i += 1
            else:  # an end line this reading cannot name
                break
        elif ch == "@":
            here = _HERE_STRING.match(t, i)
            if here:
                literal, first = t[i + 1] in sq, raw(here.end() - 1)
                last = re.compile(f"\n[{sq if literal else dq}]@")
                m = last.search(text, first) if literal else last.search(t, here.end() - 1)
                if not m:
                    break
                if literal:
                    keep(m.start() + 1)
                stop = m.start() if literal else raw(m.start())
                inside = order[bisect.bisect_right(order, first):bisect.bisect_left(order, stop)]
                if inside and handed_to_sh(i, back(m.end()) if literal else m.end()):
                    quoted += [(a, slashes[a]) for a in inside if slashes[a] <= stop]
                hushed.append((first, stop, "body"))
                i = (back(m.end()) if literal else m.end()) - 1
        elif ch == "--%" and t[i - 1:i] in ("", " ", "\t"):  # the rest of the line, up to a pipe, is literal
            i = line_end(i, _VERBATIM.match(t, i).end(), "body")
            continue
        i += 1
    else:
        whole = i >= 0 and not stack and not heres
    joined, at = [], 0
    for a, b in sorted([s for n, s in enumerate(spans) if n not in kept] + quoted):
        joined.append(text[at:a])
        at = b
    joined.append(text[at:])
    calm, at = [], 0
    for a, b, kind in sorted(hushed, key=lambda span: (span[0], -span[1])):
        if b > at:  # what lies inside a span went with it
            a = max(a, at)
            calm += [text[at:a], _quiet(kind, text[a:b], ps, depth)]
            at = b
    calm.append(text[at:])
    return Reading(frozenset(found), "".join(joined), "".join(calm), tuple(text[a:b] for a, b in inner), sure and whole)


def comment_starts(text: str, ps: bool | None) -> frozenset[int]:
    """The position of each `#` that starts a comment."""
    return shell_reading(text, bool(ps)).comments


def calm_text(text: str, ps: bool | None = None) -> str:
    """The calm text when plain quote counting splits the text at other places than the shell does, else ""."""
    ps = bool(is_powershell() if ps is None else ps)
    calm = shell_reading(text, ps).calm
    if calm == text or ps and calm == _LONE_CR.sub("\n", text):
        return ""
    for escapes in (False,) if ps else (False, True):
        if [len(s) for s, _ in split_ops(text, escapes, ps)] != [len(s) for s, _ in split_ops(calm, escapes, ps)]:
            return calm
    return ""


def real_marks(text: str, ps: bool | None = None) -> str:
    """The text with each heredoc mark that opens none, in a quoted word or a comment, blanked: every reader that
    looks for heredocs would take the next lines for a body."""
    if "<<" not in text:
        return text
    calm = shell_reading(text, bool(is_powershell() if ps is None else ps)).calm
    return re.sub("<<", lambda m: calm[m.start():m.end()], text)


def plain_text(text: str, ps: bool | None = None) -> str:
    """The text for a second reading by plain counting alone, when shell_reading() is not sure of its own, else "".
    Every backslash-newline is joined, every quote and heredoc mark counts, and a `#` starts a comment behind a
    blank, `;`, `|`, `&` or `(`. Its end (_PLAIN) tells every reader so."""
    ps = bool(is_powershell() if ps is None else ps)
    walked = shell_reading(text, ps)
    if walked.sure:
        return ""
    plain = CONT_SH.sub(r"\1", text)
    plain = CONT_PS.sub(r"\1", plain) if ps else plain
    return plain + _PLAIN


def readings(text: str, ps: bool | None = None) -> list[str]:
    """The text with its line continuations joined and its real heredoc marks, its calm text when that splits at
    other places, and its plain text where the walk was not sure."""
    plain = plain_text(text, ps)
    text = real_marks(join_lines(text, ps), ps)
    return [t for t in (text, calm_text(text, ps), plain) if t] or [text]


def strip_comments(text: str, ps: bool | None = None) -> str:
    """Remove `#` line comments outside quotes; newlines are kept so a caller's
    line numbers still hold. In PowerShell a `<# … #>` block is never stripped as a comment: its `#`
    characters are blanked and its text is read as code, so neither a `#>` that would start a line comment
    (`<# x #> git push -f`, V-K8w) nor a misread block (`Write-Host "<#"; git push -f; Write-Host "#>"`) can
    hide a command. A doc block that names a guarded command is therefore refused: a retry, never a pass.

    Run 2026-11-26-observer-wave: two narrowings that stripped a block only when it looked like one (C2's
    quote-aware strip, C5's quote-free strip) each let a push through (here-strings, backticks, `${ <#}`,
    `--%`; R1 must-fix 3, R1b must-fix 2). Both were withdrawn. A block comment that hides its text again
    needs a real PowerShell tokenizer (observation 0392)."""
    ps = is_powershell() if ps is None else ps
    alone = ps and not text.endswith(_PLAIN)  # a carriage return alone ends the comment too
    typed = text = _LONE_CR.sub("\n", text) if alone else text
    starts = comment_starts(typed, ps) if "#" in text else ()
    if ps:
        text = re.sub(r"<#.*?(?:#>|\Z)", lambda m: m.group(0).replace("#", " "), text, flags=re.S)
    out, i, quote, n = [], 0, None, len(text)
    while i < n:
        ch = text[i]
        if quote:
            out.append(ch)
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch == "#" and i in starts:
            end = text.find("\n", i)
            i = n if end < 0 else end
            continue
        if ch in "'\"":
            quote = ch
        out.append(ch)
        i += 1
    return "".join(out)


def budget_timeout(timeout: float) -> float:
    """A subprocess timeout that ends before the hook's time budget does."""
    return max(0.5, min(timeout, remaining() - 1.0))


def run_git(cwd: str, *args: str, timeout: int = 15) -> str:
    check_budget()
    # git writes UTF-8 (commit subjects with an em dash); the locale decode read it as cp1252 mojibake.
    p = subprocess.run(["git", *args], cwd=cwd or None, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=budget_timeout(timeout), creationflags=NO_WINDOW)
    if p.returncode != 0:
        raise RuntimeError((p.stderr or "").strip() or f"git {' '.join(args)} failed")
    return p.stdout.strip()


def state_dir() -> str:
    d = os.environ.get("GATEWARDEN_STATE") or os.path.join(os.path.expanduser("~"), ".claude", "gatewarden")
    os.makedirs(d, exist_ok=True)
    return d


def load_json(path: str):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def write_json_atomic(path: str, data) -> None:
    """Write beside the file and swap it in. The temp name is this process's own, so two hooks that
    write one file at once never share it."""
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
        for left in (4, 3, 2, 1, 0):
            try:
                os.replace(tmp, path)
                return
            except PermissionError:  # Windows: another hook has the file open for a moment
                if not left:
                    raise
                time.sleep(0.01)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def append_atomic(path: str, data: bytes) -> int:
    """Append data in one write that no other process can overwrite; the file's size afterwards.

    Python's append mode on Windows moves to the end and then writes, so two processes can land on
    the same spot. A handle opened with only the append right has no such gap."""
    if os.name != "nt":
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    else:
        import ctypes
        import msvcrt
        from ctypes import wintypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateFileW.restype = wintypes.HANDLE
        k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                                    wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        # FILE_APPEND_DATA | FILE_READ_ATTRIBUTES | SYNCHRONIZE, every share mode, OPEN_ALWAYS
        h = k32.CreateFileW(path, 0x4 | 0x80 | 0x100000, 7, None, 4, 0x80, None)
        if h in (None, wintypes.HANDLE(-1).value):
            raise ctypes.WinError(ctypes.get_last_error())
        fd = msvcrt.open_osfhandle(h, os.O_WRONLY | os.O_BINARY)
    try:
        os.write(fd, data)
        return os.fstat(fd).st_size
    finally:
        os.close(fd)


def unquote(token: str) -> str:
    return re.sub(r"^(['\"])(.*)\1$", r"\2", token)


# ------------------------------------------------------------ command normalisation
# A text-matching hook is only as strong as the text it matches. Before a hook matches,
# `expand()` unwraps every shape that hides a command from a plain reading (warden audit
# A3, 2026-10-01): quote, escape and caret splices; `"a" + "b"` concatenation; ${IFS};
# `sh|bash|zsh -c`, `pwsh|powershell -Command`, `cmd /c`, `eval`, `iex`; `$(…)`,
# backticks, `<(…)`; `-EncodedCommand` (base64 of UTF-16LE); a script file a shell or an
# interpreter runs; a script piped into a shell. What it cannot read raises Unparseable
# (hard: every hook blocks) or lands in `opaque` (each hook blocks when its own hint words
# appear on the line). A script file on disk that it cannot read (over MAX_FILE, no access)
# lands in `unread` (a shell runs it) or `unread_code` (an interpreter runs it): push_gate refuses
# the first, hyperv_lock and golive_block refuse both (V-K8w FP2). A script over BIG is not parsed
# word by word: it lands in `big` and each hook scans it with its own regexes (V-K8w F8). A script a
# shell runs that is not on disk yet lands in `pending`: it is written on this same line.

class Unparseable(Exception):
    def __init__(self, why: str, hard: bool = True, script: str = "", depth: int = 0):
        super().__init__(why)
        self.hard = hard
        self.script = script  # the script file the line runs when the overflow is inside one (B2)
        self.depth = depth
        self.scripts: list[str] = []  # the script files being read when the text stopped parsing (0597)


MAX_DEPTH = 4
MAX_FILE = 8_000_000
BIG = 256_000
FILES_READ: list[str] = []  # every script text read this run, for the time-budget verdict
IFS = re.compile(r"\$\{IFS[^}]*\}|\$IFS(?!\w)")
CONCAT = re.compile(r"""(['"])\s*\+\s*(['"])""")
SPLICE = re.compile(r"""(?<=[\w.$-])(?:''|"")(?=[\w.-])|[`^](?=[\w.-])|(?<=[A-Za-z])\\(?=[A-Za-z])"""
                    r"""|\$@|\$\*|\$\{\}|\$\(\s*\)|\$''|\$\"\"""")
VAR = re.compile(r"\$\{[^}]*\}|\$[A-Za-z_][\w:]*|%[A-Za-z_]\w*%")
SHELLS = {"sh", "bash", "zsh", "dash", "ksh", "fish", "ash", "busybox", "wsl", "pwsh", "powershell", "cmd"}
PS = {"pwsh", "powershell"}
EXECUTORS = SHELLS | {"eval", "iex", "invoke-expression", "invoke-command", "icm", "source", "foreach",
                      "xargs", "su", "sudo", "doas", "ssh", "start-process", "saps", "start", "runas",
                      "watch", "timeout", "nohup", "env", "exec", "command", "time", "script", "--exec",
                      "-x", "alias", "set-alias", "sal", "new-alias", "nal", "doskey", "flock", "runuser",
                      "setsid", "tmux", "screen", "parallel", "npx", "nodemon", "watchexec", "entr",
                      "chroot", "unshare", "nice", "ionice", "stdbuf"}
STDIN_EVAL = {"iex", "invoke-expression"}
INTERPRETERS = {"python", "python3", "py", "pythonw", "node", "perl", "ruby", "php"}
CODE_FLAGS = {"-c", "-e", "--eval", "-r"}
READERS = {"cat", "type", "gc", "get-content", "more", "less", "head", "tail"}
RUNS = PS | SHELLS | STDIN_EVAL | INTERPRETERS | {"source", "."}  # the programs expand() reads further
SHELL_FILE = re.compile(r"(?i)\.(sh|bash|zsh|ps1|psm1|bat|cmd)$")
OPAQUE = re.compile(r"(?i)\[scriptblock\]::create|&\s*\$|&\s*\(|\.invoke\(|\binvoke-command\b"
                    r"|(?:^|[\s;|&])(?:eval|iex|invoke-expression)\s+[\"']?\$")
CD_SEG = re.compile(r"""(?i)^\s*(?:cd|chdir|pushd|set-location|sl)\s+(?:-path\s+)?(?:"([^"]+)"|'([^']+)'|(\S+))\s*$""")


def despliced(text: str) -> str:
    """The text with splices removed, for matching only (it may damage paths)."""
    t = IFS.sub(" ", text)
    t = CONCAT.sub("", t)
    t = SPLICE.sub("", t)
    return re.sub(r"""['"`]""", "", t)


def word(tok: str) -> str:
    """A token as the program or subcommand name it runs as; NUL when built at run time."""
    t = despliced(tok)
    if VAR.search(t) or re.search(r"\$\(|`[^`]*`", tok):
        return "\x00"
    return t.strip("{}()[];,&@ \t").lower()


OTHER_PYTHON = re.compile(r"i?python\d+(?:\.\d+)*t?|ipython|pypy(?:\d+(?:\.\d+)*)?")


@functools.lru_cache(maxsize=8192)
def prog(tok: str) -> str:
    """The program a token names: last path part, quotes and splices removed, no .exe; every Python is python3."""
    t = unquote(tok.strip("{}()&@ \t"))
    w = word(re.split(r"[\\/]", t)[-1])
    w = w[:-4] if w.endswith(".exe") else w
    return "python3" if OTHER_PYTHON.fullmatch(w) else w


# Observation 0377: a shell or interpreter name is a program only where a program runs. `grep -n dash
# x.json` reads x.json; it does not run it as a dash script. A runner name past the command word counts
# only when that command word is a plain reader or printer from PLAIN_PROGS, reached past assignments and
# launchers, and no flag between them hands a program on (find -exec, rg --pre). Anything else (an unknown
# program, a launcher with its own flags, a run-time name) cannot be decided and keeps the old reading:
# every runner name on the segment counts, so the hooks fail closed as before.
LAUNCHERS = {"sudo", "doas", "env", "nohup", "time", "exec", "nice", "ionice", "timeout", "command", "builtin",
             "xargs", "stdbuf", "chrt", "setsid", "strace", "then", "do", "else", "elif", "if", "while", "until",
             "!", "&", "call", "winpty"}
PLAIN_PROGS = {"grep", "egrep", "fgrep", "rg", "ag", "ack", "findstr", "select-string", "sls", "echo", "printf",
               "write-output", "write-host", "ls", "dir", "cat", "head", "tail", "wc", "uniq", "cut", "nl",
               "which", "stat"}
COUNT_ARG = re.compile(r"^\d+(?:\.\d+)?[smhd]?$")
HANDS_ON = re.compile(r"(?i)^(?:-exec|-execdir|-ok|-okdir|--?pre|--?[\w-]*(?:program|command|cmd|exec|shell)[\w-]*)$")


ASSIGNS = re.compile(r"^[A-Za-z_]\w*\+?=")


def nested_value(text: str, stack: list[str]) -> None:
    """Walk one word of a value with the shell's own nesting: inside `"$( … )"` a quote opens a new string,
    so `x="$(rm "a b")"` is one value of two words. The stack holds what is still open behind the word."""
    i = 0
    while i < len(text):
        ch, top = text[i], stack[-1] if stack else ""
        if top == "'" or (ch == top and ch in "\"`"):
            if ch == top:
                stack.pop()
        elif ch == "\\":
            i += 1
        elif ch == "`" or (top == '"' and text.startswith("$(", i)):
            i += ch == "$"
            stack.append("(" if ch == "$" else ch)
        elif top != '"' and ch in "'\"(":
            stack.append(ch)
        elif top == "(" and ch == ")":
            stack.pop()
        i += 1


def after_values(toks: list[str], cut: bool = True) -> list[int]:
    """Where a command begins behind an assignment whose value holds a command (`x=$(rm y) ./run.sh`): the
    value's own words are not the command, what follows them is. With cut, also the word behind each `)`
    with no opener on the segment: it closes a value or a group the split cut at an operator
    (`x=$(a | b) ./run.sh`). One pass, whatever the count of brackets (audit REV13-01). A value whose
    quotes hold quotes (`x="$(rm "a b")" ./run.sh`) is read by nested_value; with an operator inside the
    inner quotes the split has cut the segment there, and the word behind the value stays unseen."""
    found: dict[int, None] = {}
    nest: list[str] = []
    opened = None  # where the value nested_value is reading began
    last = None  # behind the values read so far
    depth = tick = value = 0
    head, held = True, False  # head: only assignments and launchers so far; held: a cut inside backticks
    for i, t in enumerate(toks):
        bare = re.sub(r"""\\.|'[^']*'|"[^"]*\"""", "", t)
        tick ^= bare.count("`") & 1
        depth += bare.count("(") - bare.count(")")
        behind = i + 1 if i + 1 < len(toks) else None
        if head and not value:
            if ASSIGNS.match(t):
                value = i + 1  # the value opens here, kept as index + 1
            elif not (t in LAUNCHERS or prog(t) in LAUNCHERS):
                head = False
        if value and depth <= 0 and not tick:
            if i + 1 > value and behind:
                last = behind
            value = 0
        if held and behind and ("`" in t or ")" in t):
            found[behind] = None
        if cut and depth < 0:
            held = held or bool(tick) or last == behind
            for at in (last, behind):
                if at:
                    found[at] = None
            last, depth, tick, value, head = None, 0, 0, 0, True
        if opened is None and head and ASSIGNS.match(t) and '"' in t and ("$(" in t or "`" in t):
            opened, nest = i, []
        if opened is not None:
            nested_value(t, nest)
            if not nest:
                if i > opened and behind:
                    found.update({at: None for at in (last, behind) if at})
                    head = head or not value  # more assignments may follow
                opened = None
    if last:
        found[last] = None
    return list(found)


def plain_args(toks: list[str]) -> tuple[int, int] | None:
    """(start, end): toks[start:end] are words the segment's plain program only reads, so a runner name
    there is no program. None when that cannot be decided (observation 0377)."""
    k, launched = 0, False
    if after_values(toks, cut=False):
        return None  # the first plain program may be a word of a value
    while k < len(toks):
        t = toks[k]
        p = prog(t)
        if re.match(r"^[A-Za-z_]\w*=", t):  # not `+=`: the wider reading here would only let more pass
            k += 1
        elif t in LAUNCHERS or p in LAUNCHERS:
            launched = True
            k += 1
        elif launched and COUNT_ARG.match(t):
            k += 1  # timeout 5, nice 10: a count, not the program
        elif p in PLAIN_PROGS and word(t) != "\x00" and not t.startswith("-"):
            end = next((j for j in range(k + 1, len(toks)) if HANDS_ON.match(unquote(toks[j]))), len(toks))
            return k + 1, end
        else:
            return None  # a launcher's own flag, an unknown program, a run-time name
    return None


def _words(segment: str) -> list[str]:
    """Shell words as shlex splits them in non-POSIX mode, quote characters kept: a word that opens with
    a quote ends at its closing quote (`'a b')` is `'a b'` and `)`). One change: a quote that opens inside
    a word quotes too (`ASK='%B %n'`, `--format="%h %s"`), and the word goes on after it. shlex ignored
    such a quote and split the word at its blanks, so a fragment could read as the program (push gate
    FP, 2026-12)."""
    out, cur, quote, whole = [], [], "", False
    for ch in segment:
        if quote:
            cur.append(ch)
            if ch == quote:
                quote = ""
                if whole:  # a quoted word ends at its closing quote, as shlex ends it
                    out.append("".join(cur))
                    cur = []
        elif ch in "'\"":
            quote, whole = ch, not cur
            cur.append(ch)
        elif ch in " \t\r\n":
            if cur:
                out.append("".join(cur))
                cur = []
        else:
            cur.append(ch)
    if quote:
        raise ValueError("no closing quotation")
    if cur:
        out.append("".join(cur))
    return out


def tokens(segment: str) -> list[str]:
    """Shell words, with `"a" + "b"` concatenation and ${IFS} word splits applied first."""
    segment = CONCAT.sub("", IFS.sub(" ", segment))
    try:
        return _words(segment)
    except ValueError:  # a quote left open: split as before
        pass
    try:
        import shlex
        return shlex.split(segment, posix=False)
    except ValueError:
        return segment.split()


def argv_words(text: str) -> list[str]:
    """The words a program receives from a command line, for a Windows step with backslash paths: blanks
    split, quotes group and are removed, a quote inside a word quotes too (`--msg='a b'` is `--msg=a b`),
    and a backslash stays as it is (no escapes). An open quote splits as shlex does in non-POSIX mode,
    with a whole-quoted word unquoted (observation 0823)."""
    out, cur, quote, word = [], [], "", False
    for ch in text:
        if quote:
            if ch == quote:
                quote = ""
            else:
                cur.append(ch)
        elif ch in "'\"":
            quote, word = ch, True
        elif ch in " \t\r\n":
            if word:
                out.append("".join(cur))
                cur, word = [], False
        else:
            cur.append(ch)
            word = True
    if quote:
        import shlex
        try:
            words = shlex.split(text, posix=False)
        except ValueError:
            words = text.split()
        return [w[1:-1] if len(w) >= 2 and w[0] == w[-1] and w[0] in "\"'" else w for w in words]
    if word:
        out.append("".join(cur))
    return out


def resolve(path: str, cwd: str) -> str:
    path = os.path.expanduser(unquote(path.strip()))
    m = re.match(r"^/([a-zA-Z])(/.*)?$", path)
    if os.name == "nt" and m:  # Git Bash style: a one-letter root folder becomes that drive
        path = m.group(1).upper() + ":" + (m.group(2) or "/")
    full = os.path.normpath(os.path.join(cwd or os.getcwd(), path))
    if os.name != "nt" and "\\" in path and not os.path.exists(full):
        # PowerShell on Linux and macOS reads a backslash as a separator (.\push.ps1).
        alt = os.path.normpath(os.path.join(cwd or os.getcwd(), path.replace("\\", "/")))
        if os.path.exists(alt):
            return alt
    return full


def cd_target(segment: str) -> str | None:
    m = CD_SEG.match(segment)
    return (m.group(1) or m.group(2) or m.group(3)) if m else None


def read_small(path: str) -> str | None:
    return read_script(path)[0]


def read_script(path: str) -> tuple[str | None, str]:
    """(text, why it was not read). No file there gives (None, ""): a later write is checked when
    it is written. A file over MAX_FILE or one that cannot be opened gives (None, why): the caller
    records it in Expanded.unread, and every hard-rule hook refuses (warden audit K7-4-03)."""
    try:
        if not os.path.isfile(path):
            return None, ""
        if os.path.getsize(path) > MAX_FILE:
            return None, f"a script over {MAX_FILE // 1_000_000} MB ({os.path.basename(path)})"
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        FILES_READ.append(text)
        return text, ""
    except OSError:
        return None, f"a script the hook cannot open ({os.path.basename(path)})"


def substitutions(text: str) -> list[str]:
    """Inner text of $(…), <(…), >(…), @(…) and `…` pairs."""
    out, i = [], 0
    while i < len(text):
        if text[i] in "$<>@" and text.startswith("(", i + 1):
            depth, j = 0, i + 1
            while j < len(text):
                depth += {"(": 1, ")": -1}.get(text[j], 0)
                if depth == 0:
                    break
                j += 1
            if depth:
                raise Unparseable("an unclosed $( substitution", hard=False)
            out.append(text[i + 2:j])
            i = j
        i += 1
    ticks = [m.start() for m in re.finditer(r"(?<!\\)`", text)]
    for a, b in zip(ticks[0::2], ticks[1::2]):
        inner = text[a + 1:b]
        if inner.strip() and len(inner.strip()) > 1:
            out.append(inner)
    return out


def decode_ps(b64: str) -> str:
    import base64
    import binascii
    try:
        raw = base64.b64decode(unquote(b64) + "=" * (-len(unquote(b64)) % 4), validate=True)
        return raw.decode("utf-16-le")
    except (binascii.Error, ValueError):
        raise Unparseable("an -EncodedCommand that does not decode")


def is_encoded_flag(tok: str) -> bool:
    n = tok.lstrip("-/").lower()
    return tok[:1] in "-/" and bool(n) and (n == "ec" or (n[0] == "e" and "encodedcommand".startswith(n)))


class Expanded:
    def __init__(self):
        self.shells: list[tuple[str, str]] = []   # (shell text, cwd it runs in)
        self.shell_ps: list[bool] = []            # per shells entry: the text is PowerShell
        self.again: list[tuple[int, int, int, int]] = []  # (a, b, c, d): the shells entries from a to b read
                                                  # once more what the others from c to d hold (counted_once)
        self.code: list[tuple[str, str]] = []     # (code body, file path or "")
        self.opaque: list[str] = []               # shapes whose content could not be read
        self.unread: list[str] = []               # script files a shell runs that the hook could not
                                                  # read (too large, no access): hard rules refuse
        self.unread_code: list[str] = []          # the same for a file an interpreter runs
        self.big: list[str] = []                  # shell scripts over BIG: regex-scanned, not parsed
        self.pending: list[str] = []              # scripts a shell runs that are not on disk yet
        self.written: dict[str, bool] = {}        # files this line writes -> True when their new
                                                  # content is not plain on the line (copy, download)
        self.hidden_runs: list[tuple[str, str]] = []  # (file key, unread reason) for each script this
                                                  # line writes from hidden content and then runs
        self.derived: dict[str, str] = {}         # file key -> the text a plain `sed 's/…/…/' src >`
                                                  # gives it: the readable source plus the replacements
        self.values: _Values | None = None        # the variables of the text read now (_built_string_run)
        self.files = True                         # False: never read a file (heredoc_guard)
        self.exact = False                        # True: work out printf, echo, copy and tee text (expand)
        self.running: list[str] = []              # script files being expanded, outermost first (B2)
        self.read: set[str] = set()               # files already expanded: a script that names itself
                                                  # (a usage comment) is read once, not to MAX_DEPTH
        self.deep_soft = False                    # True: text past MAX_DEPTH lands in `deep` and the
                                                  # line is read on, instead of raising (observation
                                                  # 0789: hyperv_lock judges it on its words)
        self.deep: list[tuple[str, str]] = []     # (text, cwd) of each text past MAX_DEPTH, unparsed
        self.sandbox_sed = ""                     # a work-tree root: a sed that writes a script from a
                                                  # file under it is run with --sandbox to learn the
                                                  # exact text (observation 0824); "" = off


QUOTED_VALUE = re.compile(r"""^[\w.:-]+=(['"])(.*)\1$""", re.S)

# V-K8w2 B8: inline interpreter code (`python -c`, `node -e`, `pwsh -c`) that names both a decode call
# and a run call hands a program text the hook never sees. Plain substrings of the call names, matched
# without case; nothing is decoded or evaluated.
DECODE_CALLS = ("b64decode", "base64.decode", "frombase64string")
RUN_CALLS = ("os.system", "subprocess", "exec(", "eval(", "execsync", "child_process", "invoke-expression",
             "iex")
DECODE_AND_RUN = "inline code that decodes text and runs it"


def counted_once(out: "Expanded", counts: list[int]) -> int:
    """The sum of a count per shells entry. A text read twice counts with the larger of its readings: a command
    that both show is one command."""
    counts = list(counts)
    for a, b, c, d in out.again:  # the inner texts stand first
        more = sum(counts[a:b])
        if more <= sum(counts[c:d]) - more:
            counts[a:b] = [0] * (b - a)
        else:
            counts[c:a], counts[b:d] = [0] * (a - c), [0] * (d - b)
    return sum(counts)


def decodes_and_runs(code: str) -> bool:
    """True when inline code names a decode call and a run call (B8)."""
    low = code.lower()
    decodes = any(n in low for n in DECODE_CALLS) or ("buffer.from" in low and "base64" in low)
    return decodes and any(n in low for n in RUN_CALLS)


def _inline_code(code: str, out: "Expanded") -> None:
    """Fail closed on B8 inline code: unread_code for the hooks that read code, unread for push_gate."""
    if decodes_and_runs(code):
        out.unread_code.append(DECODE_AND_RUN)
        out.unread.append(DECODE_AND_RUN)


# V-K8w2 B2: a PowerShell segment whose command word is `iex`, `Invoke-Expression`, `&` or `.` runs a string
# the hook never sees when its argument text, or the value set on the same line for the variable it names,
# builds that string. Plain substrings, matched without case; nothing is evaluated.
STRING_BUILDERS = ("frombase64string", "-join", "[char]")
# PowerShell's format operator takes a string on its left: a quote or a closing bracket right before `-f`.
# After a native command's word (`& docker rm -f x`) `-f` is that program's flag (observation 0392).
FORMAT_OP = re.compile(r"""['")\]]\s*-f(?=[\s('"$])""", re.I)
STRING_RUN_WORD = re.compile(r"(?i)^\s*(iex|invoke-expression|&|\.)(?=[\s(\"'$]|$)")
BUILT_STRING = "a PowerShell run of a string built from encoded or joined parts"


SET_VAR = re.compile(r"^\s*\$([A-Za-z_][\w:]*)\s*=(?!=)(.*)$", re.S)


class _Values:
    """What the segments of one text give each PowerShell variable, read once however many runs name it."""

    def __init__(self, segs: list[str]) -> None:
        self.segs, self.known = segs, {}
        self.values: dict[str, list[str]] = {}
        for m in filter(None, map(SET_VAR.match, segs)):
            self.values.setdefault(m.group(1).casefold(), []).append(m.group(2))

    def of(self, name: str) -> tuple[bool, bool]:
        """(a value builds a string, a value fetches the text it holds)"""
        name = name.casefold()
        if name not in self.known:
            values = self.values.get(name, [])
            self.known[name] = (any(map(_builds, values)),
                                any(fetches(v if v.strip()[:1] in ("'", '"') else f"({v})", True) for v in values))
        return self.known[name]


def _builds(text: str) -> bool:
    return any(b in text.lower() for b in STRING_BUILDERS) or bool(FORMAT_OP.search(text))


def _built_string_run(seg: str, segs: list[str], out: "Expanded") -> None:
    """Fail closed on B2: unread_code for the hooks that read code, unread for push_gate."""
    m = STRING_RUN_WORD.match(seg)
    if not m:
        return
    arg = seg[m.end():]
    # iex runs all of its text. `&` and `.` run the first word; what follows are that program's arguments.
    head = arg.lstrip()[:1] if m.group(1) in ("&", ".") else "all"
    built, fetched = _builds(arg), head in ("(", "all") and fetches(arg, True)
    if out.values is None or out.values.segs is not segs:
        out.values = _Values(segs)
    for n, name in enumerate(re.findall(r"\$([A-Za-z_][\w:]*)", arg)):
        builds, brings = out.values.of(name)
        built = built or builds
        fetched = fetched or brings and (head == "all" or head == "$" and n == 0)
    if fetched:
        out.unread_code.append(RUN_SUBSTITUTION)
        out.unread.append(RUN_SUBSTITUTION)
    if built:
        out.unread_code.append(BUILT_STRING)
        out.unread.append(BUILT_STRING)


# V-K8w2 B1: a `$(…)` or backtick substitution that is the program text of an executor (`eval`, `sh -c`,
# `bash -c`, or the segment's command word) runs a text the hook never sees when the substitution names a
# decoder or a fetcher. Plain substrings, matched without case; nothing is evaluated. Each nesting level
# expand() walks is checked on its own text.
SUB_DECODERS = ("base64 -d", "base64 --decode", "xxd -r", "certutil -decode")
SUB_FETCHERS = ("curl", "wget", "iwr", "invoke-webrequest", "irm")
SUB_RUNNER = re.compile(r"(?is)^(?:eval\b.*|(?:\S*/)?(?:sh|bash)\s+(?:-\w+\s+)*-\w*c\w*\b.*)$")
RUN_SUBSTITUTION = "a substitution that decodes or fetches the text a shell runs"


def _run_substitution(command: str, inner: str, ps: bool, out: "Expanded") -> None:
    """Fail closed on B1: unread for push_gate, unread_code for the hooks that read code."""
    low = inner.lower()
    if not (any(n in low for n in SUB_DECODERS + SUB_FETCHERS) or ("openssl" in low and " -d" in low)):
        return
    forms = ["$(" + inner + ")"] + ([] if ps else ["`" + inner + "`"])
    for form in forms:
        for m in re.finditer(re.escape(form), command):
            seg = re.split(r"[;&|\n]", command[:m.start()])[-1]
            seg = re.sub(r"""['"]""", "", seg).strip()
            # In PowerShell a `$(…)` command word prints its value; only the executors run it there.
            if (not seg and not ps) or SUB_RUNNER.match(seg):
                if RUN_SUBSTITUTION not in out.unread:
                    out.unread.append(RUN_SUBSTITUTION)
                    out.unread_code.append(RUN_SUBSTITUTION)
                return


def _executor_words(seg: str, toks: list[str]) -> list[str]:
    """The words on a segment that may run a shell text. A `cd` folder is a place, not a program (a
    folder named `dash`, observation 0410), and a word a plain reader or printer only reads is no
    program either (observation 0377's plain_args); everything else counts, as before."""
    if cd_target(seg):
        return []
    plain = plain_args(toks)
    return [t for k, t in enumerate(toks) if not (plain and plain[0] <= k < plain[1])
            and (prog(t) in EXECUTORS or t.lower() in EXECUTORS)]


# Observation 0414: a file a line only names is data, not a script it runs. The words before which a
# variable or a quoted word is run, not read.
RUN_PREV = {"&", ".", "source", "iex", "invoke-expression", "start-process", "saps", "-file", "-f", "-command",
            "-c", "/c", "/k", "-e", "--eval", "-exec", "-execdir", "-ok", "-okdir", "eval", "exec", "xargs",
            "sudo", "doas", "env", "nohup", "time", "command", "-encodedcommand", "-ec", "call", "start",
            "invoke-command", "icm", "-scriptblock", "parallel"}
SCRIPT_VAR = re.compile(r'"?\$(?:\{([A-Za-z_]\w*)\}|([A-Za-z_]\w*))"?')


def literal_var(tok: str, segs: list[str], upto: int) -> str | None:
    """The literal value a bash variable word (`$S`, `"${S}"`) holds when segment `upto` runs: the last
    plain `S=value` (or `export S=value`) before it, with no `$`, substitution, glob or space in the value.
    None when the line sets it any other way (read, for, declare, a second non-literal assignment)."""
    m = SCRIPT_VAR.fullmatch(tok)
    if not m:
        return None
    name = m.group(1) or m.group(2)
    setter = re.compile(r"(?<![\w$])(?:read|for|select|declare|local|typeset|mapfile|readarray|getopts|let|unset)"
                        r"\b[^;|&\n]*?(?<![\w$])" + name + r"\b")
    other = re.compile(r"(?<![\w$])" + name + r"\+?=|\$\{" + name + r":?[=?+-]")
    val = None
    for k, s in enumerate(segs):
        if setter.search(s):
            return None
        if k >= upto:
            continue
        lit = re.fullmatch(r"\s*(?:export\s+)?" + name + r"=(\S+)\s*", s)
        if lit and not re.search(r"[$`(){}*?\[\]]", lit.group(1)):
            val = unquote(lit.group(1))
            val = os.path.expanduser(val) if val.startswith("~") else val
        elif other.search(s):
            return None
    return val


def runs_variable(text: str, ps: bool, resolved=lambda tok, k: False) -> bool:
    """True when the text runs something it holds in a variable or argument (`bash $f`, `& $x`,
    `pwsh -File $f`, `"$1"` as a bash command word). A PowerShell variable as a command word only prints;
    the loop variable of `foreach ($f in …)` is a name, not a run. `resolved(tok, segment index)` names
    variables the line set to a literal, which do not count."""
    segs = [s for s, _ in split_ops(text, escapes=not ps)]
    for si, seg in enumerate(segs):
        if cd_target(seg):
            continue
        toks = tokens(seg)
        for k, t in enumerate(toks):
            if not re.match(r"""^["'(]?(?:\$|%[A-Za-z_])""", t) or re.match(r"^\(?\$?[A-Za-z_][\w:]*\s*=", t):
                continue
            if resolved(t, si):
                continue
            prev = toks[k - 1] if k else ""
            p = prog(prev) if prev else ""
            if (k == 0 and not ps) or unquote(prev).lower() in RUN_PREV or \
                    (p and p != "foreach" and (p in RUNS or p in EXECUTORS)):
                return True
    return False


def _script_arg(toks: list[str], k: int, cwd: str, segs: list[str], si: int) -> bool:
    """True when toks[k] is an argument handed to a script file that a shell or interpreter on this
    segment runs, and that script runs none of its arguments or variables (observation 0414): the script
    reads the word as data. A word before the script, after a code flag, or after another launcher is
    not one."""
    for i in range(k):
        p = prog(toks[i])
        if p not in RUNS:
            continue
        j, s = i + 1, None
        while j < k:
            w = unquote(toks[j]).lower()
            if p in PS and w in ("-file", "-f"):
                s = j + 1
                break
            if w in CODE_FLAGS or w in ("-command", "-encodedcommand", "-ec", "-m", "-"):
                return False
            if not toks[j].startswith("-"):
                s = j
                break
            j += 1
        if s is None or s >= k or any(prog(t) in RUNS or prog(t) in EXECUTORS for t in toks[s + 1:k]):
            return False
        path = literal_var(toks[s], segs, si) or unquote(toks[s])
        if SCRIPT_VAR.fullmatch(path) or not os.path.isfile(resolve(path, cwd)):
            return False
        text = read_small(resolve(path, cwd))
        return text is not None and not runs_variable(text, bool(re.search(r"(?i)\.ps[md]?1$", path)))
    return False


def _data_word(toks: list[str], k: int, ps: bool, cwd: str, segs: list[str], si: int, command: str) -> bool:
    """A quoted word the line only hands on as data (observation 0414): an argument to a script it runs
    (_script_arg), or an item of a PowerShell `foreach (… in …)` list on a line that runs no variable."""
    if _script_arg(toks, k, cwd, segs, si):
        return True
    return ps and k > 0 and unquote(toks[k - 1]).lower() == "in" and \
        any(prog(t) in ("foreach", "for") for t in toks[:k]) and not runs_variable(command, ps)


# ------------------------------------------------------------ data, not commands (B1: 0382, 0392, 0435)
# Words a command stores, prints or hands to an interpreter as code are not words the shell runs. A quoted
# heredoc (`<<'EOF'`, `<<"EOF"`) is not expanded by the shell, so its body is one of three things:
#   code    - the reader is an interpreter (python -, node, perl ...): the body is its program, read as
#             inline code (Expanded.code), never as shell lines;
#   message - the reader is git or gh (a commit, tag or PR text), or cat/tee inside a `$(…)` that is a
#             git or gh argument (`gh pr create --body "$(cat <<'EOF' …)"`): stored text, read by no rule;
#   data    - the reader is cat or tee at the top of a command: not parsed as shell, but still seen by
#             the content-word scans (a go-live or Hyper-V word written into a script stays refused).
# Anything else keeps the old reading: an unquoted heredoc (the shell expands `$(…)` in it), a body piped
# on (`cat <<'EOF' | bash`), a shell or unknown reader, and a cat inside a substitution that is run or
# kept (`eval "$(cat <<'EOF' …)"`, `x=$(cat <<'EOF' …)`). An interpreter's `-c`/`-e` argument is read
# with bash's quoting (a `\"` inside double quotes stays inside), so its words never split into shell
# words (`… \"git push origin main\" + nl` is not a `+` refspec).
HEREDOC_MARK = re.compile(r"(?<!<)<<(-?)\s*(['\"]?)([A-Za-z_]\w*)\2")
MESSAGE_READERS = {"git", "gh"}
TEXT_READERS = {"cat", "tee"}
MESSAGE_FLAGS = {"-m", "--message", "-b", "--body", "-t", "--title", "--notes"}
MESSAGE_SUBS = {"commit", "tag", "notes", "merge", "stash"}


def bash_unquote(word: str) -> str:
    """A shell word with bash's quote removal: '…' literal, "…" with \\" \\\\ \\$ \\` unescaped."""
    out, i, quote = [], 0, None
    while i < len(word):
        ch = word[i]
        if quote == "'":
            if ch == "'":
                quote = None
            else:
                out.append(ch)
        elif ch == "\\" and i + 1 < len(word) and (quote is None or word[i + 1] in "\"\\$`"):
            out.append(word[i + 1])
            i += 1
        elif quote == '"':
            if ch == '"':
                quote = None
            else:
                out.append(ch)
        elif ch in "'\"":
            quote = ch
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def shell_words(text: str) -> list[list[tuple[int, int]]]:
    """Bash words as (start, end) spans, grouped by simple command (split on ; | & and newlines outside
    quotes). Comments are skipped; a backslash escapes as bash does (observation 0410)."""
    segs, cur, i, n = [], [], 0, len(text)
    while i < n:
        ch = text[i]
        if ch in " \t\r":
            i += 1
            continue
        if ch in ";|&\n":
            if cur:
                segs.append(cur)
            cur = []
            i += 1
            continue
        if ch == "#" and i in comment_starts(text, False):
            end = text.find("\n", i)
            i = n if end < 0 else end
            continue
        start, quote = i, None
        while i < n:
            ch = text[i]
            if quote == "'":
                if ch == "'":
                    quote = None
            elif ch == "\\" and i + 1 < n and (quote in (None, "$'") or text[i + 1] in "\"\\$`"):
                i += 2
                continue
            elif quote:
                if ch == quote[-1]:
                    quote = None
            elif ch in "'\"":
                quote = "$'" if ch == "'" and i > start and text[i - 1] == "$" and text[i - 2:i - 1] != "\\" else ch
            elif ch in " \t\r;|&\n":
                break
            i += 1
        cur.append((start, i))
    if cur:
        segs.append(cur)
    return segs


def substitutes(word: str) -> bool:
    """True when bash runs part of the word before the program sees it: a `$(` or backtick outside
    single quotes (a double-quoted `-c` program or message is expanded first)."""
    i, quote = 0, None
    while i < len(word):
        ch = word[i]
        if quote == "'":
            if ch == "'":
                quote = None
        elif ch == "\\":
            i += 2
            continue
        elif ch == "`" or word.startswith("$(", i):
            return True
        elif ch == '"':
            quote = None if quote == '"' else '"'
        elif ch == "'" and quote is None:
            quote = "'"
        i += 1
    return False


def _program_index(words: list[str]) -> int | None:
    k = 0  # `+=` is left out on purpose: awk_view would then blank more, and more would pass
    while k < len(words):
        w = words[k]
        if re.match(r"^[A-Za-z_]\w*=", w) or prog(w) in LAUNCHERS or (k and (w.startswith("-") or COUNT_ARG.match(w))):
            k += 1
            continue
        return k
    return None


def awk_view(text: str) -> str:
    """The text with `&&` blanked inside an awk program that is one single-quoted word: awk's own "and", not the
    shell's (`awk '$1 && $2' f`). A program that can start a process (system, a pipe) is left as it stands."""
    if "awk" not in text or "&&" not in text:
        return text
    out = list(text)
    for seg in shell_words(text):
        words = [text[a:b] for a, b in seg]
        k = _program_index(words)
        if k is None or prog(words[k]) not in ("awk", "gawk", "mawk"):
            continue
        for (a, b), w in zip(seg[k + 1:], words[k + 1:]):
            if re.fullmatch(r"'[^']*'", w) and not re.search(r"system|getline|@", w) and "|" not in w.replace("||", ""):
                out[a:b] = w.replace("&&", "  ")
    return "".join(out)


def _value_spans(text: str, ps: bool) -> list[tuple[int, int, str]]:
    """(start, end, kind) of word spans that are data: an interpreter's code argument ("code") and a
    literal message value of git commit/tag/notes or gh ("message"; `$` or a backtick inside double
    quotes keeps it, since that part runs)."""
    if ps:
        return []
    spans = []
    for seg in shell_words(text):
        words = [text[a:b] for a, b in seg]
        k = _program_index(words)
        if k is None:
            continue
        p = prog(words[k])
        if p in INTERPRETERS:
            flag = next((j for j in range(k + 1, len(words)) if words[j] in CODE_FLAGS), None)
            if flag is not None and flag + 1 < len(words) and not substitutes(words[flag + 1]):
                a, b = seg[flag + 1]
                spans.append((a, b, "code"))
            continue
        if p not in MESSAGE_READERS:
            continue
        j = k + 1
        while j < len(words) and words[j].startswith("-"):
            j += 2 if words[j] in ("-C", "-c") else 1
        if p == "git" and (j >= len(words) or words[j] not in MESSAGE_SUBS):
            continue
        if p == "gh" and j < len(words) and words[j] == "alias":
            continue
        for m in range(j, len(words) - 1):
            w = words[m]
            nxt = words[m + 1]
            if w in MESSAGE_FLAGS and not substitutes(nxt):
                a, b = seg[m + 1]
                spans.append((a, b, "message"))
    return spans


def code_args(text: str, ps: bool = False) -> list[str]:
    """The code each interpreter `-c`/`-e` on the text runs, unquoted the way bash does it."""
    return [bash_unquote(text[a:b]) for a, b, kind in _value_spans(text, ps) if kind == "code"]


class _Enclosing:
    """The simple command each heredoc marker of a text belongs to, read once from marker to marker."""

    def __init__(self, text: str) -> None:
        self.text, self.i, self.quote = text, 0, None
        # [start of the current simple command, opener, where the command before the opener starts, where the
        # opener stands, quote state outside it, the innermost `$(` or backtick up to here]
        self.stack: list[list] = [[0, None, 0, 0, None, None]]

    def upto(self, end: int) -> tuple[slice, slice | None]:
        """(the simple command that a marker at `end` belongs to, the text before the `$(` or backtick it sits in,
        or None at the top level). Quotes, `$(`, `(` and backticks are tracked; a separator restarts."""
        text, stack, quote, i = self.text, self.stack, self.quote, self.i

        def enter(opener: str, width: int) -> None:
            level = [i + width, opener, stack[-1][0], i, quote, stack[-1][5]]
            level[5] = level[5] if opener == "(" else level
            stack.append(level)

        while i < end:
            ch = text[i]
            if quote == "'":
                if ch == "'":
                    quote = None
            elif ch == "\\":
                i += 2
                continue
            elif text.startswith("$(", i, end):  # a substitution opens a new quoting context, inside "…" too
                enter("$(", 2)
                quote = None
                i += 2
                continue
            elif ch == "`":
                if stack[-1][1] == "`":
                    quote = stack.pop()[4]
                else:
                    enter("`", 1)
                    quote = None
            elif quote == '"':
                if ch == '"':
                    quote = None
            elif ch in "'\"":
                quote = ch
            elif ch == "(":
                enter("(", 1)
            elif ch == ")" and len(stack) > 1:
                quote = stack.pop()[4]
            elif ch in ";|&\n":
                stack[-1][0] = i + 1
            i += 1
        self.quote, self.i = quote, i
        owner = stack[-1][5]
        return slice(stack[-1][0], end), owner and slice(owner[2], owner[3])


GIT_STDIN_FILE = {"-F-", "--file=-", "--file=/dev/stdin", "-F/dev/stdin"}


def _git_reads_message(words: list[str]) -> bool:
    """git commit, tag or notes reading its message from stdin (`-F -`, `--file=-`, `-F /dev/stdin`): the
    only git heredoc that is a message (observation 0381). `git log <<'EOF'` keeps the shell reading."""
    plain = [unquote(w) for w in words]
    j = 1
    while j < len(plain) and plain[j].startswith("-"):
        j += 2 if plain[j] in ("-C", "-c") else 1
    if j >= len(plain) or plain[j] not in ("commit", "tag", "notes"):
        return False
    rest = plain[j + 1:]
    # a short cluster of flags that take no value, ending in F (`-qF -`, `-aF-`), reads stdin too (0392)
    rest = [re.sub(r"^-[aqvsnepz]+F", "-F", t) for t in rest]
    return any(t in GIT_STDIN_FILE or (t in ("-F", "--file") and k + 1 < len(rest) and rest[k + 1] in ("-", "/dev/stdin"))
               for k, t in enumerate(rest))


def heredoc_kinds(text: str) -> list[tuple[int, int, str, str]]:
    """(first body line, end line, kind, reader) for each quoted heredoc on the text whose body is code,
    a message or data (see above). Line numbers index text.split("\\n"). Kind `unread`: the commands in front of
    the marks are too long to read for each mark, so the body is read as code and as shell text."""
    lines, out, i = text.split("\n"), [], 0
    spare, frames, begins = 8 * len(text) + 50_000, _Enclosing(text), 0
    ends = LineIndex(lines)
    while i < len(lines):
        line, begin = lines[i], begins
        marks = list(HEREDOC_MARK.finditer(line))
        i += 1
        begins += len(line) + 1
        if not marks:
            continue
        j = i
        for m in marks:  # the bodies follow one after another, in marker order
            start = j
            j = ends.find(m.group(3), j)
            if j >= len(lines):
                return out  # no end line: the rest stays shell text
            at, outer = frames.upto(begin + m.start())
            spare -= at.stop - at.start + len(line) - m.end() + (outer.stop - outer.start if outer else 0)
            if spare < 0:
                out.append((start, j, "unread", ""))
                j += 1
                continue
            cmd, owner, after = text[at], text[outer] if outer else None, line[m.end():]
            words = [w for w in tokens(cmd)]
            k = _program_index(words) if words else None
            reader = prog(words[k]) if k is not None else ""
            piped = bool(re.match(r"^[^;&|]*\|(?!\|)", re.sub(r"'[^']*'|\"[^\"]*\"", "", after)))
            kind = ""
            if m.group(2) and not piped:
                if reader in INTERPRETERS:
                    kind = "code"
                elif reader == "gh" and "alias" not in words or reader == "git" and _git_reads_message(words):
                    kind = "message"
                elif reader in TEXT_READERS:
                    if owner is None:
                        kind = "data"
                    else:
                        ow = tokens(re.sub(r"""['"]""", " ", owner))
                        ok = _program_index(ow) if ow else None
                        if ok is not None and prog(ow[ok]) in MESSAGE_READERS:
                            kind = "message"
            if kind:
                out.append((start, j, kind, reader))
            j += 1
        begins += sum(map(len, lines[i:j])) + j - i
        i = j
    return out


def data_view(text: str, ps: bool = False, kinds: tuple[str, ...] = ("code", "message", "data")) -> str:
    """The text with the bodies of these heredoc kinds blanked (line count kept) and, for "code" and
    "message", the interpreter code arguments and literal message values replaced by ''."""
    if ps or ("<<" not in text and not re.search(r"(?i)python|py\b|node|perl|ruby|php|git|gh", text)):
        return text
    lines = text.split("\n")
    for a, b, kind, _ in heredoc_kinds(text):
        if kind in kinds:
            for n in range(a, b):
                lines[n] = ""
    text = "\n".join(lines)
    for a, b, kind in sorted(_value_spans(text, ps), reverse=True):
        if kind in kinds:
            text = text[:a] + "''" + text[b:]
    return text


# ------------------------------------------------------------ stored or printed, not run (observation 0392)
# Words a command stores or prints are not words it runs. The content-word rules (push_gate's "names push",
# golive_block's go-live hint, hyperv_lock's VM hint, heredoc_guard's substitution scan) read a view of the
# line in which literal data is blanked; the parse that finds a real push, request or VM call still reads
# the full text. Blanked, as spaces inside the quotes (length and line count kept, so segments still line up):
#   prose_view   - an inert quoted argument of a printer or searcher (echo, printf, Write-Output, grep, rg,
#                  Select-String ...) at the top of the line, whose pipeline runs only printers, searchers
#                  and sinks (head, sort, Select-Object ...) and writes no file; a literal git commit/tag/
#                  notes `-m` value and a gh `--body`/`--title` value under the same terms. Then, only on a
#                  line that runs no stored text (stored_run): an inert string after `return` or `throw`,
#                  and an inert element of a literal array (`@('a', 'b')`, `a=('x' 'y')`).
#   literal_view - for the substitution scan: the content of every single-quoted argument of a printer or
#                  searcher (or a git/gh message value) at the top of the line whose pipeline feeds no
#                  runner (a backtick there is a character, not a command), and the body of a quoted
#                  heredoc that heredoc_kinds names code, message or data.
# Fail closed: a string assigned to a variable is never blanked, so `$a = "..."; & $g $a` still names what
# it runs; neither is anything inside a substitution, a pipe into a runner, or a redirect (`echo 'x' > f`,
# `>&3`). stored_run (a variable, splat or opaque run: `& $g $a`, `iex $a`, `bash -c "$a"`, `eval`, `@a`)
# turns the return and array rules off for the whole line.
PRINTERS = {"echo", "printf", "write-output", "write-host", "write", "write-information", "write-verbose",
            "write-warning", "write-error", "write-debug"}
SEARCHERS = {"grep", "egrep", "fgrep", "rg", "ag", "ack", "findstr", "select-string", "sls"}
PROSE_SINKS = {"head", "tail", "wc", "sort", "uniq", "cut", "tr", "column", "nl", "less", "more", "select-object",
               "select", "measure-object", "measure", "format-table", "ft", "format-list", "fl", "out-null",
               "out-string", "out-host", "sort-object", "get-unique"}
SAFE_REDIRECT = re.compile(r"""(?i)^(?:\d|&|\*)?>>?(?:&[12]|/dev/null|\$null|nul)$""")
RETURN_BEFORE = re.compile(r"(?i)(?:^|[\s{;(])(?:return|throw)\s+$")
STORED_RUN_WORDS = {"eval", "iex", "invoke-expression", "source", "invoke-command", "icm", "start-process",
                    "saps", "xargs", "parallel"}
SPLAT = re.compile(r"(?<![\w@$`])@[A-Za-z_]\w*")


class _Layout:
    def __init__(self):
        self.segs: list[tuple[int, int, str]] = []   # depth-0 simple commands: (start, end, separator after)
        self.quotes: list[tuple[int, int, str, str]] = []  # (content start, end, quote char, frame at open)
        self.breaks: set[int] = set()                # depth-0 blanks outside quotes: where words split
        self.bodies: list[tuple[int, int]] = []      # heredoc bodies as (first line, end line)
        self.ok = True                               # False: a quote or frame left open, read nothing


def _layout(text: str, ps: bool) -> _Layout:
    """One pass over the line, the way bash (or PowerShell) reads quotes, escapes, comments, `$( )`,
    `( )`, `{ }`, backticks and heredoc bodies. Separators split segments only at depth 0."""
    lay = _Layout()
    if ps and re.search(r"@['\"][ \t]*$", text, re.M):
        lay.ok = False  # a PowerShell here-string: its quotes are not read here
        return lay
    typed = text
    if ps:
        text = re.sub(r"<#.*?(?:#>|\Z)", lambda m: m.group(0).replace("#", " "), text, flags=re.S)
    n, i, quote, stack, start = len(text), 0, None, [], 0
    heredocs: list[str] = []
    lines, begins = text.split("\n"), []  # cut once, and where each line begins
    ends = LineIndex(lines)
    for line in lines:
        begins.append(begins[-1] + len(lines[len(begins) - 1]) + 1 if begins else 0)
    qstart, qframe = 0, ""
    while i < n:
        ch = text[i]
        if quote == "'":
            if ch == "'":
                if ps and text.startswith("''", i):
                    i += 2
                    continue
                lay.quotes.append((qstart, i, "'", qframe))
                quote = None
            i += 1
            continue
        if quote == '"':
            if (not ps and ch == "\\") or (ps and ch == "`"):
                i += 2
                continue
            if ch == '"':
                lay.quotes.append((qstart, i, '"', qframe))
                quote = None
            elif text.startswith("$(", i):
                stack.append(("sub", quote, qstart, qframe))
                quote = None
                i += 2
                continue
            elif ch == "`" and not ps:
                stack.append(("bt", quote, qstart, qframe))
                quote = None
            i += 1
            continue
        # outside quotes
        if (not ps and ch == "\\") or (ps and ch == "`"):
            i += 2
            continue
        if ch == "#" and i in comment_starts(typed, ps):
            end = text.find("\n", i)
            i = n if end < 0 else end
            continue
        if ch == "'" and not ps and i and text[i - 1] == "$":  # ANSI-C $'...': escapes, never inert
            m = re.compile(r"(?:\\.|[^'\\])*'", re.S).match(text, i + 1)
            if not m:
                lay.ok = False
                return lay
            i = m.end()
            continue
        if ch in "'\"":
            quote, qstart, qframe = ch, i + 1, (stack[-1][0] if stack else "")
            i += 1
            continue
        if not ps and text.startswith("<<", i) and not text.startswith("<<<", i) and (i == 0 or text[i - 1] != "<"):
            m = HEREDOC_MARK.match(text, i)
            if m:
                heredocs.append(m.group(3))
                i = m.end()
                continue
        if ch == "`" and not ps:
            if stack and stack[-1][0] == "bt":
                _, quote, qstart, qframe = stack.pop()
            else:
                stack.append(("bt", None, 0, ""))
            i += 1
            continue
        if text.startswith(("$(", "<(", ">("), i) or (ps and text.startswith("@(", i)):
            stack.append(("array" if text[i] == "@" else "sub", None, 0, ""))
            i += 2
            continue
        if ch == "(":
            array = not ps and i > 0 and text[i - 1] == "=" and re.search(r"[A-Za-z_]\w*\+?=$", text[max(0, i - 200):i])
            stack.append(("array" if array else "paren", None, 0, ""))
            i += 1
            continue
        if ch == "{":
            stack.append(("brace", None, 0, ""))
            i += 1
            continue
        if stack and ((ch == "}" and stack[-1][0] == "brace") or (ch == ")" and stack[-1][0] in ("sub", "paren", "array"))):
            _, quote, qstart, qframe = stack.pop()
            i += 1
            continue
        if not stack and ch in " \t\r":
            lay.breaks.add(i)
        if ch == "\n" and heredocs:
            if not stack:
                lay.segs.append((start, i, "\n"))
            j = bisect.bisect_left(begins, i + 1)
            for name in heredocs:
                a = j
                j = ends.find(name, j)
                if j >= len(lines):
                    lay.ok = False
                    return lay
                lay.bodies.append((a, j))
                j += 1
            heredocs = []
            i = begins[j] if j < len(lines) else n + 1
            if not stack:
                start = i
            continue
        if not stack:
            sep = ""
            if text.startswith(("&&", "||"), i):
                sep = text[i:i + 2]
            elif ch in ";|\n":
                sep = ch
            if sep:
                lay.segs.append((start, i, sep))
                i += len(sep)
                start = i
                continue
        i += 1
    if quote or stack or heredocs:
        lay.ok = False
        return lay
    lay.segs.append((start, n, ""))
    lay.segs = [(a, b, s) for a, b, s in lay.segs if text[a:b].strip()]
    return lay


def _seg_words(text: str, lay: _Layout, a: int, b: int) -> list[tuple[int, int]]:
    """Word spans of the depth-0 segment text[a:b]: split only at depth-0 blanks outside quotes."""
    words, cur = [], None
    for k in range(a, b):
        if k in lay.breaks:
            if cur is not None:
                words.append((cur, k))
                cur = None
        elif cur is None:
            cur = k
    if cur is not None:
        words.append((cur, b))
    return words


def _inert(text: str, q: tuple[int, int, str, str], ps: bool) -> bool:
    """A quoted span the shell expands nothing in: single quotes, or double quotes with no `$`, backtick
    (or, in bash, backslash) inside."""
    a, b, ch, _ = q
    if ch == "'":
        return True
    body = text[a:b]
    return not re.search(r"[$`]" if ps else r"[$`\\]", body)


def _blank(chars: list[str], a: int, b: int) -> None:
    for k in range(a, b):
        if chars[k] != "\n":
            chars[k] = " "


def _redirects(word: str) -> bool:
    """True when the word (quotes removed) redirects output anywhere but null or the other std stream."""
    bare = re.sub(r"'[^']*'|\"[^\"]*\"", "", word)
    return ">" in bare and not SAFE_REDIRECT.match(bare)


def _message_values(words: list[str]) -> list[int]:
    """Indexes of the words that are a git commit/tag/notes/merge/stash or gh message value."""
    if not words:
        return []
    p = prog(words[0])
    out, j = [], 1
    if p == "git":
        while j < len(words) and words[j].startswith("-"):
            j += 2 if words[j] in ("-C", "-c") else 1
        if j >= len(words) or unquote(words[j]) not in MESSAGE_SUBS:
            return []
    elif p == "gh":
        if len(words) > 1 and unquote(words[1]) == "alias":
            return []
    else:
        return []
    for k in range(j, len(words)):
        w = words[k]
        # `-m`, `--message` and the like, or a git short-flag cluster that ends in m (`-am`, `-qm`)
        if (w in MESSAGE_FLAGS or (p == "git" and re.fullmatch(r"-[A-Za-z]+m", w))) and k + 1 < len(words):
            out.append(k + 1)
        elif re.match(r"^(?:-m|--message=|--body=|--title=)['\"]", w):
            out.append(k)
    return out


def _prose_group_ok(text: str, lay: _Layout, group: list[tuple[int, int, str]]) -> bool:
    """Every stage of the pipeline prints, searches, sends a message or is a sink, and none writes a file."""
    for a, b, _ in group:
        words = [text[x:y] for x, y in _seg_words(text, lay, a, b)]
        if not words or any(_redirects(w) for w in words):
            return False
        p = prog(words[0])
        if word(words[0]) == "\x00" or not (p in PRINTERS or p in SEARCHERS or p in PROSE_SINKS
                                              or _message_values(words) or p in ("git", "gh")):
            return False
    return True


def stored_run(text: str, ps: bool = False) -> bool:
    """True when the line may run text it holds: a variable or argument run (runs_variable), an opaque run
    (`& $x`, `iex $x`, `[scriptblock]::Create`), a PowerShell splat (`git @a`), or eval, source, xargs and
    the like anywhere on it. The return and array rules of prose_view stay off on such a line."""
    try:
        if runs_variable(text, ps) or OPAQUE.search(text) or (ps and SPLAT.search(text)):
            return True
        return any(prog(t) in STORED_RUN_WORDS for s in segments(text, ps) for t in tokens(s))
    except Exception:
        return True


def _both_ways(view):
    """A view of a text whose quotes plain counting misreads blanks only what it blanks in the calm text too."""
    @functools.wraps(view)
    def read(text: str, ps: bool = False) -> str:
        out = view(text, ps)
        calm = calm_text(text, ps) if out != text else ""
        if not calm:
            return out
        return "".join(o if o == t or c != q else t for t, o, q, c in zip(text, out, calm, view(calm, ps)))
    return read


@_both_ways
def prose_view(text: str, ps: bool = False) -> str:
    """The text with stored and printed data blanked for content-word rules (see the block above)."""
    lay = _layout(text, ps)
    if not lay.ok or not lay.quotes:
        return text
    chars = list(text)
    by_start = {q[0] - 1: q for q in lay.quotes}
    groups, cur = [], []
    for seg in lay.segs:
        cur.append(seg)
        if seg[2] != "|":
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    for group in groups:
        if not _prose_group_ok(text, lay, group):
            continue
        for a, b, _ in group:
            spans = _seg_words(text, lay, a, b)
            words = [text[x:y] for x, y in spans]
            p = prog(words[0])
            picks = range(1, len(words)) if (p in PRINTERS or p in SEARCHERS) else _message_values(words)
            for k in picks:
                x, y = spans[k]
                for qa in range(x, y):
                    q = by_start.get(qa)
                    if q and q[1] == y - 1 and _inert(text, q, ps) and \
                            (qa == x or re.fullmatch(r"-m|--message=|--body=|--title=", text[x:qa])):
                        _blank(chars, q[0], q[1])
                        break
    if not stored_run(text, ps):
        for q in lay.quotes:
            if not _inert(text, q, ps):
                continue
            k = q[0] - 1  # only the word in front of the quote counts, not its whole line
            while k and text[k - 1] != "\n" and text[k - 1].isspace():
                k -= 1
            if q[3] == "array" or RETURN_BEFORE.search(text[max(0, k - 8):q[0] - 1].rpartition("\n")[2]):
                _blank(chars, q[0], q[1])
    return "".join(chars)


@_both_ways
def literal_view(text: str, ps: bool = False) -> str:
    """The text with literal content blanked for the substitution scan: single-quoted words of a printer,
    searcher, git or gh segment at the top of the line whose pipeline feeds no runner, and the bodies of
    quoted heredocs that heredoc_kinds names code, message or data (see the block above)."""
    lay = _layout(text, ps)
    chars = list(text)
    if not ps and "<<" in text:
        lines = text.split("\n")
        offsets = [0]
        for line in lines:
            offsets.append(offsets[-1] + len(line) + 1)
        for a, b, kind, _ in heredoc_kinds(text):
            if kind != "unread":
                _blank(chars, offsets[a], offsets[b])
    if not lay.ok:
        return "".join(chars)
    by_start = {q[0] - 1: q for q in lay.quotes}
    groups, cur = [], []
    for seg in lay.segs:
        cur.append(seg)
        if seg[2] != "|":
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    for group in groups:
        heads = [prog(text[a:b].split()[0]) if text[a:b].split() else "" for a, b, _ in group]
        if any(h in RUNS or h in EXECUTORS for h in heads[1:]):
            continue
        for (a, b, _), head in zip(group, heads):
            if not (head in PLAIN_PROGS or head in PRINTERS or head in SEARCHERS or head in ("git", "gh")):
                continue
            spans = _seg_words(text, lay, a, b)
            # git and gh: message values only (`git -c 'alias.x=!…'` runs its value)
            picks = _message_values([text[x:y] for x, y in spans]) if head in ("git", "gh") else range(1, len(spans))
            for k in picks:
                x, y = spans[k]
                q = by_start.get(x)
                if q and q[2] == "'" and q[1] == y - 1:
                    _blank(chars, q[0], q[1])
    return "".join(chars)


# Audit REV12-05: a group fed by a pipe (`cat x.sh | { true; python --version; bash; }`) hands its input to
# every command in it, so a shell further on may run a file that was read before the group.
GROUP_ENDS = {"{": "}", "(": ")", "if": "fi", "while": "done", "until": "done", "for": "done", "select": "done",
              "case": "esac"}
STARTS_COMMAND = {"then", "do", "else", "elif", "!", "time", "&"}
NOT_BARE = re.compile(r"""\\.|\$\{\w+\}|\{\}|'[^']*'|"(?:\\.|[^"\\])*\"""")
UNSEEN = "\x00"  # stands among a group's files for a pipe whose text the hook cannot read
PIPED_UNSEEN = "a script piped into a shell from a source the hook cannot read"


def opens_command(toks: list[str], k: int) -> bool:
    """True when toks[k], itself where a command word may stand, is a bracket or a reserved word with a command
    behind it (`{ ./x.sh; }`, `then ./x.sh`): the command word is the next one (audit REV13-01)."""
    return not toks[k].strip("({!") or toks[k] in STARTS_COMMAND or toks[k] in ("if", "while", "until") or \
        toks[k] == "-p" and k > 0 and toks[k - 1] == "time"


def trap_text(toks: list[str]) -> int:
    """The place of the quoted text a segment's `trap` runs (`trap 'rm -f a' EXIT`), 0 without one. It alone is
    read as a command: a script with a `trap` line has other quoted words that are only data."""
    k = next((k for k in range(len(toks)) if not opens_command(toks, k)), 0)
    if not toks or prog(toks[k]) != "trap":
        return 0
    k += 1 + (toks[k + 1:k + 2] == ["--"])
    return k if k < len(toks) and len(toks[k]) > 2 and toks[k][0] == toks[k][-1] and toks[k][0] in "'\"" else 0


def group_step(seg: str, stack: list[tuple[str, list[str], list[bool]]], live: list[str]) -> tuple[list[str], list[bool]]:
    """(the files that feed the groups the segment stands in, the runners of the groups that end in it).
    `stack` holds each open group's end word, all files that reach it, and one entry for each program in it
    that runs its standard input (True for an interpreter), `live` the files read earlier in this pipeline.
    An end closes only the group it belongs to, and a bracket next to a quote closes none: a group left open
    is read too long, never too short."""
    bare = NOT_BARE.sub("q", seg)
    fed, lead = stack[-1][1] if stack else [], True
    ended: list[bool] = []
    for n, w in enumerate(re.findall(r"[(){}]|[^\s(){}]+", bare)):
        if w in "({" or lead and w in GROUP_ENDS:
            fed = fed + live if lead and live else fed
            stack.append((GROUP_ENDS[w], fed, []))
        elif stack and w == stack[-1][0] and (bare == seg if w == ")" else n == 0):
            ended += stack.pop()[2]
        lead = w in GROUP_ENDS or lead and w in STARTS_COMMAND
    return fed, ended


# ------------------------------------------------------------ the words around a program (audit REV19)
# A program may stand behind assignments, redirections and launchers with options of their own, and its script
# behind options that take a value. A word stepped over wrongly hides what the line runs. The tables name the
# short options that take the next word as their value; every other short option stands alone.
LAUNCH_SHORT = {"sudo": "CDghpRrTtUu", "doas": "Cu", "env": "Cu", "nice": "n", "ionice": "cnpPu", "timeout": "ks",
                "stdbuf": "eio", "chrt": "DPT", "strace": "abeEIoOpPsSuX", "time": "fo", "exec": "a", "xargs": "adEILnPs",
                "flock": "Ew", "watch": "nq", "wsl": "du", "runuser": "cugGsTw"}
LAUNCH_LONG = {"--user", "--group", "--host", "--prompt", "--chdir", "--chroot", "--role", "--type", "--close-from",
               "--other-user", "--command-timeout", "--unset", "--adjustment", "--class", "--classdata", "--kill-after",
               "--signal", "--input", "--output", "--error", "--interval", "--wait", "--timeout", "--arg-file",
               "--delimiter", "--max-lines", "--max-args", "--max-procs", "--max-chars", "--distribution", "--cd"}
LAUNCH_WORD = {"timeout", "flock", "chrt", "taskset", "chroot"}  # one word of their own before the program
TEXT_LAUNCHERS = {"su", "script", "runuser", "flock"}  # `su -c ./x.sh`: they run the word behind -c
# Start-Process and kin: the program stands behind these parameters, the others take a value.
PS_STARTERS = {"start-process", "saps", "start", "start-job", "sajb", "start-threadjob", "invoke-command", "icm"}
PS_BARE = re.compile(r"(?i)-(?:f|sc|li|wa|no|pa|as|use|lo)")
STARTERS = LAUNCHERS | LAUNCH_WORD | PS_STARTERS | {"wsl", "cmd", "watch", "coproc", "trap", "eval", "iex",
                                                   "invoke-expression", "runuser", "unshare", "entr", "nodemon",
                                                   "watchexec"}
SCRIPT_SHORT = {**dict.fromkeys(("python", "python3", "pythonw", "py"), "WX"), "node": "Cr", "perl": "I", "ruby": "Ir",
                "php": "cd"}
SCRIPT_LONG = {"--rcfile", "--init-file", "--require", "--import", "--loader", "--experimental-loader", "--env-file",
               "--conditions"}
STDIN_NAMES = {"-", "/dev/stdin", "/dev/fd/0", "/proc/self/fd/0"}
# The option that hands an interpreter its program on the line, behind other short ones too (`-uc`, `-lane`). Group 1
# is a program glued to it (`-c'print(1)'`); else the next word is the program.
CODE_OPTION = {**dict.fromkeys(("python", "python3", "pythonw", "py"), re.compile(r"(?s)-[bBdEhiIOPqRsSuvVx]*c(.*)")),
               "node": re.compile(r"(?s)(?:-e|-pe?|--eval|--print)(?:=(.*))?"),
               "perl": re.compile(r"(?s)-[acnpsStTuUwWXl\d]*[eE](.*)"), "ruby": re.compile(r"(?s)-[acnplswUW\d]*e(.*)"),
               "php": re.compile(r"(?s)(?:-r|--run)(.*)")}
QUOTED_PART = re.compile(r"""\\.|'[^']*'|"[^"]*\"""")
REDIRECT = re.compile(r"(?s)^(\d*|&|\*)(<<<|<<-?|<>|[<>]&|>>|>\||[<>](?!\())(.*)$")
GLUED_REDIRECT = re.compile(r"""(?s)^([^\s<>'"\\$`()&=]*[^\s\d<>'"\\$`()&=][^\s<>'"\\$`()&=]*)([<>].*)$""")
GLUED_VALUE = re.compile(r"(?s)^(\$[\w:.{}]+)([-+*/%]?=)(.+)$")


class Words:
    """A segment's words without its redirections. `at` holds each word's place in the tokens, `inputs` the files
    that feed standard input (`< x.sh`), `texts` the here-strings, `doc` whether a heredoc or here-string does. A
    substitution of several words (`<(cat x.sh)`) is one word, and a redirection glued to a word (`bash<x.sh`)
    is cut off."""

    def __init__(self, toks: list[str], ps: bool = False):
        self.words: list[str] = []
        self.at: list[int] = []
        self.inputs: list[str] = []
        self.texts: list[str] = []
        self.doc = False
        self.plain = not any(c in t for t in toks for c in ("<", ">", "$(", "`", "@(")) and \
            not (ps and any(GLUED_VALUE.match(t) for t in toks))
        if self.plain:
            self.words, self.at = toks, list(range(len(toks)))
            return
        k = 0
        while k < len(toks):
            first, t = k, toks[k]
            k += 1
            glued = GLUED_REDIRECT.match(t) or ps and GLUED_VALUE.match(t)
            while glued:
                self._add(glued.group(1), first)
                if glued.re is GLUED_VALUE:
                    self._add(glued.group(2), first)
                t = glued.group(glued.lastindex)
                glued = GLUED_REDIRECT.match(t) if glued.re is GLUED_VALUE else None
            m = REDIRECT.match(t)
            if m and not m.group(3) and k < len(toks):
                t = toks[k]
                k += 1
            elif m:
                t = m.group(3)
            bare = QUOTED_PART.sub("", t)
            depth = bare.count("(") - bare.count(")") if re.search(r"[$<>@]\(", bare) else 0
            tick = 0 if ps else bare.count("`") & 1
            parts = [t]
            while (depth > 0 or tick) and k < len(toks):
                bare = QUOTED_PART.sub("", toks[k])
                depth += bare.count("(") - bare.count(")")
                tick ^= 0 if ps else bare.count("`") & 1
                parts.append(toks[k])
                k += 1
            t = " ".join(parts)
            if not m:
                self._add(t, first)
            elif m.group(1) in ("", "0") and m.group(2) in ("<", "<>"):
                self.inputs.append(t)
            elif m.group(2).startswith("<<"):
                self.doc = True
                self.texts += [t] if m.group(2) == "<<<" else []

    def _add(self, t: str, place: int) -> None:
        self.words.append(t)
        self.at.append(place)


def behind_launcher(toks: list[str], k: int) -> int:
    """Where the command begins that the launcher toks[k] starts: past its options, their values and, for
    `timeout 5` and kin, its own word. len(toks) when it starts none (`command -v bash`)."""
    name = prog(toks[k])
    short, own = LAUNCH_SHORT.get(name, ""), name in LAUNCH_WORD
    k += 1
    while k < len(toks):
        t = unquote(toks[k])
        if name in PS_STARTERS and (t.startswith("-") or not t):
            k += 1 if not t or PS_BARE.match(t) else 2
        elif name == "command" and re.match(r"-p*[vV]", t):
            return len(toks)
        elif name == "cmd" and re.fullmatch(r"//?[A-Za-z](?::\w+)?", t):
            k += 1
        elif t.startswith("--"):
            k += 2 if t in LAUNCH_LONG else 1
        elif t.startswith("-") and len(t) > 1:
            valued = next((n for n, c in enumerate(t) if n and c in short), 0)
            k += 2 if valued == len(t) - 1 else 1
        elif own or COUNT_ARG.match(t):
            own = False
            k += 1
        else:
            return k
    return k


def command_places(toks: list[str], ps: bool = False) -> dict[int, bool]:
    """Every word of a segment (Words) that is run as a command, as far as text can show it. False for one
    behind xargs or parallel, which keep standard input for themselves."""
    starts = [0] + after_values(toks)
    for k, t in enumerate(toks):
        if t in ("{", "(") or t.endswith("&") or t in ("-exec", "-execdir", "-ok", "-okdir") or \
                t in ("-c", "--command") and any(prog(q) in TEXT_LAUNCHERS for q in toks[max(0, k - 8):k]):
            starts.append(k + 1)
        elif ps and (t in ("=", "+=", "return") or t[:1] in ("(", "{")):
            v = k + (t[:1] not in ("(", "{"))  # `$x = .\run.ps1` runs it, `$x = '.\run.ps1'` stores its name
            if v < len(toks) and toks[v].lstrip("({")[:1] not in ("", "'", '"', "$", "@"):
                starts.append(v)
    found: dict[int, bool] = {}
    walked: set[int] = set()  # no word is stepped over twice, however many starts there are
    for at in starts:
        fed = True
        while at < len(toks) and at not in walked:
            walked.add(at)
            p = prog(toks[at])
            if ASSIGNS.match(toks[at]):
                at += 1
            elif p in STARTERS or p == "parallel":
                fed = fed and p not in ("xargs", "parallel")
                at = behind_launcher(toks, at)
                if p == "trap" and toks[at:at + 1] and toks[at][0] in "'\"":
                    break  # a text, read on its own (trap_text)
            elif opens_command(toks, at):
                at += 1
            else:
                found[at] = fed
                break
    return found


def command_words(toks: list[str], ps: bool = False) -> set[int]:
    """The places in toks of every word that is run as a command."""
    w = Words(toks, ps)
    return {w.at[k] for k in command_places(w.words, ps)}


def script_word(p: str, rest: list[str]) -> str:
    """The script file named behind the shell or interpreter p: the first word past its options and their values.
    "" when p reads its standard input: no such word, `-`, `/dev/stdin`, or a shell's `-s`."""
    shell, k = p in SHELLS, 0
    while k < len(rest):
        t = unquote(rest[k])
        if t == "--" or shell and t == "-":
            k += 1
            break
        if t in STDIN_NAMES or len(t) < 2 or t[0] != "-" and not (shell and t[0] == "+"):
            break
        if t.startswith("--"):
            k += t in SCRIPT_LONG
        elif shell and "s" in t:
            return ""  # what follows are the script's arguments
        elif shell:
            k += "o" in t or "O" in t
        else:
            k += next((n for n, c in enumerate(t) if n and c in SCRIPT_SHORT.get(p, "")), 0) == len(t) - 1
        k += 1
    name = rest[k] if k < len(rest) else ""
    return "" if unquote(name) in STDIN_NAMES else name


def code_options(p: str, rest: list[str]) -> list[tuple[int, str, str]]:
    """(place, word, program) for each option behind the interpreter p that hands it a program on the line; the word
    is "" when none follows. Past the script's name only the plain `-c`, `-e`, `--eval` and `-r` count."""
    found, k, past, valued = [], 0, False, SCRIPT_SHORT.get(p, "")  # `node -r dotenv x.js`: this -r loads a module
    while k < len(rest):
        w = rest[k]
        t = bash_unquote(w) if re.match(r"['\"]?-", w) else ""
        m = CODE_OPTION[p].fullmatch(t) if t and not past else None
        if m or w in CODE_FLAGS and w[1:] not in valued:
            glued = m.group(1) if m else ""
            word = w if glued else rest[k + 1] if k + 1 < len(rest) else ""
            found.append((k, word, glued or unquote(word)))
            k += 0 if glued else 1
        elif t in ("", "-"):
            past = True
        elif t in SCRIPT_LONG or t[1:2] != "-" and next((n for n, c in enumerate(t) if n and c in valued), 0) == len(t) - 1:
            k += 1
        k += 1
    return found


def _spoken(text: str) -> list[str]:
    """What a printer's words say with their quotes taken off, and again with `\\n` and kin as the blanks they print."""
    said = bash_unquote(text)
    return [said, re.sub(r"\\[abefnrtv]", "\n", text)] if "\\" in text else [said]


def _bodies_of(seg: str, bodies: dict[str, list[str]]) -> list[str]:
    """The heredoc bodies whose marks stand in this segment, each one once."""
    return [b for word in dict.fromkeys(m.group(3) for m in HEREDOC_MARK.finditer(seg)) for b in bodies.get(word, [])]


def _open_bodies(command: str) -> dict[str, list[str]]:
    """The body of each heredoc on the text by its end word; one with no end line runs to the end."""
    found: dict[str, list[str]] = {}
    lines, i = command.split("\n"), 0
    while i < len(lines):
        marks = list(HEREDOC_MARK.finditer(lines[i]))
        i += 1
        for m in marks:
            start = i
            while i < len(lines) and lines[i].strip() != m.group(3):
                i += 1
            found.setdefault(m.group(3), []).append("\n".join(lines[start:i]))
            i += 1
    return found


def _handed(script: str, line: Words, own: list[str], said: list[str]) -> list[str]:
    """An interpreter's program that stands on the line without a `-c`: what `<(echo '…')` prints, a here-string, the
    body of its own heredoc (`own`), and what the pipe before it prints (`said`)."""
    subs = [t for t in ([script] if script else line.inputs) if t.startswith("<(")]
    fed = [s for t in subs for s in _spoken(t[2:].removesuffix(")"))]
    return fed if script else fed + [bash_unquote(t) for t in line.texts] + own + said


def script_name(tok: str, ps: bool = False) -> str:
    """A command word without the brackets around it: `(./x.sh)`, `./x.sh)`, PowerShell's `[void](.\\x.ps1)`."""
    name = re.sub(r"^\[[\w.,\[\]]+\](?=\()", "", tok) if ps else tok  # one block: it holds brackets, so `[a][b]` too
    name = name.lstrip("&({" if ps else "&(")
    return name if "(" in name else name.rstrip(")}" if ps else ")")


SUBSTITUTED = re.compile(r"""["']?(?:[$<]\(|`)""")
# A substitution that only reads files: `$(cat x.sh)`, `<(cat x.sh)`, `$(< x.sh)`, PowerShell's `(gc x.ps1 -Raw)`.
READS_FILES = re.compile(r"""(?is)[$<]?[(`]\s*(?:(?:cat|type|gc|get-content|head|tail)\s([^()`;|&]*)|<\s*([^()`;|&<]+))[)`]""")


FETCHED = re.compile(r"""(?i)[(`|;&{=\s](?:curl|wget|iwr|irm|invoke-webrequest|invoke-restmethod)(?:\.exe)?\s"""
                     r"""|\.download(?:string|data)\b|base64\s+(?:-d|--decode)\b|xxd\s+-r\b|certutil\s+-decode\b""")


def fetches(text: str, ps: bool) -> bool:
    """True when a substitution in the text (in PowerShell any bracket) downloads or decodes what it brings. One
    that a segment cuts off is read to the end; single quotes hold no substitution."""
    text = re.sub(r"'[^']*'", "''", text)
    parts = [] if ps else text.split("`")[1::2]
    openers = re.compile(r"\(" if ps else r"[$<]\(")
    m = openers.search(text)
    while m:
        depth, k = 1, m.end()
        while k < len(text) and depth:
            depth += {"(": 1, ")": -1}.get(text[k], 0)
            k += 1
        parts.append(text[m.end():k])
        m = openers.search(text, k)
    return any(FETCHED.search(" " + part) for part in parts)


def _run_text(tok: str, cur: str, depth: int, out: Expanded, ps: bool, shell: bool = True) -> None:
    """Read what a substitution brings into a text that is run: the files it reads (`eval "$(cat x.sh)"`,
    `. <(cat x.sh)`). One that downloads or decodes the text never shows it."""
    for m in READS_FILES.finditer(tok):
        for t in tokens(m.group(1) or m.group(2)):
            path = os.path.normcase(os.path.abspath(resolve(t, cur)))
            if not t.startswith("-") and (path in out.written or os.path.isfile(path)):
                _run_file(t, cur, depth, out, shell)
    if RUN_SUBSTITUTION not in out.unread and fetches(tok, ps):
        out.unread.append(RUN_SUBSTITUTION)
        out.unread_code.append(RUN_SUBSTITUTION)


def started_words(rest: list[str]) -> list[str]:
    """The arguments that Start-Process hands its program, as words: `-ArgumentList '-File x.ps1'`."""
    k = next((k + 1 for k, t in enumerate(rest) if re.fullmatch(r"(?i)-a(?:rg\w*)?", t)), 0)
    end = next((j for j in range(k, len(rest)) if rest[j].startswith("-")), len(rest))
    return [w for t in rest[k:end] for w in re.split(r"[\s,'\"()@]+", t) if w]


def _run_powershell(rest: list[str], cur: str, depth: int, out: Expanded, ps: bool) -> bool:
    """Read what pwsh or powershell runs behind its options: a script file, or a command written as words. True
    when it runs its standard input. A quoted command was read with the segment's quoted words."""
    k = 0
    while k < len(rest):
        t = unquote(rest[k])
        n = t.lstrip("-/").lower() if t[:1] == "-" or re.fullmatch(r"/[A-Za-z]+", t) else ""
        if is_encoded_flag(rest[k]):
            if k + 1 >= len(rest):
                raise Unparseable("an -EncodedCommand with no value")
            expand(decode_ps(rest[k + 1]), cur, depth + 1, out, True)
            k += 2
        elif n and "file".startswith(n):
            if k + 1 < len(rest) and rest[k + 1] != "-":
                _run_file(rest[k + 1], cur, depth, out, shell=True)
                return False
            return True
        elif n and not "command".startswith(n):
            number = n[0] == "v" and k + 1 < len(rest) and rest[k + 1][:1].isdigit()  # powershell -Version 5.1
            if n[0] in "vh?" and not number:
                return False  # it prints its version or its help
            k += 2 if number or re.match(r"ex|ep$|confi|cu|inp|if$|o|se|w|ps", n) else 1
        else:
            text = rest[k + bool(n):]
            if not text or text == ["-"] or t == "-":
                return True
            _inline_code(" ".join(unquote(w) for w in text), out)
            _run_text(text[0], cur, depth, out, ps)
            for a, b in zip(text, text[1:]):  # behind an option this walk does not know
                if is_encoded_flag(a):
                    expand(decode_ps(b), cur, depth + 1, out, True)
                elif a.lower() in ("-file", "-f"):
                    _run_file(b, cur, depth, out, shell=True)
            if text[0][:1] not in ("'", '"') and any(SHELL_FILE.search(unquote(script_name(w, True))) for w in text):
                if SHELL_FILE.search(unquote(script_name(text[0], True))):
                    _run_file(script_name(text[0], True), cur, depth, out, shell=True)
                else:
                    expand(" ".join(text), cur, depth + 1, out, True)
            return False
    return True


ANSI_CHAR = re.compile(r"(?s)\\(?:x([0-9a-fA-F]{1,2})|u([0-9a-fA-F]{1,4})|U([0-9a-fA-F]{1,6})|([0-7]{1,3})|(.))")


def _ansi_char(m: re.Match) -> str:
    code = next((int(g, 8 if k == 3 else 16) for k, g in enumerate(m.groups()[:4]) if g), None)
    if code is None:
        return {"n": "\n", "t": "\t", "r": "\r"}.get(m.group(5), " " if m.group(5) in "abeEfv" else m.group(5))
    return chr(code) if code < 0x110000 else " "


def _as_handed(word: str) -> str:
    """The text a program gets for a bash word that holds an escaped quote or a `$'…'`; "" for any other word."""
    if "$'" in word:  # quotes first: in `"eval \$'a\\nb'"` the `$'` is text, and eval decodes it one level down
        return _end_word(word)
    return bash_unquote(word) if '\\"' in word and '"' in re.sub(r"(?s)\\.", "", word) else ""


def handed_words(command: str) -> list[tuple[list[str], int, str]]:
    """(the words of its command, its place there, the text its program gets) for each bash word with an escaped
    quote or a `$'…'` (`bash -c "echo \\"a\\"; …"`). tokens() ends such a word at the first `\\"`, so its rest was
    read as words, not as commands."""
    if "\\" not in command or '\\"' not in command and "$'" not in command:
        return []
    lines = [[command[a:b] for a, b in spans] for spans in shell_words(command)]
    found = [(words, k, _as_handed(word)) for words in lines for k, word in enumerate(words)]
    return [(words, k, text) for words, k, text in found if text.strip() and text != words[k][1:-1]]


def _read_escaped(command: str, cwd: str, depth: int, out: Expanded, segs: list[str], toks_all: list[list[str]]) -> None:
    """Read each of the handed_words() that a runner on the line, or a `trap`, may run."""
    handed = handed_words(command)
    runner = bool(handed) and any(_executor_words(s, toks) for s, toks in zip(segs, toks_all))
    inner_ps = any(prog(t) in PS or prog(t) in STDIN_EVAL for toks in toks_all for t in toks)
    for words, k, inner in handed:
        if runner or prog(words[0]) == "trap":
            files = out.files
            out.files = files and not _data_word(words, k, False, cwd, segs, len(segs), command)
            try:
                expand(inner, cwd, depth + 1, out, inner_ps, handed=bool(SUBSTITUTED.match(inner.lstrip())))
            finally:
                out.files = files


def expand(command: str, cwd: str = "", depth: int = 0, out: Expanded | None = None,
           ps: bool | None = None, files: bool = True, exact: bool = False, handed: bool = False,
           calmed: bool = False) -> Expanded:
    """Every shell text and code body the command runs, as far as text can show it. `ps` says the
    text is PowerShell (None: the event's tool); `files=False` reads no file from disk; `handed` says the
    text is a quoted word that begins with a substitution, read by its caller where it runs. `exact=True`
    also works out the text that printf, echo, cat, head, tail, sed line ranges, tee and a one-file
    copy write, so a script written that way is checked as the script (unit GOLIVEHOOK); a hook that
    leaves it off keeps refusing those writes as hidden."""
    if out is None:
        out = Expanded()
        out.files = files
        out.exact = exact
    if depth > MAX_DEPTH:
        if out.deep_soft:  # observation 0789: the caller judges the unparsed text itself; the line reads on
            out.deep.append((command, cwd))
            return out
        raise Unparseable(f"commands nested more than {MAX_DEPTH} levels deep", script=(out.running or [""])[0],
                          depth=depth)
    check_budget()
    ps = is_powershell() if ps is None else ps
    counted = "" if calmed else plain_text(command, ps)
    command = real_marks(join_lines(command, ps), ps)
    calm = "" if calmed else calm_text(command, ps)
    walked = () if calmed else shell_reading(command, bool(ps)).inner
    top, begun = len(out.shells), (dict(out.written), dict(out.derived)) if calm or counted else None
    if not ps and "<<" in command:
        lines = command.split("\n")
        for a, b, kind, _ in heredoc_kinds(command):
            if kind in ("code", "unread"):
                body = "\n".join(lines[a:b])
                out.code.append((body, ""))
                _inline_code(body, out)
    for code in code_args(command, ps):
        out.code.append((code, ""))
        _inline_code(code, out)
    # The content-word scans see data bodies (cat/tee) but not messages or code; the parse sees none.
    out.shells.append((data_view(command, ps, ("code", "message")), cwd))
    out.shell_ps.append(bool(ps))
    command = data_view(command, ps)
    m = OPAQUE.search(command if ps else awk_view(command))
    if m:
        shown = re.split(r"[;|\n]", command[m.start():m.end() + 24].strip(" ;|\n"))[0]
        out.opaque.append(f"a command built or invoked at run time (`{clip(shown, 40)}`)")
    try:
        inners = substitutions(command)
    except Unparseable as exc:
        exc.scripts = list(out.running)
        raise
    more = [t for t in walked if t.strip() and t not in inners]  # read in full by the walk, cut short by its brackets
    for inner in inners:
        _run_substitution(command, inner, ps, out)
        expand(inner, cwd, depth + 1, out, ps)
    more_from = len(out.shells)
    for inner in more:
        _run_substitution(command, inner, ps, out)
        expand(inner, cwd, depth + 1, out, ps)
    more_to = len(out.shells)
    ops = split_ops(command, escapes=not ps, ps=ps)
    segs = [s for s, _ in ops]
    toks_all = [tokens(s) for s in segs]
    traps = {} if ps else {si: k for si, toks in enumerate(toks_all) for k in [trap_text(toks)] if k}
    for si, k in traps.items():
        expand(toks_all[si][k][1:-1], cwd, depth + 1, out, False)
    if any(_executor_words(s, toks) for s, toks in zip(segs, toks_all)):
        inner_ps = ps or any(prog(t) in PS or prog(t) in STDIN_EVAL for toks in toks_all for t in toks)
        for si, toks in enumerate(toks_all):
            for k, t in enumerate(toks):
                m = QUOTED_VALUE.match(t)  # alias gp='…', a NAME='…' handed on to a runner
                if m:
                    expand(m.group(2), cwd, depth + 1, out, inner_ps)
                if len(t) > 2 and t[0] == t[-1] and t[0] in "'\"" and traps.get(si) != k:
                    inner = t[1:-1]
                    data = out.files and _data_word(toks, k, ps, cwd, segs, si, command)
                    if inner.strip().startswith("$") and not inner.strip().startswith("$(") and not data:
                        out.opaque.append("a shell handed a variable to run")
                    if data:  # still read for the words it holds, but no file it names is read (0414)
                        out.files = False
                        try:
                            expand(inner, cwd, depth + 1, out, inner_ps)
                        finally:
                            out.files = True
                    else:
                        expand(inner, cwd, depth + 1, out, inner_ps,
                               handed=t[0] == '"' and bool(SUBSTITUTED.match(inner.lstrip())))
    whole_from = len(out.shells)
    if not ps:
        _read_escaped(command, cwd, depth, out, segs, toks_all)
    whole_to = len(out.shells)
    cur, piped_files, prev_sep, prev_vis, prev_printed = cwd, [], "", False, None
    bodies = _open_bodies(command) if "<<" in command and not ps else {}
    said: list[str] = []  # what the line prints up to here: an interpreter behind a pipe may run it
    live: list[str] = []  # the part of piped_files read in this pipeline: only that can feed a runner
    groups: list[tuple[str, list[str], list[bool]]] = []
    for si, ((seg, sep), toks) in enumerate(zip(ops, toks_all)):

        def lit(tok: str, si: int = si) -> str:
            """A script path held in a variable the line set to a literal (observation 0414)."""
            return (None if ps else literal_var(tok, segs, si)) or tok

        if prev_sep != "|":
            live = []
        # A group behind a pipe whose text is neither in a file the hook reads nor plain on the line.
        dark = [UNSEEN] if prev_sep == "|" and not live and not prev_vis else []
        group_fed, ended = group_step(seg, groups, live or dark) if out.files else ([], [])
        target = cd_target(seg)
        if target:
            cur = resolve(target, cur)
            prev_sep, prev_vis = sep, False
            continue
        if ps:
            _built_string_run(seg, segs, out)
        progs = [prog(t) for t in toks]
        vis = _visible(seg, toks, progs)
        fed = prev_printed if prev_sep == "|" and out.exact else None  # the exact text piped in
        printed = None
        if out.files:
            if prev_sep != "|":
                printed = sed_derive(toks, progs, cur, out.written)
                if printed is None and out.exact:
                    printed = printed_text(toks, progs, cur, out, bool(ps))
                if printed is None and out.sandbox_sed:
                    printed = sed_sandboxed(toks, progs, cur, out, bool(ps))
            elif progs and progs[0] == "tee":
                printed = fed
            copied = copy_derive(toks, progs, cur, out) if out.exact else None
            for path, hidden, kind in _write_kinds(seg, toks, progs, prev_sep == "|" and prev_vis, vis):
                key = os.path.normcase(os.path.abspath(resolve(path, cur)))
                text = None
                if kind == "copy" and copied is not None:
                    key, text = copied
                    hidden = False  # the source's text, or text plain on this line
                elif kind == "out" or kind == "tee":
                    text = printed if kind == "out" else fed
                elif kind in ("append", "tee-append"):
                    add = printed if kind == "append" else fed
                    if add is not None:
                        if key in out.written:
                            base = out.derived.get(key) if out.written[key] is False else None
                        else:
                            base, why = read_script(resolve(path, cur))
                            base = None if why else (base or "")
                        text = None if base is None else base + add
                if text is not None:
                    out.derived[key], hidden = text, False
                elif key in out.derived:
                    # A later write replaces what the line derived for the file. An append the hook cannot
                    # work out lands on text that is not plain on the line: hidden (unit GOLIVEHOOK).
                    del out.derived[key]
                    hidden = hidden or kind in ("append", "tee-append")
                out.written[key] = out.written.get(key, False) or hidden
        line = Words(toks, bool(ps))
        words = line.words
        runs = progs if line.plain else [prog(t) for t in words]
        places = command_places(words, bool(ps))
        stdin_runner = False
        lead = next((k for k in range(len(words)) if not opens_command(words, k)), 0)  # the first command word
        plain = plain_args(toks) if any(p in RUNS for p in runs) else None
        starter = next((k for k, p in enumerate(runs) if p in PS_STARTERS), len(runs)) if ps else len(runs)

        def runs_script(name: str, at: int, shell: bool) -> bool:
            """Read the script a program at this place runs: the file it names, else the one `<` feeds it. True
            when it runs its standard input."""
            if name and not name.startswith("<("):
                _run_file(script_name(lit(name), bool(ps)), cur, depth, out, shell)
            for t in [name] if name else line.inputs + line.texts:
                _run_text(t, cur, depth, out, bool(ps), shell)
            for t in [] if name else line.inputs:
                if not t.startswith("<(") and unquote(t) != "/dev/null":
                    _run_file(lit(t), cur, depth, out, shell)
            return not name and not line.inputs and places.get(at, False)

        for i, p in enumerate(runs):
            if p not in RUNS:
                continue  # no O(n) copy per word on a long line (V-K8w F5)
            if plain and plain[0] <= line.at[i] < plain[1]:
                continue  # a word grep or echo reads, not a program it runs (observation 0377)
            rest = words[i + 1:]
            if "&" in rest and p not in PS:
                rest = rest[:rest.index("&")]
            while rest and rest[-1] in (")", "}", "&"):
                rest.pop()  # the end of the group the program stands in, no script it runs (REV12-05)
            if i > starter:
                rest = started_words(rest)
            reads = False
            if p in PS:
                reads = _run_powershell(rest, cur, depth, out, bool(ps)) and \
                    (runs_script("", i, True) or bool(rest) and not line.inputs)
            elif p in SHELLS and p != "cmd":
                script = script_word(p, rest)
                opts = rest[:rest.index(script)] if script in rest else rest
                # `docker run --entrypoint bash -v a:b image -c '…'`: no command word, so its options are not in order.
                text = next((k for k, t in enumerate(opts if i in places else rest) if re.match(r"-[^-]*c", t)), None)
                if text is not None:  # a quoted command was read with the segment's quoted words
                    for t in rest[text + 1:text + 2]:
                        if t[0] != "'":  # there the inner shell expands it: read as the quoted text it is
                            _run_text(t, cur, depth, out, bool(ps))
                        if SHELL_FILE.search(unquote(script_name(t, bool(ps)))):
                            runs_script(t, i, True)
                elif p != "wsl":
                    reads = runs_script(script, i, True)
            elif p == "cmd":
                after = [t for t in rest if not re.fullmatch(r"//?[ckqds]", t.lower())]
                if after and SHELL_FILE.search(unquote(after[0])):
                    _run_file(after[0], cur, depth, out, shell=True)
            elif p in ("source", ".") and i in places and rest and not re.fullmatch(r"\{[^{}]*\}", words[i]):
                # `{.}` is the replace string of parallel, no dot command
                reads = runs_script("" if unquote(rest[0]) in STDIN_NAMES else rest[0], i, True)
            elif p in STDIN_EVAL:
                reads = not rest
            elif p in INTERPRETERS:
                script = script_word(p, rest)
                opts = rest[:rest.index(script)] if script in rest else rest
                given = code_options(p, rest)
                flag = given[0][0] if given else None
                for _, word, text in given:
                    if word:
                        out.code.append((text, ""))
                        _inline_code(text, out)
                        _run_text(word, cur, depth, out, bool(ps), shell=False)
                if "-m" not in opts and (flag is None or script and flag >= len(opts)):
                    own = _bodies_of(seg, bodies)
                    for text in _handed(script, line, own, said if prev_sep == "|" else []):
                        out.code.append((text, ""))
                        _inline_code(text, out)
                    if prev_sep == "|" and not script:
                        said = []
                    reads = (runs_script(script, i, False) or not script and not line.inputs and rest == ["-"]) \
                        and not line.doc  # its own heredoc feeds it, no file read earlier on the line
            if reads:
                stdin_runner, lead = True, i if i in places else lead
            if p in INTERPRETERS:
                break
        # The command word: past `NAME=value` assignments, which set a variable and run nothing
        # (`S=x/new-observation.sh` alone, observation 0414; `FOO=1 ./run.sh` runs run.sh).
        text_from = next((k for k, p in enumerate(runs) if p == "eval" or p in STDIN_EVAL), len(runs))
        for at in places:
            if at > text_from:
                _run_text(" ".join(words[at:]), cur, depth, out, bool(ps))
            elif not ps and SUBSTITUTED.match(words[at]) and not (handed and si == at == 0):
                _run_text(words[at], cur, depth, out, False)
            first = script_name(words[at], bool(ps))
            if SHELL_FILE.search(unquote(first.strip())):
                _run_file(first, cur, depth, out, shell=True)
        for code in ended:  # `{ bash; } < x.sh`: the end of the group names what its programs read
            for t in line.inputs:
                _run_text(t, cur, depth, out, bool(ps), shell=not code)
                if not t.startswith("<("):
                    _run_file(lit(t), cur, depth, out, shell=not code)
        if runs == ["exec"]:
            piped_files = piped_files + [resolve(t, cur) for t in line.inputs]  # `exec < x.sh` feeds the rest
        if progs and progs[0] in READERS:
            shown = [resolve(t, cur) for t in toks[1:] if not t.startswith("-")]
            piped_files, live = piped_files + shown, live + shown
        elif stdin_runner and prev_sep != "|" and prints_version(words[lead:], cur, out):
            piped_files = piped_files if lead else []  # observations 0392, 0850: it is fed and runs nothing
        elif stdin_runner:
            code_runner = bool(runs) and runs[lead] in INTERPRETERS
            kept, piped_files = piped_files, live if lead else piped_files  # `then bash`: only a pipe feeds it
            # The pipe around the group feeds it, unless a nearer pipe or its own heredoc does.
            own = prev_sep == "|" or line.doc
            held = [] if own else [f for f in group_fed if f not in piped_files]
            for group in [] if own else groups:
                group[2].append(code_runner)
            if UNSEEN in held:
                (out.unread_code if code_runner else out.unread).append(PIPED_UNSEEN)
                held = [f for f in held if f != UNSEEN]
            if any(out.written.get(os.path.normcase(os.path.abspath(f))) for f in piped_files):
                piped_files = []  # copied or generated on this line: what is on disk now is not what runs
                prev_vis = False
            files = piped_files + held
            read = [read_script(f) for f in files] if out.files else []
            (out.unread_code if code_runner else out.unread).extend(why for _, why in read if why)
            texts = [t for t, _ in read]
            whole = out.files and all(t is not None for t in texts) and \
                not any(out.written.get(os.path.normcase(os.path.abspath(f))) for f in held)
            if files and whole:
                for f, t in zip(files, texts):
                    if code_runner:
                        out.code.append((t, f))
                    elif len(t) > BIG:
                        out.big.append(t)
                    else:
                        expand(t, cur, depth + 1, out, ps or bool(re.search(r"(?i)\.ps[md]?1$", f)))
            # A file read before this pipeline (`cat README.md; …`) is checked, but does not feed the shell, so it
            # does not stand for what does (observation 0392).
            if files and whole and live:
                pass
            elif (whole or not files) and (prev_sep != "|" or prev_vis):
                pass  # nothing piped in (a heredoc body is read on this line), or a plain echoed literal
            elif (whole or not files) and fed is not None:
                # `printf 'a\nb\n' | sh`: the exact text printed into the runner (unit GOLIVEHOOK).
                if code_runner:
                    out.code.append((fed, ""))
                elif len(fed) > BIG:
                    out.big.append(fed)
                else:
                    expand(fed, cur, depth + 1, out, ps)
            else:
                # What a decoder, a download or a variable pipes into a shell never shows. Unread, so
                # every hard-rule hook refuses whatever the line says (K8w2, beyond the verifier's list).
                (out.unread_code if code_runner else out.unread).append(PIPED_UNSEEN)
            piped_files = kept if lead else []
        said += _bodies_of(seg, bodies)
        if toks and (toks[0][:1] in "'\"@" or any(p in ECHOERS for p in progs)):
            said += _spoken(seg)
        prev_sep, prev_vis, prev_printed = sep, vis, printed
    bottom = len(out.shells)
    if more_to > more_from:
        out.again.append((more_from, more_to, top, bottom))
    if whole_to > whole_from:
        out.again.append((whole_from, whole_to, top, bottom))
    for other in (calm, counted):  # an odd quote that is only text hides commands from the reading above: read both
        if other:
            bottom = len(out.shells)
            out.written, out.derived = dict(begun[0]), dict(begun[1])
            expand(other, cwd, depth, out, ps, files, exact, handed, True)
            out.again.append((bottom, len(out.shells), top, len(out.shells)))
    return out


ECHOERS = {"echo", "printf", "write-output", "write-host", "write"}
COPIERS = {"cp", "mv", "install", "ln", "copy", "move", "copy-item", "cpi", "move-item", "mi", "scp", "rsync",
           "xcopy", "robocopy", "rename-item", "ren"}
FILE_WRITERS = {"set-content", "sc", "add-content", "ac", "out-file", "new-item", "ni", "curl", "wget",
                "invoke-webrequest", "iwr", "invoke-restmethod", "irm"}
OUT_FLAGS = {"-o", "--output", "--output-document", "-outfile", "-path", "-filepath", "-literalpath"}
REDIR_TARGET = re.compile(r"(?<![<>&\d-])\d*>>?\|?\s*([^\s;|&<>()]+)")


def _visible(seg: str, toks: list[str], progs: list[str]) -> bool:
    """True when what the segment prints is plain on this line: a heredoc or here-string, or echo, printf
    or a PowerShell string literal with no variable, substitution or escape sequence in it."""
    if "<<" in seg:
        return True
    if not toks or not (progs[0] in ECHOERS or toks[0][:1] in "'\""):
        return False
    return "\\" not in seg and "`" not in seg and not re.search(r"\$[\w({'\"]", re.sub(r"'[^']*'", "", seg))


def _writes(seg: str, toks: list[str], progs: list[str], fed_visibly: bool, vis: bool) -> list[tuple[str, bool]]:
    """(path, hidden) for each file the segment writes; hidden when its new content is not plain on the
    line (a copy, a download, a program's output), so the file on disk now is not what will run."""
    return [(path, hidden) for path, hidden, _ in _write_kinds(seg, toks, progs, fed_visibly, vis)]


def _write_kinds(seg: str, toks: list[str], progs: list[str], fed_visibly: bool,
                 vis: bool) -> list[tuple[str, bool, str]]:
    """_writes with how each file is written: "out" (stdout, `>` or `1>`), "append" (`>>` or `1>>`),
    "tee" or "tee-append" (tee's files), "copy" (a copier's target) or "other" (another stream, a
    download, a PowerShell writer). The kind says which derived text, if any, the file gets."""
    found = []
    blank = re.sub(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", " ", seg)
    for m in REDIR_TARGET.finditer(blank):
        t = m.group(1)
        if not (t.startswith("&") or t.lower() in ("/dev/null", "$null", "nul")):
            op = re.match(r"(\d*)(>>?)", m.group(0))
            kind = "other" if op.group(1) not in ("", "1") else ("append" if op.group(2) == ">>" else "out")
            found.append((t, not vis, kind))
    if not progs:
        return found
    p, args = progs[0], [unquote(t) for t in toks[1:] if not t.startswith("-")]
    if p == "tee":
        append = any(t in ("-a", "--append") for t in toks[1:])
        # A heredoc or here-string on tee's own segment feeds it from this line (unit GOLIVEHOOK).
        found += [(a, not (fed_visibly or "<<" in seg), "tee-append" if append else "tee")
                  for a in args if not re.match(r"^\d*[<>&]", a)]
    elif p in COPIERS and args:
        found.append((args[-1], True, "copy"))
    elif p in FILE_WRITERS:
        for k, t in enumerate(toks[1:], 1):
            name, _, val = t.partition("=")
            if name.lower() in OUT_FLAGS and (val or k + 1 < len(toks)):
                found.append((unquote(val or toks[k + 1]), True, "other"))
        if p in ("set-content", "sc", "add-content", "ac", "out-file") and args:
            found.append((args[0], True, "other"))
    return found


# Observation 0392: a script derived from a readable file by sed and run on the same line
# (`sed -e 's#a#b#' prior/x.py > x.py && python x.py`). Only plain `s` commands count: one per -e or
# script word, a literal delimiter, flags g and a number. sed's e, w, r, W and R commands and flags run or
# touch other files, and -i, -f, -n, -z or any other option, a second input, a pipe into sed, or a `$`,
# backtick or glob in the source keeps the file hidden.
# R1 must-fix 2 (run 2026-11-26-observer-wave): the hook checks what sed writes, so the substitutions are
# applied for real, and only where that is exact: a literal pattern (no regex character, no backslash) and a
# literal replacement (no `&`, no backslash). Checking the source and the replacement apart let
# `s/X/u/` on `git pXsh --force` pass. After the first redirection only plain output redirections may
# follow (an input file there was never read), and an append (`>>`) is never derived.
SED_SUB = re.compile(r"^s([^\\\n\w\s])((?:(?!\1)[^\n])*)\1((?:(?!\1)[^\n])*)\1([g0-9]*)$")
SED_FLAGS = {"-e", "--expression", "-E", "-r", "--regexp-extended", "--posix", "-u", "--unbuffered"}
SED_OUT = re.compile(r"^\d*>(?![>&])\|?(.*)$")


def _sed_literal(s: str, bad: set[str]) -> bool:
    return all(" " <= ch <= "~" and ch not in bad for ch in s)


def sed_derive(toks: list[str], progs: list[str], cwd: str, written: dict | None = None) -> str | None:
    """The exact text a literal sed substitution writes from one readable source file. None when the
    segment is anything else, or when the hook cannot be sure what sed writes."""
    if not toks or progs[0] != "sed":
        return None
    scripts, words, opts, i, explicit = [], [], set(), 1, False
    while i < len(toks):
        t = toks[i]
        if re.match(r"^\d*[<>&]", t):
            while i < len(toks):  # the redirections: plain output ones only, to the end of the segment
                t = toks[i]
                if re.match(r"^\d*>&\d+$", t):
                    i += 1
                    continue
                m = SED_OUT.match(t)
                if not m or (not m.group(1) and i + 1 >= len(toks)):
                    return None
                i += 1 if m.group(1) else 2
            break
        if t in ("-e", "--expression"):
            if i + 1 >= len(toks):
                return None
            scripts.append(unquote(toks[i + 1]))
            explicit, i = True, i + 2
            continue
        if t.startswith("--expression="):
            scripts.append(unquote(t.split("=", 1)[1]))
            explicit, i = True, i + 1
            continue
        if t.startswith("-"):
            if t not in SED_FLAGS:
                return None
            opts.add(t)
        else:
            words.append(t)
        i += 1
    if not explicit:  # with no -e, the first word is the script; with one, every word is an input file
        if not words:
            return None
        scripts.append(unquote(words.pop(0)))
    if not scripts or len(words) != 1 or re.search(r"[$`*?\[{~]", words[0]):
        return None
    subs = _sed_subs(scripts, bool(opts & {"-E", "-r", "--regexp-extended"}), "--posix" in opts)
    if subs is None:
        return None
    path = resolve(unquote(words[0]), cwd)
    if written is not None and os.path.normcase(os.path.abspath(path)) in written:
        return None  # this line writes the source first: its disk copy is stale
    text, why = read_script(path)
    if text is None or why:
        return None
    if any(not plain for *_, plain in subs) and not SED_TEXT.fullmatch(text):
        return None  # a regex over tabs and printable ASCII only: locales and line ends cannot differ
    return "\n".join(_sed_line(line, subs) for line in text.split("\n"))


# Observation 0824: a regex pattern is applied too, from a subset where Python's first match is the match
# GNU sed picks (leftmost-longest): characters, `.`, bracket lists (same-class ranges, a few [:class:]
# names), `*` and ERE `+ ?` (GNU BRE `\+ \?`) on one atom, `^` first and `$` last, `&` in the replacement.
# Anything else keeps the file hidden: groups, back-references, alternation, intervals, `\w` and other
# escapes, a pattern that can match nothing, and (for a regex) a source with other than tabs and
# printable ASCII. GNU BRE reads `*` first, `^` inside and `$` inside as literals; --posix does not, so
# those return None there.
SED_TEXT = re.compile(r"[\t\n -~]*")
SED_CLASSES = {"digit": "0-9", "alpha": "A-Za-z", "alnum": "0-9A-Za-z", "upper": "A-Z", "lower": "a-z",
               "xdigit": "0-9A-Fa-f", "blank": r" \t", "space": r" \t\n\r\f\v"}
SED_RANGES = ("0123456789", "abcdefghijklmnopqrstuvwxyz", "ABCDEFGHIJKLMNOPQRSTUVWXYZ")
SED_ESC = {False: set(".*[]^$\\/"), True: set(".*[]^$\\/+?(){}|")}


def _sed_bracket(pat: str, i: int) -> tuple[str, int] | None:
    """A bracket list at pat[i] == "[" as a Python class, and the index after it."""
    j, items, neg = i + 1, [], False
    if pat[j:j + 1] == "^":
        neg, j = True, j + 1
    first = True
    while True:
        if j >= len(pat):
            return None
        c = pat[j]
        if c == "]" and not first:
            return "[" + ("^" if neg else "") + "".join(items) + "]", j + 1
        first = False
        if c == "\\" or pat.startswith(("[.", "[="), j):
            return None
        if pat.startswith("[:", j):
            k = pat.find(":]", j + 2)
            if k < 0 or pat[j + 2:k] not in SED_CLASSES:
                return None
            items.append(SED_CLASSES[pat[j + 2:k]])
            j = k + 2
        elif j + 2 < len(pat) and pat[j + 1] == "-" and pat[j + 2] != "]":
            lo, hi = c, pat[j + 2]
            if lo > hi or not any(lo in r and hi in r for r in SED_RANGES):
                return None
            items.append(lo + "-" + hi)
            j += 3
        else:
            items.append(re.escape(c))
            j += 1


def _sed_regex(pat: str, ere: bool, posix: bool) -> tuple[str, bool] | None:
    """A sed pattern from the exact subset as (Python regex, plain: no regex construct at all), or None."""
    if not pat or not _sed_literal(pat, set()):
        return None
    atoms, i, start, end, plain = [], 0, False, False, True
    if pat[0] == "^":
        start, i, plain = True, 1, False
    while i < len(pat):
        c = pat[i]
        if c == "$" and i == len(pat) - 1:
            end, plain = True, False
        elif c == "\\":
            d = pat[i + 1:i + 2]
            if not ere and d in ("+", "?"):
                if posix or not atoms or atoms[-1][1]:
                    return None
                atoms[-1][1], plain = d, False
            elif d and d in SED_ESC[ere]:
                atoms.append([re.escape(d), ""])
            else:
                return None
            i += 1
        elif c == "*" or (ere and c in "+?"):
            if not atoms and not ere and not posix:
                atoms.append([re.escape(c), ""])  # GNU BRE: a leading `*` is a literal
            elif not atoms or atoms[-1][1]:
                return None
            else:
                atoms[-1][1], plain = c, False
        elif c == ".":
            atoms.append([".", ""])
            plain = False
        elif c == "[":
            got = _sed_bracket(pat, i)
            if got is None:
                return None
            atoms.append([got[0], ""])
            plain, i = False, got[1] - 1
        elif c in "^$":
            if ere or posix:
                return None
            atoms.append([re.escape(c), ""])  # GNU BRE: `^` inside and `$` inside are literals
        elif ere and c in "(){}|":
            return None
        else:
            atoms.append([re.escape(c), ""])
        i += 1
    if not atoms or all(q in ("*", "?") for _, q in atoms):
        return None  # it can match nothing, where sed and Python step on differently
    return ("\\A" if start else "") + "".join(a + q for a, q in atoms) + ("\\Z" if end else ""), plain


def _sed_rep(rep: str) -> list[str | None] | None:
    """A replacement as text parts, None standing for the match (`&`); only `\\&` and `\\\\` escapes."""
    parts, buf, i = [], [], 0
    if not _sed_literal(rep, set()):
        return None
    while i < len(rep):
        c = rep[i]
        if c == "\\":
            if rep[i + 1:i + 2] not in ("\\", "&"):
                return None
            buf.append(rep[i + 1])
            i += 2
            continue
        if c == "&":
            parts += ["".join(buf), None]
            buf = []
        else:
            buf.append(c)
        i += 1
    return parts + ["".join(buf)]


def _sed_subs(scripts: list[str], ere: bool, posix: bool) -> list[tuple] | None:
    """The `s` scripts as (regex, replacement parts, nth, every, plain), or None for anything else."""
    subs = []
    for s in scripts:
        m = SED_SUB.match(s.strip())
        flags = re.fullmatch(r"(g?)([1-9][0-9]*)?(g?)", m.group(4)) if m else None
        if not m or not flags or (flags.group(1) and flags.group(3)):
            return None
        rx, rep = _sed_regex(m.group(2), ere, posix), _sed_rep(m.group(3))
        if rx is None or rep is None:
            return None
        subs.append((re.compile(rx[0]), rep, int(flags.group(2) or 1), bool(flags.group(1) or flags.group(3)),
                     rx[1]))
    return subs


def sed_apply(scripts: list[str], ere: bool, line: str, posix: bool = False) -> str | None:
    """One line through sed `s` scripts, or None when a script is outside the exact subset."""
    subs = _sed_subs(scripts, ere, posix)
    return None if subs is None else _sed_line(line, subs)


def _sed_line(line: str, subs: list[tuple]) -> str:
    """One line through `s` commands in order: the nth match, or the nth and every later one with g. No
    pattern in the subset matches nothing, so each search goes on where the last match ended, as in sed."""
    for rx, rep, nth, every, _ in subs:
        out, pos, count = [], 0, 0
        for m in rx.finditer(line):
            count += 1
            if count < nth:
                continue
            out.append(line[pos:m.start()] + "".join(m.group(0) if p is None else p for p in rep))
            pos = m.end()
            if not every:
                break
        out.append(line[pos:])
        line = "".join(out)
    return line


# ------------------------------------------------------------ exact printed text (2026-12, unit GOLIVEHOOK)
# A line that writes a script and runs it is refused when the hook cannot see what the file will hold.
# Lanes hit that on harmless shapes whose text the hook can work out exactly: printf or `echo -e` with
# escapes, cat, head and tail of readable files, a line-address sed, a copy of a readable file, an append
# of any of those, and tee fed by one of them or by its own heredoc. Each derivation below gives the exact
# text, or None when anything is outside the modelled shape (a variable, a glob, an option it does not
# know, a source written hidden on this line, PowerShell, where printf and echo are other programs).
# The text is then checked as the script, so an escape-coded or copied name is read like a plain one.
BARE_WORD = re.compile(r"^[A-Za-z0-9_./:=,+@%-]*$")
PRINTF_ESC = {"\\": "\\", "a": "\a", "b": "\b", "e": "\x1b", "E": "\x1b", "f": "\f", "n": "\n", "r": "\r",
              "t": "\t", "v": "\v", '"': '"', "'": "'", "?": "?"}
ECHO_ESC = {"\\": "\\", "a": "\a", "b": "\b", "e": "\x1b", "E": "\x1b", "f": "\f", "n": "\n", "r": "\r",
            "t": "\t", "v": "\v"}
OCTAL = "01234567"
HEXDIGITS = "0123456789abcdefABCDEF"


def shell_word(tok: str) -> str | None:
    """The value bash gives one word: wholly single-quoted, wholly double-quoted with no `$` or backtick
    (the four escapes bash reads inside double quotes applied), or bare with no special character. None
    for anything else ($'…', a glob, a mixed word, a variable)."""
    if len(tok) >= 2 and tok[0] == tok[-1] == "'":
        body = tok[1:-1]
        return None if "'" in body else body
    if len(tok) >= 2 and tok[0] == tok[-1] == '"':
        out, i, body = [], 0, tok[1:-1]
        while i < len(body):
            ch = body[i]
            if ch in "$`\"":
                return None
            if ch == "\\" and i + 1 < len(body) and body[i + 1] in "$`\"\\":
                out.append(body[i + 1])
                i += 2
                continue
            out.append(ch)
            i += 1
        return "".join(out)
    return tok if BARE_WORD.match(tok) else None


def _escapes(s: str, table: dict[str, str], octal_zero: bool) -> str | None:
    """Backslash escapes as printf's format (octal_zero False: \\NNN) or echo -e and %b (octal_zero True:
    \\0NNN) read them. None on any escape outside the table, or \\c."""
    out, i = [], 0
    while i < len(s):
        ch = s[i]
        if ch != "\\":
            out.append(ch)
            i += 1
            continue
        if i + 1 >= len(s):
            return None
        nxt = s[i + 1]
        if nxt in table:
            out.append(table[nxt])
            i += 2
        elif nxt in OCTAL and (not octal_zero or nxt == "0"):
            j = i + 2 if octal_zero else i + 1
            k = j
            while k < len(s) and k < j + 3 and s[k] in OCTAL:
                k += 1
            out.append(chr(int(s[j:k] or "0", 8) & 0xFF))
            i = k
        elif nxt == "x" and i + 2 < len(s) and s[i + 2] in HEXDIGITS:
            k = i + 2
            while k < len(s) and k < i + 4 and s[k] in HEXDIGITS:
                k += 1
            out.append(chr(int(s[i + 2:k], 16)))
            i = k
        else:
            return None
    return "".join(out)


def _plain_args(toks: list[str]) -> list[str] | None:
    """The words after the program with the output redirections taken out. None on an input redirection
    or a heredoc (the segment reads text from elsewhere)."""
    args, i = [], 1
    while i < len(toks):
        t = toks[i]
        if re.match(r"^\d*>&\d+$|^\d*>&-$", t):
            i += 1
            continue
        m = re.match(r"^(?:\d*|&)>>?\|?(.*)$", t)
        if m:
            i += 1 if m.group(1) else 2
            continue
        if re.match(r"^\d*<", t):
            return None
        args.append(t)
        i += 1
    return args


def _printf_text(words: list[str]) -> str | None:
    if words and words[0] == "--":
        words = words[1:]
    if not words or words[0].startswith("-"):
        return None  # printf -v writes a variable, not stdout
    fmt, args = words[0], words[1:]
    out, ai = [], 0
    while True:
        used, i = False, 0
        while i < len(fmt):
            ch = fmt[i]
            if ch == "%":
                if i + 1 >= len(fmt):
                    return None
                conv = fmt[i + 1]
                i += 2
                if conv == "%":
                    out.append("%")
                    continue
                arg = args[ai] if ai < len(args) else None
                ai += 1
                used = True
                if conv == "s":
                    out.append(arg or "")
                elif conv == "b":
                    text = _escapes(arg or "", ECHO_ESC, True)
                    if text is None:
                        return None
                    out.append(text)
                elif conv in "di":
                    if arg is not None and not re.match(r"^-?\d+$", arg):
                        return None
                    out.append(str(int(arg or "0")))
                elif conv == "c":
                    out.append((arg or "")[:1])
                else:
                    return None  # a width, a flag, a float, %q: not modelled
            elif ch == "\\":
                k = i + 1
                if k < len(fmt) and fmt[k] in OCTAL:
                    k += 1
                    while k < len(fmt) and k < i + 4 and fmt[k] in OCTAL:
                        k += 1
                elif k < len(fmt) and fmt[k] == "x":
                    k += 1
                    while k < len(fmt) and k < i + 4 and fmt[k] in HEXDIGITS:
                        k += 1
                else:
                    k += 1
                text = _escapes(fmt[i:k], PRINTF_ESC, False)
                if text is None:
                    return None
                out.append(text)
                i = k
            else:
                out.append(ch)
                i += 1
        if not used or ai >= len(args):
            return "".join(out)


def _echo_text(words: list[str]) -> str | None:
    newline, esc, k = True, False, 0
    while k < len(words) and re.match(r"^-[neE]+$", words[k]):
        for f in words[k][1:]:
            if f == "n":
                newline = False
            else:
                esc = f == "e"
        k += 1
    text = " ".join(words[k:])
    if esc:
        text = _escapes(text, ECHO_ESC, True)
        if text is None:
            return None
    return text + ("\n" if newline else "")


def _lines(text: str) -> list[str]:
    return text.splitlines(keepends=True)


def _head_tail(prog_name: str, words: list[str], read) -> str | None:
    n, files, k = None, [], 0
    while k < len(words):
        w = words[k]
        m = re.match(r"^(?:-n|--lines=)(\+?\d+)?$", w) or re.match(r"^-(\d+)$", w)
        if m and m.group(1) is None:
            if k + 1 >= len(words) or not re.match(r"^\+?\d+$", words[k + 1]):
                return None
            n, k = words[k + 1], k + 2
            continue
        if m:
            n, k = m.group(1), k + 1
            continue
        if w.startswith("-"):
            return None
        files.append(w)
        k += 1
    if len(files) != 1:
        return None
    text = read(files[0])
    if text is None:
        return None
    lines, count = _lines(text), int((n or "10").lstrip("+"))
    if prog_name == "head":
        return None if (n or "").startswith("+") else "".join(lines[:count])
    if (n or "").startswith("+"):
        return "".join(lines[max(count - 1, 0):])
    return "".join(lines[-count:]) if count else ""


SED_LINES = re.compile(r"^(\d+)(?:,(\d+))?([pd])$")


def _sed_lines(words: list[str], read) -> str | None:
    """`sed -n 'A[,B]p' file` and `sed 'A[,B]d' file`, numeric addresses only."""
    quiet = "-n" in words
    rest = [w for w in words if w != "-n"]
    if len(rest) != 2 or any(w.startswith("-") for w in rest):
        return None
    m = SED_LINES.match(rest[0].strip())
    if not m or (m.group(3) == "p") != quiet:
        return None
    a = int(m.group(1))
    b = int(m.group(2)) if m.group(2) else a
    text = read(rest[1])
    if text is None or a < 1:
        return None
    lines = _lines(text)
    inside = [a <= k + 1 <= max(a, b) for k in range(len(lines))]
    if m.group(3) == "p":
        return "".join(line for line, keep in zip(lines, inside) if keep)
    return "".join(line for line, drop in zip(lines, inside) if not drop)


def source_text(tok: str, cwd: str, out: "Expanded") -> str | None:
    """The text a readable file holds at this point of the line: what the line derived for it, else what
    is on disk when the line has not written it. None when the line wrote it some other way, or the file
    is missing, unreadable or named with a glob or variable."""
    word = shell_word(tok)
    if word is None or not word or re.search(r"[*?\[{~$]", word):
        return None
    path = resolve(word, cwd)
    key = os.path.normcase(os.path.abspath(path))
    if key in out.written:
        return out.derived.get(key) if out.written[key] is False else None
    text, why = read_script(path)
    return None if why else text


def printed_text(toks: list[str], progs: list[str], cwd: str, out: "Expanded", ps: bool) -> str | None:
    """The exact text this segment prints to stdout, or None. printf, echo, cat, head, tail and a
    line-address sed in bash; nothing in PowerShell (there echo is Write-Output and printf is not built in)."""
    if ps or not toks or progs[0] not in ("printf", "echo", "cat", "head", "tail", "sed") \
            or shell_word(toks[0]) != toks[0]:
        return None
    raw = _plain_args(toks)
    if raw is None:
        return None
    words = [shell_word(t) for t in raw]
    if any(w is None for w in words):
        return None
    p = progs[0]
    if p == "printf":
        return _printf_text(words)
    if p == "echo":
        return _echo_text(words)

    def read(w: str) -> str | None:
        return source_text(w, cwd, out)

    if p == "cat":
        if not words or any(w.startswith("-") for w in words):
            return None
        texts = [read(w) for w in words]
        return None if any(t is None for t in texts) else "".join(texts)
    if p in ("head", "tail"):
        return _head_tail(p, words, read)
    return _sed_lines(words, read)


# Observation 0824 (2026-12-14): `sed -e 's/a.c/x/' tools/src.py > b.py && python b.py` writes a script from
# a file on disk with a regular expression the hook cannot apply exactly itself (sed_derive takes literal
# `s` commands only). A hook that opts in (Expanded.sandbox_sed, hyperv_lock only) runs that sed for real,
# with --sandbox (GNU sed refuses its e, r, R, w and W commands, so it runs and writes nothing else), on the
# one source file, and checks its output as the script. Only when: the line is bash (in PowerShell sed is
# another program's quoting); every word is plain (shell_word); the options are the ones below; one input
# file, under the work-tree root, on disk now and not written earlier on the line; no input redirection.
# Anything else, a sed without --sandbox (BSD sed), a non-zero exit or output over MAX_FILE: None, and the
# file stays hidden, as before.
SED_SANDBOX_LONG = {"--quiet", "--silent", "--regexp-extended", "--posix", "--unbuffered", "--null-data",
                    "--separate", "--sandbox"}
SED_SANDBOX_SHORT = set("nEruzs")


def sed_sandboxed(toks: list[str], progs: list[str], cwd: str, out: "Expanded", ps: bool) -> str | None:
    """The exact text a sed writes from one file under the work-tree root, learnt by running it with
    --sandbox (observation 0824). None when the segment is anything else or the run gives no answer."""
    import shutil
    root = out.sandbox_sed
    if ps or not root or not toks or progs[0] != "sed" or shell_word(toks[0]) != toks[0]:
        return None
    raw = _plain_args(toks)
    if raw is None:
        return None
    words = [shell_word(t) for t in raw]
    if any(w is None for w in words):
        return None
    flags, scripts, files, i = [], [], [], 0
    while i < len(words):
        w = words[i]
        if w in ("-e", "--expression"):
            if i + 1 >= len(words):
                return None
            scripts.append(words[i + 1])
            i += 2
            continue
        if w.startswith("--expression="):
            scripts.append(w.split("=", 1)[1])
        elif w.startswith("--"):
            if w not in SED_SANDBOX_LONG:
                return None
            flags.append(w)
        elif w.startswith("-") and len(w) > 1:
            if not set(w[1:]) <= SED_SANDBOX_SHORT:
                return None
            flags.append(w)
        else:
            files.append(w)
        i += 1
    if not scripts:
        if not files:
            return None
        scripts.append(files.pop(0))
    if len(files) != 1 or files[0] == "-" or re.search(r"[*?\[{~$`]", files[0]):
        return None
    path = resolve(files[0], cwd)
    key = os.path.normcase(os.path.abspath(path))
    if key in out.written or not _under(key, os.path.normcase(os.path.abspath(root))):
        return None
    try:
        if not os.path.isfile(path) or os.path.getsize(path) > MAX_FILE:
            return None
    except OSError:
        return None
    sed = shutil.which("sed")
    if not sed:
        return None
    args = [sed, "--sandbox", *[f for f in flags if f != "--sandbox"]]
    for script in scripts:
        args += ["-e", script]
    try:
        p = subprocess.run(args + ["--", path], cwd=cwd or None, capture_output=True, stdin=subprocess.DEVNULL,
                           timeout=budget_timeout(10), creationflags=NO_WINDOW)
    except (OSError, subprocess.SubprocessError):
        return None
    if p.returncode != 0 or len(p.stdout) > MAX_FILE:
        return None
    text = p.stdout.decode("utf-8", errors="replace")
    FILES_READ.append(text)
    return text


COPY_PROGS = {"cp", "mv", "copy-item", "cpi", "move-item", "mi"}
CP_FLAGS = {"-f", "--force", "-p", "-v", "--verbose", "--preserve"}
PS_COPY_FLAGS = {"-force", "-passthru"}


def copy_derive(toks: list[str], progs: list[str], cwd: str, out: "Expanded") -> tuple[str, str | None] | None:
    """(file key, text) for a copy or move of one readable file to one file: the text is the source's,
    or None when the source's new text is plain on this line. None for anything else (two sources, a
    glob, -n or -u, which can keep the old file, -r, a source written hidden on this line)."""
    if not toks or progs[0] not in COPY_PROGS:
        return None
    ps_style = progs[0] not in ("cp", "mv")
    src, dst, pos, k = None, None, [], 1
    while k < len(toks):
        t = toks[k]
        low = t.lower()
        if ps_style and low in ("-path", "-literalpath") and k + 1 < len(toks):
            src, k = toks[k + 1], k + 2
            continue
        if ps_style and low == "-destination" and k + 1 < len(toks):
            dst, k = toks[k + 1], k + 2
            continue
        if t.startswith("-"):
            if (low not in PS_COPY_FLAGS) if ps_style else (t not in CP_FLAGS):
                return None
            k += 1
            continue
        if re.match(r"^\d*[<>&]", t):
            return None
        pos.append(t)
        k += 1
    pos = ([src] if src else []) + pos
    if dst is None:
        if len(pos) != 2:
            return None
        src, dst = pos
    elif len(pos) != 1:
        return None
    else:
        src = pos[0]
    s_word, d_word = shell_word(src), shell_word(dst)
    if not s_word or not d_word or re.search(r"[*?\[{~$`]", s_word + d_word):
        return None
    s_path = resolve(s_word, cwd)
    s_key = os.path.normcase(os.path.abspath(s_path))
    d_path = resolve(d_word, cwd)
    if d_word.endswith(("/", "\\")) or os.path.isdir(d_path):
        d_path = os.path.join(d_path, os.path.basename(s_path))
    d_key = os.path.normcase(os.path.abspath(d_path))
    if s_key == d_key:
        return None
    if s_key in out.written:
        if out.written[s_key] is not False:
            return None
        return d_key, out.derived.get(s_key)
    text, why = read_script(s_path)
    if why or text is None:
        return None
    return d_key, text


def prints_version(toks: list[str], cur: str, out: Expanded) -> bool:
    """`python --version`, the whole command: it prints text and reads no standard input. A program named by
    a path counts when its file is a real Windows executable that this line does not write (0850)."""
    if len(toks) != 2 or prog(toks[0]) not in ("python", "python3", "py", "node"):
        return False
    if toks[0] in ("python", "python3", "py", "node"):
        return toks[1] == "--version" or toks[1] == "-V" and toks[0] != "node"
    path = resolve(toks[0], cur)
    if toks[1] not in ("--version", "--help") or not out.files or not path.lower().endswith(".exe") \
            or os.path.normcase(os.path.abspath(path)) in out.written:
        return False
    try:
        with open(path, "rb") as fh:
            return fh.read(2) == b"MZ"
    except (OSError, ValueError):
        return False


def _run_file(path_tok: str, cwd: str, depth: int, out: Expanded, shell: bool) -> None:
    if not out.files:
        return
    path = resolve(path_tok, cwd)
    key = os.path.normcase(os.path.abspath(path))
    if key in out.read:
        return  # already expanded in this command: its content was checked the first time
    out.read.add(key)
    hidden = out.written.get(key)
    if hidden is False and key in out.derived:
        # Observation 0392: `sed 's/a/b/' src.py > run.py && python run.py`: the new file is the source
        # the hook can read plus the replacement text the line shows, so that is what is checked.
        hidden, text, why = None, out.derived[key], ""
    else:
        text, why = None, ""
    if hidden is not None:  # this line writes the file before it runs it: the disk copy is stale
        if hidden:
            why = f"a script this line writes from content the hook cannot see ({os.path.basename(path)})"
            (out.unread if shell else out.unread_code).append(why)
            out.hidden_runs.append((key, why))
        elif shell:
            out.pending.append(path)  # its new content is plain on this line and read there
        return
    if text is None:
        text, why = read_script(path)
    if why:
        # On disk but unread: fail closed for hard rules (K7-4-03), by who runs it (V-K8w FP2).
        (out.unread if shell else out.unread_code).append(why)
        return
    if text is None:
        if shell:
            out.pending.append(path)  # written on this line, or never: the hook cannot read it now
        return
    if not shell:
        out.code.append((text, path))
    elif len(text) > BIG:
        out.big.append(text)
    else:
        out.running.append(path)
        try:
            expand(text, cwd, depth + 1, out, bool(re.search(r"(?i)\.ps[md]?1$", path)))
        finally:
            out.running.pop()


# ------------------------------------------------------------ scratch rewrite (observation 0384)
# A PowerShell line that reads a script under the Claude scratch root, edits the text with a visible
# literal transform (`.Replace('a', 'b')`, `-replace 'a', 'b'`), writes it back to the same file and runs
# it is not hidden content: its source is the file on disk plus what the line shows. Only that exact
# shape is settled, and only when the scratch root is set in the hook's own environment
# (CLAUDE_CODE_TMPDIR, which a command cannot change). Any other content source on the line keeps the
# write-then-run rule: a download, a decode, a copy or move, another file read, a program's output in an
# assignment, a pipe or redirect into the file, a path built from anything but a literal on the line, a
# cd. Each hook then checks the file's current text and the line against its own domain words
# (settle_rewrites); a hit keeps the refusal.
SCRATCH_ENV = "CLAUDE_CODE_TMPDIR"
REWRITE_FEEDS = re.compile(r"(?i)(?<![\w-])(?:curl|wget|iwr|irm|invoke-webrequest|invoke-restmethod|start-bitstransfer"
                           r"|bitsadmin|certutil|base64|frombase64string|xxd|openssl|copy-item|cpi|move-item|mi|cp|mv"
                           r"|rsync|scp|robocopy|xcopy|tee|tee-object|webclient|downloadstring|downloadfile"
                           r"|import-clixml|\[io\.file\]|\[system\.io\.file\])(?![\w-])")
_LIT = r"""(?:'[^'\n]*'|"[^"$`\n]*")"""
LIT_ASSIGN = re.compile(r"""^\$([A-Za-z_]\w*)\s*=\s*(?:'([^'\n]*)'|"([^"$`\n]*)")$""")
READ_ASSIGN = re.compile(r"""(?i)^\$([A-Za-z_]\w*)\s*=\s*\(?\s*(?:get-content|gc|cat|type)\s+(.+?)\s*\)?$""")
XFORM_ASSIGN = re.compile(r"(?i)^\$([A-Za-z_]\w*)\s*=\s*\$[A-Za-z_]\w*(?:\.(?:replace|trim\w*)\((?:\s*" + _LIT
                          + r"\s*,?)*\)|\s+-c?[ri]?replace\s+" + _LIT + r"(?:\s*,\s*" + _LIT + r")?)+$")
WRITE_VERBS = {"set-content", "sc", "add-content", "ac", "out-file"}
WRITE_FLAGS = {"-nonewline", "-force"}
WRITE_VALUE_FLAGS = {"-encoding"}


def _under(path: str, root: str) -> bool:
    try:
        return os.path.commonpath([path, root]) == root
    except ValueError:  # another drive
        return False


def scratch_rewrites(command: str, cwd: str) -> dict[str, str]:
    """{file key as expand() records it: current text} for each script under the scratch root that this
    PowerShell line rewrites in place with a visible literal transform. Empty when any part of the line
    falls outside that shape."""
    root = os.environ.get(SCRATCH_ENV) or ""
    if not root or not is_powershell() or len(command) > BIG:
        return {}
    root = os.path.normcase(os.path.abspath(root))
    if REWRITE_FEEDS.search(command) or OPAQUE.search(command) or "$(" in command or "@(" in command:
        return {}
    lits: dict[str, str] = {}
    reads: list[str] = []
    writes: list[str] = []
    prev_sep = ""
    for seg, sep in split_ops(join_lines(command, True)):
        toks = tokens(seg)
        if any(is_encoded_flag(t) for t in toks) or cd_target(seg) or prev_sep == "|" or sep == "|":
            return {}
        if REDIR_TARGET.search(re.sub(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", " ", seg)):
            if any(not (m.group(1).startswith("&") or m.group(1).lower() in ("$null", "nul", "/dev/null"))
                   for m in REDIR_TARGET.finditer(re.sub(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", " ", seg))):
                return {}
        prev_sep = sep
        m = LIT_ASSIGN.match(seg)
        if m:
            lits[m.group(1).lower()] = m.group(2) if m.group(2) is not None else m.group(3)
            continue
        m = READ_ASSIGN.match(seg)
        if m:
            args = [t for t in tokens(m.group(2)) if t.lower() not in ("-raw", "-path", "-literalpath")]
            if len(args) != 1 or args[0].startswith("-"):
                return {}
            reads.append(args[0])
            continue
        if XFORM_ASSIGN.match(seg):
            continue
        if re.match(r"^\$[A-Za-z_][\w:]*\s*[-+*/]?=", seg):
            return {}  # any other assignment: its value comes from somewhere the line does not show
        if toks and prog(toks[0]) in WRITE_VERBS:
            args, k = [], 1
            while k < len(toks):
                low = toks[k].lower()
                if low in WRITE_VALUE_FLAGS:
                    k += 2
                    continue
                if low in WRITE_FLAGS or low in ("-path", "-literalpath", "-filepath", "-value", "-inputobject"):
                    k += 1
                    continue
                if low.startswith("-"):
                    return {}
                args.append(toks[k])
                k += 1
            if len(args) != 2 or not re.match(r"^\$[A-Za-z_]\w*$", args[1]):
                return {}
            writes.append(args[0])
            continue

    def real(tok: str) -> str | None:
        t = re.sub(r"\$([A-Za-z_]\w*)", lambda v: lits.get(v.group(1).lower(), "\x00"), unquote(tok))
        if "\x00" in t or "$" in t or "`" in t:
            return None
        return os.path.normcase(os.path.abspath(resolve(t, cwd)))

    if not writes:
        return {}
    write_real = {w: real(w) for w in writes}
    read_real = {real(r) for r in reads}
    if None in write_real.values() or None in read_real or not read_real <= set(write_real.values()):
        return {}
    out: dict[str, str] = {}
    for tok, full in write_real.items():
        if not _under(full, root):
            return {}
        text, why = read_script(full)
        if why or text is None or len(text) > BIG:
            return {}
        out[os.path.normcase(os.path.abspath(resolve(tok, cwd)))] = text
    return out


def settle_rewrites(ex: "Expanded", command: str, cwd: str, clean) -> None:
    """Drop the write-then-run reasons of scratch rewrites (scratch_rewrites) whose current text and line
    `clean(text)` passes for the calling hook; every other unread reason stays."""
    if not ex.hidden_runs:
        return
    settled = scratch_rewrites(command, cwd)
    for key, why in ex.hidden_runs:
        text = settled.get(key)
        if text is None or not clean(text):
            continue
        for bucket in (ex.unread, ex.unread_code):
            if why in bucket:
                bucket.remove(why)
