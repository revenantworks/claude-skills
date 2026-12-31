"""Tests for comfy_client.py (stdlib unittest; run from this folder or by discover). No server is called.

fetch with no --out once wrote server outputs into the current folder, which may be a
repo. It now refuses before any network call.
"""
import argparse
import hashlib
import io
import json
import sys
import tempfile
import threading
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comfy_client  # noqa: E402


class FetchNeedsOut(unittest.TestCase):
    def test_fetch_without_out_refuses_and_calls_nothing(self):
        called = []
        orig = comfy_client.call
        comfy_client.call = lambda *a, **k: called.append(a) or {}
        try:
            res = comfy_client.run(argparse.Namespace(cmd="fetch", target="abc", out=None))
        finally:
            comfy_client.call = orig
        self.assertIn("error", res)
        self.assertIn("--out", res["error"])
        self.assertEqual(called, [])


class NodesAllSavesTheWholeInfo(unittest.TestCase):
    def test_all_saves_every_class_from_one_call(self):
        import json
        import tempfile
        called = []
        orig = comfy_client.call
        comfy_client.call = lambda a, path, *r, **k: called.append(path) or {"KSampler": {}, "ZImageLoader": {}}
        try:
            with tempfile.TemporaryDirectory() as td:
                f = Path(td) / "info.json"
                res = comfy_client.run(argparse.Namespace(cmd="nodes", target=None, all=True, save_info=str(f)))
                self.assertEqual(json.loads(f.read_text(encoding="utf-8")).keys(), {"KSampler", "ZImageLoader"})
        finally:
            comfy_client.call = orig
        self.assertEqual(called, ["/object_info"])
        self.assertEqual(res["classes_saved"], 2)

    def test_all_without_save_info_refuses_and_calls_nothing(self):
        called = []
        orig = comfy_client.call
        comfy_client.call = lambda *a, **k: called.append(a) or {}
        try:
            res = comfy_client.run(argparse.Namespace(cmd="nodes", target=None, all=True, save_info=None))
        finally:
            comfy_client.call = orig
        self.assertIn("--save-info", res["error"])
        self.assertEqual(called, [])


class TempState(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.dir = Path(td.name)
        self.file = self.dir / "gpu-lease.json"
        p = mock.patch.object(comfy_client, "state_dir", return_value=self.dir)
        p.start()
        self.addCleanup(p.stop)

    def cli(self, *argv):
        """One command line: (exit code, the JSON it printed)."""
        buf = io.StringIO()
        with mock.patch.object(sys, "argv", ["comfy_client.py", *map(str, argv)]), redirect_stdout(buf):
            code = comfy_client.main()
        return code, json.loads(buf.getvalue())

    def write_lease(self, holder="comfyrunner", minutes=30, started="s1", **extra):
        exp = datetime.now(timezone.utc) + timedelta(minutes=minutes)
        self.file.write_text(json.dumps({"holder": holder, "started": started, "expires": exp.isoformat(), **extra}),
                             encoding="utf-8")

    def lease(self):
        return json.loads(self.file.read_text(encoding="utf-8"))


class SubmitGate(TempState):
    def setUp(self):
        super().setUp()
        self.sent = []

        def call(a, path, body=None, **k):
            if path == "/prompt":
                self.sent.append(body)
                return {"prompt_id": "p1", "number": 1}
            return {}
        p = mock.patch.object(comfy_client, "call", side_effect=call)
        p.start()
        self.addCleanup(p.stop)
        self.small, self.big = self.dir / "small.json", self.dir / "big.json"
        self.small.write_text('{"1": {"class_type": "A", "inputs": {}}}', encoding="utf-8")
        self.big.write_text('{"1": {"class_type": "B", "inputs": {}}}', encoding="utf-8")
        self.write_lease()

    def verdict(self, wf, **extra):
        f = self.dir / "guard.json"
        body = {"verdict": "go", "mode": "interactive", "workflow_sha256": hashlib.sha256(wf.read_bytes()).hexdigest()}
        body.update(extra)
        f.write_text(json.dumps(body), encoding="utf-8")
        return f

    def submit(self, wf, verdict, *extra):
        return self.cli("submit", wf, "--verdict", verdict, "--lease-started", "s1", *extra)

    def test_the_matching_verdict_submits(self):
        code, out = self.submit(self.small, self.verdict(self.small))
        self.assertEqual((code, out["submitted"], len(self.sent)), (0, True, 1), out)

    def test_a_verdict_that_powershell_redirected_is_read(self):
        v = self.verdict(self.small)
        text = v.read_text(encoding="utf-8")
        for codec in ("utf-16", "utf-8-sig"):
            v.write_text(text, encoding=codec)
            code, out = self.submit(self.small, v)
            self.assertEqual((code, out["submitted"]), (0, True), (codec, out))

    def test_another_workflows_go_never_submits(self):
        code, out = self.submit(self.big, self.verdict(self.small))
        self.assertEqual((out["submitted"], self.sent), (False, []))
        self.assertIn("another workflow", out["why"])

    def test_a_verdict_without_a_hash_never_submits(self):
        out = self.submit(self.small, self.verdict(self.small, workflow_sha256=None))[1]
        self.assertEqual((out["submitted"], self.sent), (False, []))

    def test_a_workflow_edited_after_the_verdict_never_submits(self):
        v = self.verdict(self.small)
        self.small.write_text('{"1": {"class_type": "A", "inputs": {"steps": 99}}}', encoding="utf-8")
        self.assertFalse(self.submit(self.small, v)[1]["submitted"])

    def test_a_refused_submit_exits_2(self):
        self.assertEqual(self.submit(self.small, self.verdict(self.small, verdict="refuse"))[0], 2)

    def test_submit_needs_this_sessions_lease(self):
        v = self.verdict(self.small)
        self.file.unlink()
        self.assertIn("lease", self.submit(self.small, v)[1]["why"])
        for holder, started, minutes in (("comfyrunner", "other", 30), ("whisperrunner", "s1", 30), ("comfyrunner", "s1", -5)):
            self.write_lease(holder, minutes, started)
            self.assertFalse(self.submit(self.small, v)[1]["submitted"], (holder, started, minutes))
        self.assertEqual(self.sent, [])


class LeasePerSession(TempState):
    def test_a_second_session_neither_renews_nor_releases(self):
        started = self.cli("lease", "take", "--purpose", "a")[1]["lease"]["started"]
        for extra in ((), ("--lease-started", "2026-01-01T00:00:00Z")):
            self.assertFalse(self.cli("lease", "take", *extra)[1]["taken"], extra)
            self.assertFalse(self.cli("lease", "release", *extra)[1]["released"], extra)
        self.assertEqual(self.lease()["started"], started)
        self.assertTrue(self.cli("lease", "release", "--lease-started", started)[1]["released"])
        self.assertFalse(self.file.exists())

    def test_a_renewal_keeps_what_was_not_given_again(self):
        first = self.cli("lease", "take", "--purpose", "clip", "--est-vram-gib", 12, "--est-ram-gib", 20)[1]["lease"]
        out = self.cli("lease", "take", "--lease-started", first["started"], "--est-ram-gib", 24)[1]
        self.assertTrue(out["renewed"])
        for key in ("started", "purpose", "est_vram_bytes"):
            self.assertEqual(out["lease"][key], first[key], key)
        self.assertEqual(out["lease"]["est_ram_bytes"], 24 * 1024 ** 3)

    def test_a_lapsed_lease_is_renewed_by_its_own_session_only(self):
        """A render longer than its lease: the session takes its own lease again, nobody else does."""
        for holder, given in (("comfyrunner", None), ("comfyrunner", "other"), ("whisperrunner", "s1")):
            self.write_lease(holder, minutes=-5)
            before = self.lease()
            out = self.cli("lease", "take", *(["--lease-started", given] if given else []))[1]
            self.assertEqual((out["taken"], out["state"]), (False, "stale"), (holder, given))
            self.assertEqual(self.lease(), before)
        self.write_lease(minutes=-5, purpose="clip", est_ram_bytes=7)
        code, out = self.cli("lease", "take", "--lease-started", "s1", "--minutes", 90)
        self.assertEqual((code, out["taken"], out.get("renewed")), (0, True, True))
        new = self.lease()
        self.assertEqual((new["started"], new["purpose"], new["est_ram_bytes"]), ("s1", "clip", 7))
        self.assertGreater(datetime.fromisoformat(new["expires"]), datetime.now(timezone.utc) + timedelta(minutes=80))

    def test_a_lapsed_lease_that_another_program_took_stays_theirs(self):
        for holder, started in (("whisperrunner", "s2"), ("comfyrunner", "s2")):
            self.write_lease(holder, started=started)
            before = self.lease()
            code, out = self.cli("lease", "take", "--lease-started", "s1")
            self.assertEqual((code, out["taken"], out["state"]), (2, False, "held"), holder)
            self.assertEqual(self.lease(), before)

    def test_a_damaged_lease_is_stale_and_kept(self):
        for text in ('{"holder": "obsr', "[]", "{}"):
            self.file.write_text(text, encoding="utf-8")
            out = self.cli("lease", "take")[1]
            self.assertEqual((out["taken"], out["state"]), (False, "stale"), text)
            self.assertFalse(self.cli("lease", "release")[1]["released"])
            self.assertEqual(self.file.read_text(encoding="utf-8"), text)


class OneCardOneSession(TempState):
    def test_two_sessions_at_the_same_moment_and_one_gets_the_card(self):
        real, out = comfy_client.read_lease, []

        def slow():  # wide open between the read and the write
            cur = real()
            time.sleep(0.2)
            return cur
        ask = argparse.Namespace(action="take", lease_started=None, purpose="x", minutes=30, est_vram_gib=None, est_ram_gib=1)
        with mock.patch.object(comfy_client, "read_lease", side_effect=slow):
            both = [threading.Thread(target=lambda: out.append(comfy_client.lease(ask))) for _ in range(2)]
            for t in both:
                t.start()
            for t in both:
                t.join()
        self.assertEqual(sorted(r["taken"] for r in out), [False, True])
        self.assertEqual(self.lease(), next(r["lease"] for r in out if r["taken"]))

    def test_free_needs_this_sessions_lease(self):
        sent = []
        with mock.patch.object(comfy_client, "call", side_effect=lambda a, path, *r, **k: sent.append(path) or {}):
            for holder, given in ((None, "s1"), ("whisperrunner", "s1"), ("comfyrunner", "other"), ("comfyrunner", None)):
                self.write_lease(holder) if holder else None
                code, out = self.cli("free", *(["--lease-started", given] if given else []))
                self.assertEqual((code, out["freed"]), (2, False), (holder, given))
            self.assertNotIn("/free", sent)
            self.write_lease(minutes=-5)  # a render that outlived its lease still cleans up
            self.assertEqual(self.cli("free", "--lease-started", "s1")[0], 0)
        self.assertIn("/free", sent)


class ExitCodes(TempState):
    def test_a_shell_chain_stops_where_the_job_did(self):
        def ended(status, *messages):
            return {"p": {"status": {"status_str": status, "completed": status == "success", "messages": list(messages)}}}
        for hist, want in ((ended("success"), 0), ({}, 2), ({"p": {}}, 1),
                           (ended("error", ["execution_error", {"node_id": "4"}]), 1),
                           (ended("success", ["execution_interrupted", {}]), 1)):
            with mock.patch.object(comfy_client, "call", side_effect=lambda a, path, *r, **k: hist if "history" in path else {}):
                self.assertEqual(self.cli("wait", "p", "--timeout", "0")[0], want, hist)
        with mock.patch.object(comfy_client, "call", return_value={}):
            self.assertEqual(self.cli("fetch", "p", "--out", self.dir / "o")[0], 1)
            self.assertEqual(self.cli("nodes")[0], 1)
        self.assertEqual(self.cli("lease", "release")[0], 2)
        self.write_lease("whisperrunner")
        self.assertEqual(self.cli("lease", "take")[0], 2)


class PlainMistakes(unittest.TestCase):
    def test_a_bad_file_is_one_clear_line_and_never_a_server_fault(self):
        with tempfile.TemporaryDirectory() as td:
            for text, want in (("x", "unreadable"), ("[1]", "Save (API)"), (None, "wf.json")):
                f = Path(td) / "wf.json"
                f.write_text(text, encoding="utf-8") if text else f.unlink()
                buf = io.StringIO()
                with mock.patch.object(sys, "argv", ["comfy_client.py", "nodes", str(f)]), redirect_stdout(buf):
                    self.assertEqual(comfy_client.main(), 1)
                out = json.loads(buf.getvalue())
                self.assertIn(want, out["error"])
                self.assertNotIn("reachable", out)

    def test_a_command_without_its_target_stops_before_any_call(self):
        for cmd in ("submit", "wait", "upload", "fetch"):
            with mock.patch.object(sys, "argv", ["comfy_client.py", cmd]), redirect_stderr(io.StringIO()) as err, \
                    self.assertRaises(SystemExit) as stop:
                comfy_client.main()
            self.assertEqual(stop.exception.code, 2)
            self.assertIn(f"{cmd} needs a", err.getvalue())


class FetchNeverOverwrites(TempState):
    def test_two_outputs_of_one_name_and_an_existing_file_all_survive(self):
        item = {"filename": "img_00001_.png", "type": "output"}
        hist = {"p": {"outputs": {"7": {"images": [{**item, "subfolder": "a"}, {**item, "subfolder": "c"}]},
                                  "9": {"images": [{**item, "subfolder": "b"}]}}}}
        out = self.dir / "out"
        out.mkdir()
        (out / "img_00001_.png").write_bytes(b"mine")
        with mock.patch.object(comfy_client, "call", return_value=hist), \
                mock.patch.object(comfy_client.urllib.request, "urlopen", side_effect=lambda url, timeout: io.BytesIO(url.encode())):
            saved = self.cli("fetch", "p", "--out", out)[1]["fetched"]
        self.assertEqual((out / "img_00001_.png").read_bytes(), b"mine")
        self.assertEqual([Path(s).name for s in saved],
                         ["7-img_00001_.png", "7-2-img_00001_.png", "9-img_00001_.png"])
        self.assertEqual(len({Path(s).read_bytes() for s in saved}), 3)


if __name__ == "__main__":
    unittest.main()
