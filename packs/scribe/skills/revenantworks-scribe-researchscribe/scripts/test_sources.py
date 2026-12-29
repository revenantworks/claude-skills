"""Tests for evals/fixtures/source_eval.py and the route table (standard library only).

They stand here because the repo's CI looks for tests in scripts/ folders.
Run from the skill folder: python -m unittest discover -s scripts
"""
import contextlib
import io
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
FIXTURES = os.path.join(SKILL, "evals", "fixtures")
sys.path.insert(0, FIXTURES)
sys.dont_write_bytecode = True

import source_eval  # noqa: E402

PROBE = os.path.join(FIXTURES, "probe-2026-11-09.json")
ROUTES_MD = os.path.join(SKILL, "references", "source-routes.md")


class ProbeFixture(unittest.TestCase):
    def setUp(self):
        self.rows = source_eval.load(PROBE)

    def test_fixture_has_every_set(self):
        groups = {(r["round"], r["set"]) for r in self.rows}
        for g in [("r1", "search"), ("r1", "primary-html"), ("r1", "naive-api"),
                  ("validation", "search"), ("validation", "routed")]:
            self.assertIn(g, groups)

    def test_ids_unique(self):
        ids = [r["id"] for r in self.rows]
        self.assertEqual(len(ids), len(set(ids)))

    def test_routed_beats_primary_first_on_blocks(self):
        before = source_eval.stats(source_eval.select(self.rows, ["r1:primary-html", "r1:naive-api"]))
        after = source_eval.stats(source_eval.select(self.rows, ["validation:routed"]))
        self.assertLess(after["block_rate"], before["block_rate"])
        self.assertLessEqual(after["refusal_rate"], before["refusal_rate"])

    def test_routed_beats_search_on_quality(self):
        before = source_eval.stats(source_eval.select(self.rows, ["validation:search"]))
        after = source_eval.stats(source_eval.select(self.rows, ["validation:routed"]))
        self.assertGreater(after["reads_tier_1_2"], before["reads_tier_1_2"])
        self.assertEqual(after["reads_tier_5"], 0.0)

    def test_compare_gate_exit_codes(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(source_eval.cmd_compare(PROBE, "r1:primary-html,r1:naive-api", "validation:routed", True), 0)
            self.assertEqual(source_eval.cmd_compare(PROBE, "validation:routed", "r1:naive-api", True), 1)

    def test_stats_math(self):
        rows = [{"outcome": "OK", "tier": 1}, {"outcome": "OK", "tier": 5},
                {"outcome": "ROBOTS_REFUSED", "tier": 1}, {"outcome": "JS_EMPTY", "tier": 1}]
        s = source_eval.stats(rows)
        self.assertEqual((s["block_rate"], s["refusal_rate"], s["reads_tier_1_2"], s["reads_tier_5"]),
                         (50.0, 25.0, 50.0, 50.0))


class CommandLine(unittest.TestCase):
    def run_it(self, *args):
        return subprocess.run([sys.executable, "-B", os.path.join(FIXTURES, "source_eval.py"), *args],
                              capture_output=True, text=True)

    def test_help_shows_an_example(self):
        r = self.run_it("--help")
        self.assertEqual(r.returncode, 0)
        self.assertIn("example:", r.stdout)

    def test_a_bad_file_ends_in_one_line(self):
        with tempfile.TemporaryDirectory() as d:
            for name, text in (("missing.json", None), ("empty.json", ""), ("list.json", "[]"),
                               ("none.json", "{}"), ("row.json", '{"rows": [{"id": 1}]}')):
                path = os.path.join(d, name)
                if text is not None:
                    with open(path, "w", encoding="utf-8") as fh:
                        fh.write(text)
                r = self.run_it("score", path)
                self.assertEqual(r.returncode, 2, name)
                self.assertEqual(len(r.stderr.strip().splitlines()), 1, r.stderr)


class RouteTable(unittest.TestCase):
    def test_an_avoided_address_is_never_a_first_route(self):
        with open(ROUTES_MD, encoding="utf-8") as fh:
            table = fh.read().split("## 3.", 1)[1].split("## 4.", 1)[0]
        rows = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in table.splitlines()
                if ln.startswith("| ") and not ln.startswith("| Family")]
        self.assertGreater(len(rows), 10)
        first = {a for r in rows for a in re.findall(r"`([^`]+)`", r[1])}
        avoid = {a for r in rows for a in re.findall(r"`([^`]+)`", r[2])}
        self.assertEqual(first & avoid, set())

    def test_the_date_above_the_table_is_the_stamp(self):
        with open(ROUTES_MD, encoding="utf-8") as fh:
            text = fh.read()
        stamp = re.search(r"Last verified: (\d{4}-\d{2}-\d{2})", text).group(1)
        self.assertIn(f"Tried on {stamp}", text)
        self.assertTrue(os.path.isfile(os.path.join(FIXTURES, f"probe-{stamp}.json")))


if __name__ == "__main__":
    unittest.main()
