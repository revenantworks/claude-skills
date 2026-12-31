#!/usr/bin/env python3
"""What a hook shows and stores about a file. Stdlib only.

- A program file too large to read passes when it only prints its version; with other words the reader says
  that it could not read it.
- A file-tool event carries a keyed fingerprint of its normalised path, never the path.

Run: python -m unittest test_hooks_word_edges
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOOKS = HERE / "hooks"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HOOKS))
import hooklib as hl  # noqa: E402
from _scratch import force_rmtree  # noqa: E402

PY = sys.executable
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class HookRun(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="gw-edges-")

    def tearDown(self):
        force_rmtree(self.tmp)

    def run_hook(self, name: str, cmd: str, tool: str = "Bash") -> tuple[int, str]:
        env = {k: v for k, v in os.environ.items() if not k.startswith("GATEWARDEN_")}
        env.update({"GATEWARDEN_MODE": "guard", "GATEWARDEN_STATE": os.path.join(self.tmp, "state")})
        ev = {"session_id": "s1", "hook_event_name": "PreToolUse", "tool_name": tool,
              "tool_input": {"command": cmd}, "cwd": self.tmp}
        p = subprocess.run([PY, str(HOOKS / name)], input=json.dumps(ev), capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=120, creationflags=NO_WINDOW)
        return p.returncode, p.stderr

    def expect(self, code: int, name: str, cmds: list[str], tool: str = "Bash") -> None:
        for cmd in cmds:
            got, err = self.run_hook(name, cmd, tool)
            self.assertEqual(got, code, f"{name} {tool}: {cmd!r}: {err}")


class ProgramFileVersion(HookRun):
    """A program file over the script limit, looked at and then asked for its version."""

    def setUp(self):
        super().setUp()
        size = 9 * 1024 * 1024
        for name, head in (("node.exe", b"MZ"), ("python.exe", b"MZ"), ("big.exe", b"MZ"), ("py.exe", b"# "),
                           ("big.js", b"//"), ("big.sh", b"# ")):
            Path(self.tmp, name).write_bytes(head + b"x" * size)

    def test_a_program_that_prints_its_version_passes(self):
        for hook in ("push_gate.py",):
            self.expect(0, hook, ["head -c 2 node.exe; ./node.exe --version", "head -c 2 python.exe && ./python.exe --help",
                                  "ls -l big.exe; ./big.exe --version"])
            self.expect(0, hook, ["Get-Content node.exe -TotalCount 1; .\\node.exe --version"], tool="PowerShell")

    def unread(self, cmd: str) -> bool:
        """Whether the shared reader reports text it could not read; each hook decides what that means for it."""
        out = hl.expand(cmd, self.tmp)
        return bool(out.unread or out.unread_code or out.opaque or out.hidden_runs)

    def test_the_reader_reports_what_it_could_not_read(self):
        same_program = [f"head -c 2 node.exe; {run}" for run in (
            "./node.exe", "./node.exe --version -", "./node.exe -v", "./node.exe big.js --version", "node --help",
            "./node.exe - --version", "cat node.exe | ./node.exe --version")]
        text_script = ["head -c 2 py.exe; ./py.exe --version", "./big.sh --version", "bash big.sh --version",
                       "node big.js --version", "bash big.exe --version", "head -c 2 big.js; ./node_gone.exe; node"]
        written = ["cp py.exe node.exe; head -c 2 node.exe; ./node.exe --version",
                   "cp python.exe node.exe; head -c 2 node.exe; ./node.exe --version"]
        for cmd in same_program + text_script + written:
            with self.subTest(cmd):
                self.assertTrue(self.unread(cmd))
        self.assertFalse(self.unread("head -c 2 node.exe; ./node.exe --version"))

    def test_a_shell_script_too_large_to_read_is_refused(self):
        self.expect(2, "push_gate.py", ["./big.sh --version", "bash big.sh --version"])


class FileToolFingerprint(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gw-edges-fp-"))
        self._env = {k: os.environ.get(k) for k in ("GATEWARDEN_STATE", "GATEWARDEN_EVENTS")}
        os.environ.pop("GATEWARDEN_EVENTS", None)
        os.environ["GATEWARDEN_STATE"] = str(self.tmp / "state")
        self._event = dict(hl._EVENT)

    def tearDown(self):
        hl._EVENT.clear()
        hl._EVENT.update(self._event)
        for k, v in self._env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        force_rmtree(self.tmp)

    def use(self, path: str, tool: str = "Write", key: str = "file_path") -> None:
        hl._EVENT.clear()
        hl._EVENT.update({"tool_name": tool, "tool_input": {key: path, "content": "x"},
                          "session_id": "sess-1", "cwd": str(self.tmp)})

    def logged(self) -> dict:
        hl.log_event("work_guard", "watch", "logged", "work_guard: test", False)
        rows = Path(hl.events_path()).read_text(encoding="utf-8").splitlines()
        return json.loads(rows[-1])

    def test_file_tool_event_has_a_fingerprint_that_is_not_the_path(self):
        path = str(self.tmp / "work" / "findings.md")
        self.use(path)
        row = self.logged()
        self.assertTrue(row["fingerprint"])
        self.assertNotIn("findings", row["fingerprint"])
        self.assertNotIn(path, json.dumps(row))
        self.assertEqual(row["fingerprint_alg"], hl.KEYED_ALGORITHM)

    def test_two_paths_give_two_fingerprints(self):
        self.use(str(self.tmp / "a.md"))
        first = self.logged()["fingerprint"]
        self.use(str(self.tmp / "b.md"))
        second = self.logged()["fingerprint"]
        self.assertNotEqual(first, second)

    def test_one_file_spelt_two_ways_gives_one_fingerprint(self):
        self.use(str(self.tmp / "sub" / ".." / "a.md"))
        first = self.logged()["fingerprint"]
        self.use("a.md")
        self.assertEqual(self.logged()["fingerprint"], first)

    def test_notebook_path_counts(self):
        self.use(str(self.tmp / "n.ipynb"), tool="NotebookEdit", key="notebook_path")
        self.assertTrue(self.logged()["fingerprint"])

    def test_a_path_and_the_same_text_as_a_command_differ(self):
        path = str(self.tmp / "a.md")
        self.use(path)
        self.assertNotEqual(self.logged()["fingerprint"], hl.command_fingerprint(path))

    def test_nudge_once_per_file(self):
        self.use(str(self.tmp / "a.md"))
        hl.log_event("work_guard", "nudge", "nudged", "work_guard: test", False)
        self.assertTrue(hl._nudged_before("work_guard"))
        self.use(str(self.tmp / "b.md"))
        self.assertFalse(hl._nudged_before("work_guard"))


if __name__ == "__main__":
    unittest.main()
