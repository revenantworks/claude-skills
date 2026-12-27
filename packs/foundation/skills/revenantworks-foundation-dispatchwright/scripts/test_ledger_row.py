"""Tests for ledger_row.py: a row is added, closed and refused; a log line; calls at once; the guard's reader.

    python -m unittest discover -s scripts -p "test_*.py"

Every ledger is a file in a temporary folder.
"""
import contextlib
import datetime as dt
import importlib.util
import io
import os
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import ledger_row  # noqa: E402

LIMIT = 240  # seconds; measured in a few, and the machine is often full
QUIET = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}
STAMP = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}Z$")
COLUMNS = ("unit_id", "task", "class", "model", "effort", "surface", "repo", "files_allowed", "blocked_by",
           "call_cap", "expected_artifacts", "estimated_tokens", "status", "dispatch_ts", "harness_tokens",
           "commit_sha", "done_ts", "notes")
FIELDS = {"unit": "U2", "task": "rewrite the pages", "class": "structured", "model": "claude-opus-5-6",
          "effort": "medium", "surface": "subagent (background)", "repo": "workshop", "files-allowed": "docs/",
          "blocked-by": "\u2014", "call-cap": "60", "expected-artifacts": "waves/U2.md",
          "estimated-tokens": "80000 (median of 4 rows)"}


def row(cells):
    return "| " + " | ".join(cells) + " |"


def ledger(columns=COLUMNS):
    first = {"unit_id": "U1", "task": "survey", "class": "judgment", "model": "claude-opus-5-6",
             "effort": "medium", "surface": "subagent (background)", "repo": "\u2014",
             "estimated_tokens": "50000 (owner)", "status": "dispatched", "dispatch_ts": "2026-01-02 03:04Z"}
    return "\n".join([
        "# Run ledger", "", "ledger: v2", "", "| milestone | state | check |", "|---|---|---|", "| M1 | red | ci |",
        "", row(columns), "|" + "---|" * len(columns), row([first.get(c, "") for c in columns]), "", "Notes.", ""])


def options(fields):
    return [x for k, v in fields.items() for x in (f"--{k}", v)]


class Case(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = Path(d.name) / "ledger.md"
        self.write(ledger())

    def write(self, text):
        self.path.write_bytes(text.encode("utf-8"))

    def text(self):
        return self.path.read_bytes().decode("utf-8")

    def call(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = ledger_row.main(list(argv))
        return rc, out.getvalue(), err.getvalue()

    def add(self, drop=(), **fields):
        given = {**FIELDS, **{k.replace("_", "-"): v for k, v in fields.items()}}
        return self.call("add", "--ledger", str(self.path),
                         *options({k: v for k, v in given.items() if k not in drop}))

    def close(self, **fields):
        return self.call("close", "--ledger", str(self.path),
                         *options({k.replace("_", "-"): v for k, v in fields.items()}))

    def cells(self, unit, columns=COLUMNS):
        line = next(ln for ln in self.text().splitlines() if ln.startswith(f"| {unit} |"))
        cells = [c.strip() for c in line.strip("|").split("|")]
        self.assertEqual(len(cells), len(columns))
        return dict(zip(columns, cells))

    def refused(self, result, word):
        rc, _, err = result
        self.assertNotEqual(rc, 0)
        self.assertIn(word, err)


class Add(Case):
    def test_the_row_goes_after_the_last_row_of_the_table(self):
        before = self.text()
        self.assertEqual(self.add()[0], 0)
        lines = self.text().splitlines()
        at = next(i for i, ln in enumerate(lines) if ln.startswith("| U2 |"))
        self.assertTrue(lines[at - 1].startswith("| U1 |"))
        self.assertEqual(lines[at + 1], "")
        del lines[at]
        self.assertEqual("\n".join(lines) + "\n", before)
        got = self.cells("U2")
        self.assertEqual((got["task"], got["status"], got["done_ts"]), ("rewrite the pages", "dispatched", ""))
        self.assertRegex(got["dispatch_ts"], STAMP)

    def test_the_header_of_the_file_sets_the_order(self):
        turned = tuple(reversed(COLUMNS[1:])) + ("unit_id",)
        self.write(ledger(turned).replace("unit_id", "id").replace("commit_sha", "`worktree/branch`"))
        self.assertEqual(self.add(worktree_branch="wt / b")[0], 0)
        line = next(ln for ln in self.text().splitlines() if ln.endswith("| U2 |"))
        got = dict(zip(turned, [c.strip() for c in line.strip("|").split("|")]))
        self.assertEqual((got["class"], got["commit_sha"]), ("structured", "wt / b"))

    def test_a_planned_row_has_no_dispatch_time(self):
        self.assertEqual(self.add(status="planned")[0], 0)
        self.assertEqual(self.cells("U2")["dispatch_ts"], "")

    def test_a_pipe_and_a_line_break_stay_inside_the_cell(self):
        self.assertEqual(self.add(notes="a | b \\| c\r\nd")[0], 0)
        self.assertEqual(self.cells("U2")["notes"], "a &#124; b &#124; c d")

    def test_refusals_leave_the_file_as_it_was(self):
        before = self.text()
        for word, fields in (("class", {"class": "hard"}), ("status", {"status": "running"}),
                             ("status", {"status": "done"}), ("estimated_tokens", {"estimated_tokens": "many"}),
                             ("clock", {"dispatch_ts": "2026-01-02 03:04Z"}), ("colour", {"colour": "red"}),
                             ("U1", {"unit": "u1"}), ("unit id", {"unit": "two words"})):
            with self.subTest(fields=fields):
                self.refused(self.add(**fields), word)
        for name in ("unit", "class", "model", "surface", "expected-artifacts"):
            with self.subTest(missing=name):
                self.refused(self.add(drop=(name,)), name.replace("-", "_"))
        self.refused(self.add(task="  "), "task")
        self.assertEqual(self.text(), before)

    def test_a_file_without_a_unit_table_is_refused(self):
        self.write("# Run ledger\n\n| a | b |\n|---|---|\n| 1 | 2 |\n")
        self.refused(self.add(), "table")
        self.refused(self.call("add", "--ledger", str(self.path.with_name("none.md")), *options(FIELDS)), "none.md")
        self.assertFalse(self.path.with_name("none.md").exists())

    def test_line_endings_and_a_table_at_the_file_end_hold(self):
        self.write(ledger().split("\n\nNotes.")[0].replace("\n", "\r\n"))
        self.assertEqual(self.add()[0], 0)
        self.assertEqual(self.text().count("\r\n"), self.text().count("\n"))
        self.cells("U2")

    def test_a_ledger_with_both_line_ends_shows_every_row(self):
        head, tail = ledger().split("\n\nNotes.")
        old = head.splitlines()[-1]
        for one, two in (("\r\n", "\n"), ("\n", "\r\n")):
            with self.subTest(one=one):
                text = (head.replace("\n", one) + one + old.replace("U1", "U2") + two + old.replace("U1", "U3")
                        + two + two + "Notes." + tail.replace("\n", one))
                self.write(text)
                for unit in ("U1", "U2", "U3"):
                    self.refused(self.add(unit=unit), unit)
                self.assertEqual(self.text(), text)
                # A new row takes the line end of the row above it; every other line keeps its own.
                self.assertEqual(self.add(unit="U4")[0], 0)
                lines = self.text().splitlines(keepends=True)
                new = next(ln for ln in lines if ln.startswith("| U4 |"))
                self.assertTrue(new.endswith(" |" + two), repr(new[-4:]))
                self.assertEqual("".join(ln for ln in lines if ln != new), text)
                # So does a closed row.
                for unit, end in (("U1", one), ("U3", two)):
                    self.assertEqual(self.close(unit=unit, status="done", harness_tokens="5")[0], 0)
                    done = next(ln for ln in self.text().splitlines(keepends=True) if ln.startswith(f"| {unit} |"))
                    self.assertTrue(done.endswith(" |" + end), repr(done[-4:]))

    def test_adds_at_the_same_time_keep_every_row(self):
        names = [f"P{n}" for n in range(6)]
        runs = [subprocess.Popen([sys.executable, str(HERE / "ledger_row.py"), "add", "--ledger", str(self.path),
                                  *options({**FIELDS, "unit": n})], stdin=subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **QUIET) for n in names]
        for p in runs:
            self.assertEqual(p.wait(LIMIT), 0)
        for n in names:
            self.cells(n)
        self.assertEqual(os.listdir(self.path.parent), ["ledger.md"])


class Close(Case):
    def test_a_closed_row_has_its_tokens_and_the_time(self):
        self.assertEqual(self.close(unit="U1", status="done", harness_tokens="52000", notes="as planned")[0], 0)
        got = self.cells("U1")
        self.assertEqual((got["status"], got["harness_tokens"], got["notes"]), ("done", "52000", "as planned"))
        self.assertRegex(got["done_ts"], STAMP)
        self.assertEqual((got["task"], got["dispatch_ts"]), ("survey", "2026-01-02 03:04Z"))

    def test_a_planned_row_is_dispatched_with_the_time(self):
        self.add(status="planned")
        self.assertEqual(self.close(unit="U2", status="dispatched")[0], 0)
        got = self.cells("U2")
        self.assertRegex(got["dispatch_ts"], STAMP)
        self.assertEqual(got["done_ts"], "")

    def test_a_later_close_keeps_the_first_done_time(self):
        self.write(ledger().replace("dispatched", "landed locally")
                   .replace(" 2026-01-02 03:04Z |  |  |  |", " 2026-01-02 03:04Z | 9 | abc | 2026-01-02 04:00Z |"))
        self.assertEqual(self.close(unit="U1", status="verified")[0], 0)
        got = self.cells("U1")
        self.assertEqual((got["status"], got["done_ts"]), ("verified", "2026-01-02 04:00Z"))

    def test_refusals_leave_the_file_as_it_was(self):
        before = self.text()
        for word, fields in (("harness_tokens", {"unit": "U1", "status": "done"}),
                             ("harness_tokens", {"unit": "U1", "status": "done", "harness_tokens": "few"}),
                             ("status", {"unit": "U1", "status": "finished", "harness_tokens": "9"}),
                             ("status", {"unit": "U1", "harness_tokens": "9"}),
                             ("U9", {"unit": "U9", "status": "done", "harness_tokens": "9"})):
            with self.subTest(fields=fields):
                self.refused(self.close(**fields), word)
        self.assertEqual(self.text(), before)

    def test_a_row_of_the_wrong_width_is_not_rewritten(self):
        self.write(ledger().replace("| U1 |", "| U1 | extra |"))
        before = self.text()
        self.refused(self.close(unit="U1", status="done", harness_tokens="9"), "cells")
        self.assertEqual(self.text(), before)


class Stamp(Case):
    def test_the_heading_holds_the_clock(self):
        rc, out, _ = self.call("stamp", "Wave", "2", "closed")
        self.assertEqual(rc, 0)
        self.assertRegex(out, r"^## Wave 2 closed, \d{4}-\d{2}-\d{2} \d{2}:\d{2}Z\n$")
        self.assertRegex(self.call("stamp")[1], r"^## Handover, 2")


class Log(Case):
    CLOCK = dt.datetime(2026, 1, 2, 0, 5, 40, tzinfo=dt.timezone.utc)

    def log(self, *argv):
        with mock.patch.object(ledger_row, "clock", lambda: self.CLOCK):
            return self.call("log", "--ledger", str(self.path), *argv)

    def test_the_line_ends_the_log_section(self):
        for heading in ("## Log", "## LOG", "## log ##"):
            for tail in ("", "\n## Later\n\ntext\n", "\n# Part two\n"):
                with self.subTest(heading=heading, tail=tail):
                    head = ledger() + f"\n{heading}\n\n- 2026-01-01 09:00Z first\n### Day two\n- second\n"
                    self.write(head + tail)
                    self.assertEqual(self.log("wave", "2", "closed | 3 rows")[0], 0)
                    self.assertEqual(self.text(), head + "- 2026-01-02 00:05Z wave 2 closed | 3 rows\n" + tail)

    def test_an_empty_section_takes_its_first_line(self):
        for tail in ("", "\n", "\n## Later\n"):
            with self.subTest(tail=tail):
                self.write(ledger() + "\n## Log\n" + tail)
                self.assertEqual(self.log("wave 1 starts")[0], 0)
                self.assertEqual(self.text(), ledger() + "\n## Log\n\n- 2026-01-02 00:05Z wave 1 starts\n" + tail)

    def test_a_file_without_the_section_gets_it_at_the_end(self):
        # A heading in a code block, of another level or with more words is not the section.
        for more in ("", "\n```\n## Log\n```\n", "\n````md\n```\n## Log\n````\n","\n### Log\n", "\n## Log format\n"):
            with self.subTest(more=more):
                self.write(ledger() + more)
                self.assertEqual(self.log("wave 1 starts")[0], 0)
                self.assertEqual(self.text(), ledger() + more + "\n## Log\n\n- 2026-01-02 00:05Z wave 1 starts\n")

    def test_the_line_never_joins_a_table(self):
        table = ledger().split("\n\nNotes.")[0] + "\n"
        for head in (table, table.replace("ledger: v2\n", "ledger: v2\n\n## Log\n")):
            with self.subTest(head=head[:40]):
                self.write(head)
                self.assertEqual(self.log("wave 1 starts")[0], 0)
                lines = self.text().splitlines()
                at = lines.index("- 2026-01-02 00:05Z wave 1 starts")
                self.assertEqual(lines[at - 1], "")
                self.assertTrue(self.text().startswith(head))
                self.assertEqual(self.add()[0], 0)
                lines = self.text().splitlines()
                first = next(n for n, line in enumerate(lines) if line.startswith("| U1 |"))
                self.assertTrue(lines[first + 1].startswith("| U2 |"))

    def test_a_return_that_came_earlier_is_dated_back_and_says_so(self):
        for option in (("--ended-min-ago", "12"), ("--ended-min-ago=12",)):
            with self.subTest(option=option):
                self.write(ledger())
                self.assertEqual(self.log(*option, "U1", "LANDED")[0], 0)
                self.assertIn("\n- 2026-01-01 23:53Z (the clock minus 12 min) U1 LANDED\n", self.text())

    def test_the_time_is_the_real_clocks(self):
        before = ledger_row.now()
        self.assertEqual(self.call("log", "--ledger", str(self.path), "wave 1 starts")[0], 0)
        line = self.text().splitlines()[-1]
        self.assertRegex(line[2:19], STAMP)
        self.assertTrue(before <= line[2:19] <= ledger_row.now(), line)

    def test_words_on_two_lines_are_one_entry(self):
        self.assertEqual(self.log("one\r\n## Later\n| a |")[0], 0)
        self.assertEqual(self.text().splitlines()[-1], "- 2026-01-02 00:05Z one ## Later | a |")

    def test_refusals_leave_the_file_as_it_was(self):
        before = self.text()
        for word, argv in (("clock", ["2026-01-02 03:04Z U1 LANDED"]), ("clock", ["2026-01-02", "U1"]),
                           ("clock", ["2026-01-02T03:04:05Z", "U1"]), ("clock", ["18:52Z", "U1"]),
                           ("clock", ["- ~18:52 U1"]), ("clock", ["at", "1852Z", "U1"]), ("clock", ["6 pm U1"]),
                           ("clock", ["**about 18:52** U1"]), ("clock", ["01-02 18:52 U1"]),
                           *(("clock", [when, "U1"]) for when in (
                               "17:2xZ", "~15:5xZ", "1x:xxZ", "xx:xx", "until 18:52", "by 18:52", "after 6 p.m.",
                               "2026/01/02 18:52Z", "1/2/2026", "02.01.2026", "20260102T1852Z", "1852 UTC", "18:52 UTC",
                               "18.52Z", "17h30")),
                           ("words", []), ("words", [" ", "\n"]),
                           ("--ended-min-ago", ["--ended-min-ago"]), ("before the words", ["U1", "--ended-min-ago", "5"]),
                           ("twice", ["--ended-min-ago", "5", "--ended-min-ago", "6", "U1"]),
                           ("--time", ["--time", "18:52Z", "U1"]),
                           *(("1 to 1440", ["--ended-min-ago", n, "U1"]) for n in ("-5", "0", "1441", "2.5", "ten", ""))):
            with self.subTest(argv=argv):
                self.refused(self.log(*argv), word)
                self.assertEqual(self.text(), before)
        self.refused(self.call("log", "U1 LANDED"), "--ledger")
        self.write("# Run ledger\n\n## Log\n")
        self.refused(self.log("U1 LANDED"), "table")
        self.assertEqual(self.text(), "# Run ledger\n\n## Log\n")

    def test_words_that_only_start_with_a_number_pass(self):
        for words in ("3 units back", "2026-01-02-sweep resumed", "1200 tokens over", "at 95% the gate closed", "3 PRs merged",
                      "1:1 with the plan", "10:1 rows to units", "1:100 scale model", "1.1.19 merged", "0.18.12 installed",
                      "x:10 y:20 clicked", "2h30 of tests", "15.58 USD spent", "200 z-levels", "by U3", "until U2 returns",
                      "2026/12 is closed", "20260102 rows", "after 12 months"):
            with self.subTest(words=words):
                self.assertEqual(self.log(words)[0], 0)
                self.assertTrue(self.text().endswith(f"- 2026-01-02 00:05Z {words}\n"))

    def test_line_endings_hold(self):
        for text in (ledger(), ledger() + "\n## Log\n\n- first\n\n## Later\n", ledger().rstrip("\n"),
                     ledger() + "\n## Log\n\n- first"):
            with self.subTest(text=text[-30:]):
                self.write(text.replace("\n", "\r\n"))
                self.assertEqual(self.log("wave 1 starts")[0], 0)
                got = self.text()
                self.assertEqual(got.count("\r\n"), got.count("\n"))
                self.assertIn("- 2026-01-02 00:05Z wave 1 starts", got.split("\r\n"))
                self.assertEqual(got.endswith("\n"), text.endswith("\n"))

    def test_calls_at_the_same_time_keep_every_line(self):
        names = [f"P{n}" for n in range(6)]
        script = [sys.executable, str(HERE / "ledger_row.py")]
        runs = [subprocess.Popen([*script, *argv], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, **QUIET)
                for n in names for argv in (["log", "--ledger", str(self.path), n, "LANDED"],
                                            ["add", "--ledger", str(self.path), *options({**FIELDS, "unit": n})])]
        for p in runs:
            self.assertEqual(p.wait(LIMIT), 0)
        for n in names:
            self.cells(n)
            self.assertEqual(self.text().count(f"Z {n} LANDED\n"), 1)
        self.assertEqual(self.text().count("## Log\n"), 1)
        self.assertEqual(os.listdir(self.path.parent), ["ledger.md"])


class Guard(Case):
    """The launch guard's own reader takes the rows. It lies in the repo, not in an installed copy."""

    def setUp(self):
        super().setUp()
        path = next((p / ".claude/hooks/dispatch_ledger_guard.py" for p in HERE.parents
                     if (p / ".claude/hooks/dispatch_ledger_guard.py").is_file()), None)
        if path is None:
            self.skipTest("no launch guard beside this copy")
        spec = importlib.util.spec_from_file_location("dispatch_ledger_guard", path)
        self.guard = importlib.util.module_from_spec(spec)
        kept, sys.dont_write_bytecode = sys.dont_write_bytecode, True
        try:
            spec.loader.exec_module(self.guard)
        finally:
            sys.dont_write_bytecode = kept

    def clean(self):
        g = self.guard
        self.assertEqual(g.ledger_version(self.path), 2)
        for check in (g.v2_row_problems, g.v2_missing_columns, g.row_width_problems, g.untiered_cells):
            self.assertEqual(check(self.path), [])
        self.assertEqual(g.duplicate_unit_ids(self.path), {})

    def test_the_guard_accepts_an_added_and_a_closed_row(self):
        self.assertEqual(self.add(notes="a | b")[0], 0)
        self.clean()
        self.assertIsNone(self.guard.unit_row_problem(self.path, "U2"))
        self.assertIsNone(self.guard.dispatch_ts_problem(self.guard.launch_row(self.path, "U2"), True))
        self.assertEqual(self.close(unit="U2", status="verified", harness_tokens="81000",
                                    commit_sha="abc1234", notes="x | y")[0], 0)
        self.clean()

    def test_the_listed_values_are_the_guards(self):
        self.assertEqual(set(ledger_row.CLASSES), self.guard.V2_VALUED["class"])
        self.assertEqual(set(ledger_row.STATUSES), self.guard.V2_VALUED["status"])
        self.assertEqual(set(ledger_row.CLOSED), self.guard.V2_CLOSED)


if __name__ == "__main__":
    unittest.main()
