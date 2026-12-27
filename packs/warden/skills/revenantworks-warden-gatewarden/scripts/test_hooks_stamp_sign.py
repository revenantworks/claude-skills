"""The CI stamp and the push intent are signed, and the push gate trusts only a signed one.

Red-team finding R6 (2026-12-18): ci-pass.json and push-intent.json were plain JSON, so any process
that could write a file could name the push's head and clear the gate with no CI run. Both writers
now sign through hooklib's one keyed door (HMAC-SHA-256 under the install's hooks.key) and the gate
checks the signature before it reads a field. Every key here is a scratch key in a scratch state
folder; no test reads the rig's own key.
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from _scratch import force_rmtree
from test_hooks import HOOKS, NO_WINDOW, PY, _STATE, bash, git, load_ci_stamp, run_hook


class StampSignTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="gw-sign-")
        self.addCleanup(force_rmtree, self.tmp)
        self.remote = os.path.join(self.tmp, "remote.git")
        self.work = os.path.join(self.tmp, "work")
        git(self.tmp, "init", "--bare", "-b", "main", self.remote)
        git(self.tmp, "clone", self.remote, self.work)
        git(self.work, "checkout", "-b", "main")
        Path(self.work, "a.txt").write_text("0\n")
        git(self.work, "add", "a.txt")
        git(self.work, "commit", "-m", "base")
        git(self.work, "push", "-u", "origin", "main")
        for i in range(1, 4):
            Path(self.work, "a.txt").write_text(f"{i}\n")
            git(self.work, "commit", "-am", f"change number {i}")
        self.head = git(self.work, "rev-parse", "HEAD")
        self.gw = os.path.join(git(self.work, "rev-parse", "--absolute-git-dir"), "gatewarden")

    # ------------------------------------------------------------ helpers
    def writer(self, args, state=_STATE):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GATEWARDEN_")}
        env["GATEWARDEN_STATE"] = state
        p = subprocess.run([PY, *args], capture_output=True, text=True, encoding="utf-8", env=env,
                           creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def intend(self, n=3, state=_STATE):
        self.writer([str(HOOKS / "push_gate.py"), "intend", "--repo", self.work, "--max", str(n)], state)

    def stamp(self, state=_STATE):
        self.writer([str(HOOKS / "ci_stamp.py"), "run", "--repo", self.work, "--", PY, "-c",
                     "raise SystemExit(0)"], state)

    def push(self, cmd="git push origin main", env=None):
        return run_hook("push_gate.py", bash(cmd, self.work), env=env)

    def path(self, name):
        return os.path.join(self.gw, name)

    def edit(self, name, **fields):
        data = json.loads(Path(self.path(name)).read_text(encoding="utf-8"))
        data.update(fields)
        Path(self.path(name)).write_text(json.dumps(data, indent=2), encoding="utf-8")

    def hand_write(self, name, data):
        os.makedirs(self.gw, exist_ok=True)
        Path(self.path(name)).write_text(json.dumps(data, indent=2), encoding="utf-8")

    # ------------------------------------------------------------ the attack: a plain file write
    def test_hand_written_unsigned_stamp_for_the_exact_head_is_refused(self):
        self.intend(3)
        self.hand_write("ci-pass.json", {"head": self.head, "passed_at": time.time(), "partial": False})
        code, _, err = self.push()
        self.assertEqual(code, 2, f"an unsigned stamp for the exact head cleared the gate: {err.strip()}")
        self.assertIn("no local CI pass", err)
        self.assertIn("again", err)  # the refusal says to run the stamp command again

    def test_hand_written_unsigned_intent_is_refused(self):
        self.stamp()
        now = time.time()
        self.hand_write("push-intent.json", {"max_commits": 3, "head": self.head, "written_at": now,
                                             "expires_at": now + 900})
        code, _, err = self.push()
        self.assertEqual(code, 2, f"an unsigned intent cleared the gate: {err.strip()}")
        self.assertIn("no live push intent", err)

    def test_a_field_changed_after_signing_is_refused(self):
        self.intend(1)
        self.stamp()
        self.edit("push-intent.json", max_commits=3)  # widen the range the request named
        code, _, err = self.push()
        self.assertEqual(code, 2, err)
        self.assertIn("no live push intent", err)
        self.intend(3)
        self.edit("ci-pass.json", seconds=-1)  # any field, even one the gate does not judge; no run takes -1 s
        code, _, err = self.push()
        self.assertEqual(code, 2, err)
        self.assertIn("no local CI pass", err)

    def test_a_dropped_signature_is_refused(self):
        self.intend(3)
        self.stamp()
        data = json.loads(Path(self.path("ci-pass.json")).read_text(encoding="utf-8"))
        data.pop("mac", None)
        self.hand_write("ci-pass.json", data)
        code, _, err = self.push()
        self.assertEqual(code, 2, err)

    def test_a_stamp_signed_under_another_key_is_refused(self):
        self.intend(3)
        self.stamp()
        code, _, err = self.push()
        self.assertEqual(code, 0, f"control: the gate's own key should clear it: {err.strip()}")
        other = tempfile.mkdtemp(prefix="gw-other-key-")
        self.addCleanup(force_rmtree, other)
        self.stamp(state=other)  # same head, same fields, another install's key
        code, _, err = self.push()
        self.assertEqual(code, 2, err)
        self.assertIn("no local CI pass", err)
        self.intend(3)
        self.stamp()
        self.intend(3, state=other)
        code, _, err = self.push()
        self.assertEqual(code, 2, err)
        self.assertIn("no live push intent", err)

    def test_no_key_at_the_gate_is_refused(self):
        self.intend(3)
        self.stamp()
        empty = tempfile.mkdtemp(prefix="gw-no-key-")
        self.addCleanup(force_rmtree, empty)
        code, _, err = self.push(env={"GATEWARDEN_STATE": empty})
        self.assertEqual(code, 2, f"a stamp nobody can check cleared the gate: {err.strip()}")

    # ------------------------------------------------------------ what must still pass
    def test_the_writers_stamp_passes_for_its_exact_head_only(self):
        self.intend(3)
        self.stamp()
        code, _, err = self.push()
        self.assertEqual(code, 0, err)
        stored = json.loads(Path(self.path("ci-pass.json")).read_text(encoding="utf-8"))
        self.assertEqual(stored.get("mac_alg"), "hmac-sha256")  # the stored data names its algorithm
        self.assertEqual(stored.get("head"), self.head)
        Path(self.work, "a.txt").write_text("4\n")
        git(self.work, "commit", "-am", "change number 4")
        self.intend(4)
        code, _, err = self.push()
        self.assertEqual(code, 2, "a signed stamp for the old head cleared a new head")
        self.assertIn("no local CI pass", err)

    def test_preflight_reads_its_own_signed_stamp_back(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GATEWARDEN_")}
        env["GATEWARDEN_STATE"] = _STATE
        p = subprocess.run([PY, str(HOOKS / "push_gate.py"), "preflight", "--repo", self.work, "--max", "3",
                            "--", PY, "-c", "raise SystemExit(0)"], capture_output=True, text=True,
                           encoding="utf-8", env=env, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        code, _, err = self.push()
        self.assertEqual(code, 0, err)

    # ------------------------------------------------------------ neighbours still refused when signed
    def test_signed_stamps_do_not_open_the_other_refusals(self):
        self.intend(1)
        self.stamp()
        self.assertEqual(self.push()[0], 2, "range: 3 commits against an intent of 1")
        self.intend(3)
        self.assertEqual(self.push("git push --force origin main")[0], 2, "force")
        self.writer([str(HOOKS / "push_gate.py"), "intend", "--repo", self.work, "--max", "3",
                     "--head", "HEAD~1"])
        self.assertEqual(self.push()[0], 2, "head mismatch")
        os.remove(self.path("push-intent.json"))
        self.assertEqual(self.push()[0], 2, "no intent")

    # ------------------------------------------------------------ the log of a run that is still going
    def run_ci(self, *steps):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("GATEWARDEN_", "PYTHONUNBUFFERED"))}
        env["GATEWARDEN_STATE"] = _STATE
        return subprocess.Popen([PY, str(HOOKS / "ci_stamp.py"), "run", "--repo", self.work, *steps],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                errors="replace", env=env, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)

    def log(self):
        try:
            return Path(self.path("ci-last.log")).read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""

    def test_a_line_of_a_running_check_is_in_the_log_before_the_check_ends(self):
        go = os.path.join(self.tmp, "go")
        child = ("import os, time\nprint('first line')\nend = time.time() + 60\n"
                 f"while not os.path.exists({go!r}) and time.time() < end: time.sleep(0.1)\n")
        p = self.run_ci("--", PY, "-c", child)
        try:
            end = time.time() + 30
            while "first line" not in self.log() and time.time() < end and p.poll() is None:
                time.sleep(0.1)
            seen, running = self.log(), p.poll() is None
        finally:
            Path(go).write_text("")
            out = p.communicate(timeout=60)[0]
        self.assertTrue(running, out)
        self.assertIn("first line", seen)
        self.assertEqual(p.returncode, 0, out)

    def test_each_step_ends_with_its_exit_and_time_and_a_red_one_gives_no_stamp(self):
        for name, body in (("green.py", "print('no newline', end='')\n"),
                           ("red.py", "print('SKIP lint', end='')\nraise SystemExit(3)\n")):
            Path(self.tmp, name).write_text(body)
        fwd = Path(self.tmp).as_posix()
        py = Path(PY).as_posix()
        p = self.run_ci("--step", f'"{py}" "{fwd}/green.py"', "--step", f'"{py}" "{fwd}/red.py"')
        out = p.communicate(timeout=60)[0]
        self.assertEqual(p.returncode, 3, out)
        self.assertFalse(os.path.exists(self.path("ci-pass.json")))
        self.assertRegex(self.log(), r"(?m)^no newline$")
        self.assertRegex(self.log(), r"(?m)^-- ci_stamp: \S.*green\.py: exit 0 in \d+ s$")
        self.assertRegex(self.log(), r"(?m)^-- ci_stamp: \S.*red\.py: exit 3 in \d+ s$")
        p = self.run_ci("--", PY, "-c", "print('unit: exit 0, 4 tests')")
        out = p.communicate(timeout=60)[0]
        self.assertEqual(p.returncode, 0, out)
        self.assertRegex(self.log(), r"(?m)^-- ci_stamp: .*: exit 0 in \d+ s$")
        self.assertEqual(json.loads(Path(self.path("ci-pass.json")).read_text())["steps_ran"], ["unit"])

    def test_the_closing_line_is_no_step_and_no_missing_tool(self):
        self.assertEqual(load_ci_stamp().step_record("-- ci_stamp: python all.py: exit 0 in 3 s\n"), ([], []))
        # the step's own words stand in the line: a script named for a skip is not a skipped check
        Path(self.tmp, "skip missing.py").write_text("print('ok')\n")
        p = self.run_ci("--", PY, os.path.join(self.tmp, "skip missing.py"))
        out = p.communicate(timeout=60)[0]
        self.assertEqual(p.returncode, 0, out)


if __name__ == "__main__":
    unittest.main()
