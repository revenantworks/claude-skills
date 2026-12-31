"""Tests for godot_check.py. Every run goes through a fake runner, except LiveParse, which parses
real scripts with the real binary and skips where there is no Godot on PATH.

    python -m unittest discover -s scripts -p "test_*.py"
"""
import io
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
import unittest.mock
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import godot_check as gc  # noqa: E402

GREEN = """\
res://tests/test_a.gd
Totals
------
Warnings              2
Scripts              43
Tests               411
Passing Tests       411
Asserts           324558
Time              117.556s

---- All tests passed! ----
"""

PENDING = """\
Totals
------
Scripts              43
Tests               412
Passing Tests       411
Pending               1
Asserts             900
"""

FAILING = """\
Totals
------
Scripts              43
Tests               411
Passing Tests       409
Failing Tests         2
"""

DROPPED = GREEN.replace("Scripts              43", "Scripts              42").replace(
    "res://tests/test_a.gd", "SCRIPT ERROR: Parse Error: Unexpected token\n   at: res://tests/test_b.gd:12")


class FakeRun:
    """Records each command and answers with a scripted (rc, output) per step."""

    def __init__(self, answers):
        self.answers = answers
        self.calls = []

    def __call__(self, cmd, cwd=None, timeout=None):
        self.calls.append(cmd)
        self.cwds = getattr(self, "cwds", []) + [cwd]
        key = "import" if "--import" in cmd else "lint" if "gdtoolkit.linter" in cmd else \
            "before" if cmd[:1] == ["make"] else "suite"
        return self.answers.get(key, (0, ""))


class Summary(unittest.TestCase):
    def test_reads_the_three_numbers(self):
        s = gc.parse_summary(GREEN)
        self.assertEqual((s["scripts"], s["tests"], s["failures"]), (43, 411, 0))

    def test_tests_line_is_anchored_with_pending(self):
        s = gc.parse_summary(PENDING)
        self.assertEqual(s["tests"], 412)
        self.assertEqual(s["passing"], 411)
        self.assertEqual(s["pending"], 1)
        self.assertEqual(s["failures"], 0)

    def test_failing_line(self):
        self.assertEqual(gc.parse_summary(FAILING)["failures"], 2)

    def test_a_summary_cut_short_takes_no_number_from_an_earlier_one(self):
        self.assertIsNone(gc.parse_summary(GREEN + "Scripts              43\n"))
        cut = gc.parse_summary(GREEN + "Scripts              43\nTests               411\n")
        self.assertIsNone(cut["failures"])

    def test_no_summary(self):
        self.assertIsNone(gc.parse_summary("Godot Engine v4.5\nquit\n"))


class Markers(unittest.TestCase):
    def test_engine_markers_found(self):
        log = "ok\nSCRIPT ERROR: x\nParse Error: y\nERROR: Failed to load script res://a.gd\n"
        self.assertEqual(len(gc.find_markers(log)), 3)

    def test_clean_log(self):
        self.assertEqual(gc.find_markers(GREEN), [])


class Verdict(unittest.TestCase):
    def test_all_match(self):
        ok, why = gc.judge(gc.parse_summary(GREEN), [], 0, 43, 411)
        self.assertTrue(ok, why)

    def test_marker_fails_a_green_summary(self):
        ok, why = gc.judge(gc.parse_summary(GREEN), ["SCRIPT ERROR: x"], 0, 43, 411)
        self.assertFalse(ok)
        self.assertIn("marker", why)

    def test_dropped_script_fails_by_count(self):
        ok, why = gc.judge(gc.parse_summary(DROPPED), [], 0, 43, 411)
        self.assertFalse(ok)
        self.assertIn("scripts 42", why)

    def test_missing_summary_fails(self):
        ok, why = gc.judge(None, [], 0, 43, 411)
        self.assertFalse(ok)

    def test_nonzero_exit_fails(self):
        ok, _ = gc.judge(gc.parse_summary(GREEN), [], 1, 43, 411)
        self.assertFalse(ok)

    def test_numbers_line_prints_slack(self):
        line = gc.numbers_line(gc.parse_summary(PENDING), 43, 411)
        self.assertIn("scripts 43/43", line)
        self.assertIn("tests 412/411 (+1)", line)
        self.assertIn("failures 0", line)


class Commands(unittest.TestCase):
    def test_import_command(self):
        self.assertEqual(gc.import_cmd("godot", "game"),
                         ["godot", "--headless", "--path", "game", "--import"])

    def test_gut_command(self):
        cmd = gc.suite_cmd("godot", "game", gut="-gdir=res://tests -gexit", script=None)
        self.assertEqual(cmd[:6], ["godot", "--headless", "--path", "game", "-s",
                                   "addons/gut/gut_cmdln.gd"])
        self.assertEqual(cmd[6:], ["-gdir=res://tests", "-gexit"])

    def test_gut_command_adds_gexit(self):
        self.assertIn("-gexit", gc.suite_cmd("godot", "game", gut="", script=None))

    def test_script_command(self):
        self.assertEqual(gc.suite_cmd("godot", "game", gut=None, script="res://tools/probe.gd"),
                         ["godot", "--headless", "--path", "game", "-s", "res://tools/probe.gd"])


class Main(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(d.name)
        Path("game").mkdir()
        Path("game/project.godot").write_text("config_version=5\n", encoding="utf-8")

    def run_main(self, argv, run, lint=True, godot=True):
        out = io.StringIO()
        with redirect_stdout(out):
            rc = gc.main(argv, run=run, have_lint=lambda: lint,
                         which=lambda name: name if godot else None)
        return rc, out.getvalue()

    BASE = ["--project", "game", "--expect-scripts", "43", "--expect-tests", "411"]

    def test_green_run_order_and_exit(self):
        run = FakeRun({"suite": (0, GREEN)})
        rc, out = self.run_main(self.BASE + ["--before", "make gen", "--lint", "src"], run)
        self.assertEqual(rc, 0, out)
        order = ["before" if c[:1] == ["make"] else "import" if "--import" in c else
                 "lint" if "gdtoolkit.linter" in c else "suite" for c in run.calls]
        self.assertEqual(order, ["before", "import", "lint", "suite"])
        self.assertIn("PASS", out)

    def test_import_marker_stops_before_the_suite(self):
        run = FakeRun({"import": (0, "SCRIPT ERROR: Parse Error: bad\n"), "suite": (0, GREEN)})
        rc, out = self.run_main(self.BASE, run)
        self.assertEqual(rc, 1)
        self.assertFalse(any("gut_cmdln.gd" in c for c in run.calls))

    def test_dropped_script_is_red(self):
        rc, out = self.run_main(self.BASE, FakeRun({"suite": (0, DROPPED)}))
        self.assertEqual(rc, 1)
        self.assertIn("FAIL", out)

    def lint_call(self, make, *lint):
        """(exit, output, the linter's path arguments, its working folder) for a project made of these files."""
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("project.godot", *make):
                f = Path(tmp) / name
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text("", encoding="utf-8")
            run = FakeRun({"suite": (0, GREEN)})
            rc, out = self.run_main(["--project", tmp, "--expect-scripts", "43", "--expect-tests", "411",
                                     "--lint", *lint], run)
            at = [i for i, c in enumerate(run.calls) if "gdtoolkit.linter" in c]
            if not at:
                return rc, out, None, None
            return rc, out, run.calls[at[0]][3:], run.cwds[at[0]] == tmp

    def test_lint_without_paths_takes_the_project_but_not_addons(self):
        rc, _, paths, in_project = self.lint_call(
            ["main.gd", "src/deep/a.gd", "addons/gut/gut.gd", "docs/a.md", ".godot/x.gd"])
        self.assertEqual((rc, paths, in_project), (0, ["main.gd", "src"], True))

    def test_lint_paths_are_read_from_the_project_folder(self):
        _, _, paths, in_project = self.lint_call(["src/a.gd"], "src")
        self.assertEqual((paths, in_project), (["src"], True))
        Path("tool.gd").write_text("", encoding="utf-8")  # not in the project: read from the caller's folder
        self.assertEqual(self.lint_call([], "tool.gd")[2], [os.path.abspath("tool.gd")])

    def test_lint_with_nothing_to_lint_is_not_run(self):
        _, out, paths, _ = self.lint_call(["addons/gut/gut.gd"])
        self.assertIsNone(paths)
        self.assertIn("lint: NOT-RUN", out)

    def test_lint_absent_is_not_run_never_pass(self):
        rc, out = self.run_main(self.BASE + ["--lint", "src"], FakeRun({"suite": (0, GREEN)}),
                                lint=False)
        self.assertEqual(rc, 0)
        self.assertIn("lint: NOT-RUN", out)

    def test_godot_absent_is_not_run(self):
        rc, out = self.run_main(self.BASE, FakeRun({}), godot=False)
        self.assertEqual(rc, gc.NOT_RUN)
        self.assertIn("NOT-RUN", out)

    def test_a_folder_with_no_project_file_never_starts_the_engine(self):
        """Godot answers a folder without project.godot with a native box, even headless, and waits."""
        Path("empty").mkdir()
        for folder in ("empty", "nowhere"):
            for mode in (["--import-only"], ["--script", "res://a.gd"], self.BASE[2:]):
                with self.subTest(folder=folder, mode=mode):
                    run = FakeRun({"suite": (0, GREEN)})
                    rc, out = self.run_main(["--project", folder, *mode], run)
                    self.assertEqual((rc, run.calls), (1, []))
                    self.assertIn("no project.godot", out)

    def test_a_command_that_cannot_start_fails_in_a_line_that_names_it(self):
        rc, out = self.run_main(["--project", "game", "--import-only", "--before", "no-such-tool-xyz"], gc.run_process)
        self.assertEqual(rc, 1)
        self.assertIn("no-such-tool-xyz", out)

    def test_an_open_quote_is_a_usage_error(self):
        for argv in (["--before", 'make "gen'], ["--gut", '-gdir="res://tests']):
            err = io.StringIO()
            with self.subTest(argv=argv), redirect_stderr(err), self.assertRaises(SystemExit) as stop:
                gc.parse_args(self.BASE + argv)
            self.assertEqual(stop.exception.code, 2)
            self.assertIn(argv[0], err.getvalue())

    def test_help_shows_an_example(self):
        out = io.StringIO()
        with redirect_stdout(out), self.assertRaises(SystemExit) as stop:
            gc.parse_args(["--help"])
        self.assertEqual(stop.exception.code, 0)
        self.assertIn("python scripts/godot_check.py --project", out.getvalue())

    def test_godot_starts_by_the_resolved_path(self):
        run = FakeRun({"suite": (0, GREEN)})
        out = io.StringIO()
        with redirect_stdout(out):
            gc.main(self.BASE, run=run, have_lint=lambda: False, which=lambda name: f"/shims/{name}.cmd")
        self.assertEqual({c[0] for c in run.calls}, {"/shims/godot.cmd"})

    def test_repeat_prints_each_run(self):
        run = FakeRun({"suite": (0, GREEN)})
        rc, out = self.run_main(self.BASE + ["--repeat", "3"], run)
        self.assertEqual(rc, 0)
        self.assertEqual(out.count("run 1/3"), 1)
        self.assertEqual(out.count("scripts 43/43"), 3)

    def test_import_only_needs_no_expected_totals(self):
        rc, _ = self.run_main(["--project", "game", "--import-only"], FakeRun({}))
        self.assertEqual(rc, 0)

    def test_suite_needs_expected_totals(self):
        with self.assertRaises(SystemExit):
            self.run_main(["--project", "game"], FakeRun({}))

    def test_json_record(self):
        rc, out = self.run_main(self.BASE + ["--json"], FakeRun({"suite": (0, GREEN)}))
        rec = json.loads(out.strip().splitlines()[-1])
        self.assertEqual(rec["verdict"], "PASS")
        self.assertEqual(rec["runs"][0]["scripts"], 43)

    MISSING = ("ERROR: Cannot open file 'res://data/a.json'.",
               "ERROR: Resource file not found: res://icon.png (expected type: Texture2D)",
               "ERROR: Failed loading resource: res://hud.tscn.",
               "Ignoring script res://tests/test_x.gd because it does not extend GutTest")

    def test_a_missing_file_or_an_ignored_script_fails_a_green_suite(self):
        for line in self.MISSING:
            with self.subTest(line=line):
                rc, out = self.run_main(self.BASE, FakeRun({"suite": (0, line + "\n" + GREEN)}))
                self.assertEqual(rc, 1, out)
                self.assertIn(line, out)

    def test_the_import_step_keeps_the_three_markers(self):
        run = FakeRun({"import": (0, "\n".join(self.MISSING)), "suite": (0, GREEN)})
        rc, out = self.run_main(self.BASE, run)
        self.assertEqual(rc, 0, out)

    def benign(self, *lines):
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        self.addCleanup(os.unlink, f.name)
        return ["--benign", f.name]

    def test_a_benign_line_is_dropped_and_counted(self):
        run = FakeRun({"suite": (0, self.MISSING[0] + "\n" + GREEN)})
        rc, out = self.run_main(self.BASE + self.benign(self.MISSING[0], ""), run)
        self.assertEqual(rc, 0, out)
        self.assertIn("1 benign line(s) dropped", out)

    def test_a_benign_line_is_exact_never_a_pattern(self):
        run = FakeRun({"suite": (0, self.MISSING[0] + "\n" + GREEN)})
        rc, out = self.run_main(self.BASE + self.benign("ERROR: Cannot open file"), run)
        self.assertEqual(rc, 1, out)

    def test_a_missing_benign_file_is_a_usage_error(self):
        with self.assertRaises(SystemExit) as e, redirect_stderr(io.StringIO()) as err:
            self.run_main(self.BASE + ["--benign", "no/such/file.txt"], FakeRun({"suite": (0, GREEN)}))
        self.assertEqual(e.exception.code, 2)
        self.assertIn("no/such/file.txt", err.getvalue())

    SCRIPT = ["--project", "game", "--script", "res://tools/check_x.gd"]

    def test_a_script_passes_on_exit_zero_and_a_clean_log_with_no_totals(self):
        rc, out = self.run_main(self.SCRIPT, FakeRun({"suite": (0, "[check] OK\n")}))
        self.assertEqual(rc, 0, out)
        self.assertIn("script run 1/1: exit 0", out)
        self.assertNotIn("suite run", out)

    def test_a_script_fails_on_its_exit_a_marker_or_a_missing_line(self):
        for answer, extra in (((1, "[check] OK\n"), []), ((0, "SCRIPT ERROR: x\n[check] OK\n"), []),
                              ((0, self.MISSING[1] + "\n"), []), ((0, ""), ["--expect-line", "[check] OK"])):
            with self.subTest(answer=answer, extra=extra):
                rc, out = self.run_main(self.SCRIPT + extra, FakeRun({"suite": answer}))
                self.assertEqual(rc, 1, out)

    def test_a_script_prints_the_line_it_was_expected_to(self):
        rc, out = self.run_main(self.SCRIPT + ["--expect-line", "[check] OK"],
                                FakeRun({"suite": (0, "boot\n[check] OK, 9 nodes\n")}))
        self.assertEqual(rc, 0, out)

    def test_a_script_given_totals_is_still_held_to_them(self):
        totals = ["--expect-scripts", "43", "--expect-tests", "411"]
        self.assertEqual(self.run_main(self.SCRIPT + totals, FakeRun({"suite": (0, GREEN)}))[0], 0)
        self.assertEqual(self.run_main(self.SCRIPT + totals, FakeRun({"suite": (0, "OK\n")}))[0], 1)

    def test_script_flags_that_do_not_fit_are_refused(self):
        for argv in (["--script", "x", "--expect-tests", "1"], ["--script", "x", "--expect-line", " "],
                     ["--expect-line", "x", "--expect-scripts", "1", "--expect-tests", "1"],
                     ["--parse-all", "--benign", "x"], ["--parse-all", "--expect-line", "x"],
                     ["--import-only", "--benign", "x"]):
            with self.subTest(argv=argv), self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
                gc.parse_args(["--project", "game", *argv])


ONE_LOG = "Totals\n------\nScripts {:>11}\nTests {:>13}\nPassing Tests {:>5}\n"
ONE_CONFIG = {"dirs": ["res://tests/"], "configured_dirs": ["res://tests/"], "tests": ["res://tests/test_b.gd"],
              "selected": "test_b.gd", "junit_xml_file": "res://all.xml", "include_subdirs": True, "log_level": 3,
              "pre_run_script": "res://tests/pre.gd", "post_run_script": "res://tests/post.gd"}


class OneRun(FakeRun):
    """A FakeRun that also reads the config file GUT was pointed at, which is gone after the run."""
    config = config_path = None

    def __call__(self, cmd, cwd=None, timeout=None):
        for arg in cmd:
            if arg.startswith("-gconfig="):
                self.config_path = Path(arg.partition("=")[2])
                self.config = json.loads(self.config_path.read_text(encoding="utf-8"))
        return super().__call__(cmd, cwd, timeout)


class One(unittest.TestCase):
    PLAIN = "extends GutTest\nfunc test_a():\n\tpass\n"
    INNER = PLAIN + "class TestX extends GutTest:\n\tfunc test_x():\n\t\tpass\n" \
                    "class TestY:\n\textends GutTest\nclass Helper:\n\tvar n = 1\n"

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name) / "my game"
        (self.root / "tests").mkdir(parents=True)
        (self.root / "project.godot").write_text("config_version=5\n", encoding="utf-8")
        (self.root / "tests/test_a.gd").write_text(self.PLAIN, encoding="utf-8")
        (self.root / ".gutconfig.json").write_text(json.dumps(ONE_CONFIG), encoding="utf-8")

    def one(self, log, *extra, path="res://tests/test_a.gd", code=0):
        run, out = OneRun({"suite": (code, log)}), io.StringIO()
        with redirect_stdout(out):
            rc = gc.main(["--project", str(self.root), "--one", path, *extra], run=run,
                         have_lint=lambda: False, which=lambda name: name)
        return rc, out.getvalue(), run

    def test_the_config_keeps_the_hooks_and_holds_one_test(self):
        rc, out, run = self.one(ONE_LOG.format(1, 1, 1))
        self.assertEqual(rc, 0, out)
        self.assertEqual(run.config, {"tests": ["res://tests/test_a.gd"], "include_subdirs": True, "log_level": 3,
                                      "pre_run_script": "res://tests/pre.gd",
                                      "post_run_script": "res://tests/post.gd"})
        self.assertFalse(run.config_path.exists())
        self.assertNotIn(self.root, run.config_path.parents)
        self.assertEqual(json.loads((self.root / ".gutconfig.json").read_text(encoding="utf-8")), ONE_CONFIG)

    def test_a_project_with_no_config_still_gets_one_test(self):
        (self.root / ".gutconfig.json").unlink()
        rc, out, run = self.one(ONE_LOG.format(1, 1, 1))
        self.assertEqual((rc, run.config), (0, {"tests": ["res://tests/test_a.gd"]}), out)

    def test_a_path_in_the_project_becomes_a_res_path(self):
        for path in ("tests/test_a.gd", str(self.root / "tests" / "test_a.gd")):
            with self.subTest(path=path):
                rc, out, run = self.one(ONE_LOG.format(1, 1, 1), path=path)
                self.assertEqual((rc, run.config["tests"]), (0, ["res://tests/test_a.gd"]), out)

    def test_a_larger_count_fails_and_says_the_whole_suite_ran(self):
        for log in (ONE_LOG.format(312, 4000, 4000), "ERROR: Cannot open file 'x'\n" + ONE_LOG.format(2, 9, 9)):
            with self.subTest(log=log):
                rc, out, _ = self.one(log)
                self.assertEqual(rc, 1, out)
                self.assertIn("the whole suite ran", out)

    def test_inner_test_classes_count_as_scripts(self):
        (self.root / "tests/test_a.gd").write_text(self.INNER, encoding="utf-8")
        for scripts, want in ((3, 0), (1, 0), (2, 1), (4, 1)):
            with self.subTest(scripts=scripts):
                self.assertEqual(self.one(ONE_LOG.format(scripts, 3, 3))[0], want)

    def test_an_inner_class_gut_ignored_is_not_counted(self):
        (self.root / "tests/test_a.gd").write_text(self.INNER, encoding="utf-8")
        log = "Ignoring Inner Class TestY because it does not extend GutTest\n"
        self.assertEqual(self.one(log + ONE_LOG.format(2, 2, 2))[0], 0)
        self.assertEqual(self.one(log + ONE_LOG.format(3, 2, 2))[0], 1)

    def test_a_missing_file_never_starts_the_engine(self):
        (self.root.parent / "test_out.gd").write_text(self.PLAIN, encoding="utf-8")
        for path in ("res://tests/test_zz.gd", "tests/test_zz.gd", "res://tests", "res://../test_out.gd",
                     str(self.root.parent / "test_out.gd")):
            with self.subTest(path=path):
                rc, out, run = self.one(ONE_LOG.format(1, 1, 1), path=path)
                self.assertEqual((rc, run.calls), (1, []), out)
                self.assertIn("no such file in the project", out)

    def test_a_config_that_cannot_be_read_never_starts_the_engine(self):
        for text in ("{not json", "[1]"):
            with self.subTest(text=text):
                (self.root / ".gutconfig.json").write_text(text, encoding="utf-8")
                rc, out, run = self.one(ONE_LOG.format(1, 1, 1))
                self.assertEqual((rc, run.calls), (1, []), out)
                self.assertIn(".gutconfig.json", out)

    def test_a_file_gut_could_not_find_or_parse_fails_and_says_so(self):
        for line in ("[ERROR]:  Could not find script:  res://tests/test_a.gd",
                     "  !!! res://tests/test_a.gd could not be loaded",
                     "SCRIPT ERROR: Parse Error: Expected parameter name."):
            for tail in ("", ONE_LOG.format(1, 1, 1)):
                with self.subTest(line=line, tail=tail):
                    rc, out, _ = self.one(line + "\n" + tail)
                    self.assertEqual(rc, 1, out)
                    self.assertIn(line.strip(), out)

    def test_a_failure_no_summary_a_bad_exit_or_a_wrong_total_fails(self):
        for log, extra, code in ((ONE_LOG.format(1, 3, 2), (), 0), ("", (), 0), (ONE_LOG.format(1, 1, 1), (), 1),
                                 (ONE_LOG.format(1, 1, 1), ("--expect-scripts", "1", "--expect-tests", "2"), 0)):
            with self.subTest(log=log, extra=extra, code=code):
                self.assertEqual(self.one(log, *extra, code=code)[0], 1)

    def test_one_goes_with_no_other_choice_of_what_to_run(self):
        for argv in (["--gut", "x"], ["--script", "x"], ["--parse-all"], ["--expect-tests", "1"]):
            with self.subTest(argv=argv), self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
                gc.parse_args(["--project", "game", "--one", "a.gd", *argv])


PARSE_ERROR = "SCRIPT ERROR: Parse Error: Expected parameter name.\n   at: GDScript::reload (x.gd:2)\n"


class FakeParse:
    """Answers a parse by the script's name; the two controls behave unless told otherwise."""

    def __init__(self, answers=None, broken_control=(1, PARSE_ERROR), valid_control=(0, "")):
        self.answers = answers or {}
        self.broken_control, self.valid_control = broken_control, valid_control
        self.calls = []

    def __call__(self, cmd, cwd=None, timeout=None):
        self.calls.append(cmd)
        if "--import" in cmd:
            return self.answers.get("import", (0, ""))
        script = cmd[-1]
        if script.endswith("control_broken.gd"):
            return self.broken_control
        if script.endswith("control_valid.gd"):
            return self.valid_control
        return self.answers.get(script, (0, ""))

    def parsed(self):
        return sorted(c[-1] for c in self.calls if "--check-only" in c and "control_" not in c[-1])


class ParseAll(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)

    def tree(self, *paths):
        for rel in paths:
            f = self.root / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("config_version=5\n" if rel.endswith("project.godot") else "extends RefCounted\n",
                         encoding="utf-8")

    def go(self, run, *argv, godot=True):
        out = io.StringIO()
        with redirect_stdout(out):
            rc = gc.main(["--project", str(self.root), "--parse-all", *argv], run=run,
                         have_lint=lambda: False, which=lambda name: name if godot else None)
        return rc, out.getvalue()

    def test_every_folder_is_parsed_not_only_the_linted_ones(self):
        self.tree("project.godot", "src/a.gd", "tests/t.gd", "tools/helper.gd", "addons/x/p.gd", "a.gd")
        run = FakeParse()
        rc, out = self.go(run)
        self.assertEqual(rc, 0, out)
        self.assertEqual(run.parsed(), ["res://a.gd", "res://addons/x/p.gd", "res://src/a.gd",
                                        "res://tests/t.gd", "res://tools/helper.gd"])
        self.assertIn("5 found · 5 parsed · 0 failed · 0 excluded", out)
        self.assertIn("PASS", out)

    def test_parse_uses_check_only_headless(self):
        self.tree("project.godot", "a.gd")
        run = FakeParse()
        self.go(run)
        self.assertEqual(run.calls[-1], ["godot", "--headless", "--path", str(self.root.resolve()),
                                         "--check-only", "-s", "res://a.gd"])

    def test_a_broken_helper_outside_the_linted_folders_fails_by_name(self):
        self.tree("project.godot", "src/a.gd", "tools/check_hud.gd")
        rc, out = self.go(FakeParse({"res://tools/check_hud.gd": (1, PARSE_ERROR)}))
        self.assertEqual(rc, 1)
        self.assertIn("FAIL tools/check_hud.gd: SCRIPT ERROR: Parse Error", out)
        self.assertIn("2 found · 1 parsed · 1 failed", out)

    def test_a_marker_at_exit_zero_fails(self):
        self.tree("project.godot", "a.gd")
        rc, _ = self.go(FakeParse({"res://a.gd": (0, PARSE_ERROR)}))
        self.assertEqual(rc, 1)

    def test_a_crash_with_no_marker_fails(self):
        self.tree("project.godot", "a.gd")
        rc, out = self.go(FakeParse({"res://a.gd": (-11, "")}))
        self.assertEqual(rc, 1)
        self.assertIn("exit -11", out)

    def crashing(self, *replies):
        """A FakeParse whose a.gd gives each reply in turn."""
        left, run = list(replies), FakeParse()
        plain = run.__call__

        def call(cmd, cwd=None, timeout=None):
            got = plain(cmd, cwd=cwd, timeout=timeout)
            return left.pop(0) if cmd[-1] == "res://a.gd" else got
        return call, left

    def test_one_engine_crash_is_retried_and_noted(self):
        self.tree("project.godot", "a.gd")
        for crash in (-11, 0xC06D007F):
            run, left = self.crashing((crash, ""), (0, ""))
            rc, out = self.go(run)
            self.assertEqual((rc, left), (0, []), out)
            self.assertIn("1 found · 1 parsed · 0 failed", out)
            self.assertIn(f"note a.gd: Godot crashed (exit {crash}", out)

    def test_a_second_crash_or_an_error_on_the_retry_fails(self):
        self.tree("project.godot", "a.gd")
        for second in ((0xC06D007F, ""), (1, PARSE_ERROR)):
            run, left = self.crashing((0xC06D007F, ""), second)
            rc, out = self.go(run)
            self.assertEqual((rc, left), (1, []), out)
            self.assertIn("FAIL a.gd", out)

    def test_an_error_marker_a_plain_exit_a_timeout_and_a_stopped_run_are_never_retried(self):
        self.tree("project.godot", "a.gd")
        for first in ((-11, PARSE_ERROR), (1, ""), (124, "timed out"), (-2, ""), (-15, ""), (0xC000013A, "")):
            run, left = self.crashing(first, (0, ""))
            rc, out = self.go(run)
            self.assertEqual((rc, len(left)), (1, 1), out)

    def test_a_control_that_parses_clean_is_not_run_and_no_file_is_parsed(self):
        self.tree("project.godot", "a.gd")
        run = FakeParse(broken_control=(0, ""))
        rc, out = self.go(run)
        self.assertEqual(rc, gc.NOT_RUN)
        self.assertIn("control: NOT-RUN", out)
        self.assertNotIn("PASS", out)
        self.assertEqual(run.parsed(), [])

    def test_a_control_rejected_with_no_marker_is_not_run(self):
        self.tree("project.godot", "a.gd")
        self.assertEqual(self.go(FakeParse(broken_control=(1, "")))[0], gc.NOT_RUN)

    def test_a_valid_control_rejected_is_not_run(self):
        self.tree("project.godot", "a.gd")
        rc, out = self.go(FakeParse(valid_control=(1, PARSE_ERROR)))
        self.assertEqual(rc, gc.NOT_RUN)
        self.assertIn("valid script was rejected", out)

    def test_the_controls_take_the_res_route_under_godot_and_leave_nothing(self):
        self.tree("project.godot", "a.gd")
        run = FakeParse()
        self.go(run)
        controls = [c[-1] for c in run.calls if "control_" in c[-1]]
        self.assertEqual(len(controls), 2)
        for c in controls:
            self.assertTrue(c.startswith("res://.godot/"), c)
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["a.gd", "project.godot"])

    def test_a_control_cache_folder_that_was_there_stays(self):
        self.tree("project.godot", "a.gd", ".godot/keep.txt")
        self.go(FakeParse())
        self.assertEqual([p.name for p in (self.root / ".godot").iterdir()], ["keep.txt"])

    def test_a_linked_folder_holding_scripts_fails_by_name(self):
        self.tree("project.godot", "a.gd", "shared/x.gd", "shared/y.gd")
        with unittest.mock.patch.object(gc.os.path, "islink", lambda p: Path(p).name == "shared"):
            run = FakeParse()
            rc, out = self.go(run)
        self.assertEqual(rc, 1, out)
        self.assertIn("FAIL shared: linked folder holding 2 .gd file(s)", out)
        self.assertEqual(run.parsed(), ["res://a.gd"])

    def test_a_linked_folder_with_no_script_is_only_a_note(self):
        self.tree("project.godot", "a.gd", "assets/x.txt")
        with unittest.mock.patch.object(gc.os.path, "islink", lambda p: Path(p).name == "assets"):
            rc, out = self.go(FakeParse())
        self.assertEqual(rc, 0, out)
        self.assertIn("note assets: linked folder with no .gd file", out)

    def test_a_linked_folder_can_be_excluded_with_its_reason(self):
        self.tree("project.godot", "a.gd", "shared/x.gd")
        with unittest.mock.patch.object(gc.os.path, "islink", lambda p: Path(p).name == "shared"):
            rc, out = self.go(FakeParse(), "--exclude", "shared=parsed in its own repo")
        self.assertEqual(rc, 0, out)
        self.assertIn("excluded shared: parsed in its own repo", out)

    def test_nothing_to_parse_fails(self):
        self.tree("project.godot")
        rc, out = self.go(FakeParse())
        self.assertEqual(rc, 1)
        self.assertIn("nothing was parsed", out)

    def test_a_missing_folder_fails_never_clean(self):
        out = io.StringIO()
        with redirect_stdout(out):
            rc = gc.main(["--project", str(self.root / "gone"), "--parse-all"], run=FakeParse(),
                         have_lint=lambda: False, which=lambda name: name)
        self.assertEqual(rc, 1)
        self.assertIn("folder could not be read", out.getvalue())

    def test_an_unreadable_folder_is_named_and_fails(self):
        self.tree("project.godot", "a.gd")
        real = os.walk

        def walk(root, **kw):
            if "topdown" not in kw:  # the temp folder's own clean-up walks too
                kw["onerror"](OSError(13, "denied", "locked/dir"))
            return real(root, **kw)

        with unittest.mock.patch.object(gc.os, "walk", walk):
            rc, out = self.go(FakeParse())
        self.assertEqual(rc, 1)
        self.assertIn("FAIL locked/dir: folder could not be read", out)

    def test_exclusion_is_printed_with_its_reason_and_not_parsed(self):
        self.tree("project.godot", "a.gd", "fixtures/broken_on_purpose.gd")
        run = FakeParse({"res://fixtures/broken_on_purpose.gd": (1, PARSE_ERROR)})
        rc, out = self.go(run, "--exclude", "fixtures/broken_on_purpose.gd=a parser test's input")
        self.assertEqual(rc, 0, out)
        self.assertIn("excluded fixtures/broken_on_purpose.gd: a parser test's input", out)
        self.assertEqual(run.parsed(), ["res://a.gd"])

    def test_an_exclusion_that_matches_nothing_fails(self):
        self.tree("project.godot", "a.gd")
        rc, out = self.go(FakeParse(), "--exclude", "old/gone.gd=retired")
        self.assertEqual(rc, 1)
        self.assertIn("--exclude old/gone.gd: matches no file", out)

    def test_excluding_every_file_proves_nothing(self):
        self.tree("project.godot", "a.gd")
        self.assertEqual(self.go(FakeParse(), "--exclude", "a.gd=why")[0], 1)

    def test_a_file_in_no_project_fails(self):
        self.tree("game/project.godot", "game/a.gd", "scripts/orphan.gd")
        rc, out = self.go(FakeParse())
        if (self.root.parent / "project.godot").exists():
            self.skipTest("a project.godot sits above the temp folder")
        self.assertEqual(rc, 1)
        self.assertIn("FAIL scripts/orphan.gd: in no project", out)

    def test_a_nested_project_is_imported_and_parsed_as_itself(self):
        self.tree("project.godot", "a.gd", "demo/project.godot", "demo/b.gd")
        run = FakeParse()
        rc, _ = self.go(run)
        self.assertEqual(rc, 0)
        self.assertEqual(run.parsed(), ["res://a.gd", "res://b.gd"])
        self.assertEqual(sum("--import" in c for c in run.calls), 2)

    def test_hidden_folders_are_skipped(self):
        self.tree("project.godot", "a.gd", ".godot/cache.gd", ".git/x.gd")
        run = FakeParse()
        self.go(run)
        self.assertEqual(run.parsed(), ["res://a.gd"])

    def test_a_failed_import_fails_but_every_file_is_still_named(self):
        self.tree("project.godot", "a.gd")
        run = FakeParse({"import": (1, "")})
        rc, _ = self.go(run)
        self.assertEqual(rc, 1)
        self.assertEqual(run.parsed(), ["res://a.gd"])

    def test_import_markers_do_not_stop_the_per_file_list(self):
        self.tree("project.godot", "a.gd", "b.gd")
        rc, out = self.go(FakeParse({"import": (0, PARSE_ERROR), "res://a.gd": (1, PARSE_ERROR)}))
        self.assertEqual(rc, 1)
        self.assertIn("FAIL a.gd", out)
        self.assertIn("1 parsed", out)

    def test_godot_absent_is_not_run(self):
        self.tree("project.godot", "a.gd")
        rc, out = self.go(FakeParse(), godot=False)
        self.assertEqual(rc, gc.NOT_RUN)

    def test_before_runs_first_and_a_failure_stops(self):
        self.tree("project.godot", "a.gd")
        run = FakeParse({"import": (0, "")})
        calls = []

        def spy(cmd, cwd=None, timeout=None):
            calls.append(cmd[0])
            return (1, "") if cmd[0] == "make" else run(cmd, cwd, timeout)

        rc, _ = self.go(spy, "--before", "make gen")
        self.assertEqual((rc, calls), (1, ["make"]))

    def test_json_record(self):
        self.tree("project.godot", "a.gd", "b.gd")
        rc, out = self.go(FakeParse({"res://b.gd": (1, PARSE_ERROR)}), "--json")
        rec = json.loads(out.strip().splitlines()[-1])
        self.assertEqual((rec["verdict"], rec["parse"]["found"], rec["parse"]["parsed"]), ("FAIL", 2, 1))
        self.assertEqual(rec["parse"]["failed"][0]["path"], "b.gd")

    def test_usage(self):
        for argv in (["--parse-all", "--gut", "x"], ["--parse-all", "--expect-tests", "1"],
                     ["--parse-all", "--lint", "src"], ["--parse-all", "--lint"], ["--parse-all", "--import-only"],
                     ["--parse-all", "--script", "x"], ["--parse-all", "--exclude", "nowhy"],
                     ["--parse-all", "--jobs", "0"], ["--exclude", "a=b", "--import-only"]):
            with self.subTest(argv=argv), self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
                gc.parse_args(["--project", "game", *argv])


class RunProcess(unittest.TestCase):
    def test_timeout_is_a_failure_not_a_hang(self):
        rc, out = gc.run_process([sys.executable, "-c", "import time; time.sleep(30)"], timeout=1)
        self.assertEqual(rc, 124)
        self.assertIn("timed out", out)

    def _hung_grandchild_returns_at_the_timeout(self, cmd):
        start = time.monotonic()
        rc, out = gc.run_process(cmd, timeout=2)
        self.assertLess(time.monotonic() - start, 10)
        self.assertEqual(rc, 124)

    def test_a_hung_grandchild_holding_the_pipe_does_not_hang_the_check(self):
        inner = "import time; time.sleep(15)"
        code = f"import subprocess, sys; subprocess.run([sys.executable, '-c', {inner!r}])"
        self._hung_grandchild_returns_at_the_timeout([sys.executable, "-c", code])

    @unittest.skipUnless(os.name == "nt", "the .cmd shim shape exists only on Windows")
    def test_a_hung_godot_under_a_cmd_shim_does_not_hang_the_check(self):
        self._hung_grandchild_returns_at_the_timeout(
            ["cmd", "/c", sys.executable, "-c", "import time; time.sleep(15)"])

    def test_output_and_exit_code_still_come_back(self):
        rc, out = gc.run_process([sys.executable, "-c", "import sys; print('hello'); sys.exit(3)"], timeout=30)
        self.assertEqual(rc, 3)
        self.assertIn("hello", out)


@unittest.skipIf(shutil.which("godot") is None, "no Godot on PATH; the real parse cannot run")
class LiveParse(unittest.TestCase):
    """The real binary on a small project: the positive control, class_name lookups, no script run."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.root = Path(cls.dir.name)
        for rel, body in {
            "project.godot": "config_version=5\n[application]\nconfig/name=\"t\"\n",
            "base.gd": "class_name LiveBase\nextends RefCounted\nfunc a() -> int:\n\treturn 1\n",
            "src/child.gd": "extends LiveBase\nfunc b() -> int:\n\treturn a()\n",
            "tools/runs.gd": "extends SceneTree\nfunc _init():\n\tprint(\"SCRIPT ERROR: ran\")\n\tquit(3)\n",
            "tools/broken.gd": "extends RefCounted\nfunc x(:\n\tpass\n",
            "tools/shadow.gd": "@tool\nextends EditorPlugin\nfunc _run_scene() -> void:\n\tpass\n",
        }.items():
            f = cls.root / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(body, encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls.dir.cleanup()

    def go(self, *argv):
        out = io.StringIO()
        with redirect_stdout(out):
            rc = gc.main(["--project", str(self.root), "--parse-all", *argv])
        return rc, out.getvalue()

    def test_broken_and_shadowing_scripts_fail_and_the_rest_pass(self):
        rc, out = self.go()
        self.assertEqual(rc, 1, out)
        self.assertIn("control: a broken script was rejected", out)
        self.assertIn("5 found · 3 parsed · 2 failed", out)
        self.assertIn("FAIL tools/broken.gd", out)
        self.assertIn("FAIL tools/shadow.gd: SCRIPT ERROR: Parse Error: The function signature", out)
        self.assertNotIn("FAIL tools/runs.gd", out)  # the parse did not run its _init
        self.assertNotIn("FAIL src/child.gd", out)   # class_name resolved after the import

    def test_excluding_the_broken_ones_passes(self):
        rc, out = self.go("--exclude", "tools/broken.gd=input for a test",
                          "--exclude", "tools/shadow.gd=input for a test")
        self.assertEqual(rc, 0, out)
        self.assertIn("5 found · 3 parsed · 0 failed · 2 excluded", out)
        self.assertEqual(list((self.root / ".godot").glob("godot-check-control-*")), [])

    def test_static_initialisers_run_under_check_only_as_the_reference_warns(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "project.godot").write_text("config_version=5\n", encoding="utf-8")
            (root / "statics.gd").write_text(
                "extends RefCounted\n"
                "static var x = _boom()\n"
                "static func _boom() -> int:\n"
                "\tFileAccess.open(\"res://var_ran.txt\", FileAccess.WRITE).store_string(\"x\")\n"
                "\treturn 1\n"
                "static func _static_init() -> void:\n"
                "\tFileAccess.open(\"res://init_ran.txt\", FileAccess.WRITE).store_string(\"x\")\n",
                encoding="utf-8")
            out = io.StringIO()
            with redirect_stdout(out):
                rc = gc.main(["--project", d, "--parse-all"])
            self.assertEqual(rc, 0, out.getvalue())
            self.assertTrue((root / "var_ran.txt").is_file())
            self.assertTrue((root / "init_ran.txt").is_file())


if __name__ == "__main__":
    unittest.main()
