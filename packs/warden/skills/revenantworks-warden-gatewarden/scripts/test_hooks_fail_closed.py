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

from test_hooks_tokens_audit import REQ, RVM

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


class OddBytesInTheEvent(Base):
    """Every PreToolUse hook as its own process, fed bytes no code page or UTF-8 decoder takes, and signs
    outside ASCII, beside a line it refuses. A hook that loses the event to such a sign must not pass it."""
    # hook: (exit code, tool, tool input). "@@" is where the odd sign goes.
    ROWS = {
        "push_gate": (2, "Bash", {"command": "echo '@@'\ngit push --force origin main"}),
        "hyperv_lock": (2, "Bash", {"command": f"echo '@@'\n{RVM} -Name x"}),
        "golive_block": (2, "Bash", {"command": f"echo '@@'\necho {REQ}"}),
        "heredoc_guard": (2, "Bash", {"command": f"echo '@@'\n{PYN} -"}),
        "outbound_text_guard": (2, "Bash", {"command": f"gh pr create --title '@@' --body {ENTRY}"}),
        "work_guard": (2, "Bash", {"command": "echo '@@'\nsed -i s/a/b/ f.txt"}),
        # fail open, and set to watch: they never stop a call here
        "call_cap": (0, "Bash", {"command": "echo '@@'"}),
        "launch_throttle": (0, "Agent", {"prompt": "@@"}),
        "compact_gate": (0, "Write", {"file_path": "a.txt", "content": "@@"}),
    }
    NOT_PRETOOLUSE = {"ci_stamp", "follow_sweep", "hooklib", "warden_digest", "warden_review"}
    # sign: (its bytes, PYTHONIOENCODING). A set value makes Python's own stdin raise on a bad byte.
    SIGNS = {"a byte that is not UTF-8": (b"\x9d", "utf-8"), "an em dash": (b"\xe2\x80\x94", None)}

    def run_bytes(self, hook: str, tool: str, given: dict, sign: bytes, encoding: str | None):
        event = json.dumps({"session_id": "s1", "hook_event_name": "PreToolUse", "tool_name": tool,
                            "tool_input": given, "cwd": self.tmp}).encode().replace(b"@@", sign)
        env = {k: v for k, v in self.env(self.names).items() if k not in ("PYTHONUTF8", "PYTHONIOENCODING")}
        if encoding:
            env["PYTHONIOENCODING"] = encoding
        p = subprocess.run([sys.executable, str(HOOKS / f"{hook}.py")], input=event, capture_output=True,
                           env=env, cwd=self.tmp, timeout=60, creationflags=NO_WINDOW)
        return p.returncode, p.stderr.decode("utf-8", "replace")

    def test_every_hook_file_has_a_row(self):
        self.assertEqual({p.stem for p in HOOKS.glob("*.py")}, set(self.ROWS) | self.NOT_PRETOOLUSE)

    def test_the_verdict_holds(self):
        for hook, (code, tool, given) in self.ROWS.items():
            for name, (sign, encoding) in self.SIGNS.items():
                with self.subTest(hook=hook, sign=name):
                    got, err = self.run_bytes(hook, tool, given, sign, encoding)
                    self.assertEqual(got, code, err)

    def test_a_private_name_with_an_accent_is_found(self):
        name = "Zorv\u00e9xa"
        Path(self.names).write_text(name + "\n", encoding="utf-8")
        got, err = self.run_bytes("outbound_text_guard", "Bash", {"command": "gh pr create --title t --body @@"},
                                  name.encode(), None)
        self.assertEqual(got, 2, err)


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


# S8-06 harness: breaks one hooklib function, then runs the hook as __main__ (any hook, any kind).
BREAK_HARNESS = r'''
import os, runpy, sys
hook, kind = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.dirname(hook))
import hooklib
def boom(*a, **k):
    raise RuntimeError("test crash")
if kind == "command_of":
    hooklib.command_of = boom
elif kind == "command_of_and_block":
    hooklib.command_of = boom
    hooklib.block = boom
elif kind == "read_event":
    hooklib.read_event = boom
sys.argv = [hook]
runpy.run_path(hook, run_name="__main__")
'''


class CannotDecideTests(Base):
    """S8-06 (closing C7): a missing or broken helper module, or a crash, ends in exit 2 with a reason
    whenever the guard cannot decide. The outbound guard keeps its split where the tool can be told."""

    def lone_copy(self, hook: Path, hooklib_text: str | None) -> str:
        d = os.path.join(self.tmp, "lone_" + hook.stem + ("_bad" if hooklib_text else ""))
        os.makedirs(d, exist_ok=True)
        Path(d, hook.name).write_text(hook.read_text(encoding="utf-8"), encoding="utf-8")
        if hooklib_text is not None:
            Path(d, "hooklib.py").write_text(hooklib_text, encoding="utf-8")
        return os.path.join(d, hook.name)

    def run_break(self, hook: Path, kind: str, event, names: str | None = None):
        harness = os.path.join(self.tmp, "break_harness.py")
        Path(harness).write_text(BREAK_HARNESS, encoding="utf-8")
        data = event if isinstance(event, str) else json.dumps(event)
        return self.run_raw([harness, str(hook), kind], data, names)

    def test_heredoc_without_hooklib_refuses(self):  # S8 rows H13 (stdin) and a plain call
        lone = self.lone_copy(HEREDOC, None)
        for cmd in (f"{PYN} -", "ls"):
            with self.subTest(cmd=cmd):
                code, _, err = self.run_raw([lone], json.dumps(bash(cmd)))
                self.assertEqual(code, 2, err)
                self.assertIn("could not", err)

    def test_heredoc_with_broken_hooklib_refuses(self):
        lone = self.lone_copy(HEREDOC, "def broken(:\n")
        code, _, err = self.run_raw([lone], json.dumps(bash(f"{PYN} -")))
        self.assertEqual(code, 2, err)

    def test_heredoc_crash_mid_check_refuses(self):  # S8 rows H14 (stdin) and H15 (plain ls)
        for kind in ("command_of", "command_of_and_block"):
            for cmd in (f"{PYN} -", "ls"):
                with self.subTest(kind=kind, cmd=cmd):
                    code, _, err = self.run_break(HEREDOC, kind, bash(cmd))
                    self.assertEqual(code, 2, err)

    def test_outbound_without_hooklib_keeps_the_split(self):  # S8 row O65
        for text in (None, "def broken(:\n"):                    # missing (O65), syntax error (O66)
            lone = self.lone_copy(OUTBOUND, text)
            for ev in OutboundMissingListTests.WRITERS:
                with self.subTest(hooklib=bool(text), writer=ev["tool_name"]):
                    code, _, err = self.run_raw([lone], json.dumps(ev), names=self.names)
                    self.assertEqual(code, 2, err)
                    self.assertIn("could not", err)
            for ev in OutboundMissingListTests.OTHERS:
                with self.subTest(hooklib=bool(text), other=ev["tool_name"]):
                    self.assertEqual(self.run_raw([lone], json.dumps(ev), names=self.names)[0], 0)
            with self.subTest(hooklib=bool(text), raw="unreadable writer"):
                self.assertEqual(self.run_raw([lone], "not json gh pr create --body x", names=self.names)[0], 2)

    def test_outbound_crash_where_the_tool_cannot_be_told_refuses(self):
        for ev in (OutboundMissingListTests.WRITERS[0], OutboundMissingListTests.OTHERS[0]):
            with self.subTest(tool=ev["tool_name"]):
                code, _, err = self.run_break(OUTBOUND, "read_event", ev, names=self.names)
                self.assertEqual(code, 2, err)

    def test_outbound_crash_with_block_broken_still_refuses_a_writer(self):
        code, _, err = self.run_break(OUTBOUND, "command_of_and_block", OutboundMissingListTests.WRITERS[0],
                                      names=self.names)
        self.assertEqual(code, 2, err)
        self.assertEqual(self.run_break(OUTBOUND, "command_of_and_block", bash("ls"), names=self.names)[0], 0)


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


class NoSwitchTests(Base):
    """A leftover `RW_MOD_<ID>=1` in the environment switches no hook off (audit A6b-24)."""

    def env(self, names: str | None) -> dict:
        return {**super().env(names), **{f"RW_MOD_{m}": "1" for m in ("W1", "W2", "L2", "F3B")}}

    def test_the_hook_still_refuses(self):
        push = "git pu" + "sh --force origin main"
        for hook, cmd in (("push_gate.py", push), ("heredoc_guard.py", "tail -f x.log")):
            with self.subTest(hook=hook):
                code, _, err = self.run_hook(HOOKS / hook, bash(cmd))
                self.assertEqual(code, 2, err)
                self.assertIn("refused", err)

    def test_no_hook_reads_the_switch(self):
        hooks = sorted(HOOKS.glob("*.py"))
        self.assertTrue(hooks)
        for hook in hooks:
            with self.subTest(hook=hook.name):
                self.assertNotIn("RW_MOD_", hook.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
