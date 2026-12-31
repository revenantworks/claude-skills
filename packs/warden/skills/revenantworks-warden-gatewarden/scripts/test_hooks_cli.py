#!/usr/bin/env python3
"""The hook files as commands: --help names an example, and a plain mistake ends in one clear line.

python -m unittest discover -s scripts -p "test_hooks_cli.py"
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOKS = Path(__file__).resolve().parent / "hooks"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class CommandLineTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="gw-cli-")
        self.addCleanup(self._tmp.cleanup)
        self.tmp = self._tmp.name

    def run_file(self, name, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GATEWARDEN_")}
        env.update({"GATEWARDEN_STATE": os.path.join(self.tmp, "state"), "GIT_CEILING_DIRECTORIES": self.tmp})
        p = subprocess.run([sys.executable, str(HOOKS / name), *args], capture_output=True, text=True, encoding="utf-8",
                           stdin=subprocess.DEVNULL, env=env, timeout=60, creationflags=NO_WINDOW)
        return p.returncode, p.stdout, p.stderr

    def test_help_shows_an_example(self):
        for path in sorted(HOOKS.glob("*.py")):
            if path.name == "hooklib.py":  # a library, never started
                continue
            with self.subTest(path.name):
                code, out, err = self.run_file(path.name, "--help")
                self.assertEqual(code, 0, err)
                self.assertRegex(out, r"(?m)^example: |^ +python ")

    def test_a_folder_that_is_no_repo_is_one_line_and_an_error(self):
        plain = os.path.join(self.tmp, "plain")
        os.mkdir(plain)
        for repo in (os.path.join(self.tmp, "not-there"), plain):
            for args in (("ci_stamp.py", "show"), ("ci_stamp.py", "baseline"), ("ci_stamp.py", "run"),
                         ("push_gate.py", "intend", "--max", "1"), ("push_gate.py", "preflight", "--max", "1", "--dry"),
                         ("push_gate.py", "visibility"), ("work_guard.py", "owner-ok", "--said", "x")):
                with self.subTest(args=args, repo=os.path.basename(repo)):
                    code, out, err = self.run_file(*args, "--repo", repo)
                    self.assertEqual(code, 2, out + err)
                    self.assertEqual(len((out + err).strip().splitlines()), 1, out + err)
                    self.assertIn("is not a git repo", err)

    def test_the_install_page_gives_the_right_exit_codes(self):
        page = (HOOKS.parent.parent / "references" / "install-walkthrough.md").read_text(encoding="utf-8")
        rows = re.findall(r"""(?m)^'(\{.*\})' \| python "\$h/(\w+\.py)"; \$LASTEXITCODE\s+# (\d)$""", page)
        self.assertEqual(len(rows), 5)
        env = {k: v for k, v in os.environ.items() if not k.startswith("GATEWARDEN_")}
        env["GATEWARDEN_STATE"] = os.path.join(self.tmp, "state")
        for event, name, code in rows:
            with self.subTest(event):
                p = subprocess.run([sys.executable, str(HOOKS / name)], input=event, capture_output=True, text=True,
                                   cwd=self.tmp, env=env, timeout=60, creationflags=NO_WINDOW)
                self.assertEqual(p.returncode, int(code), p.stderr)


if __name__ == "__main__":
    unittest.main()
