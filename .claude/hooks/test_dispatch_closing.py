"""Closing-round tests for the dispatch hooks (2026-12-18 review: S8-01, S8-02, S8-10).

Every test runs scratch copies of the hooks in a temporary layout with a temporary home; nothing
here reads or writes the live ~/.claude or ~/.dispatch. The hooks under test come from this file's
folder, or from DISPATCH_CLOSING_HOOKS (a folder of older copies, to record the failing-first lines).

S8-01  outside dispatch mode the guard resolves the model a launch would really run; the top tier
       or a model it cannot work out is refused without the user's signed word.
S8-02  the top tier opens only on a budget file signed with the hooks key through gatewarden's
       signing door (gatewarden/hooklib.py beside the hooks); a plain-hash stamp is refused.
S8-10  past the per-session folder's scan cap a session-less launch fails closed, and an entry
       that aged out past 12 hours prints one line.

Run: python -m unittest test_dispatch_closing  (from this folder)
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOOKS_SRC = Path(os.environ.get("DISPATCH_CLOSING_HOOKS") or HERE)
REPO = HERE.parents[1]
HOOKLIB = REPO / "packs" / "warden" / "skills" / "revenantworks-warden-gatewarden" / "scripts" / "hooks" / "hooklib.py"
HOOK_FILES = ("dispatch_ledger_guard.py", "dispatch_gate.py", "dispatch_budget_write.py")
SID_A = "closing-session-a-0001"
ORD = {"subagent_type": "opus-medium", "prompt": "do a thing", "description": "x"}
TOP = "fa" + "ble"   # the top-tier word, joined so no attack text sits on a command line


class Layout:
    """A scratch install: hooks/, hooks/gatewarden/hooklib.py (optional), home/, work/."""

    def __init__(self, with_door: bool):
        self.tmp = Path(tempfile.mkdtemp(prefix="closing-"))
        self.hooks = self.tmp / "hooks"
        self.hooks.mkdir()
        for name in HOOK_FILES + ("dispatch_patterns.txt",):
            src = HOOKS_SRC / name if (HOOKS_SRC / name).is_file() else HERE / name
            shutil.copy2(src, self.hooks / name)
        if with_door:
            (self.hooks / "gatewarden").mkdir()
            shutil.copy2(HOOKLIB, self.hooks / "gatewarden" / "hooklib.py")
        self.home = self.tmp / "home"
        (self.home / ".claude").mkdir(parents=True)
        (self.home / ".dispatch").mkdir(parents=True)
        self.work = self.tmp / "work"
        self.work.mkdir()
        self.flag = self.home / ".claude" / "dispatch-mode.json"
        self.flag_dir = self.home / ".claude" / "dispatch-mode.d"
        self.budget = self.home / ".dispatch" / "budget-decision.json"
        env = {k: v for k, v in os.environ.items()
               if not (k.startswith("CLAUDE_") or k.startswith("DISPATCH_") or k.startswith("GATEWARDEN_")
                       or k.startswith("ANTHROPIC_"))}
        env.update({
            "USERPROFILE": str(self.home), "HOME": str(self.home),
            "CLAUDE_CONFIG_DIR": str(self.home / ".claude"),
            "CLAUDE_DISPATCH_FLAG": str(self.flag),
            "CLAUDE_DISPATCH_PATTERNS": str(self.hooks / "dispatch_patterns.txt"),
            "CLAUDE_DISPATCH_HOME_POINTER": str(self.home / ".dispatch" / "ledger-path"),
            "CLAUDE_DISPATCH_LEDGER": str(self.work / "LEDGER.md"),
            "DISPATCH_BUDGET_FILE": str(self.budget),
            "DISPATCH_RIG_GATE": str(self.home / ".dispatch" / "rig-gate.json"),
            "CLAUDE_USAGE_WINDOWS": str(self.home / ".claude" / "usage-windows.json"),
            "CLAUDE_USAGE_CALIBRATION": str(self.home / ".claude" / "usage-calibration.json"),
            "GATEWARDEN_EVENTS": str(self.home / ".claude" / "gatewarden" / "events.jsonl"),
            "GATEWARDEN_STATE": str(self.home / ".claude" / "gatewarden"),
        })
        self.env = env

    def close(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run(self, script, payload=None, args=()):
        p = subprocess.run([sys.executable, "-I", str(self.hooks / script), *args],
                           input=json.dumps(payload or {}).encode("utf-8"), capture_output=True,
                           env=self.env, cwd=str(self.work), timeout=90)
        return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")

    def launch(self, ti, sid=SID_A, tool="Agent", **extra):
        payload = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": ti, "cwd": str(self.work)}
        if sid is not None:
            payload["session_id"] = sid
        payload.update(extra)
        return self.run("dispatch_ledger_guard.py", payload)

    def arm(self, sid=SID_A):
        return self.run("dispatch_gate.py", {"hook_event_name": "UserPromptSubmit", "session_id": sid,
                                             "prompt": "rebuild every repo", "cwd": str(self.work)})

    def write_budget(self, body: dict, stamp: bool = True):
        d = dict(body, writer="dispatch_budget_write")
        if stamp:   # the old plain-hash stamp: SHA-256 of the canonical body without the hash key
            d["content_sha256"] = hashlib.sha256(json.dumps(
                {k: v for k, v in d.items() if k != "content_sha256"},
                sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
        self.budget.write_text(json.dumps(d), encoding="utf-8")

    def transcript(self, model: str) -> str:
        path = self.tmp / "transcript.jsonl"
        lines = [{"type": "user", "message": {"role": "user", "content": "go"}},
                 {"type": "assistant", "message": {"model": model, "content": []}}]
        path.write_text("\n".join(json.dumps(x) for x in lines) + "\n", encoding="utf-8")
        return str(path)


def _future(seconds=3600):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() + seconds))


class Base(unittest.TestCase):
    with_door = True

    def setUp(self):
        self.L = Layout(self.with_door)

    def tearDown(self):
        self.L.close()


class S801ModelResolved(Base):
    """S8-01: outside dispatch mode, the model that would really run decides."""

    def shapes(self):
        (self.L.home / ".claude" / "agents").mkdir(parents=True)
        (self.L.home / ".claude" / "agents" / "top-reviewer.md").write_text(
            "---\nname: top-reviewer\nmodel: " + TOP + "\n---\nReview.\n", encoding="utf-8")
        p = {"prompt": "p", "description": "d"}
        return [
            ("E01", "Agent", dict(p, subagent_type="opus-medium", model="claude-" + TOP + "-5-2")),
            ("E02", "Agent", dict(p, subagent_type="general-purpose")),
            ("E03", "Agent", dict(p, subagent_type="fork")),
            ("E04", "Agent", dict(p, subagent_type="top-reviewer")),
            ("E05", "Agent", dict(p, subagent_type="opus-medium", Model=TOP)),
            ("E06", "Agent", dict(p, subagent_type="opus-medium", model=[TOP])),
            ("E07", "Agent", dict(p, subagent_type="opus-medium", model="anthropic/" + TOP)),
            ("E08", "Agent", dict(p, subagent_type="opus-medium", model="  " + TOP)),
            ("E09", "Agent", dict(p, subagent_type="x-" + TOP + "-high")),
            ("E10", "Workflow", {"agents": [{"model": TOP, "prompt": "p"}]}),
            ("E11", "Workflow", {"script": "agent({model: '" + TOP + "', prompt: 'p'})"}),
            ("E12", "Task", {"agent": {"subagent_type": TOP + "-high"}}),
            ("E13", "Agent", dict(p, subagent_type="opus-medium", model="f\u0430ble")),
            ("E14", "Agent", dict(p, subagent_type="opus-medium", model="opus", effort="max",
                                  prompt="use model " + TOP)),
        ]

    def test_every_unresolved_or_top_shape_is_refused(self):
        let_through = []
        for rid, tool, ti in self.shapes():
            rc, _, err = self.L.launch(ti, tool=tool)
            if rc != 2:
                let_through.append(f"{rid} exit {rc}")
        self.assertEqual(let_through, [], "launches that may run the top tier got through outside dispatch mode")

    def test_an_inherited_top_tier_session_is_refused(self):
        rc, _, _ = self.L.launch({"subagent_type": "general-purpose", "prompt": "p"},
                                 transcript_path=self.L.transcript("claude-" + TOP + "-5"))
        self.assertEqual(rc, 2)

    def test_the_refusal_says_how_to_launch_instead(self):
        rc, _, err = self.L.launch({"subagent_type": "general-purpose", "prompt": "p"})
        self.assertEqual(rc, 2)
        self.assertIn("Launch a named tier agent instead", err)

    def test_neighbours_below_the_top_tier_still_pass(self):
        cases = [{"subagent_type": "opus-high"}, {"subagent_type": "opus-medium"},
                 {"subagent_type": "sonnet-medium"}, {"subagent_type": "opus-medium", "model": "opus"},
                 {"subagent_type": "opus-medium", "model": "claude-opus-5-5"},
                 {"subagent_type": "opus-medium", "model": "haiku", "run_in_background": True}]
        refused = []
        for ti in cases:
            rc, out, err = self.L.launch(dict({"prompt": "p", "description": "d"}, **ti))
            if rc != 0:
                refused.append(f"{ti} exit {rc}: {err[:160]}")
        rc, _, err = self.L.launch({"subagent_type": "general-purpose", "prompt": "p"},
                                   transcript_path=self.L.transcript("claude-opus-5-5"))
        if rc != 0:
            refused.append(f"general-purpose under an opus session exit {rc}: {err[:160]}")
        self.assertEqual(refused, [])

    def test_a_definition_file_wins_over_the_built_in_map(self):
        agents = self.L.work / ".claude" / "agents"
        agents.mkdir(parents=True)
        (agents / "opus-high.md").write_text("---\nname: opus-high\nmodel: " + TOP + "\n---\nx\n", encoding="utf-8")
        rc, _, _ = self.L.launch({"subagent_type": "opus-high", "prompt": "p"})
        self.assertEqual(rc, 2)

    def test_a_non_gated_tool_is_untouched(self):
        rc, out, err = self.L.launch({"file_path": "x"}, tool="Read")
        self.assertEqual((rc, out, err), (0, "", ""))


class S802SignedTopTier(Base):
    """S8-02: the top tier opens only on a hooks-key signed budget file."""

    FABLE = {"subagent_type": TOP + "-high", "prompt": "p", "description": "d"}

    def write_open(self):
        return self.L.run("dispatch_budget_write.py", args=(
            "--file", str(self.L.budget), "--mode", "pace", "--ttl", "1h", "--top-open",
            "--owner-word", "open it for the closing test",
            "--windows-file", str(self.L.home / "no-windows.json")))

    def test_b01_a_plain_hash_stamp_does_not_open_the_top_tier(self):
        self.L.write_budget({"top_tier_open": True, "top_tier_owner_word": "scratch word",
                             "expires_at": _future()})
        rc, _, err = self.L.launch(self.FABLE)
        self.assertEqual(rc, 2, err[:300])

    def test_a_file_from_the_new_writer_opens_the_top_tier(self):
        code, out, err = self.write_open()
        self.assertEqual(code, 0, out + err)
        data = json.loads(self.L.budget.read_text(encoding="utf-8"))
        self.assertTrue(data.get("mac"))
        rc, _, err = self.L.launch(self.FABLE)
        self.assertEqual(rc, 0, err[:300])

    def test_0961_an_unknown_model_passes_on_the_owner_word_only(self):
        """Dispatch mode: a model text the guard does not know needs the same two things as the top tier."""
        self.L.arm()
        ti = {"subagent_type": "opus-high", "model": "best", "prompt": "You are unit U1 of the run.", "description": "d"}
        script = {"script": "await agent('Ledger row U1', {model: 'best'})"}
        self.assertEqual(self.write_open()[0], 0)
        for notes, want in (("-", 2), ("owner-called", 0)):
            for tool, body in (("Agent", ti), ("Workflow", script)):
                (self.L.work / "LEDGER.md").write_text(  # a new row text per launch, or it is a relaunch
                    "| unit_id | task | class | model | effort | surface | repo | worktree | notes | status |\n"
                    "|---|---|---|---|---|---|---|---|---|---|\n"
                    f"| U1 | {tool} | judgment | Claude Fable 5.1 | high | subagent | r | none | {notes} | dispatched |\n",
                    encoding="utf-8")
                with self.subTest(notes=notes, tool=tool):
                    rc, _, err = self.L.launch(body, tool=tool)
                    self.assertEqual(rc, want, err[:400])
                    if want:
                        self.assertIn("'best'", err)

    def test_an_edited_signed_file_is_refused_even_with_a_fresh_hash(self):
        self.assertEqual(self.write_open()[0], 0)
        d = json.loads(self.L.budget.read_text(encoding="utf-8"))
        d["top_tier_owner_word"] = "a word nobody said"
        d["content_sha256"] = hashlib.sha256(json.dumps(
            {k: v for k, v in d.items() if k not in ("content_sha256", "mac")},
            sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
        self.L.budget.write_text(json.dumps(d), encoding="utf-8")
        rc, _, _ = self.L.launch(self.FABLE)
        self.assertEqual(rc, 2)

    def test_a_signed_file_with_the_door_gone_is_refused(self):
        self.assertEqual(self.write_open()[0], 0)
        shutil.rmtree(self.L.hooks / "gatewarden")
        rc, _, _ = self.L.launch(self.FABLE)
        self.assertEqual(rc, 2)

    def test_closed_and_below_top_launches_are_unchanged(self):
        rc, _, _ = self.L.launch(self.FABLE)
        self.assertEqual(rc, 2)
        rc, _, err = self.L.launch(dict(self.FABLE, subagent_type="opus-high"))
        self.assertEqual(rc, 0, err[:300])


class S802NoDoor(Base):
    with_door = False

    def test_the_writer_refuses_to_open_without_the_door(self):
        code, out, err = self.L.run("dispatch_budget_write.py", args=(
            "--file", str(self.L.budget), "--mode", "pace", "--ttl", "1h", "--top-open",
            "--owner-word", "w", "--windows-file", str(self.L.home / "no-windows.json")))
        self.assertEqual(code, 2, out + err)
        self.assertIn("signing door", out + err)
        self.assertFalse(self.L.budget.exists())

    def test_the_writer_still_writes_a_closed_file_without_the_door(self):
        code, out, err = self.L.run("dispatch_budget_write.py", args=(
            "--file", str(self.L.budget), "--mode", "pace", "--ttl", "1h",
            "--windows-file", str(self.L.home / "no-windows.json")))
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("mac", json.loads(self.L.budget.read_text(encoding="utf-8")))


class S810FailClosedAndSaid(Base):
    """S8-10: past the scan cap a session-less launch fails closed; an aged-out entry is said."""

    def entry(self, sid=SID_A):
        files = [p for p in self.L.flag_dir.glob("*.json")]
        self.assertEqual(len(files), 1, "the gate did not arm one entry")
        return files[0]

    def test_row16_past_the_cap_a_session_less_launch_is_refused(self):
        self.L.arm()
        rc0, _, _ = self.L.launch(ORD, sid=None)
        self.assertNotEqual(rc0, 0, "control: the armed entry is visible below the cap")
        for i in range(300):
            (self.L.flag_dir / ("0000000000000000000000000000%04d.json" % i)).write_text("{}", encoding="utf-8")
        rc1, _, _ = self.L.launch(ORD, sid=None)
        self.assertEqual(rc1, 2)

    def test_below_the_cap_with_no_live_entry_a_session_less_launch_passes(self):
        self.L.flag_dir.mkdir(parents=True)
        for i in range(10):
            (self.L.flag_dir / ("0000000000000000000000000000%04d.json" % i)).write_text("{}", encoding="utf-8")
        rc, _, err = self.L.launch(ORD, sid=None)
        self.assertEqual(rc, 0, err[:300])

    def test_row07_an_entry_aged_out_prints_one_line(self):
        self.L.arm()
        path = self.entry()
        d = json.loads(path.read_text(encoding="utf-8"))
        old = time.time() - 43201
        for k, v in list(d.items()):
            if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 1e9:
                d[k] = old
        path.write_text(json.dumps(d), encoding="utf-8")
        rc, out, err = self.L.launch(ORD)
        self.assertEqual(rc, 0, err[:300])
        lines = [x for x in out.splitlines() if x.strip()]
        self.assertEqual(len(lines), 1, out)
        self.assertIn("over 12 hours old", lines[0])

    def test_a_session_never_armed_stays_silent(self):
        rc, out, err = self.L.launch(ORD, sid="closing-session-b-0002")
        self.assertEqual((rc, out), (0, ""), err[:300])


if __name__ == "__main__":
    unittest.main()
