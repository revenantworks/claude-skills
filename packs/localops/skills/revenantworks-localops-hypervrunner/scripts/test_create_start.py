#!/usr/bin/env python3
"""Unit tests for creating and starting a VM: a half-made VM keeps its ownership marks, a taken
name is refused, and only the user's yes clears an `ask`. Fake PowerShell; no VM is touched.
Run: python -m unittest discover -s scripts -p "test_*.py"
"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import hyperv_common as hc
import vmctl

VID = "11111111-2222-3333-4444-555555555555"
GOOD = {"name": "V", "generation": 2, "secure_boot": "On", "template": "MicrosoftWindows", "tpm": True}


class FakePS:
    """Answers run_ps by what the script holds, and keeps every script it was given."""

    def __init__(self, taken=0, fail_on=None):
        self.taken, self.fail_on, self.calls = taken, fail_on, []

    def __call__(self, script, timeout=120):
        self.calls.append(script)
        if self.fail_on and self.fail_on in script:
            raise hc.PSError(f"{self.fail_on} failed")
        if "New-VM " in script:
            return VID
        if ".Count" in script:
            return self.taken
        if "Get-VMSecurity" in script:
            return GOOD
        if ".MemoryStartup" in script:
            return 4 * vmctl.GIB
        if ".Id" in script:
            return VID
        return None


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.d = Path(self._tmp.name)
        p = mock.patch.object(hc, "own_dir", return_value=self.d / "state")
        p.start()
        self.addCleanup(p.stop)

    def run_main(self, ps, argv, verdict="go"):
        with mock.patch.object(vmctl, "run_ps", ps), \
                mock.patch.object(vmctl, "preflight", return_value={"verdict": verdict}), \
                mock.patch("builtins.print") as out:
            rc = vmctl.main(argv)
        return rc, json.loads(out.call_args[0][0])

    def plan_file(self):
        root = str(self.d / "disks")
        params = {"name": "V", "memory_gb": 4, "disk_gb": 64, "cpus": 2, "disk_root": root}
        f = self.d / "plan.json"
        f.write_text(json.dumps({"params": params, "ram": {"verdict": "go"},
                                 "steps": vmctl.build_create_steps("V", 4, 64, disk_root=root)}))
        return str(f)


class CreateTests(Base):
    def test_a_vm_that_fails_half_way_is_marked_recorded_and_has_a_way_out(self):
        ps = FakePS(fail_on="Enable-VMTPM")
        rc, out = self.run_main(ps, ["create", "--plan", self.plan_file()])
        self.assertEqual(rc, 2)
        self.assertTrue(hc.is_own_vm(VID))
        made = next(s for s in ps.calls if "New-VM " in s)
        self.assertIn("-Notes 'hypervrunner:own'", made)
        self.assertEqual((out["vm"], out["vm_id"]), ("V", VID))
        self.assertIn(f"teardown.py plan --vm-id {VID}", out["way_out"])

    def test_a_clean_create_passes_and_verifies_by_guid(self):
        ps = FakePS()
        rc, out = self.run_main(ps, ["create", "--plan", self.plan_file()])
        self.assertEqual((rc, out["verdict"], out["vm_id"]), (0, "PASS", VID))
        self.assertIn(VID, next(s for s in ps.calls if "Get-VMSecurity" in s))

    def test_a_taken_name_is_refused_before_anything_is_made(self):
        for argv in (["create", "--plan", self.plan_file()],
                     ["plan-create", "--name", "V", "--memory-gb", "4"]):
            ps = FakePS(taken=1)
            rc, out = self.run_main(ps, argv)
            self.assertEqual(rc, 2, argv[0])
            self.assertIn("already", out["reason"])
            self.assertFalse([s for s in ps.calls if "New-VM " in s])
            self.assertFalse(hc.is_own_vm(VID))

    def test_plan_create_without_hyper_v_says_the_name_was_not_checked(self):
        rc, out = self.run_main(FakePS(fail_on="Get-VM"), ["plan-create", "--name", "V", "--memory-gb", "4"])
        self.assertEqual(rc, 0)
        self.assertIn("not checked", out["name_check"])

    def test_every_step_after_new_vm_acts_on_the_object_not_the_name(self):
        steps = vmctl.build_create_steps("V", 4, 64, cleanroom=True)
        at = next(i for i, s in enumerate(steps) if "New-VM " in s)
        for s in steps[at + 1:]:
            self.assertIn("-VM $v", s)
            self.assertNotIn("'V'", s)


class StartTests(Base):
    def start(self, verdict, *flags):
        ps = FakePS()
        rc, out = self.run_main(ps, ["start", "--name", "V", *flags], verdict)
        return rc, out["started"], any("Start-VM" in s for s in ps.calls)

    def test_owner_ok_clears_an_ask_and_nothing_started_is_exit_1(self):
        self.assertEqual(self.start("ask"), (1, False, False))
        self.assertEqual(self.start("ask", "--owner-ok"), (0, True, True))
        self.assertEqual(self.start("go"), (0, True, True))

    def test_owner_ok_never_clears_a_worse_verdict_or_an_unattended_run(self):
        for v in ("reduce", "unmeasured", "refuse"):
            self.assertEqual(self.start(v, "--owner-ok"), (1, False, False), v)
        self.assertEqual(self.start("ask", "--owner-ok", "--mode", "unattended"), (1, False, False))


class RunPsTests(unittest.TestCase):
    def test_a_timeout_is_a_ps_error_with_its_limit(self):
        late = subprocess.TimeoutExpired("powershell", 7)
        with mock.patch.object(hc.subprocess, "run", side_effect=late):
            with self.assertRaisesRegex(hc.PSError, "timed out after 7 s"):
                hc.run_ps("1", timeout=7)


if __name__ == "__main__":
    unittest.main()
