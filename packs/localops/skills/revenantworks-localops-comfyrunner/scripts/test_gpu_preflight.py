#!/usr/bin/env python3
"""Tests for gpu_preflight.py (pack-shared, localops; generated into every GPU member).

Run: python -m unittest discover -s scripts -p "test_*.py"
Stdlib only. Every machine reading is patched: no server, registry, perf counter or GPU is touched.
"""
import ast
import json
import shutil
import sys
import tempfile
import unittest
from argparse import Namespace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gpu_preflight as gp  # noqa: E402

GIB = gp.GIB


class Base(unittest.TestCase):
    def setUp(self):
        self.state = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.state, True)
        patches = {
            "state_dir": lambda: self.state,
            "lmstudio": lambda: {"reachable": True, "loaded": []},
            "comfyui": lambda port: {"reachable": False},
            "vram_total_registry": lambda: 16 * GIB,
            "dedicated_usage": lambda: 1 * GIB,
            "commit_charge": lambda: (10 * GIB, 64 * GIB),
            "lms_ps": lambda: None,
            "estimate": lambda m, c, g: {"source": "fixture", "gpu_bytes": 4 * GIB, "total_bytes": 6 * GIB},
        }
        for name, fn in patches.items():
            p = mock.patch.object(gp, name, side_effect=fn)
            p.start()
            self.addCleanup(p.stop)
        (self.state / "gpu-config.json").write_text(json.dumps(
            {"headroom_bytes": GIB, "commit_headroom_bytes": 4 * GIB}), encoding="utf-8")

    def args(self, **kw):
        base = dict(model="some-model", context_length=8192, gpu=None, mode="interactive",
                    holder="lm-studio", comfy_port=8188)
        base.update(kw)
        return Namespace(**base)

    def lease(self, holder: str, minutes: float, **extra):
        t = datetime.now(timezone.utc)
        body = {"holder": holder, "purpose": "fixture", "started": t.isoformat(),
                "expires": (t + timedelta(minutes=minutes)).isoformat()}
        body.update(extra)
        (self.state / "gpu-lease.json").write_text(json.dumps(body), encoding="utf-8")


class Verdicts(Base):
    def test_free_card_goes_and_prints_lease_fields(self):
        v = gp.verdict(self.args())
        self.assertEqual(v["verdict"], "go", v["reasons"])
        self.assertEqual(v["flags"], [])
        self.assertEqual(v["lease_fields"], {"est_vram_bytes": 4 * GIB, "est_ram_bytes": 2 * GIB})

    def test_lease_held_by_another_holder_is_gpu_busy_and_names_ram(self):
        self.lease("comfyrunner", 30, est_ram_bytes=8 * GIB)
        v = gp.verdict(self.args())
        self.assertEqual(v["verdict"], "refuse")
        self.assertEqual(v["flags"], ["GPU-BUSY"])
        self.assertIn(str(8 * GIB), v["reasons"][0])

    def test_lease_without_ram_estimate_says_unknown(self):
        self.lease("whisperrunner", 30)
        v = gp.verdict(self.args())
        self.assertIn("est_ram_bytes unknown", v["reasons"][0])

    def test_busy_comfyui_is_gpu_busy_once(self):
        self.lease("whisperrunner", 30, est_ram_bytes=GIB)
        with mock.patch.object(gp, "comfyui", return_value={"reachable": True, "running": 1, "pending": 0,
                                                             "vram_total": 16 * GIB, "vram_free": 2 * GIB}):
            v = gp.verdict(self.args())
        self.assertEqual(v["verdict"], "refuse")
        self.assertEqual(v["flags"], ["GPU-BUSY"])

    def test_over_budget_reduces_without_busy_flag(self):
        with mock.patch.object(gp, "estimate", return_value={"source": "fixture", "gpu_bytes": 15 * GIB,
                                                              "total_bytes": 15 * GIB}):
            v = gp.verdict(self.args())
        self.assertEqual(v["verdict"], "reduce")
        self.assertEqual(v["flags"], [])

    def test_occupancy_read_without_model_has_no_lease_fields(self):
        v = gp.verdict(self.args(model=None))
        self.assertIsNone(v["lease_fields"])

    def busy(self, **kw):
        return self.args(**{"model": None, **kw})

    def patch(self, name, value):
        p = mock.patch.object(gp, name, return_value=value)
        self.addCleanup(p.stop)
        return p.start()

    # The lease names a session, not only a skill.
    def test_the_same_holder_from_another_session_is_busy(self):
        self.lease("lm-studio", 30, instance_ids=["m1"])
        for given in (None, "2026-01-01T00:00:00Z"):
            v = gp.verdict(self.args(lease_started=given))
            self.assertEqual((v["verdict"], v["flags"]), ("refuse", ["GPU-BUSY"]), given)

    def test_the_session_that_took_the_lease_goes_and_owns_its_instances(self):
        self.lease("lm-studio", 30, instance_ids=["m1"], started="2026-10-01T10:00:00Z")
        self.patch("lmstudio", {"reachable": True, "loaded": [{"instance_id": "m1"}]})
        self.assertEqual(gp.verdict(self.args(lease_started="2026-10-01T10:00:00Z"))["verdict"], "go")
        self.assertEqual(gp.verdict(self.args(holder="comfyrunner", lease_started="2026-10-01T10:00:00Z"))["verdict"],
                         "refuse")

    def test_a_lease_without_started_is_nobodys_own(self):
        self.lease("lm-studio", 30, started=None)
        self.assertEqual(gp.verdict(self.args(lease_started=None))["verdict"], "refuse")

    # A nearly full card is never a go, model named or not.
    def test_unexplained_memory_in_use_asks_and_refuses_unattended(self):
        self.patch("dedicated_usage", 15 * GIB)
        self.patch("lmstudio", {"reachable": False, "loaded": []})
        v = gp.verdict(self.busy())
        self.assertEqual(v["verdict"], "ask")
        self.assertIn("15.00 GiB in use", " ".join(v["reasons"]))
        self.assertIn("PROPOSED", v["busy_above"]["source"])
        self.assertEqual(gp.verdict(self.busy(mode="unattended"))["verdict"], "refuse")

    def test_memory_at_the_limit_still_goes(self):
        self.patch("dedicated_usage", 4 * GIB)
        for mode in ("interactive", "unattended"):
            self.assertEqual(gp.verdict(self.busy(mode=mode))["verdict"], "go", mode)

    def test_the_owner_sets_the_limit(self):
        (self.state / "gpu-config.json").write_text(json.dumps({"busy_above_bytes": 2 * GIB}), encoding="utf-8")
        self.patch("dedicated_usage", 3 * GIB)
        v = gp.verdict(self.busy())
        self.assertEqual((v["verdict"], v["busy_above"]["source"]), ("ask", "owner (gpu-config.json)"))

    def test_memory_an_idle_comfyui_holds_is_explained(self):
        self.patch("dedicated_usage", 10 * GIB)
        idle = {"reachable": True, "running": 0, "pending": 0, "vram_total": 16 * GIB, "vram_free": 6 * GIB}
        self.patch("comfyui", {**idle, "torch_vram_total": 8 * GIB})
        self.assertEqual(gp.verdict(self.busy())["verdict"], "go")
        self.patch("comfyui", {**idle, "torch_vram_total": GIB})   # the rest is another program's
        self.assertEqual(gp.verdict(self.busy())["verdict"], "ask")

    def test_our_own_lease_explains_the_memory(self):
        self.lease("comfyrunner", 30, started="s1")
        self.patch("dedicated_usage", 12 * GIB)
        self.assertEqual(gp.verdict(self.busy(holder="comfyrunner", lease_started="s1"))["verdict"], "go")

    def test_lms_ps_names_the_model_when_the_server_is_off(self):
        self.patch("dedicated_usage", 12 * GIB)
        self.patch("lmstudio", {"reachable": False, "loaded": []})
        self.patch("lms_ps", [{"key": "some-model", "instance_id": "hand-load"}])
        self.assertIn("hand-load", " ".join(gp.verdict(self.busy())["reasons"]))

    def test_lms_ps_is_not_called_when_nothing_needs_explaining(self):
        self.patch("lmstudio", {"reachable": False, "loaded": []})
        ps = self.patch("lms_ps", None)
        self.assertEqual(gp.verdict(self.busy())["verdict"], "go")
        ps.assert_not_called()

    def test_a_missing_reading_is_named_and_refused_unattended(self):
        for name, word in (("dedicated_usage", "VRAM in use"), ("vram_total_registry", "VRAM total"),
                           ("commit_charge", "commit charge")):
            for model in (None, "some-model"):
                with mock.patch.object(gp, name, return_value=None):
                    v = gp.verdict(self.args(model=model))
                    u = gp.verdict(self.args(model=model, mode="unattended"))
                self.assertEqual((v["verdict"], u["verdict"]), ("unmeasured", "refuse"), (name, model))
                self.assertIn(word, " ".join(v["reasons"]))

    # A damaged lease is stale, never a free card.
    def test_a_damaged_lease_file_is_stale_and_shown(self):
        for text in ('{"holder": "comfyr', "[]", "{}", ""):
            (self.state / "gpu-lease.json").write_text(text, encoding="utf-8")
            v = gp.verdict(self.args())
            self.assertEqual((v["verdict"], v["lease"]["state"]), ("ask", "stale"), text)
            self.assertEqual(v["lease"]["content"], {"unreadable": text})
            self.assertEqual(gp.verdict(self.args(mode="unattended"))["verdict"], "refuse", text)

    # A render names no model: its RAM figure comes from the caller and meets the commit limit.
    def test_a_render_without_a_ram_figure_is_never_a_go(self):
        self.assertEqual(gp.verdict(self.busy(holder="comfyrunner"))["verdict"], "unmeasured")
        self.assertEqual(gp.verdict(self.busy(holder="comfyrunner", mode="unattended"))["verdict"], "refuse")

    def test_a_renders_ram_is_checked_against_the_commit_limit(self):
        render = {"holder": "comfyrunner", "est_ram_gib": 20.0}
        for mode in ("interactive", "unattended"):
            self.assertEqual(gp.verdict(self.busy(mode=mode, **render))["verdict"], "go", mode)
        self.patch("commit_charge", (45 * GIB, 64 * GIB))   # 45 + 20 + 4 > 64
        v = gp.verdict(self.busy(**render))
        self.assertEqual((v["verdict"], v["budget"]["commit_fits"]), ("reduce", False))

    def test_memory_that_is_full_already_shows_without_any_figure(self):
        self.patch("commit_charge", (62 * GIB, 64 * GIB))
        self.assertEqual(gp.verdict(self.busy())["verdict"], "reduce")

    def test_a_proposed_headroom_asks_and_refuses_unattended(self):
        for owner, args in (({"commit_headroom_bytes": GIB}, self.args()), ({"headroom_bytes": GIB}, self.args()),
                            ({}, self.busy(holder="comfyrunner", est_ram_gib=8.0))):
            (self.state / "gpu-config.json").write_text(json.dumps(owner), encoding="utf-8")
            for mode, want in (("interactive", "ask"), ("unattended", "refuse")):
                args.mode = mode
                self.assertEqual(gp.verdict(args)["verdict"], want, (owner, mode))

    def test_the_lease_lock_lets_one_writer_in(self):
        with gp.lease_lock(self.state), mock.patch.object(gp, "LEASE_WAIT_SECONDS", 0.1):
            with self.assertRaises(TimeoutError), gp.lease_lock(self.state):
                pass
        with gp.lease_lock(self.state):   # free again
            pass

    def test_every_script_here_runs_on_an_older_python_3(self):
        for f in Path(__file__).resolve().parent.glob("*.py"):
            if not f.name.startswith("test_"):
                tree = ast.parse(f.read_text(encoding="utf-8"), feature_version=(3, 8))
                self.assertTrue(any(isinstance(n, ast.ImportFrom) and n.module == "__future__" for n in tree.body),
                                f"{f.name}: `X | None` in a signature stops Python before 3.10")

    def test_selftest_passes(self):
        with mock.patch("builtins.print"):
            self.assertEqual(gp.selftest(), 0)


if __name__ == "__main__":
    unittest.main()
