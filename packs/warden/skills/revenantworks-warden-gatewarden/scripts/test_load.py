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

import _load  # noqa: E402
import hooklib  # noqa: E402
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

    def test_other_commands_are_not_retried(self):
        with self.assertRaises(subprocess.CalledProcessError):
            self.run_git("rev-parse", "--verify", "no-such-ref")
        self.sleep.assert_not_called()


if __name__ == "__main__":
    unittest.main()
