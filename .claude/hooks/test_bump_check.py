#!/usr/bin/env python3
"""Unit tests for bump-check.py: what it says after a commit, and that a timeout is never silent.

The gate is a stand-in: a small tools/build.py in a temp project prints what the case needs.
Run:  python -m unittest discover -s .claude/hooks -p "test_*.py"
"""
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

HOOK = Path(__file__).resolve().parent / "bump-check.py"
spec = importlib.util.spec_from_file_location("bump_check", HOOK)
bump_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bump_check)


class BumpCheck(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def gate(self, printed="", rc=0):
        (self.root / "tools").mkdir(exist_ok=True)
        (self.root / "tools" / "build.py").write_text(
            f"import sys\nsys.stdout.reconfigure(encoding='utf-8')\nprint({printed!r})\nsys.exit({rc})\n",
            encoding="utf-8")

    def go(self, stdin="{}", **patches):
        out = io.StringIO()
        with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self.root)}), \
                mock.patch.object(sys, "stdin", io.StringIO(stdin)), redirect_stdout(out):
            if patches:
                with mock.patch.object(bump_check.subprocess, "run", **patches) as run:
                    rc = bump_check.main()
                self.run_kwargs = run.call_args.kwargs
            else:
                rc = bump_check.main()
        self.assertEqual(rc, 0)   # a PostToolUse nudge never fails the call
        text = out.getvalue().strip()
        return json.loads(text)["systemMessage"] if text else ""

    def test_a_clean_gate_says_nothing(self):
        self.gate("check: clean")
        self.assertEqual(self.go(), "")

    def test_no_build_script_says_nothing(self):
        self.assertEqual(self.go(), "")

    def test_each_bump_line_is_named(self):
        self.gate("  ⚠ pack bump needed: warden — content moved\n"
                  "  ⚠ pack bump needed: scribe — content moved\n"
                  "  ⚠ member bump needed: revenantworks-warden-keywarden — content moved")
        self.assertEqual(self.go(), "claude-skills: pack bump needed: warden · pack bump needed: scribe · "
                                    "member bump needed: keywarden")

    def test_a_red_gate_is_flagged(self):
        self.gate("1 problem", rc=1)
        self.assertIn("NOT clean", self.go())

    def test_a_payload_that_is_not_json_still_checks(self):
        self.gate("⚠ pack bump needed: warden — content moved")
        self.assertIn("pack bump needed: warden", self.go(stdin="not json"))

    def test_a_timeout_says_so_in_one_line(self):
        self.gate()
        said = self.go(side_effect=subprocess.TimeoutExpired("build.py", 60))
        self.assertIn("did not finish", said)
        self.assertIn("python tools/build.py --check", said)
        self.assertNotIn("\n", said)

    def test_the_gate_gets_sixty_seconds(self):
        self.gate()
        self.go(return_value=subprocess.CompletedProcess([], 0, "", ""))
        self.assertEqual(self.run_kwargs["timeout"], 60)

    def test_a_gate_that_cannot_start_says_nothing(self):
        self.gate()
        self.assertEqual(self.go(side_effect=OSError("no python")), "")


if __name__ == "__main__":
    unittest.main()
