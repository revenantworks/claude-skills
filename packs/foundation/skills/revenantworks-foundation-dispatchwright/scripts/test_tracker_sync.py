"""Tests for tracker_sync.py: ledger parsing, derived fields, drift, render and escaping.

    python -m unittest discover -s scripts -p "test_*.py"

Every ledger and tracker is a string in a temporary folder; nothing is published.
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import tracker_sync as ts  # noqa: E402

LEDGER = """# Run ledger

Meters at plan (2026-11-29 09:00): weekly all-models 25%, weekly Fable 0%, resets 2026-12-03.

## Wave 1

| unit_id | items | class | model | effort | surface | est. tokens | blocked_by | files_allowed (indicative) | status |
|---|---|---|---|---|---|---|---|---|---|
| U1 | B1, B2 | build | opus | medium | subagent | 80k | — | src/ | verified |
| U2 | B3 | build | opus | high | subagent | 120k | — | src/ | **dispatched** |

## Wave 2

| unit_id | items | class | model | effort | surface | est. tokens | blocked_by | files_allowed (indicative) | status |
|---|---|---|---|---|---|---|---|---|---|
| U3 | B4 | build | sonnet | medium | subagent | 40k | U1 | docs/ | planned |
| U4 | B6 | build | opus | medium | subagent | 60k | U2 | src/ | planned |
| U5 | B7 | land | opus | medium | subagent | 30k | — | — | landed locally (abc1234) |
"""


def tracker(items, **kw):
    t = {"schema": "rw-tracker/1", "run": {"title": "Test run", "stale_after_h": 3}, "items": items}
    t.update(kw)
    return t


def item(iid, state, unit=None, **kw):
    d = {"id": iid, "title": "Item " + iid, "state": state}
    if unit:
        d["unit"] = unit
    d.update(kw)
    return d


IN_STEP = [item("B1", "done", "U1"), item("B2", "done", "U1"), item("B3", "building", "U2"),
           item("B4", "todo", "U3"), item("B6", "todo", "U4"), item("B7", "landing", "U5")]


class Parse(unittest.TestCase):
    def setUp(self):
        self.l = ts.parse_ledger(LEDGER)

    def test_units_statuses_and_waves(self):
        u = self.l["units"]
        self.assertEqual(self.l["order"], ["U1", "U2", "U3", "U4", "U5"])
        self.assertEqual(u["U2"]["status"], "dispatched")
        self.assertEqual(u["U5"]["status"], "landed locally")
        self.assertEqual(u["U1"]["items"], ["B1", "B2"])
        self.assertEqual(u["U3"]["blocked_by"], ["U1"])
        self.assertEqual(u["U1"]["blocked_by"], [])
        self.assertEqual((u["U1"]["wave"], u["U4"]["wave"]), ("1", "2"))

    def test_meters_line(self):
        self.assertEqual(self.l["meters"]["weekly_all"], 25)
        self.assertEqual(self.l["meters"]["resets"], "2026-12-03")

    def test_derived_now_and_next(self):
        d = ts.derive(self.l)
        self.assertEqual(d["now"], ["U2"])
        self.assertEqual(d["next"], ["U3"])  # U4 waits on U2, still open
        self.assertEqual([w["wave"] for w in d["waves"]], ["1", "2"])
        self.assertEqual(d["waves"][1]["units"][2]["state"], "landing")

    def test_recovery_open_and_exited(self):
        line = "Recovery state entered 2026-11-29 10:00: main red after U2; fixer U9; nothing lands until green."
        self.assertEqual(ts.parse_ledger(LEDGER + "\n" + line + "\n")["recovery"]["fixer"], "U9")
        exited = line + " Exit 2026-11-29 12:00: green again."
        self.assertIsNone(ts.parse_ledger(LEDGER + "\n" + exited + "\n")["recovery"])


class Check(unittest.TestCase):
    def setUp(self):
        self.l = ts.parse_ledger(LEDGER)

    def test_in_step_is_clean(self):
        self.assertEqual(ts.check(self.l, tracker(IN_STEP)), [])

    def test_verified_unit_with_open_item_drifts(self):
        row = "| 60k | U2 | src/ | planned |"
        self.assertIn(row, LEDGER)
        led = ts.parse_ledger(LEDGER.replace(row, "| 60k | U2 | src/ | verified |"))
        out = ts.check(led, tracker(IN_STEP[:4] + [item("B6", "building", "U4"), IN_STEP[5]]))
        self.assertEqual(out, ["item B6 is building but unit U4 is verified"])

    def test_unit_names_missing_item(self):
        out = ts.check(self.l, tracker(IN_STEP[:5]))
        self.assertIn("unit U5 names item B7, which the tracker lacks", out)

    def test_open_item_with_unit_missing_from_ledger(self):
        out = ts.check(self.l, tracker(IN_STEP + [item("B9", "review", "U8")]))
        self.assertEqual(out, ["item B9 is review but unit U8 is not in the ledger"])

    def test_bad_state_is_named(self):
        out = ts.check(self.l, tracker(IN_STEP + [item("B9", "doing")]))
        self.assertEqual(out, ["item B9: bad state 'doing'"])

    def test_intake_counts(self):
        src = {"kind": "playtest", "batch": "PT1"}
        items = IN_STEP + [item("P1", "todo", source=src), item("P2", "todo", source=src)]
        good = {"batch": "PT1", "items": 3, "accepted": 2, "deferred": 0, "rejected": 1}
        self.assertEqual(ts.check(self.l, tracker(items, intake=[good])), [])
        bad = dict(good, accepted=3, rejected=0)
        out = ts.check(self.l, tracker(items, intake=[bad]))
        self.assertEqual(out, ["intake PT1: 3 accepted or deferred but 2 tracker items carry the batch"])


class Render(unittest.TestCase):
    def setUp(self):
        with open(ts.TEMPLATE, encoding="utf8") as f:
            self.tpl = f.read()
        self.l = ts.parse_ledger(LEDGER)

    def blob(self, html):
        m = ts.DATA_RE.search(html)
        return m.group(2)

    def test_render_inlines_derived_fields(self):
        html = ts.render(self.l, tracker(IN_STEP, now=["stale"]), self.tpl, now="2026-11-29T10:00Z")
        data = json.loads(self.blob(html))
        self.assertEqual(data["now"], ["U2"])  # derived, never the tracker's own copy
        self.assertEqual(data["run"]["updated"], "2026-11-29T10:00Z")
        self.assertFalse(data["theme"]["repo"])

    def test_script_title_cannot_close_the_data_block(self):
        evil = item("B9", "todo", title="</script><script>alert(1)</script>")
        html = ts.render(self.l, tracker(IN_STEP + [evil]), self.tpl)
        self.assertEqual(html.count("</script>"), 2)
        self.assertEqual(json.loads(self.blob(html))["items"][-1]["title"], evil["title"])

    def test_renderer_escapes_and_flags_bad_state(self):
        self.assertIn("function esc(", self.tpl)
        self.assertIn("bad state: ", self.tpl)
        self.assertNotIn("innerHTML=it.", self.tpl)

    def test_tokens_slot_and_refusal(self):
        css = ':root[data-ck-pal="repo"]{--accent:#123456}'
        html = ts.render(self.l, tracker(IN_STEP), self.tpl, tokens=css)
        self.assertIn(css, html)
        self.assertTrue(json.loads(self.blob(html))["theme"]["repo"])
        with self.assertRaises(ValueError):
            ts.render(self.l, tracker(IN_STEP), self.tpl, tokens="</style><script>x</script>")

    def test_neutral_default_without_tokens(self):
        self.assertIn('data-ck-pal="neutral"', self.tpl)
        self.assertIn("/* tokens slot */", self.tpl)
        self.assertNotIn("data-theme=", self.tpl.split("<script>")[1].replace('[data-theme="', ""))

    def test_empty_run_renders(self):
        html = ts.render(ts.parse_ledger("# Empty ledger\n"), tracker([]), self.tpl)
        data = json.loads(self.blob(html))
        self.assertEqual((data["now"], data["next"], data["waves"]), ([], [], []))
        self.assertIn("No items yet", html)

    def test_stale_window_is_carried(self):
        data = json.loads(self.blob(ts.render(self.l, tracker([]), self.tpl, now="2026-11-29T00:00Z")))
        self.assertEqual(data["run"]["stale_after_h"], 3)
        self.assertIn("Stale: not updated in", self.tpl)


class Cli(unittest.TestCase):
    def run_main(self, argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = ts.main(argv)
        return code, buf.getvalue()

    def test_check_exit_codes_and_render_file(self):
        with tempfile.TemporaryDirectory() as d:
            led, trk, out = (os.path.join(d, n) for n in ("ledger.md", "tracker.json", "page.html"))
            with open(led, "w", encoding="utf8") as f:
                f.write(LEDGER)
            with open(trk, "w", encoding="utf8") as f:
                json.dump(tracker(IN_STEP), f)
            self.assertEqual(self.run_main(["check", "--ledger", led, "--tracker", trk])[0], 0)
            code, _ = self.run_main(["render", "--ledger", led, "--tracker", trk, "--out", out])
            self.assertEqual(code, 0)
            self.assertTrue(os.path.getsize(out) > 1000)
            with open(trk, "w", encoding="utf8") as f:
                json.dump(tracker(IN_STEP[:5]), f)
            code, text = self.run_main(["check", "--ledger", led, "--tracker", trk])
            self.assertEqual(code, 1)
            self.assertIn("DRIFT unit U5 names item B7", text)


if __name__ == "__main__":
    unittest.main()
