#!/usr/bin/env python3
"""Tests for _load.py, the suites' load tolerance (stdlib unittest).

The helpers loosen the tests only: the gate's shipped budget stays 20 s, a value a case sets
still wins, and a clone that keeps failing still fails.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "hooks"))

import _inproc  # noqa: E402
import _load  # noqa: E402
import hooklib  # noqa: E402
import test_hooks  # noqa: E402
import test_hooks_public_branch  # noqa: E402
from _scratch import force_rmtree  # noqa: E402

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
G = "g" + "it"


class BudgetEnvTests(unittest.TestCase):
    def test_the_shipped_budget_is_unchanged(self):
        self.assertEqual(hooklib.BUDGET, 20.0)

    def test_a_case_budget_wins_and_a_missing_one_gets_the_test_allowance(self):
        self.assertEqual(_load.budget_env({"GATEWARDEN_BUDGET": "0.05"})["GATEWARDEN_BUDGET"], "0.05")
        self.assertEqual(_load.budget_env({})["GATEWARDEN_BUDGET"], _load.TEST_BUDGET)
        self.assertLess(float(_load.TEST_BUDGET), 60)  # under the 60 s kill every spawn uses


PRINT_BUDGET = """import os, sys
sys.stdout.write(os.environ.get("GATEWARDEN_BUDGET", "none"))
"""

# Two hooks held past their budget: one never asks for the time (the backstop's case), one does.
HELD = """import sys, time
sys.path.insert(0, {hooks!r})
import hooklib as hl
hl.start_budget("held", "held.", lambda: True)
time.sleep(1.2)
{after}
sys.exit(0)
"""

HELD_CHILD = """import sys, unittest
from pathlib import Path
sys.path.insert(0, {here!r})
import _inproc
_inproc.HOOKS = Path({hooks!r})

class Held(unittest.TestCase):
    def test_1_backstop(self):
        _inproc.run_hook("held_silent.py", "", {{"GATEWARDEN_BUDGET": "0.2", "GATEWARDEN_STATE": {state!r}}})
    def test_2_check(self):
        _inproc.run_hook("held_asking.py", "", {{"GATEWARDEN_BUDGET": "0.2", "GATEWARDEN_STATE": {state!r}}})
    def test_3_next_case(self):
        self.assertEqual(_inproc.run_hook("quick.py", "", {{}})[1], "3600")

unittest.main(verbosity=2)
"""


class InProcessBudgetTests(unittest.TestCase):
    """A loaded machine cannot kill a hook run in the test process (observation 0725)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="gw-load-")
        self.addCleanup(force_rmtree, self.tmp)

    def hook(self, name, text):
        Path(self.tmp, name).write_text(text, encoding="utf-8")

    @unittest.skipIf(os.environ.get("GATEWARDEN_TEST_SUBPROCESS") == "1", "every case is its own process here")
    def test_both_helpers_leave_an_in_process_hook_its_hour(self):
        self.hook("push_gate.py", PRINT_BUDGET)
        branch = test_hooks_public_branch.PublicBranchBase()
        branch.state, branch.mode, branch.gh, branch.work = self.tmp, "guard", "none", self.tmp
        branch.ssh = "none"
        with mock.patch.object(_inproc, "HOOKS", Path(self.tmp)):
            self.assertEqual(test_hooks.run_hook("push_gate.py", {})[1], "3600")
            self.assertEqual(branch.run_hook("ls")[1], "3600")

    def test_a_hook_past_its_budget_fails_its_own_case_and_the_next_one_runs(self):
        self.hook("held_silent.py", HELD.format(hooks=str(HERE / "hooks"), after=""))
        self.hook("held_asking.py", HELD.format(hooks=str(HERE / "hooks"), after="hl.check_budget()"))
        self.hook("quick.py", PRINT_BUDGET)
        self.hook("child.py", HELD_CHILD.format(here=str(HERE), hooks=self.tmp, state=self.tmp))
        p = subprocess.run([sys.executable, os.path.join(self.tmp, "child.py")], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60, creationflags=NO_WINDOW,
                           stdin=subprocess.DEVNULL)
        self.assertIn("Ran 3 tests", p.stderr, f"exit {p.returncode}")
        self.assertIn("failures=2", p.stderr)
        self.assertEqual(p.returncode, 1, p.stderr)
        for name in ("held_silent.py", "held_asking.py"):
            self.assertIn(f"{name} ran past its 0.2 s budget in the test process", p.stderr)


class FixtureTemplateTests(unittest.TestCase):
    """One git fixture for the class, one copy for each test (observation 0725)."""

    def run_class(self, body):
        """(result, template) of a class of one test, body(test), over a small stand-in fixture."""
        class Shared(unittest.TestCase):
            @staticmethod
            def build(tmp):
                Path(tmp, "work", ".git").mkdir(parents=True)
                Path(tmp, "work", ".git", "config").write_text(f"url = {tmp}/remote.git\n", encoding="utf-8")

            @classmethod
            def setUpClass(cls):
                _load.make_template(cls, cls.build)

            def test_it(self):
                body(self)
        result = unittest.TestResult()
        unittest.defaultTestLoader.loadTestsFromTestCase(Shared).run(result)
        return result, getattr(Shared, "template", "")

    def test_a_write_to_the_template_fails_the_class(self):
        result, template = self.run_class(lambda t: Path(t.template, "work", "new.txt").write_text("x", encoding="utf-8"))
        self.assertEqual((result.testsRun, len(result.errors)), (1, 1), result.errors)
        self.assertIn("a test of Shared wrote to the shared fixture template", result.errors[0][1])
        self.assertFalse(os.path.exists(template), "the template is removed after a fault too")

    def test_a_copy_names_itself_and_leaves_the_template_alone(self):
        seen = []

        def body(t):
            tmp = _load.copy_template(t.template, "gw-copy-")
            self.addCleanup(force_rmtree, tmp)
            Path(tmp, "work", "new.txt").write_text("x", encoding="utf-8")
            seen.append((tmp, Path(tmp, "work", ".git", "config").read_text(encoding="utf-8")))
        result, template = self.run_class(body)
        self.assertTrue(result.wasSuccessful(), result.errors + result.failures)
        tmp, config = seen[0]
        self.assertIn(os.path.basename(tmp), config)
        self.assertNotIn(os.path.basename(template), config)
        self.assertFalse(os.path.exists(template))


class CloneRetryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="gw-load-")
        self.addCleanup(force_rmtree, self.tmp)
        self.sleep = mock.patch.object(_load.time, "sleep").start()
        self.addCleanup(mock.patch.stopall)

    def run_git(self, *args):
        return _load.run_git([G, *args], self.tmp, capture_output=True, text=True,
                             creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)

    def test_a_clone_that_keeps_failing_still_raises(self):
        # positive control: a real fault stays red after the retries
        with self.assertRaises(subprocess.CalledProcessError) as cm:
            self.run_git("clone", os.path.join(self.tmp, "missing.git"), os.path.join(self.tmp, "w"))
        self.assertEqual(cm.exception.returncode, 128)
        self.assertEqual(self.sleep.call_count, _load.CLONE_TRIES - 1)

    def test_a_transient_128_is_retried_and_the_half_made_target_cleared(self):
        remote = os.path.join(self.tmp, "remote.git")
        self.run_git("init", "--bare", remote)
        target = os.path.join(self.tmp, "w")
        real = subprocess.run
        calls = []

        def flaky(argv, *a, **kw):
            calls.append(argv)
            if len(calls) == 1:
                os.makedirs(target)
                Path(target, "partial").write_text("x")
                return subprocess.CompletedProcess(argv, 128, "", "fatal: load")
            return real(argv, *a, **kw)

        with mock.patch.object(_load.subprocess, "run", flaky):
            self.run_git("clone", remote, target)
        self.assertEqual(len(calls), 2)
        self.assertFalse(Path(target, "partial").exists())
        self.assertTrue(Path(target, ".git").is_dir())

    def test_a_target_that_was_there_before_is_never_removed(self):
        keep = Path(self.tmp, "w", "keep.txt")
        keep.parent.mkdir()
        keep.write_text("x")
        for args in ((), ("-b", "main")):
            with self.assertRaises(subprocess.CalledProcessError):
                self.run_git("clone", *args, os.path.join(self.tmp, "missing.git"), str(keep.parent))
            self.assertTrue(keep.exists(), args)

    def test_an_option_value_is_never_taken_for_the_target(self):
        self.assertEqual(_load._clone_target(["clone", "-b", "main", "src", "dst"]), "dst")

    def test_other_commands_are_not_retried(self):
        with self.assertRaises(subprocess.CalledProcessError):
            self.run_git("rev-parse", "--verify", "no-such-ref")
        self.sleep.assert_not_called()


if __name__ == "__main__":
    unittest.main()
