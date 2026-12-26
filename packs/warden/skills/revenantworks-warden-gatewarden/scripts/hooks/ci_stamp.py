#!/usr/bin/env python3
"""ci_stamp.py: run a repo's local CI steps and stamp HEAD when they pass.

  python ci_stamp.py run --repo <dir> [--excluded "NAME: REASON" ...] [--runs N] -- <command> [args...]
  python ci_stamp.py run --repo <dir> --step "<step 1>" --step "<step 2>" ...
  python ci_stamp.py run --repo <dir> --no-ci
  python ci_stamp.py show --repo <dir>

`run` refuses a tree with uncommitted changes (the stamp must describe a commit),
runs the command with no shell, stdin from the null device and PYTHONUTF8=1, and
writes `<git dir>/gatewarden/ci-pass.json` only when the command exits 0 and HEAD
did not move while it ran. push_gate.py reads that file. The run's combined output
goes to `<git dir>/gatewarden/ci-last.log` while it runs (a Python step gets
PYTHONUNBUFFERED=1), each step ends there with `-- ci_stamp: <step>: exit N in S s`,
and the log is echoed at the end; on failure the last 20 lines are printed again. Each `--excluded` item is recorded in the stamp and
printed, so the gate shows what the local run did not cover, and the stamp is
marked partial: the push gate then says loudly that the local verdict is not the CI
verdict (observation 0354).

Several CI steps: repeat `--step`, one command line each, split like a shell line
(no shell runs). On Windows a step that holds a backslash is split without escapes,
so a backslash drive path stays a path (observation 0688). They run in order and
the first failure stops the run. Never wrap the steps in `bash -c`: on Windows a
bare `bash` can resolve to the System32 WSL launcher instead of Git Bash, and `run`
refuses it (observation 0346). A step Git Bash's path conversion rewrote (`<drive>:/x`
turned into `<drive>;<Git install folder>/x`, with backslashes) is refused with the fix,
`MSYS_NO_PATHCONV=1` (observation 0693).

A dirty tree is refused. When every listed file still hashes to its committed
content, the refusal says so and gives the no-op fix, `git add -- <paths>`: only
git's stat cache was stale (observation 0677). Every verdict (passed, failed,
refused) is also the last line of ci-last.log, so a later reader of the log sees
it (observation 0695).

A missing tool is not a pass. When a passing run's log says a check was skipped or
not run because its tool is missing, or a command was not found, no stamp is
written unless that check is named with `--excluded` (observation 0354). A count of
zero is not a skip: "0 skipped" and "missing none" in a summary line pass
(observation 0546).

A repo with no CI (no tracked `.github/workflows/*.yml` and no `ci-local` or
`ci_local` script): `--no-ci` runs the gate's own baseline instead of improvised
steps (observation 0455). The baseline reads the commits since the upstream (or
origin's default branch; the whole tree when there is neither): `git diff --check`
(whitespace errors, conflict markers), every changed `.json` file parses, and no
added line holds a token-shaped value. The stamp records `no_ci: true`. `--no-ci`
is refused in a repo that has CI: run that CI.

A step's program path that is relative (`.venv/Scripts/python.exe`) is resolved
against `--repo`, and on Windows a bare name gets PATHEXT (`godot` finds
`godot.cmd`). A program that still cannot be started fails the run with exit 127
and no stamp, not a traceback (observation 0454).

A check known to flake: `--runs N` repeats the whole step list N times and stamps
only when every run passes. One lucky pass is not a verdict (observation 0353).

Every step has a deadline: `--step-timeout SECONDS` (default 2700, 45 minutes; 0
turns it off). A step past it is killed with its whole process tree, the run fails
with exit 124, no stamp is written, and the log and the refusal name the step. A
hung test child once held a run silent for 15 minutes with no verdict (observation
0560).

One stamp per worktree: `run` takes `<git dir>/gatewarden/stamp.lock` (the pid and start
time) and removes it when it ends. A second run while that pid lives is refused with
exit 2 and touches neither the log nor the stamp; a lock left by a dead process is taken
over. A controller once stamped a unit's tree while the unit's own stamp still ran; both
wrote ci-last.log and the unit's run went red (observation 0816). The lock is also the
liveness answer: a unit whose report says "stamp pending" is alive while its lock's pid is.
The run's own record (observation 0780, 2026-12-14): a stamp that reads "CI passed" the same with and
without a skipped step hid partial runs. Each `--step` is a step that ran. A run's own step lines are read
from its log too, in the shapes the estate's ci_local scripts print: `NAME: exit 0`, `NAME: SKIPPED (...)`,
`NAME: NOT-RUN (...)`, `PASS  NAME`, `WARN  NAME`, `SKIP  NAME (...)`, `== NAME`, `ci_local: PASS - NAME`,
`ci_local: left out - NAME`. The verdict line and the stamp name the steps that ran (`steps_ran`) and the
steps skipped or not run (`steps_skipped`); a stamp with a skipped step is partial, and the push gate names
those steps. With `--workflow`, the steps covered are computed from that record: never more than the steps
that ran (the `--step` count when there are several, else the step lines that ran), never more than the
workflow's steps less the skipped ones; the stamp says `covers_source: record` and keeps the caller's
figure as `steps_covered_stated` when the two differ. A run with no record (one command that prints no step
line) keeps the caller's `--covers`, and the line says "as stated by caller" (`covers_source: caller`).
Stdlib only; no window opens.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hooklib as hl  # noqa: E402

TAIL_LINES = 20
STEP_TIMEOUT = 2700  # seconds per step; --step-timeout 0 turns it off (observation 0560)
# A log line that says a check did not run because its tool is missing.
MISSING_TOOL = re.compile(r"(?im)^.*(?:command not found|is not recognized as an internal or external command"
                          r"|\b(?:skip\w*|not run)\b.*\b(?:not installed|not found|missing)\b).*$")
# A count of zero names the thing it counts: "0 skipped", "0 tests skipped", "missing none",
# "skipped: 0". Such a phrase is struck before a line is read as a skip (observation 0546).
ZERO_COUNT = re.compile(r"(?i)\b0\s+(?:\w+\s+)?(?:skip\w*|not run|missing)\b"
                        r"|\b(?:skip\w*|not run|missing)\s*[:=]?\s*(?:none|0)\b(?![.\d])")
# A repo's own CI: a tracked workflow or a ci-local script (observation 0455).
HAS_CI = re.compile(r"(?i)^\.github/workflows/[^/]+\.ya?ml$|(?:^|/)ci[-_]local(?:\.[a-z0-9]+)?$")
# A token-shaped value on an added line (the prefix shapes of hooklib's mask; no URL rule, which
# would flag ssh://git@ in docs).
TOKEN_SHAPE = re.compile(r"(?<![A-Za-z0-9])(?:ghp_|gho_|ghs_|ghu_|ghr_|github_pat_|glpat-|sk-|xox[abprs]-|AKIA)"
                         r"[A-Za-z0-9_\-]{16,}")
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
# Git Bash (MSYS) rewrites an argument that looks like a POSIX path list before Python sees it:
# `<drive>:/x` became `<drive>;<Git install folder>\x` (observation 0693). Only a word that starts with the
# one-letter drive and `;` matches, so a PATH-style list (`<drive>:\a;<drive>:\b`) does not.
MSYS_MANGLED = re.compile(r"(?<![^\s\"'=])[A-Za-z];[A-Za-z]:[\\/]")


# The step lines a run prints about its own steps (observation 0780): a name, then ran or skipped. Only lines
# at the start of a line count, so a step's indented tail (`    FAIL ...`) is never read as a step.
STEP_LINES = (
    (re.compile(r"^(?P<name>\S.{0,80}?): exit 0(?:,|\s|$)"), "ran"),
    (re.compile(r"^(?P<name>\S.{0,80}?): (?:SKIPPED|NOT-RUN|NOT RUN)\b"), "skipped"),
    (re.compile(r"^(?:PASS|WARN)[ \t]+(?P<name>[^(\n:]+?)[ \t]*(?:\(|:|$)"), "ran"),
    (re.compile(r"^SKIP(?:PED)?[ \t]+(?P<name>[^(\n:]+?)[ \t]*(?:\(|:|$)"), "skipped"),
    (re.compile(r"^== (?P<name>[^\n]+?)[ \t]*$"), "ran"),
    (re.compile(r"^ci_local: (?:PASS|OK) - (?P<name>.+?)[ \t]*$"), "ran"),
    (re.compile(r"^ci_local: left out - (?P<name>[^:\n]+)"), "skipped"),
)
SHOWN_STEPS = 8  # names on the verdict line; the stamp keeps them all


def step_record(text: str) -> tuple[list[str], list[str]]:
    """(steps that ran, steps skipped or not run) as the run's own log prints them, in order, each once.
    ci_stamp's and ci_local's own lines (`== ci_stamp: run 1/1`, `ci_local: PASS`) are not steps."""
    ran: list[str] = []
    skipped: list[str] = []
    for line in text.replace("\r", "").splitlines():
        for rx, kind in STEP_LINES:
            m = rx.match(line)
            if not m:
                continue
            name = m.group("name").strip()
            if name and not name.lower().startswith(("ci_stamp", "ci_local", "-- ci_stamp")):
                into = ran if kind == "ran" else skipped
                if name not in into:
                    into.append(name)
            break
    return ran, [n for n in skipped if n not in ran]


def name_list(names: list[str]) -> str:
    shown = ", ".join(hl.clip(n, 40) for n in names[:SHOWN_STEPS])
    return shown + (f" and {len(names) - SHOWN_STEPS} more" if len(names) > SHOWN_STEPS else "")


def record_cover(workflow, own: list[str], ran: list[str], skipped: list[str]):
    """The workflow tuple with its covered count computed from the run's record (observation 0780), and
    where the count came from: "record" or "caller". `own` is the --step list when there are several."""
    if not workflow:
        return None, ""
    wf, total, covered = workflow
    count = len(own) if len(own) > 1 else len(ran)
    if not (count or skipped):  # one command that printed no step line: the caller's word stands
        return workflow, "caller"
    covered = min(covered, total, count) if count else min(covered, total)
    if skipped:
        covered = min(covered, max(0, total - len(skipped)))
    return (wf, total, max(0, covered)), "record"


def missing_tools(text: str) -> list[str]:
    """Log lines that say a check did not run, zero counts struck first (observation 0546)."""
    return [m.group(0).strip() for m in MISSING_TOOL.finditer(text)
            if MISSING_TOOL.search(ZERO_COUNT.sub("", m.group(0)))]


def resolve_exe(argv0: str, repo: str) -> str:
    """The program to start: a relative path joined to --repo, a bare name given PATHEXT on Windows
    (observation 0454). Anything not found is returned as given."""
    if os.path.isabs(argv0):
        return argv0
    if os.path.dirname(argv0):
        cand = os.path.abspath(os.path.join(repo, argv0))
        return (shutil.which(cand) or cand) if os.path.exists(cand) or shutil.which(cand) else argv0
    return (shutil.which(argv0) or argv0) if os.name == "nt" else argv0


def split_step(step: str, nt: bool = os.name == "nt") -> list[str]:
    """One --step line split like a shell line. On Windows a backslash is a path separator, not an
    escape, so a step that holds one is split without escapes and keeps its paths (observation 0688:
    `V:\\x\\check.py` reached python as `V:xcheck.py`). Quotes group and are removed, one that opens
    inside a word too: `--msg='a b'` is one word, `--msg=a b` (observation 0823; shlex in non-POSIX mode
    split it at the blank)."""
    if not (nt and "\\" in step):
        return shlex.split(step)
    return hl.argv_words(step)


def msys_mangled(words: list[str]) -> str:
    """The first word Git Bash's path conversion rewrote, or "" (observation 0693)."""
    return next((w for w in words if MSYS_MANGLED.search(w)), "")


def stat_only(repo: str, porcelain: str) -> tuple[list[str], bool]:
    """(modified paths whose working file hashes to its index blob, whether any other change is listed).

    Such a path is dirty only in git's stat cache; `git add -- <path>` refreshes its entry and stages
    nothing (observation 0677: a build tool rewrote 27 unchanged SVGs)."""
    cands, other = [], False
    for line in porcelain.splitlines():
        code, path = line[:2], line[3:]
        if code == " M" and path and '"' not in path and " -> " not in path:
            cands.append(path)
        elif line.strip():
            other = True
    if not cands:
        return [], other
    try:
        work = hl.run_git(repo, "hash-object", "--", *cands).split()
        index = {}
        for row in hl.run_git(repo, "ls-files", "-s", "--", *cands).splitlines():
            meta, _, p = row.partition("\t")
            index[p] = meta.split()[1] if len(meta.split()) > 1 else ""
    except (RuntimeError, OSError, subprocess.SubprocessError):
        return [], True
    same = [p for p, h in zip(cands, work) if index.get(p) == h]
    return same, other or len(same) < len(cands)


def verdict(log: str, line: str) -> None:
    """Append the run's verdict to ci-last.log, so a later reader of the log sees why no stamp exists
    (observation 0695: a refusal went to the caller's console only)."""
    try:
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(f"\nci_stamp verdict: {line}\n")
    except OSError:
        pass


def ci_files(repo: str) -> list[str]:
    """Tracked files that make up the repo's own CI (observation 0455)."""
    out = hl.run_git(repo, "ls-files")
    return [f for f in out.splitlines() if HAS_CI.search(f)]


def baseline(repo: str) -> int:
    """The --no-ci checks over the commits since the upstream (observation 0455). 0 pass, 1 fail."""
    base = ""
    for ref in ("@{upstream}", "refs/remotes/origin/HEAD", "refs/remotes/origin/main"):
        try:
            base = hl.run_git(repo, "merge-base", "HEAD", ref)
        except RuntimeError:  # no such ref, or no common history
            continue
        if base:
            break
    span = f"{base[:12]}..HEAD" if base else "the whole tree"
    base = base or EMPTY_TREE
    failed = []
    p = subprocess.run(["git", "-C", repo, "diff", "--check", base, "HEAD"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, creationflags=hl.NO_WINDOW)
    if p.returncode != 0:
        failed.append("git diff --check:\n" + (p.stdout + p.stderr).strip())
    names = [n for n in hl.run_git(repo, "diff", "--name-only", "--diff-filter=AM", base, "HEAD").splitlines() if n]
    bad_json = []
    for n in (n for n in names if n.lower().endswith(".json")):
        body = subprocess.run(["git", "-C", repo, "show", f"HEAD:{n}"], capture_output=True,
                              stdin=subprocess.DEVNULL, creationflags=hl.NO_WINDOW).stdout
        try:
            json.loads(body.decode("utf-8-sig"))
        except (ValueError, UnicodeDecodeError) as exc:
            bad_json.append(f"{n}: {exc}")
    if bad_json:
        failed.append("JSON that does not parse:\n" + "\n".join(bad_json))
    diff = subprocess.run(["git", "-C", repo, "diff", "--no-color", "-U0", base, "HEAD"], capture_output=True,
                          text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL,
                          creationflags=hl.NO_WINDOW).stdout
    tokens = sum(1 for line in diff.splitlines()
                 if line.startswith("+") and not line.startswith("+++") and TOKEN_SHAPE.search(line))
    if tokens:
        failed.append(f"{tokens} added line(s) hold a token-shaped value (values not printed)")
    for f in failed:
        print(f"no-CI baseline FAILED: {f}")
    n_json = sum(1 for n in names if n.lower().endswith(".json"))
    print(f"no-CI baseline: {len(names)} changed file(s) over {span}; whitespace and conflict markers, "
          f"{n_json} JSON file(s), token shapes: " + ("FAILED" if failed else "OK"))
    return 1 if failed else 0


def kill_tree(p: subprocess.Popen) -> None:
    """Kill a timed-out step and every process it started."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True,
                           stdin=subprocess.DEVNULL, creationflags=hl.NO_WINDOW)
        else:
            import signal
            os.killpg(p.pid, signal.SIGKILL)
    except (OSError, ProcessLookupError):
        pass
    try:
        p.kill()
        p.wait(timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        pass


def run_step(argv: list[str], repo: str, out, env: dict, timeout: float) -> int:
    """Run one step with stdin from the null device; 124 when it passes its deadline."""
    kw = {"cwd": repo, "stdin": subprocess.DEVNULL, "stdout": out, "stderr": subprocess.STDOUT,
          "env": env, "creationflags": hl.NO_WINDOW}
    if os.name != "nt":
        kw["start_new_session"] = True  # one process group, so a timeout kills the whole tree
    p = subprocess.Popen(argv, **kw)
    try:
        return p.wait(timeout=timeout if timeout and timeout > 0 else None)
    except subprocess.TimeoutExpired:
        kill_tree(p)
        out.write(f"\nci_stamp: step timed out after {timeout:g} s and was killed with its children: "
                  f"{' '.join(argv)}\n".encode())
        out.flush()
        return 124


def close_step(log: str, out, step: list[str], returncode: int, seconds: float) -> str:
    """Write a step's closing line to the log and return it (observation 0967). A step whose output ends
    without a newline is closed first, so the line never joins the step's last one."""
    with open(log, "rb") as fh:
        size = fh.seek(0, os.SEEK_END)
        fh.seek(max(0, size - 1))
        glue = "" if fh.read(1) in (b"", b"\n") else "\n"
    line = f"-- ci_stamp: {hl.clip(' '.join(step), 160)}: exit {returncode} in {seconds:.0f} s"
    out.write(f"{glue}{line}\n".encode())
    out.flush()
    return line


def wsl_shim(argv0: str) -> str:
    """The resolved path when a bare shell name would start the Windows WSL launcher, else ""."""
    if os.name != "nt" or os.path.splitext(os.path.basename(argv0))[0].lower() not in ("bash", "sh", "wsl"):
        return ""
    found = shutil.which(argv0) or ""
    low = found.lower().replace("/", "\\")
    return found if ("\\system32\\" in low or "\\windowsapps\\" in low) else ""


def pid_alive(pid: int) -> bool:
    """True when a process with this pid runs. Never signals it: on Windows os.kill(pid, 0)
    would terminate the process, so Windows asks OpenProcess and GetExitCodeProcess."""
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return ctypes.GetLastError() == 5  # access denied: it exists
        try:
            code = ctypes.c_ulong()
            return bool(k32.GetExitCodeProcess(h, ctypes.byref(code))) and code.value == 259  # STILL_ACTIVE
        finally:
            k32.CloseHandle(h)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def take_lock(d: str) -> tuple[bool, str]:
    """One stamp per worktree (observation 0816): `<git dir>/gatewarden/stamp.lock` holds the
    running stamp's pid. A live holder refuses the second run; a dead holder's lock is taken over."""
    lock = os.path.join(d, "stamp.lock")
    mine = json.dumps({"pid": os.getpid(), "started": time.time()})
    for _ in range(2):
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            try:
                held = json.load(open(lock, encoding="utf-8"))
                pid = int(held.get("pid", 0))
            except (OSError, ValueError, AttributeError):
                held, pid = {}, 0
            if pid and pid_alive(pid):
                since = time.strftime("%H:%M:%S", time.localtime(float(held.get("started") or 0)))
                return False, (f"ci_stamp: a stamp is already running in this worktree (pid {pid}, since "
                               f"{since}); a second run would share ci-last.log and spoil both. Wait for "
                               f"it to end, or read its log: {os.path.join(d, 'ci-last.log')}")
            try:
                os.remove(lock)  # the holder died: take over
            except OSError:
                pass
            continue
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(mine)
        return True, lock
    return False, f"ci_stamp: could not take the stamp lock {lock}"


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="ci_stamp.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--repo", default=".")
    r.add_argument("--excluded", action="append", default=[], metavar="NAME: REASON",
                   help="a check the local run skips on purpose; repeat; recorded in the stamp")
    r.add_argument("--step", action="append", default=[], metavar="COMMAND LINE",
                   help="one CI step, split like a shell line (no shell); repeat, in order")
    r.add_argument("--runs", type=int, default=1,
                   help="run every step N times; stamp only when every run passes (a flaky check)")
    r.add_argument("--workflow", metavar="FILE",
                   help="the CI workflow this run stands in for; its `run:` steps are counted into the stamp")
    r.add_argument("--covers", metavar="N|all",
                   help="how many of the workflow's run: steps this run covers (default: the step count; "
                        "`all` for a runner generated from the workflow)")
    r.add_argument("--step-timeout", type=float, default=STEP_TIMEOUT, metavar="SECONDS",
                   help=f"kill a step past this many seconds and fail the run (default {STEP_TIMEOUT}; 0 = none)")
    r.add_argument("--quiet", action="store_true",
                   help="print the one-line verdict only; the full log stays in ci-last.log")
    r.add_argument("command", nargs=argparse.REMAINDER)
    r.add_argument("--no-ci", action="store_true",
                   help="the repo has no CI: run the gate's baseline checks instead of steps (observation 0455)")
    s = sub.add_parser("show")
    s.add_argument("--repo", default=".")
    b = sub.add_parser("baseline", help="the --no-ci checks alone; writes no stamp")
    b.add_argument("--repo", default=".")
    a = ap.parse_args(argv)
    if a.cmd == "baseline":
        return baseline(a.repo)
    d = os.path.join(hl.run_git(a.repo, "rev-parse", "--absolute-git-dir"), "gatewarden")
    path = os.path.join(d, "ci-pass.json")
    if a.cmd == "show":
        try:
            print(open(path, encoding="utf-8").read())
            return 0
        except OSError:
            print("no CI stamp", file=sys.stderr)
            return 1
    cmd = a.command[1:] if a.command[:1] == ["--"] else a.command
    bent = msys_mangled(cmd + a.step)
    if bent:
        print(f"ci_stamp: `{bent}` looks rewritten by Git Bash's path conversion (a drive path turned into "
              "`X;C:\\...`), so the step would not start. Put MSYS_NO_PATHCONV=1 in front of the call, and "
              "write ci_stamp.py's own path in Windows form (C:/...), or run it from PowerShell.",
              file=sys.stderr)
        return 2
    steps = ([cmd] if cmd else []) + [split_step(s) for s in a.step]
    steps = [s for s in steps if s]
    if a.no_ci:
        if steps:
            print("ci_stamp: --no-ci runs the gate's own baseline; give no steps with it", file=sys.stderr)
            return 2
        found = ci_files(a.repo)
        if found:
            print(f"ci_stamp: --no-ci refused: this repo has CI ({', '.join(found[:3])}); run that CI",
                  file=sys.stderr)
            return 2
        steps = [[sys.executable, os.path.abspath(__file__), "baseline", "--repo", os.path.abspath(a.repo)]]
    if not steps:
        print("ci_stamp: give the CI command after --, or each step with --step", file=sys.stderr)
        return 2
    for s in steps:
        shim = wsl_shim(s[0])
        if shim:
            print(f"ci_stamp: `{s[0]}` resolves to {shim}, the WSL launcher, not Git Bash. Give each CI "
                  "step with --step \"<command>\" (no shell wrapper), or name Git Bash by its full path.",
                  file=sys.stderr)
            return 2
    try:
        workflow = workflow_cover(a.repo, a.workflow, a.covers, len(steps))
    except (OSError, ValueError) as exc:
        print(f"ci_stamp: --workflow/--covers could not be read ({exc})", file=sys.stderr)
        return 2
    dirty = hl.run_git(a.repo, "status", "--porcelain", "--untracked-files=no")
    if dirty:
        same, real = stat_only(a.repo, dirty)
        if same and not real:
            shown = " ".join(same[:10]) + (f" (and {len(same) - 10} more)" if len(same) > 10 else "")
            print(f"ci_stamp: the tree reads dirty, but all {len(same)} listed file(s) match their committed "
                  "content: only git's stat cache is stale (a tool rewrote them unchanged). "
                  f"`git add -- {shown}` refreshes the entries and stages no change; then run again.",
                  file=sys.stderr)
            return 2
        print("ci_stamp: the tree has uncommitted changes; commit first so the stamp names a commit",
              file=sys.stderr)
        return 2
    os.makedirs(d, exist_ok=True)
    ok, lock = take_lock(d)
    if not ok:
        print(lock, file=sys.stderr)
        return 2
    try:
        return _run(a, d, path, steps, workflow)
    finally:
        try:
            os.remove(lock)
        except OSError:
            pass


def _run(a, d: str, path: str, steps: list[list[str]], workflow) -> int:
    head = hl.run_git(a.repo, "rev-parse", "HEAD")
    started = time.time()
    log = os.path.join(d, "ci-last.log")
    # A no-window child that inherits an invalid stdin handle dies with WinError 6 in any
    # grandchild it spawns, so stdin is always the null device. PYTHONUTF8=1 stops Windows'
    # cp1252 default from failing a UTF-8 read that passes on a Linux runner. PYTHONUNBUFFERED=1 puts a
    # Python step's lines in the log as it prints them.
    # GATEWARDEN_TEST_RUN=1 tells a step's scripts they run under a stamp: a script that changes live
    # OS state (a scheduled task) refuses while it is set (observation 0808).
    env = dict(os.environ, PYTHONUTF8="1", PYTHONUNBUFFERED="1", GATEWARDEN_TEST_RUN="1")
    runs = max(1, a.runs)
    returncode, closing = 0, set()
    with open(log, "wb") as out:
        for n in range(runs):
            for s in steps:
                if len(steps) > 1 or runs > 1:
                    out.write(f"== ci_stamp: run {n + 1}/{runs}: {' '.join(s)}\n".encode())
                    out.flush()
                begun = time.monotonic()
                try:
                    returncode = run_step([resolve_exe(s[0], a.repo), *s[1:]], a.repo, out, env,
                                          a.step_timeout)
                except OSError as exc:
                    out.write(f"ci_stamp: could not start `{s[0]}` ({exc})\n".encode())
                    out.flush()
                    returncode = 127
                closing.add(close_step(log, out, s, returncode, time.monotonic() - begun))
                if returncode != 0:
                    break
            if returncode != 0:
                break
    text = open(log, "rb").read().decode("utf-8", errors="replace")
    if not a.quiet:
        _echo(sys.stdout, text)
    # The closing lines quote a step's command; what the steps said is read without them.
    text = "\n".join("" if ln in closing else ln for ln in text.splitlines())
    if returncode != 0:
        why = f" (a step passed its {a.step_timeout:g} s deadline)" if returncode == 124 else ""
        verdict(log, f"failed (exit {returncode}){why}; no stamp written")
        if a.quiet:
            print(f"ci_stamp: CI failed (exit {returncode}); no stamp written; log: {log}", file=sys.stderr)
            return returncode
        tail = "\n".join(text.rstrip("\n").splitlines()[-TAIL_LINES:])
        _echo(sys.stderr, f"ci_stamp: last {TAIL_LINES} lines of the run (full log: {log}):\n{tail}\n")
        print(f"ci_stamp: CI failed (exit {returncode}){why}; no stamp written", file=sys.stderr)
        return returncode
    if hl.run_git(a.repo, "rev-parse", "HEAD") != head:
        verdict(log, "refused: HEAD moved during the run; no stamp written")
        print("ci_stamp: HEAD moved during the run; no stamp written", file=sys.stderr)
        return 2
    missing = missing_tools(text)
    if missing and not a.excluded:
        lines = text.splitlines()
        where = [next((str(i + 1) for i, ln in enumerate(lines) if m in ln), "?") for m in missing[:5]]
        verdict(log, "refused: exit 0, but the log says a check did not run (log line "
                + ", ".join(where) + "); no stamp written")
        _echo(sys.stderr, "ci_stamp: the run exited 0, but its log says a check did not run:\n  "
              + "\n  ".join(f"line {w}: {m}" for w, m in zip(where, missing[:5]))
              + "\nA skipped check is not a pass; no stamp written. Install the tool, or name the check with "
              "--excluded \"NAME: REASON\" so the stamp says partial. If a line is text a test printed (a "
              "fixture's own output), not a tool the run needed, report it as a gatewarden false match.\n")
        return 3
    # The run's own record (observation 0780): the --step list when there are several, the step lines the
    # log prints, and the skipped or not-run steps among them.
    own = [" ".join(s) for s in steps] if len(steps) > 1 else []
    out_ran, skipped = step_record(text)
    ran = own or out_ran
    stated = workflow
    workflow, source = record_cover(workflow, own, out_ran, skipped)
    partial = bool(a.excluded or skipped)
    stamp = {
        "head": head, "passed_at": time.time(), "seconds": round(time.time() - started, 1),
        "command_sha256": hashlib.sha256(" && ".join(" ".join(s) for s in steps).encode()).hexdigest()[:16],
        "runs": runs, "excluded": a.excluded, "partial": partial,
        "steps_ran": ran, "steps_skipped": skipped}
    if a.no_ci:
        stamp["no_ci"] = True
    if workflow:
        stamp.update(workflow=workflow[0], workflow_steps=workflow[1], steps_covered=workflow[2],
                     covers_source=source)
        if stated and stated[2] != workflow[2]:
            stamp["steps_covered_stated"] = stated[2]
    hl.write_json_atomic(path, hl.sign_stamp("ci-pass", stamp))  # signed: the gate refuses an unsigned one (R6)
    record = ""
    if ran:
        record += f"; ran {len(ran)} step{'s' if len(ran) != 1 else ''}: {name_list(ran)}"
    if skipped:
        record += f"; skipped or not run {len(skipped)}: {name_list(skipped)}"
    cover = ""
    if workflow:
        cover = f"; covers {workflow[2]} of {workflow[1]} run: steps in {workflow[0]}"
        if source == "caller":
            cover += ", as stated by caller (the run printed no step record)"
        elif stated and stated[2] != workflow[2]:
            cover += f", computed from the run's record (caller stated {stated[2]})"
    verdict(log, f"passed for {head[:12]}; stamp written" + (" (PARTIAL)" if partial else "") + record + cover)
    print(f"ci_stamp: {'no-CI baseline' if a.no_ci else 'CI'} passed for {head[:12]}" + (f" ({runs} runs)" if runs > 1 else "") + "; stamp written"
          + record + cover + (" (PARTIAL: " + "; ".join(a.excluded + [f"{n}: skipped in the run" for n in skipped])
                              + ")" if a.quiet and partial else ""))
    if not a.quiet:
        for item in a.excluded:
            print(f"ci_stamp: PARTIAL stamp, not run locally: {item}")
        for name in skipped:
            print(f"ci_stamp: PARTIAL stamp, skipped or not run in this run: {name}")
    return 0


RUN_STEP = re.compile(r"^\s*(?:-\s+)?run\s*:", re.M)


def workflow_cover(repo: str, wf: str | None, covers: str | None, n_steps: int) -> tuple | None:
    """(workflow path as given, its run: step count, steps this run covers), or None without
    --workflow (B6, observation 0367). Raises ValueError for a workflow file that cannot be read."""
    if not wf:
        return None
    full = wf if os.path.isabs(wf) else os.path.join(repo, wf)
    with open(full, encoding="utf-8", errors="replace") as fh:
        total = len(RUN_STEP.findall(fh.read()))
    if covers is None:
        covered = n_steps
    elif covers.strip().lower() == "all":
        covered = total
    else:
        covered = int(covers)
    return wf.replace("\\", "/"), total, covered


def _echo(stream, text: str) -> None:
    """Write text without failing on a console code page that cannot encode it. Token shapes and
    URL credentials are masked: the echo reaches the transcript (K7-4-12); ci-last.log keeps the raw run."""
    text = hl.mask(text)
    buf = getattr(stream, "buffer", None)
    if buf is not None:
        stream.flush()
        buf.write(text.encode(stream.encoding or "utf-8", errors="replace"))
        buf.flush()
    else:
        stream.write(text)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
