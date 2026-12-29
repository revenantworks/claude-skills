#!/usr/bin/env python3
"""Tests for the sandbox: the locked-down configuration, the memory check before a start and the
network check after it. The wsb program is a fake; nothing real is started.

Run: python -m unittest discover -s scripts -p "test_*.py"
"""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sandbox

VID = "11111111-2222-3333-4444-555555555555"
GB = 1024 ** 3


class ConfigTests(unittest.TestCase):
    def test_config_is_locked_down(self):
        with tempfile.TemporaryDirectory() as d:
            i, o = Path(d) / "in", Path(d) / "out"
            i.mkdir(); o.mkdir()
            xml = sandbox.build_config(i, o)
            self.assertEqual(sandbox.validate(xml), [])
            self.assertIn("<Networking>Disable</Networking>", xml)
            self.assertEqual(xml.count("<ReadOnly>false</ReadOnly>"), 1)
            self.assertEqual(xml.count("<ReadOnly>true</ReadOnly>"), 1)
            self.assertNotIn("<LogonCommand>", xml)

    def test_validate_catches_unsafe_configs(self):
        bad = ("<Configuration><Networking>Default</Networking><MappedFolders>"
               "<MappedFolder><HostFolder>in</HostFolder><ReadOnly>false</ReadOnly></MappedFolder>"
               "<MappedFolder><HostFolder>other</HostFolder></MappedFolder></MappedFolders>"
               "<LogonCommand><Command>x.exe</Command></LogonCommand></Configuration>")
        problems = " ".join(sandbox.validate(bad))
        self.assertIn("Networking is not Disable", problems)
        self.assertIn("2 writable mapped folders", problems)
        self.assertIn("LogonCommand", problems)

    def test_output_folder_rules(self):
        with tempfile.TemporaryDirectory() as d:
            i, o = Path(d) / "in", Path(d) / "out"
            i.mkdir(); o.mkdir()
            (o / "x.txt").write_text("x")
            with self.assertRaises(ValueError):
                sandbox.check_folders(str(i), str(o))
            nested = i / "out2"
            nested.mkdir()
            with self.assertRaises(ValueError):
                sandbox.check_folders(str(i), str(nested))


    def test_a_personal_folder_or_a_repo_is_never_the_output(self):
        with tempfile.TemporaryDirectory() as d:
            i, home, repo = Path(d) / "in", Path(d) / "home", Path(d) / "repo" / "out"
            (repo.parent / ".git").mkdir(parents=True)
            for p in (i, home / "Downloads", repo):
                p.mkdir(parents=True)
            with mock.patch.object(sandbox.Path, "home", return_value=home):
                for out, why in ((home / "Downloads", "Downloads"), (repo, "git repository")):
                    with self.assertRaisesRegex(ValueError, why):
                        sandbox.check_folders(str(i), str(out))


class StartTests(unittest.TestCase):
    def start(self, ip=(0, ""), inside=40, stop=0):
        self.calls = []

        def fake(*args, timeout=120):
            self.calls.append(args[0])
            if args[0] == "exec" and inside == "timeout":
                raise subprocess.TimeoutExpired("wsb", timeout)
            code, out = {"start": (0, json.dumps({"Id": VID})), "ip": ip,
                         "exec": (inside, ""), "stop": (stop, "")}[args[0]]
            return subprocess.CompletedProcess(args, code, out, "")

        with mock.patch.object(sandbox, "_wsb", fake), \
                mock.patch.object(sandbox.shutil, "which", return_value="wsb"):
            return sandbox.start("<Configuration/>")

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
                self.assertEqual(sandbox.addresses(text), [])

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
        for free, args, starts in ((16, (), True), (5, (), False), (5, ("--low-memory-ok",), True),
                                   (0, ("--low-memory-ok",), False)):
            with self.subTest(free=free, args=args), tempfile.TemporaryDirectory() as t:
                i, o = Path(t) / "in", Path(t) / "out"
                i.mkdir(); o.mkdir()
                read = {"total": 32 * GB, "free": free * GB, "commit_free": 40 * GB}
                go = mock.Mock(return_value={"started": True})
                with mock.patch.object(sandbox, "memory", return_value=read), \
                        mock.patch.object(sandbox, "start", go), \
                        contextlib.redirect_stdout(io.StringIO()):
                    rc = sandbox.main(["--input", str(i), "--output", str(o), "--start", *args])
                self.assertEqual((rc, go.called), (0 if starts else 1, starts))

    def test_little_commit_is_low_memory_too(self):
        read = {"total": 32 * GB, "free": 20 * GB, "commit_free": 2 * GB}
        self.assertEqual(sandbox.memory_check(4 * GB, read)["verdict"], "low")

    @unittest.skipUnless(os.name == "nt", "reads this Windows machine")
    def test_this_machine_can_be_read(self):
        m = sandbox.memory()
        self.assertGreater(m["total"], m["free"])
        self.assertGreater(m["commit_free"], 0)


if __name__ == "__main__":
    unittest.main()
