#!/usr/bin/env python3
"""Tests for outbound_text_guard.py (observation 0561). Stdlib unittest; the hook runs as a
subprocess with a JSON event on stdin, and the names list is a temp file with a made-up entry.

Run: python -m unittest discover -s scripts -p "test_*.py"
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

HOOK = Path(__file__).resolve().parent / "hooks" / "outbound_text_guard.py"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
ENTRY = "Zorvexa"   # a made-up names-list entry, never a real one


class OutboundTextGuardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="gw-otg-")
        self.names = os.path.join(self.tmp.name, "wordlist.txt")
        Path(self.names).write_text("# test list\n" + ENTRY + "\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def run_hook(self, tool, tool_input, names=True):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GATEWARDEN_")}
        env.update({"GATEWARDEN_MODE": "watch", "GATEWARDEN_STATE": self.tmp.name,
                    "WARDEN_NAMES_FILE": self.names if names else os.path.join(self.tmp.name, "absent.txt")})
        ev = {"session_id": "s1", "hook_event_name": "PreToolUse", "tool_name": tool,
              "tool_input": tool_input, "cwd": self.tmp.name}
        p = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(ev), capture_output=True,
                           text=True, encoding="utf-8", env=env, timeout=60, creationflags=NO_WINDOW)
        return p.returncode, p.stdout, p.stderr

    def test_pr_body_with_entry_is_refused_in_any_mode(self):
        code, _, err = self.run_hook("Bash", {"command": f'gh pr create --title t --body "by {ENTRY.lower()}"'})
        self.assertEqual(code, 2)
        self.assertNotIn(ENTRY.lower(), err.lower())   # the refusal never prints the entry

    def test_heredoc_body_is_read(self):
        cmd = f"gh pr comment 4 --body-file - <<'EOF'\nthanks {ENTRY}\nEOF"
        self.assertEqual(self.run_hook("Bash", {"command": cmd})[0], 2)

    def test_body_file_is_read(self):
        Path(self.tmp.name, "body.md").write_text(f"Requested by {ENTRY}\n", encoding="utf-8")
        self.assertEqual(self.run_hook("Bash", {"command": "gh pr create --title t --body-file body.md"})[0], 2)

    def test_clean_pr_and_other_commands_pass(self):
        self.assertEqual(self.run_hook("Bash", {"command": "gh pr create --title t --body 'the owner'"})[0], 0)
        self.assertEqual(self.run_hook("Bash", {"command": f"grep -rn {ENTRY} notes.md"})[0], 0)
        self.assertEqual(self.run_hook("Bash", {"command": f"gh pr view 4 --json body # {ENTRY}"})[0], 0)

    def test_word_boundary(self):
        self.assertEqual(self.run_hook("Bash", {"command": f"gh issue create --body x{ENTRY}y"})[0], 0)

    def test_mcp_writer_is_checked(self):
        code, _, _ = self.run_hook("mcp__github__create_pull_request",
                                   {"owner": "o", "repo": "r", "title": "t", "body": f"cc {ENTRY}"})
        self.assertEqual(code, 2)
        code, _, _ = self.run_hook("mcp__github-revenantworks__push_files",
                                   {"files": [{"path": "a.md", "content": f"{ENTRY} wrote this"}]})
        self.assertEqual(code, 2)
        self.assertEqual(self.run_hook("mcp__github__get_file_contents", {"path": ENTRY})[0], 0)

    def test_missing_list_allows_with_a_warning(self):  # R16: a configured list that is missing refuses writers
        code, _, err = self.run_hook("Bash", {"command": f"gh pr create --body {ENTRY}"}, names=False)
        self.assertEqual(code, 2, err)
        self.assertIn("configured names list", err)
        self.assertIn("missing", err)
        self.assertEqual(self.run_hook("Bash", {"command": "ls"}, names=False)[0], 0)


class NamesListStateTests(unittest.TestCase):
    """S8-07 part (closing C8): an empty, comment-only or BOM-led configured list, and a large list.
    Every list here is a temp file of made-up entries."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="gw-otg-list-")

    def tearDown(self):
        self.tmp.cleanup()

    def list_file(self, name: str, text: str, encoding: str = "utf-8") -> str:
        path = os.path.join(self.tmp.name, name)
        Path(path).write_text(text, encoding=encoding)
        return path

    def run_hook(self, names: str, tool: str, tool_input, timeout: float = 60):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GATEWARDEN_")}
        env.update({"GATEWARDEN_MODE": "watch", "GATEWARDEN_STATE": self.tmp.name, "WARDEN_NAMES_FILE": names})
        ev = {"session_id": "s1", "hook_event_name": "PreToolUse", "tool_name": tool,
              "tool_input": tool_input, "cwd": self.tmp.name}
        try:
            p = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(ev), capture_output=True,
                               text=True, encoding="utf-8", env=env, timeout=timeout, creationflags=NO_WINDOW)
        except subprocess.TimeoutExpired:
            self.fail(f"hook ran past {timeout} s")
        return p.returncode, p.stdout, p.stderr

    def test_configured_list_with_no_entries_refuses_writers_only(self):  # S8 rows O07 (empty), O08 (comments)
        for label, text in (("empty", ""), ("comments only", f"# {ENTRY}\n# another\n"), ("blank lines", "\n  \n")):
            names = self.list_file(label.replace(" ", "_") + ".txt", text)
            with self.subTest(list=label):
                code, _, err = self.run_hook(names, "Bash", {"command": "gh pr create --title t --body ok"})
                self.assertEqual(code, 2, err)
                self.assertIn("no entries", err)
                code, _, err = self.run_hook(names, "mcp__github__create_pull_request", {"body": "ok"})
                self.assertEqual(code, 2, err)
                self.assertEqual(self.run_hook(names, "Bash", {"command": "ls"})[0], 0)
                self.assertEqual(self.run_hook(names, "Read", {"file_path": "x"})[0], 0)

    def test_byte_order_mark_is_stripped(self):  # S8 row O09
        names = self.list_file("bom.txt", ENTRY + "\n", encoding="utf-8-sig")
        code, _, err = self.run_hook(names, "Bash", {"command": f"gh pr create --title t --body 'by {ENTRY}'"})
        self.assertEqual(code, 2, err)
        self.assertNotIn(ENTRY.lower(), err.lower())
        self.assertEqual(self.run_hook(names, "Bash", {"command": "gh pr create --title t --body ok"})[0], 0)

    def test_many_entries_keep_the_whole_word_rule(self):
        names = self.list_file("many.txt", f"Zor\n{ENTRY}\n{ENTRY} Lin\na.b\nzq-handle\n")
        refused = [f"by {ENTRY}.", f"by {ENTRY.upper()}", f"by {ENTRY} Lindo", "ZOR wrote", "x a.b y",
                   "zq-handle/fix", f"({ENTRY})"]
        allowed = [f"by x{ENTRY}y", "by Zorv", "x a-b y", "zq-handles", "by Zor9", "Lin only"]
        for text in refused:
            with self.subTest(refused=text):
                self.assertEqual(self.run_hook(names, "mcp__github__add_issue_comment", {"body": text})[0], 2)
        for text in allowed:
            with self.subTest(allowed=text):
                self.assertEqual(self.run_hook(names, "mcp__github__add_issue_comment", {"body": text})[0], 0)

    def test_large_list_is_one_pass(self):  # S8 row O69: 5,000 entries, 1 MB command, under 5 s
        names = self.list_file("large.txt", "".join(f"decoy name {i}\n" for i in range(5000)) + ENTRY + "\n")
        for label, tail, want in (("hit", ENTRY, 2), ("clean", "the owner", 0)):
            cmd = 'gh pr create --body "' + "lorem ipsum " * 85000 + tail + '"'
            start = time.monotonic()
            code, _, err = self.run_hook(names, "Bash", {"command": cmd}, timeout=30)
            secs = time.monotonic() - start
            print(f"\n  outbound_text_guard, 5000-entry list, {label}: exit {code} in {secs:.2f} s", file=sys.stderr)
            self.assertEqual(code, want, err)
            self.assertLess(secs, 5)


if __name__ == "__main__":
    unittest.main()
