"""Load tolerance for gatewarden's script suites (test helpers only, 2026-11-29).

Two failures showed up only when the suites ran beside other work on the machine, and passed
alone every time:

1. A temp `git clone` in a setUp exited 128. `clone_retry` retries a clone that exits 128 up
   to CLONE_TRIES times with a short backoff, clearing the half-made target first. A clone
   that keeps failing (a bad remote) still raises after the last try, so a real fault stays red.
2. A push-gate case ran past the gate's 20 s budget and failed closed. The shipped budget
   (hooklib.BUDGET) does not change. A hook the tests spawn as a process gets TEST_BUDGET
   seconds unless the case sets GATEWARDEN_BUDGET itself, under the 60 s kill the spawns use.
   The budget is tested on its own by the cases that set a tiny one
   (test_time_budget_fails_closed_on_a_push_line); the in-process runner (_inproc.py) already
   gives an hour for the same reason.
"""
from __future__ import annotations

import os
import subprocess
import time

from _scratch import force_rmtree

TEST_BUDGET = "50"
CLONE_TRIES = 4
CLONE_BACKOFF = (0.5, 1.0, 2.0)


def budget_env(env: dict) -> dict:
    """env with GATEWARDEN_BUDGET defaulted to TEST_BUDGET (a value the case set wins)."""
    env.setdefault("GATEWARDEN_BUDGET", TEST_BUDGET)
    return env


def _clone_target(args) -> str | None:
    """The folder a `clone <src> <dst>` writes, when the args name one."""
    if "clone" not in args:
        return None
    rest = [a for a in args[args.index("clone") + 1:] if not a.startswith("-")]
    return rest[1] if len(rest) >= 2 else None


def run_git(argv: list, cwd, **kw) -> subprocess.CompletedProcess:
    """subprocess.run(argv, cwd=cwd, check=True, **kw), retrying a `clone` that exits 128."""
    is_clone = "clone" in argv
    tries = CLONE_TRIES if is_clone else 1
    for attempt in range(tries):
        p = subprocess.run(argv, cwd=cwd, **kw)
        if p.returncode == 0 or not (is_clone and p.returncode == 128) or attempt == tries - 1:
            break
        target = _clone_target(argv)
        if target:
            force_rmtree(target if os.path.isabs(target) else os.path.join(str(cwd), target))
        time.sleep(CLONE_BACKOFF[min(attempt, len(CLONE_BACKOFF) - 1)])
    if p.returncode != 0:
        raise subprocess.CalledProcessError(p.returncode, argv, p.stdout, p.stderr)
    return p
