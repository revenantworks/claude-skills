"""Run a gatewarden hook script inside the test process (observation 0725).

A Python spawn per case made the hook suites the slowest part of local CI on Windows. This runs the hook
file as `__main__` with runpy after dropping every module loaded from hooks/, so each case starts from
fresh module state (hooklib's event, clock and read-file lists, push_gate's caches), exactly as a new
process would. stdin, stdout, stderr, argv and the environment are swapped for the call and restored.

Limits, kept as subprocess tests: anything that tests the time budget (it ends in os._exit, which has no
meaning here), and at least one smoke case per hook, so the real entry point is still proven.
The budget defaults to an hour here unless the case sets GATEWARDEN_BUDGET. A hook that runs past it
fails its own case, by name, and never ends the test run.
"""
from __future__ import annotations

import io
import json
import os
import runpy
import sys
import threading
import traceback
from pathlib import Path

HOOKS = Path(__file__).resolve().parent / "hooks"


_REAL_TIMER = threading.Timer
_TIMERS: list = []
_OVERRUN: list = []


class _Ended(BaseException):
    """os._exit inside an in-process hook. Not an Exception, so no crash path of a hook catches it."""


def _end(code: int) -> None:
    """os._exit while a hook runs here. Only hooklib's budget ends a hook this way."""
    _OVERRUN.append(code)
    raise _Ended(code)


class _RecordedTimer(_REAL_TIMER):
    """hooklib's budget backstop, a daemon Timer whose call ends in os._exit. Here it only records that
    the budget passed, so the case fails when the hook returns, and the run cancels it on return."""

    def __init__(self, interval, function, args=None, kwargs=None):
        super().__init__(interval, _OVERRUN.append, (interval,))
        _TIMERS.append(self)


def _drop_hook_modules() -> None:
    root = os.path.normcase(str(HOOKS))
    for name, mod in list(sys.modules.items()):
        path = getattr(mod, "__file__", None) or ""
        if path and os.path.normcase(os.path.abspath(path)).startswith(root):
            del sys.modules[name]


def run_hook(name: str, data: str, env: dict, argv: tuple = ()) -> tuple[int, str, str]:
    """(exit code, stdout, stderr) of hooks/<name> fed `data` on stdin under exactly `env`.
    Raises AssertionError when the hook ran past its time budget."""
    saved_env = dict(os.environ)
    saved = (sys.stdin, sys.stdout, sys.stderr, list(sys.argv), list(sys.path))
    out, err = io.StringIO(), io.StringIO()
    code, budget, real_exit = 0, "3600", os._exit
    _OVERRUN.clear()
    try:
        os.environ.clear()
        os.environ.update({k: v for k, v in env.items() if v is not None})
        budget = os.environ.setdefault("GATEWARDEN_BUDGET", budget)
        _drop_hook_modules()
        sys.path.insert(0, str(HOOKS))
        sys.stdin, sys.stdout, sys.stderr = io.StringIO(data), out, err
        sys.argv = [str(HOOKS / name), *argv]
        threading.Timer, os._exit = _RecordedTimer, _end  # a passed budget must not end the test run
        try:
            runpy.run_path(str(HOOKS / name), run_name="__main__")
        except SystemExit as exc:
            code = exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)
        except _Ended:
            pass  # reported below, once the process is as it was
        except Exception:
            err.write(traceback.format_exc())
            code = 1
    finally:
        threading.Timer, os._exit = _REAL_TIMER, real_exit
        while _TIMERS:
            _TIMERS.pop().cancel()
        sys.stdin, sys.stdout, sys.stderr, sys.argv, sys.path[:] = saved
        os.environ.clear()
        os.environ.update(saved_env)
        _drop_hook_modules()
    if _OVERRUN:
        raise AssertionError(f"{name} ran past its {budget} s budget in the test process\n{err.getvalue()}")
    return code, out.getvalue(), err.getvalue()


def run_event(name: str, event: dict, env: dict) -> tuple[int, str, str]:
    return run_hook(name, json.dumps(event), env)
