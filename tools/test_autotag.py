"""Tests for tools/autotag.py: which pack tags it makes, which it refuses, and where it puts them."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import autotag  # noqa: E402

MARKET = {"plugins": [
    {"name": "scribe", "source": "./packs/scribe", "version": "1.7.1"},
    {"name": "warden", "source": "./packs/warden", "version": "1.4.0"},
    {"name": "pacewright", "source": "./featured/pacewright", "version": "1.1.1"},
    {"name": "vigil", "source": "./mods/vigil", "version": "1.0.8"},
]}

READY = """# Changelog

## [scribe-v1.7.1] - 2026-12-10

### Changed

- filmscribe 1.5.1: a second voice pass.

## [scribe-v1.7.0] - 2026-12-10

- older
"""


class PlanTests(unittest.TestCase):
    def test_only_packs_are_tagged(self):
        self.assertEqual(autotag.pack_versions(MARKET), {"scribe": "1.7.1", "warden": "1.4.0"})

    def test_existing_tag_is_skipped(self):
        make, refused = autotag.plan({"warden": "1.4.0"}, {"warden-v1.4.0"}, READY)
        self.assertEqual((make, refused), ([], []))

    def test_written_entry_is_tagged(self):
        make, refused = autotag.plan({"scribe": "1.7.1"}, set(), READY)
        self.assertEqual((make, refused), (["scribe-v1.7.1"], []))

    def test_missing_entry_is_refused(self):
        make, refused = autotag.plan({"warden": "1.5.0"}, set(), READY)
        self.assertEqual(make, [])
        self.assertIn("no '## [warden-v1.5.0]' entry", refused[0])

    def test_fill_in_is_refused(self):
        log = READY.replace("- filmscribe 1.5.1: a second voice pass.", "- (fill in)")
        self.assertIn("(fill in)", autotag.changelog_problem(log, "scribe-v1.7.1"))

    def test_fill_in_in_an_older_entry_does_not_count(self):
        log = READY.replace("- older", "- (fill in)")
        self.assertIsNone(autotag.changelog_problem(log, "scribe-v1.7.1"))

    def test_empty_entry_is_refused(self):
        log = "## [scribe-v1.7.1] - 2026-12-10\n\n## [scribe-v1.7.0]\n\n- x\n"
        self.assertIn("no items", autotag.changelog_problem(log, "scribe-v1.7.1"))

    def test_breaking_needs_migrate(self):
        log = READY.replace("### Changed", "### Breaking\n\n- a renamed flag.\n\n### Changed")
        self.assertIn("Migrate:", autotag.changelog_problem(log, "scribe-v1.7.1"))
        ok = log.replace("- a renamed flag.", "- a renamed flag. Migrate: use --new.")
        self.assertIsNone(autotag.changelog_problem(ok, "scribe-v1.7.1"))


class BumpCommitTests(unittest.TestCase):
    """The tag goes on the first-parent commit that set the version, not on HEAD."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.run_git("init", "-q", "-b", "main")
        self.run_git("config", "user.email", "test@example.invalid")
        self.run_git("config", "user.name", "test")
        (self.repo / ".claude-plugin").mkdir()

    def run_git(self, *args: str) -> str:
        return subprocess.run(["git", *args], cwd=self.repo, check=True,
                              capture_output=True, text=True).stdout.strip()

    def commit(self, version: str, msg: str) -> str:
        data = {"plugins": [{"name": "scribe", "source": "./packs/scribe", "version": version}]}
        (self.repo / autotag.MARKETPLACE).write_text(json.dumps(data), encoding="utf-8")
        (self.repo / "note.txt").write_text(msg, encoding="utf-8")
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "-m", msg)
        return self.run_git("rev-parse", "HEAD")

    def bump(self, version: str) -> str:
        old = autotag.ROOT
        autotag.ROOT = self.repo
        try:
            return autotag.bump_commit("scribe", version)
        finally:
            autotag.ROOT = old

    def test_tags_the_commit_that_set_the_version(self):
        self.commit("1.7.0", "one")
        bump = self.commit("1.7.1", "bump")
        (self.repo / "note.txt").write_text("later", encoding="utf-8")
        self.run_git("commit", "-q", "-am", "later, no marketplace change")
        self.assertEqual(self.bump("1.7.1"), bump)

    def test_a_later_edit_keeping_the_version_does_not_move_the_tag(self):
        self.commit("1.7.0", "one")
        bump = self.commit("1.7.1", "bump")
        data = {"plugins": [{"name": "scribe", "source": "./packs/scribe", "version": "1.7.1",
                             "description": "edited"}]}
        (self.repo / autotag.MARKETPLACE).write_text(json.dumps(data), encoding="utf-8")
        self.run_git("commit", "-q", "-am", "description edit")
        self.assertEqual(self.bump("1.7.1"), bump)


if __name__ == "__main__":
    unittest.main()
