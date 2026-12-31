#!/usr/bin/env python3
"""Tests for pixel_post.py (pixelsmith's diffusion-contract post-process).

Run: python -m unittest discover -s scripts -p "test_*.py"
Stdlib only; fixtures live in a temp directory.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pixel_post as pp  # noqa: E402

SPEC = ("```spec\nnative: 4x4 px\npalette: [#28283c, #dcc878]  # dark to light\n"
        "palette_source: art bible, section 2\ncount: 2\n"
        "terrains: {grass: 45}\nkey_colour: #ff00ff\n```\n")
DARK, LIGHT, KEY = (40, 40, 60), (220, 200, 120), (255, 0, 255)


def candidate(factor: int = 2):
    """An 8x8 render of a 4x4 sprite at factor 2, with one-off colour noise on half the pixels."""
    cells = [KEY, LIGHT, LIGHT, KEY, LIGHT, DARK, DARK, LIGHT, LIGHT, DARK, DARK, LIGHT, KEY, LIGHT, LIGHT, KEY]
    w = h = 4 * factor
    px = []
    for y in range(h):
        for x in range(w):
            c = cells[(y // factor) * 4 + x // factor]
            px.append((min(c[0] + 3, 255), c[1], c[2], 255) if (x + y) % 2 else c + (255,))
    return w, h, px


class PixelPost(unittest.TestCase):
    def test_selftest(self):
        with unittest.mock.patch("builtins.print"):
            self.assertEqual(pp.selftest(), 0)

    def test_png_round_trip(self):
        w, h, px = candidate()
        self.assertEqual(pp.read_png(pp.write_png(w, h, px)), (w, h, px))

    def test_process_downscales_snaps_and_keys_out(self):
        w, h, px = candidate()
        cw, ch, out, screen = pp.process(w, h, px, pp.parse_spec(SPEC), 2)
        self.assertEqual((cw, ch), (4, 4))
        self.assertTrue(set(p[:3] for p in out if p[3] == 255) <= {DARK, LIGHT})
        self.assertEqual(screen["keyed_out_pixels"], 4)
        self.assertTrue(screen["survives"], screen)

    def test_wrong_factor_fails_the_size_screen(self):
        w, h, px = candidate()
        _, _, _, screen = pp.process(w, h, px, pp.parse_spec(SPEC), 4)
        self.assertIn("size", screen["failed_on"])

    def test_cli_writes_one_png_and_one_json_record(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            w, h, px = candidate()
            (d / "cand.png").write_bytes(pp.write_png(w, h, px))
            (d / "spec.txt").write_text(SPEC, encoding="utf-8")
            r = subprocess.run([sys.executable, str(HERE / "pixel_post.py"), str(d / "cand.png"), "--spec",
                                str(d / "spec.txt"), "--factor", "2", "--out", str(d / "out.png")],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            rec = json.loads(r.stdout)
            self.assertTrue((d / "out.png").is_file())
            self.assertEqual(pp.read_png((d / "out.png").read_bytes())[:2], (4, 4))
            self.assertIsInstance(rec, dict)

    def test_sprite_touching_a_corner_is_kept_and_reported(self):
        # an 8x8 picture on a flat ground; the 4x4 sprite covers the bottom-right corner
        grey = (200, 200, 200, 255)
        px = [DARK + (255,) if x >= 4 and y >= 4 else grey for y in range(8) for x in range(8)]
        _, _, _, screen = pp.process(8, 8, px, pp.parse_spec(SPEC), 2)
        self.assertEqual(screen["opaque_pixels"], 4, screen)
        out, changed, skipped = pp.flatten(8, 8, px, KEY)
        self.assertEqual(sum(p[:3] == DARK for p in out), 16)
        self.assertEqual((changed, skipped), (48, ["bottom-right"]))
        self.assertEqual(screen["corners_not_background"], ["bottom-right"])
        self.assertIn("corners", screen["failed_on"])
        self.assertFalse(screen["survives"])

    def test_sprite_over_two_corners_of_a_key_ground_is_kept_and_reported(self):
        # one sprite colour over both top corners ties with the two key corners below
        px = [(LIGHT if y < 5 else DARK) + (255,) if y < 8 else KEY + (255,) for y in range(16) for x in range(16)]
        _, _, _, screen = pp.process(16, 16, px, pp.parse_spec(SPEC), 2)
        self.assertEqual(screen["opaque_pixels"], 32, screen)
        self.assertEqual(screen["corners_not_background"], ["top-left", "top-right"])
        self.assertIn("corners", screen["failed_on"])

    def test_sprite_over_three_corners_of_a_near_key_ground_is_kept(self):
        near = (250, 4, 251, 255)
        px = [near if x >= 4 and y >= 4 else DARK + (255,) for y in range(8) for x in range(8)]
        out, changed, skipped = pp.flatten(8, 8, px, KEY)
        self.assertEqual((changed, skipped), (16, ["top-left", "top-right", "bottom-left"]))
        self.assertEqual(sum(p[:3] == DARK for p in out), 48)

    def test_ground_drifting_past_the_tolerance_fails_and_names_the_flag(self):
        px = [(200 + (12 if x >= 4 else 0), 200, 200, 255) if not (2 <= x < 6 and 2 <= y < 6) else DARK + (255,)
              for y in range(8) for x in range(8)]
        _, _, _, screen = pp.process(8, 8, px, pp.parse_spec(SPEC), 2)
        self.assertEqual(screen["failed_on"], ["corners"])
        self.assertIn("--flatten-tol", screen["corners_note"])
        _, _, _, wider = pp.process(8, 8, px, pp.parse_spec(SPEC), 2, 12)
        self.assertTrue(wider["survives"], wider)
        self.assertIsNone(wider["corners_note"])

    def test_drifting_ground_in_every_corner_is_all_background(self):
        px = [(200 + x // 4, 200 - y // 4, 200, 255) if not (2 <= x < 6 and 2 <= y < 6) else DARK + (255,)
              for y in range(8) for x in range(8)]
        _, changed, skipped = pp.flatten(8, 8, px, KEY)
        self.assertEqual((changed, skipped), (48, []))

    def test_cli_refuses_a_palette_with_no_source(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self._inputs(d)
            for line in ("", "palette_source:\n", "palette_source:   # not recorded\n"):
                (d / "spec.txt").write_text(SPEC.replace("palette_source: art bible, section 2\n", line), encoding="utf-8")
                r = self._cli(d, d / "out.png")
                self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                self.assertIn("palette_source", json.loads(r.stdout)["error"])
                self.assertFalse((d / "out.png").exists())

    def test_cli_refuses_a_spec_that_leaves_nothing_to_check(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self._inputs(d)
            for line in ("native: 4x4 px\n", "terrains: {grass: 45}\n"):
                (d / "spec.txt").write_text(SPEC.replace(line, ""), encoding="utf-8")
                r = self._cli(d, d / "out.png")
                self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                self.assertIn("native", json.loads(r.stdout)["error"])
                self.assertFalse((d / "out.png").exists())

    def test_a_dominant_value_off_its_target_fails(self):
        w, h, px = candidate()
        for target, fails in ((78, []), (30, ["dominant"])):
            spec = pp.parse_spec(SPEC.replace("count: 2\n", f"count: 2\ndominant: {target}  # target\n"))
            _, _, _, screen = pp.process(w, h, px, spec, 2)
            self.assertEqual(screen["failed_on"], fails, screen)

    def test_a_factor_that_does_not_divide_the_image_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self._inputs(d)
            for n in ("3", "16"):
                r = self._cli(d, d / "out.png", "--factor", n)
                self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                self.assertIn("does not divide", json.loads(r.stdout)["error"])
                self.assertFalse((d / "out.png").exists())

    def test_cli_refuses_a_hard_link_to_an_input(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self._inputs(d)
            before = (d / "cand.png").read_bytes()
            try:
                os.link(d / "cand.png", d / "link.png")
            except OSError as e:
                self.skipTest(f"no hard links here: {e}")
            self.assertEqual(self._cli(d, d / "link.png", "--force").returncode, 2)
            self.assertEqual((d / "cand.png").read_bytes(), before)

    def _cli(self, d, out, *extra):
        return subprocess.run([sys.executable, str(HERE / "pixel_post.py"), str(d / "cand.png"), "--spec",
                               str(d / "spec.txt"), "--factor", "2", "--out", str(out), *extra],
                              capture_output=True, text=True)

    def _inputs(self, d):
        w, h, px = candidate()
        (d / "cand.png").write_bytes(pp.write_png(w, h, px))
        (d / "spec.txt").write_text(SPEC, encoding="utf-8")

    def test_a_bad_input_ends_in_one_line_and_no_traceback(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self._inputs(d)
            good = (d / "cand.png").read_bytes()
            for name, body in (("empty", b""), ("text", b"hello"), ("cut short", good[:40]), ("signature only", good[:8]),
                               ("damaged data", good[:60] + b"xxxx" + good[64:]), ("missing", None)):
                with self.subTest(name):
                    (d / "cand.png").unlink(missing_ok=True)
                    if body is not None:
                        (d / "cand.png").write_bytes(body)
                    r = self._cli(d, d / "out.png")
                    self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
                    self.assertNotIn("Traceback", r.stderr)
                    self.assertIn("cand.png", json.loads(r.stdout)["error"])
                    self.assertFalse((d / "out.png").exists())
            (d / "spec.txt").unlink()
            r = self._cli(d, d / "out.png")
            self.assertEqual((r.returncode, "Traceback" in r.stderr), (1, False), r.stderr)
            self.assertIn("spec.txt", json.loads(r.stdout)["error"])

    def test_a_factor_below_one_is_a_usage_error(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self._inputs(d)
            for n in ("0", "-2"):
                r = self._cli(d, d / "out.png", "--factor", n)
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertIn("--factor must be 1 or more", r.stderr)

    def test_factor_one_takes_the_output_of_a_grid_detector(self):
        w, h, px = candidate(1)
        cw, ch, _, screen = pp.process(w, h, px, pp.parse_spec(SPEC), 1)
        self.assertEqual((cw, ch, screen["survives"]), (4, 4, True), screen)

    def test_help_shows_an_example_and_warns_about_a_fixed_factor(self):
        r = subprocess.run([sys.executable, str(HERE / "pixel_post.py"), "--help"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        self.assertIn("pixel_post.py candidate.png --spec spec.txt --factor 1 --out sprite.png", r.stdout)
        self.assertIn("even grid", r.stdout)

    def test_cli_refuses_to_write_over_an_input_even_with_force(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self._inputs(d)
            before = (d / "cand.png").read_bytes()
            for extra in ((), ("--force",)):
                r = self._cli(d, d / "cand.png", *extra)
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertEqual((d / "cand.png").read_bytes(), before)
            self.assertEqual(self._cli(d, d / "spec.txt", "--force").returncode, 2)

    def test_cli_refuses_an_existing_out_unless_forced(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self._inputs(d)
            (d / "out.png").write_bytes(b"keep")
            r = self._cli(d, d / "out.png")
            self.assertEqual(r.returncode, 2, r.stderr)
            self.assertEqual((d / "out.png").read_bytes(), b"keep")
            r = self._cli(d, d / "out.png", "--force")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(pp.read_png((d / "out.png").read_bytes())[:2], (4, 4))


if __name__ == "__main__":
    unittest.main()
