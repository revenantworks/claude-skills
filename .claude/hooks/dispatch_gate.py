#!/usr/bin/env python3
"""dispatch_gate.py — UserPromptSubmit hook for revenantworks-foundation-dispatchwright.

Wired in settings.json as a UserPromptSubmit hook. Reads the hook JSON on stdin
(Claude Code's `{session_id, prompt, cwd, ...}` payload), tests the prompt's text
against the regexes in the sibling file `dispatch_patterns.txt` (one pattern per
line, `re.search`, case-insensitive), and on a match:

  1. Prints one JSON object to stdout carrying `hookSpecificOutput.additionalContext`
     — a note telling the model this turn looks like a fan-out and that
     dispatchwright's target table (tier, model, effort, surface per unit) must be
     produced before any Task/Agent/Workflow call.
  2. Arms dispatch mode for THIS session only: writes this session's own entry
     `~/.claude/dispatch-mode.d/<hash of the session id>.json` (session id and a
     timestamp). `dispatch_ledger_guard.py` (the paired PreToolUse hook) reads only
     the launching session's entry to decide whether to enforce the ledger
     requirement on a later Task/Agent/Workflow call. A second session arming
     writes its own entry and can neither arm nor disarm the first (S9 R8,
     observation 0876). The old single file `~/.claude/dispatch-mode.json` is
     read once and never written again; see write_flag.

FAILS OPEN, always, and that is not negotiable. This hook only ever adds context
or writes a small flag file; it never blocks a prompt. Any exception anywhere in
the body is caught and the process exits 0 with no output, so a broken matcher,
a missing patterns file, or an unwritable home directory never blocks an
ordinary turn. It runs on EVERY prompt, and a gate that can block is how the
2026-08-18 incident locked the owner out of a whole session. The guard is the
opposite by design: it fails closed, and only on Task/Agent/Workflow.

Session id and the guard (the 2026-08-18 D1 fix). When the payload carries no
session id this hook writes the sentinel `unknown-session`. The guard reads that
sentinel as "this flag cannot be correlated" and enforces the ledger check
instead of skipping it, rather than handing a session-less dispatch a free pass.
Changing the sentinel here without changing UNCORRELATABLE_SESSION_IDS in the
guard reopens that hole; the selftest below pins the string for that reason.

The usage windows (added 2026-09-17, dispatchwright 1.3.0, its references/window-fit.md).
The plan turn must fit its wave table into the subscription windows, and only
a statusLine command ever sees those numbers -- usage_windows.py (the sibling
statusline script) writes them to `~/.claude/usage-windows.json` on every
refresh. When this gate fires it appends ONE more line to additionalContext:
the windows and the calibration state when that file is under 15 minutes old,
or a line saying the plan must ask the owner when the file is absent, stale,
or unreadable. It never guesses a number and never blocks on one -- the line
is data for the plan turn, nothing more, and any fault in reading it produces
the must-ask line rather than an exception. `--windows-file PATH` and
`--calibration-file PATH` on argv read fixture files instead of the live ones
and skip the freshness check (a controls runner can hand a file, not a
timestamp); CLAUDE_USAGE_WINDOWS / CLAUDE_USAGE_CALIBRATION override the live
paths with the freshness check kept, for --selftest. The reset-eve line reads
the same `--windows-file`, and `--budget-file PATH` for the budget file
(RV-SKILLS-WF F19: it once read the live files whatever argv said, so for 48 h
before each weekly reset the ordinary-prompt controls failed). Its cap reads the
rig-aware turbo as the ledger guard does: a stamped turbo file gives 12 units
and 6 writers, an unstamped one 6 (F12).

Run `python dispatch_gate.py --selftest` to check the patterns file compiles,
that the samples discriminate, that the flag it writes is one the guard can
read, that the windows line reads a fresh file and asks on a stale or absent
one, and that the hook still exits 0 on every broken input it can be handed.
Stdlib only.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HOOKS_DIR = Path(__file__).resolve().parent

# The sentinel written when the payload has no session id. The guard keys on
# this exact string; keep the two in step.
UNKNOWN_SESSION = "unknown-session"

ADDITIONAL_CONTEXT = (
    "dispatchwright gate: this prompt matched a fan-out pattern ({pattern!r}). "
    "Before any Task/Agent/Workflow call this turn, run dispatchwright's Shape "
    "check first (is this really a fan-out, or does the main conversation / one "
    "subagent / a skill do it cheaper?). If it is a fan-out: decompose into units, "
    "tier each one from dispatchwright's own tier table (references/tier-routing.md), "
    "and write a ledger row -- model, effort, surface -- for every unit "
    "BEFORE dispatching it. See revenantworks-foundation-dispatchwright."
)


def patterns_path() -> Path:
    """CLAUDE_DISPATCH_PATTERNS exists so --selftest can point the real main()
    at a temp patterns file without touching the installed one."""
    override = os.environ.get("CLAUDE_DISPATCH_PATTERNS")
    return Path(override) if override else HOOKS_DIR / "dispatch_patterns.txt"


def flag_path() -> Path:
    """Must match dispatch_ledger_guard.flag_path(), including the override."""
    override = os.environ.get("CLAUDE_DISPATCH_FLAG")
    if override:
        return Path(override)
    return Path.home() / ".claude" / "dispatch-mode.json"


def load_patterns() -> list[str]:
    """One regex per line; blank lines and '#' comments ignored."""
    out = []
    for line in patterns_path().read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        out.append(line)
    return out


# A shell prompt line: PowerShell (`PS ` then a location then `>`), bash/zsh
# (`user@host:~$`), or a bare `$ `. Used only to find the edges of a pasted
# terminal session.
_SHELL_PROMPT = re.compile(r"^\s*(?:PS [^\n>]*>|[\w.-]+@[\w.-]+:[^\n$#]*[$#]|\$ )")


def strip_pasted_terminal(prompt: str) -> str:
    """The prompt with any pasted terminal session removed (observation 0079).

    Owners paste command output back into chat all the time, and output can
    quote this hook's own trigger words -- its selftest success line once did,
    so pasting the proof that the gate worked tripped the gate. Pasted output
    is data, not a request.

    Only the span from the FIRST shell-prompt line to the LAST is dropped, and
    only when there are at least two: text typed before or after the paste is
    still the owner's own words and is still matched. That asymmetry is on
    purpose -- a missed fan-out (observation 0016) costs far more than a stray
    advisory note, so the strip takes only what is unmistakably a transcript.
    """
    lines = prompt.splitlines()
    edges = [i for i, line in enumerate(lines) if _SHELL_PROMPT.match(line)]
    if len(edges) < 2:
        return prompt
    return "\n".join(lines[: edges[0]] + lines[edges[-1] + 1:])


# Observation 0613: the gate armed dispatch mode on "everything" and "every repo" found in a
# subagent's hand-back, not in anything the owner typed, and the ledger guard then refused the next
# launch. A harness-delivered block (a task notification, a system reminder) is not the owner's
# words, so it is dropped before matching.
_HARNESS_BLOCK = re.compile(
    r"<(task-notification|system-reminder|subagent-report|tool-result|command-stdout)\b[^>]*>.*?</\1\s*>",
    re.S | re.I)


def strip_harness_blocks(prompt: str) -> str:
    """The prompt with every harness-delivered block removed (observation 0613)."""
    return _HARNESS_BLOCK.sub(" ", prompt)


def first_match(prompt: str, patterns: list[str]) -> str | None:
    for pat in patterns:
        try:
            if re.search(pat, prompt, re.I):
                return pat
        except re.error:
            # One bad line must not disarm every pattern after it.
            continue
    return None


# Dispatch mode is per session (S9 R8, observation 0876). Until 2026-12-18 the flag was one file
# holding one session id, so the last session to arm owned it: a second controller session silently
# disarmed the first (no row checks) and closed its designated slots. Now each session has its own
# small entry file in a folder beside the old file (`~/.claude/dispatch-mode.d/<hash>.json`). A
# folder of files, not one file keyed by session id: each session replaces only its own file
# (temp file + os.replace), so two sessions arming at once can never drop each other's entry. One
# shared keyed file would need a read-modify-write, and two gates racing on it lose one entry
# without a lock this stdlib-only hook does not have.
#
# The old single file is read once: the first gate write after the install copies a fresh old flag
# into the folder as the entry of the session it names, then writes the `legacy-read` marker. Until
# that marker exists the guard still reads the old file, so a run that was live at install survives.
# Nothing writes or deletes the old file again; it ages out after FLAG_STALE_SECONDS.
FLAG_STALE_SECONDS = 12 * 60 * 60        # must match dispatch_ledger_guard.STALE_SECONDS
FLAG_CLOCK_SKEW_SECONDS = 5 * 60         # must match dispatch_ledger_guard.CLOCK_SKEW_SECONDS
FLAG_PRUNE_MAX = 256                     # files looked at per prune: the prune is bounded
LEGACY_MARKER = "legacy-read"            # must match dispatch_ledger_guard.LEGACY_MARKER
# Must match dispatch_ledger_guard.UNCORRELATABLE_SESSION_IDS. Any of these is stored as the
# UNKNOWN_SESSION entry, which the guard reads as "cannot correlate" for every session (D1).
UNCORRELATABLE_SESSION_IDS = {"", "unknown-session", "unknown", "none", "null"}


def flag_dir() -> Path:
    """The per-session entry folder beside the old flag file. Must match the guard's."""
    p = flag_path()
    return p.with_name(p.stem + ".d")


def entry_session(session_id) -> str:
    sid = str(session_id or "").strip()
    return UNKNOWN_SESSION if sid.lower() in UNCORRELATABLE_SESSION_IDS else sid


def entry_path(session_id) -> Path:
    """One session's entry. The name is a hash, so a session id is never a path. Must match the guard's."""
    sid = entry_session(session_id)
    return flag_dir() / (hashlib.sha256(sid.encode("utf-8")).hexdigest()[:32] + ".json")


def _flag_fresh(ts) -> bool:
    if not isinstance(ts, (int, float)) or isinstance(ts, bool):
        return False
    age = time.time() - ts
    return -FLAG_CLOCK_SKEW_SECONDS <= age <= FLAG_STALE_SECONDS


def read_legacy_once(d: Path) -> None:
    """Copy a fresh old single-file flag into the folder as its session's entry, once, then mark it read.
    Never writes or deletes the old file."""
    if (d / LEGACY_MARKER).exists():
        return
    try:
        old = json.loads(flag_path().read_text(encoding="utf-8"))
    except Exception:
        old = None
    if isinstance(old, dict) and _flag_fresh(old.get("ts")):
        target = entry_path(old.get("session_id"))
        if not target.exists():
            _write_json_atomic(target, {"session_id": entry_session(old.get("session_id")), "ts": old["ts"],
                                        "iso": old.get("iso", ""), "written_by": "dispatch_gate.py (old flag)"})
    (d / LEGACY_MARKER).write_text("the old single flag file was read once; it is never read again\n",
                                   encoding="utf-8")


def prune_entries(d: Path, keep: Path) -> int:
    """Drop entries older than FLAG_STALE_SECONDS (and leftover temp files that old). Bounded to
    FLAG_PRUNE_MAX files; never touches an entry whose ts is inside the window, so another session's
    live entry always stays. Returns how many it removed."""
    removed = 0
    now = time.time()
    for n, p in enumerate(d.iterdir()):
        if n >= FLAG_PRUNE_MAX:
            break
        if p == keep or p.name == LEGACY_MARKER or not p.is_file():
            continue
        try:
            if p.suffix == ".json":
                try:
                    ts = json.loads(p.read_text(encoding="utf-8")).get("ts")
                except Exception:
                    ts = None
                if not isinstance(ts, (int, float)) or isinstance(ts, bool):
                    ts = p.stat().st_mtime
            else:
                ts = p.stat().st_mtime
            if now - ts > FLAG_STALE_SECONDS:
                p.unlink()
                removed += 1
        except OSError:
            continue
    return removed


def write_flag(session_id: str) -> None:
    """Arm dispatch mode for this session only: replace this session's own entry, nothing else."""
    sid = entry_session(session_id)
    d = flag_dir()
    d.mkdir(parents=True, exist_ok=True)
    try:
        read_legacy_once(d)
    except Exception:
        pass
    path = entry_path(sid)
    payload = {
        "session_id": sid,
        "ts": time.time(),
        "iso": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "written_by": "dispatch_gate.py",
    }
    _write_json_atomic(path, payload)
    try:
        prune_entries(d, path)
    except Exception:
        pass


def clear_flag(session_id: str) -> bool:
    """Disarm dispatch mode for this session only: remove its own entry, never another's. The old
    file is read once first, so it cannot re-arm the session afterwards. Returns whether an entry went."""
    d = flag_dir()
    d.mkdir(parents=True, exist_ok=True)
    read_legacy_once(d)
    try:
        entry_path(session_id).unlink()
        return True
    except FileNotFoundError:
        return False


# ---------------------------------------------------------------------------
# The designation grant (dispatchwright 1.2.11). The owner's own start message that is exactly one
# accepted form (GRANT_FORMS: a starter naming a run's prompt file, then `Fable review on` or
# `Fable on` as a sentence of its own, and nothing else) opens the `fable-*` slots of that prompt's
# tier table: one launch per slot, this session, 24 hours. Any other message grants nothing.
# dispatch_ledger_guard.py reads the grant; it never opens the tier outside dispatch mode or for a
# launch with no ledger row. A path alone never grants, and neither does pasted terminal output or
# a harness block (both are stripped before this runs). The payload carries no reliable
# owner-versus-scheduled field, so the exact phrase is the only signal: a routine's pointer prompt
# must never carry it. The file is a spend control, not a tamper-proof one: a shell can write it,
# as it can the budget file.
# ---------------------------------------------------------------------------
GRANT_FILE_NAME = "dispatch-grant.json"
GRANT_TTL_S = 24 * 3600
GRANT_QUOTE_MAX = 300
# A grant opens at most this many slots (review F1, unit YB): a message whose prompt file lists more
# opens none. The same number is in dispatch_ledger_guard.py, SKILL.md and tier-routing.md.
GRANT_SLOT_MAX = 3
# The accepted forms (review ZB, unit YB2). The owner's whole message, harness blocks aside, must
# be one of these starter sentences, then the phrase as a sentence of its own, and nothing else: no
# other sentence, list marker, bracket, quote, code mark or continued line. Anything else grants
# nothing. A new form is added here and nowhere else. Each is matched whole and case-insensitive on
# the text with its whitespace collapsed; its slots must name the same run folder, prompt file and
# prompt id that _grant_target finds. {file} is a prompt file path, {run} a run folder path, {id} a
# prompt id (P4), {name} the prompt file's name after its id ("red team" for P4-redteam.md).
GRANT_FORMS = (
    ("Start <prompt file>.", r"start {file}\."),
    ("Start <run folder> <prompt id>.", r"start {run} {id}\."),
    ("Read <prompt file> and follow it.", r"read {file} and follow it(?: exactly)?\."),
    ("Run <prompt id> from <run folder>.", r"run {id} from {run}\."),
    ("Run <prompt id> from <run folder>: read COMMON.md there, then the file whose name starts with "
     "<prompt id>- and follow it.",
     r"run {id} from {run}: read common\.md there, then the file whose name starts with (?P=id)- and follow it\."),
    ("Start the <prompt name> from <prompt file>.", r"start (?:the )?{name} from {file}\."),
)
_GRANT_FORM_PHRASE = r" fable (?:review )?on[.!]?"
_GRANT_FORM_SEG = r"[^\s\"'`<>|*?()\[\]{}]"     # one path character: no space, quote, code mark or bracket
_GRANT_FORM_SLOTS = {
    "file": rf"(?P<file>(?:~|[a-z]:)?[\\/]{_GRANT_FORM_SEG}*?[\\/]\.dispatch[\\/]runs[\\/][a-z0-9._-]+[\\/]"
            rf"(?:(?![\\/]){_GRANT_FORM_SEG})+\.md)",
    "run": rf"(?P<run>(?:~|[a-z]:)?[\\/]{_GRANT_FORM_SEG}*?[\\/]\.dispatch[\\/]runs[\\/][a-z0-9._-]+[\\/]?)",
    "id": r"(?P<id>[a-z]+\d+[a-z0-9]*)",
    "name": r"(?P<name>[a-z0-9]+(?:[ _-][a-z0-9]+){0,5})",
}
# re.ASCII (fix unit YA3, verifier ZC): without it re.I folds the long s (U+017F) to s and the Kelvin
# sign (U+212A) to k, so a look-alike starter matched a form. The phrase below has it for the same
# reason. _GRANT_LOOSE and _GRANT_DOUBT keep the Unicode fold: they refuse, so folding there is safe.
_GRANT_FORM_RES = tuple((label, re.compile(pat.format(**_GRANT_FORM_SLOTS) + _GRANT_FORM_PHRASE, re.I | re.ASCII))
                        for label, pat in GRANT_FORMS)
GRANT_FORM_NOTE = ("dispatchwright grant: none written -- the message is not an accepted form. Send one starter ("
                   + " | ".join(f"`{label}`" for label, _ in GRANT_FORMS)
                   + ") then `Fable review on.`, and nothing else.")
# The checks below (the doubt words, _grant_nonprose, the prose strips) stay as a second lock under
# the forms: a message must pass both. They still refuse three messages a form alone would take: an
# HTML comment inside a harness block, a fence opened inside one, and a doubt word in a prompt name.
# The phrase as a whole sentence of its own (review RB finding 1): at a line start or after . ! ?
# and space; then `.` or `!` or the line end. "Do not turn Fable on", "Fable review on P9",
# "Fable on, or ..." and "Fable on; no wait" do not match.
_GRANT_PHRASE = re.compile(r"(?ima)(?:^[ \t]*|[.!?][ \t]+)fable[ \t]+(?:review[ \t]+)?on[ \t]*(?:[.!](?=\s|$)|$)")
# Words that make the message something other than a plain request: a question mark anywhere, or
# one of these anywhere in the message, before or after the phrase (review F1 finding 3, unit YB:
# conditions, retractions, stops and reported speech too). Ambiguous means no grant.
_GRANT_DOUBT = re.compile(
    r"(?i)(?<![\w'’])(?:or|no|not|off|wait|never|cancel|don[’']?t|\w+n[’']t"
    r"|if|unless|until|only|but|except|without|instead|stop(?:s|ped)?|disabled?|disables|ignored?|ignores"
    r"|skip(?:s|ped)?|hold|pause[sd]?|undo|revert(?:ed)?|wrong|kidding|joking|joke|maybe|perhaps|later"
    r"|e\.g|i\.e|example|wrote|said|says|typed|previously|earlier|yesterday|paste[sd]?|status"
    r"|suppose|imagine|hypothetically)(?![\w'’])")
_FENCE = re.compile(r"^[ \t]*(`{3,}|~{3,})")
_TAG_CLOSED = re.compile(r"<([A-Za-z][\w:.-]*)\b[^<>]*>.*?</\1\s*>", re.S)
_TAG_OPEN = re.compile(r"<[A-Za-z][\w:.-]*\b[^<>]*>")
_TAG_ORPHAN_CLOSE = re.compile(r"</[A-Za-z][\w:.-]*\s*>")
_INLINE_CODE = re.compile(r"`[^`\n]*`")
_SQUOTE = re.compile(r"(?<![\w])'(?=\S)[^'\n]*'(?![\w])")
_SQUOTE_OPEN = re.compile(r"(?<![\w])'(?=\w)[^\n]*")


_TAG_ANY = re.compile(r"<(/?)([A-Za-z][\w:.-]*)\b[^<>]*>")


def _grant_unfenced(prompt: str) -> str:
    """The prompt with every fenced code block dropped."""
    out, fence = [], None
    for line in prompt.splitlines():
        m = _FENCE.match(line)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
            continue
        if m:
            fence = m.group(1)
            continue
        out.append(line)
    return "\n".join(out)


def _grant_owner(text: str) -> str:
    """The owner's own words around harness tag blocks (review F1 finding 2, unit YB): only the text
    before the first tag and the text after the last balanced top-level block. Text between two
    blocks, inside one, or after an unclosed tag is not the owner's; an orphan or mismatched closing
    tag means a block was cut, so nothing in the message is."""
    tags = list(_TAG_ANY.finditer(text))
    if not tags:
        return text
    head, stack, last_end = text[: tags[0].start()], [], None
    for m in tags:
        if m.group(1):
            if not stack or stack[-1] != m.group(2):
                return ""
            stack.pop()
            if not stack:
                last_end = m.end()
        else:
            stack.append(m.group(2))
    if stack or last_end is None:
        return head
    return head + "\n" + text[last_end:]


def grant_text(prompt: str) -> str:
    """Only the owner's own typed request, for the grant (review RB finding 1, review F1 finding 2).
    Stricter than the fan-out strips above, which stay as they are: every fenced code block, every
    tag block and the text between blocks (_grant_owner), then the prose strips (_grant_prose)."""
    return _grant_prose(_grant_owner(_grant_unfenced(prompt)))


def grant_text_wide(prompt: str) -> str:
    """The grant text as it stood before unit YB: closed blocks removed, the text between them kept.
    Used only to look for doubt, so a doubt word between blocks still refuses the grant."""
    text = _grant_unfenced(prompt)
    prev = None
    while prev != text:
        prev, text = text, _TAG_CLOSED.sub(" ", text)
    m = _TAG_OPEN.search(text)
    if m:
        text = text[: m.start()]
    closes = list(_TAG_ORPHAN_CLOSE.finditer(text))
    if closes:
        text = text[closes[-1].end():]
    return _grant_prose(text)


def _grant_prose(text: str) -> str:
    """Everything from the first shell-prompt line on, blockquote lines, inline code, and quoted text
    in double, typographic or single quotes (an unclosed quote drops the rest) are dropped."""
    lines = []
    for line in text.splitlines():
        if _SHELL_PROMPT.match(line):
            break
        if line.lstrip().startswith(">"):
            continue
        lines.append(line)
    text = "\n".join(lines)
    text = _INLINE_CODE.sub(" ", text)
    text = "\n".join(ln.split("`", 1)[0] for ln in text.split("\n"))
    text = re.sub(r"\"[^\"]*\"", " ", text).split("\"", 1)[0]
    text = re.sub(r"“[^”]*”", " ", text).split("“", 1)[0]
    text = text.split("”", 1)[-1] if "”" in text else text
    text = re.sub(r"‘[^’]*’(?![\w])", " ", text).split("‘", 1)[0]
    text = _SQUOTE.sub(" ", text)
    return _SQUOTE_OPEN.sub(" ", text)


def _grant_drop_run_path(p):   # a run path's own words never doubt; its trailing stop is kept
    tok = p.group(0)
    return " " + tok[len(tok.rstrip(".,;:)]}")):] if _GRANT_RUN.search(tok) else tok


def _grant_doubted(text: str) -> bool:
    """True when the phrase is missing from the text, or a doubt shows anywhere in it (before or
    after the phrase: review F1 finding 3, unit YB)."""
    words = _GRANT_PATH.sub(_grant_drop_run_path, text)
    return not _GRANT_PHRASE.search(words) or "?" in words or bool(_GRANT_DOUBT.search(words))


# The phrase anywhere, sentence or not, for the non-prose check (review F1 finding 4, unit YB).
_GRANT_LOOSE = re.compile(r"(?i)(?<![\w])fable[ \t]+(?:review[ \t]+)?on(?![\w])")
_NP_INDENT = re.compile(r"^(?: {4}|\t)")                                 # an indented code line
_NP_LIST = re.compile(r"^\s*(?:[-*+•]|\d+[.)]|#+)\s")                   # a list item or heading
_NP_LOG = re.compile(r"^\s*(?:\[|\d{1,4}[-/:.]\d|[\w.-]+[ \t]*[:=][ \t])")  # a log or status line
_NP_UNDERLINE = re.compile(r"^\s*(?:=+|-+)\s*$")                         # a setext heading's rule


def _grant_nonprose(prompt: str) -> bool:
    """True when the phrase stands anywhere but a plain prose line of the owner's text (review F1
    finding 4, unit YB): an HTML comment in the message; the phrase in an inline code span; or a
    line holding the phrase that is indented code, a list item or heading, a log or status line, a
    table row, a continued line, a setext heading, under a line ending in a colon, inside
    parentheses, or a bare phrase with no stop that is not the message's last line."""
    if "<!--" in prompt or "-->" in prompt:
        return True
    owner = _grant_owner(_grant_unfenced(prompt))
    if any(_GRANT_LOOSE.search(span) for span in re.findall(r"`[^`]*`", owner)):
        return True
    lines = owner.splitlines()
    filled = [i for i, ln in enumerate(lines) if ln.strip()]
    for i, line in enumerate(lines):
        for m in _GRANT_LOOSE.finditer(line):
            before = line[: m.start()]
            prev = [j for j in filled if j < i]
            if (_NP_INDENT.match(line) or _NP_LIST.match(line) or _NP_LOG.match(line) or "|" in line
                    or line.rstrip().endswith("\\")
                    or (prev and lines[prev[-1]].rstrip().endswith(":"))
                    or (i + 1 < len(lines) and _NP_UNDERLINE.match(lines[i + 1]))
                    or before.count("(") > before.count(")")
                    or (not re.match(r"[ \t]*[.!]", line[m.end():]) and i != filled[-1])):
                return True
    return False


def grant_phrase(text: str, wide: str | None = None):
    """The phrase match in an already-stripped message, or None when it is absent or doubted. A
    doubt in the wide text (grant_text_wide) refuses too (unit YB)."""
    m = _GRANT_PHRASE.search(text)
    if not m or _grant_doubted(text) or (wide is not None and _grant_doubted(wide)):
        return None
    return m
_GRANT_PATH = re.compile(r"(?:~|[A-Za-z]:)?[\\/][^\s\"'`<>|*?]*")
_GRANT_RUN = re.compile(r"[\\/]\.dispatch[\\/]runs[\\/]([A-Za-z0-9._-]+)(?:[\\/]([^\\/]+))?")
_PROMPT_NAME = re.compile(r"^([A-Za-z]+\d+[A-Za-z0-9]*)-[^\\/]*\.md$")
_SLOT = re.compile(r"`(fable-[a-z]+)`", re.I)
_SLOT_UNIT = re.compile(r"^[A-Za-z][A-Za-z0-9._-]{0,23}\*?$")
_SEPARATOR_CELL = re.compile(r"^:?-{1,}:?$")


def grant_path() -> Path:
    """Beside the budget decision file (DISPATCH_BUDGET_FILE, else ~/.dispatch/budget-decision.json)."""
    override = os.environ.get("DISPATCH_BUDGET_FILE")
    budget = Path(override) if override else Path.home() / ".dispatch" / "budget-decision.json"
    return budget.parent / GRANT_FILE_NAME


def grant_slots(text: str) -> list[dict]:
    """The `fable-*` slots of a prompt file's tier table. Only a table whose header has an `agent`
    column and whose first column is headed id, unit or unit_id is read; only its agent column
    counts, and the row's id is the slot's unit; `RV*` covers every unit that starts RV. Prose
    makes no slot, and a row with no valid unit id makes none (review RB finding 2)."""
    slots: list[dict] = []
    header = None
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith("|"):
            header = None
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if header is None:
            header = [re.sub(r"[`*_\s]", "", c).lower() for c in cells]
            continue
        if all(_SEPARATOR_CELL.match(c.replace(" ", "")) for c in cells if c):
            continue
        if "agent" not in header:
            continue
        col = header.index("agent")
        if col >= len(cells):
            continue
        if header[0] not in ("id", "unit", "unit_id", "unitid"):
            continue
        unit = cells[0].replace("`", "").replace("**", "").strip()   # "the pass" is no unit id
        if not _SLOT_UNIT.match(unit):
            continue
        for m in _SLOT.finditer(cells[col]):
            slots.append({"agent": m.group(1).lower(), "unit": unit, "used": False})
    return slots


def _grant_target(text: str):
    """(run folder, prompt file, prompt id), or a string saying why there is none."""
    runs: dict[str, Path] = {}
    named_files: set[str] = set()
    for tok in _GRANT_PATH.findall(text):
        tok = tok.rstrip(".,;:)]}")
        m = _GRANT_RUN.search(tok)
        if not m:
            continue
        if ".." in re.split(r"[\\/]", tok) or m.group(1) in (".", ".."):
            # review RB finding 5: a `..` segment can climb out of the runs folder; refuse any.
            return "the run path has a `..` or `.` segment; name the run folder plainly"
        root = tok[: m.start()]
        if root.startswith("~"):
            root = str(Path.home()) + root[1:]
        if not root:   # a relative path (`.dispatch/runs/...` with nothing before it) names no folder
            continue
        run = Path(root) / ".dispatch" / "runs" / m.group(1)
        runs[os.path.normcase(str(run))] = run
        if m.group(2) and _PROMPT_NAME.match(m.group(2)):
            named_files.add(os.path.normcase(str(run / m.group(2))))
    if len(runs) != 1:
        return "the message names no run folder under .dispatch/runs/" if not runs else \
            "the message names more than one run folder"
    run = next(iter(runs.values()))
    if not run.is_dir():
        return f"the run folder {run} does not exist"
    try:
        real = run.resolve()
    except OSError:
        return f"the run folder {run} cannot be resolved"
    if real.parent.name.lower() != "runs" or real.parent.parent.name.lower() != ".dispatch":
        return f"the run folder {run} does not resolve inside a .dispatch/runs folder"
    prompts = {os.path.normcase(str(p)): p for p in run.glob("*.md") if _PROMPT_NAME.match(p.name)
               and p.is_file() and p.resolve().parent == real}
    if named_files:
        hits = [prompts[k] for k in named_files if k in prompts]
        if len(hits) != 1 or len(named_files) != 1:
            return "the message names no single prompt file of that run that exists"
        target = hits[0]
    else:
        words = _GRANT_PATH.sub(" ", text)
        hits = [p for p in prompts.values()
                if re.search(rf"(?<![A-Za-z0-9-]){re.escape(_PROMPT_NAME.match(p.name).group(1))}(?![A-Za-z0-9])",
                             words)]
        if len(hits) != 1:
            return "the message names no single prompt id (P4, B2 ...) of that run"
        target = hits[0]
    return run, target, _PROMPT_NAME.match(target.name).group(1)


def _grant_owner_segment(prompt: str):
    """The owner's one stretch of text outside harness tag blocks (unit YB2), or None. An orphan,
    mismatched or unclosed tag means None, and so does text in more than one stretch (before,
    between or after blocks): the owner's message is one piece."""
    pieces, stack, pos = [], [], 0
    for m in _TAG_ANY.finditer(prompt):
        if m.group(1):
            if not stack or stack[-1] != m.group(2):
                return None
            stack.pop()
            if not stack:
                pos = m.end()
        else:
            if not stack:
                pieces.append(prompt[pos:m.start()])
            stack.append(m.group(2))
    if stack:
        return None
    pieces.append(prompt[pos:])
    filled = [p for p in pieces if p.strip()]
    return filled[0] if len(filled) == 1 else None


def grant_form(prompt: str):
    """The accepted form the owner's message is (GRANT_FORMS), as a dict of its label and slots, or
    None when it is no accepted form."""
    seg = _grant_owner_segment(prompt)
    if seg is None:
        return None
    flat = " ".join(seg.split())
    for label, rx in _GRANT_FORM_RES:
        m = rx.fullmatch(flat)
        if m:
            return {"form": label, **{k: v for k, v in m.groupdict().items() if v}}
    return None


def _grant_form_agrees(form: dict, target) -> bool:
    """True when every slot of the form names the run folder, prompt file and id that
    _grant_target found; a prompt name must equal the file's name after its id."""
    run, prompt_file, prompt_id = target

    def same(a: str, b: Path) -> bool:
        a = str(Path.home()) + a[1:] if a.startswith("~") else a
        return os.path.normcase(os.path.normpath(a)) == os.path.normcase(os.path.normpath(str(b)))

    if "file" in form and not same(form["file"], prompt_file):
        return False
    if "run" in form and not same(form["run"].rstrip("\\/"), run):
        return False
    if "id" in form and form["id"] != prompt_id:
        return False
    if "name" in form:
        slug = prompt_file.name[len(prompt_id) + 1: -len(".md")]
        if re.sub(r"[ _-]", "", form["name"]).lower() != re.sub(r"[ _-]", "", slug).lower():
            return False
    return True


def _write_json_atomic(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=1)
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def grant_claim_name(key: str, grant: dict, idx: int) -> str:
    """The claim file name of one slot. Same formula as dispatch_ledger_guard.grant_claim_path (a
    test holds the two together): grant key, expiry, agent, unit, and which copy of that pair."""
    slots = grant.get("slots") or []
    s = slots[idx]
    pair = (str(s.get("agent") or "").lower(), str(s.get("unit") or ""))
    k = sum(1 for o in slots[:idx] if isinstance(o, dict)
            and (str(o.get("agent") or "").lower(), str(o.get("unit") or "")) == pair)
    tag = hashlib.sha256(f"{key}\n{float(grant.get('expires', 0))!r}\n{pair[0]}\n{pair[1]}\n{k}"
                         .encode("utf-8")).hexdigest()[:24]
    return f"dispatch-grant.{tag}.claim"


def prune_grant_claims(grants: dict, now: float) -> None:
    """Remove claim files that belong to no live grant and are older than a grant's whole life.
    A claim of a live grant is never removed, so a spent slot never opens again; once its grant
    has expired the slot cannot open anyway (review RB finding 4)."""
    keep = set()
    for key, g in grants.items():
        try:
            if isinstance(g, dict) and float(g.get("expires", 0)) > now:
                for i, s in enumerate(g.get("slots") or []):
                    if isinstance(s, dict):
                        keep.add(grant_claim_name(key, g, i))
        except (TypeError, ValueError):
            continue
    try:
        for p in grant_path().parent.glob("dispatch-grant.*.claim"):
            try:
                if p.name not in keep and now - p.stat().st_mtime > GRANT_TTL_S:
                    p.unlink()
            except OSError:
                pass
    except OSError:
        pass


def grant_from_prompt(text: str, session_id: str, now: float | None = None) -> str:
    """Write a grant when the owner's message is exactly one accepted form (grant_form) whose slots
    agree with the run path it names, and it passes the older checks too. Returns a note for the
    session ('' when the phrase is absent, quoted, pasted or doubted)."""
    raw = text
    text, wide = grant_text(text), grant_text_wide(text)
    if not grant_phrase(text, wide) or _grant_nonprose(raw):   # the second lock (see GRANT_FORMS)
        return ""
    form = grant_form(raw)                                     # the first lock: an accepted form
    if form is None:
        return GRANT_FORM_NOTE
    now = time.time() if now is None else now
    if not session_id or session_id == UNKNOWN_SESSION:
        return "dispatchwright grant: none written -- the prompt carried no session id."
    target = _grant_target(text)
    if isinstance(target, str):
        return f"dispatchwright grant: none written -- {target}. A path and the phrase are both needed."
    if not _grant_form_agrees(form, target):
        return GRANT_FORM_NOTE
    run, prompt_file, prompt_id = target
    body = prompt_file.read_bytes()
    slots = grant_slots(body.decode("utf-8", errors="replace"))
    if not slots:
        return f"dispatchwright grant: none written -- {prompt_file.name} lists no `fable-*` slot."
    if len(slots) > GRANT_SLOT_MAX:
        return (f"dispatchwright grant: none written -- {prompt_file.name} lists {len(slots)} `fable-*` slots, "
                f"and one message opens at most {GRANT_SLOT_MAX}. Split the units into prompt files of at most "
                f"{GRANT_SLOT_MAX} slots, each started by its own message, or open the tier with the owner's "
                f"quoted word (dispatch_budget_write.py --top-open --owner-word).")
    path = grant_path()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        grants = data.get("grants") if isinstance(data, dict) else None
        grants = grants if isinstance(grants, dict) else {}
    except Exception:
        grants = {}
    key = os.path.normcase(str(prompt_file))
    old = grants.get(key)
    expires = now + GRANT_TTL_S
    try:
        old_live = isinstance(old, dict) and float(old.get("expires", 0)) > now
    except (TypeError, ValueError):
        old_live = False
    if old_live:
        # A second message replaces the grant and never widens it: the slots are the ones both
        # grants hold, used marks carry over, and the expiry stays the first one's.
        pool = [dict(s) for s in old.get("slots") or [] if isinstance(s, dict)]
        kept = []
        for s in slots:
            for o in pool:
                if not o.get("_taken") and o.get("agent") == s["agent"] and o.get("unit") == s["unit"]:
                    o["_taken"] = True
                    kept.append({k: v for k, v in o.items() if k != "_taken"})
                    break
        slots = kept
        expires = float(old["expires"])
        if not slots:   # zero slots is no grant: nothing is written (review RB finding 2)
            return (f"dispatchwright grant: none written -- {prompt_file.name} shares no `fable-*` slot "
                    f"with the live grant it would replace.")
    quote = " ".join(text.split())
    if len(quote) > GRANT_QUOTE_MAX:
        quote = quote[: GRANT_QUOTE_MAX - 3] + "..."
    grants[key] = {
        "session": session_id, "run_folder": str(run), "prompt_file": str(prompt_file),
        "prompt_id": prompt_id, "sha256": hashlib.sha256(body).hexdigest(), "sha_alg": "sha256",
        "slots": slots, "created": now, "expires": expires,
        "expires_iso": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(expires)), "quote": quote,
        "written_by": "dispatch_gate.py",
    }
    _write_json_atomic(path, {"grants": grants})
    prune_grant_claims(grants, now)
    open_slots =[f"{s['agent']}{' for ' + s['unit'] if s.get('unit') else ''}" for s in slots if not s.get("used")]
    return (f"dispatchwright grant: the owner's start message opened {len(open_slots)} designated top-tier "
            f"slot(s) from {prompt_file.name} ({', '.join(open_slots) or 'none left'}), this session only, "
            f"until {grants[key]['expires_iso']}. Each slot opens one launch of that agent type whose ledger "
            f"row says `designated: {prompt_id}`, in dispatch mode; a changed prompt file closes them.")


# ---------------------------------------------------------------------------
# Usage windows (dispatchwright 1.3.0). Duplicated in dispatch_ledger_guard.py
# on purpose: each hook installs alone into ~/.claude/hooks/ and imports nothing
# beside itself.
# ---------------------------------------------------------------------------
WINDOWS_STALE_SECONDS = 15 * 60
WINDOWS_CLOCK_SKEW_SECONDS = 5 * 60
WINDOW_LABELS = (("five_hour", "5h"), ("seven_day", "7d"))


def _argv_path(flag: str) -> Path | None:
    """A fixture path from argv. A relative path that does not exist under the
    cwd is resolved against this hook's own directory, so a controls file can
    say `fixtures/window-fit/<name>` and never an absolute local path (the
    repo's test_release_paths forbids those in tracked files); the fixtures
    are installed beside the hooks for the same reason."""
    argv = sys.argv[1:]
    if flag in argv:
        i = argv.index(flag)
        if i + 1 < len(argv):
            p = Path(argv[i + 1])
            if not p.is_absolute() and not p.exists() and (HOOKS_DIR / p).exists():
                return HOOKS_DIR / p
            return p
    return None


def windows_path() -> Path:
    override = os.environ.get("CLAUDE_USAGE_WINDOWS")
    return Path(override) if override else Path.home() / ".claude" / "usage-windows.json"


def calibration_path() -> Path:
    override = os.environ.get("CLAUDE_USAGE_CALIBRATION")
    return Path(override) if override else Path.home() / ".dispatch" / "usage-calibration.json"


def read_windows(path: Path, fixture: bool = False) -> dict | None:
    """The windows file as a dict, or None when absent, unreadable, not an
    object, or (unless fixture) older than WINDOWS_STALE_SECONDS."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    if fixture:
        return data
    ts = data.get("written_at")
    if isinstance(ts, bool) or not isinstance(ts, (int, float)):
        return None
    age = time.time() - ts
    if not (-WINDOWS_CLOCK_SKEW_SECONDS <= age <= WINDOWS_STALE_SECONDS):
        return None
    return data


def read_calibration(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    return data if isinstance(data, dict) else None


def calibration_state(cal: dict | None, key: str) -> str:
    """'no calibration', 'one data point (N tokens/%)' or 'K samples (N tokens/%)'."""
    entry = ((cal or {}).get("windows") or {}).get(key) if isinstance((cal or {}).get("windows"), dict) else None
    if not isinstance(entry, dict):
        return "no calibration"
    tpp = entry.get("tokens_per_percent")
    samples = entry.get("samples")
    if isinstance(tpp, bool) or not isinstance(tpp, (int, float)) or tpp <= 0:
        return "no calibration"
    if not isinstance(samples, int) or samples < 1:
        return "no calibration"
    if samples == 1:
        return f"one data point ({int(tpp)} tokens/%)"
    return f"{samples} samples ({int(tpp)} tokens/%)"


def _local(ts, fmt: str) -> str:
    try:
        return time.strftime(fmt, time.localtime(float(ts)))
    except Exception:
        return ""


def windows_line(windows: dict | None, cal: dict | None, path: Path) -> str:
    """The one line the plan turn reads. Never raises."""
    try:
        if windows is None:
            return (
                f"dispatchwright windows: no fresh reading ({path} absent, unreadable, or older "
                f"than {WINDOWS_STALE_SECONDS // 60} min) -- the plan must ASK the owner, one line, "
                "for percent used and reset time for the 5-hour and 7-day windows, and any "
                "per-model window they track, before fitting the table. Never guess a window."
            )
        segs = []
        for key, label in WINDOW_LABELS:
            w = windows.get(key)
            if isinstance(w, dict) and isinstance(w.get("used_percentage"), (int, float)):
                seg = f"{label} {w['used_percentage']}% used"
                when = _local(w.get("resets_at"), "%H:%M" if key == "five_hour" else "%a %H:%M")
                if when:
                    seg += f", resets {when}"
                seg += f"; calibration {calibration_state(cal, key)}"
                segs.append(seg)
            else:
                segs.append(f"{label} not in the reading")
        read_at = _local(windows.get("written_at"), "%H:%M")
        return (
            f"dispatchwright windows (read {read_at} from {path}): " + " · ".join(segs) +
            ". Fill the plan table's window column from these through dispatchwright's references/window-fit.md; "
            "'no calibration' means ask the owner for that window's allowance in tokens; ask "
            "only for a per-model window the owner tracks by hand."
        )
    except Exception:
        return (
            "dispatchwright windows: the reading could not be interpreted -- the plan must ASK "
            "the owner for percent used and reset time per window before fitting the table."
        )


RESET_EVE_HOURS = 48       # the 7-day window resets within this many hours
RESET_EVE_AIM = 100.0      # owner 2026-10-01: unused weekly allowance is lost; a cut-off at 100% is fine
RESET_EVE_CATCHUP_HOURS = 6  # back on pace within this many hours of reset eve starting
# Weekly points one lane burns per hour. A DEFAULT, not a measurement on this machine: dispatchwright's
# budget file `lane_pt_per_hour` (from the owner's dated lane-rate table in the local overlay)
# replaces it, and DISPATCH_PT_PER_LANE_HOUR overrides it for a test. The value is the Opus
# build-lane example row in dispatchwright's references/accounting.md; every printed line that uses it
# says "default", so nobody reads it as this rig's rate (K8a, audit K7-2-23).
DEFAULT_PT_PER_LANE_HOUR = float(os.environ.get("DISPATCH_PT_PER_LANE_HOUR", "0.22"))
LANE_RATE_SOURCE = ("default, not a measurement: dispatchwright accounting.md example row; "
                    "set lane_pt_per_hour in the budget file")
DEFAULT_CEILING = 6


def _iso(ts) -> float | None:
    """Epoch seconds from `YYYY-MM-DDTHH:MM:SSZ`, else None."""
    if not isinstance(ts, str):
        return None
    try:
        from datetime import datetime, timezone
        return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
    except Exception:
        return None


def read_budget(now: float | None = None, path: Path | None = None) -> dict | None:
    """dispatchwright's budget decision file while unexpired, else None. Never raises."""
    try:
        if path is None:
            override = os.environ.get("DISPATCH_BUDGET_FILE")
            path = Path(override) if override else Path.home() / ".dispatch" / "budget-decision.json"
        d = json.loads(path.read_text(encoding="utf-8"))
        exp = _iso(d.get("expires_at")) if isinstance(d, dict) else None
        if exp is None or exp <= (time.time() if now is None else now):
            return None
        return d
    except Exception:
        return None


def _num(v) -> float | None:
    return None if isinstance(v, bool) or not isinstance(v, (int, float)) else float(v)


BUDGET_WRITER_ID = "dispatch_budget_write"
BUDGET_STAMP_KEY = "content_sha256"
TURBO_ALL_UNITS, TURBO_WRITERS = 12, 6


def budget_stamp_ok(d) -> bool:
    """The budget writer's stamp, checked the way dispatch_ledger_guard.py checks it (duplicated on
    purpose: each hook installs alone): its writer id and the SHA-256 of the canonical JSON
    without the hash key."""
    import hashlib
    if not isinstance(d, dict) or d.get("writer") != BUDGET_WRITER_ID:
        return False
    body = {k: v for k, v in d.items() if k != BUDGET_STAMP_KEY}
    want = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    return d.get(BUDGET_STAMP_KEY) == want


def cap_text(b: dict) -> str:
    """The cap the ledger guard will hold, as the reset-eve line states it (RV-SKILLS-WF F12; the
    rig-aware turbo, owner 2026-10-20, reversed the 2026-10-16 no-cap ruling): a stamped turbo file
    gives 12 units with 6 writers, or the user's lower number as written (1..6); an unstamped turbo
    file gives 6; another file's number is printed as written; no file gives 6."""
    ceiling = b.get("parallel_ceiling") if isinstance(b, dict) else None
    numeric = isinstance(ceiling, int) and not isinstance(ceiling, bool)
    if isinstance(b, dict) and b.get("mode") == "turbo":
        if not budget_stamp_ok(b):
            return f"cap = {DEFAULT_CEILING} (a turbo file without the writer's stamp)"
        if numeric:
            return (f"cap = {max(1, min(ceiling, TURBO_WRITERS))} (the turbo answer, a lower number; "
                    "heavy launches through the rig gate)")
        return (f"cap = {TURBO_ALL_UNITS} units, {TURBO_WRITERS} writers (stamped rig-aware turbo; "
                "heavy launches through the rig gate)")
    if numeric:
        return f"cap = the budget file parallel_ceiling {ceiling}"
    return f"cap = {DEFAULT_CEILING} (no unexpired budget file)"


def reset_eve_line(windows: dict | None, now: float | None = None, budget: dict | None = None) -> str:
    """On reset eve, the fill target as a line; '' otherwise. Printed on EVERY
    prompt, not only a fan-out one: twice (2026-10-01, 2026-10-06) reset eve was
    a mode label and a prose rule, and the lanes stayed light. Observation 0350:
    the line reads the owner's target (`target_pct` by `target_at`), the file's
    real ceiling and the newest reading, with its age. Never raises."""
    try:
        now = time.time() if now is None else now
        w = (windows or {}).get("seven_day")
        if not isinstance(w, dict):
            return ""
        used, resets = _num(w.get("used_percentage")), _num(w.get("resets_at"))
        if used is None or resets is None:
            return ""
        b = budget if isinstance(budget, dict) else {}
        read_at = _num((windows or {}).get("written_at"))
        # The newest reading wins: the budget file's two typed ones over a lagging meter file.
        src = "meter file"
        for key, name in (("owner_reading", "owner reading"), ("app_reading", "app reading")):
            typed = b.get(key) if isinstance(b.get(key), dict) else {}
            t_used, t_read = _num(typed.get("weekly_pct")), _iso(typed.get("read_at"))
            if t_used is not None and t_read is not None and (read_at is None or t_read > read_at):
                used, read_at, src = t_used, t_read, name
        age = f", read {int((now - read_at) // 60)} min ago from the {src}" if read_at else ""
        cap = cap_text(b)
        rate_pl = _num(b.get("lane_pt_per_hour"))
        lane_src = "budget file lane_pt_per_hour" if rate_pl and rate_pl > 0 else LANE_RATE_SOURCE
        rate_pl = rate_pl if rate_pl and rate_pl > 0 else DEFAULT_PT_PER_LANE_HOUR
        hours = (resets - now) / 3600.0
        if not (0 < hours <= RESET_EVE_HOURS):
            return ""
        real = ("REAL WORK ONLY (owner 2026-10-06): each lane must serve a planned row with clear "
                "blockers; never an extra review or filler to burn usage. If nothing real is "
                "unblocked, say so and let the gap stand.")
        # One verdict for one meter (observation 0712): the launch throttle's slow-band note
        # once said "one unit at a time" on the turn this line said FILL. Name which wins.
        real += (" This line outranks the launch throttle's slow-band note (reset-eve > pace); "
                 "its stop band (95%) still blocks.")
        t_pct, t_at = _num(b.get("target_pct")), _iso(b.get("target_at"))
        if t_pct is not None and t_at is not None and 0 < t_pct <= 100 and t_at > now:
            # The owner's own goal replaces PACE and the default aim (observation 0350).
            t_hours = (t_at - now) / 3600.0
            when = time.strftime("%Y-%m-%d %H:%MZ", time.gmtime(t_at))
            if used >= t_pct:
                return (f"RESET-EVE HOLD (dispatchwright): 7d {used:g}% used{age}; the owner's target "
                        f"{t_pct:g}% by {when} is met. Launch nothing new to burn usage; {cap}.")
            need = (t_pct - used) / t_hours
            lanes = max(1, int(-(-need // rate_pl)))
            return (f"RESET-EVE FILL (dispatchwright): 7d {used:g}% used{age}; the owner's target "
                    f"{t_pct:g}% by {when} ({t_hours:.1f} h) needs {need:.2f} pt/h = about {lanes} "
                    f"lanes at ~{rate_pl:g} pt/h each ({lane_src}); {cap}. {real}")
        if used >= RESET_EVE_AIM - 2:
            return ""
        rate = (RESET_EVE_AIM - used) / hours
        # Owner 2026-10-06: once reset eve starts, get back ON or AHEAD of pace first,
        # not just reach the aim by the end. PACE = elapsed share of the 7-day window.
        pace = 100.0 * (1.0 - hours / 168.0)
        gap = used - pace
        catch = ""
        if gap < 0:
            catch_rate = 100.0 / 168.0 + (-gap) / RESET_EVE_CATCHUP_HOURS
            rate = max(rate, catch_rate)
            catch = (f"BEHIND PACE by {-gap:.1f} (PACE {pace:.1f}): catching up within "
                     f"{RESET_EVE_CATCHUP_HOURS} h needs {catch_rate:.2f} pt/h; run at the cap "
                     "until the gap is >= 0, then hold at or above pace. ")
        lanes = max(1, int(-(-rate // rate_pl)))
        if gap >= 0:
            # Owner 2026-10-06: at pace, slow down to match it; do not race past it.
            return (
                f"RESET-EVE HOLD (dispatchwright): 7d {used:g}% used{age}, resets in {hours:.1f} h; AT/AHEAD OF "
                f"PACE (PACE {pace:.1f}, gap +{gap:.1f}). Hold, do not race: {rate:.2f} pt/h reaches "
                f"{RESET_EVE_AIM:.0f}% at the reset = about {lanes} lane(s) at ~{rate_pl:g} pt/h "
                f"each ({lane_src}). Launch nothing new while the running lanes cover it; {cap}."
            )
        return (
            f"RESET-EVE FILL (dispatchwright): 7d {used:g}% used{age}, resets in {hours:.1f} h; {catch}aim "
            f"{RESET_EVE_AIM:.0f}% needs {rate:.2f} pt/h = about {lanes} lanes at "
            f"~{rate_pl:g} pt/h each ({lane_src}). Fill to that, not past it ({cap}); re-read the "
            f"meter every tick: overshooting pace is as wrong as lagging it. {real}"
        )
    except Exception:
        return ""


def windows_context() -> str:
    """Fixture paths from argv win; otherwise the live paths with freshness."""
    fixture = _argv_path("--windows-file")
    wpath = fixture or windows_path()
    windows = read_windows(wpath, fixture=fixture is not None)
    cal = read_calibration(_argv_path("--calibration-file") or calibration_path())
    return windows_line(windows, cal, wpath)


def _run_gate(payload, tmp: Path, env_extra: dict | None = None) -> tuple[int, str, Path]:
    """Run this file as the real hook, in a subprocess, against a temp flag and
    a temp patterns file. Asserting on the real exit code is the point: the one
    property this hook must never lose is that it exits 0 no matter what.

    The third value is the payload session's own entry (S9 R8): the gate no longer writes the old
    single file, so "the flag" a case checks is the entry the guard reads for that session. Every
    entry is cleared first, as the old single file was."""
    import shutil
    base = tmp / "flag.json"
    if base.exists():
        base.unlink()
    shutil.rmtree(base.with_name(base.stem + ".d"), ignore_errors=True)
    env = dict(os.environ)
    env["CLAUDE_DISPATCH_FLAG"] = str(base)
    env["CLAUDE_DISPATCH_PATTERNS"] = str(patterns_path())
    # Isolate every case from the live windows file: a fresh reading on the rig
    # must not change what the older cases see.
    env["CLAUDE_USAGE_WINDOWS"] = str(tmp / "no-usage-windows.json")
    env["CLAUDE_USAGE_CALIBRATION"] = str(tmp / "no-usage-calibration.json")
    env["DISPATCH_BUDGET_FILE"] = str(tmp / "no-budget-decision.json")   # and the live budget file
    env.update(env_extra or {})
    flag_base = Path(env["CLAUDE_DISPATCH_FLAG"])
    sid = entry_session(payload.get("session_id") if isinstance(payload, dict) else None)
    flag_file = (flag_base.with_name(flag_base.stem + ".d")
                 / (hashlib.sha256(sid.encode("utf-8")).hexdigest()[:32] + ".json"))
    proc = subprocess.run(
        [sys.executable, str(Path(__file__).resolve())],
        input=payload if isinstance(payload, str) else json.dumps(payload),
        capture_output=True,
        text=True,
        env=env,
    )
    return proc.returncode, proc.stdout, flag_file


def selftest() -> int:
    """Exit non-zero if the pattern file is unusable, the two sample prompts
    don't discriminate, the flag written is one the guard cannot use, or the
    hook exits non-zero on any input. Checks the machinery, not live hook I/O:
    the real ~/.claude/dispatch-mode.d/ folder and old dispatch-mode.json are never touched."""
    problems = []
    try:
        patterns = load_patterns()
    except FileNotFoundError:
        print(f"DISPATCH_GATE SELFTEST FAIL: {patterns_path()} not found")
        return 2
    if not patterns:
        problems.append("dispatch_patterns.txt is empty -- the gate would never fire")
    for pat in patterns:
        try:
            re.compile(pat)
        except re.error as e:
            problems.append(f"pattern {pat!r} does not compile: {e}")
    fan_out_sample = "Rebuild the whole estate -- every repo, every skill, sweep all of it."
    ordinary_sample = "Can you fix the typo in the README on line 12?"
    hit = first_match(fan_out_sample, patterns) if patterns else None
    miss = first_match(ordinary_sample, patterns) if patterns else "n/a"
    if not hit:
        problems.append(f"fan-out sample did not match any pattern: {fan_out_sample!r}")
    if miss:
        problems.append(f"ordinary sample matched {miss!r} and should not have: {ordinary_sample!r}")

    # Audit A6b-13: everyday words armed the gate and plain fan-out requests did not. Each let-through
    # line stands beside the nearest one that must still arm.
    for prompt in ("everything looks good, thanks", "rebuild the page", "read all of this file",
                   "does every hook run?", "the agents finished", "the two agents finished", "3 agents left"):
        got = first_match(prompt, patterns)
        if got:
            problems.append(f"an everyday prompt armed the gate on {got!r}: {prompt!r}")
    for prompt in ("fix everything in the backlog", "audit everything", "rebuild all the pages",
                   "rebuild our skill packs", "do all of this", "do all of this before the file freeze",
                   "go through all of these files", "check every hook", "does it work? then fix every hook",
                   "split this over ten agents", "fan this out", "launch six subagents to read these",
                   "use 12 agents", "run it with two agents", "run it across the 14 repos"):
        if not first_match(prompt, patterns):
            problems.append(f"a fan-out request did not arm the gate: {prompt!r}")

    # Second positive control, added 2026-09-10 (estate findings
    # dispatch-patterns-miss-reproduced / selftests-pass-but-do-not-cover-the-known-miss /
    # dispatch-gate-patterns-have-no-positive-control-against-a-real-prompt). The
    # ONLY positive control above is a sentence the author wrote to contain the
    # patterns, which can never catch a vocabulary gap -- it is exactly how this
    # gate missed the largest fan-out request this rig has seen (observation 0016).
    # This is that real, verbatim prompt fragment, kept as a standing regression
    # fixture rather than a synthetic example, per the rule that a trigger's test
    # set must sample the requester's distribution, not the author's.
    real_fan_out_sample = (
        "I want to do a complete estate sweep, run that routine but also lets "
        "analyze every skill, project, routine"
    )
    hit2 = first_match(real_fan_out_sample, patterns) if patterns else None
    if not hit2:
        problems.append(
            f"real observed fan-out prompt did not match any pattern (observation 0016 "
            f"regression): {real_fan_out_sample!r}"
        )

    # Third control, added 2026-09-14 (observation 0079): a pasted terminal
    # session. The owner pasted this hook's own --selftest output back into
    # chat; its success line quoted the word the fan-out sample matched, so the
    # proof that the gate worked tripped the gate. This is that real paste,
    # with the account name in the prompt lines replaced by `owner`. Asserted
    # three ways: raw it must still match (or the sample proves nothing about
    # the strip), stripped it must not, and a request typed above the paste
    # must survive the strip.
    pasted_terminal_sample = (
        'PS C:\\Users\\owner> Copy-Item "C:\\path\\to\\claude-skills\\.claude'
        '\\hooks\\dispatch_gate.py" "$HOME\\.claude\\hooks\\dispatch_gate.py"; python '
        '"$HOME\\.claude\\hooks\\dispatch_gate.py" --selftest\n'
        "dispatch_gate selftest: OK (17 pattern(s) armed; fan-out sample matched 'rebuild', real "
        "observed fan-out prompt (observation 0016) matched 'every (skill|plugin|routine|task|hook|"
        "project|repo)', ordinary sample matched nothing; flag readable by the guard, session-less "
        "prompts write the sentinel; exits 0 on all 5 broken-input cases and still fires past an "
        "uncompilable pattern)\n"
        "PS C:\\Users\\owner> python sweep_status.py\n"
        "sweep all: every repo read, 14 clean\n"
        "PS C:\\Users\\owner>"
    )
    if patterns and not first_match(pasted_terminal_sample, patterns):
        problems.append("the pasted-terminal sample no longer contains a trigger word, so it cannot "
                        "prove the strip works; re-capture it")
    pasted_hit = first_match(strip_pasted_terminal(pasted_terminal_sample), patterns) if patterns else None
    if pasted_hit:
        problems.append(f"a pasted terminal session matched {pasted_hit!r}; pasted output is data, "
                        f"not a request (observation 0079)")
    typed_above_paste = "Rebuild the whole estate once you have read this:\n" + pasted_terminal_sample
    if patterns and not first_match(strip_pasted_terminal(typed_above_paste), patterns):
        problems.append("a request typed above a pasted terminal session was stripped with it; only "
                        "the span between the first and last prompt lines may be dropped")

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)

        # --- the flag has to be one the guard can act on ------------------
        code, out, flag_file = _run_gate(
            {"session_id": "sess-1", "prompt": fan_out_sample, "cwd": str(tmp)}, tmp
        )
        if code != 0:
            problems.append(f"a matching prompt exited {code}; this hook must always exit 0")
        if not flag_file.exists():
            problems.append("a matching prompt wrote no flag file, so the guard can never arm")
        else:
            flag = json.loads(flag_file.read_text(encoding="utf-8"))
            if flag.get("session_id") != "sess-1":
                problems.append(f"the flag did not record the payload's session id: {flag!r}")
            if not isinstance(flag.get("ts"), (int, float)):
                problems.append("the flag carries no numeric ts, so the guard reads it as stale")
        if "additionalContext" not in out:
            problems.append("a matching prompt printed no additionalContext")

        # D1 pairing: no session id in the payload must still produce a flag
        # carrying the sentinel the guard treats as uncorrelatable. If this
        # wrote an empty session id, or no flag, a session-less fan-out would
        # arm nothing and every Task call that turn would go untiered.
        code, out, flag_file = _run_gate({"prompt": fan_out_sample, "cwd": str(tmp)}, tmp)
        if code != 0:
            problems.append(f"a session-less matching prompt exited {code}; must be 0")
        if not flag_file.exists():
            problems.append("D1: a session-less matching prompt wrote no flag at all")
        else:
            flag = json.loads(flag_file.read_text(encoding="utf-8"))
            if flag.get("session_id") != UNKNOWN_SESSION:
                problems.append(
                    f"D1: a session-less prompt must write the {UNKNOWN_SESSION!r} sentinel the "
                    f"guard keys on, not {flag.get('session_id')!r}"
                )

        # The sentinel is defended twice on purpose -- main() substitutes it and
        # write_flag substitutes it again -- because an empty session id on the
        # flag is a silent hole: the guard would read the flag as belonging to
        # some other session and enforce nothing. Pin both layers, so removing
        # either one is visible here even though the other still covers it.
        direct = tmp / "direct-flag.json"
        os.environ["CLAUDE_DISPATCH_FLAG"] = str(direct)
        try:
            write_flag("")
            # S9 R8: the sentinel lands in the session-less entry, and the old single file is never
            # written again.
            if json.loads(entry_path("").read_text(encoding="utf-8")).get("session_id") != UNKNOWN_SESSION:
                problems.append(f"write_flag('') must record the {UNKNOWN_SESSION!r} sentinel")
            if direct.exists():
                problems.append("write_flag wrote the old single flag file; it must never write it again")
            # Per session: a second session's write and clear leave the first one's entry alone.
            write_flag("sess-a")
            write_flag("sess-b")
            clear_flag("sess-b")
            if not entry_path("sess-a").exists() or entry_path("sess-b").exists():
                problems.append("S9 R8: clearing one session's entry touched another, or did not clear its own")
        finally:
            os.environ.pop("CLAUDE_DISPATCH_FLAG", None)

        # --- an ordinary prompt arms nothing ------------------------------
        code, out, flag_file = _run_gate(
            {"session_id": "sess-1", "prompt": ordinary_sample, "cwd": str(tmp)}, tmp
        )
        if code != 0:
            problems.append(f"an ordinary prompt exited {code}; must be 0")
        if flag_file.exists():
            problems.append("an ordinary prompt armed dispatch mode; it must not")
        if out.strip():
            problems.append(f"an ordinary prompt printed output: {out!r}")

        # --- a pasted terminal session arms nothing, through the real main() ---
        code, out, flag_file = _run_gate(
            {"session_id": "sess-1", "prompt": pasted_terminal_sample, "cwd": str(tmp)}, tmp
        )
        if code != 0:
            problems.append(f"a pasted terminal session exited {code}; must be 0")
        if flag_file.exists() or out.strip():
            problems.append("a pasted terminal session armed dispatch mode through main(); "
                            "strip_pasted_terminal is not wired in")

        # --- fail open on every broken input ------------------------------
        # The bad regex goes FIRST on purpose. With it last, a good pattern
        # earlier in the file matches and re.error never fires, so the case
        # proves nothing -- which is exactly how this fixture read until a
        # mutation test showed it passing against a gate that had no re.error
        # handling at all.
        broken_patterns = tmp / "broken.txt"
        broken_patterns.write_text("[unclosed(\nrebuild\n", encoding="utf-8")
        # A flag path whose parent is a regular file: mkdir throws, which is the
        # real-world shape of an unwritable home directory.
        blocker = tmp / "blocker"
        blocker.write_text("not a directory", encoding="utf-8")
        fail_open = [
            ("unparseable stdin", "{not json", {}),
            ("empty stdin", "", {}),
            ("stdin that is not an object", "[1, 2, 3]", {}),
            ("a missing patterns file", {"session_id": "s", "prompt": fan_out_sample},
             {"CLAUDE_DISPATCH_PATTERNS": str(tmp / "does-not-exist.txt")}),
            ("an unwritable flag path", {"session_id": "s", "prompt": fan_out_sample},
             {"CLAUDE_DISPATCH_FLAG": str(blocker / "flag.json")}),
        ]
        broken_input_cases = len(fail_open)
        for label, payload, extra in fail_open:
            try:
                code, _, _ = _run_gate(payload, tmp, extra)
            except Exception as e:
                problems.append(f"the selftest itself could not run the {label} case: {e}")
                continue
            if code != 0:
                problems.append(f"{label}: exited {code}. This hook must fail OPEN on every input.")

        # One uncompilable line must not disarm the patterns after it. Exiting 0
        # is not enough here -- a gate that swallows the error and fires nothing
        # also exits 0, and then every fan-out that turn arms no flag and the
        # guard never enforces. So assert the gate still FIRES.
        code, out, flag_file = _run_gate(
            {"session_id": "sess-1", "prompt": fan_out_sample, "cwd": str(tmp)},
            tmp,
            {"CLAUDE_DISPATCH_PATTERNS": str(broken_patterns)},
        )
        if code != 0:
            problems.append(f"a patterns file with a broken regex exited {code}; must be 0")
        if not flag_file.exists() or "additionalContext" not in out:
            problems.append(
                "a broken regex on the first line disarmed the patterns after it: the gate "
                "neither wrote a flag nor added context for a prompt that still matches"
            )

        # --- the usage-windows line (dispatchwright 1.3.0) --------------------
        # The shape is the documented statusline payload as usage_windows.py
        # writes it; only written_at is minted here, the same way the flag's
        # ts is minted above.
        def _windows_file(name: str, written_at: float, five: float = 23.5) -> Path:
            p = tmp / name
            p.write_text(json.dumps({
                "written_at": written_at,
                "model": {"id": "claude-opus-5", "display_name": "Opus"},
                "five_hour": {"used_percentage": five, "resets_at": 1738425600},
                "seven_day": {"used_percentage": 41.2, "resets_at": 1738857600},
                "spend_limit": None,
            }), encoding="utf-8")
            return p

        fresh_windows = _windows_file("fresh-windows.json", time.time())
        stale_windows = _windows_file("stale-windows.json", time.time() - WINDOWS_STALE_SECONDS - 60)
        corrupt_windows = tmp / "corrupt-windows.json"
        corrupt_windows.write_text("{not json", encoding="utf-8")
        cal_two = tmp / "cal-two.json"
        cal_two.write_text(json.dumps({"windows": {
            "five_hour": {"tokens_per_percent": 41000, "samples": 3},
            "seven_day": {"tokens_per_percent": 250000, "samples": 1},
        }}), encoding="utf-8")
        windows_cases = [
            ("a fresh windows file", {"CLAUDE_USAGE_WINDOWS": str(fresh_windows),
                                      "CLAUDE_USAGE_CALIBRATION": str(cal_two)},
             ("5h 23.5% used", "7d 41.2% used", "3 samples (41000 tokens/%)", "one data point (250000 tokens/%)"),
             ("must ASK",)),
            ("a fresh windows file with no calibration", {"CLAUDE_USAGE_WINDOWS": str(fresh_windows)},
             ("5h 23.5% used", "no calibration"), ("must ASK",)),
            ("a stale windows file", {"CLAUDE_USAGE_WINDOWS": str(stale_windows)},
             ("must ASK",), ("5h 23.5%",)),
            ("an absent windows file", {}, ("must ASK",), ("5h 23.5%",)),
            ("a corrupt windows file", {"CLAUDE_USAGE_WINDOWS": str(corrupt_windows)},
             ("must ASK",), ("5h 23.5%",)),
        ]
        for label, extra, wants, must_nots in windows_cases:
            code, out, flag_file = _run_gate(
                {"session_id": "sess-1", "prompt": fan_out_sample, "cwd": str(tmp)}, tmp, extra
            )
            if code != 0:
                problems.append(f"windows: {label} exited {code}; must be 0")
            if "additionalContext" not in out:
                problems.append(f"windows: {label} lost the base additionalContext")
            for want in wants:
                if want not in out:
                    problems.append(f"windows: {label} -- context lacks {want!r}")
            for must_not in must_nots:
                if must_not in out:
                    problems.append(f"windows: {label} -- context wrongly carries {must_not!r}")
        # Fixture mode on argv skips the freshness check (a controls runner can
        # hand a file but cannot mint a timestamp) and must still exit 0.
        proc = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "--windows-file", str(stale_windows),
             "--calibration-file", str(cal_two)],
            input=json.dumps({"session_id": "sess-1", "prompt": fan_out_sample, "cwd": str(tmp)}),
            capture_output=True, text=True,
            env={**os.environ, "CLAUDE_DISPATCH_FLAG": str(tmp / "argv-flag.json"),
                 "CLAUDE_DISPATCH_PATTERNS": str(patterns_path())},
        )
        if proc.returncode != 0 or "5h 23.5% used" not in proc.stdout:
            problems.append("windows: --windows-file fixture mode did not read the file as current")
        # A windows line must never be a reason to block: an ordinary prompt
        # with a fresh file still arms nothing and prints nothing.
        code, out, flag_file = _run_gate(
            {"session_id": "sess-1", "prompt": ordinary_sample, "cwd": str(tmp)}, tmp,
            {"CLAUDE_USAGE_WINDOWS": str(fresh_windows)},
        )
        if code != 0 or flag_file.exists() or out.strip():
            problems.append("windows: an ordinary prompt with a fresh windows file armed or printed something")

    # --- the reset-eve fill line (2026-10-06) -----------------------------------
    t0 = 1_800_000_000.0
    eve_on = reset_eve_line({"seven_day": {"used_percentage": 69, "resets_at": t0 + 32 * 3600}}, now=t0)
    if "RESET-EVE FILL" not in eve_on or "lanes" not in eve_on:
        problems.append("reset-eve: 69% used with 32 h left printed no fill line")
    if "REAL WORK ONLY" not in eve_on:
        problems.append("reset-eve: the fill line dropped the real-work-only rule")
    if "BEHIND PACE" not in eve_on:
        problems.append("reset-eve: 69% used at PACE ~81 did not say it is behind pace")
    ahead = reset_eve_line({"seven_day": {"used_percentage": 90, "resets_at": t0 + 32 * 3600}}, now=t0)
    if "RESET-EVE HOLD" not in ahead or "BEHIND PACE" in ahead:
        problems.append("reset-eve: 90% used at PACE ~81 should print the HOLD line, not a fill")
    # Observation 0350: the owner's target, the file's ceiling, the reading's age.
    t1 = 1_791_390_240.0  # 2026-10-07 16:24:00Z
    reset1 = t1 + (6 * 3600 + 36 * 60) + 3600  # the reset an hour after the target
    tgt = {"expires_at": "2026-10-07T18:24:00Z", "parallel_ceiling": 7, "target_pct": 98,
           "target_at": "2026-10-07T22:00:00Z"}
    win1 = {"written_at": t1 - 7200, "seven_day": {"used_percentage": 92, "resets_at": reset1}}
    line = reset_eve_line(win1, now=t1, budget=tgt)
    for want in ("target 98% by 2026-10-07 22:00Z", "needs 1.07 pt/h", "parallel_ceiling 7",
                 "read 120 min ago"):
        if want not in line:
            problems.append(f"reset-eve 0350: the target line lacks {want!r}: {line!r}")
    if "PACE" in line or "aim 100%" in line:
        problems.append(f"reset-eve 0350: a set target still printed PACE or the default aim: {line!r}")
    met = reset_eve_line({"seven_day": {"used_percentage": 98, "resets_at": reset1}}, now=t1, budget=tgt)
    if "RESET-EVE HOLD" not in met or "is met" not in met:
        problems.append(f"reset-eve 0350: a met target did not print HOLD: {met!r}")
    newer = {**tgt, "owner_reading": {"weekly_pct": 93, "read_at": "2026-10-07T16:20:00Z"}}
    if "93% used, read 4 min ago from the owner reading" not in reset_eve_line(win1, now=t1, budget=newer):
        problems.append("reset-eve 0350: a newer owner reading did not replace the lagging meter file")
    # Observation 0890: the newest of the meter file, owner_reading and app_reading wins, and is named.
    for label, o_at, a_at, want in (
            ("a newer app reading", "2026-10-07T16:10:00Z", "2026-10-07T16:20:00Z",
             "95% used, read 4 min ago from the app reading"),
            ("a newer owner reading", "2026-10-07T16:20:00Z", "2026-10-07T16:10:00Z",
             "93% used, read 4 min ago from the owner reading"),
            ("an app reading with no owner reading", None, "2026-10-07T16:20:00Z",
             "95% used, read 4 min ago from the app reading"),
            ("an app reading older than the meter file", None, "2026-10-07T14:00:00Z",
             "92% used, read 120 min ago from the meter file"),
            ("an app reading with no time", None, "soon", "92% used, read 120 min ago from the meter file")):
        both = {**tgt, "app_reading": {"weekly_pct": 95, "read_at": a_at}}
        if o_at:
            both["owner_reading"] = {"weekly_pct": 93, "read_at": o_at}
        got = reset_eve_line(win1, now=t1, budget=both)
        if want not in got:
            problems.append(f"reset-eve 0890: {label} printed {got[:120]!r}, want {want!r}")
    if "cap = 6 (no unexpired budget file)" not in eve_on:
        problems.append("reset-eve 0350: with no budget file the line does not say the default cap")
    if "lanes at ~0.22 pt/h" not in eve_on or "lanes at ~0.5 pt/h" not in reset_eve_line(
            {"seven_day": {"used_percentage": 69, "resets_at": t0 + 32 * 3600}}, now=t0,
            budget={"lane_pt_per_hour": 0.5}):
        problems.append("reset-eve 0349: the lane rate is not the default or the budget file's")
    if "default, not a measurement" not in eve_on:
        problems.append("reset-eve K8a: the built-in lane rate is not labelled a default")
    with tempfile.TemporaryDirectory() as td:
        bf = Path(td) / "b.json"
        bf.write_text(json.dumps({**tgt, "expires_at": "2026-10-07T16:00:00Z"}), encoding="utf-8")
        if read_budget(now=t1, path=bf) is not None:
            problems.append("reset-eve 0350: an expired budget file was read as current")
        bf.write_text(json.dumps(tgt), encoding="utf-8")
        if (read_budget(now=t1, path=bf) or {}).get("parallel_ceiling") != 7:
            problems.append("reset-eve 0350: an unexpired budget file was not read")
    # RV-SKILLS-WF F12: the cap line prints the guard's reading of the rig-aware turbo, never the
    # reversed 2026-10-16 "no lane cap": a stamped turbo file gives 12 units (6 writers), its numeric
    # answer holds as written (1..6), an unstamped turbo file gives 6.
    import hashlib

    def stamped(body):
        d = dict(body, writer="dispatch_budget_write")
        d["content_sha256"] = hashlib.sha256(
            json.dumps(d, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
        return d
    eve_win = {"seven_day": {"used_percentage": 69, "resets_at": t0 + 32 * 3600}}
    turbo_b = {"mode": "turbo", "expires_at": "2027-01-01T00:00:00Z"}
    for label, b, want in (("a stamped rig-aware turbo file", stamped(turbo_b), "cap = 12 units, 6 writers"),
                           ("a stamped turbo file with a null ceiling", stamped(dict(turbo_b, parallel_ceiling=None)),
                            "cap = 12 units, 6 writers"),
                           ("a stamped turbo answer of 3", stamped(dict(turbo_b, parallel_ceiling=3)), "cap = 3"),
                           ("an unstamped turbo file with a null ceiling", dict(turbo_b, parallel_ceiling=None),
                            "cap = 6 (a turbo file without the writer's stamp)")):
        got = reset_eve_line(eve_win, now=t0, budget=b)
        if want not in got or "no lane cap" in got:
            problems.append(f"reset-eve F12: {label} printed {got[-160:]!r}, want {want!r}")
    # RV-SKILLS-WF F19: the reset-eve line honours --windows-file and --budget-file in fixture mode,
    # so a control never reads the live meter or budget file.
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        eve_file = tdp / "eve-windows.json"
        eve_file.write_text(json.dumps({"seven_day": {"used_percentage": 50, "resets_at": time.time() + 10 * 3600}}),
                            encoding="utf-8")
        far_file = tdp / "far-windows.json"
        far_file.write_text(json.dumps({"seven_day": {"used_percentage": 50, "resets_at": time.time() - 3600}}),
                            encoding="utf-8")
        bfile = tdp / "turbo.json"
        bfile.write_text(json.dumps(stamped(dict(turbo_b, expires_at="2999-01-01T00:00:00Z"))), encoding="utf-8")
        live_eve = tdp / "live-eve.json"
        live_eve.write_text(json.dumps({"written_at": int(time.time()), "seven_day": {
            "used_percentage": 50, "resets_at": time.time() + 10 * 3600}}), encoding="utf-8")

        def gate_argv(argv, live):
            env = dict(os.environ, CLAUDE_DISPATCH_FLAG=str(tdp / "flag.json"),
                       CLAUDE_DISPATCH_PATTERNS=str(patterns_path()), CLAUDE_USAGE_WINDOWS=str(live),
                       DISPATCH_BUDGET_FILE=str(tdp / "no-budget.json"))
            return subprocess.run([sys.executable, str(Path(__file__).resolve())] + argv,
                                  input=json.dumps({"session_id": "s", "prompt": ordinary_sample}),
                                  capture_output=True, text=True, env=env)
        r = gate_argv(["--windows-file", str(eve_file), "--budget-file", str(bfile)], tdp / "absent.json")
        if "RESET-EVE" not in r.stdout or "cap = 12 units" not in r.stdout:
            problems.append(f"reset-eve F19: --windows-file / --budget-file were not read in fixture mode: {r.stdout[-200:]!r}")
        r = gate_argv(["--windows-file", str(far_file)], live_eve)
        if r.stdout.strip():
            problems.append(f"reset-eve F19: a far-from-reset --windows-file still printed the live eve line: {r.stdout[-200:]!r}")
    for case, win in (("far", {"seven_day": {"used_percentage": 50, "resets_at": t0 + 100 * 3600}}),
                      ("past", {"seven_day": {"used_percentage": 50, "resets_at": t0 - 3600}}),
                      ("full", {"seven_day": {"used_percentage": 99, "resets_at": t0 + 3600}}),
                      ("absent", None), ("corrupt", {"seven_day": {"used_percentage": "x"}})):
        if reset_eve_line(win, now=t0):
            problems.append(f"reset-eve: the {case} case printed a fill line")

    # The designation grant (dispatchwright 1.2.11): a run path alone writes none, the path plus the
    # phrase writes one, and the same message inside a harness block writes none. Real subprocesses
    # against a temp budget folder; the live grant file is never touched.
    grant_cases = 0
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        run = tdp / "proj" / ".dispatch" / "runs" / "2026-12-17-x"
        run.mkdir(parents=True)
        pfile = run / "P4-redteam.md"
        pfile.write_text("| id | task | agent |\n|---|---|---|\n| S8 | review | `fable-high` |\n", encoding="utf-8")
        bdir = tdp / "bdir"
        bdir.mkdir()
        genv = {"DISPATCH_BUDGET_FILE": str(bdir / "budget-decision.json")}
        gfile = bdir / GRANT_FILE_NAME
        for label, text, want in (
                ("a run path alone", f"Start the red team from {pfile}.", False),
                ("a harness block", f"<system-reminder>Start {pfile}.\nFable review on.</system-reminder>", False),
                ("the path and the phrase", f"Start the red team from {pfile}. Fable review on.", True)):
            grant_cases += 1
            code, _, _ = _run_gate({"session_id": "s1", "prompt": text}, tdp, genv)
            got = gfile.exists()
            if code != 0 or got != want:
                problems.append(f"grant: {label} gave exit {code} and grant file {got}, want exit 0 and {want}")

    # Pattern NUMBERS, never pattern text: this line gets pasted back into chat,
    # and echoing a trigger word here is exactly how observation 0079 happened.
    # The line is then held to its own rule before it is printed.
    success = (
        f"dispatch_gate selftest: OK ({len(patterns)} pattern(s) armed; positive samples matched "
        f"pattern #{patterns.index(hit) + 1 if hit in patterns else '?'} and "
        f"#{patterns.index(hit2) + 1 if hit2 in patterns else '?'} (the second is observation "
        f"0016's real prompt); the negative sample and a pasted terminal session matched nothing; "
        f"flag readable by the guard, session-less prompts write the sentinel; exits 0 on "
        f"{broken_input_cases} broken-input cases and still fires past an uncompilable pattern; "
        f"the usage-windows line reads a fresh file with its calibration state and says the plan "
        f"must ask on {len(windows_cases) - 2} stale/absent/corrupt files, fixture mode on argv "
        f"skips freshness; the reset-eve cap reads the rig-aware turbo as the guard does and the "
        f"reset-eve line honours the argv fixture files; {grant_cases} designation-grant cases)"
    )
    if patterns and first_match(success, patterns):
        problems.append("the selftest's own success line matches a trigger pattern, so pasting it "
                        "back would trip the gate (observation 0079); reword it")
    if problems:
        for p in problems:
            print(f"DISPATCH_GATE SELFTEST FAIL: {p}")
        return 2
    print(success)
    return 0


def main() -> int:
    if "--selftest" in sys.argv[1:]:
        return selftest()
    try:
        data = json.load(sys.stdin)
        prompt = data.get("prompt") or ""
        session_id = data.get("session_id") or UNKNOWN_SESSION
        if not prompt:
            return 0
        patterns = load_patterns()
        owner_text = strip_pasted_terminal(strip_harness_blocks(prompt))
        hit = first_match(owner_text, patterns)
        try:
            # The designation grant reads only the owner's own words: grant_from_prompt strips the raw
            # prompt with its own, stricter rules (a trailing paste counts too). A written grant arms
            # dispatch mode too: the guard reads a grant only there.
            grant_note = grant_from_prompt(prompt, data.get("session_id") or "")
            if grant_note.startswith("dispatchwright grant: the owner's"):
                write_flag(session_id)
        except Exception:
            grant_note = ""
        try:
            # Fixture mode (RV-SKILLS-WF F19): --windows-file and --budget-file on argv replace the
            # live files here too, so a control never reads the live meter or budget file.
            wfix = _argv_path("--windows-file")
            eve_windows = read_windows(wfix, fixture=True) if wfix else read_windows(windows_path())
            eve = reset_eve_line(eve_windows, budget=read_budget(path=_argv_path("--budget-file")))
        except Exception:
            eve = ""
        if not hit and (eve or grant_note):
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                                     "additionalContext": " ".join(x for x in (grant_note, eve) if x)}}))
            return 0
        if hit:
            write_flag(session_id)
            try:
                windows = windows_context()
            except Exception:
                windows = ("dispatchwright windows: unreadable -- the plan must ASK the owner for "
                           "percent used and reset time per window before fitting the table.")
            out = {
                "hookSpecificOutput": {
                    "hookEventName": "UserPromptSubmit",
                    "additionalContext": ADDITIONAL_CONTEXT.format(pattern=hit) + " " + windows
                                         + (" " + eve if eve else "") + (" " + grant_note if grant_note else ""),
                }
            }
            print(json.dumps(out))
        return 0
    except Exception:
        # Fail open, unconditionally -- a broken matcher must never block an
        # ordinary prompt. No stderr either: UserPromptSubmit has no user
        # reading this hook's own diagnostics.
        return 0


if __name__ == "__main__":
    sys.exit(main())
