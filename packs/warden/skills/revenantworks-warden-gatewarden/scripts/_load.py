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
   (test_time_budget_fails_closed_on_a_push_line). A hook run in the test process gets an hour from
   its runner (_inproc.py), so budget_env is called only where a hook is started as a process.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from _scratch import force_rmtree

TEST_BUDGET = "50"
CLONE_TRIES = 4
CLONE_BACKOFF = (0.5, 1.0, 2.0)
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def sed_sandbox_works() -> bool:
    """Whether the sed on PATH is a GNU sed that takes --sandbox (observation 0894)."""
    sed = shutil.which("sed")
    if not sed:
        return False
    try:
        p = subprocess.run([sed, "--sandbox", "-e", "s/a/b/"], input="a\n", capture_output=True, text=True,
                           timeout=10, creationflags=NO_WINDOW)
    except (OSError, subprocess.SubprocessError):
        return False
    return p.returncode == 0 and p.stdout == "b\n"


def budget_env(env: dict) -> dict:
    """env with GATEWARDEN_BUDGET defaulted to TEST_BUDGET (a value the case set wins)."""
    env.setdefault("GATEWARDEN_BUDGET", TEST_BUDGET)
    return env


def _listing(folder: str) -> list:
    """(path, size, time written) of every file below folder."""
    return sorted((str(p), p.stat().st_size, p.stat().st_mtime_ns) for p in Path(folder).rglob("*") if p.is_file())


def make_template(cls, build) -> None:
    """From setUpClass: build(folder) makes the git fixture once for the class, each test works on its own
    copy (copy_template), and the class fails when a test wrote to the template (observation 0725)."""
    cls.template = tempfile.mkdtemp(prefix="gw-template-")
    cls.addClassCleanup(force_rmtree, cls.template)
    build(cls.template)
    before = _listing(cls.template)

    def untouched():
        if _listing(cls.template) != before:
            raise AssertionError(f"a test of {cls.__name__} wrote to the shared fixture template")
    cls.addClassCleanup(untouched)


def copy_template(template: str, prefix: str) -> str:
    """A fresh copy of the template beside it. The paths work/.git/config holds (the remote, insteadOf,
    core.hooksPath) are moved to the copy: both folders have one parent, so only the name differs."""
    tmp = tempfile.mkdtemp(prefix=prefix, dir=os.path.dirname(template))
    shutil.copytree(template, tmp, dirs_exist_ok=True)
    config = Path(tmp, "work", ".git", "config")
    text = config.read_text(encoding="utf-8")
    config.write_text(text.replace(os.path.basename(template), os.path.basename(tmp)), encoding="utf-8")
    return tmp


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
