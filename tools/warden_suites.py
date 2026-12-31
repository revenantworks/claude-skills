#!/usr/bin/env python3
"""claude-skills — warden_suites: run every warden member's script suite locally.

    python tools/warden_suites.py [--jobs N] [--shards N] [--split-over SECONDS]

The local twin of the warden-ci workflow (observation 0372). Each suite runs from its own
`scripts` folder: packs/warden has no __init__.py, so a discover from the pack root finds
0 tests and exits 0. A suite that fails, or that ran 0 tests, fails the run, and so does
finding no suite at all. Every suite runs and reports; the line per member is
`<member>: <n> tests, <f> failures, exit <rc>`. The closing lines are unittest-shaped
totals over every suite (`Ran <sum> tests`, then `OK` or `FAILED (...)`), so a reader that
takes the last `Ran N` line (ci_local) gets the whole count, not the last suite's.

Speed: the suites run in parallel, one windowless process each (--jobs, default the cpu
count; --jobs 1 runs them one after another). A member whose tests are estimated to cost
more than --split-over seconds (default 60; gatewarden's push-gate tests spawn git, bash and
python, about 650 s serial) is split by test id into one process per --split-over seconds
of cost, at most --shards (default 12), balanced by the measured per-class cost in COST.
A member whose test listing fails (an import error) runs unsplit, so the error prints as it
always did. --shards 1 never splits. Output stays in member order whatever finishes first.

Exit 0 when every suite ran tests and passed, 1 otherwise.
Stdlib only. Run from anywhere; paths resolve from this file.
"""
from __future__ import annotations

import argparse
import math
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "packs" / "warden" / "skills"
RAN = re.compile(r"(?m)^Ran (\d+) tests?\b")
FAILED = re.compile(r"(?m)^FAILED \(([^)]*)\)")

# Measured seconds per test, by "<module>.<Class>" (all three members, 2026-12-31,
# `unittest --durations 0`, modules run side by side, so
# the figures are inflated alike). A class not listed costs DEFAULT_COST. Only the balance
# between shards reads these; a stale figure costs speed, never a test.
COST: dict[str, float] = {
    # gatewarden
    "test_perm_attack.AttackTests": 8.4,  # 18 tests, 151 s
    "test_hooks_stamp_sign.StampSignTests": 8.2,  # 12 tests, 98 s
    "test_perm_audit.NoFalseAllowTests": 4.2,  # 19 tests, 80 s
    "test_perm_audit.RuleFormTests": 2.8,  # 28 tests, 77 s
    "test_hooks.HookBacklogStampTests": 7.7,  # 10 tests, 77 s
    "test_hooks.PushGateBypassTests": 3.9,  # 20 tests, 77 s
    "test_outbound_text_guard.OutboundTextGuardTests": 3.7,  # 17 tests, 63 s
    "test_hooks.PushGateTests": 1.7,  # 35 tests, 61 s
    "test_hooks_shapes.GW2Candidates": 3.9,  # 15 tests, 58 s
    "test_hooks_shapes.GW2Literal": 3.6,  # 16 tests, 58 s
    "test_hooks_shapes.GW2": 3.8,  # 15 tests, 57 s
    "test_hooks_public_branch.PublicBranchGuardTests": 2.4,  # 21 tests, 51 s
    "test_hooks.CiStampTests": 2.2,  # 22 tests, 49 s
    "test_hooks.CiStampZeroCountNoCiTests": 5.1,  # 9 tests, 46 s
    "test_hooks_shapes.GW3ConfigWrites": 2.6,  # 17 tests, 44 s
    "test_hooks.VerifierPushTests": 3.8,  # 11 tests, 41 s
    "test_perm_audit.AuditTests": 1.3,  # 31 tests, 41 s
    "test_hooks.CiStampObs0780Tests": 4.6,  # 7 tests, 32 s
    "test_hooks_shell_reading.PushGateReadsTheLine": 3.2,  # 9 tests, 29 s
    "test_hooks_shapes.GW2ConfigWrites": 3.5,  # 7 tests, 25 s
    "test_cap_review.EventLogTests": 1.9,  # 13 tests, 24 s
    "test_hooks.PushConfigAtInstallDefaultTests": 3.9,  # 6 tests, 23 s
    "test_hooks_shapes.B5": 2.9,  # 8 tests, 23 s
    "test_hooks_public_branch.HostAliasTests": 2.8,  # 8 tests, 22 s
    "test_hooks_push_words.SearchPatternPasses": 2.5,  # 9 tests, 22 s
    "test_perm_audit.HardenTests": 1.7,  # 13 tests, 22 s
    "test_perm_friction.FrictionTests": 0.7,  # 31 tests, 21 s
    "test_hooks.K8w3bPushTests": 2.6,  # 8 tests, 20 s
    "test_hooks_push_words.HiddenInvocationsRefused": 2.4,  # 8 tests, 19 s
    "test_hooks_shapes.B5env": 3.2,  # 6 tests, 19 s
    "test_cap_review.ClassifierTests": 2.1,  # 9 tests, 19 s
    "test_hooks_shell_reading.OtherHooksReadTheLine": 2.9,  # 6 tests, 18 s
    "test_hooks_shapes.B5redirect": 2.9,  # 6 tests, 18 s
    "test_hooks_run_forms.WordsInFront": 3.5,  # 5 tests, 17 s
    "test_hooks_run_forms.ScriptOnStandardInput": 3.2,  # 5 tests, 16 s
    "test_hooks_push_words.PowerShellFileLoop": 2.7,  # 6 tests, 16 s
    "test_hooks_run_forms.PowerShellForms": 3.7,  # 4 tests, 15 s
    "test_install_hooks.DirectionTests": 1.8,  # 8 tests, 15 s
    "test_hooks_shapes.B3": 2.8,  # 5 tests, 14 s
    "test_hooks_false_refusals.AssignmentValue": 4.4,  # 3 tests, 13 s
    "test_hooks_push_words.SearchOutputReadPasses": 2.5,  # 5 tests, 13 s
    "test_hooks_push_words.SearchOutputRunRefused": 2.5,  # 5 tests, 13 s
    "test_hooks_push_fp.GuardScriptPush": 3.1,  # 4 tests, 13 s
    "test_hooks_shapes.CasePattern0392": 2.5,  # 5 tests, 12 s
    "test_hooks_run_forms.TextThatNeverShows": 2.9,  # 4 tests, 12 s
    "test_hooks_shapes.B2": 1.9,  # 6 tests, 12 s
    "test_hooks_shapes.B9": 3.8,  # 3 tests, 11 s
    "test_hooks_shapes.ScriptInAGroup": 2.8,  # 4 tests, 11 s
    "test_hooks_run_forms.ScriptReadIntoATextThatRuns": 3.7,  # 3 tests, 11 s
    "test_hooks_shapes.B1": 2.2,  # 5 tests, 11 s
    "test_hooks_public_branch.PublicBranchModeTests": 2.2,  # 5 tests, 11 s
    "test_hooks_work_guard.UnfinishedCheckTests": 2.6,  # 4 tests, 10 s
    "test_hooks_push_words.FeederControlsPass": 3.4,  # 3 tests, 10 s
    "test_hooks_shapes.CaseKeyword0392R1": 2.5,  # 4 tests, 10 s
    "test_hooks_push_words.SearcherTwinsRefused": 2.5,  # 4 tests, 10 s
    "test_hooks_public_branch.VisibilityLookupTests": 2.5,  # 4 tests, 10 s
    "test_hooks_push_words.RgPreRefused": 2.5,  # 4 tests, 10 s
    "test_hooks_shapes.GroupFedByAPipe": 2.4,  # 4 tests, 10 s
    "test_hooks_run_forms.RunTimeProgram": 3.2,  # 3 tests, 10 s
    "test_hooks_push_words.NamedFormsControls": 3.1,  # 3 tests, 9 s
    "test_hooks_shapes.B8": 2.3,  # 4 tests, 9 s
    "test_hooks_shapes.UntilParser0392": 2.3,  # 4 tests, 9 s
    "test_hooks_fail_closed.OutboundMissingListTests": 1.7,  # 5 tests, 8 s
    "test_hooks_still_refused.PushGateStillRefused": 4.2,  # 2 tests, 8 s
    "test_hooks_shapes.BlockComments0392": 2.8,  # 3 tests, 8 s
    "test_hooks_shapes.FileReadBeforeThePipeline": 2.6,  # 3 tests, 8 s
    "test_hooks_shapes.FP_D": 2.6,  # 3 tests, 8 s
    "test_hooks_push_fp.QuotedWordsInAssignment": 2.6,  # 3 tests, 8 s
    "test_hooks_push_fp.HeredocCommentGlob": 2.5,  # 3 tests, 8 s
    "test_hooks_shapes.ScriptBehindAnAssignment": 2.5,  # 3 tests, 8 s
    # shieldwarden
    "test_shield_scan.TestHistoryPlaces": 3.5,  # 17 tests, 60 s
    "test_shield_scan.TestInjectionAndControl": 2.4,  # 9 tests, 21 s
    "test_shield_scan.TestTree": 1.3,  # 16 tests, 21 s
    "test_shield_scan.TestEmitVerify": 2.0,  # 6 tests, 12 s
    "test_shield_scan.TestFilesNotRead": 1.7,  # 7 tests, 12 s
    "test_credentials.InventoryTests": 0.6,  # 19 tests, 11 s
    "test_shield_scan.TestExposure": 1.3,  # 8 tests, 10 s
    "test_rewrite_tools.WholeRewriteTests": 1.6,  # the whole file: 6 tests, 10 s
    "test_credentials.PreflightCheckTests": 0.4,  # 16 tests, 6 s
    "test_shield_scan.TestHistory": 1.7,  # 3 tests, 5 s
    # trustwarden
    "test_trust_vet.Rules": 0.8,  # 29 tests, 24 s
    "test_trust_vet.Revet": 1.9,  # 11 tests, 21 s
    "test_install_ways.InstallWays": 0.6,  # 19 tests, 12 s
    "test_trust_vet.HookReach": 0.3,  # 30 tests, 10 s
}
DEFAULT_COST = 0.2

# Child programs (run with `python -c` from the member's scripts folder).
LIST_IDS = r"""
import sys, unittest
def walk(s):
    for t in s:
        if isinstance(t, unittest.TestSuite):
            yield from walk(t)
        else:
            yield t
ids = [t.id() for t in walk(unittest.defaultTestLoader.discover(".", "test_*.py"))]
print("\n".join("ID:" + i for i in ids))
sys.exit(3 if any(i.startswith("unittest.") for i in ids) else 0)
"""
RUN_IDS = r"""
import sys, unittest
ids = [i for i in sys.stdin.read().split("\n") if i]
suite = unittest.defaultTestLoader.loadTestsFromNames(ids)
r = unittest.TextTestRunner(stream=sys.stderr, verbosity=1).run(suite)
if r.testsRun != len(ids):
    print(f"ran {r.testsRun} tests of {len(ids)}", file=sys.stderr)
    sys.exit(5 if not r.testsRun else 4)
sys.exit(0 if r.wasSuccessful() else 1)
"""


@dataclass
class Job:
    member: str
    label: str                 # the header line: member, plus "(shard i/n)" when split
    cwd: Path
    cmd: list[str]
    stdin: str | None = None
    expected: int | None = None    # test ids listed for this job, when they were listed


def ran_count(log: str) -> int:
    """The test total from unittest's last `Ran N tests` line, 0 when there is none."""
    found = RAN.findall(log)
    return int(found[-1]) if found else 0


FAILED_LINE = re.compile(r"^(?:(?:FAIL|ERROR): .+|\w+(?:Error|Exception)\b.*)$", re.M)


def tally(log: str) -> tuple[int, int]:
    """(tests ran, failures + errors) from unittest's closing lines; (0, 0) when absent."""
    bad = 0
    m = FAILED.findall(log)
    if m:
        bad = sum(int(n) for n in re.findall(r"\b(?<!expected )(?:failures|errors)=(\d+)", m[-1]))
    return ran_count(log), bad


def suites(skills: Path = SKILLS) -> list[Path]:
    """Every member scripts folder that holds a test_*.py, in name order."""
    return sorted(d for d in skills.glob("*/scripts") if any(d.glob("test_*.py")))


def weight(test_id: str) -> float:
    """Estimated seconds for one test id `<module>.<Class>.<method>`."""
    return COST.get(test_id.rsplit(".", 1)[0], DEFAULT_COST)


def balance(ids: list[tuple[str, float]], n: int) -> list[list[str]]:
    """Split (id, cost) pairs into at most n non-empty shards, heaviest first onto the
    lightest shard (longest-processing-time); each shard keeps discovery order."""
    n = max(1, min(n, len(ids)))
    order = {i: k for k, (i, _) in enumerate(ids)}
    loads, shards = [0.0] * n, [[] for _ in range(n)]
    for i, w in sorted(ids, key=lambda p: -p[1]):
        k = loads.index(min(loads))
        loads[k] += w
        shards[k].append(i)
    return [sorted(s, key=order.__getitem__) for s in shards if s]


def _run(cmd: list[str], cwd: Path, stdin: str | None = None) -> tuple[int, str]:
    """One plain windowless process; (exit code, stdout + stderr)."""
    kw = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
    r = subprocess.run(cmd, cwd=str(cwd), input=stdin if stdin is not None else "",
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env=dict(os.environ, PYTHONUTF8="1"), **kw)
    return r.returncode, r.stdout + r.stderr


def jobs_for(d: Path, shards: int, split_over: float) -> list[Job]:
    """One job for a member, or several when its estimated cost is over split_over."""
    member = d.parent.name
    whole = Job(member, member, d, [sys.executable, "-m", "unittest", "discover", "-p", "test_*.py"])
    if shards <= 1:
        return [whole]
    rc, out = _run([sys.executable, "-c", LIST_IDS], d)
    ids = [ln[3:].strip() for ln in out.splitlines() if ln.startswith("ID:")]
    if rc != 0 or not ids:
        return [whole]                     # an import error or no tests: report it unsplit
    costed = [(i, weight(i)) for i in ids]
    cost = sum(w for _, w in costed)
    if cost <= split_over:
        whole.expected = len(ids)
        return [whole]
    n = shards if split_over <= 0 else min(shards, math.ceil(cost / split_over))
    parts = balance(costed, n)
    return [Job(member, f"{member} (shard {k}/{len(parts)})", d,
                [sys.executable, "-c", RUN_IDS], "\n".join(p), len(p))
            for k, p in enumerate(parts, 1)]


def main(argv: list[str] | None = None, skills: Path = SKILLS) -> int:
    ap = argparse.ArgumentParser(prog="warden_suites.py", description=__doc__.split("\n\n")[0])
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 1,
                    help="processes at once (1 = one after another)")
    ap.add_argument("--shards", type=int, default=12,
                    help="most processes a heavy member splits into")
    ap.add_argument("--split-over", type=float, default=60.0, metavar="SECONDS",
                    help="split a member whose estimated cost is over this")
    a = ap.parse_args(sys.argv[1:] if argv is None else argv)
    if a.jobs < 1 or a.shards < 1:
        ap.error("--jobs and --shards must be at least 1")
    folders = suites(skills)
    if not folders:
        try:
            where = skills.resolve().relative_to(ROOT).as_posix()
        except ValueError:
            where = skills.name
        print(f"✗ no warden scripts folder holds test_*.py under {where}")
        return 1
    with ThreadPoolExecutor(max_workers=a.jobs) as pool:
        plans = list(pool.map(lambda d: jobs_for(d, a.shards, a.split_over), folders))
        jobs = [j for p in plans for j in p]
        results = list(pool.map(lambda j: _run(j.cmd, j.cwd, j.stdin), jobs))
    per: dict[str, list[int]] = {}           # member -> [ran, bad, worst rc, short jobs]
    named: list[str] = []                     # FAIL/ERROR headers and their exception lines
    for j, (rc, log) in zip(jobs, results):
        print(f"── {j.label}", flush=True)
        print(log.rstrip(), flush=True)
        ran, bad = tally(log)
        if rc != 0 and not bad:
            bad = 1                           # a crash with no FAILED line still counts
        short = j.expected is not None and ran != j.expected
        if short:                             # e.g. a test that os._exit(0)s mid-run
            print(f"✗ {j.label}: ran {ran} tests of {j.expected} listed")
            bad = max(bad, 1)
        if bad:
            named += [f"{j.label}: {ln[:200]}" for ln in FAILED_LINE.findall(log)]
        m = per.setdefault(j.member, [0, 0, 0, 0])
        m[0] += ran
        m[1] += bad
        m[2] = m[2] or rc
        m[3] += short
    status, summary = 0, []
    for d in folders:
        member = d.parent.name
        ran, bad, rc, short = per[member]
        if short:
            status = 1
        if rc != 0:
            print(f"✗ {member}: unittest exited {rc}")
            status = 1
        if ran == 0:
            print(f"✗ {member}: Ran 0 tests")
            status = 1
            bad = bad or 1
            per[member][1] = bad
        summary.append(f"{member}: {ran} tests, {bad} failures, exit {rc}")
    print("\n".join(summary))
    if named:  # ci_local keeps only a step's tail, so the names sit beside the summary
        print("failing tests:")
        print("\n".join(f"  {n}" for n in named[:12]))
    total = sum(v[0] for v in per.values())
    total_bad = sum(v[1] for v in per.values())
    print(f"\nRan {total} tests across {len(folders)} suites, {len(jobs)} processes\n")
    print(f"FAILED (failures={total_bad})" if status else "OK")
    return status


if __name__ == "__main__":
    sys.exit(main())
