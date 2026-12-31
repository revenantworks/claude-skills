#!/usr/bin/env python3
"""Tests for the sandbox: the locked-down configuration and the file it writes. Nothing is started.

Run: python -m unittest discover -s scripts -p "test_*.py"
"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sandbox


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

    def test_a_personal_folder_is_never_the_input(self):
        with tempfile.TemporaryDirectory() as d:
            home, o = Path(d) / "home", Path(d) / "out"
            for p in (home / "Downloads", o):
                p.mkdir(parents=True)
            with mock.patch.object(sandbox.Path, "home", return_value=home):
                for i, why in ((home / "Downloads", "Downloads"), (home, "user profile"), (Path(home.resolve().anchor), "drive root|contain")):
                    with self.assertRaisesRegex(ValueError, why):
                        sandbox.check_folders(str(i), str(o))

    def test_the_file_never_replaces_another_and_stays_out_of_the_mapped_folders(self):
        with tempfile.TemporaryDirectory() as d:
            i, o, f = Path(d) / "in", Path(d) / "out", Path(d) / "x.wsb"
            i.mkdir(); o.mkdir(); f.write_text("mine")
            for target in (f, i / "x.wsb", o / "x.wsb"):
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(sandbox.main(["--input", str(i), "--output", str(o), "--write", str(target)]), 2)
            self.assertEqual((f.read_text(), list(i.iterdir()), list(o.iterdir())), ("mine", [], []))

    def test_the_file_is_written_and_nothing_is_started(self):
        with tempfile.TemporaryDirectory() as d:
            i, o, f = Path(d) / "in", Path(d) / "out", Path(d) / "x.wsb"
            i.mkdir(); o.mkdir()
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = sandbox.main(["--input", str(i), "--output", str(o), "--write", str(f)])
            self.assertEqual(rc, 0)
            self.assertEqual(f.read_text(encoding="utf-8"), json.loads(buf.getvalue())["config"])
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(sandbox.main(["--input", str(i), "--output", str(o), "--write", str(Path(d) / "no" / "x.wsb")]), 2)
                self.assertEqual(sandbox.main(["--input", str(Path(d) / "none"), "--output", str(o)]), 2)


if __name__ == "__main__":
    unittest.main()
