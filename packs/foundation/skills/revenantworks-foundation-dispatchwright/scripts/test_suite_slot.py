"""Tests for suite_slot.py: argument parsing, the suite-process count and the full-check queue.

    python -m unittest discover -s scripts -p "test_*.py"

The process listing is always replaced by plain strings. Only the full-check tests start
processes, short stubs that queue in a temp folder; no test touches the real `~/.dispatch`.
"""
import contextlib
import datetime as dt
import io
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import suite_slot  # noqa: E402

QUIET = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
LIMIT = 240  # seconds; each wait takes a few at most, and the machine is often full


class ParseArgs(unittest.TestCase):
    def test_defaults_and_double_dash(self):
        a = suite_slot.parse_args(["--", "python", "-m", "unittest", "discover"])
        self.assertEqual(a.cap, 4)
        self.assertIsNone(a.cwd)
        self.assertEqual(a.cmd, ["python", "-m", "unittest", "discover"])

    def test_cap_and_cwd(self):
        a = suite_slot.parse_args(["--cap", "2", "--cwd", "repo", "--", "godot", "--headless"])
        self.assertEqual((a.cap, a.cwd), (2, "repo"))
        self.assertEqual(a.cmd, ["godot", "--headless"])

    def test_command_flags_after_double_dash_stay_the_commands(self):
        a = suite_slot.parse_args(["--", "python", "tools/ci_local.py", "--cap", "9"])
        self.assertEqual(a.cap, 4)
        self.assertEqual(a.cmd, ["python", "tools/ci_local.py", "--cap", "9"])

    def test_command_without_double_dash(self):
        a = suite_slot.parse_args(["pytest", "-q"])
        self.assertEqual(a.cmd, ["pytest", "-q"])

    def test_no_command_is_an_error(self):
        with self.assertRaises(SystemExit):
            suite_slot.parse_args(["--cap", "3"])
        with self.assertRaises(SystemExit):
            suite_slot.parse_args(["--"])

    def test_cap_below_one_is_an_error(self):
        with self.assertRaises(SystemExit):
            suite_slot.parse_args(["--cap", "0", "--", "pytest"])


class SuiteCount(unittest.TestCase):
    def test_suite_lines_match(self):
        for line in [
            r"python.exe -m unittest discover -s tools -p test_*.py",
            "python3 -m pytest -q tests",
            "python tools/ci_local.py",
            "python scripts/ci-local.py --fast",
            "python tools/warden_suites.py",
            "Godot_v4.5-stable_win64.exe --headless -s addons/gut/gut_cmdln.gd",
            "godot --path game --headless --import",
        ]:
            with self.subTest(line=line):
                self.assertTrue(suite_slot.is_suite(line))

    def test_other_lines_do_not_match(self):
        for line in [
            "",
            "python -m http.server 8000",
            "python scripts/build.py --check",
            "godot --editor --path game",
            "python suite_slot.py -- python -m unittest discover",
        ]:
            with self.subTest(line=line):
                self.assertFalse(suite_slot.is_suite(line))

    def test_each_process_counts(self):
        lines = [
            "python tools/ci_local.py",
            "godot --headless -s addons/gut/gut_cmdln.gd -gdir=res://a",
            "godot --headless -s addons/gut/gut_cmdln.gd -gdir=res://b",
            "godot --headless -s addons/gut/gut_cmdln.gd -gdir=res://c",
            "python -m http.server",
            "python suite_slot.py --cap 4 -- python -m pytest",
        ]
        self.assertEqual(suite_slot.count_suites(lines), 4)

    def test_running_suites_reads_the_listing(self):
        listing = lambda: ["python -m pytest", "python -m unittest", "node server.js"]
        self.assertEqual(suite_slot.running_suites(listing), 2)


class WrapperCountsOnce(unittest.TestCase):
    """A suite process under a counted suite process shares its slot (A22)."""

    def test_wrapper_and_its_suite_child_are_one_slot(self):
        procs = [
            (10, 1, "python ci_stamp.py -- python tools/ci_local.py"),
            (11, 10, "python tools/ci_local.py"),
            (12, 11, "python -m unittest discover -s tools"),
        ]
        self.assertEqual(suite_slot.count_slots(procs), 1)

    def test_a_non_suite_shell_between_does_not_split_the_slot(self):
        procs = [
            (20, 1, "python tools/ci_local.py"),
            (21, 20, "cmd /c call.bat"),
            (22, 21, "python -m unittest discover"),
        ]
        self.assertEqual(suite_slot.count_slots(procs), 1)

    def test_separate_suites_under_one_plain_parent_each_count(self):
        procs = [
            (30, 1, "bash"),
            (31, 30, "python -m pytest -q a"),
            (32, 30, "python -m pytest -q b"),
        ]
        self.assertEqual(suite_slot.count_slots(procs), 2)

    def test_godots_under_a_plain_runner_each_count(self):
        procs = [(40, 1, "python run_all.py")] + [
            (41 + i, 40, f"godot --headless -s gut_cmdln.gd -gdir=res://{i}") for i in range(3)]
        self.assertEqual(suite_slot.count_slots(procs), 3)

    def test_the_slot_runners_own_child_counts(self):
        procs = [
            (50, 1, "python suite_slot.py -- python -m pytest"),
            (51, 50, "python -m pytest"),
        ]
        self.assertEqual(suite_slot.count_slots(procs), 1)

    def test_a_parent_loop_ends(self):
        procs = [(60, 61, "python -m pytest"), (61, 60, "bash"), (70, 70, "python -m unittest")]
        self.assertEqual(suite_slot.count_slots(procs), 2)

    def test_parse_listing_reads_pid_ppid_and_command(self):
        out = "10\t1\tpython -m pytest -q\n\n11\t10\t\nbad line\n"
        self.assertEqual(suite_slot.parse_listing(out),
                         [(10, 1, "python -m pytest -q"), (11, 10, "")])

    def test_running_suites_counts_slots_from_the_listing(self):
        listing = lambda: [(1, 0, "python tools/ci_local.py"), (2, 1, "python -m unittest"),
                           (3, 0, "python -m pytest")]
        self.assertEqual(suite_slot.running_suites(listing), 2)


NOW = dt.datetime(2026, 10, 16, 22, 30, tzinfo=dt.timezone.utc)


class CapFile(unittest.TestCase):
    """The cap file: {"cap": N, "until": ISO UTC, "cpu_target": P}; only temp files are read."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = Path(self.dir.name) / "suite-cap.json"

    def tearDown(self):
        self.dir.cleanup()

    def write(self, text):
        self.path.write_text(text, encoding="utf-8")

    def cap(self, override=None):
        return suite_slot.current_cap(override, self.path, NOW)

    def test_unexpired_cap_is_used(self):
        self.write('{"cap": 6, "until": "2026-10-17T04:00:00Z"}')
        self.assertEqual(self.cap(), 6)

    def test_expired_cap_falls_back(self):
        self.write('{"cap": 6, "until": "2026-10-16T22:00:00Z"}')
        self.assertEqual(self.cap(), 4)

    def test_missing_and_malformed_files_fall_back(self):
        self.assertEqual(self.cap(), 4)  # no file
        for text in ["not json", "[]", '{"cap": 6}', '{"until": "2026-10-17T04:00:00Z"}',
                     '{"cap": "6", "until": "2026-10-17T04:00:00Z"}',
                     '{"cap": 0, "until": "2026-10-17T04:00:00Z"}',
                     '{"cap": true, "until": "2026-10-17T04:00:00Z"}',
                     '{"cap": 6, "until": "tomorrow"}']:
            with self.subTest(text=text):
                self.write(text)
                self.assertEqual(self.cap(), 4)

    def test_cap_flag_wins(self):
        self.write('{"cap": 6, "until": "2026-10-17T04:00:00Z"}')
        self.assertEqual(self.cap(2), 2)

    def test_parse_args_keeps_the_override_apart(self):
        self.assertIsNone(suite_slot.parse_args(["--", "pytest"]).cap_override)
        self.assertEqual(suite_slot.parse_args(["--cap", "3", "--", "pytest"]).cap_override, 3)

    def test_cpu_target(self):
        self.assertEqual(suite_slot.cpu_target(self.path), 75)  # no file
        self.write('{"cap": 6, "until": "2026-10-16T22:00:00Z", "cpu_target": 60}')
        self.assertEqual(suite_slot.cpu_target(self.path), 60)
        for text in ["nope", '{"cpu_target": 0}', '{"cpu_target": 150}', '{"cpu_target": "60"}']:
            with self.subTest(text=text):
                self.write(text)
                self.assertEqual(suite_slot.cpu_target(self.path), 75)


class Admission(unittest.TestCase):
    def test_below_two_always_admits(self):
        self.assertTrue(suite_slot.admit(0, 4, 99.0, 75))
        self.assertTrue(suite_slot.admit(1, 1, 99.0, 75))

    def test_under_cap_needs_cpu_under_target(self):
        self.assertTrue(suite_slot.admit(3, 4, 60.0, 75))
        self.assertFalse(suite_slot.admit(3, 4, 80.0, 75))
        self.assertFalse(suite_slot.admit(3, 4, 75.0, 75))

    def test_the_hard_cap_holds(self):
        self.assertFalse(suite_slot.admit(4, 4, 5.0, 75))

    def test_no_cpu_reading_leaves_the_cap_alone(self):
        self.assertTrue(suite_slot.admit(3, 4, None, 75))
        self.assertFalse(suite_slot.admit(4, 4, None, 75))

    def test_cpu_now_uses_the_stubbed_reading(self):
        reads = iter([(100, 1000), (150, 1100)])  # 50 idle of 100 ticks: 50% busy
        slept = []
        got = suite_slot.cpu_now(3.0, read=lambda: next(reads), sleep=slept.append)
        self.assertAlmostEqual(got, 50.0)
        self.assertEqual(slept, [3.0])

    def test_cpu_now_without_a_reading_is_none(self):
        self.assertIsNone(suite_slot.cpu_now(3.0, read=lambda: None, sleep=lambda s: None))

    def test_busy_percent_bounds(self):
        self.assertIsNone(suite_slot.busy_percent((5, 10), (5, 10)))
        self.assertEqual(suite_slot.busy_percent((0, 0), (0, 100)), 100.0)


class PerfLog(unittest.TestCase):
    NAMES = ["disk_idle", "mem_avail_mb"]

    def test_typeperf_parser(self):
        got = suite_slot.parse_typeperf('"10/16/2026 22:31:05.123","92.5","8100"\n', self.NAMES)
        self.assertEqual(got, {"disk_idle": 92.5, "mem_avail_mb": 8100.0})
        for line in ['"(PDH-CSV 4.0)","\\\\host\\PhysicalDisk(_Total)\\% Idle Time","\\\\host\\Memory"',
                     "", "Exiting, please wait...", '"10/16/2026 22:31:15.123"," ","8000"',
                     '"10/16/2026 22:31:20.123","90"']:
            with self.subTest(line=line):
                self.assertIsNone(suite_slot.parse_typeperf(line, self.NAMES))

    def test_the_real_counter_list_parses(self):
        names = list(suite_slot.COUNTERS)
        line = '"10/16/2026 22:31:05.123",' + ",".join(f'"{i}"' for i in range(len(names)))
        self.assertEqual(len(suite_slot.parse_typeperf(line, names)), len(names))

    def test_rig_summary_from_canned_rows(self):
        rows = [{"disk_idle": 90.0, "disk_read_mbs": 1048576.0, "mem_avail_mb": 8000.0, "cpu_queue": 1.0},
                {"disk_idle": 70.0, "disk_read_mbs": 3145728.0, "mem_avail_mb": 6000.4, "cpu_queue": 3.0},
                {"disk_idle": 101.0}]
        s = suite_slot.summarise_rig(rows)
        self.assertEqual((s["disk_busy_avg"], s["disk_busy_peak"]), (13.3, 30.0))
        self.assertEqual((s["disk_read_mbs_avg"], s["disk_read_mbs_peak"]), (2.0, 3.0))
        self.assertEqual((s["cpu_queue_avg"], s["cpu_queue_peak"]), (2.0, 3.0))
        self.assertEqual(s["mem_avail_mb_min"], 6000)
        self.assertIsNone(s["disk_queue_avg"])
        self.assertEqual(s["samples"], 3)
        self.assertEqual(set(suite_slot.RIG_KEYS) - set(s), set())

    def test_rig_sampler_reads_nothing_without_typeperf(self):
        r = suite_slot.RigSampler.__new__(suite_slot.RigSampler)
        r.names, r.rows, r.p = list(suite_slot.COUNTERS), [], None
        r.run()
        r.close()
        self.assertEqual(r.summary()["samples"], 0)
        self.assertIsNone(r.summary()["mem_avail_mb_min"])

    def test_test_counter_sums_ran_lines_across_chunks(self):
        c = suite_slot.TestCounter()
        for chunk in [b"....\nRan 1", b"8 tests in 0.1s\nOK\n", b"Ran 2 tests in 0s\r\nRan 1 test"]:
            c.feed(chunk)
        self.assertEqual(c.done(), 21)
        self.assertEqual(suite_slot.TestCounter().done(), 0)

    def test_secs_per_test(self):
        self.assertEqual(suite_slot.secs_per_test({"run_s": 30, "tests_ran": 60}), 0.5)
        self.assertIsNone(suite_slot.secs_per_test({"run_s": 30, "tests_ran": None}))
        self.assertIsNone(suite_slot.secs_per_test({"run_s": 30, "tests_ran": 0}))

    def test_row_has_no_path_separators(self):
        cmd = [r"..\Tools\Python313\python.exe", "/opt/repo/tools/ci_local.py",
               "--only", "/secret/place"]
        rig = suite_slot.summarise_rig([{"disk_idle": 90.0}, {"disk_idle": 70.0}])
        row = suite_slot.perf_row(cmd, r"..\work\wt-unit", 6, 2, 100.0, 130.0, 190.0, 0,
                                  [40.0, 60.0], 55.0, 75, rig, 3, 120)
        for key, value in row.items():
            with self.subTest(key=key):
                self.assertNotIn("/", str(value) if key != "start" else "")
                self.assertNotIn("\\", str(value))
        self.assertEqual(row["cmd"], "python.exe ci_local.py --only")
        self.assertEqual(row["repo"], "wt-unit")
        self.assertEqual((row["wait_s"], row["run_s"], row["exit"]), (30, 60, 0))
        self.assertEqual((row["cpu_avg"], row["cpu_peak"], row["cpu_at_start"]), (50.0, 60.0, 55.0))
        self.assertEqual((row["cap"], row["cpu_target"], row["suites_at_start"]), (6, 75, 2))
        self.assertEqual((row["disk_busy_avg"], row["disk_busy_peak"]), (20.0, 30.0))
        self.assertEqual((row["queued_at_start"], row["tests_ran"], row["samples"]), (3, 120, 2))
        self.assertEqual(set(suite_slot.RIG_KEYS) - set(row), set())

    def test_row_without_samples_logs_null(self):
        row = suite_slot.perf_row(["pytest"], None, 4, 0, 0.0, 0.0, 1.0, 1, [])
        self.assertIsNone(row["cpu_avg"])
        self.assertIsNone(row["tests_ran"])
        for key in suite_slot.RIG_KEYS:
            with self.subTest(key=key):
                self.assertIsNone(row[key])

    def test_summarise_groups_by_cap_and_cpu_target(self):
        rows = [
            {"cap": 4, "wait_s": 10, "run_s": 100, "cpu_avg": 50.0},
            {"cap": 6, "cpu_target": 75, "wait_s": 0, "run_s": 80, "cpu_avg": 70.0,
             "disk_busy_avg": 10.0, "mem_avail_mb_min": 9000, "tests_ran": 40},
            {"cap": 6, "cpu_target": 75, "wait_s": 20, "run_s": 120, "cpu_avg": None,
             "disk_busy_avg": 30.0, "mem_avail_mb_min": 5000, "tests_ran": 120},
            {"cap": 6, "cpu_target": 75, "wait_s": 5, "run_s": 90, "cpu_avg": 80.0,
             "mem_avail_mb_min": 7000},
            {"cap": 6, "cpu_target": 60, "wait_s": 1, "run_s": 2, "cpu_avg": 3.0},
        ]
        lines = [json.dumps(r) for r in rows] + ["not json", '{"cap": "x"}', ""]
        got = suite_slot.summarise(lines)
        self.assertEqual([(s["cap"], s["cpu_target"], s["runs"]) for s in got],
                         [(4, None, 1), (6, 60, 1), (6, 75, 3)])
        six = got[2]
        self.assertEqual((six["wait_s"], six["run_s"], six["cpu_avg"]), (5, 90, 75.0))
        self.assertEqual((six["disk_busy_avg"], six["mem_avail_mb_min"]), (20.0, 7000))
        self.assertEqual(six["s_per_test"], 1.5)  # median of 2.0 and 1.0
        self.assertIsNone(got[0]["disk_busy_avg"])
        self.assertIsNone(got[0]["s_per_test"])

    def test_report_reads_a_log(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "perf.jsonl"
            log.write_text(json.dumps({"cap": 6, "cpu_target": 75, "wait_s": 4, "run_s": 9,
                                       "cpu_avg": 61.0, "disk_busy_avg": 12.0,
                                       "mem_avail_mb_min": 8000, "tests_ran": 18}) + "\n",
                           encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = suite_slot.main(["report", "--log", str(log)])
            self.assertEqual(rc, 0)
            text = out.getvalue()
            for col in ("median wait_s", "median disk_busy_avg", "median mem_avail_mb_min",
                        "median s_per_test"):
                self.assertIn(col, text)
            self.assertIn("6 | 75 | 1 | 4 | 9 | 61 | 12 | 8000 | 0.5", text)
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(suite_slot.main(["report", "--log", str(Path(d) / "none")]), 2)

    def test_empty_summary_reads_no_runs(self):
        self.assertIn("no runs", suite_slot.format_report([]))


DRIVER = '''\
"""suite_slot with every machine-wide path and reading swapped for a test's own."""
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
import suite_slot


class NoRig:
    def start(self): pass
    def close(self): pass
    def join(self, timeout=None): pass
    def summary(self): return suite_slot.summarise_rig([])


suite_slot.FULL_DIR = Path(sys.argv[2])
suite_slot.FULL_POLL = 0.05
suite_slot.running_suites = lambda: 0
suite_slot.waiting_runs = lambda: 0
suite_slot.cpu_now = lambda: None
suite_slot.append_row = lambda row: None
suite_slot.RigSampler = NoRig
sys.exit(suite_slot.main(sys.argv[3:]))
'''

STUB = '''\
"""stub.py <events> <name> [<release file>]: note the start, wait for the file, note the end."""
import os
import sys
import time
from pathlib import Path


def note(word):
    with open(sys.argv[1], "a", encoding="utf-8") as fh:
        fh.write(word + " " + sys.argv[2] + "\\n")


note("start")
end = time.monotonic() + 240
if len(sys.argv) > 3:
    while not os.path.exists(sys.argv[3]) and time.monotonic() < end:
        time.sleep(0.02)
else:
    time.sleep(0.2)
note("end")
'''


class FullArgs(unittest.TestCase):
    def test_full_takes_a_label_and_land(self):
        a = suite_slot.parse_args(["--full", "--label", "run-a", "--land", "--", "pytest"])
        self.assertEqual((a.full, a.label, a.land, a.cmd), (True, "run-a", True, ["pytest"]))
        b = suite_slot.parse_args(["--", "pytest"])
        self.assertEqual((b.full, b.land), (False, False))

    def test_bad_mixes_are_errors(self):
        for argv in (["--full", "--", "pytest"], ["--full", "--label", " \n ", "--", "pytest"],
                     ["--label", "run-a", "--", "pytest"], ["--land", "--", "pytest"],
                     ["--full", "--label", "run-a", "--cap", "2", "--", "pytest"]):
            with self.subTest(argv=argv), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):
                    suite_slot.parse_args(argv)

    def test_a_label_is_one_short_printable_line(self):
        a = suite_slot.parse_args(["--full", "--label", "wave 3\r\nrow\x1b[31m " + "z" * 90, "--", "x"])
        self.assertEqual(len(a.label), 60)
        self.assertTrue(a.label.startswith("wave 3 row [31m zz"), a.label)
        self.assertTrue(a.label.isprintable())


class FullTickets(unittest.TestCase):
    """The ticket folder read and changed in this process."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "full-check"
        self.addCleanup(setattr, suite_slot, "FULL_DIR", suite_slot.FULL_DIR)
        suite_slot.FULL_DIR = self.folder

    def put(self, number, start=None, **more):
        self.folder.mkdir(exist_ok=True)
        ticket = {"number": number, "label": f"t{number}", "cmd": "stub", "pid": os.getpid(),
                  "start": suite_slot.process_start(os.getpid()) if start is None else start,
                  "asked": "2026-01-02T03:04:05+00:00", "land": False, "running": None, **more}
        (self.folder / f"{number}.json").write_text(json.dumps(ticket), encoding="utf-8")

    def order(self):
        return [t["number"] for t in suite_slot.full_queue()]

    def test_the_process_start_tells_two_processes_apart(self):
        mine = suite_slot.process_start(os.getpid())
        self.assertTrue(mine)
        self.assertEqual(mine, suite_slot.process_start(os.getpid()))
        p = subprocess.Popen([sys.executable, "-c", ""], stdin=subprocess.DEVNULL, **QUIET)
        p.wait()
        self.assertIsNone(suite_slot.process_start(p.pid))

    def test_a_ticket_of_a_reused_pid_is_dropped(self):
        self.put(1, start="1")
        self.put(2)
        self.assertEqual(self.order(), [2])
        self.assertFalse((self.folder / "1.json").exists())

    def test_a_ticket_stays_while_the_command_it_names_lives(self):
        me, start = os.getpid(), suite_slot.process_start(os.getpid())
        self.put(1, start="1", cmd_pid=me, cmd_start=start, running="2026-01-02T03:05:00+00:00")
        self.put(2, start="1", cmd_pid=me, cmd_start="1")  # that id belongs to another process now
        self.put(3, start="1", cmd_pid="x", cmd_start=start)
        self.assertEqual(self.order(), [1])
        self.assertIn(f"process {me} still runs", self.said(["clear", "1"]))

    def test_the_running_one_leads_then_lands_then_the_rest(self):
        self.put(1)
        self.put(2, running="2026-01-02T03:05:00+00:00")
        self.put(3, land=True)
        self.put(4)
        self.put(5, land=True)
        self.assertEqual(self.order(), [2, 3, 5, 1, 4])

    def test_a_damaged_ticket_blocks_nobody(self):
        self.put(2)
        (self.folder / "1.json").write_text('{"number": 1, "pi', encoding="utf-8")
        (self.folder / "3.json").write_text("[]", encoding="utf-8")
        self.assertEqual(self.order(), [2])

    def test_a_number_is_not_used_twice(self):
        first = suite_slot.take_ticket("a", False, ["stub"])
        suite_slot.leave_queue(first)
        second = suite_slot.take_ticket("b", False, ["stub"])
        self.assertEqual((first["number"], second["number"]), (1, 2))

    def test_the_ticket_holds_no_path(self):
        t = suite_slot.take_ticket("a", False, ["one/two/python.exe", "three/ci.py", "--x", "four"])
        self.assertEqual(t["cmd"], "python.exe ci.py --x")

    def test_who_prints_the_queue(self):
        self.assertIn("no full check", self.said(["who"]))
        self.assertFalse(self.folder.exists())
        self.put(7, label="wave 3", running="2026-01-02T03:05:00+00:00")
        self.put(8, land=True)
        lines = self.said(["who"]).splitlines()
        self.assertEqual(len(lines), 2)
        for word in ("7", "running since 2026-01-02 03:05Z", "wave 3", str(os.getpid())):
            self.assertIn(word, lines[0])
        for word in ("8", "waiting since 2026-01-02 03:04Z", "land"):
            self.assertIn(word, lines[1])

    def test_one_ticket_is_cleared_by_hand(self):
        self.put(1, running="2026-01-02T03:05:00+00:00")
        self.put(2)
        text = self.said(["clear", "1"])
        self.assertIn("cleared ticket 1", text)
        self.assertIn(f"process {os.getpid()} still runs", text)
        self.assertEqual(self.order(), [2])
        self.said(["clear", "1"], rc=2)
        self.said(["clear", "x"], rc=2)
        self.said(["clear"], rc=2)
        self.assertEqual(self.order(), [2])

    def said(self, argv, rc=0):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(suite_slot.main(argv), rc)
        return out.getvalue()


TREE = '''\
"""Start a process that starts another, print the inner one's id, wait."""
import subprocess
import sys

inner = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(240)"],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
print("inner", inner.pid, flush=True)
inner.wait()
'''


class RunCommand(unittest.TestCase):
    """run_command in this process, with every machine-wide reading replaced."""

    def setUp(self):
        self.rigs, test = [], self

        class Rig:
            def __init__(self):
                self.open = True
                test.rigs.append(self)

            def start(self): pass
            def join(self, timeout=None): pass
            def summary(self): return suite_slot.summarise_rig([])

            def close(self):
                self.open = False

        for name, value in (("RigSampler", Rig), ("append_row", lambda row: self.rows.append(row)),
                            ("waiting_runs", lambda: 0)):
            patch = mock.patch.object(suite_slot, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        self.rows, self.said = [], io.StringIO()

    def run_it(self, cmd, env=None):
        a = suite_slot.parse_args(["--", *cmd])
        with mock.patch.object(sys, "stdout", io.TextIOWrapper(io.BytesIO())), \
                contextlib.redirect_stderr(self.said):
            return suite_slot.run_command(a, 1, 0, None, 75, time.time(), env=env)

    def test_a_command_that_does_not_start_leaves_nothing_behind(self):
        for env in (None, dict(os.environ)):
            self.assertEqual(self.run_it(["no-such-command-here"], env), 2)
        self.assertEqual(self.said.getvalue().count("did not start"), 2)
        self.assertEqual([r for r in self.rigs if r.open], [], "a counter process was left running")
        self.assertEqual(self.rows, [])

    def test_a_caught_exit_ends_the_whole_process_tree(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            script, ids, seen = Path(tmp) / "tree.py", [], bytearray()
            script.write_text(TREE, encoding="utf-8")

            def feed(counter, chunk):
                seen.extend(chunk)      # with PYTHONUNBUFFERED set the line comes in pieces
                line = re.search(rb"inner (\d+)\r?\n", seen)
                if line:
                    ids.append(int(line[1]))
                    raise KeyboardInterrupt

            with mock.patch.object(suite_slot.TestCounter, "feed", feed), \
                    self.assertRaises(KeyboardInterrupt):
                self.run_it([sys.executable, str(script)], dict(os.environ))
            end = time.monotonic() + 20
            while suite_slot.process_start(ids[0]) and time.monotonic() < end:
                time.sleep(0.05)
            left = suite_slot.process_start(ids[0])
            if left:
                os.kill(ids[0], signal.SIGTERM)
            self.assertIsNone(left, "the command's own child outlived the full check")
            self.assertEqual([r for r in self.rigs if r.open], [])


class FullRuns(unittest.TestCase):
    """Real runs of short stub commands. Each wait ends on an event; LIMIT is only the bound."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.tickets, self.events = self.tmp / "full-check", self.tmp / "events"
        self.driver, self.stub = self.tmp / "driver.py", self.tmp / "stub.py"
        self.driver.write_text(DRIVER, encoding="utf-8")
        self.stub.write_text(STUB, encoding="utf-8")

    def slot(self, *argv):
        return [sys.executable, str(self.driver), str(Path(suite_slot.__file__).parent),
                str(self.tickets), *argv]

    def full(self, name, *more, hold=False, cmd=None, env=None):
        """Start `--full` around the stub; `hold` keeps the stub running until release(name)."""
        cmd = cmd or [sys.executable, str(self.stub), str(self.events), name,
                      *([str(self.tmp / f"go-{name}")] if hold else [])]
        if hold:
            self.addCleanup(self.release, name)
        out = (self.tmp / f"out-{name}").open("wb")
        self.addCleanup(out.close)
        env = {**{k: v for k, v in os.environ.items() if k != "SUITE_SLOT_FULL"}, **(env or {})}
        p = subprocess.Popen(self.slot("--full", "--label", name, *more, "--", *cmd), env=env,
                             stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, **QUIET)
        self.addCleanup(p.wait)
        self.addCleanup(p.kill)
        return p

    def release(self, name):
        (self.tmp / f"go-{name}").touch()

    def seen(self):
        return self.events.read_text(encoding="utf-8").splitlines() if self.events.exists() else []

    def out(self, name):
        return (self.tmp / f"out-{name}").read_text(encoding="utf-8", errors="replace")

    def until(self, check, what):
        end = time.monotonic() + LIMIT
        while not check():
            self.assertLess(time.monotonic(), end, f"no {what}; events {self.seen()}")
            time.sleep(0.02)

    def started(self, name):
        self.until(lambda: f"start {name}" in self.seen(), f"start of {name}")

    def waits(self, name):
        self.until(lambda: "waits" in self.out(name), f"wait line of {name}")

    def left(self):
        return sorted(p.name for p in self.tickets.glob("*.json"))

    def test_calls_at_the_same_moment_run_in_ticket_order(self):
        runs = [self.full(name) for name in ("a", "b", "c")]
        for p in runs:
            self.assertEqual(p.wait(LIMIT), 0)
        numbers = {re.search(r"ticket (\d+)", self.out(n)).group(1): n for n in ("a", "b", "c")}
        order = [numbers[k] for k in sorted(numbers, key=int)]
        self.assertEqual(self.seen(), [f"{w} {n}" for n in order for w in ("start", "end")])
        self.assertEqual(self.left(), [])

    def test_a_land_passes_a_waiting_check_but_not_the_running_one(self):
        a = self.full("a", hold=True)
        self.started("a")
        b = self.full("b")
        self.waits("b")
        c = self.full("c", "--land")
        self.waits("c")
        self.assertEqual(self.seen(), ["start a"])
        self.release("a")
        for p in (a, b, c):
            self.assertEqual(p.wait(LIMIT), 0)
        self.assertEqual(self.seen(), ["start a", "end a", "start c", "end c", "start b", "end b"])

    def test_a_waiting_check_names_the_holder_its_place_and_the_way_out(self):
        self.full("a", hold=True)
        self.started("a")
        self.full("b")
        self.waits("b")
        text = self.out("b")
        for word in ("place 2 of 2", "'a'", "running since 20", "clear 1"):
            self.assertIn(word, text)

    def test_a_killed_holder_frees_the_next(self):
        a = self.full("a", hold=True)
        self.started("a")
        b = self.full("b")
        self.waits("b")
        a.kill()
        a.wait(LIMIT)
        who = subprocess.run(self.slot("who"), capture_output=True, text=True, timeout=LIMIT,
                             stdin=subprocess.DEVNULL, **QUIET).stdout
        self.assertIn("ticket 1 'a' running", who, "the command still runs, so its ticket stays")
        self.assertNotIn(f"process {a.pid}:", who, "the line names the process that lives")
        self.assertEqual((self.seen(), self.left()), (["start a"], ["1.json", "2.json"]))
        self.release("a")
        self.assertEqual(b.wait(LIMIT), 0)
        self.assertEqual(self.seen(), ["start a", "end a", "start b", "end b"])
        self.assertEqual(self.left(), [])

    def test_a_killed_waiting_check_leaves_no_ticket(self):
        a = self.full("a", hold=True)
        self.started("a")
        b = self.full("b")
        self.waits("b")
        b.kill()
        b.wait(LIMIT)
        c = self.full("c")
        self.waits("c")
        self.assertEqual(self.left(), ["1.json", "3.json"])
        self.release("a")
        self.assertEqual((a.wait(LIMIT), c.wait(LIMIT)), (0, 0))
        self.assertEqual(self.seen(), ["start a", "end a", "start c", "end c"])

    def test_a_command_that_does_not_start_gives_one_line_and_no_ticket(self):
        missing = str(self.tmp / "no-such-command")
        for name, more, cmd in (("m", (), [missing]), ("d", ("--cwd", missing), [sys.executable, "-V"])):
            p = self.full(name, *more, cmd=cmd)
            self.assertEqual(p.wait(LIMIT), 2, self.out(name))
            text = self.out(name)
            self.assertNotIn("Traceback", text)
            self.assertEqual(text.count("did not start"), 1)
            self.assertEqual(len(text.splitlines()), 2, text)  # the ticket's start, then the reason
            self.assertEqual(self.left(), [])

    def test_a_cleared_waiting_ticket_never_runs(self):
        a = self.full("a", hold=True)
        self.started("a")
        b = self.full("b")
        self.waits("b")
        done = subprocess.run(self.slot("clear", "2"), capture_output=True, timeout=LIMIT,
                              stdin=subprocess.DEVNULL, **QUIET)
        self.assertEqual(done.returncode, 0)
        self.assertEqual(b.wait(LIMIT), 2)
        self.assertIn("did not run", self.out("b"))
        self.release("a")
        self.assertEqual(a.wait(LIMIT), 0)
        self.assertEqual(self.seen(), ["start a", "end a"])

    def test_a_full_check_inside_a_full_check_runs_on_its_parents_ticket(self):
        count = self.tmp / "count.py"
        count.write_text("import os, sys\nprint('tickets seen', len([n for n in os.listdir(sys.argv[1])"
                         " if n.endswith('.json')]))\nsys.exit(5)\n", encoding="utf-8")
        inner = self.slot("--full", "--label", "inner", "--", sys.executable, str(count), str(self.tickets))
        p = self.full("outer", cmd=inner)
        self.assertEqual(p.wait(LIMIT), 5)
        self.assertIn("tickets seen 1", self.out("outer"))
        self.assertEqual(self.left(), [])

    def test_a_marker_without_its_live_ticket_is_ignored(self):
        a = self.full("a", hold=True)
        self.started("a")
        ticket = json.loads((self.tickets / "1.json").read_text(encoding="utf-8"))
        for n, mark in enumerate(("99:1:1", f"1:{ticket['pid']}:0", "x", "1")):
            name = f"m{n}"
            p = self.full(name, env={"SUITE_SLOT_FULL": mark})
            self.waits(name)
            p.kill()
        self.assertEqual(self.seen(), ["start a"])
        self.release("a")
        self.assertEqual(a.wait(LIMIT), 0)

    def test_the_ticket_goes_on_a_failed_command_too(self):
        p = self.full("a", cmd=[sys.executable, "-c", "raise SystemExit(7)"])
        self.assertEqual(p.wait(LIMIT), 7)
        q = self.full("b", cmd=[str(self.tmp / "no-such-command")])
        self.assertNotEqual(q.wait(LIMIT), 0)
        self.assertEqual(self.left(), [])

    def test_a_run_without_full_takes_no_ticket(self):
        done = subprocess.run(self.slot("--cap", "2", "--", sys.executable, str(self.stub),
                                        str(self.events), "plain"),
                              capture_output=True, timeout=LIMIT, stdin=subprocess.DEVNULL, **QUIET)
        self.assertEqual((done.returncode, self.seen()), (0, ["start plain", "end plain"]))
        self.assertFalse(self.tickets.exists())


if __name__ == "__main__":
    unittest.main()
