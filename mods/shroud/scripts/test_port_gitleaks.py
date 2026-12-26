"""Tests for port_gitleaks.py: the RE2 to JavaScript pattern port, and the defanging.

Run: python -m unittest discover -s mods/shroud/scripts -p "test_*.py"
Stdlib only. Every sample is made up and no sample is a key.
"""
import contextlib
import io
import re
import unittest
from pathlib import Path
from unittest import mock

import port_gitleaks as port


class Convert(unittest.TestCase):
    def test_case_folding_is_written_out(self):
        self.assertEqual(port.convert(r"(?i)ab-1"), "[aA][bB]-1")
        self.assertEqual(port.convert(r"(?i)[a-c_]"), "[a-c_A-C]")

    def test_a_flag_group_ends_where_it_closes(self):
        self.assertEqual(port.convert(r"(?i:a)b"), "(?:[aA])b")
        self.assertEqual(port.convert(r"(?i)a(?-i:b)c"), "[aA](?:b)[cC]")

    def test_named_groups_anchors_and_dots(self):
        self.assertEqual(port.convert(r"(?P<key>x)"), "(?<key>x)")
        self.assertEqual(port.convert(r"\Ax\z"), "^x$")
        self.assertEqual(port.convert(r"(?s).x"), r"[\s\S]x")
        self.assertEqual(port.convert(r".x"), ".x")

    def test_escapes_stay_whole_and_a_slash_is_escaped(self):
        self.assertEqual(port.convert(r"(?i)\x60\b\."), r"\x60\b\.")
        self.assertEqual(port.convert("a/b"), r"a\/b")

    def test_a_class_with_a_bracket_or_a_last_dash(self):
        self.assertEqual(port.convert(r"[^]a]"), "[^]a]")
        self.assertEqual(port.convert(r"(?i)[a-]"), "[aA-]")

    def test_a_posix_class_is_refused(self):
        with self.assertRaises(ValueError):
            port.convert("[[:alnum:]]")


class Defang(unittest.TestCase):
    LONG = "madeupexamplewordmadeupexampleword"

    def test_a_long_run_is_broken_and_still_matches_the_same_text(self):
        out = port.defang(self.LONG)
        self.assertNotEqual(out, self.LONG)
        self.assertIsNone(re.search(r"[A-Za-z0-9]{%d}" % port.RUN, out))
        self.assertIsNotNone(re.fullmatch(out, self.LONG))
        self.assertIsNone(re.fullmatch(out, self.LONG.upper()))

    def test_short_runs_classes_and_repeats_are_left_alone(self):
        for pattern in ("short", r"[a-z0-9]{20}", r"\bword\b", "abcdefgh+"):
            self.assertEqual(port.defang(pattern), pattern)

    def test_a_second_pass_changes_nothing(self):
        once = port.defang(self.LONG)
        self.assertEqual(port.defang(once), once)


class ShippedRules(unittest.TestCase):
    def test_the_generated_file_is_already_defanged(self):
        """--defang on a copy of the shipped file finds nothing to change."""
        before = port.OUT.read_text(encoding="utf-8")
        written = {}

        def keep(_self, text, **_kw):
            written["text"] = text
            return len(text)

        with mock.patch.object(Path, "write_text", keep), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(port.rewrite_defanged(), 0)
        self.assertEqual(written["text"], before)

    def test_the_head_names_the_tag_and_the_rule_count(self):
        text = port.OUT.read_text(encoding="utf-8")
        tag = re.search(r'GITLEAKS_VERSION = "(v[\d.]+)"', text).group(1)
        self.assertIn(f"Source: gitleaks {tag},", text)
        said = int(re.search(r"^// (\d+) of \d+ rules ported", text, re.M).group(1))
        self.assertEqual(len(re.findall(r'^  \{"id": ', text, re.M)), said)


if __name__ == "__main__":
    unittest.main()
