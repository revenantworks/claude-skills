#!/usr/bin/env python3
"""Fail-closed tests for heredoc_guard and outbound_text_guard (red-team R16, 2026-12-18).

heredoc_guard refuses hook input it cannot read as a shell command. outbound_text_guard keeps its
off switch (no names list configured) but refuses an outward writer when a configured list is missing
or unreadable, or when the hook itself crashes; every other tool still passes. A crash never blocks
every tool. Each guard ends well inside its registered 30 s timeout on input at the 256 KB cap.

Every case runs the hook as a subprocess with a scratch home, so no real names list is ever read.
The names list is a temp file with a made-up entry. Run:
python -m unittest discover -s scripts -p "test_hooks_fail_closed.py"
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HOOKS = Path(__file__).resolve().parent / "hooks"
HEREDOC = HOOKS / "heredoc_guard.py"
OUTBOUND = HOOKS / "outbound_text_guard.py"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
ENTRY = "Zorvexa"          # a made-up names-list entry, never a real one
PYN = "py" + "thon"        # joined, so the fixture text never reads as a call
BIG = 256_000              # hooklib.BIG, the hooks' length cap
REGISTERED_TIMEOUT = 30    # references/hooks.md install block: both hooks run with "timeout": 30
WELL_INSIDE = REGISTERED_TIMEOUT / 2

# A crash harness: imports the hook's own hooklib, breaks one thing, then runs the hook as __main__.
CRASH_HARNESS = r'''
import builtins, os, runpy, sys
hook, kind = sys.argv[1], sys.argv[2]
names = os.environ.get("WARDEN_NAMES_FILE") or ""
sys.path.insert(0, os.path.dirname(hook))
import hooklib
if kind == "shell_tools":
    class Boom:
        def __contains__(self, item):
            raise RuntimeError("test crash")
        def __iter__(self):
            raise RuntimeError("test crash")
    hooklib.SHELL_TOOLS = Boom()
elif kind == "open_names":
    real_open = builtins.open
    def fake_open(path, *a, **k):
        if names and os.path.abspath(str(path)) == os.path.abspath(names):
            raise RuntimeError("test crash")
        return real_open(path, *a, **k)
    builtins.open = fake_open
sys.argv = [hook]
runpy.run_path(hook, run_name="__main__")
'''


def bash(cmd: str, tool: str = "Bash") -> dict:
    return {"session_id": "s1", "hook_event_name": "PreToolUse", "tool_name": tool,
            "tool_input": {"command": cmd}, "cwd": "."}


def mcp(tool: str, tool_input: dict) -> dict:
    return {"session_id": "s1", "hook_event_name": "PreToolUse", "tool_name": tool,
            "tool_input": tool_input, "cwd": "."}


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="gw-r16-")
        self.tmp = self._tmp.name
        self.home = os.path.join(self.tmp, "home")       # no .warden folder: the default list is absent
        self.state = os.path.join(self.tmp, "state")
        os.makedirs(self.home)
        os.makedirs(self.state)
        self.names = os.path.join(self.tmp, "wordlist.txt")
        Path(self.names).write_text("# test list\n" + ENTRY + "\n", encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def env(self, names: str | None) -> dict:
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("GATEWARDEN_", "RW_MOD_")) and k != "WARDEN_NAMES_FILE"}
        # watch mode: the most lenient; a hard refusal must still exit 2 there.
        env.update({"GATEWARDEN_MODE": "watch", "GATEWARDEN_STATE": self.state,
                    "HOME": self.home, "USERPROFILE": self.home})
        if names is not None:
            env["WARDEN_NAMES_FILE"] = names
        return env

    def run_raw(self, argv: list, data: str, names: str | None = None, timeout: float = 60):
        p = subprocess.run([sys.executable, *argv], input=data, capture_output=True, text=True,
                           encoding="utf-8", env=self.env(names), timeout=timeout, creationflags=NO_WINDOW,
                           cwd=self.tmp)
        return p.returncode, p.stdout, p.stderr

    def run_hook(self, hook: Path, event, names: str | None = None, timeout: float = 60):
        data = event if isinstance(event, str) else json.dumps(event)
        return self.run_raw([str(hook)], data, names, timeout)

    def run_crash(self, kind: str, event: dict, names: str | None = None):
        harness = os.path.join(self.tmp, "crash_harness.py")
        Path(harness).write_text(CRASH_HARNESS, encoding="utf-8")
        return self.run_raw([harness, str(OUTBOUND), kind], json.dumps(event), names)


class HeredocGuardUnreadableTests(Base):
    UNREADABLE = ["not json", "", "{", "[1, 2]", '"a string"', "null", "\x00\x01"]

    def test_unreadable_input_is_refused(self):
        for raw in self.UNREADABLE:
            with self.subTest(raw=raw):
                code, _, err = self.run_hook(HEREDOC, raw)
                self.assertEqual(code, 2, err)
                self.assertIn("could not be read", err)

    def test_shell_call_with_no_readable_command_is_refused(self):
        for ti in ({"command": 5}, {"command": None}, {}, "ls", ["ls"]):
            with self.subTest(tool_input=ti):
                ev = bash("ls")
                ev["tool_input"] = ti
                code, _, err = self.run_hook(HEREDOC, ev)
                self.assertEqual(code, 2, err)
                self.assertIn("could not be read", err)

    def test_neighbours_keep_their_verdict(self):
        self.assertEqual(self.run_hook(HEREDOC, bash("ls"))[0], 0)
        self.assertEqual(self.run_hook(HEREDOC, bash("ls", tool="PowerShell"))[0], 0)
        self.assertEqual(self.run_hook(HEREDOC, {})[0], 0)        # parsed, names no shell tool
        self.assertEqual(self.run_hook(HEREDOC, mcp("Read", {"file_path": "x"}))[0], 0)
        self.assertEqual(self.run_hook(HEREDOC, bash(f"{PYN} -"))[0], 2)
        code, _, err = self.run_hook(HEREDOC, "not json " + PYN + " -")
        self.assertEqual(code, 2, err)
        self.assertIn("standard input", err)                      # the stdin refusal keeps its text


class OutboundMissingListTests(Base):
    WRITERS = [bash("gh pr create --title t --body 'the owner'"),
               bash("gh issue comment 4 --body ok", tool="PowerShell"),
               mcp("mcp__github__create_pull_request", {"owner": "o", "repo": "r", "title": "t", "body": "ok"}),
               mcp("mcp__github-revenantworks__push_files", {"files": [{"path": "a.md", "content": "ok"}]})]
    OTHERS = [bash("ls"), bash("gh pr view 4 --json body"), bash("git status", tool="PowerShell"),
              mcp("mcp__github__get_file_contents", {"path": "x"}), mcp("Read", {"file_path": "x"})]

    def split(self, names: str, word: str):
        for ev in self.WRITERS:
            with self.subTest(writer=ev["tool_name"], names=names):
                code, _, err = self.run_hook(OUTBOUND, ev, names=names)
                self.assertEqual(code, 2, err)
                self.assertIn(word, err)
        for ev in self.OTHERS:
            with self.subTest(other=ev["tool_name"], names=names):
                self.assertEqual(self.run_hook(OUTBOUND, ev, names=names)[0], 0)

    def test_configured_list_missing_refuses_writers_only(self):
        self.split(os.path.join(self.tmp, "absent.txt"), "missing")

    def test_configured_list_unreadable_refuses_writers_only(self):
        self.split(self.tmp, "missing")                            # a folder, not a file
        bad = os.path.join(self.tmp, "bad.txt")
        Path(bad).write_bytes(b"\xff\xfe\xfa not utf-8\n")
        self.split(bad, "missing")

    def test_no_list_configured_stays_off(self):
        for ev in self.WRITERS + self.OTHERS:
            with self.subTest(tool=ev["tool_name"]):
                self.assertEqual(self.run_hook(OUTBOUND, ev, names=None)[0], 0)
        code, out, _ = self.run_hook(OUTBOUND, self.WRITERS[0], names=None)
        self.assertIn("not checked", out)

    def test_configured_list_present_keeps_its_verdicts(self):
        self.assertEqual(self.run_hook(OUTBOUND, self.WRITERS[0], names=self.names)[0], 0)
        hit = bash(f"gh pr create --title t --body 'by {ENTRY}'")
        code, _, err = self.run_hook(OUTBOUND, hit, names=self.names)
        self.assertEqual(code, 2, err)
        self.assertNotIn(ENTRY.lower(), err.lower())

    def test_unreadable_event_split(self):
        self.assertEqual(self.run_hook(OUTBOUND, "not json gh pr create --body x", names=self.names)[0], 2)
        self.assertEqual(self.run_hook(OUTBOUND, "not json mcp__github__create_pull_request",
                                       names=self.names)[0], 2)
        self.assertEqual(self.run_hook(OUTBOUND, "not json", names=self.names)[0], 0)
        self.assertEqual(self.run_hook(OUTBOUND, "not json gh pr view 4", names=self.names)[0], 0)


class OutboundCrashTests(Base):
    def test_crash_refuses_writers_and_allows_the_rest(self):
        for kind in ("shell_tools", "open_names"):
            for ev in OutboundMissingListTests.WRITERS:
                with self.subTest(kind=kind, writer=ev["tool_name"]):
                    code, _, err = self.run_crash(kind, ev, names=self.names)
                    self.assertEqual(code, 2, err)
                    self.assertIn("could not finish", err)
        for ev in OutboundMissingListTests.OTHERS:
            with self.subTest(kind="shell_tools", other=ev["tool_name"]):
                self.assertEqual(self.run_crash("shell_tools", ev, names=self.names)[0], 0)

    def test_harness_without_a_crash_matches_the_hook(self):  # positive control for the harness
        for ev in OutboundMissingListTests.WRITERS + OutboundMissingListTests.OTHERS:
            with self.subTest(tool=ev["tool_name"]):
                self.assertEqual(self.run_crash("none", ev, names=self.names)[0], 0)


class TimingAtTheCapTests(Base):
    """Each guard ends well inside its registered timeout on input at the 256 KB cap, and refuses."""

    def timed(self, hook: Path, event, names: str | None = None):
        start = time.monotonic()
        code, out, err = self.run_hook(hook, event, names=names, timeout=REGISTERED_TIMEOUT)
        return code, err, time.monotonic() - start

    def test_heredoc_guard_at_the_cap(self):
        tail = "\n" + PYN + " -"
        for filler in ("a" * (BIG - len(tail)), ("ab " * BIG)[:BIG - len(tail)]):
            cmd = filler + tail
            self.assertEqual(len(cmd), BIG)
            code, err, secs = self.timed(HEREDOC, bash(cmd))
            print(f"\n  heredoc_guard, {len(cmd)} chars, parsed: exit {code} in {secs:.2f} s", file=sys.stderr)
            self.assertEqual(code, 2, err)
            self.assertLess(secs, WELL_INSIDE)
        code, err, secs = self.timed(HEREDOC, "x" * BIG)
        print(f"  heredoc_guard, {BIG} chars, unreadable: exit {code} in {secs:.2f} s", file=sys.stderr)
        self.assertEqual(code, 2, err)
        self.assertLess(secs, WELL_INSIDE)

    def test_outbound_text_guard_at_the_cap(self):
        head = "gh pr create --title t --body '"
        body = ("word " * BIG)[:BIG - len(head) - len(ENTRY) - 2] + " " + ENTRY + "'"
        cmd = head + body
        self.assertEqual(len(cmd), BIG)
        cases = [("hit, shell", bash(cmd), self.names),
                 ("hit, mcp", mcp("mcp__github__push_files", {"files": [{"path": "a", "content": body}]}),
                  self.names),
                 ("list missing", bash(cmd), os.path.join(self.tmp, "absent.txt")),
                 ("unreadable", "x" * (BIG - 30) + " gh pr create --body x", self.names)]
        for label, ev, names in cases:
            code, err, secs = self.timed(OUTBOUND, ev, names)
            print(f"\n  outbound_text_guard, {label}: exit {code} in {secs:.2f} s", file=sys.stderr)
            self.assertEqual(code, 2, err)
            self.assertLess(secs, WELL_INSIDE)


if __name__ == "__main__":
    unittest.main()
