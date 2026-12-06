#!/usr/bin/env python3
"""Tests for the hooks' command fingerprints in the event log. Stdlib only.

The event log holds a fingerprint of the command, never its text. An unkeyed sha256 lets anyone
hash a guessed command and compare, so the fingerprint is HMAC-SHA-256 under the hooks' own
per-install key, and the row names its algorithm. Rows written before the change (no algorithm
field, unkeyed sha256) are still read, so a nudge already given is not given again.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "hooks"))
import hooklib as hl  # noqa: E402
from _scratch import force_rmtree  # noqa: E402

CMD = "git status --short"
RULE = "push_gate.main"
SESSION = "sess-abc-123"


def unkeyed(cmd: str) -> str:
    return hashlib.sha256(cmd.encode("utf-8", "replace")).hexdigest()[:12]


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gw-fp-"))
        self._env = {k: os.environ.get(k) for k in ("GATEWARDEN_STATE", "GATEWARDEN_EVENTS")}
        os.environ.pop("GATEWARDEN_EVENTS", None)
        self.use_state("a")
        self._event = dict(hl._EVENT)
        hl._EVENT.clear()
        hl._EVENT.update({"tool_name": "Bash", "tool_input": {"command": CMD}, "session_id": SESSION,
                          "cwd": str(self.tmp)})

    def tearDown(self):
        hl._EVENT.clear()
        hl._EVENT.update(self._event)
        for k, v in self._env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        force_rmtree(self.tmp)

    def use_state(self, name: str) -> Path:
        state = self.tmp / name
        state.mkdir(exist_ok=True)
        self.assertTrue(str(state.resolve()).startswith(str(self.tmp.resolve())))
        os.environ["GATEWARDEN_STATE"] = str(state)
        return state

    def rows(self) -> list[dict]:
        p = Path(hl.events_path())
        return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


class KeyedFingerprintTests(Base):
    def test_logged_fingerprint_is_keyed_not_unkeyed_sha256(self):
        hl.log_event(RULE, "nudge", "logged", "reason", False)
        row = self.rows()[-1]
        self.assertNotEqual(row["fingerprint"], unkeyed(CMD))
        self.assertEqual(row["fingerprint"], hl.keyed(hl.hooks_key(), CMD))
        self.assertEqual(row["fingerprint_alg"], hl.KEYED_ALGORITHM)
        self.assertNotIn(CMD, json.dumps(row))

    def test_key_is_stable_on_one_install(self):
        self.assertEqual(hl.command_fingerprint(CMD), hl.command_fingerprint(CMD))
        key_file = Path(hl.hooks_key_path())
        self.assertTrue(key_file.exists())
        self.assertGreaterEqual(len(key_file.read_text(encoding="utf-8").strip()), 64)

    def test_two_installs_give_different_fingerprints(self):
        first = hl.command_fingerprint(CMD)
        self.use_state("b")
        second = hl.command_fingerprint(CMD)
        self.assertNotEqual(first, second)
        self.assertNotEqual(second, unkeyed(CMD))

    def test_empty_command_has_no_fingerprint(self):
        self.assertEqual(hl.command_fingerprint(""), "")

    def test_new_nudge_row_is_read_back(self):
        hl.log_event(RULE, "nudge", "nudged", "reason", False)
        self.assertTrue(hl._nudged_before(RULE))

    def test_old_stored_unkeyed_row_still_matches(self):
        path = Path(hl.events_path())
        old = {"at": 1.0, "hook": "push_gate", "rule": RULE, "mode": "nudge", "outcome": "nudged",
               "hard": False, "tool": "Bash", "where": "x", "fingerprint": unkeyed(CMD),
               "session": SESSION[:12], "reason": "reason"}
        path.write_text(json.dumps(old) + "\n", encoding="utf-8")
        self.assertTrue(hl._nudged_before(RULE))

    def test_old_row_for_another_command_does_not_match(self):
        path = Path(hl.events_path())
        old = {"rule": RULE, "outcome": "nudged", "fingerprint": unkeyed("other command"),
               "session": SESSION[:12]}
        path.write_text(json.dumps(old) + "\n", encoding="utf-8")
        self.assertFalse(hl._nudged_before(RULE))

    def test_keyed_row_never_matches_through_the_unkeyed_path(self):
        path = Path(hl.events_path())
        forged = {"rule": RULE, "outcome": "nudged", "fingerprint": unkeyed(CMD),
                  "fingerprint_alg": hl.KEYED_ALGORITHM, "session": SESSION[:12]}
        path.write_text(json.dumps(forged) + "\n", encoding="utf-8")
        self.assertFalse(hl._nudged_before(RULE))


if __name__ == "__main__":
    unittest.main()
