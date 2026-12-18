"""A member zip holds git's tracked files only (R19, finding S3-3).

The dist zip writer used to zip every working-tree file in a member folder, so a gitignored
file (an eval run's results, a log, a local note) shipped in a locally built zip. The file list
now comes from `git ls-files` for that folder. Fixtures are neutral temp git repos.
"""
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

MEMBER = "demo-member"


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


class MemberZipTrackedOnly(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        _git(self.root, "init", "-q")
        self.skills = self.root / "skills"
        self.folder = self.skills / MEMBER
        (self.folder / "scripts").mkdir(parents=True)
        (self.folder / "SKILL.md").write_text("---\nname: demo\n---\nbody\n", encoding="utf-8")
        (self.folder / "scripts" / "run.py").write_text("print('ok')\n", encoding="utf-8")
        (self.folder / ".gitignore").write_text("results/\n*.log\n", encoding="utf-8")
        _git(self.root, "add", "--", ".")
        # Present on disk, never tracked:
        (self.folder / "results").mkdir()
        (self.folder / "results" / "run-output.json").write_text("{}\n", encoding="utf-8")
        (self.folder / "debug.log").write_text("local\n", encoding="utf-8")
        (self.folder / "scripts" / "stray.pyc").write_bytes(b"\0")
        (self.folder / "scripts" / "__pycache__").mkdir()
        (self.folder / "scripts" / "__pycache__" / "run.cpython-312.pyc").write_bytes(b"\0")
        self.out = self.root / "out.zip"

    def names(self):
        build.write_member_zip(self.folder, self.skills, self.out)
        with zipfile.ZipFile(self.out) as z:
            return sorted(z.namelist())

    def test_zip_holds_tracked_files_and_nothing_else(self):
        self.assertEqual(self.names(), [
            f"{MEMBER}/.gitignore", f"{MEMBER}/SKILL.md", f"{MEMBER}/scripts/run.py"])

    def test_ignored_and_compiled_files_never_ship(self):
        names = self.names()
        leaked = [n for n in names if n.endswith((".json", ".log", ".pyc")) or "__pycache__" in n]
        self.assertEqual(leaked, [], f"untracked files in the zip: {leaked}")

    def test_untracked_but_not_ignored_file_does_not_ship(self):
        (self.folder / "notes.md").write_text("a local note\n", encoding="utf-8")
        self.assertNotIn(f"{MEMBER}/notes.md", self.names())

    def test_tracked_file_deleted_on_disk_is_skipped(self):
        (self.folder / "scripts" / "run.py").unlink()
        self.assertEqual(self.names(), [f"{MEMBER}/.gitignore", f"{MEMBER}/SKILL.md"])

    def test_member_with_no_tracked_file_in_a_work_tree_fails_closed(self):
        bare = self.skills / "untracked-member"
        bare.mkdir()
        (bare / "SKILL.md").write_text("x\n", encoding="utf-8")
        with self.assertRaises(SystemExit):
            build.write_member_zip(bare, self.skills, self.root / "bare.zip")

    def test_git_failure_inside_a_work_tree_fails_closed(self):
        real = subprocess.run

        def ls_files_fails(cmd, *a, **k):
            if "ls-files" in cmd:
                return subprocess.CompletedProcess(cmd, 128, b"", b"")
            return real(cmd, *a, **k)
        with unittest.mock.patch.object(build.subprocess, "run", side_effect=ls_files_fails):
            with self.assertRaises(SystemExit):
                build.write_member_zip(self.folder, self.skills, self.out)

    def test_folder_outside_a_git_work_tree_walks_the_folder(self):
        # No index to read (a source copy without .git, the build tests' fixtures): the old walk.
        with tempfile.TemporaryDirectory() as other:
            loose = Path(other) / "skills" / MEMBER
            loose.mkdir(parents=True)
            (loose / "SKILL.md").write_text("x\n", encoding="utf-8")
            (loose / "x.pyc").write_bytes(b"\0")
            out = Path(other) / "out.zip"
            with unittest.mock.patch.object(build, "_tracked_files", return_value=None):
                build.write_member_zip(loose, loose.parent, out)
            with zipfile.ZipFile(out) as z:
                self.assertEqual(z.namelist(), [f"{MEMBER}/SKILL.md"])


if __name__ == "__main__":
    unittest.main()
