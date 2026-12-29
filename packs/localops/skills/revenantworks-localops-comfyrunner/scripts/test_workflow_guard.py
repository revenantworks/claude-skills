"""Tests for workflow_guard.py (stdlib unittest; run from this folder or by discover).

The guard's own --selftest covers classification, budgets, rewrites and the recipe
check; these tests run it and add the crash-size config: the crash
reference is read from gpu-config.json "comfy" -> "crash_size", and the built-in
figure is a labelled proposal, never an owner value.
"""
import copy
import hashlib
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import workflow_guard as wg  # noqa: E402


def wan(w, h, n, decode="VAEDecodeTiled"):
    return {
        "1": {"class_type": "Wan22ImageToVideoLatent", "inputs": {"width": w, "height": h, "length": n,
                                                                    "batch_size": 1, "vae": ["2", 0]}},
        "2": {"class_type": "VAELoader", "inputs": {"vae_name": "v.safetensors"}},
        "3": {"class_type": "KSampler", "inputs": {"latent_image": ["1", 0], "steps": 20}},
        "4": {"class_type": decode, "inputs": {"samples": ["3", 0], "vae": ["2", 0]}},
        "8": {"class_type": "CreateVideo", "inputs": {"images": ["4", 0], "fps": 24}},
        "9": {"class_type": "SaveVideo", "inputs": {"video": ["8", 0], "filename_prefix": "wan"}},
    }


OWNER = {"comfy": {"image_pixels_max": 1048576, "video_pixel_frames_max": 50_000_000,
                   "audio_seconds_max": 120, "max_run_minutes": 30}}


class SelftestTest(unittest.TestCase):
    def test_selftest_passes(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(wg.selftest(), 0)
        self.assertIn("selftest: ok", buf.getvalue())


class PlainMistakes(unittest.TestCase):
    def test_a_file_that_cannot_be_read_is_a_refusal_not_a_traceback(self):
        with tempfile.TemporaryDirectory() as td:
            good, bad = Path(td) / "good.json", Path(td) / "bad.json"
            good.write_text(json.dumps(wan(832, 480, 33)), encoding="utf-8")
            bad.write_text("x", encoding="utf-8")
            for args in ([bad], [Path(td) / "gone.json"], [good, "--object-info", Path(td) / "gone.json"]):
                buf = io.StringIO()
                with mock.patch.object(sys, "argv", ["workflow_guard.py", *map(str, args)]), redirect_stdout(buf):
                    self.assertEqual(wg.main(), 2)
                out = json.loads(buf.getvalue())
                self.assertEqual((out["verdict"], len(out["reasons"])), ("refuse", 1))


class CrashSizeTest(unittest.TestCase):
    def test_default_crash_size_is_a_labelled_proposal(self):
        lim = wg.limits_from({})
        self.assertEqual(lim["crash_size"]["value"], 1024 * 1024 * 121)
        self.assertTrue(lim["crash_size"]["source"].startswith("PROPOSED"))
        self.assertIn("reported case", lim["crash_size"]["source"])

    def test_owner_crash_size_object_is_read(self):
        cfg = copy.deepcopy(OWNER)
        cfg["comfy"]["crash_size"] = {"width": 832, "height": 480, "frames": 81}
        lim = wg.limits_from(cfg)
        self.assertEqual(lim["crash_size"]["value"], 832 * 480 * 81)
        self.assertTrue(lim["crash_size"]["source"].startswith("owner"))

    def test_owner_crash_size_integer_is_read(self):
        cfg = copy.deepcopy(OWNER)
        cfg["comfy"]["crash_size"] = 40_000_000
        self.assertEqual(wg.limits_from(cfg)["crash_size"]["value"], 40_000_000)

    def test_bad_crash_size_falls_back_to_the_proposal(self):
        for bad in (0, -5, True, "big", {"width": 832}, {"width": 0, "height": 480, "frames": 81}):
            cfg = copy.deepcopy(OWNER)
            cfg["comfy"]["crash_size"] = bad
            lim = wg.limits_from(cfg)
            self.assertTrue(lim["crash_size"]["source"].startswith("PROPOSED"), bad)

    def test_crash_ratio_uses_the_configured_size(self):
        cfg = copy.deepcopy(OWNER)
        cfg["comfy"]["crash_size"] = {"width": 832, "height": 480, "frames": 81}
        res = wg.judge(wan(832, 480, 81), "unattended", cfg)
        self.assertEqual(res["jobs"][0]["crash_ratio"], 1.0)
        self.assertEqual(res["verdict"], "refuse")
        self.assertTrue(any("crash size" in r for r in res["reasons"]))

    def test_proposed_video_budget_is_half_the_configured_crash(self):
        cfg = {"comfy": {"crash_size": 40_000_000}}
        lim = wg.limits_from(cfg)
        self.assertEqual(lim["video_pixel_frames_max"]["value"], 20_000_000)
        self.assertTrue(lim["video_pixel_frames_max"]["source"].startswith("PROPOSED"))

    def test_owner_set_crash_size_does_not_change_a_small_go(self):
        cfg = copy.deepcopy(OWNER)
        cfg["comfy"]["crash_size"] = 200_000_000
        self.assertEqual(wg.judge(wan(832, 480, 33), "unattended", cfg)["verdict"], "go")

    def test_unset_crash_size_does_not_gate_an_owner_budget(self):
        # The crash size is a reference, not a budget: leaving it unset never refuses on its own.
        self.assertEqual(wg.judge(wan(832, 480, 33), "unattended", OWNER)["verdict"], "go")


def guard(wf, *argv, config=OWNER):
    """The verdict the command line prints for one graph."""
    with tempfile.TemporaryDirectory() as td:
        f, c = Path(td) / "wf.json", Path(td) / "gpu-config.json"
        f.write_text(json.dumps(wf), encoding="utf-8")
        c.write_text(json.dumps(config), encoding="utf-8")
        files = {}
        for i, a in enumerate(argv):
            if isinstance(a, dict):
                files[i] = Path(td) / f"arg{i}.json"
                files[i].write_text(json.dumps(a), encoding="utf-8")
        args = [str(files.get(i, a)) for i, a in enumerate(argv)]
        buf = io.StringIO()
        with mock.patch.object(sys, "argv", ["workflow_guard.py", str(f), "--config", str(c), *args]), redirect_stdout(buf):
            wg.main()
        res = json.loads(buf.getvalue())
        res["_sha"] = hashlib.sha256(f.read_bytes()).hexdigest()
        return res


class VerdictNamesItsWorkflow(unittest.TestCase):
    def test_the_json_carries_the_files_hash(self):
        res = guard(wan(832, 480, 33))
        self.assertEqual(res["workflow_sha256"], res["_sha"])


def two_stage(latent="EmptyHunyuanLatentVideo", clip="wan", steps=20, split=10, last=10000):
    wf = wan(832, 480, 81)
    wf["1"] = {"class_type": latent, "inputs": {"width": 832, "height": 480, "length": 81, "batch_size": 1}}
    wf["3"] = {"class_type": "KSamplerAdvanced", "inputs": {"latent_image": ["1", 0], "steps": steps,
                                                            "start_at_step": 0, "end_at_step": split}}
    wf["10"] = {"class_type": "KSamplerAdvanced", "inputs": {"latent_image": ["3", 0], "steps": steps,
                                                             "start_at_step": split, "end_at_step": last}}
    wf["4"]["inputs"]["samples"] = ["10", 0]
    wf["11"] = {"class_type": "CLIPLoader", "inputs": {"clip_name": "c.safetensors", "type": clip}}
    return wf


def info_for(wf):
    return {n["class_type"]: {"input": {"required": {}}} for n in wf.values()}


class SharedHunyuanLatent(unittest.TestCase):
    def check(self, latent, clip):
        wf = two_stage(latent, clip)
        return wg.recipe_check(wf, info_for(wf))

    def test_wan_and_hunyuan_both_pass_on_the_shared_latent_with_a_note(self):
        for clip in ("wan", "hunyuan_video"):
            rc = self.check("EmptyHunyuanLatentVideo", clip)
            self.assertEqual(rc["verdict"], "go", rc)
        self.assertTrue(any("shared" in n for n in self.check("EmptyHunyuanLatentVideo", "wan")["notes"]))

    def test_a_wrong_type_still_refuses(self):
        for latent, clip in (("EmptyHunyuanLatentVideo", "stable_diffusion"), ("EmptyHunyuanLatentVideo", "ltxv"),
                             ("HunyuanImageToVideo", "wan"), ("Wan22ImageToVideoLatent", "hunyuan_video"),
                             ("EmptyHunyuanVideo15Latent", "wan")):
            self.assertEqual(self.check(latent, clip)["verdict"], "refuse", (latent, clip))

    def test_hunyuan_image_and_video_15_are_not_read_as_hunyuan_video(self):
        self.assertEqual(self.check("EmptyHunyuanImageLatent", "hunyuan_image")["verdict"], "go")
        self.assertEqual(self.check("EmptyHunyuanVideo15Latent", "hunyuan_video_15")["verdict"], "go")


class TwoStageTest(unittest.TestCase):
    def split(self, wf):
        out, _ = wg.test_variant(wf)
        return [(out[n]["inputs"]["start_at_step"], out[n]["inputs"]["end_at_step"]) for n in ("3", "10")]

    def test_the_split_scales_with_the_steps(self):
        self.assertEqual(self.split(two_stage(last=20)), [(0, 4), (4, 20)])
        self.assertEqual(self.split(two_stage()), [(0, 4), (4, 10000)])
        self.assertTrue(any("start_at_step 10 -> 4" in c for c in wg.test_variant(two_stage())[1]))

    def test_each_stage_keeps_a_step(self):
        self.assertEqual(self.split(two_stage(split=1)), [(0, 1), (1, 10000)])
        self.assertEqual(self.split(two_stage(split=19)), [(0, 7), (7, 10000)])

    def test_a_split_wired_from_a_number_node_scales_too(self):
        wf = two_stage()
        wf["12"] = {"class_type": "PrimitiveInt", "inputs": {"value": 10}}
        wf["3"]["inputs"]["end_at_step"] = wf["10"]["inputs"]["start_at_step"] = ["12", 0]
        self.assertEqual(self.split(wf), [(0, 4), (4, 10000)])

    def test_short_runs_keep_their_split(self):
        out, _ = wg.test_variant(two_stage(steps=8, split=4))
        self.assertEqual(out["10"]["inputs"]["start_at_step"], 4)


class ProjectionGate(unittest.TestCase):
    def verdict(self, seconds, *extra):
        test, _ = wg.test_variant(wan(832, 480, 81))
        return guard(wan(832, 480, 81), "--baseline", test, "--baseline-seconds", seconds, *extra)

    def test_a_projection_over_the_limit_moves_the_verdict(self):
        for seconds, want in ((10, "go"), (200, "ask"), (2000, "reduce")):
            res = self.verdict(seconds)
            self.assertEqual((res["projection"]["gate"], res["verdict"]), (want, want))
        self.assertTrue(any("max_run_minutes 30" in r for r in res["reasons"]))


def ace(seconds=None):
    wf = {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "ace"}},
        "2": {"class_type": "LoadAudio", "inputs": {"audio": "a.wav"}},
        "3": {"class_type": "VAEEncodeAudio", "inputs": {"audio": ["2", 0], "vae": ["1", 2]}},
        "4": {"class_type": "TextEncodeAceStepAudio", "inputs": {"clip": ["1", 1], "tags": "slow waltz, cello",
                                                                 "lyrics": "la " * 90}},
        "5": {"class_type": "KSampler", "inputs": {"latent_image": ["3", 0], "positive": ["4", 0], "steps": 50}},
        "6": {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["5", 0], "vae": ["1", 2]}},
        "7": {"class_type": "SaveAudio", "inputs": {"audio": ["6", 0], "filename_prefix": "m"}},
    }
    if seconds:
        wf["3"] = {"class_type": "EmptyAceStepLatentAudio", "inputs": {"seconds": seconds, "batch_size": 1}}
    return wf


class MusicJobs(unittest.TestCase):
    def test_tags_and_lyrics_are_read_back(self):
        self.assertIn("slow waltz, cello", wg.positive_texts(ace())[0])
        self.assertFalse(any("CLIP tokens" in n for n in wg.judge(ace(30), "interactive", OWNER)["notes"]))

    def test_a_given_length_is_scored_against_the_budget(self):
        self.assertEqual(guard(ace())["verdict"], "unmeasured")
        res = guard(ace(), "--mode", "unattended", "--audio-seconds", 110)
        self.assertEqual(res["verdict"], "go", res["reasons"])
        self.assertIn("--audio-seconds", res["jobs"][0]["seconds_source"])
        self.assertEqual(guard(ace(), "--audio-seconds", 300)["verdict"], "reduce")

    def test_it_never_replaces_a_length_the_graph_states(self):
        self.assertEqual(guard(ace(300), "--audio-seconds", 10)["verdict"], "reduce")

    def test_a_length_that_is_no_length_is_an_error(self):
        for bad in ("nan", "inf", "0", "-5"):
            with self.assertRaises(SystemExit), mock.patch.object(sys, "stderr", io.StringIO()):
                guard(ace(), f"--audio-seconds={bad}")


class TilingThatDoesNotTile(unittest.TestCase):
    def tiled(self, w, h, n, tile, temporal):
        wf = wan(w, h, n)
        wf["4"]["inputs"].update(tile_size=tile, temporal_size=temporal)
        return wf

    def test_one_tile_over_the_whole_video_is_an_untiled_decode(self):
        res = wg.judge(self.tiled(832, 480, 81, 4096, 4096), "interactive", OWNER)
        self.assertEqual(res["verdict"], "refuse")
        fx, changed = wg.fixed(self.tiled(832, 480, 81, 4096, 4096))
        self.assertEqual((changed, wg.judge(fx, "interactive", OWNER)["verdict"]), (["4"], "go"))

    def test_real_tiles_still_go(self):
        for tile, temporal in ((256, 32), (512, 64), (4096, 64), (512, 4096)):
            self.assertEqual(wg.judge(self.tiled(832, 480, 81, tile, temporal), "interactive", OWNER)["verdict"], "go")

    def test_a_video_that_fits_one_safe_tile_goes(self):
        for w, h, n in ((256, 256, 29), (256, 256, 32), (128, 256, 17)):
            for tile, temporal in ((256, 32), (512, 64)):
                res = wg.judge(self.tiled(w, h, n, tile, temporal), "interactive", OWNER)
                self.assertEqual(res["verdict"], "go", (w, h, n, tile))
        for w, h, n in ((272, 256, 29), (256, 272, 29), (256, 256, 33)):  # just over, on each side
            res = wg.judge(self.tiled(w, h, n, 512, 64), "interactive", OWNER)
            self.assertEqual(res["verdict"], "refuse", (w, h, n))
        self.assertEqual(wg.judge(wan(256, 256, 29, "VAEDecode"), "interactive", OWNER)["verdict"], "refuse")

    def test_the_fixed_file_passes_the_guard_that_asked_for_it(self):
        for w, h, n in ((128, 128, 9), (256, 256, 29), (256, 256, 33), (272, 256, 29), (832, 480, 81)):
            for wf in (wan(w, h, n, "VAEDecode"), self.tiled(w, h, n, 4096, 4096)):
                self.assertEqual(wg.judge(wg.fixed(wf)[0], "unattended", OWNER)["verdict"], "go", (w, h, n))

    def test_the_test_variant_stays_tiled_when_it_shrinks_under_the_tile(self):
        out, _ = wg.test_variant(self.tiled(1280, 704, 49, 1024, 40))
        self.assertEqual(wg.judge(out, "unattended", OWNER)["verdict"], "go")

    def test_ltxv_frames_are_8n_plus_1(self):
        for cls, frames, noted in (("EmptyLTXVLatentVideo", 33, False), ("EmptyLTXVLatentVideo", 37, True),
                                   ("Wan22ImageToVideoLatent", 37, False), ("Wan22ImageToVideoLatent", 36, True)):
            wf = wan(832, 480, frames)
            wf["1"]["class_type"] = cls
            notes = wg.judge(wf, "interactive", OWNER)["notes"]
            self.assertEqual(any("n+1" in n for n in notes), noted, (cls, frames))

    def test_a_decoder_known_to_ignore_tiling_asks(self):
        wf = self.tiled(832, 480, 33, 256, 32)
        wf["2"]["inputs"]["vae_name"] = "minimax_h3_video_vae.safetensors"
        self.assertEqual(wg.judge(wf, "interactive", OWNER)["verdict"], "ask")
        self.assertEqual(wg.judge(wf, "unattended", OWNER)["verdict"], "refuse")
        wf["2"]["inputs"]["vae_name"] = "minimax_remover_vae.safetensors"
        self.assertEqual(wg.judge(wf, "unattended", OWNER)["verdict"], "go")


if __name__ == "__main__":
    unittest.main()
