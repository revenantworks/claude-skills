"""Tests for clip.py.

Run: python -m unittest discover -s scripts -p "test_*.py"   (from the skill folder)

No FFmpeg and no GPU are needed: FFmpeg and FFprobe are fake Python scripts written to a temp folder at
runtime and steered by environment variables (FAKE_PIX, FAKE_DUR, FAKE_OUT_DUR, FAKE_OUT_LUFS). RealRender
runs small made-up recordings through a real FFmpeg, and only where one is on PATH. The localops state dir (the GPU lease) is a temp folder set
through LOCALAPPDATA and XDG_STATE_HOME, so the user's real lease is never touched.
"""
import argparse
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import clip  # noqa: E402

FAKE_FFMPEG = r'''
import json, os, sys
args = sys.argv[1:]
if os.environ.get("FAKE_FFMPEG_FAIL") == "1":
    sys.exit(1)
joined = " ".join(args)
if "print_format=json" in joined:
    done = args[args.index("-i") + 1].endswith(".mp4")
    got = os.environ.get("FAKE_OUT_LUFS", "-14.20") if done else "-23.10"
    sys.stderr.write('[Parsed_loudnorm_0]\n{\n "input_i" : "' + got + '",\n "input_tp" : "-4.20",\n'
                     ' "input_lra" : "6.30",\n "input_thresh" : "-33.40",\n "target_offset" : "0.10"\n}\n')
    sys.exit(0)
out = args[-1]
if "%03d" in out:
    out = out.replace("%03d", "001")
if out != "-":  # standard output, as for the real program: no file of that name
    with open(out, "wb") as f:
        f.write(("fake render " + joined).encode("utf-8"))
log = os.environ.get("FAKE_FFMPEG_LOG")
if log:
    with open(log, "a", encoding="utf-8") as f:
        f.write(json.dumps(args) + "\n")
'''

FAKE_FFPROBE = r'''
import json, os, sys
print(json.dumps({
    "streams": [
        {"codec_type": "video", "codec_name": os.environ.get("FAKE_VCODEC", "h264"),
         "pix_fmt": os.environ.get("FAKE_PIX", "yuv420p"), "avg_frame_rate": "30/1",
         "width": 1920, "height": 1080},
        {"codec_type": "audio", "codec_name": os.environ.get("FAKE_ACODEC", "aac")}],
    "format": {"duration": (os.environ.get("FAKE_OUT_DUR") if sys.argv[-1].endswith(".mp4") else None)
               or os.environ.get("FAKE_DUR", "10.0")}}))
'''


# Lease files that are there but name no holder: damaged, so never a free card.
NO_HOLDER = ("{}", "[]", "null", '{"purpose": "render", "expires": "2099-01-01T00:00:00Z"}', "")


class StateDirCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self._env = {k: os.environ.get(k) for k in ("LOCALAPPDATA", "XDG_STATE_HOME", "FAKE_OUT_LUFS")}
        os.environ["LOCALAPPDATA"] = str(self.root / "state")
        os.environ["XDG_STATE_HOME"] = str(self.root / "state")
        (self.root / "state" / "localops").mkdir(parents=True)

    def tearDown(self):
        for k, v in self._env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.tmp.cleanup()

    def lease_path(self):
        return self.root / "state" / "localops" / "gpu-lease.json"


class ChapterTests(unittest.TestCase):
    def test_rules_applied(self):
        marks = [{"t": 5, "label": "early"}, {"t": 300, "label": "boss"}, {"t": 304, "label": "dup"},
                 {"t": 900, "label": "end fight"}]
        r = clip.chapters(marks, 1200)
        self.assertEqual(r["verdict"], "PASS")
        self.assertTrue(r["lines"][0].startswith("00:00 "))
        times = [c["t"] for c in r["chapters"]]
        self.assertGreaterEqual(len(times), 3)
        for a, b in zip(times, times[1:] + [1200]):
            self.assertGreaterEqual(b - a, 10)

    def test_too_few_fails(self):
        r = clip.chapters([{"t": 400, "label": "only"}], 1200)
        self.assertEqual(r["verdict"], "FAIL")
        self.assertIn("fewer than 3", r["reason"])

    def test_marks_past_end_dropped(self):
        r = clip.chapters([{"t": 100, "label": "a"}, {"t": 200, "label": "b"}, {"t": 5000, "label": "x"}], 600)
        self.assertNotIn("x", " ".join(r["lines"]))

    def test_hours_format(self):
        r = clip.chapters([{"t": 1800, "label": "a"}, {"t": 3700, "label": "b"}], 4000)
        self.assertIn("1:01:40 b", r["lines"])


class MomentTests(unittest.TestCase):
    def test_mark_plus_peak_outranks_lone_keyword(self):
        marks = [{"t": 600, "label": "clutch"}]
        peaks = [{"t": 605, "lufs": -8.0}]
        segments = [{"start": 1500, "end": 1504, "text": "that was insane"}]
        out = clip.rank_moments(marks, segments, ["insane"], peaks, clip_len=40, max_len=60)
        self.assertEqual(len(out), 2)
        self.assertLess(abs(out[0]["center"] - 600), 10)
        for m in out:
            self.assertLessEqual(m["end"] - m["start"], 60)
            self.assertTrue(m["reasons"])

    def test_cooldown_merges_neighbours(self):
        marks = [{"t": 100, "label": "a"}, {"t": 110, "label": "b"}]
        out = clip.rank_moments(marks, [], [], [], clip_len=30, max_len=60)
        self.assertEqual(len(out), 1)

    def test_a_chain_of_signals_is_not_one_moment(self):
        segments = [{"start": t, "end": t + 2, "text": "insane"} for t in range(0, 3600, 40)]
        out = clip.rank_moments([], segments, ["insane"], [], clip_len=45, max_len=60)
        self.assertEqual(len(out), 5)
        self.assertTrue(all(len(m["reasons"]) == 2 for m in out), out)

    def test_no_window_runs_past_the_recording(self):
        for t, total, want in ((18, 20, (0, 20)), (95, 100, (55, 100))):
            m = clip.rank_moments([{"t": t, "label": "x"}], [], [], [], total=total)[0]
            self.assertEqual((m["start"], m["end"]), want)


class MarkTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_append_mark_and_read_back(self):
        side = self.root / "marks.jsonl"
        clip.append_mark(side, 61500, "good play")
        clip.append_mark(side, 125000, "funny")
        marks = clip.read_marks(side)
        self.assertEqual([m["t"] for m in marks], [61.5, 125.0])
        self.assertEqual(marks[0]["label"], "good play")

    def test_a_list_from_obsrunner_still_reads(self):
        side = self.root / "obsrunner-marks.jsonl"  # the name older recordings have beside them
        side.write_text('{"utc": "2026-10-21T17:40:00Z", "record_ms": 61500, "label": "old", "replay": false}\n',
                        encoding="utf-8")
        self.assertEqual(clip.read_marks(side), [{"t": 61.5, "label": "old"}])


SRT = ("1\n00:00:01,000 --> 00:00:03,000\nbefore\n\n2\n00:00:09,000 --> 00:00:12,000\nacross the start\n\n"
       "3\n00:00:14,500 --> 00:00:16,000\ninside\n\n4\n00:01:00,000 --> 00:01:02,000\nafter\n")


class ArgTests(unittest.TestCase):
    MEASURED = {"input_i": "-23", "input_tp": "-4", "input_lra": "6", "input_thresh": "-33", "target_offset": "0"}

    def args(self, **opts):
        return clip.build_args(Path("in.mkv"), Path("out.mp4"), {"encoder": "libx264", **opts})

    def test_every_change_goes_into_one_encode_captions_after_the_scale(self):
        a = self.args(start="10", end="20", crop="608:1080:656:0", srt="c.srt", lufs=-14, measured=self.MEASURED)
        self.assertEqual(a[a.index("-vf") + 1], "crop=608:1080:656:0,scale=1080:1920,setsar=1,subtitles='c.srt'")
        self.assertIn("measured_I=-23", a[a.index("-af") + 1])
        self.assertLess(a.index("-to"), a.index("-i"))
        self.assertEqual((a.count("-vf"), a.count("-i"), a[-1]), (1, 1, "out.mp4"))
        self.assertIn("yuv420p", a)

    def test_the_picture_is_copied_only_when_the_sound_alone_changes(self):
        a = self.args(lufs=-14, measured=self.MEASURED)
        self.assertEqual(a[a.index("-c:v") + 1], "copy")
        for more in ({"start": "4"}, {"crop": "608:1080:656:0"}, {"srt": "c.srt"}):
            a = self.args(lufs=-14, measured=self.MEASURED, **more)  # a copied picture cannot start between keyframes
            self.assertEqual(a[a.index("-c:v") + 1], "libx264", more)

    def test_captions_escape_windows_path_and_refuse_an_apostrophe(self):
        a = self.args(srt="C" + r":\clips\a b.srt")
        self.assertIn(r"subtitles='C\:/clips/a b.srt'", a[a.index("-vf") + 1])
        with self.assertRaises(ValueError):  # FFmpeg honours no escape inside a quoted filter value
            self.args(srt="C" + r":\clips\it's.srt")

    def test_captions_move_with_the_cut(self):
        got = clip.move_cues(SRT, 10, 20)
        self.assertEqual(got, [(0, 2.0, "across the start"), (4.5, 6.0, "inside")])
        self.assertEqual(len(clip.move_cues(SRT, 0, None)), 4)
        self.assertEqual(clip.move_cues("\ufeff" + SRT.replace("\n", "\r\n"), 10, 20), got)

    def test_staged_captions_get_a_plain_name_and_say_where_the_first_one_is(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "it's here.srt"
            src.write_text(SRT, encoding="utf-8")
            staged, tmp, at = clip.stage_srt(str(src), 10, 20)
            try:
                self.assertNotIn("'", staged)
                self.assertEqual(at, 1.0)
                self.assertIn("00:00:04,500 --> 00:00:06,000\ninside", Path(staged).read_text(encoding="utf-8"))
                self.assertIn("across", src.read_text(encoding="utf-8"))  # the user's file is only read
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
            with self.assertRaisesRegex(ValueError, "no caption falls inside"):
                clip.stage_srt(str(src), 30, 40)
        with self.assertRaisesRegex(ValueError, "not found"):
            clip.stage_srt("nowhere/it's.srt")

    def test_parse_time_accepts_clock_and_seconds(self):
        self.assertEqual([clip.parse_time(x) for x in ("01:02:03.5", "02:03", "42")], [3723.5, 123.0, 42.0])

    def test_sound_is_written_in_two_channels(self):
        # A nearly silent one-channel track can hang FFmpeg's AAC encoder at 192k.
        for opts in ({"start": "1"}, {"lufs": -14, "measured": self.MEASURED}):
            a = self.args(**opts)
            self.assertEqual(a[a.index("-ac") + 1], "2")

    def test_hevc_gets_the_tag_apple_players_want(self):
        a = self.args(start="1", encoder="hevc_amf")
        self.assertEqual(a[a.index("-tag:v") + 1], "hvc1")
        self.assertNotIn("-tag:v", self.args(start="1", encoder="h264_amf"))

    def test_a_crop_box_that_would_stretch_is_refused(self):
        for good in ("608:1080:656:0", "202:360:219:0", "1080:1920:0:0"):
            self.assertEqual(clip.crop_problem(good), "", good)
        self.assertIn("use a width of 562", clip.crop_problem("1000:1000:0:0"))
        for bad in ("606x1080", "0:0:0:0", "iw:ih:0:0"):
            self.assertIn("cannot read the crop box", clip.crop_problem(bad), bad)

    def test_no_console_window_and_no_waiting_for_input(self):
        with mock.patch.object(clip.subprocess, "run") as r:
            clip.run(["x"])
        self.assertEqual(r.call_args.kwargs["creationflags"], 0x08000000 if os.name == "nt" else 0)
        self.assertEqual(r.call_args.kwargs["stdin"], subprocess.DEVNULL)

    def test_pick_times_covers_the_stretch(self):
        self.assertEqual(clip.pick_times([1, 2, 3, 4], 0, 40, 4), [1, 15.0, 25.0, 35.0])
        self.assertEqual(clip.pick_times([], 10, 20, 2), [12.5, 17.5])

    def test_loudness_check_fails_on_a_miss_and_on_no_figure(self):
        self.assertEqual(clip.check_loudness({"input_i": "-14.9"}, -14), (-14.9, []))
        for m in ({"input_i": "-15.2"}, {"input_i": "nan"}, {"input_i": "-inf"}, {"error": "timed out"}, {}):
            self.assertTrue(clip.check_loudness(m, -14)[1], m)


# ---- clip: renders with fake tools ----------------------------------------------------

class RenderTests(StateDirCase):
    def setUp(self):
        super().setUp()
        self.ffmpeg = self.root / "fake_ffmpeg.py"
        self.ffprobe = self.root / "fake_ffprobe.py"
        self.ffmpeg.write_text(FAKE_FFMPEG, encoding="utf-8")
        self.ffprobe.write_text(FAKE_FFPROBE, encoding="utf-8")
        self.inp = self.root / "rec.mkv"
        self.inp.write_bytes(b"fixture recording")
        self._penv = {k: os.environ.get(k) for k in ("FAKE_PIX", "FAKE_DUR", "FAKE_OUT_DUR",
                                                              "FAKE_FFMPEG_LOG")}

    def tearDown(self):
        for k, v in self._penv.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        super().tearDown()

    def run_post(self, *extra):
        cmd = [sys.executable, str(HERE / "clip.py"), "--ffmpeg", str(self.ffmpeg),
               "--ffprobe", str(self.ffprobe)] + list(extra)
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        self.assertEqual(p.stderr.strip(), "", p.stderr)
        self.code = p.returncode
        return json.loads(p.stdout)

    def test_cut_writes_receipt_with_hashes(self):
        out = self.root / "out1"
        r = self.run_post("clip", str(self.inp), "--out", str(out), "--start", "0", "--end", "10",
                          "--encoder", "libx264", "--recorder", "idle")
        self.assertEqual(r["verdict"], "PASS", r)
        rec = [json.loads(l) for l in (out / "receipts.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(rec), 1)
        self.assertEqual(len(rec[0]["input_sha256"]), 64)
        self.assertEqual(len(rec[0]["output_sha256"]), 64)
        self.assertEqual(rec[0]["probe"]["pix_fmt"], "yuv420p")
        self.assertEqual(rec[0]["probe"]["audio"], "aac")
        self.assertFalse(self.lease_path().exists())  # CPU encode takes no lease

    def test_yuv444_output_fails(self):
        os.environ["FAKE_PIX"] = "yuv444p"
        r = self.run_post("clip", str(self.inp), "--out", str(self.root / "out2"), "--start", "0", "--end", "10",
                          "--encoder", "libx264", "--recorder", "idle")
        self.assertEqual(r["verdict"], "FAIL")
        self.assertIn("pix_fmt", " ".join(r["reasons"]))

    def test_a_render_that_is_too_short_fails(self):
        os.environ["FAKE_OUT_DUR"] = "9.5"
        r = self.run_post("clip", str(self.inp), "--out", str(self.root / "out3"), "--start", "0", "--end", "10",
                          "--encoder", "libx264", "--recorder", "idle")
        self.assertEqual(r["verdict"], "FAIL")
        self.assertIn("duration", " ".join(r["reasons"]))

    def test_open_ended_clip_length_counts_the_start(self):
        os.environ["FAKE_OUT_DUR"] = "6.0"
        crop = ("--crop", "608:1080:656:0", "--encoder", "libx264", "--recorder", "idle")
        r = self.run_post("clip", str(self.inp), "--out", str(self.root / "v1"), "--start", "4", *crop)
        self.assertEqual(r["verdict"], "PASS", r)
        r = self.run_post("clip", str(self.inp), "--out", str(self.root / "v2"), "--start", "2", "--end", "8",
                          *crop)
        self.assertEqual(r["verdict"], "PASS", r)
        r = self.run_post("clip", str(self.inp), "--out", str(self.root / "v3"), *crop)
        self.assertEqual(r["verdict"], "FAIL")
        self.assertIn("duration", " ".join(r["reasons"]))

    def render_with(self, out, fake_run, duration="10.0"):
        os.environ["FAKE_DUR"] = duration
        a = argparse.Namespace(recorder="idle", mode="interactive", take_stale=False)
        opts = {"encoder": "libx264", "start": "0", "end": duration}
        with mock.patch.object(clip, "run", fake_run):
            return clip.render(self.inp, self.root / out, opts, str(self.ffmpeg), str(self.ffprobe), a)

    def test_a_hung_ffmpeg_is_a_fail_with_the_next_step(self):
        real, limits = clip.run, []

        def hang(stage):
            def fake(cmd, timeout=None):
                if str(self.ffmpeg) not in cmd:
                    return real(cmd, timeout=180)
                limits.append(timeout)
                if len(limits) == stage:
                    raise subprocess.TimeoutExpired(cmd, timeout)
                return real(cmd, timeout=180)
            return fake
        r = self.render_with("t1", hang(1))
        self.assertEqual((r["verdict"], r["stage"]), ("FAIL", "test render"))
        self.assertIn("encode video and sound apart to find which one hangs", r["reasons"][0])
        self.assertEqual(limits, [120])
        limits.clear()
        r = self.render_with("t2", hang(2), duration="60.0")
        self.assertEqual((r["verdict"], r["stage"]), ("FAIL", "render"))
        self.assertIn("timed out after 1200 s", r["reasons"][0])
        self.assertEqual(limits, [120, 1200])
        limits.clear()
        self.render_with("t3", hang(0))
        self.assertEqual(limits, [120, 600])

    def test_a_hung_measuring_call_ends_and_is_named(self):
        real, limits = clip.run, []

        def hang(cmd, timeout=None):
            if str(self.ffmpeg) not in cmd:
                return real(cmd, timeout=180)
            limits.append(timeout)
            raise subprocess.TimeoutExpired(cmd, timeout)
        a = argparse.Namespace(recorder="idle", mode="interactive", take_stale=False)
        os.environ["FAKE_DUR"] = "60.0"
        with mock.patch.object(clip, "run", hang):
            r = clip.render(self.inp, self.root / "l1", {"encoder": "libx264", "lufs": -14.0},
                            str(self.ffmpeg), str(self.ffprobe), a)
            peaks, gap = clip.loud_peaks(str(self.ffmpeg), str(self.inp), 700)
        self.assertEqual((r["verdict"], limits, peaks), ("REFUSED", [1200, 700], []), r)
        self.assertIn("timed out after 1200 s", r["reasons"][0])
        self.assertIn("timed out after 700 s", gap)
        self.assertEqual((clip.time_limit(None), clip.time_limit(5)), (21600, 600))

    def test_moments_names_a_failed_loudness_scan(self):
        os.environ["FAKE_FFMPEG_FAIL"] = "1"
        self.addCleanup(os.environ.pop, "FAKE_FFMPEG_FAIL", None)
        r = self.run_post("moments", "--peaks-from", str(self.inp))
        self.assertEqual((r["candidates"], r["inputs"]["peaks"], bool(r["peaks_not_whole"])), ([], 0, True), r)
        os.environ["FAKE_FFMPEG_FAIL"] = "0"
        self.assertNotIn("peaks_not_whole", self.run_post("moments", "--peaks-from", str(self.inp)))

    def test_existing_out_folder_refused(self):
        out = self.root / "exists"
        out.mkdir()
        r = self.run_post("clip", str(self.inp), "--out", str(out), "--start", "0", "--end", "10",
                          "--encoder", "libx264", "--recorder", "idle")
        self.assertEqual(r["verdict"], "REFUSED")
        self.assertIn("overwritten", r["reasons"][0])

    def test_gpu_encode_refused_while_a_recorder_runs_or_nobody_said(self):
        r = self.run_post("clip", str(self.inp), "--out", str(self.root / "o4"), "--start", "0", "--end", "10",
                          "--encoder", "h264_amf", "--recorder", "busy")
        self.assertEqual(r["verdict"], "REFUSED")
        self.assertIn("is using this GPU", r["reasons"][0])
        r = self.run_post("clip", str(self.inp), "--out", str(self.root / "o4b"), "--start", "0", "--encoder", "h264_amf")
        self.assertEqual(r["verdict"], "REFUSED")  # nobody said, so it is never taken as free
        self.assertIn("nobody said", r["reasons"][0])

    def test_gpu_encode_refused_when_lease_held(self):
        t = datetime.now(timezone.utc)
        self.lease_path().write_text(json.dumps({"holder": "comfyrunner", "purpose": "render",
                                                 "started": t.isoformat(),
                                                 "expires": (t + timedelta(minutes=30)).isoformat()}),
                                     encoding="utf-8")
        r = self.run_post("clip", str(self.inp), "--out", str(self.root / "o5"), "--start", "0", "--end", "10",
                          "--encoder", "h264_amf", "--recorder", "idle")
        self.assertEqual(r["verdict"], "REFUSED")
        self.assertIn("GPU busy", r["reasons"][0])

    def test_a_lease_file_that_names_no_holder_is_stale(self):
        cut = ("clip", str(self.inp), "--start", "0", "--end", "10", "--encoder", "h264_amf", "--recorder", "idle")
        for i, raw in enumerate(NO_HOLDER):
            self.lease_path().write_text(raw, encoding="utf-8")
            for mode in ("unattended", "interactive"):
                r = self.run_post(*cut, "--out", str(self.root / f"s{i}{mode}"), "--mode", mode)
                self.assertEqual(r["verdict"], "REFUSED", (raw, mode))
                self.assertIn("stale lease", r["reasons"][0], (raw, mode))
            self.assertEqual(self.run_post("release")["status"], "NOT-OURS", raw)
            self.assertEqual(self.lease_path().read_text(encoding="utf-8"), raw)
        r = self.run_post(*cut, "--out", str(self.root / "taken"), "--take-stale")
        self.assertEqual(r["verdict"], "PASS", r)

    def test_gpu_encode_takes_and_releases_lease(self):
        r = self.run_post("clip", str(self.inp), "--out", str(self.root / "o6"), "--start", "0", "--end", "10",
                          "--encoder", "h264_amf", "--recorder", "idle")
        self.assertEqual(r["verdict"], "PASS", r)
        self.assertEqual(r["lease"]["holder"], "whisperrunner")
        self.assertFalse(self.lease_path().exists())

    def test_gpu_render_keeps_the_users_hold(self):
        cut = ("clip", str(self.inp), "--start", "0", "--end", "10", "--encoder", "h264_amf", "--recorder", "idle")
        self.run_post("hold", "--hours", "4")
        held = json.loads(self.lease_path().read_text(encoding="utf-8"))
        own = ("--lease-started", held["started"])
        r = self.run_post(*cut, *own, "--out", str(self.root / "k1"))
        self.assertEqual((r["verdict"], r["lease"]), ("PASS", "kept: your hold"), r)
        self.assertEqual(json.loads(self.lease_path().read_text(encoding="utf-8")), held)
        # A hold that would end during the render is extended, with the rest of it unchanged.
        self.run_post("hold", "--hours", "0.1", *own)
        short = json.loads(self.lease_path().read_text(encoding="utf-8"))
        self.assertEqual(short["started"], held["started"])  # a renewal keeps the session's proof
        self.run_post(*cut, *own, "--out", str(self.root / "k2"))
        after = json.loads(self.lease_path().read_text(encoding="utf-8"))
        self.assertGreater(after["expires"], short["expires"])
        self.assertEqual({**after, "expires": ""}, {**short, "expires": ""})

    def test_a_refused_render_keeps_the_users_hold(self):
        self.run_post("hold", "--hours", "4")
        self.ffprobe.write_text("import sys; sys.exit(1)", encoding="utf-8")
        r = self.run_post("clip", str(self.inp), "--out", str(self.root / "k3"), "--start", "0", "--end", "10",
                          "--encoder", "h264_amf", "--recorder", "idle")
        self.assertEqual(r["verdict"], "REFUSED")
        self.assertTrue(self.lease_path().exists())

    def test_loudness_two_pass_uses_measured_values(self):
        log = self.root / "ff.log"
        os.environ["FAKE_FFMPEG_LOG"] = str(log)
        r = self.run_post("clip", str(self.inp), "--out", str(self.root / "o7"), "--lufs", "-14",
                          "--encoder", "libx264", "--recorder", "idle")
        self.assertEqual(r["verdict"], "PASS", r)
        calls = [json.loads(l) for l in log.read_text(encoding="utf-8").splitlines()]
        final = " ".join(calls[-2])  # the last call measures the finished file
        self.assertIn("rec.clip.mp4", " ".join(calls[-1]))
        self.assertEqual(r["loudness_lufs"], -14.2)
        self.assertIn("measured_I=-23.10", final)
        self.assertIn("I=-14", final)

    def run_here(self, *args):
        """clip.py in this process, so that a test can stand in for one of its parts."""
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.code = clip.main(["--ffmpeg", str(self.ffmpeg), "--ffprobe", str(self.ffprobe), *args])
        return json.loads(buf.getvalue())

    def test_nothing_is_taken_while_another_session_writes_the_lease(self):
        gp = sys.modules["gpu_preflight"]
        with gp.lease_lock(self.lease_path().parent), mock.patch.object(gp, "LEASE_WAIT_SECONDS", 0.1):
            r = self.run_here("hold", "--hours", "1")
            self.assertEqual((r["verdict"], self.code), ("REFUSED", 2), r)
            r = self.run_here("clip", str(self.inp), "--start", "1", "--end", "4", "--out", str(self.root / "g"),
                              "--encoder", "h264_amf", "--recorder", "idle")
            self.assertEqual(r["verdict"], "REFUSED", r)
        self.assertFalse(self.lease_path().exists())

    def test_a_render_that_breaks_off_leaves_its_part_in_failed_and_a_receipt(self):
        def fake(cmd, timeout=None):
            if "-t" in cmd or "-map" not in cmd:  # the 5 s test, or a probe
                return real(cmd, timeout)
            Path(cmd[-1]).write_bytes(b"half a clip")
            return 1, "", "disk error"
        real, out = clip.run, self.root / "broken"
        with mock.patch.object(clip, "run", side_effect=fake):
            r = self.run_here("clip", str(self.inp), "--start", "1", "--end", "4", "--out", str(out))
        self.assertEqual((r["verdict"], r["stage"], r["output"]), ("FAIL", "render", "_failed/rec.clip.mp4"), r)
        self.assertEqual([p.name for p in out.glob("*.mp4")], [])
        self.assertTrue((out / "_failed" / "rec.clip.mp4").is_file())
        line = json.loads((out / "receipts.jsonl").read_text(encoding="utf-8"))
        self.assertEqual((line["verdict"], line["stage"], line["reasons"]), ("FAIL", "render", ["disk error"]))

    def test_captions_nobody_can_look_at_are_not_a_pass(self):
        srt = self.root / "c.srt"
        srt.write_text("1\n00:00:01,000 --> 00:00:03,000\nhello\n", encoding="utf-8")
        with mock.patch.object(clip, "grab", return_value="no picture written"):
            r = self.run_here("clip", str(self.inp), "--out", str(self.root / "cap"), "--srt", str(srt))
        self.assertEqual(r["verdict"], "FAIL", r)
        self.assertIn("no picture of the captions", r["reasons"][0])

    def test_hold_and_release(self):
        h = self.run_post("hold", "--hours", "3")
        self.assertEqual(h["status"], "HELD")
        lease = json.loads(self.lease_path().read_text(encoding="utf-8"))
        self.assertEqual(lease["holder"], "whisperrunner")
        rel = self.run_post("release", "--lease-started", h["lease"]["started"])
        self.assertEqual(rel["status"], "RELEASED")
        self.assertFalse(self.lease_path().exists())

    def test_a_lease_of_another_whisperrunner_session_is_not_ours(self):
        """The holder names a skill, not a session: a render, a hold and a release must not take it for their own."""
        t = datetime.now(timezone.utc)
        other = json.dumps({"holder": "whisperrunner", "purpose": "whisperrunner clip render", "started": "2026-12-23T00:00:00Z",
                            "expires": (t + timedelta(minutes=30)).isoformat()})
        self.lease_path().write_text(other, encoding="utf-8")
        cut = ("clip", str(self.inp), "--start", "0", "--end", "10", "--encoder", "h264_amf", "--recorder", "idle")
        r = self.run_post(*cut, "--out", str(self.root / "n1"))
        self.assertEqual(r["verdict"], "REFUSED", r)
        self.assertIn("GPU busy", r["reasons"][0])
        self.assertIn("--lease-started", r["reasons"][0])
        self.assertEqual(self.run_post("hold", "--hours", "1")["status"], "BUSY")
        self.assertEqual(self.run_post("release")["status"], "NOT-OURS")
        self.assertEqual(self.lease_path().read_text(encoding="utf-8"), other)
        r = self.run_post(*cut, "--out", str(self.root / "n2"), "--lease-started", "2026-12-22T00:00:00Z")
        self.assertEqual(r["verdict"], "REFUSED", r)
        self.assertEqual(self.run_post("release", "--lease-started", "2026-12-23T00:00:00Z")["status"], "RELEASED")

    def test_hold_records_ram_estimate_or_says_unknown(self):
        # A GPU holder writes est_ram_bytes; unknown is null and said so, never zero.
        h = self.run_post("hold", "--hours", "1", "--est-ram-gib", "3")
        lease = json.loads(self.lease_path().read_text(encoding="utf-8"))
        self.assertEqual(lease["est_ram_bytes"], 3 * 1024 ** 3)
        self.run_post("release", "--lease-started", lease["started"])
        h = self.run_post("hold", "--hours", "1")
        lease = json.loads(self.lease_path().read_text(encoding="utf-8"))
        self.assertIsNone(lease["est_ram_bytes"])
        self.assertIn("est_ram_bytes unknown", h["note"])
        self.run_post("release", "--lease-started", lease["started"])

    def test_render_lease_carries_a_ram_estimate(self):
        r = self.run_post("clip", str(self.inp), "--out", str(self.root / "o8"), "--start", "0", "--end", "10",
                          "--encoder", "h264_amf", "--recorder", "idle")
        self.assertEqual(r["lease"]["est_ram_bytes"], clip.RENDER_RAM_BYTES)

    def test_release_never_deletes_another_holders_lease(self):
        t = datetime.now(timezone.utc)
        self.lease_path().write_text(json.dumps({"holder": "comfyrunner", "expires":
                                                 (t + timedelta(minutes=30)).isoformat()}), encoding="utf-8")
        rel = self.run_post("release")
        self.assertEqual(rel["status"], "NOT-OURS")
        self.assertTrue(self.lease_path().exists())

    def test_a_loudness_miss_in_the_finished_file_fails(self):
        os.environ["FAKE_OUT_LUFS"] = "-18.00"
        out = self.root / "miss"
        r = self.run_post("clip", str(self.inp), "--out", str(out), "--lufs", "-14")
        self.assertEqual(r["verdict"], "FAIL", r)
        self.assertIn("-18.0 LUFS vs -14.0 asked", r["reasons"][0])
        self.assertTrue((out / "_failed" / "rec.clip.mp4").is_file())

    def test_captions_leave_a_picture_to_look_at(self):
        srt = self.root / "c.srt"
        srt.write_text(SRT, encoding="utf-8")
        os.environ["FAKE_DUR"] = "10.0"
        r = self.run_post("clip", str(self.inp), "--out", str(self.root / "cap"), "--srt", str(srt))
        self.assertEqual((r["verdict"], r["caption_frame"]), ("PASS", "rec.caption.png"), r)
        r = self.run_post("clip", str(self.inp), "--out", str(self.root / "cap2"), "--srt", str(srt), "--start", "4",
                          "--end", "8")
        self.assertEqual(r["verdict"], "REFUSED")
        self.assertIn("no caption falls inside", r["reasons"][0])
        self.assertFalse((self.root / "cap2").exists())

    def test_a_clip_with_nothing_to_change_or_no_length_is_refused(self):
        r = self.run_post("clip", str(self.inp), "--out", str(self.root / "n"))
        self.assertIn("nothing to change", r["reasons"][0])
        r = self.run_post("clip", str(self.inp), "--out", str(self.root / "n"), "--start", "8", "--end", "8")
        self.assertIn("would be empty", r["reasons"][0])

    def test_a_plain_mistake_is_one_clear_answer(self):
        marks = self.root / "m.jsonl"
        clip.append_mark(marks, 5000, "x")
        side = self.root / "no transcript.json"
        side.write_text('{"text": "hello"}', encoding="utf-8")
        cut = ("clip", str(self.inp), "--out", str(self.root / "n"))
        for want, cmd in (("cannot read the time '1m30s'", (*cut, "--start", "1m30s")),
                          ("cannot read the time 'nan'", (*cut, "--end", "nan")),
                          ("pass --duration", ("chapters", "--marks", str(marks))),
                          ("gone.jsonl", ("chapters", "--marks", str(self.root / "gone.jsonl"), "--duration", "60")),
                          ("gone.jsonl", ("moments", "--marks", str(self.root / "gone.jsonl"))),
                          ("is not a transcript", ("moments", "--transcript", str(side), "--keywords", "a")),
                          ("need a signal", ("moments",)),
                          ("cannot read the time", ("mark", str(marks), "--at", "soon", "--label", "x"))):
            r = self.run_post(*cmd)  # run_post fails on any traceback
            self.assertEqual((r["verdict"], self.code), ("REFUSED", 2), cmd)
            self.assertIn(want, r["reasons"][0])

    def test_chapters_that_break_the_rules_are_not_written(self):
        marks, out = self.root / "m.jsonl", self.root / "chapters.txt"
        clip.append_mark(marks, 60000, "one")
        cmd = ("chapters", "--marks", str(marks), "--duration", "600", "--write", str(out))
        self.assertEqual((self.run_post(*cmd)["verdict"], self.code, out.exists()), ("FAIL", 1, False))
        clip.append_mark(marks, 120000, "two")
        self.assertEqual((self.run_post(*cmd)["verdict"], self.code), ("PASS", 0))
        self.assertEqual(out.read_text(encoding="utf-8"), "00:00 Intro\n01:00 one\n02:00 two\n")

    def test_the_disk_check_counts_only_the_part_kept(self):
        self.inp.write_bytes(b"x" * (1 << 20))
        os.environ["FAKE_DUR"], os.environ["FAKE_OUT_DUR"] = "7200", "2.0"
        a = argparse.Namespace(recorder="idle", mode="interactive", take_stale=False)
        asked = []

        def disk(path):
            asked.append(Path(path))
            return shutil._ntuple_diskusage(10 ** 9, 0, 3 << 19)  # 1.5 MiB free
        with mock.patch.object(clip.shutil, "disk_usage", disk):
            r = clip.render(self.inp, self.root / "not" / "there" / "yet", {"encoder": "libx264", "start": "10", "end": "12"},
                            str(self.ffmpeg), str(self.ffprobe), a)
            self.assertEqual(r["verdict"], "PASS", r)
            self.assertEqual(asked, [self.root.resolve()])  # the drive the clip goes to, not the current one
            r = clip.render(self.inp, self.root / "all", {"encoder": "libx264", "start": "1"},
                            str(self.ffmpeg), str(self.ffprobe), a)
            self.assertIn("not enough free disk", r["reasons"][0])

    def test_the_lease_lasts_as_long_as_the_render_may(self):
        os.environ["FAKE_DUR"] = "7200"
        r = self.run_post("clip", str(self.inp), "--out", str(self.root / "long"), "--start", "0", "--end", "7200",
                          "--encoder", "h264_amf", "--recorder", "idle")
        start, end = (datetime.fromisoformat(r["lease"][k].replace("Z", "+00:00")) for k in ("started", "expires"))
        self.assertGreater((end - start).total_seconds(), clip.time_limit(7200))

    def test_two_sessions_in_one_second_do_not_share_a_lease(self):
        t = datetime(2026, 1, 2, 3, 4, 5, 678901, tzinfo=timezone.utc)
        with mock.patch.object(clip, "now_utc", lambda: t):
            self.assertEqual(clip.take_lease("x", 5)["started"], "2026-01-02T03:04:05.678901Z")

    def test_mark_command_feeds_the_list(self):
        side = self.root / "m.jsonl"
        self.run_post("mark", str(side), "--at", "02:03", "--label", "good play")
        self.assertEqual(self.run_post("marks", str(side))["marks"], [{"t": 123.0, "label": "good play"}])


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "no FFmpeg on PATH")
class RealRender(StateDirCase):
    """Small made-up recordings through the real program: the fakes cannot show what FFmpeg prints, accepts or
    writes, and most faults of this script were found there."""

    def make(self, name, *args):
        out = self.root / name
        subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-v", "error", *args, str(out)], check=True,
                       capture_output=True, timeout=120)
        return out

    def recording(self, name, seconds=8, rate=30, codec="libx264", tail=0.0, quiet=0.05):
        """A test picture with a tone that is loud from second 4 to 5 (the same all through with quiet=1)."""
        return self.make(name, "-f", "lavfi", "-i", f"testsrc2=s=640x360:r={rate}:d={seconds}", "-f", "lavfi", "-i",
                         f"sine=f=440:d={seconds + tail},volume='if(between(t,4,5),1,{quiet})':eval=frame", "-c:v", codec,
                         "-preset", "ultrafast", "-c:a", "aac", "-ar", "48000")

    def cli(self, *args):
        p = subprocess.run([sys.executable, str(HERE / "clip.py"), *map(str, args)], capture_output=True, text=True,
                           encoding="utf-8", timeout=300)
        self.assertEqual(p.stderr, "")
        return json.loads(p.stdout)

    def streams(self, path):
        p = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", str(path)],
                           capture_output=True, text=True, timeout=60)
        return json.loads(p.stdout)["streams"]

    def test_trim_crop_captions_and_loudness_in_one_go(self):
        rec, srt = self.recording("rec one.mkv", 12), self.root / "it's.srt"
        srt.write_text("1\n00:00:04,000 --> 00:00:07,000\nHello there\n", encoding="utf-8")
        r = self.cli("clip", rec, "--out", self.root / "o", "--start", "3", "--end", "9", "--crop", "202:360:219:0",
                     "--srt", srt, "--lufs", "-20")
        self.assertEqual(r["verdict"], "PASS", r)
        self.assertEqual((r["probe"]["width"], r["probe"]["height"]), (1080, 1920))
        self.assertLess(abs(r["loudness_lufs"] + 20), 1)
        self.assertGreater((self.root / "o" / r["caption_frame"]).stat().st_size, 1000)

    def test_loudness_peaks_are_found(self):
        r = self.cli("moments", "--peaks-from", self.recording("rec.mkv"))
        self.assertGreater(r["inputs"]["peaks"], 0, r)
        self.assertLess(abs(r["candidates"][0]["center"] - 4.7), 0.8, r)
        self.assertLessEqual(r["candidates"][0]["end"], 8.1)

    def test_a_silent_recording_has_no_peaks(self):
        rec = self.make("quiet.wav", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "3")
        self.assertEqual(self.cli("moments", "--peaks-from", rec)["candidates"], [])

    def test_a_60_fps_mkv_that_runs_to_its_end_passes(self):
        rec = self.recording("rec.mkv", 5, 60, tail=0.4, quiet=1)  # the sound outlasts the picture
        for i, change in enumerate((("--lufs", "-20"), ("--crop", "202:360:219:0"), ("--start", "1"))):
            r = self.cli("clip", rec, "--out", self.root / f"o{i}", *change)
            self.assertEqual(r["verdict"], "PASS", (change, r))

    def test_an_end_past_the_recording_is_moved_to_its_end(self):
        r = self.cli("clip", self.recording("rec.mkv"), "--out", self.root / "o", "--start", "2", "--end", "45")
        self.assertEqual(r["verdict"], "PASS", r)
        self.assertIn("the recording ends at 8.00 s", r["end_cut"])
        r = self.cli("clip", self.root / "rec.mkv", "--out", self.root / "o2", "--start", "20", "--end", "45")
        self.assertIn("would be empty", r["reasons"][0])

    def test_the_kept_sound_track_is_named_and_can_be_chosen(self):
        rec = self.make("two.mkv", "-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=4", "-f", "lavfi", "-i",
                        "sine=f=300:d=4,volume=0.02", "-f", "lavfi", "-i", "sine=f=900:d=4", "-map", "0", "-map", "1",
                        "-map", "2", "-metadata:s:a:1", "title=Mic", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac")
        r = self.cli("clip", rec, "--out", self.root / "a", "--start", "1")
        self.assertEqual((r["verdict"], r["audio_track"]), ("PASS", {"kept": 1, "of": 2, "names": ["", "Mic"]}))
        self.assertIn("2 sound tracks", r["warnings"][0])
        r = self.cli("clip", rec, "--out", self.root / "b", "--lufs", "-20", "--audio-track", "2")
        self.assertEqual((r["verdict"], r["audio_track"]["kept"]), ("PASS", 2), r)
        self.assertNotIn("warnings", r)
        self.assertGreater(float(r["measured"]["input_i"]), -30)  # the loud second track was measured, not the first
        r = self.cli("clip", rec, "--out", self.root / "c", "--start", "1", "--audio-track", "3")
        self.assertIn("no sound track 3", r["reasons"][0])

    def test_a_recording_without_sound(self):
        rec = self.make("mute.mp4", "-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=4", "-c:v", "libx264")
        r = self.cli("clip", rec, "--out", self.root / "a", "--start", "1")
        self.assertEqual((r["verdict"], r["audio_track"]["kept"]), ("PASS", None), r)
        r = self.cli("clip", rec, "--out", self.root / "b", "--lufs", "-14")
        self.assertIn("has no sound", r["reasons"][0])

    def test_a_stretched_crop_is_refused(self):
        r = self.cli("clip", self.recording("rec.mkv", 2), "--out", self.root / "o", "--crop", "300:300:0:0")
        self.assertEqual((r["verdict"], (self.root / "o").exists()), ("REFUSED", False), r)

    def test_copied_hevc_keeps_a_tag_apple_players_read(self):
        if "libx265" not in subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout:
            self.skipTest("this FFmpeg has no libx265")
        r = self.cli("clip", self.recording("rec.mkv", 6, codec="libx265", quiet=1), "--out", self.root / "o", "--lufs", "-20")
        self.assertEqual(r["verdict"], "PASS", r)
        self.assertEqual(self.streams(self.root / "o" / r["output"])[0]["codec_tag_string"], "hvc1")

    def test_frames_cover_the_whole_stretch(self):
        rec = self.make("cuts.mp4", "-f", "lavfi", "-i", "nullsrc=s=320x180:r=10:d=60,"
                        "geq=lum='20+200*mod(floor(T/2),2)':cb=128:cr=128", "-c:v", "libx264", "-preset", "ultrafast")
        r = self.cli("frames", rec, "--out", self.root / "all", "--count", "6")
        self.assertEqual((r["verdict"], len(r["frames"])), ("PASS", 6), r)
        self.assertGreater(r["scene_changes"], 20)
        self.assertGreater(r["at"][-1], 49)
        r = self.cli("frames", rec, "--out", self.root / "part", "--count", "3", "--start", "00:30", "--end", "00:40")
        self.assertEqual(len(r["at"]), 3)
        self.assertTrue(all(30 <= t < 40 for t in r["at"]), r)

    def test_a_crop_box_is_picked_on_a_picture_of_the_recordings_own_size(self):
        """A thumbnail is 1280 px wide, `--crop` counts the recording's pixels: a box read off one misses."""
        rec = self.recording("rec.mp4", seconds=2)
        r = self.cli("frames", rec, "--out", self.root / "full", "--count", "1", "--full-size")
        shot = self.streams(self.root / "full" / r["frames"][0])[0]
        self.assertEqual((shot["width"], shot["height"]), (640, 360))

    def test_frames_from_a_picture_that_never_cuts(self):
        rec = self.make("still.mp4", "-f", "lavfi", "-i", "color=c=blue:s=320x180:r=10:d=10", "-c:v", "libx264")
        r = self.cli("frames", rec, "--out", self.root / "o", "--count", "2")
        self.assertEqual((r["verdict"], r["at"]), ("PASS", [2.5, 7.5]), r)


if __name__ == "__main__":
    unittest.main()
