"""Tests for tokens_check.py (stdlib unittest; run from this folder or via discover)."""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tokens_check as tc  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "tokens_check.py")


class ContrastRatio(unittest.TestCase):
    def test_black_on_white_is_21(self):
        self.assertAlmostEqual(tc.contrast_ratio("#000000", "#ffffff"), 21.0, places=2)

    def test_same_colour_is_1(self):
        self.assertAlmostEqual(tc.contrast_ratio("#777777", "#777777"), 1.0, places=4)

    def test_order_does_not_matter(self):
        a = tc.contrast_ratio("#336699", "#f0f0f0")
        b = tc.contrast_ratio("#f0f0f0", "#336699")
        self.assertAlmostEqual(a, b, places=6)

    def test_known_pair_767676_on_white(self):
        # The classic smallest grey that clears 4.5:1 on white.
        self.assertAlmostEqual(tc.contrast_ratio("#767676", "#ffffff"), 4.54, places=2)

    def test_short_hex(self):
        self.assertAlmostEqual(tc.contrast_ratio("#000", "#fff"), 21.0, places=2)

    def test_a_see_through_colour_is_refused(self):
        for fg, bg in (("#1a1a1a10", "#ffffff"), ("#1a1a1a", "#fffa"), ("#0000", "#fff")):
            with self.subTest(fg=fg, bg=bg), self.assertRaisesRegex(ValueError, "see-through"):
                tc.contrast_ratio(fg, bg)
        self.assertAlmostEqual(tc.contrast_ratio("#000000ff", "#ffff"), 21.0, places=2)

    def test_bad_hex_raises(self):
        with self.assertRaises(ValueError):
            tc.contrast_ratio("blue", "#ffffff")


def _good_doc():
    return {
        "name": "Example",
        "color": {
            "themes": [{"id": "light", "name": "Light"}],
            "tokens": [
                {"name": "surface", "value": "#ffffff", "usage": "Page ground."},
                {"name": "ink", "value": {"light": "#1a1a1a"}, "usage": "Text on surface."},
                {"name": "border-lit", "value": "{ink}", "usage": "Focus edge."},
            ],
        },
        "spacing": {"tokens": [{"name": "space-4", "value": "16px", "usage": "Card padding."}]},
        "type": {"fonts": [], "families": {"sans": "system-ui, sans-serif"}, "groups": []},
    }


class CheckTokens(unittest.TestCase):
    def test_clean_doc_has_no_findings(self):
        self.assertEqual(tc.check_tokens(_good_doc()), [])

    def test_map_shaped_family_is_flagged(self):
        doc = _good_doc()
        doc["color"] = {"brand": {"$value": "#ff0000", "$type": "color"}}
        findings = tc.check_tokens(doc)
        self.assertTrue(any("SHAPE" in f and "color" in f for f in findings), findings)

    def test_bad_name_is_flagged(self):
        doc = _good_doc()
        doc["spacing"]["tokens"].append({"name": "space 8", "value": "32px", "usage": "x"})
        self.assertTrue(any("NAME" in f and "space 8" in f for f in tc.check_tokens(doc)))

    def test_duplicate_across_families_is_flagged(self):
        doc = _good_doc()
        doc["spacing"]["tokens"].append({"name": "ink", "value": "4px", "usage": "x"})
        self.assertTrue(any("DUPLICATE" in f and "ink" in f for f in tc.check_tokens(doc)))

    def test_dropping_colour_values_are_flagged(self):
        for bad in ("red", "var(--x)", "color-mix(in oklch, #fff, #000)", "transparent"):
            doc = _good_doc()
            doc["color"]["tokens"].append({"name": "bad", "value": bad, "usage": "x"})
            self.assertTrue(any("VALUE" in f for f in tc.check_tokens(doc)), bad)

    def test_alias_to_missing_token_is_flagged(self):
        doc = _good_doc()
        doc["color"]["tokens"].append({"name": "ghost", "value": "{nope}", "usage": "x"})
        self.assertTrue(any("ALIAS" in f and "nope" in f for f in tc.check_tokens(doc)))

    def test_self_alias_is_flagged(self):
        doc = _good_doc()
        doc["color"]["tokens"].append({"name": "loop", "value": "{loop}", "usage": "x"})
        self.assertTrue(any("ALIAS" in f and "loop" in f for f in tc.check_tokens(doc)))

    def test_missing_usage_is_flagged(self):
        doc = _good_doc()
        doc["spacing"]["tokens"].append({"name": "space-8", "value": "32px"})
        self.assertTrue(any("USAGE" in f and "space-8" in f for f in tc.check_tokens(doc)))


    def test_object_value_is_flagged_in_every_family(self):
        for fam, bad in (
            ("spacing", {"value": 16, "unit": "px"}),
            ("spacing", {"light": {"value": 16, "unit": "px"}}),
            ("shadow", {"color": "#000000", "blur": {"value": 4, "unit": "px"}}),
            ("shadow", ["0", "2px"]),
        ):
            doc = _good_doc()
            doc.setdefault(fam, {"tokens": []})["tokens"].append({"name": "bad", "value": bad, "usage": "x"})
            found = [f for f in tc.check_tokens(doc) if f.startswith("VALUE %s" % fam)]
            self.assertEqual(len(found), 1, (bad, tc.check_tokens(doc)))

    def test_plain_and_per_theme_values_stay_clean(self):
        for good in ("16px", 16, 1.5, {"light": "16px", "dark": "12px"}, {"light": 16, "dark": 12}):
            doc = _good_doc()
            doc["spacing"]["tokens"].append({"name": "good", "value": good, "usage": "x"})
            self.assertEqual(tc.check_tokens(doc), [], good)


THEME_IDS = ["day", "night"] + ["extra-%d" % i for i in range(1, 9)]


def _accepted_shape():
    """Made-up file in the shape the page takes: ten themes, lists of styles, no motion."""
    return {
        "name": "Example", "version": 1,
        "color": {
            "themes": [{"id": i, "name": i.title()} for i in THEME_IDS],
            "tokens": [
                {"name": "ground", "value": {i: "#ffffff" for i in THEME_IDS}, "usage": "The page."},
                {"name": "ink", "value": {i: "#1a1a1a" for i in THEME_IDS}, "usage": "Text on ground."},
            ],
        },
        "type": {
            "fonts": [],
            "families": {"head": "Georgia, serif", "text": "system-ui, sans-serif"},
            "groups": [
                {"name": "Heads", "family": "head", "styles": [{"name": "title", "fontSize": "1.5rem"}]},
                {"name": "Text", "family": "text", "styles": [
                    {"name": "body", "fontSize": 16}, {"name": "code", "fontSize": ".875rem", "family": "head"}]},
            ],
        },
        "spacing": {"tokens": [{"name": "space-1", "value": "4px", "usage": "Gap."}]},
        "shadow": {"tokens": [{"name": "lift", "value": {"day": "0 1px 2px #000000", "night": "none"},
                               "usage": "Menus."}]},
        "opacity": {"tokens": [{"name": "dim", "value": 0.5, "usage": "Disabled."}]},
    }


def _rejected_shape():
    """The same file with string themes, one style object per group, and a motion family."""
    doc = _accepted_shape()
    doc["color"]["themes"] = list(THEME_IDS)
    doc["type"]["groups"] = [
        {"name": "title", "styles": {"fontFamily": "head", "fontSize": "1.5rem"}},
        {"name": "body", "styles": {"fontFamily": "text", "fontSize": "1rem"}},
    ]
    doc["motion"] = {"tokens": [{"name": "quick", "value": "100ms", "usage": "Feedback."}]}
    return doc


class PageShape(unittest.TestCase):
    def _find(self, doc, *words):
        return [f for f in tc.check_tokens(doc) if all(w in f for w in words)]

    def test_accepted_shape_is_clean(self):
        self.assertEqual(tc.check_tokens(_accepted_shape()), [])

    def test_rejected_shape_is_flagged(self):
        doc = _rejected_shape()
        self.assertEqual(len(self._find(doc, "THEME")), len(THEME_IDS), tc.check_tokens(doc))
        self.assertEqual(len(self._find(doc, "TYPE", "styles")), 2)
        self.assertEqual(len(self._find(doc, "FAMILY motion", "claude.ai")), 1)

    def test_theme_entry_needs_id_and_name(self):
        for bad in ({"id": "day"}, {"name": "Day"}, {"id": "", "name": "Day"}, {"id": "a b", "name": "Day"}, 7, None):
            doc = _accepted_shape()
            doc["color"]["themes"].append(bad)
            self.assertEqual(len(self._find(doc, "THEME")), 1, bad)

    def test_themes_must_be_a_filled_list(self):
        for bad in ([], {"day": "Day"}, "day"):
            doc = _good_doc()
            doc["color"]["themes"] = bad
            self.assertTrue(self._find(doc, "THEME color.themes"), bad)

    def test_unknown_theme_key_is_flagged_once_per_family(self):
        for fam in ("color", "shadow"):
            doc = _accepted_shape()
            for t in doc[fam]["tokens"]:
                t["value"]["dusk"] = "#222222"
            self.assertEqual(len(self._find(doc, "THEME %s" % fam, "'dusk'")), 1)

    def test_theme_key_with_no_themes_is_flagged(self):
        doc = _good_doc()
        del doc["color"]["themes"]
        self.assertEqual(len(self._find(doc, "THEME color", "'light'")), 1)

    def test_theme_ids_compare_without_case(self):
        doc = _accepted_shape()
        doc["color"]["themes"][0]["id"] = "Day"
        self.assertEqual(tc.check_tokens(doc), [])

    def test_style_needs_a_name_and_a_readable_size(self):
        for bad in ({"fontSize": "1rem"}, {"name": "x"}, {"name": "x", "fontSize": "clamp(1rem, 2vw, 2rem)"},
                    {"name": "x", "fontSize": True}, "x"):
            doc = _accepted_shape()
            doc["type"]["groups"][0]["styles"].append(bad)
            self.assertEqual(len(self._find(doc, "TYPE")), 1, (bad, tc.check_tokens(doc)))

    def test_group_family_must_exist(self):
        for bad in ("nope", None, ["head"]):
            doc = _accepted_shape()
            doc["type"]["groups"][0]["family"] = bad
            self.assertEqual(len(self._find(doc, "TYPE", "family")), 1, bad)

    def test_style_family_must_exist_and_can_replace_the_groups(self):
        doc = _accepted_shape()
        del doc["type"]["groups"][0]["family"]
        doc["type"]["groups"][0]["styles"][0]["family"] = "text"
        self.assertEqual(tc.check_tokens(doc), [])
        doc["type"]["groups"][0]["styles"][0]["family"] = "nope"
        self.assertEqual(len(self._find(doc, "TYPE", "'nope'")), 1)

    def test_type_and_its_parts_need_their_shape(self):
        for part, bad in ((None, []), ("groups", {"a": {}}), ("groups", ["a"]), ("families", ["head"])):
            doc = _accepted_shape()
            if part is None:
                doc["type"] = bad
            else:
                doc["type"][part] = bad
            self.assertTrue(self._find(doc, "TYPE"), (part, bad))

    def test_family_that_is_a_bare_list_is_flagged(self):
        for fam in ("color", "spacing", "radius", "shadow", "motion"):
            doc = _accepted_shape()
            doc[fam] = [{"name": "x", "value": "1px", "usage": "y"}]
            self.assertTrue(self._find(doc, " %s: " % fam), fam)

    def test_more_than_eight_themes_is_a_note(self):
        notes = tc.token_notes(_accepted_shape())
        self.assertEqual(len(notes), 1)
        self.assertIn("10 themes", notes[0])
        doc = _accepted_shape()
        doc["color"]["themes"] = doc["color"]["themes"][:8]
        self.assertEqual(tc.token_notes(doc), [])

    def test_colours_with_no_themes_is_a_note(self):
        doc = _good_doc()
        del doc["color"]["themes"]
        self.assertTrue(any("no themes" in n for n in tc.token_notes(doc)))


class DtcgToList(unittest.TestCase):
    def test_object_values_become_strings(self):
        out = tc.dtcg_to_list({
            "spacing": {"md": {"$type": "dimension", "$value": {"value": 16, "unit": "px"}, "$description": "Pad."}},
            "motion": {"fast": {"$type": "duration", "$value": {"value": 1.5, "unit": "s"}, "$description": "Exit."}},
            "color": {
                "accent": {"$type": "color", "$description": "Links.", "$value": {
                    "colorSpace": "srgb", "components": [0.06, 0.43, 0.43], "hex": "#0f6e6e"}},
                "wide": {"$type": "color", "$description": "Glow.", "$value": {
                    "colorSpace": "display-p3", "components": [1, 0, 0]}},
            },
        })
        self.assertEqual(out["spacing"]["tokens"][0]["value"], "16px")
        self.assertEqual(out["motion"]["tokens"][0]["value"], "1.5s")
        self.assertEqual(out["color"]["tokens"][0]["value"], "#0f6e6e")
        glass = tc.dtcg_to_list({"color": {"glass": {"$value": {"hex": "#000000", "alpha": 0.5}}}})
        self.assertEqual(glass["color"]["tokens"][0]["value"], "#00000080")
        # A colour object with no hex has no string to give: it stays, and the check names it.
        # The motion family converts too, and the check says that the page does not read it.
        findings = tc.check_tokens(out)
        self.assertEqual(len(findings), 2, findings)
        self.assertTrue(any(f.startswith("VALUE color: 'wide'") for f in findings), findings)
        self.assertTrue(any(f.startswith("FAMILY motion") for f in findings), findings)

    def test_nested_groups_become_list_entries(self):
        src = {
            "color": {
                "brand": {"primary": {"$type": "color", "$value": "#225588", "$description": "Links."}},
                "ink": {"$type": "color", "$value": "{color.brand.primary}"},
            },
            "spacing": {"md": {"$type": "dimension", "$value": "16px"}},
        }
        out = tc.dtcg_to_list(src)
        names = {t["name"]: t for t in out["color"]["tokens"]}
        self.assertEqual(names["brand-primary"]["value"], "#225588")
        self.assertEqual(names["brand-primary"]["usage"], "Links.")
        self.assertEqual(names["ink"]["value"], "{brand-primary}")
        self.assertEqual(out["spacing"]["tokens"][0]["name"], "md")
        # Shape, names and aliases are clean; a token with no $description still needs a
        # usage note, and the check says so rather than the converter inventing one.
        findings = tc.check_tokens(out)
        self.assertTrue(findings and all(f.startswith("USAGE") for f in findings), findings)

    def test_converted_output_is_list_shaped(self):
        out = tc.dtcg_to_list({"radius": {"sm": {"$value": "4px"}}})
        self.assertIsInstance(out["radius"]["tokens"], list)


class Cli(unittest.TestCase):
    def _run(self, *args):
        return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True)

    def test_contrast_cli_prints_ratio(self):
        r = self._run("contrast", "#000000", "#ffffff")
        self.assertEqual(r.returncode, 0)
        self.assertIn("21.00", r.stdout)

    def test_a_ratio_under_the_floor_is_never_printed_as_the_floor(self):
        self.assertLess(tc.contrast_ratio("#318740", "#ffffff"), 4.5)
        self.assertEqual(self.plain("contrast", "#318740", "#ffffff")[1].strip(), "4.49:1")

    def plain(self, *args):
        """(exit code, stdout, stderr) of one call; a traceback would fail the test."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = tc.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_help_shows_an_example(self):
        for flag in ("--help", "-h"):
            code, out, err = self.plain(flag)
            self.assertEqual((code, err), (0, ""))
            self.assertIn("python scripts/tokens_check.py contrast", out)

    def test_a_plain_mistake_is_one_line_and_exit_2(self):
        with tempfile.TemporaryDirectory() as d:
            bad, empty, listed = (os.path.join(d, n) for n in ("bad.json", "empty.json", "list.json"))
            for path, text in ((bad, "{not json"), (empty, ""), (listed, "[]")):
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(text)
            calls = [("contrast", "#1a1a1a10", "#ffffff"), ("contrast", "teal", "#ffffff"), ("contrast", "#fff"),
                     ("folder", os.path.join(d, "none")), ("paint", "x")]
            calls += [(job, path) for job in ("check", "convert")
                      for path in (bad, empty, listed, os.path.join(d, "none.json"))]
            for call in calls:
                with self.subTest(call=call):
                    code, out, err = self.plain(*call)
                    self.assertEqual((code, out), (2, ""))
                    self.assertEqual(err.count("\n"), 1, err)

    def test_check_cli_exits_1_on_findings(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "tokens.json")
            with open(p, "w", encoding="utf-8") as fh:
                json.dump({"color": {"brand": {"$value": "#ff0000"}}}, fh)
            r = self._run("check", p)
        self.assertEqual(r.returncode, 1)
        self.assertIn("SHAPE", r.stdout)

    def test_check_cli_exits_0_when_clean(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "tokens.json")
            with open(p, "w", encoding="utf-8") as fh:
                json.dump(_good_doc(), fh)
            r = self._run("check", p)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        last = r.stdout.strip().splitlines()[-1]
        self.assertTrue(last.startswith("0 finding(s)"), last)
        for part in ("names", "usage notes", "aliases", "colour values", "themes", "text styles", "families"):
            self.assertIn(part, last)

    def test_check_cli_prints_a_note_and_still_exits_0(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "tokens.json")
            with open(p, "w", encoding="utf-8") as fh:
                json.dump(_accepted_shape(), fh)
            r = self._run("check", p)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("NOTE", r.stdout)

    def test_convert_cli_writes_list_shape(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "dtcg.json")
            with open(p, "w", encoding="utf-8") as fh:
                json.dump({"color": {"a": {"$value": "#123456"}}}, fh)
            r = self._run("convert", p)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["color"]["tokens"][0]["name"], "a")


IDS = {"mark.svg": "0a" * 16, "photo.png": "1b" * 16}


class Folder(unittest.TestCase):
    """A made-up system folder: `project/` with the text files, and the pictures as they were cut."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.top = tmp.name
        self._put("project/tokens.json", json.dumps(_good_doc()))
        self._put("project/README.md", "Set body copy in ink on surface.")
        self._put("project/components/Cover/preview.html", "<p>Example</p>")
        self._put("project/assets/Marks/README.md", "mark.svg: ink on surface.")
        self._put("project/assets/Marks/mark.svg", "<svg/>")
        self._put("project/assets/Marks/photo.png", "0123456789")
        self.index = {
            "v": 3,
            "createdOnFiles": {"v": 1, "at": "2026-01-02T03:04:05Z"},
            "assetGroups": {"Marks": {"name": "Marks", "order": list(IDS), "files": {
                "mark.svg": {"name": "mark.svg", "blob": IDS["mark.svg"], "size": 6, "type": "image/svg+xml"},
                "photo.png": {"name": "photo.png", "blob": IDS["photo.png"], "size": 10, "type": "image/png"}}}},
            "lastChange": {"by": "Claude", "at": "2026-01-02T03:04:05Z", "note": "First copy."},
        }
        self.entries = self.index["assetGroups"]["Marks"]["files"]

    def _put(self, rel, text):
        full = os.path.join(self.top, *rel.split("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)

    def _drop(self, rel):
        os.remove(os.path.join(self.top, *rel.split("/")))

    def _run(self, sub="", index=True):
        if index:
            self._put("project/design-system.json", json.dumps(self.index))
        r = subprocess.run([sys.executable, SCRIPT, "folder", os.path.join(self.top, sub)],
                           capture_output=True, text=True)
        self.assertNotIn("Traceback", r.stderr)
        lines = r.stdout.strip().splitlines()
        self.last = lines[-1] if lines else ""
        self.notes = [x for x in lines[:-1] if x.startswith("NOTE")]
        return r.returncode, [x for x in lines[:-1] if not x.startswith("NOTE")]

    def _one(self, *words, **kw):
        code, found = self._run(**kw)
        self.assertEqual((code, len(found)), (1, 1), found)
        for w in words:
            self.assertIn(w, found[0])
        self.assertTrue(self.last.startswith("1 finding(s)"), self.last)

    def test_complete_folder_passes_and_says_what_was_looked_at(self):
        self.assertEqual(self._run(), (0, []))
        self.assertEqual(self.notes, [])
        for part in ("text styles", "README.md", "cover", "createdOnFiles", "lastChange", "2 of 2 picture sizes",
                     "nothing else"):
            self.assertIn(part, self.last)

    def test_the_project_folder_itself_can_be_named(self):
        self.assertEqual(self._run("project"), (0, []))

    def test_folder_with_the_files_at_its_top(self):
        os.rename(os.path.join(self.top, "project"), os.path.join(self.top, "example"))
        self.assertEqual(self._run("example", index=False), (0, []))

    def test_missing_or_empty_cover(self):
        self._drop("project/components/Cover/preview.html")
        self._one("project/components/Cover/preview.html")
        self._put("project/components/Cover/preview.html", "")
        self._one("project/components/Cover/preview.html")

    def test_missing_readme(self):
        self._drop("project/README.md")
        self._one("project/README.md")

    def test_missing_tokens_file(self):
        self._drop("project/tokens.json")
        self._one("project/tokens.json")
        self.assertNotIn("text styles", self.last)

    def test_index_without_marker_or_change_record(self):
        for key in ("createdOnFiles", "lastChange"):
            for bad in (None, {}, True):
                kept = self.index[key]
                self.index[key] = bad
                self._one("project/design-system.json", key)
                self.index[key] = kept

    def test_picture_without_an_id(self):
        for bad in (None, "", " ", 7):
            self.entries["mark.svg"]["blob"] = bad
            self._one("project/design-system.json", "Marks/mark.svg", "no id")
        del self.entries["mark.svg"]["blob"]
        self._one("Marks/mark.svg", "no id")

    def test_picture_size_differs_from_the_file(self):
        for bad in (7, None, "6", True):
            self.entries["mark.svg"]["size"] = bad
            self._one("project/assets/Marks/mark.svg", "size", "6")

    def test_picture_file_the_index_does_not_name(self):
        self._put("project/assets/Marks/spare.webp", "x")
        self._one("project/assets/Marks/spare.webp", "not in the index")

    def test_a_name_outside_the_code_page_is_printed(self):
        self._put("project/assets/Marks/\u03a9.svg", "x")
        self._put("project/design-system.json", json.dumps(self.index))
        r = subprocess.run([sys.executable, SCRIPT, "folder", self.top], capture_output=True, encoding="utf-8",
                           env=dict(os.environ, PYTHONIOENCODING="cp1252"))
        self.assertEqual((r.returncode, r.stderr), (1, ""))
        self.assertIn("PICTURE project/assets/Marks/\u03a9.svg: not in the index", r.stdout)
        self.assertIn("1 finding(s)", r.stdout)

    def test_same_file_name_in_another_group_is_not_named(self):
        self._put("project/assets/Other/mark.svg", "<svg/>")
        self._one("project/assets/Other/mark.svg", "not in the index")

    def test_named_picture_that_is_not_there(self):
        self._drop("project/assets/Marks/photo.png")
        self._one("Marks/photo.png", "no such picture")

    def test_no_picture_files_at_all_is_a_note(self):
        for name in IDS:
            self._drop("project/assets/Marks/" + name)
        self.assertEqual(self._run(), (0, []))
        self.assertEqual(len(self.notes), 1)
        self.assertIn("0 of 2 picture sizes", self.last)

    def test_saved_copy_with_pictures_named_by_id_beside_project(self):
        for name, blob in IDS.items():
            self._drop("project/assets/Marks/" + name)
            self._put("assets/%s%s" % (blob, os.path.splitext(name)[1]), "x" * self.entries[name]["size"])
        for sub in ("", "project"):
            self.assertEqual(self._run(sub), (0, []))
            self.assertIn("2 of 2 picture sizes", self.last)
        self._put("assets/%s.svg" % ("2c" * 16), "x")
        self._one("assets/%s.svg" % ("2c" * 16), "not in the index")
        self._drop("assets/%s.svg" % ("2c" * 16))
        self.entries["photo.png"]["size"] = 11
        self._one("assets/%s.png" % IDS["photo.png"], "size")

    def test_no_index_yet_is_one_note_and_the_rest_is_checked(self):
        self.assertEqual(self._run(index=False), (0, []))
        self.assertEqual(len(self.notes), 1)
        self.assertIn("index not written yet", self.notes[0])
        self.assertNotIn("lastChange", self.last)
        self._drop("project/README.md")
        self._one("project/README.md", index=False)

    def test_token_findings_come_through(self):
        doc = _good_doc()
        doc["spacing"]["tokens"].append({"name": "space-8", "value": "32px"})
        self._put("project/tokens.json", json.dumps(doc))
        self._one("USAGE", "space-8")

    def test_broken_files_are_findings_not_crashes(self):
        for name in ("tokens.json", "design-system.json"):
            for bad in ("{", "[]"):
                self._put("project/design-system.json", json.dumps(self.index))
                self._put("project/tokens.json", json.dumps(_good_doc()))
                self._put("project/" + name, bad)
                self._one("project/" + name, index=False)

    def test_broken_index_parts_are_findings_not_crashes(self):
        for bad in ([], {"Marks": []}, {"Marks": {"files": []}}):
            self.index["assetGroups"] = bad
            code, found = self._run()
            self.assertEqual(code, 1, bad)
            self.assertTrue(any("assetGroups" in f for f in found), found)
        self.index["assetGroups"] = {"Marks": {"files": dict(self.entries, **{"mark.svg": "x"})}}
        self._one("Marks/mark.svg", "no id")

    def test_a_path_that_is_no_folder_is_a_usage_error(self):
        for sub in ("nowhere", "project/README.md"):
            code, found = self._run(sub)
            self.assertEqual((code, found, self.last), (2, [], ""))

    def test_nothing_is_written(self):
        def names():
            return sorted(os.path.join(d, f) for d, _, fs in os.walk(self.top) for f in fs)
        self._put("project/design-system.json", json.dumps(self.index))
        before = names()
        self._run()
        self.assertEqual(names(), before)


if __name__ == "__main__":
    unittest.main()
