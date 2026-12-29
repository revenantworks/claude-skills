#!/usr/bin/env python3
"""dispatch_ledger_guard.py — PreToolUse hook (matcher: Task|Agent|Workflow) for
revenantworks-foundation-dispatchwright.

Ledger header lines (2026-10-01, references/ledger-schema.md): a ledger whose
header says `records: public (off git)` -- or whose origin URL matches an entry
in CLAUDE_DISPATCH_PUBLIC_REMOTES -- gets no git-ignore warning (it warns the
other way when git would commit it). A ledger whose header says `ledger: v2`
has every row checked against the "Row validation (ledger v2)" list and a
malformed row blocks (exit 2); a ledger without that line is v1 and is never
blocked by that check.

Fixed 2026-08-18 — four fail-open defects, all reproduced on the live file
before the fix. The selftest below covers each one end to end; if you edit this
file, run `--selftest` and expect it to fail loudly rather than quietly pass.

  D1  NO SESSION ID WAS A TOTAL NO-OP. `flag_is_live` returned False whenever
      the payload carried no session id, so every Task/Agent/Workflow call
      without one sailed past the guard. Now a fresh flag with a session id the
      guard cannot correlate ENFORCES the ledger check instead of skipping it.
  D2  EXIT 1 ON ANY EXCEPTION. Claude Code blocks a PreToolUse call only on
      exit code 2; 1 is a non-blocking error. Only json.load was wrapped, so a
      throw anywhere later failed OPEN. The whole body is wrapped now and every
      path returns 0 or 2. Never 1.
  D3  A STALE LEDGER DISARMED THE GUARD FOREVER. find_ledger took the newest
      ledger by mtime with no age limit and no tie to the live run, so one old
      populated ledger in a directory passed every dispatch there for good. A
      ledger now has to sit inside the same staleness window that keeps the
      flag live, or name the current session outright.
  D4  JUNK CELLS COUNTED AS TIERED. `_populated` rejected only "", "-" and the
      em dash, so a row of TBD / ? / x satisfied "names its model, effort and
      surface". The three cells are now validated per field.

Pairs with dispatch_gate.py. That hook writes this session's own entry
(`~/.claude/dispatch-mode.d/<hash of the session id>.json`, session id +
timestamp) when a prompt looks like a fan-out; one entry per session (S9 R8,
observation 0876), so a second session can neither arm nor disarm the first.
The old single file `~/.claude/dispatch-mode.json` is read only until the gate
has read it once. This hook reads its own session's entry on every
Task/Agent/Workflow call:

  - Entry absent, unreadable, stale, or naming a DIFFERENT session -> exit 0.
    Dispatch mode is not active here; there is nothing to enforce.
  - Entry live for this session, or a fresh entry that is not correlatable
    (the session-less entry, or a payload with no session id while any entry
    is fresh) -> the run ledger must exist, must be current, and must carry a
    properly tiered row. Anything else exits 2 with a short reason on stderr,
    plus one line saying whether this session is in dispatch mode.

This started as a coarse check: it confirms *a* tiered row exists in the run's
current ledger. Extended 2026-10-16 (observation 0425, a failed ledger write
let a launch through on an older open row, twice): when the launch's brief
names its unit -- `Unit <id> of run <run-id>` or `You are unit <id>`, read
from tool_input (prompt first) -- that unit must have its own row with status
`dispatched`, or the launch is refused (exit 2). A brief that names no unit
keeps the coarse check. Each cleared launch is recorded (unit, time, a hash
of its row) in dispatch-launches.json beside the mode flag; a second launch of
the same unit on a row not re-written since is refused (0425 follow-up).

Hook backlog B4 (2026-10-16; observations 0387, 0416, 0437): a row that writes
nothing (repo a dash or `none (...)`, files_allowed `none`) is no writer; the
one-writer check keys on the repo column, never report or expected_artifacts;
a conflict refuses the units in it by name, not the whole wave; a row whose
cell count differs from its header's is reported and not read; open means
`dispatched` or `committed`, exactly (and `checking` since 2026-10-20).
A writer launched into a worktree that another writing row at `dispatched`
names is refused too (0847). A ledger header line `parallel: N` lowers the
wave cap for that ledger's launches, and never raises it (0890).

The rig-aware turbo (owner 2026-10-20, observation 0470; reverses the 2026-10-16
no-cap ruling). concurrent_cap() never returns None: a turbo budget file that
carries dispatch_budget_write.py's writer stamp and a matching content hash
gives 12 units in all, and an unstamped turbo file gives 6. Writer units (rows
that write a repo) stay at 6 in every mode. In stamped turbo, every launch's row
needs a numeric estimated-tokens cell, and every heavy launch (a `lane: heavy`
row, or a writer row with no lane cell, or a brief that names no unit) runs
dispatchwright's scripts/rig_gate.py (DISPATCH_RIG_GATE, beside this hook, or
~/.dispatch/rig_gate.py); its refusal, its absence or its timeout refuses the
launch. `checking` (a check queued, no verdict yet) counts as open. A `fable*`
subagent type or model is refused in every mode unless the stamped budget file
says `top_tier_open` with the user's quoted word and the unit's own row says
`owner-called`; outside dispatch mode (no live entry) the stamped
`top_tier_open` alone opens it, since no row exists there.

RV-SKILLS-WF fixes (2026-10-20). REGISTER THIS HOOK WITH `"timeout": 10` OR
MORE: a hook the harness kills does not block, so the guard keeps its whole run
under GUARD_BUDGET_S (8 s) and gives the rig gate at most RIG_GATE_TIMEOUT
(6 s), failing closed when the gate does not answer in time. The guard hands
the gate the row's launch kind (`kind: join` or `kind: land` in the row; a
build otherwise: the WIP bound refuses builds only) and, for a red land's own
fixer, `fixer-of: <land>` (the red-verdict bound passes it). The writer cap
bounds writer launches only: a read-only launch runs beside six writers. In
stamped turbo a numeric ceiling is the user's lower number and holds as written
(1..6).

Extended 2026-08-20 (skillwright pack audit, finding P1-2 / S-3): SKILL.md
section 6 states two wave-execution caps in prose -- max 6 concurrent units,
one writer per repo -- that nothing here enforced before this change; the
guard only ever proved a row existed, never that dispatching one more unit
would stay inside either cap. Both new checks (open_unit_count,
repo_collision) share the same coarse-by-necessity limitation as the check
above: they read the ledger AS IT STANDS and block when it already shows a
cap violated, rather than simulating what the specific about-to-run call would
do. Given the ledger row for a unit is written before its dispatch call fires
(SKILL.md section 5), the row for the call under the guard's own PreToolUse
hook is already in the ledger by the time these run, so "already violated"
correctly includes that unit.

Extended 2026-09-11 (task-observer observation #0022): open_unit_count()
counted ROWS, and a Workflow call is one row however many agents its own
script spawns -- three rows once hid 245 refuter agents from the 6-unit cap
and the usage-window check in the same run. A row whose `surface` cell states
an agent-count token -- written as the literal text `x<N>` somewhere in the
cell, e.g. `subagent (workflow) x245` (SKILL.md section 6's own worked form)
-- now counts as N units against the cap, not 1. `agent_multiplier()` parses
the token; a missing or malformed one (no digits, a non-positive count, `x`
with nothing after it) defaults to 1, the same as a row with no token at all,
so a normal single-agent row is never penalized and a broken token never
silently zeroes a row out of the count.

Extended 2026-09-17 (dispatchwright 1.3.0, its references/window-fit.md): the
usage windows. After every check above passes, the guard reads
`~/.claude/usage-windows.json` (written by usage_windows.py, the sibling
statusLine command -- the only place the harness publishes the subscription
windows) and `~/.dispatch/usage-calibration.json` (tokens-per-percent, measured
by Reconcile from verified waves). The rule, kept simple on purpose:

  - No windows file, or one older than 15 minutes -> say NOTHING (exit 0). The
    plan step already asked the owner; the guard has no better number.
  - `five_hour` or `seven_day` `used_percentage` at or above the stop band
    -> BLOCK (exit 2), naming the window and its reset time. The stop band is
    dispatchwright's unexpired budget file `stop_bands.stop` (50-95; only the
    rig's own `stop_max` file lifts the top, see stop_max), else the
    documented default of 95 (dispatchwright meters.md; K8a replaced a 97
    literal that covered the 5-hour window only). Exempt when every open
    row's `window` cell begins with `next` AND the call is the owner's
    explicit resume (a line `resume: <id>` of its own in tool_input). A
    wave the plan already deferred to the next window, re-launched by the
    owner after that window rolled but before a fresh reading landed, is the
    one case a stop-band reading is stale by construction.
  - Otherwise sum `estimated_tokens` over the open rows; for each window with
    a calibration (samples >= 1) compute remaining = (100 - used) x
    tokens_per_percent x (1 - margin, default 15%); when remaining is below
    the sum, print ONE WARNING line with the numbers into additionalContext
    (exit 0). No calibration for a window means no comparison for it -- a
    number this hook cannot measure is a number it does not print.
  - On an allowed dispatch, when the ledger has a `pct_at_dispatch` column,
    fill each open row's empty cell with `5h=<pct> 7d=<pct>` -- the dispatch
    half of the calibration point Reconcile completes. Best-effort, never a
    reason to block, and skipped in fixture mode.

`--windows-file PATH`, `--calibration-file PATH`, `--ledger PATH`, and (RV-SKILLS-WF
F11) `--budget-file PATH` and `--rig-gate PATH` on argv read fixtures instead of the live files (the windows file is then taken as
current, since a controls runner can hand a file but not a timestamp; the
ledger write is skipped). CLAUDE_USAGE_WINDOWS / CLAUDE_USAGE_CALIBRATION
override the live paths with the freshness check kept, for --selftest. Every
ledger written before 1.3.0 lacks the four optional columns and is read
exactly as before.

FAILS CLOSED whenever it is armed and cannot prove the dispatch is tiered --
that is the point of this hook. dispatch_gate.py is the opposite and must stay
that way: it runs on every prompt, and a gate that can block is how the
2026-08-18 incident locked the owner out of a whole session.

Run `python dispatch_ledger_guard.py --selftest` to exercise the flag logic,
the ledger currency rule, the cell validators, and the real exit codes of all
four defects against temp fixtures. Stdlib only.
"""
import calendar
import csv
import functools
import hashlib
import io
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

GATED_TOOLS = {"Task", "Agent", "Workflow"}

# Defensive cap beyond the session-id check: a live flag from the SAME session
# id is still ignored past this age, in case a session id were ever reused
# across an unexpectedly long gap. The session-id match is the primary test.
# The SAME window decides whether a ledger is current (D3) -- one mechanism,
# not two, so raising this raises both together.
STALE_SECONDS = 12 * 60 * 60
# A file written seconds ago can carry a timestamp slightly in the future when
# the clock steps or a network drive disagrees. Tolerate that much skew rather
# than reading a just-written ledger as bogus.
CLOCK_SKEW_SECONDS = 5 * 60

# Session ids the gate writes when the prompt payload had none. Treated as "no
# session id at all" on the flag side.
UNCORRELATABLE_SESSION_IDS = {"", "unknown-session", "unknown", "none", "null"}


def flag_path() -> Path:
    """The mode-flag file. CLAUDE_DISPATCH_FLAG exists so --selftest can run
    the real main() against a temp flag without touching the live one."""
    override = os.environ.get("CLAUDE_DISPATCH_FLAG")
    if override:
        return Path(override)
    return Path.home() / ".claude" / "dispatch-mode.json"


def read_flag() -> dict | None:
    try:
        data = json.loads(flag_path().read_text(encoding="utf-8"))
    except Exception:
        return None
    return data if isinstance(data, dict) else None


def _fresh(ts: float | int | None, now: float | None = None) -> bool:
    """True if `ts` sits inside the staleness window. Shared by the flag check
    and the ledger currency check so the two can never drift apart."""
    if not isinstance(ts, (int, float)) or isinstance(ts, bool):
        return False
    now = time.time() if now is None else now
    age = now - ts
    return -CLOCK_SKEW_SECONDS <= age <= STALE_SECONDS


def flag_state(flag: dict | None, session_id: str) -> str:
    """One of: absent, stale, other-session, uncorrelated, live.

    D1 lives here. The old code returned False -- allow everything -- whenever
    the payload carried no session id, which made a session-less PreToolUse
    payload a free pass around the entire guard. A guard that cannot correlate
    must not conclude "not my session"; it can only conclude "I do not know".
    So a FRESH flag plus an uncorrelatable session id on either side returns
    "uncorrelated", and the caller enforces the ledger check exactly as it does
    for "live". Fail closed on the doubt.

    Blocking outright on "uncorrelated" would be worse, not better: it leaves
    the owner no remedy but deleting the flag by hand for the next 12 hours.
    Enforcing the ledger keeps the real invariant -- an untiered dispatch is
    impossible -- while a correctly tiered wave still runs.

    An absent or long-stale flag still returns early. Nothing was ever armed
    for anyone, and blocking there would lock out every Task call on a machine
    that simply never uses dispatch mode."""
    if not flag:
        return "absent"
    if not _fresh(flag.get("ts")):
        return "stale"
    flag_session = str(flag.get("session_id") or "").strip()
    payload_session = str(session_id or "").strip()
    if (
        flag_session.lower() in UNCORRELATABLE_SESSION_IDS
        or payload_session.lower() in UNCORRELATABLE_SESSION_IDS
    ):
        return "uncorrelated"
    if flag_session != payload_session:
        return "other-session"
    return "live"


def flag_is_live(flag: dict | None, session_id: str) -> bool:
    """Kept for callers that only want the yes/no. `flag_state` carries the
    reason, and main() uses that."""
    return flag_state(flag, session_id) == "live"


# Per-session dispatch mode (S9 R8, observation 0876). The gate keeps one entry file per session in a
# folder beside the old single file: `~/.claude/dispatch-mode.d/<hash of the session id>.json`. A
# second session arming wrote over the old single file, which turned the row checks off for the first
# session and closed its designated slots. Now this guard reads only its own session's entry, plus the
# session-less (UNKNOWN_SESSION) entry, which still means "cannot correlate" for every session (D1).
# The old single file is still read until the gate has read it once (the `legacy-read` marker), so a
# run that was live at install survives; the gate never writes it again.
UNKNOWN_SESSION = "unknown-session"      # must match dispatch_gate.UNKNOWN_SESSION
LEGACY_MARKER = "legacy-read"            # must match dispatch_gate.LEGACY_MARKER
FLAG_SCAN_MAX = 256                      # entries looked at for a session-less payload: bounded
_STATE_RANK = {"absent": 0, "stale": 1, "other-session": 2, "uncorrelated": 3, "live": 4}


def flag_dir() -> Path:
    """The per-session entry folder beside the old flag file. Must match the gate's."""
    p = flag_path()
    return p.with_name(p.stem + ".d")


def entry_path(session_id) -> Path:
    """One session's entry; the name is a hash of the id. Must match dispatch_gate.entry_path."""
    sid = str(session_id or "").strip()
    if sid.lower() in UNCORRELATABLE_SESSION_IDS:
        sid = UNKNOWN_SESSION
    return flag_dir() / (hashlib.sha256(sid.encode("utf-8")).hexdigest()[:32] + ".json")


def _read_entry(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    return data if isinstance(data, dict) else None


def legacy_flag() -> dict | None:
    """The old single file, only until the gate has read it once into the folder."""
    if (flag_dir() / LEGACY_MARKER).exists():
        return None
    return read_flag()


def session_flag_state(session_id: str) -> str:
    """This session's dispatch-mode state: absent, stale, other-session, uncorrelated or live.

    Reads this session's own entry, the session-less entry and (until read once) the old single file,
    and takes the strongest: live > uncorrelated > other-session > stale > absent. Another session's
    entry is never read for a session that has an id, so a second session can neither arm nor disarm
    this one. A payload with no usable id cannot be correlated: any fresh entry of any session makes
    it "uncorrelated", and the ledger check runs (D1, fail closed on the doubt)."""
    payload = str(session_id or "").strip()
    states = [flag_state(legacy_flag(), payload)]
    if payload.lower() in UNCORRELATABLE_SESSION_IDS:
        try:
            for n, p in enumerate(flag_dir().iterdir()):
                if n >= FLAG_SCAN_MAX:
                    # S8-10: past the cap an unread entry may be live; fail closed, never allow.
                    states.append("uncorrelated")
                    break
                if p.suffix == ".json" and p.is_file():
                    states.append(flag_state(_read_entry(p), payload))
        except OSError:
            pass
    else:
        states.append(flag_state(_read_entry(entry_path(payload)), payload))
        states.append(flag_state(_read_entry(entry_path(UNKNOWN_SESSION)), payload))
    return max(states, key=lambda s: _STATE_RANK.get(s, 0))


# The mode this guard read for the current call, for main()'s one-line note on a refusal.
_MODE = {"state": None}


def mode_line() -> str:
    """One line: is this session in dispatch mode? Printed with every refusal (S9 R8)."""
    state = _MODE["state"]
    if state in ("live", "uncorrelated"):
        return ("dispatch_ledger_guard: This session is in dispatch mode (" + state + "), so the row "
                "checks apply; it leaves only by deleting this session's own entry in "
                "~/.claude/dispatch-mode.d/ or after 12 hours.")
    if state is None:
        return "dispatch_ledger_guard: Whether this session is in dispatch mode was not read before this refusal."
    return ("dispatch_ledger_guard: This session is not in dispatch mode (" + state + "); another "
            "session's dispatch mode never applies here.")


def ledger_names_session(path: Path, session_id: str) -> bool:
    """A ledger can tie itself to a session explicitly: the session id written
    anywhere in the ledger text, or in a sibling file named `session` in the
    run directory. Nothing writes those today -- the Markdown and CSV schemas
    in references/ledger-schema.md carry no session column -- so this is the
    forward path, not the primary test, and its absence is never a failure."""
    sid = str(session_id or "").strip()
    if not sid or sid.lower() in UNCORRELATABLE_SESSION_IDS:
        return False
    try:
        if sid in path.read_text(encoding="utf-8", errors="replace"):
            return True
    except Exception:
        pass
    marker = path.parent / "session"
    try:
        if marker.is_file() and sid in marker.read_text(encoding="utf-8", errors="replace"):
            return True
    except Exception:
        pass
    return False


def ledger_is_current(path: Path, session_id: str, now: float | None = None) -> bool:
    """D3. A ledger counts only if it belongs to the run that is live right
    now: it names the current session, or it was written inside the same
    staleness window that keeps the flag live. Without this a single populated
    ledger left in a directory passed every dispatch made there, forever."""
    if ledger_names_session(path, session_id):
        return True
    try:
        mtime = path.stat().st_mtime
    except Exception:
        return False
    return _fresh(mtime, now)


POINTER_FILE = ".dispatch/ledger-path"


def _cwd_walk(cwd: str) -> list[Path]:
    """The cwd, then each parent up to and including the first one holding
    `.git`; the cwd alone when there is none."""
    start = Path(cwd or ".")
    try:
        if start.is_dir():  # a cwd that does not exist searches itself only
            chain = [start] + list(start.resolve().parents)
            for i, d in enumerate(chain):
                if (d / ".git").exists():
                    return [start] + chain[1:i + 1]
    except Exception:
        pass
    return [start]


def search_dirs(cwd: str) -> list[Path]:
    """The directories the lookup searches, in order (dispatchwright 1.4.0,
    observation 0172). The cwd, then each parent up to and including the first
    one holding `.git` (only when the cwd exists) -- so a session started in a subfolder of the repo still
    finds the repo's run dir. With no `.git` above, the cwd alone (the pre-1.4.0
    behaviour). Then any pinned roots named in CLAUDE_DISPATCH_ROOTS
    (os.pathsep-separated). Printed on a refusal so a miss is diagnosable."""
    pinned = [Path(p) for p in os.environ.get("CLAUDE_DISPATCH_ROOTS", "").split(os.pathsep) if p.strip()]
    return _cwd_walk(cwd) + pinned


def home_pointer_path() -> Path:
    """The launch-root pointer (observation 0735): `~/.dispatch/ledger-path`, the
    same one-line format as the per-directory POINTER_FILE, read only after the
    cwd walk and pinned roots find no CURRENT ledger. It lets a unit in a
    worktree (a `.git` file, a stale or absent `.dispatch`) or in a clone that is
    not the launch root reach the live run. CLAUDE_DISPATCH_HOME_POINTER names
    another file (tests, or a rig that keeps the pointer elsewhere)."""
    override = os.environ.get("CLAUDE_DISPATCH_HOME_POINTER")
    if override:
        return Path(override)
    return Path.home() / POINTER_FILE


def _read_pointer(ptr: Path, base: Path) -> Path | None:
    """The ledger a pointer file names, resolved against `base`, or None."""
    try:
        if ptr.is_file():
            target = Path(ptr.read_text(encoding="utf-8").strip().splitlines()[0].strip())
            if not target.is_absolute():
                target = base / target
            if target.is_file():
                return target
    except Exception:
        pass
    return None


def _by_mtime(paths: list) -> list:
    def _mtime(p: Path) -> float:
        try:
            return p.stat().st_mtime
        except Exception:
            return 0.0

    return sorted((p for p in paths if p.is_file()), key=_mtime, reverse=True)


def main_checkout(root: Path) -> Path | None:
    """The main checkout of the linked worktree at `root`, or None (observation
    0980). Its `.git` is a file that names `<main>/.git/worktrees/<name>`, and
    `commondir` there leads back to `<main>/.git`. A submodule's `.git` file
    names `.git/modules/<name>` and a broken link names nothing: both give None,
    and the lookup stays what it was. It reads two small files and starts no
    git."""
    try:
        link = root / ".git"
        if not link.is_file():
            return None
        head, _, named = link.read_text(encoding="utf-8").strip().partition(":")
        if head != "gitdir" or not named.strip():
            return None
        own = (root / named.strip()).resolve()
        common = (own / (own / "commondir").read_text(encoding="utf-8").strip()).resolve()
        if own.parent == common / "worktrees" and common.name == ".git" and common.is_dir():
            return common.parent
    except Exception:
        pass
    return None


def _run_ledgers(root: Path) -> list:
    return _by_mtime(list(root.glob(".dispatch/runs/*/ledger.md")) + list(root.glob(".dispatch/runs/*/ledger.csv")))


def _same_text(a: Path, b: Path) -> bool:
    """Equal bytes, line ends aside: a checkout may rewrite those."""
    try:
        return a.read_bytes().replace(b"\r\n", b"\n") == b.read_bytes().replace(b"\r\n", b"\n")
    except Exception:
        return False


def _copy_or_main(copy: Path, twin: Path) -> Path | None:
    """The file to read for a worktree ledger whose path in the main checkout is `twin`: the copy
    when the main checkout has no such file, None when both hold the same text, else the newer file
    (the main checkout's on a tie)."""
    if not twin.exists():
        return copy
    if _same_text(copy, twin):
        return None
    try:
        return copy if copy.stat().st_mtime > twin.stat().st_mtime else twin
    except Exception:
        return copy


def walked_folders(cwd: str) -> list:
    """The folders of the cwd walk, nearest first, as (folder, the same folder of the main checkout,
    led). The second is None outside a linked worktree. `led` is True when the main checkout may
    lead from there: neither the folder nor a walked folder above it has a pointer that names a file."""
    walk = _cwd_walk(cwd)
    main = main_checkout(walk[-1])
    if main is None:
        return [(d, None, False) for d in walk]
    top, led, out = walk[-1].resolve(), True, []
    for d in reversed(walk):
        led = led and _read_pointer(d / POINTER_FILE, d) is None
        out.append((d, main / d.resolve().relative_to(top), led))
    return out[::-1]


def worktree_groups(root: Path, main: Path, session_id: str = "", data: dict | None = None,
                    led: bool = True) -> list[list[Path]]:
    """The groups of one folder of a linked worktree that has no pointer of its own; `main` is the
    same folder of the main checkout (observation 0980). A checkout gives a tracked ledger of an old
    run a new date, so it looked current and hid the live run's ledger.

    A run ledger here with the text of the main checkout's file is left out. Where the texts differ,
    the newer file is read, in the place of the one here.

    With a pointer in `main`: the front group, the pointer's ledger, then the ledgers here. The front
    group holds only a ledger whose path the main checkout has no file for: every one that names this
    session, unless the pointer's ledger names it. With none of those, the newest current ledger here,
    when it holds a `dispatched` row for the one unit that the brief names and the pointer's ledger
    holds no row for it.
    With no pointer in `main`: the ledgers here, then the main checkout's.
    With `led` False (a pointer stands higher up in the worktree): the ledgers here only."""
    here = _run_ledgers(root)
    twin = {p: main / p.relative_to(root) for p in here}
    lying = [q for q in (_copy_or_main(p, twin[p]) for p in here) if q]
    target = _read_pointer(main / POINTER_FILE, main) if led else None
    if target is None:
        groups = [lying, _run_ledgers(main) if led else []]
    else:
        front = []
        if not ledger_names_session(target, session_id):
            front = [p for p in here if not twin[p].exists() and ledger_names_session(p, session_id)]
            if not front and data:
                units, known = launch_unit_ids(data, target), ledger_unit_ids(target)
                own = next((p for p in here if ledger_is_current(p, session_id)), None)
                if units and own and not twin[own].exists() and not any(_unit_cell(u) in known for u in units):
                    mine = launch_unit_ids(data, own)
                    if len(mine) == 1 and unit_row_problem(own, mine[0]) is None:
                        front = [own]
        groups = [front, [target], lying]
    return [g for g in groups if g]


def worktree_ledgers(cwd: str, session_id: str, met: Path | None) -> list:
    """The worktree's own live runs when the lookup ended on `met`, the ledger that the main
    checkout's pointer names: every current ledger in the walked folders whose path the main checkout
    has no file for. [] when `met` came from anywhere else."""
    folders = [f for f in walked_folders(cwd) if f[1] is not None]
    if met is None or not any(led and _read_pointer(m / POINTER_FILE, m) == met for _, m, led in folders):
        return []
    return [p for d, m, _ in folders for p in _run_ledgers(d)
            if not (m / p.relative_to(d)).exists() and p.resolve() != met.resolve()
            and ledger_is_current(p, session_id)]


# The first word of a status that ends a unit. A v1 ledger may write more after it: `landed (PR 33)`.
ENDED_STATUS = re.compile(r"(?:done|verified|landed|pushed|unverified|failed|cancell?ed|superseded|completed?|closed)\b")


def rival_runs(data: dict, ledger: Path, cwd: str, session_id: str) -> list:
    """The worktree's own live ledgers that hold an open row, `planned` included, for a unit that the
    brief names and `ledger`, the main checkout's pointer's, holds too (REV21-01). Every id of a
    Workflow counts."""
    asked = {**data, "tool_name": "Agent"}
    known = ledger_unit_ids(ledger)
    held = {_unit_cell(u) for u in launch_unit_ids(asked, ledger)} & known
    if not held:
        return []
    out = []
    for p in worktree_ledgers(cwd, session_id, ledger):
        going = {_unit_cell(r.get("unit_id", "")) for r in _status_rows(p)
                 if not ENDED_STATUS.match(_norm(r.get("status", "")))}
        mine = {_unit_cell(u) for u in launch_unit_ids(asked, p)} & going
        if any(a == b or a.endswith("-" + b) or b.endswith("-" + a) for a in mine for b in held):
            out.append(p)
    return out


def ledger_groups(cwd: str, session_id: str = "", data: dict | None = None) -> list[list[Path]]:
    """The lookup order as groups, nearest first. CLAUDE_DISPATCH_LEDGER (or
    --ledger) is the only group when set. Otherwise one group per searched dir
    that holds a pointer or a run ledger, then the launch-root pointer
    (home_pointer_path) last. A folder of a linked worktree brings in the
    ledgers of the same folder of its main checkout (worktree_groups).
    find_ledger takes the first CURRENT ledger across the groups, so a stale
    ledger near the cwd no longer hides the live one."""
    env = _argv_path("--ledger") or os.environ.get("CLAUDE_DISPATCH_LEDGER")
    if env:
        p = Path(env)
        return [[p] if p.is_file() else []]
    groups = []
    walked = walked_folders(cwd)
    pinned = [(d, None, False) for d in search_dirs(cwd)[len(walked):]]  # searched as they are
    for root, main, led in walked + pinned:
        target = _read_pointer(root / POINTER_FILE, root)
        if target is not None:
            groups.append([target])
            continue
        if main is not None:
            groups += worktree_groups(root, main, session_id, data, led)
            continue
        found = _run_ledgers(root)
        if found:
            groups.append(found)
    home = home_pointer_path()
    target = _read_pointer(home, home.parent.parent)
    if target is not None:
        groups.append([target])
    return groups


def ledger_candidates(cwd: str, session_id: str = "", data: dict | None = None) -> list[Path]:
    """Every ledger the conventions allow, newest first: the first non-empty
    group of ledger_groups. The lookup order: CLAUDE_DISPATCH_LEDGER (names one
    file and wins outright), then a pointer file (`.dispatch/ledger-path`, one
    line naming the ledger) in a searched dir (for a linked worktree, then the
    main checkout's pointer), then `.dispatch/runs/*/ledger.{md,csv}` in each
    searched dir, then the launch-root pointer `~/.dispatch/ledger-path`."""
    for group in ledger_groups(cwd, session_id, data):
        if group:
            return group
    return []


def find_ledger(cwd: str, session_id: str = "", data: dict | None = None) -> Path | None:
    """The newest ledger that is still current for this run, nearest group
    first. A stale one is not a ledger for this purpose -- returning it and
    passing would be the D3 bug -- so the lookup moves on to the next group and
    ends at the launch-root pointer (observation 0735). `data` is the hook's
    payload: worktree_groups reads the brief's unit from it."""
    for group in ledger_groups(cwd, session_id, data):
        for p in group:
            if ledger_is_current(p, session_id):
                return p
    return None


def linked_main(cwd: str) -> Path | None:
    """The main checkout when the cwd lies in a linked worktree, else None."""
    return main_checkout(_cwd_walk(cwd)[-1])


def search_note(cwd: str, own: Path | None = None) -> str:
    """Where the lookup began, for a refusal (observation 0980): a shell that
    moved into a worktree is a likelier cause than a missing row. `own` is a live
    ledger of the worktree itself; the note then says how to launch from it."""
    main = linked_main(cwd)
    note = f" The search began in {cwd}." + (
        f" That folder lies in a linked worktree of {main}: if your shell moved here, go back to the folder "
        "the run started in and launch again, before you write a row." if main else "")
    if own is not None:
        walk = _cwd_walk(cwd)
        base = next((d for d in walk if (d / ".dispatch").is_dir()), walk[-1])
        note += (f" The worktree has a live ledger of its own, {own}: if that is your run, write its path into "
                 f"{base / POINTER_FILE}, or name its run folder by path in the brief.")
    return note


# ---------------------------------------------------------------------------
# D4 -- what counts as a tiered cell.
#
# The rule, stated once so it does not need editing every time a model ships:
#
#   model    Must not be a known placeholder token, must contain a letter, and
#            must look like a NAME rather than a word: it carries a digit
#            (gpt-5, o3, Haiku 4.5) or joins two alphanumeric chunks with a
#            space, hyphen, dot, slash, underscore or colon (Claude Opus,
#            claude-opus-5). No list of model names appears anywhere here, so a
#            model released tomorrow passes on the day it ships while "TBD",
#            "?", "x", "auto" and "model" all fail.
#   effort   A genuinely closed vocabulary -- the harness defines it, not the
#            model vendors, so enumerating it is safe and it does not churn.
#            The cell passes if any of those words appears in it, which lets
#            "high", "effort: high" and "high (extended thinking)" through.
#   surface  Free text by design (subagent (background), main conversation, a
#            worktree name). No vocabulary is possible, so the bar is: not a
#            placeholder, at least four characters, and it contains a letter.
#            That rejects the junk a hurried row carries without pretending to
#            validate something this hook cannot see.
#
# The check is a floor, not a proof. It stops an untiered row, not a wrong one.
# ---------------------------------------------------------------------------
PLACEHOLDER_CELLS = {
    "", "-", "--", "---", "—", "–", "_", ".", "..", "...", "…",
    "?", "??", "???", "!", "n/a", "na", "n.a.", "nil", "null", "none", "nan",
    "tbd", "tba", "todo", "to do", "unknown", "unk", "unset", "undefined",
    "x", "xx", "xxx", "y", "yy", "z", "zz", "foo", "bar", "baz", "qux",
    "auto", "automatic", "default", "any", "same", "same as above", "ditto",
    "idem", "model", "effort", "surface", "tier", "fill", "fill in", "fillme",
    "fill me in", "placeholder", "pending", "wip", "tk", "tktk", "later",
    "see above", "as above", "n/k", "unspecified",
}

EFFORT_WORDS = {
    "none", "off", "zero", "minimal", "min", "low", "medium", "med", "moderate",
    "standard", "normal", "default-effort", "high", "higher", "xhigh", "veryhigh",
    "max", "maximum", "ultra", "think", "megathink", "ultrathink", "extended",
}


def _norm(cell: str) -> str:
    """Lowercase, collapse whitespace, drop surrounding punctuation."""
    s = " ".join(str(cell or "").split()).strip().lower()
    return s.strip("`*\"'()[[]{}<>.,;:!")


def _is_placeholder(cell: str) -> bool:
    return _norm(cell) in PLACEHOLDER_CELLS


def names_a_model(cell: str) -> bool:
    s = str(cell or "").strip()
    if _is_placeholder(s) or len(s) < 2:
        return False
    if not any(c.isalpha() for c in s):
        return False
    if any(c.isdigit() for c in s):
        return True
    return bool(re.search(r"[A-Za-z0-9][ \-._/:][A-Za-z0-9]", s))


def names_an_effort(cell: str) -> bool:
    s = _norm(cell)
    if not s or s in PLACEHOLDER_CELLS - EFFORT_WORDS:
        return False
    words = set(re.findall(r"[a-z]+", s))
    return bool(words & EFFORT_WORDS)


def names_a_surface(cell: str) -> bool:
    s = str(cell or "").strip()
    if _is_placeholder(s) or len(s) < 4:
        return False
    return any(c.isalpha() for c in s)


CELL_CHECKS = {
    "model": names_a_model,
    "effort": names_an_effort,
    "surface": names_a_surface,
}


def _populated(cells: dict[str, str]) -> bool:
    """True only if every one of model, effort and surface plausibly names a
    real value. The old version rejected "", "-" and the em dash and nothing
    else, so TBD / ? / x read as tiered (D4)."""
    for name, value in cells.items():
        check = CELL_CHECKS.get(name)
        if check is None:
            if not str(value or "").strip():
                return False
            continue
        if not check(value):
            return False
    return True


ROW_HEADER_NAMES = ("model", "effort", "surface")


def pipe_tables(text: str) -> list:
    """Every Markdown pipe table in the text as (first line number, [lines]).
    A table is a run of consecutive lines that start with `|`; any other line
    ends it."""
    tables, cur, start = [], [], 0
    for n, ln in enumerate(text.splitlines() + [""], 1):
        if ln.strip().startswith("|"):
            if not cur:
                start = n
            cur.append(ln)
        elif cur:
            tables.append((start, cur))
            cur = []
    return tables


def _header_has(line: str, names: tuple) -> bool:
    cells = [c.strip().lower() for c in line.strip().strip("|").split("|")]
    return all(any(name in cell for cell in cells) for name in names)


def row_table(text: str):
    """The unit-row table: the first pipe table whose header holds model,
    effort and surface (observation 0361). None when no table qualifies."""
    for start, lines in pipe_tables(text):
        if _header_has(lines[0], ROW_HEADER_NAMES):
            return start, lines
    return None


def row_table_note(path: Path) -> str:
    """One sentence naming the table the guard read, for a refusal message, so
    a refusal never blames the rows when it read the wrong table."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""
    if path.suffix.lower() == ".csv":
        return " It read the CSV header row."
    tables = pipe_tables(text)
    picked = row_table(text)
    if picked is not None:
        return f" It read the table at line {picked[0]} (header: {picked[1][0].strip()})."
    if not tables:
        return " The file holds no pipe table."
    heads = "; ".join(f"line {s}: {t[0].strip()[:80]}" for s, t in tables[:4])
    return (f" None of its {len(tables)} pipe table(s) has a header naming model, effort and surface "
            f"({heads}).")


def ledger_has_populated_row(path: Path) -> bool:
    """True if the ledger names at least one row whose model, effort and
    surface cells all plausibly name a real value. Supports the two forms
    ledger-schema.md allows: a Markdown pipe table, or a CSV with a header."""
    text = path.read_text(encoding="utf-8", errors="replace")
    needed = ("model", "effort", "surface")

    if path.suffix.lower() == ".csv":
        rows = list(csv.reader(io.StringIO(text)))
        if len(rows) < 2:
            return False
        header = [h.strip().lower() for h in rows[0]]
        idx = {name: header.index(name) for name in needed if name in header}
        if len(idx) < len(needed):
            return False
        for row in rows[1:]:
            if len(row) <= max(idx.values()):
                continue
            if _populated({name: row[i] for name, i in idx.items()}):
                return True
        return False

    # Markdown pipe table: the first table whose header names model, effort
    # and surface (observation 0361). The header blocks ledger-schema.md puts
    # above the rows (meters, rulings, plan status) are tables too, so the
    # first pipe line of the file is not the row header.
    picked = row_table(text)
    if picked is None:
        return False
    _, lines = picked
    if len(lines) < 2:
        return False
    header_cells = [c.strip().lower() for c in lines[0].strip().strip("|").split("|")]
    idx: dict[str, int] = {}
    for name in needed:
        for i, cell in enumerate(header_cells):
            if name in cell:
                idx[name] = i
                break
    if len(idx) < len(needed):
        return False
    for ln in lines[1:]:
        stripped = ln.strip().strip("|")
        cells = [c.strip() for c in stripped.split("|")]
        # The `|---|---|` (or `|:---:|`) separator row: split FIRST, then check
        # each cell -- checking the raw string's character set was wrong, since
        # the inner "|" separators survive stripping only the outer pair and
        # poison a whole-string subset test (`{'-', '|'} <= {'-', ''}` is False
        # even for a genuine all-dash row).
        if all(set(c) <= {"-", ":"} for c in cells):
            continue
        if max(idx.values()) < len(cells) and _populated({name: cells[i] for name, i in idx.items()}):
            return True
    return False


# ---------------------------------------------------------------------------
# Wave-execution caps (SKILL.md section 6; audit finding P1-2, 2026-08-20).
# ---------------------------------------------------------------------------
MAX_CONCURRENT_UNITS = 6
# The highest cap a NUMERIC budget-file ceiling may set (owner raised to 10 on
# reset eve, 2026-10-06; 12 on 2026-10-16). It stays for numbers on purpose: a
# typed number is where a slip lives (40 for 4), and dispatch_budget_write.py
# refuses one over it too. Turbo's no-cap is not a number: it is
# `"mode": "turbo"` with `"parallel_ceiling": null`, a deliberate owner answer
# that dispatchwright records at turbo entry ("No cap or a number?"), so it does
# not pass through this clamp.
CEILING_LIMIT = 12
NO_CAP_WORDS = ("none",)


WRITER_CAP = MAX_CONCURRENT_UNITS   # writer units, in every mode (owner 2026-10-20)
TURBO_ALL_UNITS = CEILING_LIMIT     # all units in turbo, writers included (owner 2026-10-20)
BUDGET_WRITER_ID = "dispatch_budget_write"
BUDGET_STAMP_KEY = "content_sha256"


def budget_path() -> Path:
    """`--budget-file PATH` on argv (a controls fixture; RV-SKILLS-WF F11), else DISPATCH_BUDGET_FILE,
    else ~/.dispatch/budget-decision.json. A fixture path that does not exist is no budget file."""
    fixture = _argv_path("--budget-file")
    if fixture is not None:
        return fixture
    override = os.environ.get("DISPATCH_BUDGET_FILE")
    return Path(override) if override else Path.home() / ".dispatch" / "budget-decision.json"


def budget_file() -> dict | None:
    """dispatchwright's budget file as a dict while it is unexpired, else None. Never raises."""
    try:
        d = json.loads(budget_path().read_text(encoding="utf-8"))
        if not isinstance(d, dict):
            return None
        exp = d.get("expires_at")
        if not isinstance(exp, str):
            return None
        from datetime import datetime, timezone
        if datetime.strptime(exp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) <= datetime.now(timezone.utc):
            return None
        return d
    except Exception:
        return None


def budget_stamp_ok(d: dict | None) -> bool:
    """True when the file carries dispatch_budget_write's writer id and a content hash that
    matches it (SHA-256 of the canonical JSON without the hash key and the signature). A hand edit
    breaks it. A file that carries a signature (`mac`) passes only when the signature verifies."""
    if not isinstance(d, dict) or d.get("writer") != BUDGET_WRITER_ID:
        return False
    body = {k: v for k, v in d.items() if k not in (BUDGET_STAMP_KEY, BUDGET_MAC_KEY)}
    want = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    if d.get(BUDGET_STAMP_KEY) != want:
        return False
    return BUDGET_MAC_KEY not in d or budget_signed() is not None


# S8-02 (2026-12-18): the top tier opens only on a budget file signed with the hooks key through
# gatewarden's signing door (hooklib.sign_stamp / load_signed, F2). A plain SHA-256 is a stamp any
# script can compute. The door is the installed gatewarden/hooklib.py beside these hooks (gatewarden
# installs into ~/.claude/hooks/gatewarden/); nothing here copies it. No door, no key, an unsigned
# or altered file: the top tier is closed. Other budget verdicts (turbo, caps) keep the hash stamp.
BUDGET_MAC_KEY = "mac"
BUDGET_SIGN_KIND = "dispatch-budget"     # must match dispatch_budget_write.SIGN_KIND


def signing_door():
    """gatewarden's hooklib from the gatewarden folder beside this file, or None when absent."""
    path = Path(__file__).resolve().parent / "gatewarden" / "hooklib.py"
    if not path.is_file():
        return None
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("_dispatch_signing_door", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except Exception:
        return None
    return mod if callable(getattr(mod, "load_signed", None)) else None


def budget_signed() -> dict | None:
    """The budget file when its hooks-key signature verifies through the door, else None."""
    door = signing_door()
    if door is None:
        return None
    try:
        data, _why = door.load_signed(budget_path(), BUDGET_SIGN_KIND)
    except Exception:
        return None
    return data if isinstance(data, dict) else None


def turbo_file() -> dict | None:
    """The unexpired budget file when it says turbo and carries a valid writer stamp, else None.
    A turbo file written or edited by hand is no turbo (TURBO-ADV fix 9): the base cap holds."""
    d = budget_file()
    return d if d is not None and d.get("mode") == "turbo" and budget_stamp_ok(d) else None


def concurrent_cap() -> int:
    """The all-units cap; never None (owner 2026-10-20: the rig-aware turbo).

    - A stamped, unexpired turbo file -> TURBO_ALL_UNITS (12). A numeric
      parallel_ceiling there is the user's "lower number" at turbo entry and
      holds as written, clamped to 1..6 (RV-SKILLS-WF F16; the writer refuses a
      turbo number above 6). Writers stay at writer_cap() (6), and each heavy
      launch passes the rig gate.
    - A turbo file without a valid stamp -> 6, whatever its ceiling says.
    - Any other unexpired file with a numeric parallel_ceiling -> that number,
      never below 6 and never above CEILING_LIMIT.
    - A missing, expired or malformed file, or a non-numeric ceiling -> 6.
    Never raises; every doubt keeps 6."""
    try:
        d = budget_file()
        if d is None:
            return MAX_CONCURRENT_UNITS
        c = d.get("parallel_ceiling")
        if d.get("mode") == "turbo":
            if not budget_stamp_ok(d):
                return MAX_CONCURRENT_UNITS
            if c is None or (isinstance(c, str) and c.strip().lower() in NO_CAP_WORDS):
                return TURBO_ALL_UNITS
            if isinstance(c, bool) or not isinstance(c, int):
                return MAX_CONCURRENT_UNITS
            return max(1, min(c, MAX_CONCURRENT_UNITS))
        if isinstance(c, bool) or not isinstance(c, int):
            return MAX_CONCURRENT_UNITS
        return max(MAX_CONCURRENT_UNITS, min(c, CEILING_LIMIT))
    except Exception:
        return MAX_CONCURRENT_UNITS


def writer_cap() -> int:
    """Open writer units, in every mode: 6 (owner 2026-10-20; turbo no longer lifts it)."""
    return WRITER_CAP

# A row counts as "open" -- part of the concurrent-unit count -- from dispatch
# until it reaches a terminal status. `committed` is still open (the unit is
# still working toward a push), and so is `checking` (its check is queued and
# its verdict not yet written: TURBO-ADV A8); `pushed`, `verified`, `stalled`,
# `failed`, and `resumed` are all terminal here, since stalled/failed/resumed
# all mean the run has already noticed the unit is not quietly holding a wave slot.
OPEN_STATUSES = {"dispatched", "committed", "checking"}


def _column_index(header: list, wanted: tuple) -> dict:
    """{name: column} for each wanted name: an exact column name first, then the first header cell
    that holds the name, except that `repo` never matches `report` (observation 0416: the report
    cell was read as the repo a unit writes)."""
    idx = {}
    for name in wanted:
        exact = [i for i, cell in enumerate(header) if _col_name(cell) == name]
        if exact:
            idx[name] = exact[0]
            continue
        for i, cell in enumerate(header):
            if name in cell and not (name == "repo" and "report" in cell):
                idx[name] = i
                break
        if name == "unit_id" and name not in idx:
            # Observation 0463: a ledger opened before the column was named `unit_id` heads it `id`.
            alias = [i for i, cell in enumerate(header) if _col_name(cell) == "id"]
            if alias:
                idx[name] = alias[0]
    return idx


def _pipe_cells(line: str) -> list:
    """A pipe-table line's cells; an escaped pipe (`\\|`) stays inside its cell."""
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def _table_rows(text: str, suffix: str, wanted: tuple, widths: list | None = None) -> list:
    """Every row of a ledger as a dict keyed by the wanted column names, for
    whichever of them the header actually has, plus `_raw` (the row as written).
    Parses the same two formats ledger_has_populated_row does (CSV, Markdown
    pipe table) but returns raw cell values for arbitrary columns -- the
    wave-cap checks need `repo`, `worktree`, and `status`, none of which that
    function reads. A row whose cell count differs from its header's is not
    read at all (observation 0437: a 16-cell row under a 15-column header put
    its status in the wrong cell and read as open); when `widths` is given,
    each such row is added to it as (unit id or row number, cells, header cells)."""
    rows = []
    wanted = tuple(wanted) + (() if "unit_id" in wanted else ("unit_id",))
    if suffix == ".csv":
        parsed = list(csv.reader(io.StringIO(text)))
        if len(parsed) < 2:
            return rows
        header = [h.strip().lower() for h in parsed[0]]
        idx = _column_index(header, wanted)
        for n, row in enumerate(parsed[1:], 2):
            if not row:
                continue
            if len(row) != len(header):
                if widths is not None:
                    uid = row[idx["unit_id"]].strip() if "unit_id" in idx and idx["unit_id"] < len(row) else f"line {n}"
                    widths.append((uid, len(row), len(header)))
                continue
            got = {name: row[i].strip() for name, i in idx.items()}
            got["_raw"] = ",".join(row)
            rows.append(got)
        return rows

    # The unit-row table (observation 0361); a ledger with no such table falls
    # back to its first table, the pre-0361 reading.
    picked = row_table(text)
    if picked is None:
        tables = pipe_tables(text)
        if not tables:
            return rows
        picked = tables[0]
    lines = picked[1]
    if len(lines) < 2:
        return rows
    header_cells = [c.lower() for c in _pipe_cells(lines[0])]
    idx = _column_index(header_cells, wanted)
    for ln in lines[1:]:
        cells = _pipe_cells(ln)
        if all(set(c) <= {"-", ":"} for c in cells):
            continue
        if len(cells) != len(header_cells):
            if widths is not None:
                uid = cells[idx["unit_id"]] if "unit_id" in idx and idx["unit_id"] < len(cells) else ln.strip()[:20]
                widths.append((uid, len(cells), len(header_cells)))
            continue
        if not idx:
            continue
        got = {name: cells[i] for name, i in idx.items()}
        got["_raw"] = ln.strip()
        rows.append(got)
    return rows


def row_width_problems(path: Path) -> list:
    """One finding per ledger row whose cell count differs from its header's (observation 0437):
    the row is not read, so its status counts neither as open nor as closed."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return []
    widths: list = []
    _table_rows(text, path.suffix.lower(), ("status",), widths)
    return [f"row width: {uid} has {n} cells, the header has {m}; the row is not read" for uid, n, m in widths]


AGENT_COUNT_RE = re.compile(r"(?<![A-Za-z0-9])[xX](\d+)\s*$")  # the token closes the cell (P1e review, 2026-09-11)


def agent_multiplier(surface: str) -> int:
    """How many units a single ledger row is worth against the wave cap
    (observation #0022). A `surface` cell may carry an agent-count token --
    `x<N>` as the LAST thing in the cell, e.g. `subagent (workflow) x245` --
    naming how many agents the one Workflow/Task call behind this row actually
    spawned. Only a closing token counts: a note such as `retried x2 after
    timeout` in the middle of the cell is prose, not a count (a review of this
    change found the earlier any-position match inflated such rows). Anything that is not a positive integer --
    no token, `x` with no digits after it, `x0` -- defaults to 1, the same
    weight a row with no token at all carries: a missing or broken count must
    never make a row cheaper than a plain single-agent row, only a real
    number ever makes it more expensive."""
    matches = AGENT_COUNT_RE.findall(str(surface or ""))
    if not matches:
        return 1
    try:
        n = int(matches[-1])
    except ValueError:
        return 1
    return n if n > 0 else 1


def open_unit_count(path: Path) -> int:
    """Sum of agent weight across rows still open per OPEN_STATUSES, not a
    row count. Open means `dispatched` or `committed` (B4, observation 0437):
    a blank, a placeholder or a word such as `running` is not open. Each open row is worth `agent_multiplier()` of
    its `surface` cell (observation #0022) so a single Workflow row that fans
    out to N agents costs N against the cap, matching what SKILL.md section 6
    already says in prose."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return 0
    rows = _table_rows(text, path.suffix.lower(), ("status", "surface"))
    count = 0
    for row in rows:
        if _is_open(row):
            count += agent_multiplier(row.get("surface", ""))
    return count


def _reads_only(row: dict) -> bool:
    """A row that writes no repo (observations 0387, 0416): its repo cell is a dash or starts with
    `none` (`none (read-only)`), or its files_allowed cell is `none`, `none (…)` or a dash."""
    repo = _norm(row.get("repo", ""))
    if not repo or repo in PLACEHOLDER_CELLS or repo.startswith("none"):
        return True
    if "files_allowed" in row:
        files = _norm(row.get("files_allowed", ""))
        if files.startswith("none") or files in ("", "-", "--", "—", "–", "n/a"):
            return True
    return False


def _bare_writers(path: Path) -> dict:
    """{repo: [unit ids]} of open rows that write a repo's main tree (no worktree). The key is
    `repo`, never the report or expected_artifacts cell (observation 0416)."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return {}
    rows = _table_rows(text, path.suffix.lower(), ("status", "repo", "worktree", "files_allowed"))
    out: dict = {}
    for n, row in enumerate(rows, 1):
        if not _is_open(row) or _reads_only(row):
            continue
        worktree = _norm(row.get("worktree", ""))
        if worktree and worktree not in PLACEHOLDER_CELLS:
            continue  # isolated in its own worktree -- not a collision
        out.setdefault(_norm(row.get("repo", "")), []).append(row.get("unit_id", "").strip() or f"row {n}")
    return out


def repo_collision(path: Path) -> str | None:
    """The first repo with 2+ open rows that both write the main tree (no
    worktree/branch value) -- the one-writer-per-repo violation SKILL.md
    section 6 names. None if every repo with more than one open row has each
    writer isolated in its own worktree. A row that writes nothing (B4) is no writer."""
    for repo, units in _bare_writers(path).items():
        if len(units) >= 2:
            return repo
    return None


def collision_units(path: Path, repo: str | None = None) -> list:
    """The unit ids of the conflicting writers on `repo` (default: the first conflicting repo)."""
    writers = _bare_writers(path)
    repo = repo if repo is not None else repo_collision(path)
    return sorted(writers.get(repo, [])) if repo else []


def _worktree_key(row: dict) -> tuple | None:
    """What a `worktree` cell points at, or None when it names no path. The path is the first word:
    it holds a slash, or it is the folder of a `<folder> / <branch>` cell. A `<`, a word that starts
    with `none` and a word that names no folder give None. The branch or note behind the path is not
    compared. `/c/` and `C:/` are one drive; a path that is not absolute is read inside its repo."""
    cell = " ".join(str(row.get("worktree") or "").split()).lower().lstrip("`*\"'([{,;:!")   # a leading `.` stays
    cell = re.sub(r"^worktree (?=[^ /])", "", cell)
    first = cell.split(" ")[0]
    folder = re.match(r"([\w.][\w.-]*) / \S", cell)
    if folder and folder.group(1) in PLACEHOLDER_CELLS | {"main", "master", "worktree"}:
        return None
    if not (folder or re.search(r"[\\/]", first)) or "<" in row.get("worktree", "") or first.startswith("none"):
        return None
    path = first.rstrip("`*\"')]}.,;:!").replace("\\", "/").rstrip("/")
    path = re.sub(r"^/([a-z])(?=/)", r"\1:", re.sub(r"^(?:\./)+", "", path))
    absolute = re.match(r"[a-z]:/|/|~", path)
    return ("" if absolute else _norm(row.get("repo", "")), path)


def worktree_collision(path: Path, unit: str | None) -> list:
    """The other units whose row reads `dispatched`, writes, and names the worktree this unit's own
    writing row names (observation 0847). A row at `committed` or `checking` has handed its tree
    back, so a fix unit may follow it there."""
    own = launch_row(path, unit)
    if own is None or _reads_only(own):
        return []
    key = _worktree_key(own)
    if key is None:
        return []
    return [r.get("unit_id", "").strip() or "a row with no id" for r in _rows(path)
            if _norm(r.get("status", "")) == "dispatched" and not _reads_only(r)
            and _unit_cell(r.get("unit_id", "")) != _unit_cell(unit) and _worktree_key(r) == key]


# ---------------------------------------------------------------------------
# The rig-aware turbo (owner 2026-10-20, observation 0470; dispatchwright modes.md, Turbo).
# ---------------------------------------------------------------------------
EST_COLUMNS = ("estimated_tokens", "est. tokens", "est_tokens", "est tokens")
ROW_COLUMNS = ("status", "surface", "repo", "worktree", "files_allowed", "lane", "notes",
               "dispatch_ts") + EST_COLUMNS
LEADING_NUMBER_RE = re.compile(r"^\s*\d[\d,]*(?:\.\d+)?\s*[kKmM]?(?![A-Za-z0-9])")


def _rows(path: Path) -> list:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return []
    return _table_rows(text, path.suffix.lower(), ROW_COLUMNS)


def open_writer_count(path: Path) -> int:
    """Agent weight of the open rows that write a repo (not `_reads_only`)."""
    return sum(agent_multiplier(r.get("surface", "")) for r in _rows(path) if _is_open(r) and not _reads_only(r))


def launch_row(path: Path, unit: str | None) -> dict | None:
    """The launch's own row (its unit id), or None when the brief names no unit or it has no row."""
    if not unit:
        return None
    for r in _rows(path):
        if _unit_cell(r.get("unit_id", "")) == _unit_cell(unit):
            return r
    return None


def row_estimate(row: dict) -> str | None:
    """The row's estimated-tokens cell under any of its header spellings, or None with no column."""
    for name in EST_COLUMNS:
        if name in row:
            return row[name]
    return None


def is_heavy(row: dict | None) -> bool:
    """A heavy launch runs a local suite, build, render, measure or engine run. A `lane` cell of
    heavy or light decides; else a writer row is heavy and a read-only row light; no row is heavy
    (the doubt goes to the gate)."""
    if row is None:
        return True
    lane = _norm(row.get("lane", ""))
    if lane in ("heavy", "light"):
        return lane == "heavy"
    return not _reads_only(row)


def rig_gate_path() -> Path | None:
    """`--rig-gate PATH` on argv (a controls fixture; RV-SKILLS-WF F11), else DISPATCH_RIG_GATE when
    set (an absent file there is no gate), else rig_gate.py beside this hook, else
    ~/.dispatch/rig_gate.py (dispatchwright ships it as scripts/rig_gate.py)."""
    fixture = _argv_path("--rig-gate")
    if fixture is not None:
        return fixture if fixture.is_file() else None
    env = os.environ.get("DISPATCH_RIG_GATE")
    if env:
        p = Path(os.path.expanduser(env))
        return p if p.is_file() else None
    for p in (HOOKS_DIR / "rig_gate.py", Path.home() / ".dispatch" / "rig_gate.py"):
        if p.is_file():
            return p
    return None


# The hook's time budget (RV-SKILLS-WF F1). Claude Code kills a hook that runs past its registered
# timeout, and a killed hook does NOT block: the launch runs with no check at all. So the guard's
# whole run must end well inside that timeout. Register this hook with `"timeout": 10` or more
# (HOOK_TIMEOUT_REQUIRED_S); the guard keeps its own work under GUARD_BUDGET_S, leaving the rest for
# interpreter start-up, and gives the rig gate at most RIG_GATE_TIMEOUT of it (rig_gate.py sizes its
# own listing, CPU sample and git call to fit, run at once).
HOOK_TIMEOUT_REQUIRED_S = 10
GUARD_BUDGET_S = 8.0
RIG_GATE_TIMEOUT = 6.0
_DEADLINE: float | None = None   # set by main() for a hook run; None in --selftest and imports


def _time_left() -> float:
    """Seconds left in this hook run's budget (a large number outside a hook run)."""
    return 1e9 if _DEADLINE is None else _DEADLINE - time.monotonic()


def _sub_timeout(cap: float) -> float | None:
    """A subprocess timeout that fits the budget: at most `cap`, or None when under 0.5 s is left."""
    left = _time_left() - 0.3
    return None if left < 0.5 else min(cap, left)


KIND_RE = re.compile(r"(?i)\bkind\s*:\s*`?(build|join|land)\b")
FIXER_RE = re.compile(r"(?i)\bfixer-of\s*:\s*`?([A-Za-z0-9][A-Za-z0-9._/-]*)")


def launch_kind(row: dict | None) -> str:
    """The row's launch kind for the gate's WIP bound (RV-SKILLS-WF F7): `kind: join` or
    `kind: land` in any cell (notes, as a rule); a build otherwise, and with no row."""
    m = KIND_RE.search((row or {}).get("_raw", ""))
    return m.group(1).lower() if m else "build"


def fixer_of(row: dict | None) -> str | None:
    """The red land (or main) this row fixes, from `fixer-of: <land>` in any cell (RV-SKILLS-WF F6);
    the gate's red-verdict bound then passes it, and every other bound still holds."""
    m = FIXER_RE.search((row or {}).get("_raw", ""))
    return m.group(1).rstrip(".,;") if m else None


def run_rig_gate(gate: Path, kind: str = "build", fixer: str | None = None) -> tuple[int, str]:
    """(exit code, its output). A timeout, a crash or no time left in the hook budget reads as
    exit 2: the guard fails closed, and always before the harness's own timeout kills it."""
    budget = _sub_timeout(RIG_GATE_TIMEOUT)
    if budget is None or budget < 1.0:
        return 2, "no time left in the hook's budget to run the rig gate"
    cmd = [sys.executable, str(gate), "check", "--heavy", "--kind", kind]
    if fixer:
        cmd += ["--fixer-of", fixer]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=budget, stdin=subprocess.DEVNULL,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return p.returncode, (p.stdout + p.stderr).strip()
    except subprocess.TimeoutExpired:
        return 2, f"the rig gate did not answer in {budget:g} s (the hook's budget)"
    except Exception as e:
        return 2, f"the rig gate could not run ({type(e).__name__}: {e})"


def top_tier_open() -> bool:
    """The stamped, unexpired budget file says top_tier_open with the user's quoted word."""
    bf = budget_file()
    if not (bf and budget_stamp_ok(bf)):
        return False
    signed = budget_signed()   # S8-02: the fields are read from the signed copy only
    return bool(signed and signed.get("expires_at") == bf.get("expires_at")
                and signed.get("top_tier_open") is True
                and str(signed.get("top_tier_owner_word") or "").strip())


def is_top_tier_launch(data: dict) -> bool:
    ti = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    return any(str(ti.get(k) or "").strip().lower().startswith("fable") for k in ("subagent_type", "model"))


# S8-01 (2026-12-18): the guard works out which model would really run, from an allow-list, and
# reads anything it cannot work out as possibly the top tier. A name that merely avoids "fable" no
# longer passes: an unknown key, an unknown model string, an agent type with no definition, an
# inherited model with no readable transcript, a Workflow (only a fable name in its script is seen).
AGENT_INPUT_KEYS = frozenset(("subagent_type", "model", "prompt", "description", "isolation",
                              "run_in_background", "name", "team_name", "mode", "cwd", "effort"))
EFFORT_LEVELS = ("low", "medium", "high", "xhigh")  # any other value, max too, stays refused
BELOW_TOP_ALIASES = ("opus", "sonnet", "haiku")
_BELOW_TOP_ID = re.compile(r"claude-(opus|sonnet|haiku)-[0-9][0-9a-z.\-]*(\[1m\])?")
# The tier agents this pack defines (dispatchwright tier-routing.md), used when no definition file
# is found. A definition file on disk wins: it is what would run.
TIER_AGENT_MODELS = {"opus-medium": "opus", "opus-high": "opus", "opus-xhigh": "opus",
                     "sonnet-medium": "claude-sonnet-5-5", "sonnet5-medium": "claude-sonnet-5",
                     "fable-medium": "fable", "fable-high": "fable"}
INHERITING_AGENTS = frozenset(("general-purpose", "fork", "explore", "plan", "statusline-setup",
                               "claude-code-guide"))
LAUNCH_INSTEAD = ("Launch a named tier agent instead (subagent_type opus-medium, opus-high, opus-xhigh "
                  "or sonnet-medium), or set model to opus, sonnet or haiku.")


def classify_model(value) -> str:
    """'below', 'top', 'inherit' or 'unknown' for one model string (allow-list, fail closed)."""
    if not isinstance(value, str):
        return "unknown"
    if "fable" in value.lower():
        return "top"
    if value == "inherit":
        return "inherit"
    if value in ("opus[1m]", "sonnet[1m]"):   # the 1M-context form of the same alias
        value = value[:-len("[1m]")]
    if value in BELOW_TOP_ALIASES:
        mapped = os.environ.get("ANTHROPIC_DEFAULT_" + value.upper() + "_MODEL")
        return classify_model(mapped) if mapped else "below"
    return "below" if _BELOW_TOP_ID.fullmatch(value) else "unknown"


def _frontmatter_model(path: Path):
    """(name, model) from an agent definition's front matter; model None when it names none."""
    try:
        text = path.read_text(encoding="utf-8-sig")[:8192]   # a byte order mark hid the front matter
    except OSError:
        return None, None
    if not text.startswith("---"):
        return path.stem, None
    head = text[3:].split("\n---", 1)[0]
    found = {}
    for line in head.splitlines():
        m = re.match(r"(name|model)\s*:\s*(.*?)\s*$", line)
        if m and m.group(1) not in found:
            found[m.group(1)] = m.group(2).strip("\"'")
    return found.get("name") or path.stem, found.get("model")


def agent_definition_model(agent_type: str, cwd: str):
    """(found, model) for a named agent: project definitions (cwd and its parents), then the user's."""
    dirs = []
    try:
        here = Path(cwd).resolve()
        dirs += [p / ".claude" / "agents" for p in (here, *here.parents)]
    except (OSError, ValueError):
        pass
    cfg = os.environ.get("CLAUDE_CONFIG_DIR")
    dirs.append((Path(cfg) if cfg else Path.home() / ".claude") / "agents")
    for d in dirs:
        try:
            files = sorted(d.glob("*.md")) if d.is_dir() else []
        except OSError:
            files = []
        for f in files[:200]:
            name, model = _frontmatter_model(f)
            if name == agent_type:
                return True, (model or "inherit")
    return False, None


def transcript_model(data: dict):
    """The model of the last assistant turn in this session's transcript, or None."""
    path = data.get("transcript_path")
    if not isinstance(path, str) or not path:
        return None
    try:
        with open(path, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            size = fh.tell()
            fh.seek(max(0, size - 512 * 1024))
            tail = fh.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return None
    for line in reversed(tail):
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        msg = rec.get("message") if isinstance(rec, dict) else None
        model = msg.get("model") if isinstance(msg, dict) else None
        if rec.get("type") == "assistant" and isinstance(model, str) and model != "<synthetic>":
            return model
    return None


# A whole string literal that is a fable model or agent name: `model: 'fable'`, a const, one arm of a
# ternary, `agentType: "fable-high"`. The word inside a prompt's prose is not one.
_FABLE_LITERAL = re.compile(r"([\"'`])\s*(?:claude-)?fable[\w.\-\[\]]*\s*\1", re.I)


def workflow_scripts(data: dict) -> list:
    """The script text and the script file of a Workflow launch, as far as they can be read."""
    ti = data.get("tool_input")
    if not isinstance(ti, dict):
        return []
    texts = [ti["script"]] if isinstance(ti.get("script"), str) else []
    path = ti.get("scriptPath")
    if isinstance(path, str) and path.strip():
        try:
            with open(Path(str(data.get("cwd") or os.getcwd())) / path, "rb") as fh:
                texts.append(fh.read(4 * 1024 * 1024).decode("utf-8", "replace"))
        except (OSError, ValueError):
            pass
    return texts


def workflow_names_top_tier(data: dict) -> bool:
    """True when a Workflow launch's script text, script file or args name a fable model or agent."""
    ti = data.get("tool_input")
    if not isinstance(ti, dict):
        return False
    texts = workflow_scripts(data)
    if ti.get("args") is not None:
        texts.append(json.dumps(ti["args"]))
        if isinstance(ti["args"], str):
            texts.append(ti["args"])
    return any(_FABLE_LITERAL.search(t) for t in texts)


# Observation 0961: `model: 'best'` in a Workflow script ran whatever the harness made of it. The
# script is cut into tokens, so a `model:` inside a prompt string or a comment is never read as a key.
_JS_FLAT_TEMPLATE = r"`(?:\\.|[^`\\])*`"
_JS_TOKEN = re.compile(
    r"(?P<skip>\s+|//[^\n]*|/\*.*?\*/)"
    r"|(?P<text>\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'"
    r"|`(?:\\.|\$\{(?:[^`{}]|\{[^`{}]*\}|" + _JS_FLAT_TEMPLATE + r")*\}|\$(?!\{)|[^`\\$])*`"
    r"|(?P<flat>" + _JS_FLAT_TEMPLATE + r"))"
    r"|(?P<word>[A-Za-z_$][\w$]*|\d[\w.]*)|(?P<mark>.)", re.S)
_JS_REGEX = re.compile(r"/(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n\[])+/[a-z]*")
_JS_NAMES = ("model", '"model"', "'model'", "`model`")
_JS_NO_OPERAND = {"await", "typeof", "new", "void", "delete", "yield", "async", "function", "class",
                  "as", "satisfies", "in", "instanceof"}
# One step per token, and one per 16 characters of a scan that found no end: under a second of work.
JS_STEP_BUDGET = 400_000


class ScriptBudget(Exception):
    """A Workflow script too long, or too broken, to read within JS_STEP_BUDGET."""


def _js_line_end(text: str, pos: int) -> int:
    end = text.find("\n", pos)
    while end > 0 and text[end - 1] == "\\":
        end = text.find("\n", end + 1)
    return len(text) if end < 0 else end


def _js_tokens(text: str) -> list:
    out, pos, steps = [], 0, 0
    while pos < len(text):
        m, lost = None, 0
        if (text[pos] == "/" and text[pos + 1:pos + 2] not in ("/", "*")
                and (not out or out[-1] in "(,=:[!&|?{};+-*%<>~^" or out[-1] == "return")):
            m = _JS_REGEX.match(text, pos)
            lost = 0 if m else _js_line_end(text, pos) - pos
        if m is None:
            m = _JS_TOKEN.match(text, pos)
            tok = m.group()
            if m.lastgroup != "skip":
                out.append(tok)
            if m.group("flat") is not None or tok == "`" or (tok == "/" and text[pos + 1:pos + 2] == "*"):
                lost += len(text) - pos
            elif tok in ('"', "'"):
                lost += _js_line_end(text, pos) - pos
        else:
            out.append("/re/")
        pos = m.end()
        steps += 1 + lost // 16
        if steps > JS_STEP_BUDGET:
            raise ScriptBudget
    return out


def _js_sets_model(toks: list, i: int) -> bool:
    """True when toks[i], a `:` or a `=`, gives a `model` key or property its value: `model:`,
    `['model']:`, `x.model =`, `x['model'] =`, and `||=`, `??=`, `&&=`."""
    k = i - 1
    if toks[i] == "=":
        if toks[i + 1:i + 2] in (["="], [">"]):
            return False
        if k > 1 and toks[k] == toks[k - 1] and toks[k] in "|?&":
            k -= 2
    computed = k > 1 and toks[k] == "]" and toks[k - 1] in _JS_NAMES[1:] and toks[k - 2] == "["
    if k < 1 or not (computed or toks[k] in _JS_NAMES[:3]):
        return False
    before = toks[k - 3] if computed and k > 2 else "" if computed else toks[k - 1]
    if toks[i] == ":":
        return before in ("{", ",")
    return before == "." or (computed and re.match(r"[\w$)\]]", before) is not None)


def _js_value_ends(toks: list, j: int) -> bool:
    """True when the value before toks[j] is a result as it stands: no `+`, call or comparison follows."""
    while toks[j:j + 4] in ([".", "trim", "(", ")"], [".", "toString", "(", ")"]):
        j += 4
    if toks[j:j + 1] == ["!"] and toks[j + 1:j + 2] != ["="]:
        j += 1
    after = toks[j] if j < len(toks) else ""
    if after == "?":
        return toks[j + 1:j + 2] == ["?"]
    return after in ("", ",", "}", ")", "]", ";", ":", "|", "{") or (
        after not in ("in", "instanceof") and re.match(r"[A-Za-z_$\"']", after) is not None)


@functools.lru_cache(maxsize=4)
def script_model_literals(text: str) -> tuple:
    """Every plain string literal a script gives as the value of a `model` key or property: the value
    itself, in brackets too, an arm of a ternary, a fallback after `||`. A variable, a joined string
    and a template with a `${...}` in it name no model this guard can read, so they are left alone.
    One pass; ScriptBudget past the step budget."""
    if "model" not in text:
        return ()
    toks, found = _js_tokens(text), []
    # A frame per open bracket: [in a model value, at a place a result can stand, set by `=`, a
    # group of the value, where its literals go]. A group's literals count when its bracket ends one.
    stack = [[False, False, False, False, found]]
    for i, tok in enumerate(toks):
        top, prev = stack[-1], toks[i - 1] if i else ""
        if tok in ("(", "[", "{"):
            group = tok == "(" and top[0] and top[1]
            top[1] = False
            stack.append([group, group, False, group, [] if group else found])
        elif tok in (")", "]", "}"):
            if len(stack) > 1:
                stack.pop()
                if top[3] and _js_value_ends(toks, i + 1):
                    stack[-1][4].extend(top[4])
                stack[-1][1] = False
            else:
                top[0] = False
        elif tok in (",", ";"):
            top[0] = top[1] = top[3]
            if top[3]:
                top[4].clear()   # `(a, b)` is b
        elif tok in (":", "=") and _js_sets_model(toks, i):
            top[0], top[1], top[2] = True, True, tok == "="
        elif top[0]:
            word_or_text = re.match(r"[\w$\"']", tok) is not None
            if (top[2] and word_or_text and tok not in _JS_NO_OPERAND and prev not in _JS_NO_OPERAND
                    and re.match(r"[\w$\"'`)\]}]", prev)):
                top[0] = False   # a new statement with no `;` before it
            elif (top[1] and len(tok) > 2 and tok[0] in "\"'`" and not (tok[0] == "`" and "${" in tok)
                  and _js_value_ends(toks, i + 1)):
                top[4].append(tok[1:-1])
            top[1] = tok in (":", "?", "|", "&") or (
                tok == "=" and prev not in ("=", "!", "<", ">") and toks[i + 1:i + 2] not in (["="], [">"]))
    for frame in stack[1:]:
        if frame[3]:
            found.extend(frame[4])   # a bracket that never closes
    return tuple(found)


def unread_script(data: dict) -> bool:
    """True when a Workflow launch's script cannot be read for its models within the step budget."""
    try:
        for text in workflow_scripts(data) if data.get("tool_name") == "Workflow" else ():
            script_model_literals(text)
    except ScriptBudget:
        return True
    return False


def unknown_model_text(data: dict) -> str | None:
    """The model text a launch itself gives that is no known model, else None: an Agent's `model`, or
    a `model` literal in a Workflow script. A launch that gives none keeps its own path."""
    if data.get("tool_name") == "Workflow":
        given = [w for text in workflow_scripts(data) for w in script_model_literals(text)]
    else:
        ti = data.get("tool_input")
        given = [ti["model"]] if isinstance(ti, dict) and str(ti.get("model") or "").strip() else []
    return next((str(w)[:60] for w in given if classify_model(w) == "unknown"), None)


def _unknown_model_why(text: str) -> str:
    alias = text.removesuffix("[1m]")
    if alias in BELOW_TOP_ALIASES:
        return (f"model {text!r} is mapped by ANTHROPIC_DEFAULT_{alias.upper()}_MODEL to a model this "
                "guard does not know")
    return f"model {text!r} is not a known model below the top tier"


def agent_type_model(data: dict, agent) -> str | None:
    """The model an agent type runs (its definition, the pack's table, a built-in), None when unknown."""
    if not isinstance(agent, str) or not agent:
        return None
    found, model = agent_definition_model(agent, str(data.get("cwd") or os.getcwd()))
    if found:
        return model
    if agent in TIER_AGENT_MODELS:
        return TIER_AGENT_MODELS[agent]
    return "inherit" if agent.lower() in INHERITING_AGENTS else None


def unknown_agent_type(data: dict) -> str | None:
    """The agent type of an Agent/Task launch that sets no model and whose type this guard cannot
    resolve, else None. Such a launch may run any model, so it is refused until it names one."""
    ti = data.get("tool_input")
    if data.get("tool_name") == "Workflow" or not isinstance(ti, dict) or str(ti.get("model") or "").strip():
        return None
    agent = ti.get("subagent_type", "general-purpose")
    return None if agent_type_model(data, agent) else (str(agent)[:60] or "(blank)")


def launch_model_verdict(data: dict) -> tuple[str, str]:
    """('below' | 'top' | 'unknown', why) for the model this launch would really run."""
    if data.get("tool_name") == "Workflow":
        if workflow_names_top_tier(data):
            return "top", "the Workflow script names a fable model or agent"
        literals = [w for text in workflow_scripts(data) for w in script_model_literals(text)]
        if any(classify_model(w) == "top" for w in literals):
            return "top", "the Workflow script names a fable model"
        odd = unknown_model_text(data)
        if odd:
            return "unknown", "in the Workflow script, " + _unknown_model_why(odd)
        return "unknown", ("a Workflow launch names its agents inside its script, and this guard cannot work "
                           "out every model a script runs")
    ti = data.get("tool_input")
    if not isinstance(ti, dict):
        return "unknown", "the launch input is not an object"
    verdict, why = _agent_launch_verdict(data, ti)
    extra = sorted(str(k) for k in ti if k not in AGENT_INPUT_KEYS)
    if extra and verdict != "top":
        return "unknown", "the launch input has keys this guard does not know (" + ", ".join(extra)[:120] + ")"
    if "effort" in ti and ti["effort"] not in EFFORT_LEVELS and verdict != "top":
        return "unknown", "the launch sets an effort other than " + ", ".join(EFFORT_LEVELS)
    return verdict, why


def _agent_launch_verdict(data: dict, ti: dict) -> tuple[str, str]:
    sub_env = os.environ.get("CLAUDE_CODE_SUBAGENT_MODEL")
    if sub_env:
        verdict = classify_model(sub_env)
        if verdict != "below":
            return ("top" if verdict == "top" else "unknown"), "the subagent model setting is not a known model below the top tier"
    model = ti.get("model")
    if model is not None and model != "":
        verdict = classify_model(model)
        why = "the model field names the top tier" if verdict == "top" else _unknown_model_why(str(model)[:60])
    else:
        agent = ti.get("subagent_type", "general-purpose")
        if not isinstance(agent, str) or not agent:
            return "unknown", "the agent type is not a name"
        resolved = agent_type_model(data, agent)
        if resolved is None:
            return "unknown", f"no definition of the agent type {agent[:60]!r} was found"
        verdict = classify_model(resolved)
        if model == "" and verdict != "top":
            return "unknown", "the model field is blank"
        why = f"the agent type {agent[:60]!r} runs " + ("the top tier" if verdict == "top" else "a model this guard does not know")
    if verdict == "inherit":
        parent = transcript_model(data)
        verdict = "unknown" if parent is None else classify_model(parent)
        verdict = "unknown" if verdict == "inherit" else verdict
        why = ("the launch inherits this session's model, which is the top tier" if verdict == "top"
               else "the launch inherits this session's model, which this guard could not read")
    return verdict, ("" if verdict == "below" else why)


# ---------------------------------------------------------------------------
# The designation grant (dispatchwright 1.2.11). dispatch_gate.py writes it beside the budget file
# when the owner's own start message names a run's prompt file and says `Fable review on`. Read here
# in dispatch mode only: it opens one `fable-*` launch per slot, for the same session, while the
# prompt file is unchanged, for a unit whose row says `designated: <prompt id>`. A spend control,
# not a tamper-proof one: a shell can write the file, as it can the budget file.
# ---------------------------------------------------------------------------
GRANT_FILE_NAME = "dispatch-grant.json"
# A grant opens at most this many slots (review F1, unit YB); the same number is in dispatch_gate.py.
GRANT_SLOT_MAX = 3
GRANT_WAYS = (
    "Two ways open it: (1) the user's quoted word -- the budget file's top_tier_open "
    "(dispatch_budget_write.py --top-open --owner-word \"<quote>\") plus `owner-called` in this unit's "
    "own ledger row; (2) a designated slot -- the user's own start message names the run's prompt file "
    "under .dispatch/runs/ and says `Fable review on` as a sentence of its own, the prompt's tier table "
    "lists this agent type for this unit, and the unit's row says `designated: <prompt id>`."
)


def grant_path() -> Path:
    return budget_path().parent / GRANT_FILE_NAME


def _read_grant_file() -> dict:
    try:
        data = json.loads(grant_path().read_text(encoding="utf-8"))
    except Exception:
        return {}
    return data if isinstance(data, dict) and isinstance(data.get("grants"), dict) else {}


def _slot_covers(slot_unit, unit: str) -> bool:
    """A slot with no unit covers no unit (review RB finding 2); `RV*` covers units that start RV;
    else the same id."""
    if not slot_unit:
        return False
    su = str(slot_unit)
    if su.endswith("*"):
        prefix = _unit_cell(su[:-1])
        return bool(prefix) and _unit_cell(unit).startswith(prefix)
    return _unit_cell(su) == _unit_cell(unit)


def _run_folder_key(folder) -> str | None:
    """The resolved, case-folded run folder; None for a missing one or one with a `..` segment."""
    if not folder:
        return None
    p = Path(str(folder))
    if ".." in p.parts:
        return None
    try:
        return os.path.normcase(str(p.resolve()))
    except (OSError, RuntimeError, ValueError):
        return None


def designation_slot(data: dict, row: dict | None, unit: str | None, session_id: str,
                     now: float | None = None, ledger: Path | None = None):
    """((grant key, slot index), "") for the live grant slot that opens this launch, else (None, why).
    The ledger in use must sit in the grant's own run folder (review RB finding 3)."""
    now = time.time() if now is None else now
    if ledger is None:
        return None, "the ledger in use is unknown"
    try:
        ledger_run = os.path.normcase(str(Path(ledger).resolve().parent))
    except (OSError, RuntimeError, ValueError):
        return None, "the ledger in use cannot be resolved"
    ti = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    agent = str(ti.get("subagent_type") or "").strip().lower()
    if not agent.startswith("fable-"):
        return None, "a grant opens a `fable-*` agent type, and this launch names none"
    if not session_id or session_id == "unknown-session":
        return None, "the launch carries no session id"
    if not unit or row is None:
        return None, "no ledger row is bound to this launch"
    grants = _read_grant_file().get("grants") or {}
    if not grants:
        return None, "no grant is on file"
    why = []
    for key, g in grants.items():
        if not isinstance(g, dict):
            continue
        if g.get("session") != session_id:
            why.append("the grant on file is another session's")
            continue
        try:
            expires = float(g.get("expires"))
        except (TypeError, ValueError):
            expires = 0.0
        if not (expires == expires and expires > now and expires != float("inf")):
            why.append("the grant on file has expired")
            continue
        if _run_folder_key(g.get("run_folder")) != ledger_run:
            why.append("the grant is for another run's folder than the ledger in use")
            continue
        pid = str(g.get("prompt_id") or "")
        if not pid or not re.search(rf"(?i)\bdesignated:\s*`?{re.escape(pid)}(?![A-Za-z0-9])", row.get("_raw", "")):
            why.append(f"this unit's row does not say `designated: {pid or '?'}`")
            continue
        try:
            sha = hashlib.sha256(Path(str(g.get("prompt_file"))).read_bytes()).hexdigest()
        except Exception:
            why.append("the granted prompt file cannot be read")
            continue
        if sha != g.get("sha256"):
            why.append("the granted prompt file changed since the owner's message")
            continue
        raw_slots = g.get("slots") if isinstance(g.get("slots"), list) else []
        if len(raw_slots) > GRANT_SLOT_MAX:
            why.append(f"the grant holds {len(raw_slots)} slots, more than the {GRANT_SLOT_MAX} a grant may open")
            continue
        slots = [(i, s) for i, s in enumerate(raw_slots) if isinstance(s, dict)]
        for i, s in slots:
            if (not s.get("used") and not _slot_claimed(key, g, i) and str(s.get("agent") or "").lower() == agent
                    and _slot_covers(s.get("unit"), unit)):
                return (key, i), ""
        why.append(f"no unused {agent} slot covers unit {unit}")
    return None, "; ".join(dict.fromkeys(why)) or "no grant is on file"


def grant_claim_path(key: str, grant: dict, idx: int) -> Path:
    """The claim file of one slot, beside the grant (review RB finding 4). Its name hashes the grant
    key, the grant's expiry (a replacing message keeps it), the slot's agent and unit, and which
    copy of that pair it is, so a replaced grant keeps its claims and a new grant starts clean.
    dispatch_gate.py computes the same name to prune claims of grants that are gone."""
    slots = grant.get("slots") or []
    s = slots[idx]
    pair = (str(s.get("agent") or "").lower(), str(s.get("unit") or ""))
    k = sum(1 for o in slots[:idx] if isinstance(o, dict)
            and (str(o.get("agent") or "").lower(), str(o.get("unit") or "")) == pair)
    tag = hashlib.sha256(f"{key}\n{float(grant.get('expires', 0))!r}\n{pair[0]}\n{pair[1]}\n{k}"
                         .encode("utf-8")).hexdigest()[:24]
    return grant_path().parent / f"dispatch-grant.{tag}.claim"


def _slot_claimed(key: str, grant: dict, idx: int) -> bool:
    try:
        return grant_claim_path(key, grant, idx).exists()
    except Exception:
        return True   # fail closed: a slot whose claim cannot be checked counts as spent


def spend_designation_slot(slot, unit: str, agent: str = "") -> bool:
    """Spend one slot: re-read the grant, re-check the agent and unit at that index, then claim the
    slot with an O_CREAT|O_EXCL file beside the grant (review RB finding 4). Exactly one of two
    launches racing for a slot creates the file; the other fails closed. The used mark in the grant
    file is a record only, written after the claim; the claim file is what keeps a slot spent."""
    key, idx = slot
    path = grant_path()
    try:
        raw = path.read_bytes()
        data = json.loads(raw.decode("utf-8"))
        g = data["grants"][key]
        s = g["slots"][idx]
        if (not isinstance(s, dict) or s.get("used")
                or (agent and str(s.get("agent") or "").lower() != agent.lower())
                or not _slot_covers(s.get("unit"), unit)):
            return False
        claim = grant_claim_path(key, g, idx)
        fd = os.open(str(claim), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except Exception:
        return False
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump({"grant": key, "slot": idx, "unit": unit, "at": time.time()}, fh)
    except Exception:
        pass
    # The record: mark the slot used, but only over the bytes this launch read (a grant the gate
    # rewrote meanwhile is never overwritten with the older copy).
    try:
        s.update(used=True, used_by=unit, used_at=time.time())
        fd2, tmp = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
        with os.fdopen(fd2, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=1)
        if path.read_bytes() == raw:
            os.replace(tmp, path)
        else:
            os.unlink(tmp)
    except Exception:
        pass
    return True


# ---------------------------------------------------------------------------
# Usage windows (dispatchwright 1.3.0, its references/window-fit.md). The reader
# is duplicated in dispatch_gate.py on purpose: each hook installs alone into
# ~/.claude/hooks/ and imports nothing beside itself.
# ---------------------------------------------------------------------------
WINDOWS_STALE_SECONDS = 15 * 60
WINDOWS_CLOCK_SKEW_SECONDS = 5 * 60
DEFAULT_STOP_PCT = 95.0   # the documented stop band (dispatchwright meters.md); a default, not a measurement
STOP_PCT_RANGE = (50.0, 95.0)   # the band a budget file may set; only stop_max() lifts the top
STOP_MAX_LIMIT = 100.0
HOOKS_DIR = Path(__file__).resolve().parent
STOP_MAX_FILE = HOOKS_DIR / "gatewarden" / "launch_throttle.local.json"   # a test points it elsewhere
SAFETY_MARGIN = 0.15
WINDOW_LABELS = (("five_hour", "5h"), ("seven_day", "7d"))
STOP_WINDOWS = (("five_hour", "5-hour"), ("seven_day", "7-day"))


def stop_max() -> float:
    """The highest stop a budget file may set: 95, or the rig's own `stop_max` (95 to 100) in
    STOP_MAX_FILE, which gatewarden's launch_throttle and the budget writer read too. Only the user
    writes that folder. A missing, unreadable or wrong value is 95."""
    try:
        v = json.loads(STOP_MAX_FILE.read_text(encoding="utf-8")).get("stop_max")
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            return STOP_PCT_RANGE[1]
        return min(max(float(v), STOP_PCT_RANGE[1]), STOP_MAX_LIMIT)
    except Exception:
        return STOP_PCT_RANGE[1]


def stop_band() -> tuple[float, str]:
    """(stop percent, source). dispatchwright's unexpired budget file's
    `stop_bands.stop` when it is a number from 50 to stop_max(), else the
    documented 95% default. Never raises (K8a, audit K7-2-22: the guard held
    its own 97% literal on the 5-hour window only)."""
    try:
        d = json.loads(budget_path().read_text(encoding="utf-8"))
        exp = d.get("expires_at")
        from datetime import datetime, timezone
        if datetime.strptime(exp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) <= datetime.now(timezone.utc):
            return DEFAULT_STOP_PCT, "default"
        v = (d.get("stop_bands") or {}).get("stop")
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return DEFAULT_STOP_PCT, "default"
        top = stop_max()
        by = f"{STOP_MAX_FILE.parent.name}/{STOP_MAX_FILE.name}"
        if not STOP_PCT_RANGE[0] <= float(v) <= top:
            return DEFAULT_STOP_PCT, (f"default (budget file stop {float(v):g} is outside 50-{top:g}, clamped; "
                                      f"`stop_max` in {by} sets the top)")
        if float(v) > STOP_PCT_RANGE[1]:
            return float(v), f"budget file (top {top:g} from {by})"
        return float(v), "budget file"
    except Exception:
        return DEFAULT_STOP_PCT, "default"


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
    object, or (unless fixture) older than WINDOWS_STALE_SECONDS. None means
    'say nothing' here, never 'block'."""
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


def _pct_of(windows: dict | None, key: str):
    w = (windows or {}).get(key)
    if not isinstance(w, dict):
        return None
    v = w.get("used_percentage")
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return float(v)


def tokens_per_percent(cal: dict | None, key: str) -> float | None:
    """The measured tokens-per-percent for a window, or None when there is no
    measurement (no file, no entry, zero samples, or a non-number)."""
    wins = (cal or {}).get("windows")
    entry = wins.get(key) if isinstance(wins, dict) else None
    if not isinstance(entry, dict):
        return None
    tpp = entry.get("tokens_per_percent")
    samples = entry.get("samples")
    if isinstance(tpp, bool) or not isinstance(tpp, (int, float)) or tpp <= 0:
        return None
    if not isinstance(samples, int) or samples < 1:
        return None
    return float(tpp)


def safety_margin(cal: dict | None) -> float:
    m = (cal or {}).get("margin")
    if isinstance(m, bool) or not isinstance(m, (int, float)) or not (0 <= m < 1):
        return SAFETY_MARGIN
    return float(m)


_TOKENS_RE = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*([kKmM])?")


def parse_tokens(cell: str) -> int | None:
    """The leading number of an estimated_tokens cell: `60000`, `60,000`,
    `60k (median of 4 rows)`, `1.2M (owner)`. None when there is no number --
    the caller counts that as 0 and names the cell."""
    m = _TOKENS_RE.search(str(cell or ""))
    if not m:
        return None
    try:
        n = float(m.group(1).replace(",", ""))
    except ValueError:
        return None
    unit = (m.group(2) or "").lower()
    if unit == "k":
        n *= 1_000
    elif unit == "m":
        n *= 1_000_000
    return int(n)


def _is_open(row: dict) -> bool:
    """Open means `dispatched`, `committed` or `checking`, exactly (B4, observation 0437; `checking`
    2026-10-20). A blank, a placeholder
    or another word (`running`) is not an open status; a misaligned row is not read at all."""
    return _norm(row.get("status", "")) in OPEN_STATUSES


def _status_rows(path: Path) -> list:
    """Every row as a dict of the cells the window step reads."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return []
    return _table_rows(text, path.suffix.lower(), ("unit_id", "status", "surface", "estimated_tokens", "window"))


def open_rows(path: Path) -> list:
    """Every open row as a dict of the cells the window step reads."""
    return [r for r in _status_rows(path) if _is_open(r)]


def only_planned_rows(path: Path) -> bool:
    """True when the ledger holds planned rows and no open one: a plan covers no launch."""
    rows = _status_rows(path)
    return any(_norm(r.get("status", "")) == "planned" for r in rows) and not any(_is_open(r) for r in rows)


def estimated_open_tokens(path: Path) -> tuple[int, list]:
    """(sum of estimated_tokens over open rows, taken exactly as written; the
    unit ids whose cell carried no number).

    No re-weighting by the surface cell's x<N> agent-count token happens
    here: the plan's estimate for a fan-out row is already N x per-agent
    (dispatchwright's references/window-fit.md, ledger-schema.md's estimated_tokens field),
    so multiplying again would double-count. The x<N> token weights the
    wave cap in open_unit_count(), not this sum."""
    total = 0
    unreadable = []
    for row in open_rows(path):
        n = parse_tokens(row.get("estimated_tokens", ""))
        if n is None:
            unreadable.append(row.get("unit_id") or "?")
            continue
        total += n
    return total, unreadable


def all_open_rows_next(path: Path) -> bool:
    rows = open_rows(path)
    if not rows:
        return False
    return all(_norm(r.get("window", "")).startswith("next") for r in rows)


HARD_CEILING_PCT = 99.0   # the owner override passes no launch at or above this; it binds that path only


def is_owner_override(data: dict) -> bool:
    """The owner's override of the stop band, read off the call: any string value
    in tool_input has the line `owner-override`, alone on it, so a brief that bans or
    explains the phrase grants nothing. Claude adds the line only when the owner said
    so in the conversation (owner 2026-10-14 18:33Z: a soft guard)."""
    ti = data.get("tool_input")
    if not isinstance(ti, dict):
        return False
    return any(isinstance(v, str) and re.search(r"(?im)^\s*owner-override\s*$", v) for v in ti.values())


def is_resume_call(data: dict) -> bool:
    """The owner's explicit resume, read off the call itself: any string
    value in tool_input has the line `resume: <id>`, alone on it."""
    ti = data.get("tool_input")
    if not isinstance(ti, dict):
        return False
    line = r"(?im)^\s*resume:[ \t]*`?[A-Za-z0-9][A-Za-z0-9._-]*`?\s*$"
    return any(isinstance(v, str) and re.search(line, v) for v in ti.values())


def _local(ts, fmt: str) -> str:
    try:
        return time.strftime(fmt, time.localtime(float(ts)))
    except Exception:
        return ""


def record_pct_at_dispatch(path: Path, windows: dict) -> bool:
    """Fill each open row's EMPTY `pct_at_dispatch` cell with `5h=<pct> 7d=<pct>`.
    Markdown ledgers only; the file's own line ending is kept; only the
    target cell's bytes change. Returns True when something was written.
    Never raises -- a failed write is not a reason to block a dispatch."""
    try:
        if path.suffix.lower() != ".md":
            return False
        parts = []
        for key, label in WINDOW_LABELS:
            pct = _pct_of(windows, key)
            if pct is not None:
                parts.append(f"{label}={pct:g}")
        if not parts:
            return False
        value = " ".join(parts)
        raw = path.read_bytes()
        eol = b"\r\n" if raw.count(b"\r\n") > raw.count(b"\n") - raw.count(b"\r\n") else b"\n"
        lines = raw.split(eol)
        header_idx = None
        col = status_col = None
        for i, ln in enumerate(lines):
            s = ln.decode("utf-8", errors="replace")
            if s.strip().startswith("|"):
                cells = [c.strip().lower() for c in s.strip().strip("|").split("|")]
                if "pct_at_dispatch" in cells:
                    header_idx, col = i, cells.index("pct_at_dispatch")
                    status_col = next((j for j, c in enumerate(cells) if "status" in c), None)
                    break
        if header_idx is None:
            return False
        changed = False
        for i in range(header_idx + 1, len(lines)):
            s = lines[i].decode("utf-8", errors="replace")
            if not s.strip().startswith("|"):
                if s.strip():
                    break  # the table ended
                continue
            bars = [j for j, ch in enumerate(s) if ch == "|"]
            if len(bars) < col + 2:
                continue
            cells = [c.strip() for c in s.strip().strip("|").split("|")]
            if all(set(c) <= {"-", ":"} for c in cells):
                continue
            status = cells[status_col] if status_col is not None and status_col < len(cells) else ""
            if not _is_open({"status": status}):
                continue
            cell = s[bars[col] + 1:bars[col + 1]]
            if cell.strip() and _norm(cell) not in PLACEHOLDER_CELLS:
                continue
            s = s[:bars[col] + 1] + f" {value} " + s[bars[col + 1]:]
            lines[i] = s.encode("utf-8")
            changed = True
        if changed:
            # Atomic: a crash mid-write must not truncate the live ledger (K7-2-24).
            tmp_path = path.with_name(f".{path.name}.{os.getpid()}.tmp")
            try:
                tmp_path.write_bytes(eol.join(lines))
                os.replace(tmp_path, path)
            finally:
                if tmp_path.exists():
                    tmp_path.unlink()
        return changed
    except Exception:
        return False


def window_step(ledger: Path, data: dict, fixture_windows: Path | None = None,
                fixture_cal: Path | None = None) -> tuple[int, str | None, str | None]:
    """(exit code, stderr reason or None, additionalContext line or None) for
    the usage-window rule in the docstring. Runs only after the ledger checks
    have passed; exit 2 here is the stop-band block and nothing else."""
    fixture = fixture_windows is not None
    windows = read_windows(fixture_windows or windows_path(), fixture=fixture)
    if windows is None:
        return 0, None, None
    cal = read_calibration(fixture_cal or calibration_path())
    stop, stop_src = stop_band()
    overrides = []
    for key, name in STOP_WINDOWS:
        used = _pct_of(windows, key)
        if used is None or used < stop:
            continue
        # Deferred wave, explicit resume: the stop-band reading is stale by construction.
        if all_open_rows_next(ledger) and is_resume_call(data):
            continue
        # Soft band (owner 2026-10-14): the owner's override, said in chat and carried
        # on the call as the line `owner-override`, passes the stop band below the hard ceiling. It passes
        # this window only: the next one is still checked.
        if is_owner_override(data) and used < HARD_CEILING_PCT:
            overrides.append(
                f"dispatch_ledger_guard: OWNER OVERRIDE -- the {name} window is {used:g}% used "
                f"(stop band {stop:g}%, {stop_src}); launching on the owner's word. The unit must "
                "commit after every green step: it may stop mid-run at the limit."
            )
            continue
        fmt = "%H:%M" if key == "five_hour" else "%a %H:%M"
        when = _local((windows.get(key) or {}).get("resets_at"), fmt) or "unknown"
        return 2, (
            f"dispatch_ledger_guard: the {name} usage window is {used:g}% used (>= "
            f"{stop:g}%, the {stop_src} stop band); it resets at {when} local. A unit launched now dies "
            "mid-write. Wait for the reset, or -- if this wave was already fitted to the next "
            "window (every open row's `window` cell says `next`) -- launch it as an explicit "
            "resume once the window has rolled: the line `resume: <id>`, alone, in the prompt. "
            "See dispatchwright's references/window-fit.md."
        ), None
    est, unreadable = estimated_open_tokens(ledger)
    margin = safety_margin(cal)
    warnings = []
    for key, label in WINDOW_LABELS:
        used = _pct_of(windows, key)
        tpp = tokens_per_percent(cal, key)
        if used is None or tpp is None:
            continue
        remaining = (100.0 - used) * tpp * (1.0 - margin)
        if remaining < est:
            when = _local((windows.get(key) or {}).get("resets_at"), "%H:%M" if key == "five_hour" else "%a %H:%M")
            warnings.append(
                f"{label} {used:g}% used, remaining allowance ~{int(remaining):,} tokens after a "
                f"{int(margin * 100)}% margin at {int(tpp):,} tokens/% -- below the {est:,} tokens "
                f"the open rows estimate" + (f"; resets {when}" if when else "")
            )
    context = None
    if warnings:
        context = (
            "dispatch_ledger_guard WARNING (usage windows): " + " · ".join(warnings) + ". "
            "Split the wave at a unit boundary so the remainder waits for the reset "
            "(dispatchwright's references/window-fit.md), or confirm with the owner before launching."
            + (f" Rows with no readable estimated_tokens counted as 0: {', '.join(unreadable)}." if unreadable else "")
        )
    if not fixture:
        record_pct_at_dispatch(ledger, windows)
    return 0, None, "\n".join(overrides + ([context] if context else [])) or None


TIERED_LEDGER = (
    "| unit_id | task | class | model | effort | surface |\n"
    "|---------|------|-------|-------|--------|---------|\n"
    "| U1 | thing | judgment | Claude Opus 5 | high | subagent (background) |\n"
)


# Runs this file's main() with STOP_MAX_FILE moved. Its argv: this file, the new path, then the hook's
# own arguments. A launcher, not a variable or a flag: those would let any caller lift the stop.
SELFTEST_LAUNCHER = """import importlib.util, sys
from pathlib import Path
sys.dont_write_bytecode = True
guard, stop_max_file = sys.argv[1:3]
spec = importlib.util.spec_from_file_location("dispatch_ledger_guard_case", guard)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
mod.STOP_MAX_FILE = Path(stop_max_file)
sys.argv = [guard] + sys.argv[3:]
sys.exit(mod.main())
"""


def _run_guard_full(payload, flag: dict | None, tmp: Path, env_extra: dict | None = None,
                    argv: list | None = None) -> tuple[int, str, str]:
    """Run this file as the real hook, in a subprocess, against a temp flag.
    The selftest asserts on EXIT CODES, not on internal returns -- D2 was
    exactly the kind of bug an internals-only test cannot see. Returns
    (exit code, stdout, stderr)."""
    flag_file = tmp / "flag.json"
    if flag is None:
        if flag_file.exists():
            flag_file.unlink()
    else:
        flag_file.write_text(json.dumps(flag), encoding="utf-8")
    env = dict(os.environ)
    env["CLAUDE_DISPATCH_FLAG"] = str(flag_file)
    env.pop("CLAUDE_DISPATCH_LEDGER", None)
    # Isolate every case from the live windows and calibration files: a fresh
    # reading on the rig must not change what the pre-1.3.0 cases see.
    env["CLAUDE_USAGE_WINDOWS"] = str(tmp / "no-usage-windows.json")
    env["CLAUDE_USAGE_CALIBRATION"] = str(tmp / "no-usage-calibration.json")
    # ... and from the live budget file and rig gate (RV-SKILLS-WF F11): a case that wants either
    # passes its own through env_extra.
    env["DISPATCH_BUDGET_FILE"] = str(tmp / "no-budget-decision.json")
    env["DISPATCH_RIG_GATE"] = str(tmp / "no-rig-gate.py")
    # ... and from the live gatewarden event log: a refusal in a case writes its line under tmp.
    env["GATEWARDEN_EVENTS"] = str(tmp / "events.jsonl")
    env.update(env_extra or {})
    # ... and from the rig's own throttle file, which can raise the top of the stop band: a case
    # reads the one under tmp, which is missing unless the case writes it.
    launcher = tmp / "selftest_launcher.py"
    launcher.write_text(SELFTEST_LAUNCHER, encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(launcher), str(Path(__file__).resolve()),
         str(tmp / STOP_MAX_FILE.name)] + list(argv or []),
        input=payload if isinstance(payload, str) else json.dumps(payload),
        capture_output=True,
        text=True,
        env=env,
    )
    return proc.returncode, proc.stdout, proc.stderr


def _run_guard(payload, flag: dict | None, tmp: Path, env_extra: dict | None = None) -> int:
    return _run_guard_full(payload, flag, tmp, env_extra)[0]


def selftest() -> int:
    """Covers the four fixed defects at the exit-code level, plus the flag and
    parsing logic. Every case names the defect it guards, so a future edit that
    reopens one fails here by name."""
    problems = []
    now = time.time()
    # The rig's own launch-root pointer must not leak into the fixtures (observation 0735).
    os.environ["CLAUDE_DISPATCH_HOME_POINTER"] = str(Path(tempfile.gettempdir()) / "no-such-dispatch-pointer" / "ledger-path")

    # --- flag logic, including D1 ---------------------------------------
    live = {"session_id": "abc", "ts": now}
    if flag_state(live, "abc") != "live":
        problems.append("a fresh flag with a matching session id should read live")
    if flag_state(live, "different-session") != "other-session":
        problems.append("a flag from a different session id should not enforce")
    if flag_state({"session_id": "abc", "ts": now - STALE_SECONDS - 3600}, "abc") != "stale":
        problems.append("a flag older than STALE_SECONDS should read stale")
    if flag_state(None, "abc") != "absent":
        problems.append("a missing flag should never enforce")
    # D1: the payload carries no session id.
    if flag_state(live, "") != "uncorrelated":
        problems.append("D1: a fresh flag plus an empty payload session id must enforce, not skip")
    if flag_state({"session_id": "unknown-session", "ts": now}, "abc") != "uncorrelated":
        problems.append("D1: a fresh flag whose own session id is the unknown sentinel must enforce")
    if flag_state({"session_id": "abc", "ts": now - STALE_SECONDS - 3600}, "") != "stale":
        problems.append("D1: a stale flag must still be stale even with no payload session id")

    # --- cell validators, D4 --------------------------------------------
    for good in ("Claude Opus 5", "Claude Haiku 4.5", "claude-sonnet-5", "gpt-5", "o3", "Claude Opus"):
        if not names_a_model(good):
            problems.append(f"D4: a real model name was rejected: {good!r}")
    for junk in ("", "-", "—", "TBD", "?", "x", "auto", "model", "n/a", "  "):
        if names_a_model(junk):
            problems.append(f"D4: a placeholder passed as a model name: {junk!r}")
    for good in ("none", "low", "medium", "high", "max", "effort: high", "high (extended thinking)"):
        if not names_an_effort(good):
            problems.append(f"D4: a real effort was rejected: {good!r}")
    for junk in ("", "-", "?", "x", "TBD", "42", "???"):
        if names_an_effort(junk):
            problems.append(f"D4: a placeholder passed as an effort: {junk!r}")
    for good in ("subagent (background)", "main conversation", "worktree wt-1", "cloud routine"):
        if not names_a_surface(good):
            problems.append(f"D4: a real surface was rejected: {good!r}")
    for junk in ("", "-", "?", "x", "TBD", "n/a", "  "):
        if names_a_surface(junk):
            problems.append(f"D4: a placeholder passed as a surface: {junk!r}")

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)

        # --- ledger parsing ---------------------------------------------
        empty_md = tmp / "empty.md"
        empty_md.write_text(
            "| unit_id | task | class | model | effort | surface |\n"
            "|---|---|---|---|---|---|\n"
            "| U1 | thing | mechanical |  |  |  |\n",
            encoding="utf-8",
        )
        if ledger_has_populated_row(empty_md):
            problems.append("an all-blank ledger row was read as populated")

        junk_md = tmp / "junk.md"
        junk_md.write_text(
            "| unit_id | task | class | model | effort | surface |\n"
            "|---|---|---|---|---|---|\n"
            "| U1 | thing | mechanical | TBD | ? | x |\n",
            encoding="utf-8",
        )
        if ledger_has_populated_row(junk_md):
            problems.append("D4: a row of TBD / ? / x was read as tiered")

        filled_md = tmp / "filled.md"
        filled_md.write_text(TIERED_LEDGER, encoding="utf-8")
        if not ledger_has_populated_row(filled_md):
            problems.append("a fully-populated ledger row was not recognized")

        filled_csv = tmp / "filled.csv"
        filled_csv.write_text(
            "unit_id,task,class,model,effort,surface\n"
            "U1,thing,mechanical,Claude Haiku 4.5,none,subagent (background)\n",
            encoding="utf-8",
        )
        if not ledger_has_populated_row(filled_csv):
            problems.append("a fully-populated CSV ledger row was not recognized")

        junk_csv = tmp / "junk.csv"
        junk_csv.write_text(
            "unit_id,task,class,model,effort,surface\nU1,thing,mechanical,TBD,?,x\n",
            encoding="utf-8",
        )
        if ledger_has_populated_row(junk_csv):
            problems.append("D4: a CSV row of TBD / ? / x was read as tiered")

        # --- ledger currency, D3 -----------------------------------------
        fresh_dir = tmp / "fresh" / ".dispatch" / "runs" / "r1"
        fresh_dir.mkdir(parents=True)
        fresh_ledger = fresh_dir / "ledger.md"
        fresh_ledger.write_text(TIERED_LEDGER, encoding="utf-8")
        if not ledger_is_current(fresh_ledger, "abc"):
            problems.append("a ledger written just now should read as current")
        if find_ledger(str(tmp / "fresh"), "abc") is None:
            problems.append("find_ledger did not locate a fresh ledger under .dispatch/runs/*/")

        old_dir = tmp / "old" / ".dispatch" / "runs" / "2020-01-01-ancient"
        old_dir.mkdir(parents=True)
        old_ledger = old_dir / "ledger.md"
        old_ledger.write_text(TIERED_LEDGER, encoding="utf-8")
        ancient = now - STALE_SECONDS - 3600
        os.utime(old_ledger, (ancient, ancient))
        if ledger_is_current(old_ledger, "abc"):
            problems.append("D3: a ledger older than the flag's window read as current")
        if find_ledger(str(tmp / "old"), "abc") is not None:
            problems.append("D3: find_ledger returned a stale ledger, which is the permanent-disarm bug")

        marked_dir = tmp / "marked" / ".dispatch" / "runs" / "r1"
        marked_dir.mkdir(parents=True)
        marked = marked_dir / "ledger.md"
        marked.write_text(TIERED_LEDGER + "\nsession: sess-xyz\n", encoding="utf-8")
        os.utime(marked, (ancient, ancient))
        if not ledger_is_current(marked, "sess-xyz"):
            problems.append("a ledger naming the current session should stay current despite its mtime")
        if ledger_is_current(marked, "some-other-session"):
            problems.append("D3: an old ledger naming a DIFFERENT session read as current")

        missing = find_ledger(str(tmp / "nothing-here"), "abc")
        if missing is not None:
            problems.append("find_ledger found a ledger in a directory with no .dispatch/runs/ tree")

        # --- wave-cap enforcement, 2026-08-20 audit P1-2 ---------------------
        def _row(unit_id, repo="—", worktree="—", status="dispatched"):
            return (
                f"| {unit_id} | thing | mechanical | Claude Opus 5 | high | "
                f"subagent (background) | {repo} | {worktree} | x | 1 | t | | | | | {status} |"
            )

        header = (
            "| unit_id | task | class | model | effort | surface | repo | worktree | "
            "expected_artifacts | estimated_tokens | dispatch_ts | commit_sha | commit_ts | "
            "push_ts | remote_sha | status |\n"
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|\n"
        )

        under_cap = tmp / "under_cap.md"
        under_cap.write_text(header + "\n".join(_row(f"U{i}") for i in range(1, 4)), encoding="utf-8")
        if open_unit_count(under_cap) != 3:
            problems.append("open_unit_count miscounted 3 dispatched rows")

        over_cap = tmp / "over_cap.md"
        over_cap.write_text(header + "\n".join(_row(f"U{i}") for i in range(1, 8)), encoding="utf-8")
        if open_unit_count(over_cap) != 7:
            problems.append("open_unit_count miscounted 7 dispatched rows")

        # The cap from dispatchwright's budget file (2026-10-06). Every later check in
        # this selftest (and its subprocesses) sees no budget file, so 6 holds.
        from datetime import datetime, timedelta, timezone
        bud = tmp / "budget.json"
        fut = (datetime.now(timezone.utc) + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        past = (datetime.now(timezone.utc) - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        os.environ["DISPATCH_BUDGET_FILE"] = str(bud)
        for ceiling, exp, want in ((10, fut, 10), (20, fut, CEILING_LIMIT), (3, fut, 6),
                                   (10, past, 6), ("10", fut, 6)):
            bud.write_text(json.dumps({"expires_at": exp, "parallel_ceiling": ceiling}), encoding="utf-8")
            if concurrent_cap() != want:
                problems.append(f"concurrent_cap: ceiling {ceiling!r} expiring {exp} gave "
                                f"{concurrent_cap()}, want {want}")
        bud.write_text("{not json", encoding="utf-8")
        if concurrent_cap() != 6:
            problems.append("concurrent_cap: a malformed budget file did not keep 6")
        # Turbo (owner 2026-10-20, reversing the 2026-10-16 no-cap ruling): a stamped
        # turbo file gives 12 for all units, never None; its numeric ceiling clamps to
        # 6..12; an unstamped turbo file is no turbo (6). Every other shape keeps the
        # numeric rules above.
        turbo_cases = (
            ("stamped turbo + null ceiling = 12, never no cap",
             _test_stamp({"mode": "turbo", "parallel_ceiling": None, "expires_at": fut}), 12),
            ("stamped turbo + 'none' ceiling = 12",
             _test_stamp({"mode": "turbo", "parallel_ceiling": "None", "expires_at": fut}), 12),
            ("unstamped turbo + null ceiling = 6", {"mode": "turbo", "parallel_ceiling": None, "expires_at": fut}, 6),
            ("turbo expired = 6", _test_stamp({"mode": "turbo", "parallel_ceiling": None, "expires_at": past}), 6),
            ("stamped turbo + numeric 8 = 6 (a turbo number is the lower answer, 1..6: F16)",
             _test_stamp({"mode": "turbo", "parallel_ceiling": 8, "expires_at": fut}), 6),
            ("stamped turbo + numeric 4 = 4 (the user's lower number holds as written: F16)",
             _test_stamp({"mode": "turbo", "parallel_ceiling": 4, "expires_at": fut}), 4),
            ("unstamped turbo + numeric 8 = 6", {"mode": "turbo", "parallel_ceiling": 8, "expires_at": fut}, 6),
            ("unstamped turbo without the key = 6", {"mode": "turbo", "expires_at": fut}, 6),
            ("null outside turbo = 6", {"mode": "pace", "parallel_ceiling": None, "expires_at": fut}, 6),
            ("'none' outside turbo = 6", {"mode": "reset-eve", "parallel_ceiling": "none", "expires_at": fut}, 6),
            ("turbo + junk string = 6", {"mode": "turbo", "parallel_ceiling": "lots", "expires_at": fut}, 6),
            ("turbo + no expiry = 6", {"mode": "turbo", "parallel_ceiling": None}, 6),
            ("a JSON list = 6", [1, 2], 6),
        )
        for label, body, want in turbo_cases:
            bud.write_text(json.dumps(body), encoding="utf-8")
            if concurrent_cap() != want:
                problems.append(f"concurrent_cap: {label} gave {concurrent_cap()!r}, want {want!r}")
        bud.write_text('{"mode": "turbo", "parallel_ceiling": nul', encoding="utf-8")
        if concurrent_cap() != 6:
            problems.append("concurrent_cap: a malformed turbo budget file did not keep 6")
        os.environ["DISPATCH_BUDGET_FILE"] = str(tmp / "no-budget.json")
        if concurrent_cap() != 6:
            problems.append("concurrent_cap: an absent budget file did not keep 6")

        mixed_terminal = tmp / "mixed_terminal.md"
        rows = [_row(f"U{i}") for i in range(1, 6)] + [
            _row("U6", status="pushed"), _row("U7", status="verified"),
        ]
        mixed_terminal.write_text(header + "\n".join(rows), encoding="utf-8")
        if open_unit_count(mixed_terminal) != 5:
            problems.append("open_unit_count counted a pushed/verified row as still open")

        no_collision = tmp / "no_collision.md"
        no_collision.write_text(
            header + "\n".join(
                [_row("U1", repo="workshop", worktree="wt-u1"), _row("U2", repo="workshop", worktree="wt-u2")]
            ),
            encoding="utf-8",
        )
        if repo_collision(no_collision) is not None:
            problems.append("repo_collision flagged two writers that each have their own worktree")

        yes_collision = tmp / "yes_collision.md"
        yes_collision.write_text(
            header + "\n".join(
                [_row("U1", repo="workshop", worktree="—"), _row("U2", repo="workshop", worktree="—")]
            ),
            encoding="utf-8",
        )
        if repo_collision(yes_collision) != "workshop":
            problems.append("repo_collision missed two bare-tree writers on the same repo")

        different_repos = tmp / "different_repos.md"
        different_repos.write_text(
            header + "\n".join(
                [_row("U1", repo="workshop", worktree="—"), _row("U2", repo="citadel", worktree="—")]
            ),
            encoding="utf-8",
        )
        if repo_collision(different_repos) is not None:
            problems.append("repo_collision flagged two bare-tree writers on DIFFERENT repos")

        # --- agent-count token in the surface cell, observation #0022 -------
        for good, want in (
            ("subagent (workflow) x245", 245),
            ("subagent (workflow) x1", 1),
            ("subagent (background) X12", 12),
            ("subagent (workflow) x245 ", 245),
        ):
            if agent_multiplier(good) != want:
                problems.append(f"0022: agent_multiplier({good!r}) should be {want}, "
                                 f"got {agent_multiplier(good)}")
        for plain in ("subagent (background)", "main conversation", "worktree wt-1", "cloud routine"):
            if agent_multiplier(plain) != 1:
                problems.append(f"0022: a surface cell with no token should default to 1: {plain!r}")
        for malformed in ("subagent (workflow) x", "subagent (workflow) x0", "subagent (workflow) xN",
                           "subagent (workflow) x-5", "boxed245", "",
                           "x9 subagent (workflow)", "subagent (background) - retried x2 after timeout"):
            if agent_multiplier(malformed) != 1:
                problems.append(f"0022: a malformed/absent token should default to 1, not zero out "
                                 f"the row: {malformed!r} -> {agent_multiplier(malformed)}")
        if agent_multiplier("subagent (workflow) x3 then x245") != 245:
            problems.append("0022: two tokens in one cell should take the LAST one")

        workflow_row = (
            "| unit_id | task | class | model | effort | surface | repo | worktree | "
            "expected_artifacts | estimated_tokens | dispatch_ts | commit_sha | commit_ts | "
            "push_ts | remote_sha | status |\n"
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|\n"
            "| V-A | verify findings | judgment | Claude Opus 5 | high | "
            "subagent (workflow) x245 | — | — | x | 1 | t | | | | | dispatched |"
        )
        one_workflow_row = tmp / "one_workflow_row.md"
        one_workflow_row.write_text(workflow_row, encoding="utf-8")
        if open_unit_count(one_workflow_row) != 245:
            problems.append(f"0022: a single ledger row of 'x245' agents should count as 245 open "
                             f"units, got {open_unit_count(one_workflow_row)} -- the exact failure "
                             f"mode that hid 245 refuters from the wave cap")

        # --- real exit codes ---------------------------------------------
        fresh_flag = {"session_id": "abc", "ts": now}
        no_ledger_dir = tmp / "bare"
        no_ledger_dir.mkdir()

        cases = [
            # (label, payload, flag, expected exit)
            ("a non-gated tool is never touched",
             {"tool_name": "Read", "session_id": "abc", "cwd": str(no_ledger_dir)}, fresh_flag, 0),
            # 2026-12-18 (review S8-01): outside dispatch mode the launch's model must resolve below
            # the top tier, so these three name a tier agent; the bare launch is now refused.
            ("no flag on disk means nothing is armed",
             {"tool_name": "Task", "session_id": "abc", "cwd": str(no_ledger_dir),
              "tool_input": {"subagent_type": "opus-medium", "prompt": "x"}}, None, 0),
            ("S8-01: no flag, a launch whose model cannot be worked out is refused",
             {"tool_name": "Task", "session_id": "abc", "cwd": str(no_ledger_dir)}, None, 2),
            ("a stale flag means nothing is armed",
             {"tool_name": "Task", "session_id": "abc", "cwd": str(no_ledger_dir),
              "tool_input": {"subagent_type": "opus-medium", "prompt": "x"}},
             {"session_id": "abc", "ts": now - STALE_SECONDS - 3600}, 0),
            ("another session's flag is not ours",
             {"tool_name": "Task", "session_id": "abc", "cwd": str(no_ledger_dir),
              "tool_input": {"subagent_type": "opus-medium", "prompt": "x"}},
             {"session_id": "zzz", "ts": now}, 0),
            ("armed and no ledger blocks",
             {"tool_name": "Task", "session_id": "abc", "cwd": str(no_ledger_dir)}, fresh_flag, 2),
            ("armed with a tiered fresh ledger allows",
             {"tool_name": "Task", "session_id": "abc", "cwd": str(tmp / "fresh")}, fresh_flag, 0),
            # D1
            ("D1: no session id in the payload must still enforce",
             {"tool_name": "Task", "tool_input": {"prompt": "x"}, "cwd": str(no_ledger_dir)}, fresh_flag, 2),
            ("D1: no session id, but a tiered fresh ledger, still allows",
             {"tool_name": "Task", "tool_input": {"prompt": "x"}, "cwd": str(tmp / "fresh")}, fresh_flag, 0),
            # D2
            ("D2: an unreadable ledger blocks with 2, never 1",
             {"tool_name": "Task", "session_id": "abc", "cwd": str(tmp / "trap")}, fresh_flag, 2),
            ("D2: unparseable stdin blocks with 2, never 1",
             "{not json at all", fresh_flag, 2),
            ("D2: empty stdin blocks with 2, never 1", "", fresh_flag, 2),
            # D3
            ("D3: a stale populated ledger no longer passes",
             {"tool_name": "Task", "session_id": "abc", "cwd": str(tmp / "old")}, fresh_flag, 2),
            # D4
            ("D4: a ledger of junk cells no longer passes",
             {"tool_name": "Task", "session_id": "abc", "cwd": str(tmp / "junkrun")}, fresh_flag, 2),
            # Wave-cap enforcement, audit P1-2
            ("P1-2: a ledger with 7 open units blocks over the 6-unit cap",
             {"tool_name": "Task", "session_id": "abc", "cwd": str(tmp / "overcaprun")}, fresh_flag, 2),
            ("P1-2: a ledger with 6 open units stays inside the cap and allows",
             {"tool_name": "Task", "session_id": "abc", "cwd": str(tmp / "atcaprun")}, fresh_flag, 0),
            ("P1-2: two bare-tree writers on the same repo block",
             {"tool_name": "Task", "session_id": "abc", "cwd": str(tmp / "collisionrun")}, fresh_flag, 2),
            ("P1-2: two writers on the same repo each in their own worktree allow",
             {"tool_name": "Task", "session_id": "abc", "cwd": str(tmp / "isolatedrun")}, fresh_flag, 0),
            # observation #0022 -- agent-count token
            ("0022: one 'x245' Workflow row blocks over the cap by itself",
             {"tool_name": "Task", "session_id": "abc", "cwd": str(tmp / "agentcountrun")}, fresh_flag, 2),
        ]

        # D2 fixture: ledger.md is a directory, so read_text throws.
        (tmp / "trap" / ".dispatch" / "runs" / "r1" / "ledger.md").mkdir(parents=True)
        # D4 fixture: a fresh ledger whose only row is junk.
        junk_run = tmp / "junkrun" / ".dispatch" / "runs" / "r1"
        junk_run.mkdir(parents=True)
        (junk_run / "ledger.md").write_text(junk_md.read_text(encoding="utf-8"), encoding="utf-8")

        # Wave-cap fixtures, audit P1-2.
        overcap_run = tmp / "overcaprun" / ".dispatch" / "runs" / "r1"
        overcap_run.mkdir(parents=True)
        (overcap_run / "ledger.md").write_text(over_cap.read_text(encoding="utf-8"), encoding="utf-8")

        atcap_run = tmp / "atcaprun" / ".dispatch" / "runs" / "r1"
        atcap_run.mkdir(parents=True)
        atcap_rows = header + "\n".join(_row(f"U{i}") for i in range(1, 7))
        (atcap_run / "ledger.md").write_text(atcap_rows, encoding="utf-8")

        collision_run = tmp / "collisionrun" / ".dispatch" / "runs" / "r1"
        collision_run.mkdir(parents=True)
        (collision_run / "ledger.md").write_text(yes_collision.read_text(encoding="utf-8"), encoding="utf-8")

        isolated_run = tmp / "isolatedrun" / ".dispatch" / "runs" / "r1"
        isolated_run.mkdir(parents=True)
        (isolated_run / "ledger.md").write_text(no_collision.read_text(encoding="utf-8"), encoding="utf-8")

        # observation #0022 fixture.
        agentcount_run = tmp / "agentcountrun" / ".dispatch" / "runs" / "r1"
        agentcount_run.mkdir(parents=True)
        (agentcount_run / "ledger.md").write_text(workflow_row, encoding="utf-8")

        for label, payload, flag, expected in cases:
            code = _run_guard(payload, flag, tmp)
            if code != expected:
                problems.append(f"{label}: expected exit {expected}, got {code}")
            if code not in (0, 2):
                problems.append(f"{label}: exit {code} is neither allow (0) nor block (2)")

        # Turbo as real exit codes (owner 2026-10-20). The 7-open-unit ledger above
        # (read-only rows: no repo column) is refused with no budget file (the old
        # cap still bites), allowed under a STAMPED turbo file (12 for all units; a
        # read-only launch never meets the rig gate) and refused under an unstamped one.
        overcap_payload = {"tool_name": "Task", "session_id": "abc", "cwd": str(tmp / "overcaprun")}
        turbo_dir = tmp / "turbo-budgets"
        turbo_dir.mkdir()
        turbo_e2e = (
            ("turbo e2e: no budget file, 7 open units -> blocked (old cap holds)", None, 2),
            ("turbo e2e: stamped turbo, 7 open read-only units -> allowed",
             _test_stamp({"mode": "turbo", "expires_at": fut}), 0),
            ("turbo e2e: unstamped turbo + null ceiling, 7 open units -> blocked",
             {"mode": "turbo", "parallel_ceiling": None, "expires_at": fut}, 2),
            ("turbo e2e: turbo expired, 7 open units -> blocked",
             {"mode": "turbo", "parallel_ceiling": None, "expires_at": past}, 2),
            ("turbo e2e: pace + null ceiling, 7 open units -> blocked",
             {"mode": "pace", "parallel_ceiling": None, "expires_at": fut}, 2),
        )
        for i, (label, body, expected) in enumerate(turbo_e2e):
            bf = turbo_dir / f"b{i}.json"
            if body is not None:
                bf.write_text(json.dumps(body), encoding="utf-8")
            # The brief names no unit, so the launch is heavy by doubt: a passing stub gate stands in.
            gate_ok = turbo_dir / "gate_ok.py"
            gate_ok.write_text("print('rig_gate: PASS')\n", encoding="utf-8")
            code, out, err = _run_guard_full(overcap_payload, fresh_flag, tmp, {"DISPATCH_BUDGET_FILE": str(bf),
                                                                                "DISPATCH_RIG_GATE": str(gate_ok)})
            if code != expected:
                problems.append(f"{label}: expected exit {expected}, got {code} ({(out + err).strip()[:200]!r})")
            if expected == 2 and "wave cap" not in err:
                problems.append(f"{label}: the refusal does not name the wave cap: {err.strip()[:200]!r}")

        # --- observation 0425: a launch binds to its own unit row -------------
        # The controller's ledger write failed and the launch went through on an
        # older open row (U6). The brief names its unit; that unit needs its own
        # dispatched row.
        bind_run = tmp / "bindrun" / ".dispatch" / "runs" / "r1"
        bind_run.mkdir(parents=True)
        (bind_run / "ledger.md").write_text(
            header + _row("U6") + "\n" + _row("U5", status="verified") + "\n", encoding="utf-8")

        def _launch(prompt: str, tool: str = "Agent") -> dict:
            return {"tool_name": tool, "session_id": "abc", "cwd": str(tmp / "bindrun"),
                    "tool_input": {"description": "a unit", "prompt": prompt}}

        bind_cases = (
            ("0425: a unit with no row is refused while another row is open",
             _launch("Unit U7a of run r1. First read the contract."), 2, "U7a"),
            ("0425: 'You are unit' with no row is refused", _launch("You are unit U7a of the run."), 2, "U7a"),
            ("0425: a Task launch binds the same way", _launch("Unit U7a of run r1.", "Task"), 2, "U7a"),
            ("0425: a unit whose own row is dispatched passes", _launch("Unit U6 of run r1."), 0, None),
            ("0425: the unit id matches without regard to case", _launch("unit u6 of run r1"), 0, None),
            ("0425: a unit whose own row is closed is refused", _launch("Unit U5 of run r1."), 2, "U5"),
            ("0425: a prompt that names no unit keeps the coarse check", _launch("Survey the repo."), 0, None),
        )
        for n, (label, payload, expected, needle) in enumerate(bind_cases):
            # Each case is a first launch: its own launch-history file (0425 follow-up).
            code, _out, err = _run_guard_full(payload, fresh_flag, tmp,
                                              {"CLAUDE_DISPATCH_LAUNCHES": str(tmp / f"bind-launches-{n}.json")})
            if code != expected:
                problems.append(f"{label}: expected exit {expected}, got {code} ({err.strip()[:160]})")
            elif needle and needle not in err:
                problems.append(f"{label}: the refusal does not name {needle}: {err.strip()[:160]}")

        # --- usage windows, dispatchwright 1.3.0 -----------------------------
        # Windows files in the shape usage_windows.py writes from the documented
        # statusline payload; only written_at is minted here, as the flag's ts is.
        def _windows_file(name, written_at, five=23.5, seven=41.2):
            p = tmp / name
            p.write_text(json.dumps({
                "written_at": written_at,
                "model": {"id": "claude-opus-5", "display_name": "Opus"},
                "five_hour": {"used_percentage": five, "resets_at": 1738425600},
                "seven_day": {"used_percentage": seven, "resets_at": 1738857600},
                "spend_limit": None,
            }), encoding="utf-8")
            return str(p)

        w_fresh = _windows_file("w-fresh.json", now)
        w_block = _windows_file("w-block.json", now, five=97.5)
        w_block_stale = _windows_file("w-block-stale.json", now - WINDOWS_STALE_SECONDS - 60, five=97.5)
        # Under the 95% stop band, so the 7d WARNING path is reached (K8a: at 98% the weekly stop blocks).
        w_week = _windows_file("w-week.json", now, seven=94.5)
        w_five_stop = _windows_file("w-five-stop.json", now, five=95.5)
        w_week_stop = _windows_file("w-week-stop.json", now, seven=96.0)
        w_five_92 = _windows_file("w-five-92.json", now, five=92.0)
        bud_stop90 = tmp / "budget-stop90.json"
        bud_stop90.write_text(json.dumps({"expires_at": "2099-01-01T00:00:00Z",
                                          "stop_bands": {"slow": 80, "stop": 90}}), encoding="utf-8")
        bud_stop99 = tmp / "budget-stop99.json"
        bud_stop99.write_text(json.dumps({"expires_at": "2099-01-01T00:00:00Z",
                                          "stop_bands": {"slow": 80, "stop": 99}}), encoding="utf-8")
        bud_stop_bad = tmp / "budget-stop-bad.json"
        bud_stop_bad.write_text(json.dumps({"expires_at": "2099-01-01T00:00:00Z",
                                            "stop_bands": {"stop": "high"}}), encoding="utf-8")
        cal_ok = tmp / "cal-ok.json"
        cal_ok.write_text(json.dumps({"windows": {
            "five_hour": {"tokens_per_percent": 41000, "samples": 3},
            "seven_day": {"tokens_per_percent": 50000, "samples": 2},
        }}), encoding="utf-8")
        cal_tiny = tmp / "cal-tiny.json"
        cal_tiny.write_text(json.dumps({"windows": {
            "five_hour": {"tokens_per_percent": 10, "samples": 1},
        }}), encoding="utf-8")
        cal_none = tmp / "cal-none.json"
        cal_none.write_text(json.dumps({"windows": {"five_hour": {"tokens_per_percent": None, "samples": 0}}}),
                            encoding="utf-8")

        header13 = (
            "| unit_id | task | class | model | effort | surface | repo | worktree | "
            "expected_artifacts | estimated_tokens | est_wall | window | pct_at_dispatch | "
            "pct_at_reconcile | dispatch_ts | commit_sha | commit_ts | push_ts | remote_sha | status |\n"
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|\n"
        )

        def _row13(unit_id, est="400000 (owner)", window="this 5-hour window", pct="", status="dispatched"):
            return (
                f"| {unit_id} | thing | judgment | Claude Opus 5 | high | subagent (background) | — | — | x | "
                f"{est} | 9 min | {window} | {pct} | | t | | | | | {status} |"
            )

        def _run13(name, rows, header=header13):
            d = tmp / name / ".dispatch" / "runs" / "r1"
            d.mkdir(parents=True)
            (d / "ledger.md").write_text(header + "\n".join(rows) + "\n", encoding="utf-8")
            return d / "ledger.md"

        led_plain = _run13("w-plain", [_row13("U1"), _row13("U2", est="60k (median of 4 rows)")])
        led_next = _run13("w-next", [_row13("U3", window="next 5-hour window at 11:00"),
                                     _row13("U4", window="next 5-hour window at 11:00")])
        led_mixed = _run13("w-mixed", [_row13("U3", window="next 5-hour window at 11:00"),
                                       _row13("U4", window="this 5-hour window")])
        led_record = _run13("w-record", [_row13("U1"), _row13("U2", pct="5h=1 7d=2"),
                                         _row13("U9", status="verified")])
        led_bad_cell = _run13("w-badcell", [_row13("U1", est="a lot"), _row13("U2", est="500000 (owner)")])
        resume_call = {"tool_name": "Task", "session_id": "abc",
                       "tool_input": {"description": "dispatchwright resume U3", "prompt": "resume: U3\nRead its ledger row."}}
        plain_call = {"tool_name": "Task", "session_id": "abc",
                      "tool_input": {"description": "verify findings", "prompt": "check the findings"}}

        # (label, payload, env, expected exit, must-contain in stdout+stderr, must-not-contain)
        window_cases = [
            ("1.3.0: no windows file says nothing and allows",
             {**plain_call, "cwd": str(tmp / "w-plain")}, {}, 0, (), ("WARNING", "5-hour usage window")),
            ("1.3.0: a stale windows file at 97.5% neither blocks nor warns",
             {**plain_call, "cwd": str(tmp / "w-plain")}, {"CLAUDE_USAGE_WINDOWS": w_block_stale}, 0, (),
             ("WARNING", "5-hour usage window")),
            ("1.3.0: a fresh windows file at 97.5% blocks and names the reset time",
             {**plain_call, "cwd": str(tmp / "w-plain")}, {"CLAUDE_USAGE_WINDOWS": w_block}, 2,
             ("97.5% used", "resets at"), ()),
            ("1.3.0: 97.5%, every open row deferred to next, and an explicit resume allows",
             {**resume_call, "cwd": str(tmp / "w-next")}, {"CLAUDE_USAGE_WINDOWS": w_block}, 0, (),
             ("5-hour usage window",)),
            ("1.3.0: 97.5% with next rows but no resume word still blocks",
             {**plain_call, "cwd": str(tmp / "w-next")}, {"CLAUDE_USAGE_WINDOWS": w_block}, 2,
             ("97.5% used",), ()),
            ("1.3.0: 97.5% on a resume where one open row is not deferred still blocks",
             {**resume_call, "cwd": str(tmp / "w-mixed")}, {"CLAUDE_USAGE_WINDOWS": w_block}, 2,
             ("97.5% used",), ()),
            ("1.3.0: ample allowance allows with no warning",
             {**plain_call, "cwd": str(tmp / "w-plain")},
             {"CLAUDE_USAGE_WINDOWS": w_fresh, "CLAUDE_USAGE_CALIBRATION": str(cal_ok)}, 0, (), ("WARNING",)),
            ("1.3.0: a tiny 5h calibration warns with the numbers and still allows",
             {**plain_call, "cwd": str(tmp / "w-plain")},
             {"CLAUDE_USAGE_WINDOWS": w_fresh, "CLAUDE_USAGE_CALIBRATION": str(cal_tiny)}, 0,
             ("WARNING", "additionalContext", "5h 23.5% used", "460,000 tokens"), ()),
            ("1.3.0: a nearly spent 7d window warns on the 7d calibration",
             {**plain_call, "cwd": str(tmp / "w-plain")},
             {"CLAUDE_USAGE_WINDOWS": w_week, "CLAUDE_USAGE_CALIBRATION": str(cal_ok)}, 0,
             ("WARNING", "7d 94.5% used"), ("5h 23.5% used",)),
            ("1.3.0: no calibration means no comparison, no warning",
             {**plain_call, "cwd": str(tmp / "w-plain")},
             {"CLAUDE_USAGE_WINDOWS": w_fresh, "CLAUDE_USAGE_CALIBRATION": str(cal_none)}, 0, (), ("WARNING",)),
            ("1.3.0: an unreadable estimated_tokens cell counts as 0 and is named in the warning",
             {**plain_call, "cwd": str(tmp / "w-badcell")},
             {"CLAUDE_USAGE_WINDOWS": w_week, "CLAUDE_USAGE_CALIBRATION": str(cal_ok)}, 0,
             ("WARNING", "counted as 0: U1"), ()),
            ("1.3.0: a pre-1.3.0 ledger without the new columns is read exactly as before",
             {**plain_call, "cwd": str(tmp / "fresh")}, {"CLAUDE_USAGE_WINDOWS": w_fresh,
                                                          "CLAUDE_USAGE_CALIBRATION": str(cal_ok)}, 0, (), ("WARNING",)),
            ("1.3.0: a pre-1.3.0 ledger still blocks at 97.5%",
             {**plain_call, "cwd": str(tmp / "fresh")}, {"CLAUDE_USAGE_WINDOWS": w_block}, 2, ("97.5% used",), ()),
            # K8a (audit K7-2-22): the stop band is the documented 95% default on BOTH
            # windows, and dispatchwright's budget file `stop_bands.stop` replaces it.
            ("K8a: the 5-hour window at 95.5% blocks at the default 95% stop band",
             {**plain_call, "cwd": str(tmp / "w-plain")}, {"CLAUDE_USAGE_WINDOWS": w_five_stop}, 2,
             ("95.5% used", ">= 95%"), ()),
            ("K8a: the 7-day window at 96% blocks at the default 95% stop band",
             {**plain_call, "cwd": str(tmp / "w-plain")}, {"CLAUDE_USAGE_WINDOWS": w_week_stop}, 2,
             ("7-day usage window is 96% used",), ()),
            ("K8a: 92% passes the default stop band",
             {**plain_call, "cwd": str(tmp / "w-plain")}, {"CLAUDE_USAGE_WINDOWS": w_five_92}, 0, (),
             ("usage window is",)),
            ("K8a: a budget file stop band of 90 blocks at 92%",
             {**plain_call, "cwd": str(tmp / "w-plain")},
             {"CLAUDE_USAGE_WINDOWS": w_five_92, "DISPATCH_BUDGET_FILE": str(bud_stop90)}, 2,
             ("92% used", ">= 90%", "budget file"), ()),
            ("K8a: a budget file stop band of 99 cannot relax the 95% line and says it clamped",
             {**plain_call, "cwd": str(tmp / "w-plain")},
             {"CLAUDE_USAGE_WINDOWS": w_block, "DISPATCH_BUDGET_FILE": str(bud_stop99)}, 2,
             ("97.5% used", ">= 95%", "clamped"), ()),
            ("K8a: a malformed budget stop band keeps the 95% default",
             {**plain_call, "cwd": str(tmp / "w-plain")},
             {"CLAUDE_USAGE_WINDOWS": w_five_stop, "DISPATCH_BUDGET_FILE": str(bud_stop_bad)}, 2,
             (">= 95%",), ()),
            ("K8a: a weekly stop on a resume of rows deferred to next still allows",
             {**resume_call, "cwd": str(tmp / "w-next")}, {"CLAUDE_USAGE_WINDOWS": w_week_stop}, 0, (),
             ("usage window is",)),
        ]
        for label, payload, extra, expected, wants, must_nots in window_cases:
            code, out, err = _run_guard_full(payload, fresh_flag, tmp, extra)
            combined = out + err
            if code != expected:
                problems.append(f"{label}: expected exit {expected}, got {code} ({combined.strip()[:200]!r})")
            if code not in (0, 2):
                problems.append(f"{label}: exit {code} is neither allow (0) nor block (2)")
            for want in wants:
                if want not in combined:
                    problems.append(f"{label}: output lacks {want!r}: {combined.strip()[:300]!r}")
            for must_not in must_nots:
                if must_not in combined:
                    problems.append(f"{label}: output wrongly carries {must_not!r}")

        # The other side of the 99 clamp: with a raised top in the throttle file the same reading passes.
        local_stop = tmp / STOP_MAX_FILE.name
        local_stop.write_text('{"stop_max": 100}', encoding="utf-8")
        code, out, err = _run_guard_full({**plain_call, "cwd": str(tmp / "w-plain")}, fresh_flag, tmp,
                                         {"CLAUDE_USAGE_WINDOWS": w_block, "DISPATCH_BUDGET_FILE": str(bud_stop99)})
        local_stop.unlink()
        if code != 0:
            problems.append(f"0965: a throttle file with stop_max 100 did not lift the 99 band: {(out + err)[:200]!r}")

        # The dispatch half of the calibration point: an allowed dispatch fills
        # every open row's EMPTY pct_at_dispatch cell, leaves a filled one and a
        # closed row alone, and changes no other byte.
        before = led_record.read_text(encoding="utf-8")
        code, out, err = _run_guard_full({**plain_call, "cwd": str(tmp / "w-record")}, fresh_flag, tmp,
                                         {"CLAUDE_USAGE_WINDOWS": w_fresh})
        after = led_record.read_text(encoding="utf-8")
        if code != 0:
            problems.append(f"1.3.0: the pct_at_dispatch write case exited {code}")
        rows_after = after.splitlines()
        u1 = next((r for r in rows_after if r.startswith("| U1 ")), "")
        u2 = next((r for r in rows_after if r.startswith("| U2 ")), "")
        u9 = next((r for r in rows_after if r.startswith("| U9 ")), "")
        if "| 5h=23.5 7d=41.2 |" not in u1:
            problems.append(f"1.3.0: an empty pct_at_dispatch cell on an open row was not filled: {u1!r}")
        if "| 5h=1 7d=2 |" not in u2:
            problems.append(f"1.3.0: a filled pct_at_dispatch cell was overwritten: {u2!r}")
        if "5h=23.5" in u9:
            problems.append(f"1.3.0: a closed row's pct_at_dispatch cell was filled: {u9!r}")
        if before.replace("|  | | t |", "| 5h=23.5 7d=41.2 | | t |", 1) != after:
            problems.append("1.3.0: the pct_at_dispatch write changed bytes outside the one target cell")
        # A second run is idempotent.
        _run_guard_full({**plain_call, "cwd": str(tmp / "w-record")}, fresh_flag, tmp, {"CLAUDE_USAGE_WINDOWS": w_fresh})
        if led_record.read_text(encoding="utf-8") != after:
            problems.append("1.3.0: a second allowed dispatch rewrote pct_at_dispatch cells")
        # Fixture mode: the ledger and the windows file come from argv, the
        # windows file is taken as current, and the ledger is never written.
        fixture_led = tmp / "fixture-ledger.md"
        fixture_led.write_text(header13 + _row13("U1") + "\n", encoding="utf-8")
        (tmp / "session").write_text("abc", encoding="utf-8")
        fx_before = fixture_led.read_bytes()
        code, out, err = _run_guard_full(
            {**plain_call, "cwd": str(tmp / "bare")}, fresh_flag, tmp, {},
            ["--ledger", str(fixture_led), "--windows-file", w_block_stale],
        )
        if code != 2 or "97.5% used" not in (out + err):
            problems.append(f"1.3.0: fixture mode did not read the argv windows file as current (exit {code})")
        code, out, err = _run_guard_full(
            {**plain_call, "cwd": str(tmp / "bare")}, fresh_flag, tmp, {},
            ["--ledger", str(fixture_led), "--windows-file", w_fresh, "--calibration-file", str(cal_ok)],
        )
        if code != 0 or fixture_led.read_bytes() != fx_before:
            problems.append("1.3.0: fixture mode wrote the ledger or blocked an allowed dispatch")

        # parse_tokens and the resume detector, pinned.
        for cell, want in (("400000", 400000), ("60,000", 60000), ("60k (median of 4 rows)", 60000),
                           ("1.2M (owner)", 1200000), ("~86k", 86000), ("a lot", None), ("", None)):
            if parse_tokens(cell) != want:
                problems.append(f"1.3.0: parse_tokens({cell!r}) should be {want!r}, got {parse_tokens(cell)!r}")
        if not is_resume_call(resume_call) or is_resume_call(plain_call):
            problems.append("1.3.0: is_resume_call does not separate a resume from a plain call")
        if any(is_resume_call({"tool_input": {"prompt": p}}) for p in ("check the handoffwright handoff", "update the resumewriter notes")):
            problems.append("1.3.0: is_resume_call matched a skill name or a compound word as a resume")
        if is_resume_call({"tool_input": {"prompt": "resume U3 from its ledger row"}}):
            problems.append("A6b-12: is_resume_call read the word resume inside a sentence as a resume")

    # --- 1.4.0: lookup order, pointer file, status lint (observation 0172) ---
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        sub = root / "a" / "b"
        sub.mkdir(parents=True)
        (root / ".git").mkdir()
        run = root / ".dispatch" / "runs" / "r1"
        run.mkdir(parents=True)
        led = run / "ledger.md"
        led.write_text("| unit_id | model | effort | surface | status |\n|---|---|---|---|---|\n"
                       "| U1 | Claude Opus 5.5 | medium | subagent (background) | done (read-only) |\n"
                       "| U2 | Claude Opus 5.5 | medium | subagent (background) | done |\n", encoding="utf-8")
        if led not in ledger_candidates(str(sub)):
            problems.append("1.4.0: the parent walk did not find the repo-root run dir from a subfolder")
        if status_lint(led) != ["U1"]:
            problems.append(f"1.4.0: status_lint should flag only U1, got {status_lint(led)}")
        other = root / "elsewhere.md"
        other.write_text(led.read_text(encoding="utf-8"), encoding="utf-8")
        (sub / ".dispatch").mkdir()
        (sub / POINTER_FILE).write_text(str(other) + "\n", encoding="utf-8")
        if ledger_candidates(str(sub)) != [other]:
            problems.append("1.4.0: a .dispatch/ledger-path pointer did not win over the parent walk")
    with tempfile.TemporaryDirectory() as td:
        if search_dirs(td)[:1] != [Path(td)]:
            problems.append("1.4.0: search_dirs must start at the cwd")

    hk_cases = _selftest_records_and_v2(problems)
    try:
        b4_cases = _selftest_b4_and_history(problems)
    except Exception as e:  # a missing helper is a failure by name, not a crash
        problems.append(f"B4 and launch-history cases could not run: {type(e).__name__}: {e}")
        b4_cases = 0
    try:
        rt_cases = _selftest_rig_turbo(problems)
    except Exception as e:  # a missing helper is a failure by name, not a crash
        problems.append(f"rig-aware turbo cases could not run: {type(e).__name__}: {e}")
        rt_cases = 0
    try:
        gr_cases = _selftest_grant(problems)
    except Exception as e:  # a missing helper is a failure by name, not a crash
        problems.append(f"designation-grant cases could not run: {type(e).__name__}: {e}")
        gr_cases = 0
    try:
        ev_cases = _selftest_events(problems)
    except Exception as e:  # a missing helper is a failure by name, not a crash
        problems.append(f"refusal-record cases could not run: {type(e).__name__}: {e}")
        ev_cases = 0

    if problems:
        for p in problems:
            print(f"DISPATCH_LEDGER_GUARD SELFTEST FAIL: {p}")
        return 2
    print(
        "dispatch_ledger_guard selftest: OK (flag states incl. uncorrelated, "
        "ledger currency, cell validators, agent-count token parsing, and 18 real "
        "exit-code cases covering all four 2026-08-18 defects, the 2026-08-20 "
        "wave-cap enforcement, and the 2026-09-11 observation #0022 fix; plus 15 turbo cap cases and 5 "
        "turbo exit-code cases with the old cap as positive control (2026-10-20 stamped turbo); plus "
        f"{rt_cases} rig-aware turbo cases (writers 6, all units 12, the rig gate, the turbo estimate, "
        "`checking` open, the top tier; owner 2026-10-20; and RV-SKILLS-WF: the gate inside the hook's "
        "budget, the fixer and join kinds, the writer cap on writers only, the turbo lower number, the "
        "top tier outside dispatch mode; and RV-SKILLS2-WF: the same with real unit ids and the "
        "binding rule); plus "
        f"{len(window_cases)} usage-window cases (2026-09-17, dispatchwright 1.3.0): "
        "silent on an absent or stale file, the stop-band block (95% default or the budget file, both windows) with its resume exemption, "
        "the calibration warning with its numbers, a pre-1.3.0 ledger unchanged, "
        "the pct_at_dispatch cell write, and argv fixture mode; plus the 1.4.0 lookup-order, "
        f"pointer-file and status-lint cases; plus {hk_cases} records-header and ledger-v2 "
        f"row-validation cases; plus {len(bind_cases)} unit-row binding cases, observation 0425; plus "
        f"{b4_cases} B4 row-reading and launch-history cases; plus {gr_cases} designation-grant cases; "
        f"plus {ev_cases} refusal-record cases)"
    )
    return 0


def _selftest_events(problems: list) -> int:
    """The refusal record (W4 Fix 2): one gatewarden event line per refusal, with the rule id and no
    prompt text; a log that cannot be written keeps the verdict; the malformed-row message lists the
    status words. Real exit codes. Appends to `problems`; returns the case count."""
    cases = 0
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        events = tmp / "ev" / "events.jsonl"
        call = {"tool_name": "Agent", "session_id": "evs", "cwd": str(tmp),
                "tool_input": {"description": "u", "prompt": "You are unit E1 secret-words.",
                               "subagent_type": "fable-high"}}
        # E1: an outside-dispatch top-tier refusal writes one line naming its rule, no prompt text.
        code, _, err = _run_guard_full(call, None, tmp, {"GATEWARDEN_EVENTS": str(events)})
        raw = events.read_text(encoding="utf-8") if events.exists() else ""
        lines = [json.loads(x) for x in raw.splitlines() if x.strip()]
        if code != 2 or len(lines) != 1 or lines[0].get("rule") != "dispatch_ledger_guard.top-tier-outside":
            problems.append(f"E1: a refusal should write one top-tier-outside line, got {code} {lines!r}")
        if "secret-words" in raw:
            problems.append("E1: the event line carries the launch's prompt text")
        cases += 1
        # E2: an event log under a regular file cannot be written; the verdict stays a block.
        blocker = tmp / "a-file"
        blocker.write_text("x", encoding="utf-8")
        code, _, err = _run_guard_full(call, None, tmp, {"GATEWARDEN_EVENTS": str(blocker / "x" / "e.jsonl")})
        if code != 2 or "top tier" not in err or "itself failed" in err:
            problems.append(f"E2: a log failure changed the verdict: exit {code}, {err.strip()[:200]!r}")
        cases += 1
        # E3: the malformed-row message lists every status word.
        run = tmp / "proj" / ".dispatch" / "runs" / "r1"
        run.mkdir(parents=True)
        (run / "ledger.md").write_text(
            "ledger: v2\n\n| unit_id | class | model | effort | surface | estimated_tokens | status |\n"
            "|---|---|---|---|---|---|---|\n"
            "| E3 | vibes | Claude Opus 5.5 | medium | subagent (background) | 4000 | dispatched |\n",
            encoding="utf-8")
        plain = {"tool_name": "Agent", "session_id": "evs", "cwd": str(tmp / "proj"),
                 "tool_input": {"description": "u", "prompt": "check", "subagent_type": "opus-medium"}}
        code, _, err = _run_guard_full(plain, {"session_id": "evs", "ts": time.time()}, tmp,
                                       {"GATEWARDEN_EVENTS": str(events)})
        missing = [w for w in V2_VALUED["status"] if w not in err]
        if code != 2 or "malformed" not in err or missing:
            problems.append(f"E3: the malformed-row message lacks status words {missing} (exit {code})")
        cases += 1
    return cases


def _selftest_grant(problems: list) -> int:
    """The designation grant (dispatchwright 1.2.11): a hand-written grant file beside a temp budget
    file opens one `fable-*` launch per slot, in dispatch mode, for the same session, while the prompt
    file is unchanged, for a row that says `designated: <id>`; nothing else changes. Real exit codes.
    Appends to `problems`; returns the case count."""
    cases = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal cases
        cases += 1
        if not cond:
            problems.append(msg)

    head = ("| unit_id | task | class | model | effort | surface | repo | worktree | est. tokens | lane | "
            "notes | status |\n|---|---|---|---|---|---|---|---|---|---|---|---|\n")

    def row(uid, notes="designated: P4"):
        return (f"| {uid} | t | judgment | Claude Fable 5 | high | subagent (background) | — | — | 120k | "
                f"| {notes} | dispatched |")

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        bdir = tmp / "bdir"
        bdir.mkdir()
        budget_file = bdir / "budget-decision.json"
        prompt = tmp / "P4-redteam.md"
        prompt.write_text("| id | task | agent |\n|---|---|---|\n| S8 | review | `fable-high` |\n",
                          encoding="utf-8")
        sha = hashlib.sha256(prompt.read_bytes()).hexdigest()
        n = [0]
        # One run folder for every launch, named in the grant (review RB finding 3: the ledger in use
        # must be the granted run's); a fresh launch history per launch keeps the relaunch check out.
        proj = tmp / "proj"
        run = proj / ".dispatch" / "runs" / "r1"
        run.mkdir(parents=True)

        def grant(session="abc", expires_in=3600.0, slots=None, run_folder=None):
            g = {"session": session, "run_folder": str(run_folder or run), "prompt_id": "P4",
                 "prompt_file": str(prompt),
                 "sha256": sha, "expires": time.time() + expires_in,
                 "slots": slots if slots is not None else [{"agent": "fable-high", "unit": "S8", "used": False}]}
            (bdir / GRANT_FILE_NAME).write_text(json.dumps({"grants": {os.path.normcase(str(prompt)): g}}),
                                                encoding="utf-8")

        def launch(unit, notes="designated: P4", agent="fable-high", flag=True):
            n[0] += 1
            (run / "ledger.md").write_text(head + row(unit, notes) + "\n", encoding="utf-8")
            payload = {"tool_name": "Agent", "session_id": "abc", "cwd": str(proj),
                       "tool_input": {"description": "u", "prompt": f"You are unit {unit} of the run.",
                                      "subagent_type": agent}}
            return _run_guard_full(payload, {"session_id": "abc", "ts": time.time()} if flag else None,
                                   tmp, {"DISPATCH_BUDGET_FILE": str(budget_file),
                                         "CLAUDE_DISPATCH_LAUNCHES": str(tmp / f"grant-launches-{n[0]}.json")})

        grant()
        code, _, err = launch("S8")
        check(code == 0, f"G1: a live grant slot refused its designated unit ({code}: {err[:200]!r})")
        code, _, err = launch("S8")
        check(code == 2, f"G2: a used grant slot opened a second launch ({code})")
        grant()
        prompt.write_text(prompt.read_text(encoding="utf-8") + "\n| B9 | more | `fable-high` |\n",
                          encoding="utf-8")
        code, _, err = launch("S8")
        check(code == 2, f"G3: a changed prompt file still opened the slot ({code})")
        prompt.write_text("| id | task | agent |\n|---|---|---|\n| S8 | review | `fable-high` |\n",
                          encoding="utf-8")
        grant(session="other")
        code, _, err = launch("S8")
        check(code == 2, f"G4: another session's grant opened the slot ({code})")
        grant(expires_in=-60)
        code, _, err = launch("S8")
        check(code == 2, f"G5: an expired grant opened the slot ({code})")
        grant()
        code, _, err = launch("S8", agent="fable-medium")
        check(code == 2, f"G6: a wrong agent type used the slot ({code})")
        code, _, err = launch("S8", notes="n")
        check(code == 2 and "Fable review on" in err,
              f"G7: a row without `designated:` opened the slot, or the refusal named one way ({code})")
        code, _, err = launch("S8", flag=False)
        check(code == 2, f"G8: outside dispatch mode a grant opened the top tier ({code})")
        grant(run_folder=tmp / "other" / ".dispatch" / "runs" / "r1")
        code, _, err = launch("S8")
        check(code == 2 and "another run" in err, f"G9: a grant for another run's folder opened the slot ({code})")
    return cases


def _test_stamp(body: dict) -> dict:
    """A budget file stamped the way dispatch_budget_write.py stamps it, computed here on its own
    (a second implementation, so a drift between the writer and the guard fails a case)."""
    d = dict(body)
    d["writer"] = "dispatch_budget_write"
    d.pop("content_sha256", None)
    d["content_sha256"] = hashlib.sha256(
        json.dumps(d, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    return d


def _selftest_rig_turbo(problems: list) -> int:
    """The rig-aware turbo (owner 2026-10-20, observation 0470): writers 6 in every mode, all units
    12 in turbo and never None, the rig gate on heavy launches, a numeric estimate on a turbo row,
    `checking` open, and the top tier closed to `fable-*` without the user's word. Real exit codes
    against temp ledgers, budget files and stub gates. Appends to `problems`; returns the case count."""
    cases = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal cases
        cases += 1
        if not cond:
            problems.append(msg)

    from datetime import datetime, timedelta, timezone
    fut = (datetime.now(timezone.utc) + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    past = (datetime.now(timezone.utc) - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    head = ("| unit_id | task | class | model | effort | surface | repo | worktree | est. tokens | lane | "
            "notes | status |\n|---|---|---|---|---|---|---|---|---|---|---|---|\n")

    def row(uid, status="dispatched", repo="evolution", est="120k", lane="", notes="n"):
        wt = f"wt-{uid}" if repo != "—" else "—"
        return f"| {uid} | t | judgment | Claude Opus 5 | high | subagent (background) | {repo} | {wt} | {est} | {lane} | {notes} | {status} |"

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        flag = {"session_id": "abc", "ts": time.time()}
        n = [0]

        def run_dir(rows):
            n[0] += 1
            d = tmp / f"run{n[0]}"
            (d / ".dispatch" / "runs" / "r1").mkdir(parents=True)
            (d / ".dispatch" / "runs" / "r1" / "ledger.md").write_text(head + "\n".join(rows) + "\n", encoding="utf-8")
            return d

        def budget(body, stamp=True):
            n[0] += 1
            p = tmp / f"budget{n[0]}.json"
            p.write_text(json.dumps(_test_stamp(body) if stamp else body), encoding="utf-8")
            return str(p)

        gate_pass = tmp / "gate_pass.py"
        gate_pass.write_text("print('rig_gate: PASS')\n", encoding="utf-8")
        gate_refuse = tmp / "gate_refuse.py"
        gate_refuse.write_text("import sys\nprint('REFUSED busy engines 9 over 8')\nsys.exit(1)\n", encoding="utf-8")
        no_gate = str(tmp / "no-such-gate.py")
        turbo = {"mode": "turbo", "expires_at": fut}

        def launch(d, unit, budget_file=None, gate=gate_pass, tool_input=None):
            payload = {"tool_name": "Agent", "session_id": "abc", "cwd": str(d),
                       "tool_input": dict({"description": "u", "prompt": f"You are unit {unit} of the run."},
                                          **(tool_input or {}))}
            env = {"DISPATCH_BUDGET_FILE": budget_file or str(tmp / "no-budget.json"),
                   "DISPATCH_RIG_GATE": str(gate)}
            return _run_guard_full(payload, flag, tmp, env)

        # T1: concurrent_cap() in turbo is 12 for all units and never None; writers stay 6.
        saved = os.environ.get("DISPATCH_BUDGET_FILE")
        try:
            for label, path, want in (
                    ("a stamped rig-aware turbo file", budget(turbo), 12),
                    ("a stamped turbo file with a null ceiling", budget(dict(turbo, parallel_ceiling=None)), 12),
                    ("a stamped turbo file with ceiling 8 (no lower number: F16)", budget(dict(turbo, parallel_ceiling=8)), 6),
                    ("an UNstamped turbo file with a null ceiling", budget(dict(turbo, parallel_ceiling=None), False), 6),
                    ("a stamped turbo file edited by hand", None, 6),
                    ("an expired stamped turbo file", budget(dict(turbo, expires_at=past)), 6)):
                if path is None:
                    edited = _test_stamp(turbo)
                    edited["parallel_ceiling"] = 12
                    path = str(tmp / "edited.json")
                    Path(path).write_text(json.dumps(edited), encoding="utf-8")
                os.environ["DISPATCH_BUDGET_FILE"] = path
                got = concurrent_cap()
                check(got == want, f"T1: concurrent_cap() for {label} gave {got!r}, want {want}")
            wc = globals().get("writer_cap")
            check(callable(wc) and wc() == 6, "T1: writer_cap() is missing or not 6 under a turbo file")
        finally:
            if saved is None:
                os.environ.pop("DISPATCH_BUDGET_FILE", None)
            else:
                os.environ["DISPATCH_BUDGET_FILE"] = saved

        writers7 = [row(f"W{i}") for i in range(1, 8)]
        code, _, err = launch(run_dir(writers7), "W7", budget(turbo))
        check(code == 2 and "writer" in err, f"T2: 7 open writers under turbo were not refused by the writer cap ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir(writers7), "W7", budget(dict(turbo, parallel_ceiling=None), False))
        check(code == 2, f"T2: 7 open writers under an unstamped no-cap turbo file were allowed ({code})")
        mixed = [row(f"W{i}") for i in range(1, 7)] + [row(f"R{i}", repo="—") for i in range(1, 6)]
        code, out, err = launch(run_dir(mixed), "R5", budget(turbo))
        check(code == 0, f"T3: 6 writers + 5 read-only under turbo refused a read-only launch ({code}: {err[:200]!r})")
        light13 = [row(f"R{i}", repo="—") for i in range(1, 14)]
        code, _, err = launch(run_dir(light13), "R13", budget(turbo))
        check(code == 2 and "12" in err, f"T4: 13 open units under turbo were not refused at 12 ({code}: {err[:200]!r})")
        light7 = [row(f"R{i}", repo="—") for i in range(1, 8)]
        code, _, err = launch(run_dir(light7), "R7", None)
        check(code == 2, f"T4 control: 7 open units outside turbo were allowed ({code})")

        # T5: the rig gate on a heavy launch in turbo; a light launch never consults it.
        one = [row("W1")]
        code, _, err = launch(run_dir(one), "W1", budget(turbo), gate_refuse)
        check(code == 2 and "busy engines 9 over 8" in err, f"T5: a refusing rig gate let a heavy turbo launch go ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir(one), "W1", budget(turbo), gate_pass)
        check(code == 0, f"T5 control: a passing rig gate refused a heavy turbo launch ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir(one), "W1", budget(turbo), no_gate)
        check(code == 2 and "rig gate" in err, f"T5: a missing rig gate let a heavy turbo launch go ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir([row("W1", lane="light")]), "W1", budget(turbo), gate_refuse)
        check(code == 0, f"T5: a row marked lane light consulted the rig gate ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir([row("R1", repo="—")]), "R1", budget(turbo), gate_refuse)
        check(code == 0, f"T5: a read-only launch consulted the rig gate ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir(one), "W1", None, gate_refuse)
        check(code == 0, f"T5: the rig gate ran outside turbo ({code}: {err[:200]!r})")

        # T6: a turbo row with no numeric estimate is refused (a base sha is not one).
        code, _, err = launch(run_dir([row("W1", est="b4a2447")]), "W1", budget(turbo))
        check(code == 2 and "est" in err.lower(), f"T6: a turbo row whose estimate is a sha was allowed ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir([row("W1", est="4ffc3ff")]), "W1", budget(turbo))
        check(code == 2, f"T6: a turbo row whose estimate is a digit-led sha was allowed ({code})")
        code, _, _ = launch(run_dir([row("W1", est="b4a2447")]), "W1", None)
        check(code == 0, f"T6 control: the estimate rule ran outside turbo ({code})")

        # T7: `checking` and `committed` count as open.
        six_checking = [row(f"W{i}", status="checking") for i in range(1, 7)] + [row("W7")]
        code, _, err = launch(run_dir(six_checking), "W7", None)
        check(code == 2, f"T7: six `checking` writers plus one did not reach the cap ({code}: {err[:200]!r})")
        six_committed = [row(f"W{i}", status="committed") for i in range(1, 7)] + [row("W7")]
        code, _, _ = launch(run_dir(six_committed), "W7", None)
        check(code == 2, f"T7: six `committed` writers plus one did not reach the cap ({code})")
        six_landed = [row(f"W{i}", status="landed locally") for i in range(1, 7)] + [row("W7")]
        code, _, err = launch(run_dir(six_landed), "W7", None)
        check(code == 0, f"T7 control: closed rows counted as open ({code}: {err[:200]!r})")

        # T8: a fable-* subagent type needs top_tier_open (with the user's word) and `owner-called`.
        fable = {"subagent_type": "fable-high"}
        code, _, err = launch(run_dir([row("F1", notes="owner-called")]), "F1", None, tool_input=fable)
        check(code == 2 and "top tier" in err, f"T8: a fable-high launch with no open top tier was allowed ({code}: {err[:200]!r})")
        top = {"mode": "pace", "expires_at": fut, "top_tier_open": True, "top_tier_owner_word": "run the review"}
        # S8-02 (changed 2026-12-18): a top_tier_open stamped with the plain hash only, no hooks-key
        # signature, no longer opens the top tier; the signed path is tested in test_dispatch_closing.
        code, _, err = launch(run_dir([row("F1", notes="owner-called")]), "F1", budget(top), tool_input=fable)
        check(code == 2 and "top tier" in err, f"T8: a hash-only top_tier_open let an owner-called fable row go ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir([row("F1", notes="escalation")]), "F1", budget(top), tool_input=fable)
        check(code == 2 and "owner-called" in err, f"T8: a fable row without owner-called was allowed ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir([row("F1", notes="owner-called")]), "F1", budget(top, False), tool_input=fable)
        check(code == 2, f"T8: an unstamped top_tier_open let a fable launch go ({code})")
        code, _, err = launch(run_dir([row("F1", notes="owner-called")]), "F1", None,
                              tool_input={"subagent_type": "opus-high"})
        check(code == 0, f"T8 control: an opus-high launch met the top-tier rule ({code}: {err[:200]!r})")

        # T9 (RV-SKILLS-WF F1): the gate answers inside the hook's budget. A killed hook does not
        # block, so a gate slower than RIG_GATE_TIMEOUT is refused by the guard, well before the
        # registered hook timeout, and never waited out.
        check(RIG_GATE_TIMEOUT <= 6, f"T9: RIG_GATE_TIMEOUT is {RIG_GATE_TIMEOUT} s, over the 6 s gate budget")
        check(globals().get("GUARD_BUDGET_S", 99) < globals().get("HOOK_TIMEOUT_REQUIRED_S", 0),
              "T9: the guard's own budget does not sit under the required hook registration timeout")
        gate_slow = tmp / "gate_slow.py"
        gate_slow.write_text("import time\ntime.sleep(8)\nprint('rig_gate: PASS')\n", encoding="utf-8")
        t0 = time.monotonic()
        code, _, err = launch(run_dir(one), "W1", budget(turbo), gate_slow)
        wall = time.monotonic() - t0
        check(code == 2 and "did not answer" in err, f"T9: a gate slower than the budget let a heavy launch go ({code}: {err[:200]!r})")
        check(wall < 8.5, f"T9: the guard waited {wall:.1f} s on a slow gate; a 10 s hook timeout kills it first")

        # T10 (F6): a red land's own fixer passes the gate's red bound; the guard says so to the gate.
        gate_fixer = tmp / "gate_fixer.py"
        gate_fixer.write_text("import sys\nok = '--fixer-of' in sys.argv and 'LAND31' in sys.argv\n"
                              "print('rig_gate: PASS' if ok else 'REFUSED land verdict RED: only its fixer')\n"
                              "sys.exit(0 if ok else 1)\n", encoding="utf-8")
        code, _, err = launch(run_dir([row("FX1", notes="fixer-of: LAND31")]), "FX1", budget(turbo), gate_fixer)
        check(code == 0, f"T10: the red land's own fixer row was refused at the gate ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir([row("W1")]), "W1", budget(turbo), gate_fixer)
        check(code == 2, f"T10 control: a heavy row that is no fixer passed a red land ({code})")

        # T11 (F7): at the WIP limit a join passes; the guard hands the row's kind to the gate.
        gate_kind = tmp / "gate_kind.py"
        gate_kind.write_text("import sys\na = sys.argv\nok = '--kind' in a and a[a.index('--kind') + 1] in ('join', 'land')\n"
                             "print('rig_gate: PASS' if ok else 'REFUSED unlanded branches 6 at the limit 6')\n"
                             "sys.exit(0 if ok else 1)\n", encoding="utf-8")
        code, _, err = launch(run_dir([row("J1", notes="kind: join")]), "J1", budget(turbo), gate_kind)
        check(code == 0, f"T11: a join row was refused at the WIP limit ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir([row("L1", notes="kind: land")]), "L1", budget(turbo), gate_kind)
        check(code == 0, f"T11: a land row was refused at the WIP limit ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir([row("B1")]), "B1", budget(turbo), gate_kind)
        check(code == 2, f"T11 control: a build passed the WIP limit ({code})")

        # T12 (F9): the writer cap bounds writer launches only. Seven writer rows open (W7 marked
        # dispatched and refused) do not refuse a read-only launch beside them.
        seven_plus_r = [row(f"W{i}") for i in range(1, 8)] + [row("R1", repo="—")]
        code, _, err = launch(run_dir(seven_plus_r), "R1", budget(turbo))
        check(code == 0, f"T12: a read-only launch was refused by the writer cap ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir(seven_plus_r), "R1", None)
        check(code == 2, f"T12 control: 8 open units outside turbo passed the 6-unit cap ({code})")
        code, _, err = launch(run_dir(seven_plus_r), "W7", budget(turbo))
        check(code == 2 and "writer" in err, f"T12 control: the seventh writer passed the writer cap ({code})")

        # T13 (F16): in stamped turbo the user's lower number holds as written (1..6); a stamped
        # turbo number above 6 is no lower number and reads as 6.
        saved = os.environ.get("DISPATCH_BUDGET_FILE")
        try:
            for ceiling, want in ((3, 3), (1, 1), (6, 6), (8, 6), (0, 1)):
                os.environ["DISPATCH_BUDGET_FILE"] = budget(dict(turbo, parallel_ceiling=ceiling))
                got = concurrent_cap()
                check(got == want, f"T13: a stamped turbo ceiling {ceiling} gave a cap of {got}, want {want}")
        finally:
            if saved is None:
                os.environ.pop("DISPATCH_BUDGET_FILE", None)
            else:
                os.environ["DISPATCH_BUDGET_FILE"] = saved
        four = [row(f"W{i}") for i in range(1, 5)]
        code, _, err = launch(run_dir(four), "W4", budget(dict(turbo, parallel_ceiling=3)))
        check(code == 2, f"T13: a turbo answer of 3 let a fourth unit launch ({code}: {err[:200]!r})")

        # T14 (F17): the top-tier refusal holds outside dispatch mode too (no live flag): only the
        # stamped top_tier_open is needed there, since no ledger row exists to say owner-called.
        def bare(tool_input, budget_file=None):
            payload = {"tool_name": "Agent", "session_id": "abc", "cwd": str(tmp),
                       "tool_input": dict({"description": "u", "prompt": "review it"}, **tool_input)}
            env = {"DISPATCH_BUDGET_FILE": budget_file or str(tmp / "no-budget.json"),
                   "DISPATCH_RIG_GATE": str(gate_pass)}
            return _run_guard_full(payload, None, tmp, env)
        code, _, err = bare({"subagent_type": "fable-high"})
        check(code == 2 and "top tier" in err, f"T14: a fable launch outside dispatch mode was allowed ({code}: {err[:200]!r})")
        code, _, err = bare({"model": "fable"})
        check(code == 2, f"T14: a fable model outside dispatch mode was allowed ({code})")
        # S8-02 (changed 2026-12-18): a hash-only top_tier_open is refused; the signed path is in
        # test_dispatch_closing.
        code, _, err = bare({"subagent_type": "fable-high"}, budget(top))
        check(code == 2 and "top tier" in err, f"T14: a hash-only top_tier_open let a fable launch go outside dispatch ({code}: {err[:200]!r})")
        code, _, err = bare({"subagent_type": "opus-high"})
        check(code == 0, f"T14 control: an opus launch outside dispatch mode was refused ({code}: {err[:200]!r})")

        # T15 (F11): --budget-file and --rig-gate on argv replace the live files (a controls fixture),
        # whatever the environment names.
        payload = {"tool_name": "Agent", "session_id": "abc", "cwd": str(run_dir(one)),
                   "tool_input": {"description": "u", "prompt": "You are unit W1 of the run."}}
        env_live = {"DISPATCH_BUDGET_FILE": budget(turbo), "DISPATCH_RIG_GATE": str(gate_pass)}
        code, _, err = _run_guard_full(payload, flag, tmp, env_live,
                                       argv=["--budget-file", budget(turbo), "--rig-gate", str(gate_refuse)])
        check(code == 2 and "busy engines 9 over 8" in err, f"T15: --rig-gate on argv was not the gate run ({code}: {err[:200]!r})")
        code, _, err = _run_guard_full(dict(payload, cwd=str(run_dir(one))), flag, tmp,
                                       dict(env_live, DISPATCH_RIG_GATE=str(gate_refuse)),
                                       argv=["--budget-file", str(tmp / "absent-budget.json")])
        check(code == 0, f"T15: an absent --budget-file fixture still read the environment's turbo file ({code}: {err[:200]!r})")

        # T16-T19 (RV-SKILLS2-WF F1): T10-T12 again with this run's real unit ids, which carry more
        # than three letters, a hyphen or no digit at all. Each binds to its own row, so its kind,
        # fixer-of and read-only cells reach the gate and the writer cap.
        def said(text):
            return {"prompt": text}
        code, _, err = launch(run_dir([row("HUT-F", notes="fixer-of: LAND31")]), "HUT-F", budget(turbo), gate_fixer)
        check(code == 0, f"T16: fixer HUT-F (fixer-of: LAND31) was refused at a red land ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir([row("FIX-L9R", notes="fixer-of: LAND31")]), "FIX-L9R", budget(turbo), gate_fixer,
                              tool_input=said("You are unit FIX-L9R (ledger row FIX-L9R). Fix the red land."))
        check(code == 0, f"T16: fixer FIX-L9R named as `(ledger row FIX-L9R)` was refused at a red land ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir([row("FIX-SW")]), "FIX-SW", budget(turbo), gate_fixer)
        check(code == 2, f"T16 control: FIX-SW with no fixer-of passed a red land ({code})")

        code, _, err = launch(run_dir([row("LAND31", notes="kind: land")]), "LAND31", budget(turbo), gate_kind)
        check(code == 0, f"T17: land LAND31 (kind: land) was refused at the WIP limit ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir([row("JOIN-31", notes="kind: join")]), "JOIN-31", budget(turbo), gate_kind)
        check(code == 0, f"T17: join JOIN-31 (kind: join) was refused at the WIP limit ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir([row("OFFCTL-GATE")]), "OFFCTL-GATE", budget(turbo), gate_kind)
        check(code == 2, f"T17 control: build OFFCTL-GATE passed the WIP limit ({code})")

        real7 = [row(u) for u in ("LAND31-F", "LAND31-F2", "LAND31-F3", "FIX-ISO", "FIX-SW", "HUD-FIX", "MERGE-F9")]
        seven_real_plus_r = real7 + [row("RV-SKILLS-WF", repo="—")]
        code, _, err = launch(run_dir(seven_real_plus_r), "RV-SKILLS-WF", budget(turbo))
        check(code == 0, f"T18: read-only RV-SKILLS-WF was refused beside 7 open writers ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir(seven_real_plus_r), "MERGE-F9", budget(turbo))
        check(code == 2 and "writer" in err, f"T18 control: the seventh writer MERGE-F9 passed the writer cap ({code})")

        # T19: the binding rule. An anchored token is looked up as a literal unit_id (never a prefix);
        # an id-shaped token with no row is refused as before (0425); a lowercase English word after
        # "you are unit" with no row names no unit.
        code, _, err = launch(run_dir([row("SKILLS-FIX2", repo="—"), row("W1", status="pushed")]), "SKILLS-FIX2", None,
                              tool_input=said("Work the brief (ledger row SKILLS-FIX2)."))
        check(code == 0, f"T19: `(ledger row SKILLS-FIX2)` did not bind its dispatched row ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir([row("SKILLS-FIX2", status="pushed"), row("W1")]), "SKILLS-FIX2", None,
                              tool_input=said("Work the brief (ledger row SKILLS-FIX2)."))
        check(code == 2 and "SKILLS-FIX2" in err, f"T19: `(ledger row SKILLS-FIX2)` on a closed row passed on W1's open row ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir([row("W1")]), "HUT-F", None, tool_input=said("You are unit HUT-F."))
        check(code == 2 and "HUT-F" in err, f"T19: HUT-F with no row was let through on another open row ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir([row("LAND31-F")]), "LAND31", None, tool_input=said("You are unit LAND31."))
        check(code == 2 and "LAND31" in err, f"T19: LAND31 bound the LAND31-F row as a prefix ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir([row("W1")]), "-", None, tool_input=said("You are unit testing the parser."))
        check(code == 0, f"T19 control: an English word after 'you are unit' was read as a unit id ({code}: {err[:200]!r})")

        # T20 (observations 0463, 0529, 0532, 0536): the binding reads the explicit row id first,
        # a hyphenated tail, the `id` column and `dispatched unit`; a duplicated id is refused.
        fix1 = [row(f"FIX1-U2.{i}") for i in (1, 2)]
        code, _, err = launch(run_dir(fix1), "-", None,
                              tool_input=said("Ledger row FIX1-U2.1 (wave 2). You are unit U2.1."))
        check(code == 0, f"T20: `Ledger row FIX1-U2.1` lost to the prose `unit U2.1` ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir(fix1), "-", None, tool_input=said("You are unit U2.2."))
        check(code == 0, f"T20: U2.2 did not bind its one FIX1-U2.2 row by tail ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir(fix1 + [row("FIX2-U2.2")]), "-", None, tool_input=said("You are unit U2.2."))
        check(code == 2 and "FIX1-U2.2" in err and "FIX2-U2.2" in err,
              f"T20: an ambiguous tail U2.2 bound a row or named no near match ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir([row("W1")]), "-", None, tool_input=said("You are dispatched unit PLAYLOG."))
        check(code == 2 and "PLAYLOG" in err, f"T20: `dispatched unit PLAYLOG` with no row passed on W1 ({code}: {err[:200]!r})")
        d = run_dir([row("K6-F2"), row("W1")])
        led = d / ".dispatch" / "runs" / "r1" / "ledger.md"
        led.write_text(led.read_text(encoding="utf-8").replace("| unit_id |", "| id |", 1), encoding="utf-8")
        code, _, err = launch(d, "K6-F2", None)
        check(code == 0, f"T20: an `id` column was not read as unit_id ({code}: {err[:200]!r})")
        code, _, err = launch(run_dir([row("PLAYTEST-SHEET", status="pushed"), row("W1"), row("PLAYTEST-SHEET")]),
                              "PLAYTEST-SHEET", None)
        check(code == 2 and "2 rows" in err and "R2" in err,
              f"T20: a unit id in two rows was launched ({code}: {err[:200]!r})")
    return cases


def _selftest_b4_and_history(problems: list) -> int:
    """Hook backlog B4 (observations 0387, 0416, 0437) and the 0425 follow-up (launch history).
    Appends to `problems`; returns the number of cases run."""
    cases = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal cases
        cases += 1
        if not cond:
            problems.append(msg)

    head15 = ("| unit_id | task | model | effort | surface | repo | worktree | files_allowed | report | "
              "expected_artifacts | estimated_tokens | dispatch_ts | commit_sha | notes | status |\n"
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|\n")

    def r15(uid, repo="—", wt="—", files="none (read-only)", report="handback", status="dispatched",
            extra=False, ts="2026-10-16 20:00Z"):
        cells = [uid, "t", "Claude Opus 5", "medium", "subagent (background)", repo, wt, files, report,
                 "waves/x.md", "40k", ts, "", "n"] + ([""] if extra else []) + [status]
        return "| " + " | ".join(cells) + " |"

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)

        def ledger(name, rows):
            p = tmp / name
            p.write_text(head15 + "\n".join(rows) + "\n", encoding="utf-8")
            return p

        # 0387: three read-only research rows (repo `none (read-only)`) and one worktree unit.
        p = ledger("l0387.md", [r15("R1", repo="none (read-only)"), r15("R2", repo="none (read-only)"),
                                r15("R3", repo="none (read-only)"),
                                r15("GW1", repo="estate", wt="wt-gw1", files="estate/**", report="waves/GW1.md")])
        check(repo_collision(p) is None, "B4/0387: read-only rows (repo `none (read-only)`) read as writers")
        # 0416: two read-only rows with the same report cell; no `repo` column at all.
        q = tmp / "l0416.md"
        q.write_text("| unit_id | task | model | effort | surface | files_allowed | report | status |\n"
                     "|---|---|---|---|---|---|---|---|\n"
                     "| A1 | t | Claude Opus 5 | medium | subagent | none (read-only) | handback | dispatched |\n"
                     "| A2 | t | Claude Opus 5 | medium | subagent | none (read-only) | handback | dispatched |\n",
                     encoding="utf-8")
        check(repo_collision(q) is None, "B4/0416: the report column was read as the repo a unit writes")
        p = ledger("l0416b.md", [r15("A1", repo="claude-skills"), r15("A2", repo="claude-skills")])
        check(repo_collision(p) is None, "B4/0416: rows with files_allowed none counted as two writers")
        # 0437: 16-cell rows under a 15-column header are not open, and each is reported.
        p = ledger("l0437.md", [r15(f"U{i}", repo="estate", files="estate/**", extra=True) for i in range(1, 14)])
        check(open_unit_count(p) == 0, f"B4/0437: misaligned rows read as open ({open_unit_count(p)})")
        widths = row_width_problems(p)
        check(len(widths) == 13 and "U1" in widths[0] and "16" in widths[0] and "15" in widths[0],
              f"B4/0437: row width findings missing or without id and counts: {widths[:2]}")
        check(any("row width" in n for n in ledger_warnings(p)), "B4/0437: no `row width` warning")
        # Open means dispatched or committed only.
        p = ledger("lopen.md", [r15("O1", status=""), r15("O2", status="running"), r15("O3", status="TBD"),
                                r15("O4"), r15("O5", status="committed")])
        check(open_unit_count(p) == 2, f"B4: open should mean dispatched or committed only ({open_unit_count(p)})")
        # A real two-writer conflict still refuses.
        p = ledger("ltwo.md", [r15("W1", repo="workshop", files="src/**"), r15("W2", repo="workshop", files="docs/**")])
        check(repo_collision(p) == "workshop", "B4: a real two-writer conflict on one repo was missed")
        check(collision_units(p) == ["W1", "W2"], f"B4: the conflicting units are not named ({collision_units(p)})")

        # Guard level: a conflict refuses the conflicting unit by name, not the whole wave; and the launch
        # history (0425 follow-up).
        run = tmp / "proj" / ".dispatch" / "runs" / "r9"
        run.mkdir(parents=True)
        led = run / "ledger.md"
        led.write_text(head15 + "\n".join([
            r15("W1", repo="workshop", files="src/**"), r15("W2", repo="workshop", files="docs/**"),
            r15("G3", repo="workshop", wt="wt-g3", files="src/**"), r15("R4")]) + "\n", encoding="utf-8")
        flag = {"session_id": "abc", "ts": time.time()}

        def launch(prompt, hist):
            payload = {"tool_name": "Agent", "session_id": "abc", "cwd": str(tmp / "proj"),
                       "tool_input": {"description": "u", "prompt": prompt}}
            return _run_guard_full(payload, flag, tmp, {"CLAUDE_DISPATCH_LAUNCHES": str(tmp / hist)})

        code, _o, err = launch("Unit G3 of run r9.", "h1.json")
        check(code == 0, f"B4: a unit in its own worktree was refused for another pair's conflict: {err[:200]}")
        code, _o, err = launch("Unit W1 of run r9.", "h2.json")
        check(code == 2 and "W1" in err and "W2" in err, f"B4: the conflicting unit was not refused by name: {code} {err[:200]}")
        code, _o, err = launch("Survey the repo.", "h3.json")
        check(code == 2 and "W1" in err and "W2" in err, f"B4: a launch naming no unit did not name the pair: {code} {err[:200]}")

        led.write_text(head15 + r15("H1", repo="estate", wt="wt-h1", files="estate/**") + "\n", encoding="utf-8")
        code, _o, err = launch("Unit H1 of run r9.", "hist.json")
        check(code == 0, f"0425b: the first launch of H1 was refused: {err[:200]}")
        code, _o, err = launch("Unit H1 of run r9.", "hist.json")
        check(code == 2 and "H1" in err and "launched" in err,
              f"0425b: a second launch on the same unchanged row passed: {code} {err[:200]}")
        led.write_text(head15 + r15("H1", repo="estate", wt="wt-h1", files="estate/**", ts="2026-10-16 21:00Z")
                       + "\n", encoding="utf-8")
        code, _o, err = launch("Unit H1 of run r9.", "hist.json")
        check(code == 0, f"0425b: a relaunch after the row was re-written was refused: {err[:200]}")
    return cases


def _selftest_records_and_v2(problems: list) -> int:
    """The `records: public (off git)` header (owner Q13, observation 0203) and
    the ledger v2 row validation (observation 0271). Appends to `problems` and
    returns the number of cases run."""
    cases = 0

    def check(cond: bool, msg: str) -> None:
        nonlocal cases
        cases += 1
        if not cond:
            problems.append(msg)

    def _git(cwd: Path, *args: str) -> bool:
        try:
            return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, timeout=20).returncode == 0
        except Exception:
            return False

    v2_head = (
        "| unit_id | task | class | model | effort | surface | estimated_tokens | actual | harness_tokens "
        "| ci_green | bar_met | round_reason | dispatch_ts | commit_ts | push_ts | done_ts | status |\n"
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|\n"
    )

    def _v2row(uid="U1", cls="mechanical", est="4000 (owner)", actual="5200 / 11 / 3", harness="5200",
               ci="yes", bar="—", rr="—", dts="2026-10-01 14:02Z", cts="", pts="", done="2026-10-01 14:30Z",
               status="done"):
        return (f"| {uid} | thing | {cls} | Claude Opus 5.5 | medium | subagent (background) | {est} | {actual} "
                f"| {harness} | {ci} | {bar} | {rr} | {dts} | {cts} | {pts} | {done} | {status} |")

    def _ledger(dirpath: Path, header_lines: str, rows: list, pre_table: str = "") -> Path:
        run = dirpath / ".dispatch" / "runs" / "r1"
        run.mkdir(parents=True, exist_ok=True)
        p = run / "ledger.md"
        p.write_text("# Ledger\n\n" + header_lines + "\n" + pre_table + v2_head + "\n".join(rows) + "\n",
                     encoding="utf-8")
        return p

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        # --- records header detection ---
        for i, line in enumerate(("records: public (off git)", "`records: public (off git)`",
                                  "- **records:** public (off git)", "Records: Public (off git)")):
            p = _ledger(tmp / f"pub{i}", line, [_v2row()])
            check(ledger_records_public(p), f"HK: the header line {line!r} was not read as public")
        for i, line in enumerate(("records: private (committed)", "", "the records: public (off git) rule is "
                                  "for other repos | not this one")):
            p = _ledger(tmp / f"priv{i}", line, [_v2row()])
            check(not ledger_records_public(p), f"HK: {line!r} was read as a public-records header")
        # A table cell saying it is not a header.
        p = _ledger(tmp / "cell", "", [_v2row(uid="U1")], pre_table="| note | records: public (off git) |\n|---|---|\n\n")
        check(not ledger_records_public(p), "HK: a table cell was read as the records header")

        # --- the git-ignore warning, in a real repo ---
        repo = tmp / "repo"
        repo.mkdir()
        if _git(repo, "init", "-q"):
            (repo / ".gitignore").write_text(".dispatch/\n", encoding="utf-8")
            pub = _ledger(repo, "records: public (off git)\nledger: v2", [_v2row()])
            check(ledger_is_ignored(pub), "HK: the test repo does not ignore .dispatch/ (setup)")
            notes = " ".join(ledger_warnings(pub))
            check("git ignores" not in notes,
                  f"HK: a public-records ledger that git ignores still warned: {notes[:200]!r}")
            pub.write_text(pub.read_text(encoding="utf-8").replace("records: public (off git)",
                                                                   "records: private (committed)"),
                           encoding="utf-8")
            notes = " ".join(ledger_warnings(pub))
            check("git ignores" in notes, "HK: a private-records ledger that git ignores lost its warning")
            pub.write_text(pub.read_text(encoding="utf-8").replace("records: private (committed)", ""),
                           encoding="utf-8")
            notes = " ".join(ledger_warnings(pub))
            check("git ignores" in notes, "HK: a ledger with no records header that git ignores lost its warning")
            # A public-records ledger that git would commit: the reverse warning.
            (repo / ".gitignore").write_text("", encoding="utf-8")
            pub.write_text("records: public (off git)\n" + pub.read_text(encoding="utf-8"), encoding="utf-8")
            notes = " ".join(ledger_warnings(pub))
            check("would commit" in notes,
                  f"HK: a public-records ledger git does not ignore did not warn: {notes[:200]!r}")
            # The remote route: CLAUDE_DISPATCH_PUBLIC_REMOTES names the origin.
            (repo / ".gitignore").write_text(".dispatch/\n", encoding="utf-8")
            pub.write_text(pub.read_text(encoding="utf-8").replace("records: public (off git)", ""),
                           encoding="utf-8")
            _git(repo, "remote", "add", "origin", "https://example.invalid/acme/open-repo.git")
            old = os.environ.get("CLAUDE_DISPATCH_PUBLIC_REMOTES")
            try:
                os.environ["CLAUDE_DISPATCH_PUBLIC_REMOTES"] = "other/thing" + os.pathsep + "acme/open-repo"
                check(ledger_records_public(pub), "HK: a remote named in CLAUDE_DISPATCH_PUBLIC_REMOTES was not public")
                check("git ignores" not in " ".join(ledger_warnings(pub)),
                      "HK: an ignored ledger in a listed public remote still warned")
                os.environ["CLAUDE_DISPATCH_PUBLIC_REMOTES"] = "other/thing"
                check(not ledger_records_public(pub), "HK: an unlisted remote was read as public")
            finally:
                if old is None:
                    os.environ.pop("CLAUDE_DISPATCH_PUBLIC_REMOTES", None)
                else:
                    os.environ["CLAUDE_DISPATCH_PUBLIC_REMOTES"] = old
        else:
            problems.append("HK: git init failed; the ignore-warning cases could not run")

        # --- ledger version detection ---
        for i, line in enumerate(("ledger: v2", "`ledger: v2`", "- **ledger:** v2", "Ledger schema: v2")):
            p = _ledger(tmp / f"ver{i}", line, [_v2row()])
            check(ledger_version(p) == 2, f"HK: {line!r} was not read as a v2 header")
        for i, line in enumerate(("", "ledger v2 close fields are described elsewhere", "ledger: v1")):
            p = _ledger(tmp / f"v1-{i}", line, [_v2row()])
            check(ledger_version(p) == 1, f"HK: {line!r} was read as a v2 header")

        # --- v2 row validation, unit level ---
        good = _ledger(tmp / "good", "ledger: v2", [
            _v2row(),
            _v2row(uid="U2", cls="judgment", actual="", harness="", ci="—", done="", status="dispatched"),
            _v2row(uid="U3", cls="structured", ci="n/a", bar="advisory", rr="brief-defect", status="landed locally",
                   cts="2026-10-01 14:10Z", actual="9000 / 20 / 6 (self-reported, unverified)"),
            _v2row(uid="U4", status="verified", bar="yes", rr="finding", pts="2026-10-01 14:20Z"),
        ], pre_table="| unit | class | est | actual | ratio |\n|---|---|---|---|---|\n| U9 | free text | x | y | z |\n\n")
        check(v2_row_problems(good) == [], f"HK: a well-formed v2 ledger reported {v2_row_problems(good)}")
        # The end-to-end copy carries no header-block table: the v1 parsers read
        # the FIRST pipe table as the row header (a known, separate limit).
        _ledger(tmp / "good2", "ledger: v2", [_v2row(), _v2row(uid="U2", actual="", harness="", done="",
                                                               status="dispatched")])
        bad_rows = {
            "class": _v2row(cls="mechanical-ish"),
            "status": _v2row(status="done (no change)"),
            "estimated_tokens": _v2row(est="about 60k"),
            "actual": _v2row(actual="unknown"),
            "harness_tokens": _v2row(harness="~90k"),
            "dispatch_ts": _v2row(dts="~14:02"),
            "done_ts": _v2row(done="2026-10-01"),
            "ci_green": _v2row(ci="green"),
            "bar_met": _v2row(bar="maybe"),
            "round_reason": _v2row(rr="because"),
            "harness_tokens missing": _v2row(harness=""),
            "done_ts missing": _v2row(done="—"),
            "cells": "| U1 | thing | mechanical | Claude Opus 5.5 | medium |",
        }
        for i, (what, row) in enumerate(bad_rows.items()):
            p = _ledger(tmp / f"bad{i}", "ledger: v2", [row])
            got = v2_row_problems(p)
            check(bool(got) and all(g.startswith("U1") for g in got),
                  f"HK: a v2 row with a bad {what} was not reported malformed: {got}")
            key = what.split()[0]
            check(any(key in g for g in got), f"HK: the {what} problem does not name {key!r}: {got}")
        # A v2 ledger missing the close columns: a closed row cannot carry them.
        p = tmp / "nocols" / "ledger.md"
        p.parent.mkdir(parents=True)
        p.write_text("ledger: v2\n\n| unit_id | class | model | effort | surface | estimated_tokens | status |\n"
                     "|---|---|---|---|---|---|---|\n"
                     "| U1 | mechanical | Claude Opus 5.5 | medium | subagent (background) | 4000 | done |\n",
                     encoding="utf-8")
        got = v2_row_problems(p)
        check(any("harness_tokens" in g for g in got) and any("done_ts" in g for g in got),
              f"HK: a closed v2 row with no close columns was not malformed: {got}")
        # v1: the same bad rows are never validated.
        p = _ledger(tmp / "v1bad", "", [_v2row(cls="free text", status="done (no change)", harness="")])
        check(v2_row_problems(p) == [], "HK: a v1 ledger was validated as v2")
        # A CSV v2 ledger with a `# ledger: v2` comment header.
        p = tmp / "csv" / "ledger.csv"
        p.parent.mkdir(parents=True)
        p.write_text("# ledger: v2\nunit_id,class,model,effort,surface,estimated_tokens,harness_tokens,done_ts,status\n"
                     "U1,mechanical,Claude Opus 5.5,medium,subagent (background),4000,5200,2026-10-01 14:30Z,done\n"
                     "U2,vibes,Claude Opus 5.5,medium,subagent (background),4000,,,dispatched\n", encoding="utf-8")
        check(ledger_version(p) == 2, "HK: a CSV `# ledger: v2` comment was not read as v2")
        got = v2_row_problems(p)
        check(len(got) == 1 and got[0].startswith("U2") and "class" in got[0],
              f"HK: the CSV v2 check should flag only U2's class, got {got}")

        # --- end to end, exit codes ---
        flag = {"session_id": "abc", "ts": time.time()}
        call = {"tool_name": "Task", "session_id": "abc",
                "tool_input": {"description": "verify findings", "prompt": "check the findings"}}
        e2e = [
            ("HK: a well-formed v2 ledger allows", "good2", 0, (), ("malformed",)),
            ("HK: a malformed v2 row blocks and names the row", "bad0", 2, ("malformed", "U1", "class"), ()),
            ("HK: a v1 ledger with free text in valued cells is never blocked", "v1bad", 0, (), ("malformed",)),
        ]
        for label, sub, expected, wants, must_nots in e2e:
            code, out, err = _run_guard_full({**call, "cwd": str(tmp / sub)}, flag, tmp)
            combined = out + err
            check(code == expected, f"{label}: expected exit {expected}, got {code} ({combined.strip()[:300]!r})")
            for want in wants:
                check(want in combined, f"{label}: output lacks {want!r}: {combined.strip()[:300]!r}")
            for must_not in must_nots:
                check(must_not not in combined, f"{label}: output wrongly carries {must_not!r}")

        # --- observation 0361: header blocks (tables) above the rows ---
        meters = "| meter | reading | read at |\n|---|---|---|\n| 7d | 41% | 2026-10-01 14:00Z |\n\n"
        rulings = "| ruling | date |\n|---|---|\n| one writer per repo | 2026-10-01 |\n\n"
        mp = _ledger(tmp / "meters", "", [_v2row(uid="M1", status="dispatched")], pre_table=meters + rulings)
        check(ledger_has_populated_row(mp), "0361: a meters table above the rows hid the populated row")
        check(open_unit_count(mp) == 1,
              f"0361: open_unit_count read the wrong table (got {open_unit_count(mp)}, want 1)")
        picked = row_table(mp.read_text(encoding="utf-8"))
        check(picked is not None and "unit_id" in picked[1][0], "0361: row_table did not pick the unit-row table")
        check("line" in row_table_note(mp) and "unit_id" in row_table_note(mp),
              f"0361: the note does not name the table read: {row_table_note(mp)!r}")
        tbd = _ledger(tmp / "meterstbd", "", [_v2row(uid="T1").replace("Claude Opus 5.5", "TBD")], pre_table=meters)
        check(not ledger_has_populated_row(tbd), "0361: a TBD model cell read as tiered under a meters table")
        only = tmp / "onlymeters" / ".dispatch" / "runs" / "r1"
        only.mkdir(parents=True, exist_ok=True)
        (only / "ledger.md").write_text("# Ledger\n\n" + meters, encoding="utf-8")
        note = row_table_note(only / "ledger.md")
        check("None of its 1 pipe table" in note, f"0361: a rowless ledger's note is wrong: {note!r}")
        e2e = [
            ("0361: a schema ledger with a meters table first allows", "meters", 0, (), ("carries no row",)),
            ("0361: refusal names the table it read", "meterstbd", 2, ("carries no row", "It read the table at line"), ()),
            ("0361: refusal says no table has the row header", "onlymeters", 2, ("None of its 1 pipe table",), ()),
        ]
        for label, sub, expected, wants, must_nots in e2e:
            code, out, err = _run_guard_full({**call, "cwd": str(tmp / sub)}, flag, tmp)
            combined = out + err
            check(code == expected, f"{label}: expected exit {expected}, got {code} ({combined.strip()[:300]!r})")
            for want in wants:
                check(want in combined, f"{label}: output lacks {want!r}: {combined.strip()[:300]!r}")
            for must_not in must_nots:
                check(must_not not in combined, f"{label}: output wrongly carries {must_not!r}")
    return cases


def ledger_is_ignored(path: Path) -> bool:
    """True when git would ignore the ledger (dispatchwright 1.4.0, observation
    0191): an ignored ledger is committed by nothing but `git add -f`, so the
    three-point durability rule silently records nothing. Any failure -- no git,
    not a repo -- reads as not ignored; this is a warning, never a block."""
    timeout = _sub_timeout(2.0)
    if timeout is None:
        return False
    try:
        r = subprocess.run(["git", "check-ignore", "-q", str(path.name)], cwd=str(path.parent),
                           capture_output=True, timeout=timeout,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.returncode == 0
    except Exception:
        return False


def status_lint(path: Path) -> list:
    """Unit ids whose status cell starts with `done` but is not exactly `done`
    (observation 0172): `done (read-only)` or `done, absorbed` reads as open to
    a strict parser and as closed to a human. The reason goes in another cell."""
    bad = []
    try:
        text = path.read_text(encoding="utf-8")
        for row in _table_rows(text, path.suffix.lower(), ("unit_id", "status")):
            s = _norm(row.get("status", ""))
            if s.startswith("done") and s != "done":
                bad.append(row.get("unit_id") or "?")
    except Exception:
        pass
    return bad


# ---------------------------------------------------------------------------
# Ledger header lines (references/ledger-schema.md): `records: public (off git)`
# (owner Q13, observation 0203) and `ledger: v2` (observation 0271). A header
# line is any line outside a pipe table; backticks and bold markers are
# ignored, as are a leading list bullet and a leading `#` (a CSV ledger carries
# its header lines as `#` comments).
# ---------------------------------------------------------------------------
RECORDS_PUBLIC_RE = re.compile(r"^(?:#+\s*)?(?:[-+]\s+)?records\s*:\s*public\s*\(\s*off\s+git\s*\)", re.I)
LEDGER_V2_RE = re.compile(r"^(?:#+\s*)?(?:[-+]\s+)?ledger(?:\s+schema)?\s*:\s*v2\b", re.I)
PARALLEL_RE = re.compile(r"^(?:#+\s*)?(?:[-+]\s+)?parallel\s*:\s*([0-9]{1,3})$", re.I)
PARALLEL_LINE_RE = re.compile(r"^(?:#+\s*)?(?:[-+]\s+)?parallel\s*:", re.I)


def _header_lines(path: Path) -> list:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return []
    out = []
    csv_form = path.suffix.lower() == ".csv"
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("|") or (csv_form and not s.startswith("#")):
            continue
        out.append(s.replace("`", "").replace("*", "").strip())
    return out


def ledger_parallel(path: Path) -> int | None:
    """N of the ledger's own `parallel: N` header line, the smallest when there are several, else
    None. A run that wants fewer lanes says so here, since the budget file belongs to every session
    (observation 0890). Below 1, or not a whole number: no line."""
    found = [int(m.group(1)) for m in map(PARALLEL_RE.match, _header_lines(path)) if m]
    return min((n for n in found if n >= 1), default=None)


def unread_parallel_lines(path: Path) -> list:
    """The header lines that start with `parallel:` and set no limit: `parallel: 3 lanes`."""
    return [s for s in _header_lines(path) if PARALLEL_LINE_RE.match(s)
            and not ((m := PARALLEL_RE.match(s)) and int(m.group(1)) >= 1)]


def _git_out(cwd: Path, *args: str) -> tuple:
    """(returncode, stdout) of a git call; (-1, "") on any failure or with no time left in the
    hook's budget (these calls only feed warnings)."""
    timeout = _sub_timeout(2.0)
    if timeout is None:
        return -1, ""
    try:
        r = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, timeout=timeout,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.returncode, (r.stdout or "").strip()
    except Exception:
        return -1, ""


def ledger_records_public(path: Path) -> bool:
    """True when the run's records are meant to stay off git: the ledger header
    says `records: public (off git)`, or the ledger's repo has an origin URL
    containing one of the entries in CLAUDE_DISPATCH_PUBLIC_REMOTES
    (os.pathsep-separated, case-insensitive substrings) -- the controller's way
    to mark a repo public once instead of in every ledger."""
    if any(RECORDS_PUBLIC_RE.search(ln) for ln in _header_lines(path)):
        return True
    marks = [m.strip().lower() for m in os.environ.get("CLAUDE_DISPATCH_PUBLIC_REMOTES", "").split(os.pathsep)
             if m.strip()]
    if not marks:
        return False
    code, url = _git_out(path.parent, "config", "--get", "remote.origin.url")
    return code == 0 and any(m in url.lower() for m in marks)


def ledger_in_work_tree(path: Path) -> bool:
    code, out = _git_out(path.parent, "rev-parse", "--is-inside-work-tree")
    return code == 0 and out == "true"


def ledger_version(path: Path) -> int:
    """2 when a header line says `ledger: v2`, else 1. A ledger without that
    line is validated as v1 -- the checks it always had -- and is never blocked
    by the v2 row validation."""
    return 2 if any(LEDGER_V2_RE.search(ln) for ln in _header_lines(path)) else 1


# Row validation (ledger v2), references/ledger-schema.md.
V2_VALUED = {
    "class": {"mechanical", "structured", "judgment"},
    "status": {"planned", "dispatched", "committed", "checking", "landed locally", "pushed", "verified", "done",
               "unverified", "stalled", "failed", "resumed"},
    "ci_green": {"yes", "no", "n/a"},
    "bar_met": {"yes", "no", "advisory"},
    "round_reason": {"finding", "gate", "ci", "owner", "brief-defect"},
}
V2_REQUIRED_VALUED = {"class", "status"}
V2_NUMBER_LED = ("estimated_tokens", "actual", "harness_tokens")
V2_REQUIRED_NUMBER = {"estimated_tokens"}
V2_TIMESTAMPS = ("dispatch_ts", "commit_ts", "push_ts", "done_ts")
V2_CLOSED = {"done", "verified", "landed locally", "pushed", "unverified", "failed"}
V2_EMPTY = {"", "-", "—", "–"}
TIMESTAMP_RE = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}Z$")


def _col_name(cell: str) -> str:
    m = re.match(r"[a-z0-9_/]+", cell.replace("`", "").replace("*", "").strip().lower())
    return m.group(0) if m else ""


def _row_tables(path: Path) -> list:
    """Every (header, rows) table whose header has a `unit_id` column -- the
    row tables, not the header blocks (plan status, rulings, actuals) above
    them. Rows are raw cell lists."""
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix.lower() == ".csv":
        body = "\n".join(ln for ln in text.splitlines() if not ln.strip().startswith("#"))
        parsed = [r for r in csv.reader(io.StringIO(body)) if r]
        if not parsed:
            return []
        header = [_col_name(h) for h in parsed[0]]
        return [(header, [[c.strip() for c in r] for r in parsed[1:]])] if "unit_id" in header else []
    tables, cur = [], []
    for ln in text.splitlines() + [""]:
        if ln.strip().startswith("|"):
            cur.append(_pipe_cells(ln))
        elif cur:
            tables.append(cur)
            cur = []
    out = []
    for t in tables:
        header = [_col_name(c) for c in t[0]]
        if "unit_id" not in header:
            continue
        rows = [r for r in t[1:] if not all(set(c) <= {"-", ":"} for c in r)]
        out.append((header, rows))
    return out


def v2_row_problems(path: Path) -> list:
    """One line per failed check, each led by the row's unit id, for a v2
    ledger; [] for a v1 ledger. The checks are the "Row validation (ledger v2)"
    list: a valued cell holds exactly one listed value; actual, harness_tokens
    and estimated_tokens lead with a number; every timestamp matches
    `YYYY-MM-DD HH:MMZ`; a closed row has harness_tokens and done_ts."""
    if ledger_version(path) != 2:
        return []
    problems = []
    for header, rows in _row_tables(path):
        for n, raw in enumerate(rows, 1):
            uid = raw[header.index("unit_id")] if len(raw) > header.index("unit_id") else ""
            uid = uid.replace("`", "").strip() or f"row {n}"
            if len(raw) != len(header):
                problems.append(f"{uid}: {len(raw)} cells, the header has {len(header)}")
                continue
            row = {h: c.replace("`", "").strip() for h, c in zip(header, raw) if h}
            for col, allowed in V2_VALUED.items():
                if col not in row:
                    continue
                v = row[col]
                if v in V2_EMPTY:
                    if col in V2_REQUIRED_VALUED:
                        problems.append(f"{uid}: {col} is empty")
                elif v.lower() not in allowed:
                    problems.append(f"{uid}: {col} {v!r} is not one of {', '.join(sorted(allowed))}")
            for col in V2_NUMBER_LED:
                if col not in row:
                    continue
                v = row[col]
                if v in V2_EMPTY:
                    if col in V2_REQUIRED_NUMBER:
                        problems.append(f"{uid}: {col} is empty")
                elif not v[:1].isdigit():
                    problems.append(f"{uid}: {col} {v!r} does not lead with a number")
            for col in V2_TIMESTAMPS:
                v = row.get(col, "")
                if v not in V2_EMPTY and not TIMESTAMP_RE.match(v):
                    problems.append(f"{uid}: {col} {v!r} is not `YYYY-MM-DD HH:MMZ` from one clock call")
            if row.get("status", "").lower() in V2_CLOSED:
                for col in ("harness_tokens", "done_ts"):
                    if row.get(col, "") in V2_EMPTY:
                        problems.append(f"{uid}: closed row has no {col}")
    return v2_missing_columns(path) + problems


# Observation 0642: a hand-written v2 ledger with no `status` column took five launches to pass,
# one rule per refusal. A missing required column is named with the header to copy.
V2_HEADER_LINE = ("| unit_id | task | class | model | effort | surface | repo | worktree/branch | "
                  "files_allowed | call_cap | expected_artifacts | estimated_tokens | actual | harness_tokens | "
                  "rework | dispatch_ts | done_ts | commit_sha | remote_sha | status |")


def v2_missing_columns(path: Path) -> list:
    """One line per row table of a v2 ledger that lacks a required column, with the v2 header line."""
    if ledger_version(path) != 2:
        return []
    out = []
    for header, _rows_ in _row_tables(path):
        missing = sorted((V2_REQUIRED_VALUED | V2_REQUIRED_NUMBER) - set(header))
        if missing:
            out.append(f"the row table has no {', '.join(missing)} column (the v2 header is: {V2_HEADER_LINE})")
    return out


def untiered_cells(path: Path, limit: int = 3) -> list:
    """Observation 0675: for a refusal, the rows whose model, effort or surface cell fails, and why."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return []
    out = []
    for r in _table_rows(text, path.suffix.lower(), ("model", "effort", "surface")):
        bad = []
        for name, check in CELL_CHECKS.items():
            if name not in r:
                bad.append(f"no {name} column")
            elif not check(r[name]):
                why = {"model": "needs a version or a second word, e.g. `Opus 5.5`",
                       "effort": "is not an effort word (low, medium, high, xhigh, max)",
                       "surface": "is a placeholder or under four characters"}[name]
                bad.append(f"{name} {r[name]!r} {why}")
        if bad:
            out.append(f"{r.get('unit_id') or '?'}: " + "; ".join(bad))
        if len(out) >= limit:
            break
    return out


# Observation 0709 (second instance of 0343): a typed dispatch_ts ran ahead of the clock. The bound
# row's stamp may not be more than this far in the future of the hook's own clock.
DISPATCH_TS_AHEAD_S = 120


def dispatch_ts_problem(row: dict | None, v2: bool, now: float | None = None) -> str | None:
    """Why the launch's own row's dispatch_ts is not a clock reading, or None."""
    if row is None or "dispatch_ts" not in row:
        return None
    v = row["dispatch_ts"].replace("`", "").strip()
    if v in V2_EMPTY:
        return "its dispatch_ts is empty" if v2 else None
    if not TIMESTAMP_RE.match(v):
        return None  # the v2 format check owns a malformed stamp
    try:
        ts = calendar.timegm(time.strptime(v, "%Y-%m-%d %H:%MZ"))
    except Exception:
        return None
    now = time.time() if now is None else now
    if ts - now > DISPATCH_TS_AHEAD_S:
        return (f"its dispatch_ts {v} is {int((ts - now) // 60)} min ahead of the clock "
                f"({time.strftime('%Y-%m-%d %H:%MZ', time.gmtime(now))}): a typed time, not a clock read")
    return None


# Observation 0675: the guard resolved the cwd's newest run, an unrelated one, and said "no row".
# A brief that names its run's folder by path is read from that run's ledger.
_RUN_PATH_RE = re.compile(r"((?:[A-Za-z]:)?[\\/][^\s\"'`<>|]*?)[\\/]\.dispatch[\\/]runs[\\/]([A-Za-z0-9._-]+)")
_RUN_NAME_RE = re.compile(r"(?i)\bof\s+run\s+`?(\d{4}-\d{2}-\d{2}[A-Za-z0-9._-]*)`?")


def named_run(data: dict) -> tuple:
    """(run id, that run's ledger path or None) the launch's brief names; (None, None) when none."""
    ti = data.get("tool_input")
    if not isinstance(ti, dict):
        return None, None
    texts = [t for t in [ti.get("prompt")] + [v for k, v in ti.items() if k != "prompt"] if isinstance(t, str)]
    for text in texts:
        m = _RUN_PATH_RE.search(text)
        if m:
            run_dir = Path(m.group(1)) / ".dispatch" / "runs" / m.group(2)
            for name in ("ledger.md", "ledger.csv"):
                if (run_dir / name).is_file():
                    return m.group(2), run_dir / name
            return m.group(2), None
    for text in texts:
        m = _RUN_NAME_RE.search(text)
        if m:
            return m.group(1).rstrip("._-"), None
    return None, None


def wrong_ledger_note(run_id: str | None, ledger: Path | None) -> str:
    if not run_id or ledger is None or ledger.parent.name == run_id:
        return ""
    return (f" Wrong ledger? The brief names run {run_id}, and the guard read {ledger}. Name the run's "
            "ledger path in the brief, set CLAUDE_DISPATCH_LEDGER, or write a .dispatch/ledger-path "
            "pointer (read any old one first) (observation 0675).")


def ledger_warnings(path: Path) -> list:
    notes = []
    public = ledger_records_public(path)
    if ledger_is_ignored(path):
        if not public:
            notes.append(f"dispatch_ledger_guard WARNING: git ignores {path}; a plain `git add` commits "
                         "nothing, so the ledger is not durable. Name the ignore rule (`git check-ignore -v`) "
                         "and narrow it, or, in a public repo, write the header line `records: public (off git)` "
                         "(references/ledger-schema.md, Where it lives).")
    elif public and ledger_in_work_tree(path):
        notes.append(f"dispatch_ledger_guard WARNING: {path} keeps its records off git (public repo), but git "
                     "would commit it; add an ignore rule for the run directory before the next row "
                     "(references/ledger-schema.md, Where it lives).")
    unread = unread_parallel_lines(path)
    if unread:
        shown = "; ".join(f"`{s[:80]}`" for s in unread[:5]) + (f"; and {len(unread) - 5} more" if len(unread) > 5 else "")
        notes.append(f"dispatch_ledger_guard WARNING: this ledger line sets no limit on open units: {shown} "
                     "(observation 0890). Write `parallel: N`, a whole number from 1, alone on its line.")
    widths = row_width_problems(path)
    if widths:
        shown = "; ".join(widths[:5]) + (f"; and {len(widths) - 5} more" if len(widths) > 5 else "")
        notes.append(f"dispatch_ledger_guard WARNING: {shown} (observation 0437). Fix the row to the "
                     "header's width; until then it counts neither as open nor as closed.")
    dups = duplicate_unit_ids(path)
    if dups:
        shown = "; ".join(f"{u.upper()} at lines {', '.join(map(str, ns))}" for u, ns in list(dups.items())[:5])
        more = f"; and {len(dups) - 5} more" if len(dups) > 5 else ""
        notes.append(f"dispatch_ledger_guard WARNING: unit ids in more than one row: {shown}{more} "
                     "(observation 0529). A launch of one of them is refused; give a re-run a suffix (`-R2`).")
    bad = status_lint(path)
    if bad:
        notes.append("dispatch_ledger_guard WARNING: status cells start with `done` but are not exactly "
                     f"`done` for {', '.join(bad)}; write the bare word and put the reason in another cell.")
    return notes


# Observation 0425: the brief names its unit ("Unit U7a of run <run-id>", "You
# are unit U7a", "(ledger row U7a)"), so a launch binds to that unit's own row, not to any open row.
# RV-SKILLS2-WF F1: the token is any unit id shape (LAND31, JOIN-31, FIX-SW, HUT-F, RV-SKILLS-WF),
# still anchored on one of these three phrases, and is then looked up as a literal unit_id in the
# ledger (references/ledger-schema.md, How a brief names its unit).
# Observation 0536: `Ledger row <id>` is the explicit id and is read first, with or without
# parentheses. Observation 0532: `You are dispatched unit <id>` names a unit too.
_UNIT_TOKEN = r"`?(?P<unit>[A-Za-z0-9][A-Za-z0-9._-]*)`?"
UNIT_ID_PATTERNS = (
    re.compile(r"(?i)\bledger\s+row\s+" + _UNIT_TOKEN),
    re.compile(r"(?i)\byou\s+are\s+(?:the\s+)?(?:dispatched\s+)?unit\s+" + _UNIT_TOKEN),
    re.compile(r"(?i)\bdispatched\s+unit\s+" + _UNIT_TOKEN),
    re.compile(r"(?i)\bunit\s+" + _UNIT_TOKEN + r"\s+of\s+(?:the\s+)?run\b"),
    # Observation 0627: a prompt opening `Unit W2-KES (read-only ...)` bound no row and was refused
    # as heavy. `Unit <id>` at the start of a line is an anchor too, when a colon, a comma, a semicolon,
    # a slash, a dash, a bracket, a full stop or the line end follows: "Unit T2 conversion is out of
    # scope" names no unit. Observation 0961: a Markdown heading mark (`# ` to `###### `), then `**` or
    # `__`, may come first, and the same mark may close right after the id.
    re.compile(r"(?im)^\s*(?P<head>#{1,6}[ \t]+)?(?P<mark>\*\*|__)?unit\s+" + _UNIT_TOKEN
               + r"(?:(?P=mark))?(?![\w.-])(?:(?<=\.)|(?=[ \t]*(?:[:;,/.(\[\u2013\u2014-]|\r?$)))"),
)
# The pre-F1 shape (up to three letters, then a digit). A token of this shape, or one with no
# lowercase letter (HUT-F), names a unit even when the ledger has no row for it, and so is refused
# for want of a row (0425). Any other token ("you are unit testing ...") binds only to a real row.
_OLD_UNIT_SHAPE = re.compile(r"[A-Za-z]{0,3}\d+[A-Za-z0-9._-]*")


def _id_shaped(token: str) -> bool:
    return bool(_OLD_UNIT_SHAPE.fullmatch(token)) or (any(c.isalpha() for c in token) and token == token.upper())


def ledger_unit_ids(path: Path | None) -> set:
    """Every unit_id in the ledger's unit-row tables, normalised by `_unit_cell`."""
    if path is None:
        return set()
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return set()
    return {_unit_cell(r.get("unit_id", "")) for r in _table_rows(text, path.suffix.lower(), ("unit_id", "status"))} - {""}


# How strong each pattern is: the two phrases that say "this launch is unit X", then the two that
# may also speak of another unit, then a line that only starts with `Unit <id>`.
_STRENGTHS = (UNIT_ID_PATTERNS[:2], UNIT_ID_PATTERNS[2:4], UNIT_ID_PATTERNS[4:])


def _named_units(text, patterns, known: set) -> list:
    """The units these patterns name in one text, in order, each once: a literal unit_id in the
    ledger as written; an id-shaped token that is the hyphenated tail of exactly one unit_id as that
    row's id (observation 0536: `U2.1` for `FIX1-U2.1`, never a prefix); any other id-shaped token
    as written (it has no row, and the guard refuses it)."""
    out = {}
    for pat in patterns if isinstance(text, str) else ():
        for m in pat.finditer(text):
            token = m.group("unit").rstrip("._-")
            if not token:
                continue
            if _unit_cell(token) not in known:
                # `## UNIT TESTS` is a heading: a marked line with no digit in its id needs a real row.
                named = m.groupdict()
                marked = named.get("head") or named.get("mark")
                if not _id_shaped(token) or (marked and not any(c.isdigit() for c in token)):
                    continue
                tails = [k for k in known if k.endswith("-" + _unit_cell(token))]
                token = tails[0].upper() if len(tails) == 1 else token
            out.setdefault(_unit_cell(token), token)
    return list(out.values())


def launch_unit_ids(data: dict, ledger: Path | None = None) -> list:
    """The unit the launch's brief names, prompt first: [] for none, two or more when it names two.

    A weaker phrase counts only in a text that holds no stronger one, with a row or without. An id
    that a strong phrase names in any text must be the same unit. A Workflow script may brief
    several units, so there the first strong id with no row of its own binds, else the first id."""
    ti = data.get("tool_input")
    if not isinstance(ti, dict):
        return []
    texts = [ti.get("prompt")] + [v for k, v in ti.items() if k != "prompt"]
    known = ledger_unit_ids(ledger)
    first, strong = [], []
    for text in texts:
        levels = [_named_units(text, patterns, known) for patterns in _STRENGTHS]
        strong += levels[0]
        if not first and not levels[0]:
            weaker = levels[1] or levels[2]
            first = [u for u in weaker if _unit_cell(u) in known][:1] or weaker[:1]
        first = first or levels[0][:1]
    once = {}
    for u in first + strong:
        once.setdefault(_unit_cell(u), u)
    ids = list(once.values())
    if data.get("tool_name") == "Workflow":
        return ([u for u in strong if _unit_cell(u) not in known] or ids)[:1]
    # `U2.1` beside `FIX1-U2.1` is one unit, also when the tail fits several rows.
    full = [_unit_cell(u) for u in ids if _unit_cell(u) in known]
    return [u for u in ids if _unit_cell(u) in known
            or not any(k.endswith("-" + _unit_cell(u)) for k in full)]


def launch_unit_id(data: dict, ledger: Path | None = None) -> str | None:
    """The first unit id the launch's brief names; None when it names none."""
    return next(iter(launch_unit_ids(data, ledger)), None)


def _unit_cell(cell: str) -> str:
    return re.sub(r"[`*_\s]", "", cell or "").lower()


def duplicate_unit_ids(path: Path) -> dict:
    """{normalised unit_id: [line numbers]} for every id written in more than one row (observation
    0529); a line number is 0 where the row cannot be found as written (a re-quoted CSV row)."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return {}
    lines = {}
    for n, ln in enumerate(text.splitlines(), 1):
        lines.setdefault(ln.strip(), []).append(n)
    seen: dict = {}
    for r in _table_rows(text, path.suffix.lower(), ("unit_id", "status")):
        uid = _unit_cell(r.get("unit_id", ""))
        if not uid:
            continue
        at = lines.get(r.get("_raw", ""), [])
        seen.setdefault(uid, []).append(at.pop(0) if at else 0)
    return {u: ns for u, ns in seen.items() if len(ns) > 1}


def unit_row_problem(path: Path, unit: str) -> str | None:
    """Why the ledger does not hold a `dispatched` row for this unit, or None."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        return f"the ledger could not be read ({e})"
    widths: list = []
    rows = _table_rows(text, path.suffix.lower(), ("unit_id", "status"), widths)
    mine = [r for r in rows if _unit_cell(r.get("unit_id", "")) == _unit_cell(unit)]
    if not mine:
        why = f"has no row for unit {unit}"
        if not any("unit_id" in r for r in rows):
            why += " (its unit-row table has no `unit_id` or `id` column)"
        if any(_unit_cell(str(w[0])) == _unit_cell(unit) for w in widths):
            why += f" it can read: the {unit} row's cell count differs from its header's (observation 0437)"
        near = sorted({r.get("unit_id", "").strip() for r in rows
                       if _unit_cell(unit) in _unit_cell(r.get("unit_id", ""))} - {""})
        if near:
            why += f"; rows that nearly match: {', '.join(near[:5])}"
        return why
    if len(mine) > 1:
        lines = duplicate_unit_ids(path).get(_unit_cell(unit), [])
        where = f" (lines {', '.join(map(str, lines))})" if lines else ""
        return (f"has {len(mine)} rows for unit {unit}{where}; an id names one row, so give the re-run "
                "a suffix (`-R2`) (observation 0529)")
    if any(_norm(r.get("status", "")) == "dispatched" for r in mine):
        return None
    states = ", ".join(sorted({r.get("status", "").strip() or "(blank)" for r in mine}))
    hint = ""
    if any(_norm(r.get("status", "")).startswith("dispatched") for r in mine):
        hint = ("; write the bare word `dispatched` and put a qualifier (unfitted, owner go) in the "
                "window or notes cell (observation 0702)")
    return f"has a row for unit {unit}, but its status is {states}, not dispatched{hint}"


def launches_path() -> Path:
    """The launch history (0425 follow-up): beside the mode flag, in the guard's own state folder.
    CLAUDE_DISPATCH_LAUNCHES points it elsewhere (the selftest)."""
    override = os.environ.get("CLAUDE_DISPATCH_LAUNCHES")
    return Path(override) if override else flag_path().parent / "dispatch-launches.json"


def read_launches() -> dict:
    try:
        data = json.loads(launches_path().read_text(encoding="utf-8"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def _launch_key(ledger: Path, unit: str) -> tuple:
    """(key, row signature): the ledger and unit, and a hash of the unit's rows as written now."""
    try:
        text = ledger.read_text(encoding="utf-8", errors="replace")
    except Exception:
        text = ""
    rows = [r.get("_raw", "") for r in _table_rows(text, ledger.suffix.lower(), ("unit_id", "status"))
            if _unit_cell(r.get("unit_id", "")) == _unit_cell(unit)]
    try:
        where = str(ledger.resolve())
    except Exception:
        where = str(ledger)
    sig = hashlib.sha256("\n".join(rows).encode("utf-8")).hexdigest()[:16]
    return f"{os.path.normcase(where)}::{_unit_cell(unit)}", sig


def record_launch(key: str, signature: str) -> bool:
    """Record a cleared launch (unit, time, row signature); entries older than 14 days are dropped."""
    data = read_launches()
    now = time.time()
    data = {k: v for k, v in data.items() if isinstance(v, dict) and now - float(v.get("ts", 0) or 0) < 14 * 86400}
    data[key] = {"row": signature, "ts": now, "at": time.strftime("%Y-%m-%d %H:%MZ", time.gmtime(now))}
    path = launches_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
        os.replace(tmp, path)
        return True
    except Exception:
        return False


# --- the refusal record (run 2026-12-17-permission-review W4) ---------------------------------
# Every refusal this guard prints also writes one line to the gatewarden event log, in the shape
# the gatewarden hooks write (hooklib.record), without importing hooklib: this hook ships in the
# dispatchwright pack and must run where the warden pack is absent. The line carries the rule id and
# the unit id, never the launch's prompt or command text. Writing it is best effort: a logging
# failure never changes the verdict.
EVENTS_MAX_BYTES = 1_000_000
REFUSAL_REASONS = {
    "top-tier-outside": "top tier asked outside dispatch mode without the owner's word",
    "no-ledger": "dispatch mode with no current run ledger",
    "no-populated-row": "the ledger has no tiered row",
    "malformed-v2": "a v2 ledger row is malformed",
    "no-unit-row": "the launch's unit has no open row of its own",
    "two-units": "the brief names two units",
    "two-runs": "the brief's unit is open in the worktree's own run and stands in the main checkout's",
    "unread-script": "the script cannot be read for its models",
    "dispatch-ts": "the unit's dispatch_ts is missing or typed",
    "top-tier": "top tier asked without the owner's word or a designated slot",
    "wave-cap": "over the wave cap",
    "writer-cap": "over the writer cap",
    "bare-writers": "two open writers on one repo with no worktree",
    "shared-worktree": "another open writer in the unit's worktree",
    "relaunch": "a relaunch on an unchanged row",
    "turbo-estimate": "a turbo row with no numeric estimate",
    "no-rig-gate": "a heavy turbo launch with no rig gate installed",
    "rig-gate": "the rig gate refused a heavy turbo launch",
    "usage-window": "the usage window is in the stop band",
    "grant-mark": "the designated slot could not be marked used",
    "guard-fault": "the guard itself failed",
}
_REFUSAL = {"rule": "", "unit": None}


def _refuse(rule: str, unit=None) -> int:
    """Note which rule refused (and for which unit), for main() to log; returns the block code."""
    _REFUSAL["rule"], _REFUSAL["unit"] = rule, unit
    return 2


def guard_events_path() -> Path:
    """hooklib.events_path's rule: GATEWARDEN_EVENTS, else GATEWARDEN_STATE or ~/.claude/gatewarden."""
    explicit = os.environ.get("GATEWARDEN_EVENTS")
    if explicit:
        return Path(explicit)
    state = os.environ.get("GATEWARDEN_STATE") or os.path.join(os.path.expanduser("~"), ".claude", "gatewarden")
    return Path(state) / "events.jsonl"


def _log_where(cwd: str) -> str:
    """The working folder's base name for the event log, never a full path. The home folder's base
    name is the account name, so it is written `~` (review RB finding 6)."""
    if not cwd:
        return ""
    try:
        home = os.path.normcase(os.path.abspath(str(Path.home())))
        if os.path.normcase(os.path.abspath(cwd)) == home:
            return "~"
    except Exception:
        return ""
    return os.path.basename(cwd.rstrip("\\/"))


def log_refusal(data, rule: str, unit=None) -> bool:
    """Append one refusal line to the gatewarden event log. Never raises; returns whether it wrote."""
    try:
        data = data if isinstance(data, dict) else {}
        path = guard_events_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            if path.stat().st_size > EVENTS_MAX_BYTES:
                os.replace(path, path.with_name(path.name + ".1"))
        except OSError:
            pass
        cwd = str(data.get("cwd") or "")
        row = {
            "at": time.time(),
            "hook": "dispatch_ledger_guard",
            "rule": f"dispatch_ledger_guard.{rule}",
            "mode": "guard",
            "outcome": "blocked",
            "hard": False,
            "tool": str(data.get("tool_name") or ""),
            "where": _log_where(cwd),
            "session": str(data.get("session_id") or "")[:12],
            "unit": unit,
            "reason": REFUSAL_REASONS.get(rule, rule),
        }
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        return True
    except Exception:
        return False


def _guard(data: dict) -> int:
    tool_name = data.get("tool_name", "")
    if tool_name not in GATED_TOOLS:
        return 0

    session_id = str(data.get("session_id") or "")
    state = session_flag_state(session_id)
    _MODE["state"] = state
    if unread_script(data):
        print("dispatch_ledger_guard: refused: the Workflow script is too long, or has too many open quotes "
              f"or brackets, to read its models within the step budget ({JS_STEP_BUDGET} steps), so this launch "
              "may run any model. Split the script, or move its long data to a file its agents read.",
              file=sys.stderr)
        return _refuse("unread-script")
    if state in ("absent", "stale", "other-session"):
        # The top tier holds in every mode (owner 2026-10-20: "hold Fable till I call it";
        # RV-SKILLS-WF F17). Outside dispatch mode there is no ledger row to say owner-called, so
        # only the stamped budget file's top_tier_open with the user's word opens it.
        if is_top_tier_launch(data) and not top_tier_open():
            print(
                "dispatch_ledger_guard: this launch asks for the top tier (a fable model or agent type), "
                "and the top tier is closed without the user's word: outside dispatch mode it needs the "
                "budget file's top_tier_open with the user's quoted word (dispatch_budget_write.py "
                "--top-open --owner-word \"<quote>\"). A designated slot from the user's start message "
                "(`Fable review on`) works only in dispatch mode, for a unit with its own ledger row. An "
                "escalation may propose the top tier; only the user opens it (dispatchwright SKILL.md "
                "section 7).",
                file=sys.stderr,
            )
            return _refuse("top-tier-outside")
        # S8-01: resolve the model that would really run; the top tier or a model that cannot be
        # worked out needs the same signed word.
        verdict, why = launch_model_verdict(data)
        if verdict != "below" and not top_tier_open():
            print(f"dispatch_ledger_guard: refused: {why}, so this launch may run the top tier, which is "
                  "closed without the user's word (dispatch_budget_write.py --top-open --owner-word "
                  "\"<quote>\"). " + LAUNCH_INSTEAD, file=sys.stderr)
            return _refuse("top-tier-outside")
        if state == "stale":
            # S8-10: an entry over 12 hours old no longer applies; say so once, never silently.
            print(json.dumps({"systemMessage": "dispatch_ledger_guard: this session's dispatch-mode entry "
                              "is over 12 hours old and no longer applies; the session is outside dispatch "
                              "mode until the gate arms it again."}))
        return 0  # dispatch mode is not active for this session

    cwd = data.get("cwd") or os.getcwd()
    # Observation 0675: a brief that names its run folder by path is checked against that run's
    # ledger, not the cwd's newest run. CLAUDE_DISPATCH_LEDGER (or --ledger) still wins outright.
    run_id, named_ledger = named_run(data)
    ledger, looked_up = None, False
    if (named_ledger is not None and not (_argv_path("--ledger") or os.environ.get("CLAUDE_DISPATCH_LEDGER"))
            and ledger_is_current(named_ledger, session_id)):
        ledger = named_ledger
    if ledger is None:
        ledger = find_ledger(cwd, session_id, data)
        looked_up = not (_argv_path("--ledger") or os.environ.get("CLAUDE_DISPATCH_LEDGER"))

    def searched_from() -> str:
        """The word on the lookup; only a refusal pays for its reading."""
        own = worktree_ledgers(cwd, session_id, ledger) if looked_up else []
        return search_note(cwd, own[0] if own else None) if looked_up else ""

    if ledger is None:
        stale_seen = [str(p) for p in ledger_candidates(cwd, session_id, data)]
        extra = (
            f" Ledgers were found but none is current for this run: {', '.join(stale_seen)}."
            f" A ledger counts only if it names this session or was written in the last"
            f" {STALE_SECONDS // 3600}h."
            if stale_seen else ""
        )
        searched = ", ".join(str(d) for d in search_dirs(cwd) + [m for _, m, led in walked_folders(cwd) if led])
        print(
            "dispatch_ledger_guard: dispatch mode is active for this session but no current run "
            "ledger was found (checked CLAUDE_DISPATCH_LEDGER, then a .dispatch/ledger-path pointer "
            f"and .dispatch/runs/*/ledger.{{md,csv}} in: {searched}; then the launch-root pointer "
            f"{home_pointer_path()})." + extra + searched_from() + " Write the ledger row -- model, effort, surface, from "
            "dispatchwright's own tier table (references/tier-routing.md) -- before this dispatch. "
            "See references/ledger-schema.md.",
            file=sys.stderr,
        )
        return _refuse("no-ledger")

    if not ledger_has_populated_row(ledger):
        # Observations 0642, 0675: name every failing cell and every v2 problem in one refusal.
        cells = untiered_cells(ledger)
        more = v2_row_problems(ledger)
        print(
            f"dispatch_ledger_guard: {ledger} carries no row that names a model, an effort, and a "
            "surface. Placeholders such as TBD, ?, x or a dash do not count. Tier the unit from "
            "dispatchwright's own tier table first and write the real row before dispatching it."
            + row_table_note(ledger)
            + (f" Failing cells: {' | '.join(cells)}." if cells else "")
            + (f" Also fix (ledger v2): {'; '.join(more[:8])}." if more else "")
            + wrong_ledger_note(run_id, ledger) + searched_from(),
            file=sys.stderr,
        )
        return _refuse("no-populated-row")

    # Ledger v2 (observation 0271): a malformed row fails closed. A ledger with
    # no `ledger: v2` header line is v1 and skips this check entirely.
    malformed = v2_row_problems(ledger)
    if malformed:
        shown = "; ".join(malformed[:8]) + (f"; and {len(malformed) - 8} more" if len(malformed) > 8 else "")
        print(
            f"dispatch_ledger_guard: {ledger} is a v2 ledger (header `ledger: v2`) with malformed rows: "
            f"{shown}. Fix each row before the next launch; a malformed row is never read as calibration "
            "(references/ledger-schema.md, Row validation). The status words a v2 row may carry: "
            + ", ".join(sorted(V2_VALUED["status"])) + "." + searched_from(),
            file=sys.stderr,
        )
        return _refuse("malformed-v2")

    # Observation 0425: bind the launch to its own row when the brief names its unit.
    units = launch_unit_ids(data, ledger)
    if len(units) > 1:
        print(
            f"dispatch_ledger_guard: this launch's brief names two units, {' and '.join(units[:5])}. One "
            "launch is one unit: name it once with `Ledger row <id>` or `You are unit <id>`, and write "
            "any other id without those words (references/ledger-schema.md, How a brief names its unit).",
            file=sys.stderr,
        )
        return _refuse("two-units", units[0])
    unit = units[0] if units else None
    # REV21-01: unit ids such as U1 repeat between runs, so the other run's row must not open this one.
    rivals = rival_runs(data, ledger, cwd, session_id) if unit and looked_up else []
    if rivals:
        print(
            f"dispatch_ledger_guard: a unit that this launch's brief names ({unit}) stands in two live runs: "
            f"{ledger}, which the main checkout's pointer names, and {', '.join(map(str, rivals[:3]))}, which this "
            "worktree holds and the main checkout does not. The guard picks neither (references/ledger-schema.md, "
            "Lookup order)." + search_note(cwd, rivals[0]),
            file=sys.stderr,
        )
        return _refuse("two-runs", unit)
    if unit:
        problem = unit_row_problem(ledger, unit)
        if problem:
            print(
                f"dispatch_ledger_guard: this launch's brief names unit {unit}, and {ledger} {problem}. "
                "Another unit's open row does not cover it. Write this unit's row with status "
                "`dispatched` first, in its own call, and check that the write landed before the launch "
                "(references/ledger-schema.md, Writing the ledger)." + wrong_ledger_note(run_id, ledger) + searched_from(),
                file=sys.stderr,
            )
            return _refuse("no-unit-row", unit)
        ts_problem = dispatch_ts_problem(launch_row(ledger, unit), ledger_version(ledger) == 2)
        if ts_problem:
            print(
                f"dispatch_ledger_guard: unit {unit}'s row in {ledger}: {ts_problem}. Write the stamp from "
                "a clock call in the same command that writes the row (`date -u +\"%Y-%m-%d %H:%MZ\"`), "
                "never typed (references/ledger-schema.md, Timestamps; observations 0343, 0709).",
                file=sys.stderr,
            )
            return _refuse("dispatch-ts", unit)

    elif only_planned_rows(ledger):
        print(
            f"dispatch_ledger_guard: {ledger} holds only planned rows and closed ones, and this launch's "
            "brief names no unit. A planned row launches nothing: set this unit's row to `dispatched` with "
            "its dispatch_ts, and name the unit in the brief (references/ledger-schema.md, Writing the "
            "ledger)." + wrong_ledger_note(run_id, ledger) + searched_from(),
            file=sys.stderr,
        )
        return _refuse("no-unit-row")

    # The top tier (owner 2026-10-20: "hold Fable till I call it"; dispatchwright SKILL.md section 7).
    row = launch_row(ledger, unit)
    grant_slot = None
    # S8-01: a launch that resolves to the top tier (an inherited fable model, a fable agent
    # definition) meets the same rule as one that names it.
    if is_top_tier_launch(data) or launch_model_verdict(data)[0] == "top":
        top_open = top_tier_open()
        called = bool(row and "owner-called" in row.get("_raw", "").lower())
        if not (top_open and called):
            # The owner-word path is unchanged above; a designated slot is the second way.
            grant_slot, grant_why = designation_slot(data, row, unit, session_id, ledger=ledger)
            if grant_slot is None:
                missing = [w for w, ok in (("the budget file's top_tier_open with the user's quoted word "
                                            "(dispatch_budget_write.py --top-open --owner-word \"<quote>\")", top_open),
                                           ("`owner-called` in this unit's own ledger row", called)) if not ok]
                print(
                    "dispatch_ledger_guard: this launch asks for the top tier (a fable model or agent type), "
                    f"and the top tier is closed without the user's word: missing {' and '.join(missing)}; "
                    f"no designated slot opens it ({grant_why}). " + GRANT_WAYS + " An escalation may "
                    "propose the top tier; only the user opens it (SKILL.md section 7).",
                    file=sys.stderr,
                )
                return _refuse("top-tier", unit)
    else:
        owner_called = top_tier_open() and row and "owner-called" in row.get("_raw", "").lower()
        odd = unknown_model_text(data)
        if odd and not owner_called:
            print(f"dispatch_ledger_guard: refused: {_unknown_model_why(odd)}, so this launch may run the top "
                  "tier. " + LAUNCH_INSTEAD, file=sys.stderr)
            return _refuse("top-tier", unit)
        nameless = unknown_agent_type(data)
        if nameless and not owner_called:
            print(f"dispatch_ledger_guard: refused: the launch sets no model and no definition of the agent "
                  f"type {nameless!r} was found, so it may run the top tier. " + LAUNCH_INSTEAD, file=sys.stderr)
            return _refuse("top-tier", unit)

    open_count = open_unit_count(ledger)
    cap = concurrent_cap()   # never None: 12 in a stamped turbo file, else 6 or a numeric ceiling
    source = "SKILL.md section 6"
    own_cap = ledger_parallel(ledger)
    if own_cap is not None and own_cap < cap:   # the ledger's line only lowers the shared cap
        cap, source = own_cap, f"this ledger's own header line `parallel: {own_cap}`"
    if open_count > cap:
        print(
            f"dispatch_ledger_guard: {ledger} already shows {open_count} open units (dispatched, "
            f"committed or checking) -- over the {cap}-unit wave cap in "
            f"{source}. Let some units reach pushed/verified before dispatching another, "
            "or split the remainder into a second wave.",
            file=sys.stderr,
        )
        return _refuse("wave-cap", unit)
    # The writer cap bounds a launch that writes a repo (RV-SKILLS-WF F9): a read-only launch runs
    # beside the writers even when a refused writer's row still reads `dispatched`. A launch with no
    # row of its own is taken as a writer (the doubt goes to the cap).
    writers = open_writer_count(ledger)
    if writers > writer_cap() and (row is None or not _reads_only(row)):
        print(
            f"dispatch_ledger_guard: {ledger} already shows {writers} open writer units -- over the "
            f"{writer_cap()}-writer cap, which holds in every mode, turbo included (owner 2026-10-20). "
            "Read-only lanes may run beside them; a writer waits for one to land.",
            file=sys.stderr,
        )
        return _refuse("writer-cap", unit)

    # B4 (observations 0387, 0416): a conflict refuses the units in it by name, not the whole wave. A
    # launch whose brief names a unit outside every conflict passes; one that names no unit is refused
    # while any conflict stands.
    for repo, units in _bare_writers(ledger).items():
        if len(units) < 2:
            continue
        if unit and _unit_cell(unit) not in {_unit_cell(u) for u in units}:
            continue
        print(
            f"dispatch_ledger_guard: {ledger} shows units {', '.join(sorted(units))} open and writing "
            f"'{repo}' with no worktree assigned -- the one-writer-per-repo rule in SKILL.md section 6. "
            + (f"This launch is unit {unit}, one of them. " if unit else "")
            + "Give each writer its own worktree, or sequence them instead of running both at once. "
            "A unit that writes nothing takes `—` in repo or `none` in files_allowed.",
            file=sys.stderr,
        )
        return _refuse("bare-writers", unit)

    shared = worktree_collision(ledger, unit)
    if shared:
        print(
            f"dispatch_ledger_guard: {ledger} shows {', '.join(shared)} still `dispatched` and writing in "
            f"{row.get('worktree', '').strip()}, the worktree of this launch's unit {unit}. Two writers in one "
            "tree mix their changes. Close that row on its hand-back (`committed`, `done`, `failed`), or give "
            "this unit its own worktree.",
            file=sys.stderr,
        )
        return _refuse("shared-worktree", unit)

    # Observation 0425 follow-up: a second launch of a unit whose row was not re-written since the
    # first is refused (the row left `dispatched` by the earlier launch does not cover a new one).
    launch_key = signature = None
    if unit:
        launch_key, signature = _launch_key(ledger, unit)
        before = read_launches().get(launch_key)
        if before and before.get("row") == signature:
            print(
                f"dispatch_ledger_guard: unit {unit} was already launched at {before.get('at', '?')} on this "
                f"same row of {ledger}, and the row has not been re-written since. A relaunch needs its own "
                "row write first (status and dispatch_ts for the new launch), in its own call "
                "(references/ledger-schema.md, Writing the ledger).",
                file=sys.stderr,
            )
            return _refuse("relaunch", unit)

    # The rig-aware turbo (owner 2026-10-20): a numeric estimate on the row, and the rig gate on
    # every heavy launch. A turbo file without the writer's stamp is no turbo (cap 6 above).
    if turbo_file() is not None:
        targets = [row] if row is not None else ([] if unit else [r for r in _rows(ledger) if _is_open(r)])
        for r in targets:
            est = row_estimate(r)
            if est is None or not LEADING_NUMBER_RE.match(est.replace("`", "")):
                print(
                    f"dispatch_ledger_guard: turbo row {r.get('unit_id', '?')} in {ledger} has no numeric "
                    f"estimated tokens (the cell reads {est!r}). In turbo every row carries one, so the "
                    "2x-estimate stop and the fit have a number to compare (dispatchwright SKILL.md section 6).",
                    file=sys.stderr,
                )
                return _refuse("turbo-estimate", unit)
        if is_heavy(row):
            gate = rig_gate_path()
            if gate is None:
                print(
                    "dispatch_ledger_guard: a heavy launch in turbo needs the rig gate, and none is installed "
                    "(DISPATCH_RIG_GATE, rig_gate.py beside this hook, or ~/.dispatch/rig_gate.py; "
                    "dispatchwright ships it as scripts/rig_gate.py). Install it, or mark a row that runs no "
                    "local suite `lane: light`.",
                    file=sys.stderr,
                )
                return _refuse("no-rig-gate", unit)
            g_code, g_text = run_rig_gate(gate, launch_kind(row), fixer_of(row))
            if g_code != 0:
                refusals = [ln for ln in g_text.splitlines() if ln.startswith("REFUSED")] or [g_text[-400:]]
                # Observation 0627: a lookup miss falls to the strictest branch, so say so first.
                miss = ("" if row is not None else
                        "dispatch_ledger_guard: no ledger row matched this launch (anchors: `Ledger row <id>`, "
                        "`Unit <id>:` at the start of a line, `Unit <id> of run`, `You are unit <id>`), so it "
                        "is treated as heavy. ")
                print(
                    miss + "dispatch_ledger_guard: the rig gate refuses this heavy turbo launch -- "
                    + "; ".join(refusals)
                    + ". A stall behind a closed gate is not a failure: hold the row and launch a light lane "
                    "(dispatchwright modes.md, Turbo).",
                    file=sys.stderr,
                )
                return _refuse("rig-gate", unit)

    # Usage windows (1.3.0): silent without a fresh reading; the stop-band block;
    # the calibration warning; the pct_at_dispatch cell.
    code, reason, context = window_step(
        ledger, data, _argv_path("--windows-file"), _argv_path("--calibration-file")
    )
    if code == 2:
        print(reason, file=sys.stderr)
        return _refuse("usage-window", unit)
    # Every other check passed: spend the designated slot now, one slot for one unit.
    if grant_slot is not None and not spend_designation_slot(
            grant_slot, unit, str((data.get("tool_input") or {}).get("subagent_type") or "").strip()):
        print(
            f"dispatch_ledger_guard: the designated slot for unit {unit} could not be marked used in "
            f"{grant_path()} (spent by another launch, or the file is unwritable), so the top tier stays "
            "closed for this launch. " + GRANT_WAYS,
            file=sys.stderr,
        )
        return _refuse("grant-mark", unit)
    if grant_slot is not None:
        context = (context + " " if context else "") + (
            f"dispatch_ledger_guard: unit {unit} spent one designated top-tier slot of the owner's grant.")
    notes = ledger_warnings(ledger)
    if notes:
        context = (context + " " if context else "") + " ".join(notes)
    if launch_key and not record_launch(launch_key, signature):
        context = (context + " " if context else "") + (
            f"dispatch_ledger_guard WARNING: the launch of unit {unit} could not be recorded in "
            f"{launches_path()}; a second launch on the same row will not be caught.")
    if context:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                                 "additionalContext": context}}))
    return 0


def main() -> int:
    global _DEADLINE
    if "--selftest" in sys.argv[1:]:
        return selftest()
    _DEADLINE = time.monotonic() + GUARD_BUDGET_S
    # D2. Every path below returns 0 or 2. Claude Code blocks a PreToolUse call
    # ONLY on exit code 2 -- a bare traceback exits 1, which it reads as a
    # non-blocking error and runs the tool anyway. So the whole body is wrapped,
    # and an unexpected fault blocks rather than waving the dispatch through on
    # exactly the path this hook exists to protect.
    data = {}
    try:
        try:
            data = json.load(sys.stdin)
        except Exception as e:
            raise RuntimeError(f"the PreToolUse payload on stdin could not be parsed ({e})") from e
        if not isinstance(data, dict):
            raise RuntimeError("the PreToolUse payload on stdin was not a JSON object")
        code = _guard(data)
    except Exception as e:
        print(
            f"dispatch_ledger_guard: blocking because the guard itself failed -- {type(e).__name__}: {e}. "
            "It cannot prove this dispatch is tiered, so it fails closed. Fix the fault, or disarm the "
            "guard for this session by deleting its own entry in ~/.claude/dispatch-mode.d/ (and the "
            "old ~/.claude/dispatch-mode.json, if it is still there); removing the PreToolUse "
            "block from ~/.claude/settings.json turns it off for good.",
            file=sys.stderr,
        )
        _REFUSAL["rule"], _REFUSAL["unit"] = "guard-fault", None
        code = 2
    # The verdict is fixed above; the record is best effort and can never change it.
    if code == 2:
        try:
            print(mode_line(), file=sys.stderr)   # S9 R8: one line, is this session in dispatch mode
        except Exception:
            pass
        try:
            log_refusal(data, _REFUSAL["rule"] or "unknown", _REFUSAL["unit"])
        except Exception:
            pass
    return code


if __name__ == "__main__":
    sys.exit(main())
