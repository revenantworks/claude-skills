"""release.py stages its own paths only: a file outside the release stops the run before step 1.

Step 6 used to run `git add -A`, so any stray file in the clone rode into a public release commit.
Fixture repos only.
"""
import io
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release  # noqa: E402
from test_release_tags import git, remove_tree  # noqa: E402

CHART = "docs/assets/skills-per-pack-dark.svg"


class ReleaseStageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="rel-stage-"))
        self.addCleanup(remove_tree, self.tmp)
        git(self.tmp, "init", "-q", "-b", "main")
        for rel in ("packs/acme/a.md", "packs/other/b.md", "featured/a/x.md", "CHANGELOG.md", "README.md",
                    ".claude-plugin/marketplace.json", CHART):
            self.write(rel, "one\n")
        git(self.tmp, "add", "-A")
        git(self.tmp, "commit", "-q", "-m", "base")

    def write(self, rel, text):
        p = self.tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def staged(self):
        return git(self.tmp, "diff", "--cached", "--name-only", "--no-renames").split("\n")

    def test_the_release_s_own_paths_are_not_strays(self):
        own = ["packs/acme/a.md", "packs/acme/new file.md", "featured/a/x.md", "CHANGELOG.md",
               ".claude-plugin/marketplace.json", CHART]
        for rel in own:
            self.write(rel, "two\n")
        self.assertEqual(release.strays(["acme"], cwd=self.tmp), [])
        release.stage(["acme"], cwd=self.tmp)
        self.assertEqual(sorted(self.staged()), sorted(own))

    def test_every_other_path_is_a_stray(self):
        self.write("packs/other/b.md", "two\n")        # a pack this release does not name
        self.write("notes/private draft.txt", "x\n")   # untracked, with a space, in a new folder
        self.write("packs/acme-two/c.md", "x\n")       # shares a prefix with the named pack
        (self.tmp / "README.md").unlink()
        self.write("CHANGELOG.md", "two\n")
        self.assertEqual(sorted(release.strays(["acme"], cwd=self.tmp)),
                         ["README.md", "notes/private draft.txt", "packs/acme-two/c.md", "packs/other/b.md"])

    def test_a_rename_out_of_the_release_counts_both_names(self):
        git(self.tmp, "mv", "packs/other/b.md", "packs/acme/b.md")
        self.assertEqual(release.strays(["acme"], cwd=self.tmp), ["packs/other/b.md"])

    def test_a_deleted_file_is_staged(self):
        (self.tmp / "packs/acme/a.md").unlink()
        release.stage(["acme"], cwd=self.tmp)
        self.assertEqual(self.staged(), ["packs/acme/a.md"])

    def test_nothing_changed_stages_nothing(self):
        release.stage(["acme"], cwd=self.tmp)
        self.assertEqual(self.staged(), [""])

    def run_with_history(self, fails):
        """The whole loop with every command recorded, none run; returns the calls in order."""
        calls = []

        def sh(*args, **kw):
            calls.append(" ".join(args))
            if fails and "--history" in args:
                raise SystemExit("history scan failed")
            return subprocess.CompletedProcess(args, 0, "", "")

        with mock.patch.multiple(release, sh=sh, stop_on_strays=mock.DEFAULT, stage=mock.DEFAULT,
                                 previous_tag=lambda *a: None, pack_version=lambda p: "9.9.9",
                                 member_versions_at=lambda ref: {},
                                 make_tags=lambda tags: calls.append("make_tags")), \
                mock.patch.multiple(release.release_notes, default_since=lambda: None, draft=lambda *a: "",
                                    section=lambda *a: "written", lint=lambda s: ([], [])), \
                mock.patch.object(release.build, "_rewrite", return_value=False), \
                mock.patch.object(sys, "argv", ["release.py", "one=9.9.9", "--no-push"]), \
                redirect_stdout(io.StringIO()):
            try:
                release.main()
            except SystemExit:
                calls.append("stopped")
        return calls

    def test_the_history_scan_runs_before_the_tag(self):
        calls = self.run_with_history(fails=False)
        at = [i for i, c in enumerate(calls) if c.endswith("--history")]
        self.assertEqual(len(at), 1, calls)
        self.assertLess(at[0], calls.index("make_tags"))

    def test_a_history_hit_leaves_no_tag(self):
        calls = self.run_with_history(fails=True)
        self.assertEqual(calls[-1], "stopped", calls)
        self.assertNotIn("make_tags", calls)

    def test_a_stray_stops_the_run_before_the_first_step(self):
        with mock.patch.object(sys, "argv", ["release.py", "foundation=99.0.0", "--no-push"]), \
             mock.patch.object(release, "strays", lambda *a, **k: ["notes/private draft.txt"], create=True), \
             mock.patch.object(release, "step", side_effect=AssertionError("a step ran")):
            with self.assertRaises(SystemExit) as cm:
                release.main()
        self.assertIn("notes/private draft.txt", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
