"""Tests for the clean-room run and the sandbox start: the memory check before both, the revert
after a run that dies, and the network check after a sandbox starts. PowerShell and wsb are
fakes; nothing real is started.

Run: python -m unittest discover -s scripts -p "test_*.py"
"""
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cleanroom
import sandbox_config
from hyperv_common import PSError

VID = "11111111-2222-3333-4444-555555555555"
GID = "66666666-7777-8888-9999-aaaaaaaaaaaa"
PLAN = {"vm": "CR1", "vm_id": VID, "golden": "golden", "golden_id": GID, "source": "o/r",
        "plugin": "p@m", "credential_file": "guest.xml"}
GOOD_RUN = {"steps": [{"step": s, "exit": 0, "output": '[{"id": "p@m"}]'} for s in cleanroom.STEPS]}


def quiet(fn, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = fn(*args)
    return rc, json.loads(out.getvalue())


class CleanroomRunTests(unittest.TestCase):
    def go(self, answers, verdict="go", args=()):
        """Run `cleanroom.py run`; answers are the PowerShell replies after the memory read."""
        self.scripts, answers = [], list(answers)

        def fake(script, timeout=120):
            if "MemoryStartup" in script:
                return {"startup": 4 * 1024 ** 3}
            self.scripts.append(script)
            a = answers.pop(0)
            if isinstance(a, Exception):
                raise a
            return a

        with tempfile.TemporaryDirectory() as t:
            plan = Path(t) / "plan.json"
            plan.write_text(json.dumps(PLAN), encoding="utf-8")
            self.pf = mock.Mock(return_value={"verdict": verdict})
            with mock.patch.object(cleanroom, "run_ps", fake), \
                    mock.patch.object(cleanroom, "preflight", self.pf, create=True):
                return quiet(cleanroom.main, ["run", "--plan", str(plan), "--out", str(Path(t) / "r.json"), *args])

    def test_a_run_that_times_out_is_turned_off_and_reverted_under_the_same_locks(self):
        rc, r = self.go([PSError("timed out after 1800 s"), {"reverted": True}])
        self.assertEqual((rc, r["verdict"], r["reverted_to_golden"]), (1, "FAIL", True))
        self.assertIn("timed out after 1800 s", " ".join(r["problems"]))
        s = self.scripts[-1]
        for lock in ("VM GUID differs", "not a clean-room VM", VID, GID):
            self.assertLess(s.index(lock), s.index("-TurnOff"), lock)
        self.assertLess(s.index("-TurnOff"), s.index("reverted=$true"))

    def test_a_revert_that_fails_too_is_said_in_the_receipt(self):
        for second in (PSError("host busy"), None):
            rc, r = self.go([PSError("timed out after 1800 s"), second])
            self.assertEqual((rc, r["verdict"], r["reverted_to_golden"]), (1, "FAIL", False))
            self.assertIn("revert to golden failed", " ".join(r["problems"]))

    def test_a_run_with_no_answer_is_reverted(self):
        rc, r = self.go([None, {"reverted": True}])
        self.assertEqual((rc, r["verdict"], len(self.scripts)), (1, "FAIL", 2))

    def test_a_good_run_reverts_once_inside_the_run(self):
        rc, r = self.go([GOOD_RUN])
        self.assertEqual((rc, r["verdict"], r["reverted_to_golden"]), (0, "PASS", True))

    def test_the_memory_check_runs_before_the_start(self):
        for verdict, args, starts in (("ask", (), False), ("ask", ("--owner-ok",), True),
                                      ("reduce", ("--owner-ok",), False),
                                      ("ask", ("--owner-ok", "--mode", "unattended"), False)):
            with self.subTest(verdict=verdict, args=args):
                rc, _ = self.go([GOOD_RUN], verdict, args)
                self.assertEqual((rc, len(self.scripts)), (0, 1) if starts else (1, 0))
                self.assertEqual(self.pf.call_args.args[0], 4 * 1024 ** 3)


class SandboxStartTests(unittest.TestCase):
    def start(self, ip=(0, ""), inside=40, stop=0):
        self.calls = []

        def fake(*args, timeout=120):
            self.calls.append(args[0])
            if args[0] == "exec" and inside == "timeout":
                raise subprocess.TimeoutExpired("wsb", timeout)
            code, out = {"start": (0, json.dumps({"Id": VID})), "ip": ip,
                         "exec": (inside, ""), "stop": (stop, "")}[args[0]]
            return subprocess.CompletedProcess(args, code, out, "")

        with mock.patch.object(sandbox_config, "_wsb", fake), \
                mock.patch.object(sandbox_config.shutil, "which", return_value="wsb"):
            return sandbox_config.start("<Configuration/>")

    def test_an_address_of_either_family_stops_the_sandbox(self):
        for text in ("2001:db8::5", '{"Ip":"fe80::1%4"}', "Address:2001:db8:0:0:0:0:0:5", "172.30.1.4"):
            with self.subTest(text=text):
                r = self.start(ip=(0, text))
                self.assertFalse(r["started"])
                self.assertIn("FAIL", r["networking_check"])
                self.assertIn("stop", self.calls)

    def test_text_with_colons_is_not_an_address(self):
        for text in ('{"Networks":[]}', '{"Count":0}', "12:30:11", "Error: no adapter", ""):
            with self.subTest(text=text):
                self.assertEqual(sandbox_config.addresses(text), [])

    def test_a_failed_ip_call_is_unproven_and_shows_its_raw_answer(self):
        r = self.start(ip=(5, "element not found"), inside=1)
        self.assertTrue(r["started"])
        self.assertTrue(r["networking_check"].startswith("unproven"))
        self.assertEqual((r["wsb_ip_exit"], r["wsb_ip_raw"]), (5, "element not found"))
        self.assertNotIn("stop", self.calls)

    def test_only_the_check_inside_proves_no_network(self):
        self.assertTrue(self.start(inside=40)["networking_check"].startswith("pass"))
        for code in (0, 1, "timeout"):
            self.assertTrue(self.start(inside=code)["networking_check"].startswith("unproven"))
        r = self.start(inside=41)
        self.assertFalse(r["started"])
        self.assertIn("FAIL", r["networking_check"])

    def test_a_stop_that_fails_is_said(self):
        self.assertIn("STOP FAILED", self.start(ip=(0, "172.30.1.4"), stop=1)["networking_check"])

    def test_the_memory_check_runs_before_the_start(self):
        for verdict, args, rc_wanted in (("ask", (), 1), ("ask", ("--owner-ok",), 0),
                                         ("unmeasured", ("--owner-ok",), 1), ("go", (), 0)):
            with self.subTest(verdict=verdict, args=args), tempfile.TemporaryDirectory() as t:
                i, o = Path(t) / "in", Path(t) / "out"
                i.mkdir(); o.mkdir()
                pf = mock.Mock(return_value={"verdict": verdict})
                go = mock.Mock(return_value={"started": True})
                with mock.patch.object(sandbox_config, "preflight", pf, create=True), \
                        mock.patch.object(sandbox_config, "start", go):
                    rc, _ = quiet(sandbox_config.main, ["--input", str(i), "--output", str(o), "--start", *args])
                self.assertEqual((rc, go.called), (rc_wanted, rc_wanted == 0))
                self.assertEqual(pf.call_args.args[0], 4096 * 1024 * 1024)


if __name__ == "__main__":
    unittest.main()
