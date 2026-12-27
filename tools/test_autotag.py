"""Tests for tools/autotag.py: which pack tags it makes, which it refuses, and where it puts them."""
from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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


def run(name: str, conclusion: str = "success", status: str = "completed", number: int = 1, **over) -> dict:
    return {"workflowName": name, "status": status, "conclusion": conclusion, "event": "push",
            "headBranch": "main", "databaseId": number, **over}


class RunGateTests(unittest.TestCase):
    """No tag before the commit's own CI runs are green."""

    def gate(self, *answers, pack="scribe", wait=True):
        """gate_problem over a list of answers, one per look; the last one repeats."""
        self.now, self.looks = 0.0, 0

        def runs_on(sha):
            self.assertEqual(sha, "abc")
            got = answers[min(self.looks, len(answers) - 1)]
            self.looks += 1
            if isinstance(got, Exception):
                raise got
            return got

        def sleep(seconds):
            self.now += seconds

        return autotag.gate_problem(pack, "abc", wait=wait, runs_on=runs_on, sleep=sleep, clock=lambda: self.now)

    def test_green_runs_pass(self):
        self.assertIsNone(self.gate([run("pack-ci"), run("pii-scan")]))
        self.assertEqual(self.looks, 1)

    def test_a_red_or_cancelled_run_is_refused_at_once(self):
        for bad in ("failure", "cancelled", "timed_out", "skipped", ""):
            why = self.gate([run("pack-ci"), run("pii-scan", bad)])
            self.assertIn("pii-scan", why)
            self.assertEqual(self.looks, 1)

    def test_warden_needs_its_own_suite(self):
        both = [run("pack-ci"), run("pii-scan")]
        self.assertIn("warden-ci", self.gate(both, pack="warden"))
        self.assertIn("warden-ci", self.gate([*both, run("warden-ci", "failure")], pack="warden"))
        self.assertIsNone(self.gate([*both, run("warden-ci")], pack="warden"))

    def test_a_red_run_of_another_workflow_does_not_count(self):
        self.assertIsNone(self.gate([run("pack-ci"), run("pii-scan"), run("shell-evals", "failure")]))

    def test_it_waits_for_a_run_that_is_not_finished(self):
        going = [run("pack-ci"), run("pii-scan", "", "in_progress")]
        self.assertIsNone(self.gate(going, going, [run("pack-ci"), run("pii-scan")]))
        self.assertEqual(self.looks, 3)

    def test_it_waits_for_a_run_that_has_not_started(self):
        self.assertIsNone(self.gate([run("pack-ci")], [run("pack-ci"), run("pii-scan")]))

    def test_a_run_that_never_starts_or_never_ends_is_refused(self):
        self.assertIn("no run", self.gate([run("pack-ci")]))
        self.assertLessEqual(self.now, autotag.START_WAIT + autotag.POLL)
        self.assertIn("not finished", self.gate([run("pack-ci"), run("pii-scan", "", "queued")]))
        self.assertLessEqual(self.now, autotag.RUN_WAIT + autotag.POLL)

    def test_only_a_push_run_on_main_counts(self):
        for over in ({"event": "workflow_dispatch"}, {"headBranch": "other"}):
            self.assertIn("no run", self.gate([run("pack-ci"), run("pii-scan", **over)]))

    def test_the_newest_run_of_a_workflow_decides(self):
        old_red = [run("pack-ci"), run("pii-scan", "failure", number=1), run("pii-scan", number=2)]
        self.assertIsNone(self.gate(old_red))
        new_red = [run("pack-ci"), run("pii-scan", number=1), run("pii-scan", "failure", number=2)]
        self.assertIn("pii-scan", self.gate(new_red))

    def test_an_unreadable_answer_is_refused(self):
        for err in (OSError("no gh"), ValueError("not json"), subprocess.CalledProcessError(1, "gh")):
            self.assertIn("cannot read", self.gate(err))
        self.assertIsNone(self.gate(OSError("once"), [run("pack-ci"), run("pii-scan")]))

    def test_a_dry_run_looks_once(self):
        self.assertIn("not finished", self.gate([run("pack-ci"), run("pii-scan", "", "queued")], wait=False))
        self.assertEqual((self.looks, self.now), (1, 0.0))


class MainGateTests(unittest.TestCase):
    """main() asks about the commit it will tag, and a refusal writes no tag."""

    def main(self, problem):
        asked, calls = [], []

        def gate(pack, sha, **kw):
            asked.append((pack, sha, kw.get("wait")))
            return problem if pack == "scribe" else None

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".claude-plugin").mkdir()
            (root / autotag.MARKETPLACE).write_text(json.dumps(MARKET), encoding="utf-8")
            (root / "CHANGELOG.md").write_text(READY + "\n## [warden-v1.4.0]\n\n- x\n", encoding="utf-8")
            with mock.patch.multiple(autotag, ROOT=root, remote_tags=set, gate_problem=gate,
                                     bump_commit=lambda pack, ver: f"{pack}-bump",
                                     git=lambda *a: calls.append(a) or ""), \
                    mock.patch.object(sys, "argv", ["autotag.py", "--apply"]), \
                    mock.patch.dict("os.environ", {"GITHUB_OUTPUT": str(root / "out")}), \
                    contextlib.redirect_stdout(io.StringIO()) as out:
                code = autotag.main()
            return code, asked, calls, out.getvalue(), (root / "out").read_text(encoding="utf-8")

    def test_a_refused_commit_gets_no_tag_and_the_next_pack_still_does(self):
        code, asked, calls, out, outputs = self.main("pii-scan ended failure")
        self.assertEqual(code, 1)
        self.assertEqual(asked, [("scribe", "scribe-bump", True), ("warden", "warden-bump", True)])
        self.assertFalse([c for c in calls if any("scribe" in a for a in c)], calls)
        self.assertIn(("push", "origin", "refs/tags/warden-v1.4.0"), calls)
        self.assertIn("refused  scribe-v1.7.1", out)
        self.assertEqual(outputs, "tags=warden-v1.4.0\n")

    def test_green_commits_are_tagged(self):
        code, _, calls, _, outputs = self.main(None)
        self.assertEqual(code, 0)
        self.assertIn(("tag", "-a", "scribe-v1.7.1", "scribe-bump", "-m", "scribe 1.7.1"), calls)
        self.assertEqual(outputs, "tags=scribe-v1.7.1 warden-v1.4.0\n")


if __name__ == "__main__":
    unittest.main()
