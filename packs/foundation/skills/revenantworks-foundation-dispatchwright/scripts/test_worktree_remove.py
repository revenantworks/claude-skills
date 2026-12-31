"""Tests for worktree_remove.py: links are unlinked, never followed.

    python -m unittest discover -s scripts -p "test_*.py"

Each case builds a throwaway repo, a linked worktree and a shared folder in a temp dir, links the
shared folder into the worktree (a junction on Windows, a symlink elsewhere) and checks that the
shared folder keeps every file after the removal.
"""
import contextlib
import io
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import worktree_remove as wr  # noqa: E402

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def git(cwd, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t", "-c", "commit.gpgsign=false",
                           "-c", "core.hooksPath=", *args], cwd=cwd, capture_output=True, text=True,
                          check=True, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL).stdout.strip()


def link_dir(target: str, link: str) -> None:
    if os.name == "nt":
        import _winapi
        _winapi.CreateJunction(target, link)
    else:
        os.symlink(target, link, target_is_directory=True)


def _rm_ro(func, path, _exc):
    os.chmod(path, stat.S_IWRITE)
    func(path)


class WorktreeRemoveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="dw-wtrm-")
        self.main = os.path.join(self.tmp, "main")
        os.makedirs(self.main)
        git(self.main, "init", "-b", "main")
        Path(self.main, ".gitignore").write_text("node_modules/\nshared-link/\n")
        Path(self.main, "a.txt").write_text("a\n")
        git(self.main, "add", ".")
        git(self.main, "commit", "-m", "base")
        self.wt = os.path.join(self.tmp, "wt")
        git(self.main, "worktree", "add", "-b", "unit", self.wt)
        self.shared = os.path.join(self.tmp, "shared", "node_modules")
        for i in range(20):
            p = Path(self.shared, f"pkg{i}", "index.js")
            p.parent.mkdir(parents=True)
            p.write_text("x\n")

    def tearDown(self):
        # unlink any link the case left before deleting, so cleanup never follows one either
        for link in wr.find_links(self.tmp) if os.path.isdir(self.tmp) else []:
            wr.unlink(link)
        shutil.rmtree(self.tmp, onerror=_rm_ro)

    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = wr.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def shared_count(self):
        return sum(len(f) for _, _, f in os.walk(self.shared))

    def test_finds_links_without_walking_into_them(self):
        link_dir(self.shared, os.path.join(self.wt, "node_modules"))
        deep = os.path.join(self.wt, "sub", "deeper")
        os.makedirs(deep)
        link_dir(self.shared, os.path.join(deep, "node_modules"))
        found = wr.find_links(self.wt)
        self.assertEqual(sorted(os.path.normcase(p) for p in found),
                         sorted(os.path.normcase(p) for p in [os.path.join(self.wt, "node_modules"),
                                                              os.path.join(deep, "node_modules")]))

    def test_dry_run_changes_nothing(self):
        link_dir(self.shared, os.path.join(self.wt, "node_modules"))
        code, out, _ = self.run_main(self.wt)
        self.assertEqual(code, 0)
        self.assertIn("dry run", out)
        self.assertIn("node_modules", out)
        self.assertTrue(os.path.isdir(self.wt))
        self.assertEqual(len(wr.find_links(self.wt)), 1)

    def test_apply_unlinks_then_removes_and_the_shared_folder_survives(self):
        link_dir(self.shared, os.path.join(self.wt, "node_modules"))
        before = self.shared_count()
        code, out, err = self.run_main(self.wt, "--apply")
        self.assertEqual(code, 0, out + err)
        self.assertFalse(os.path.exists(self.wt))
        self.assertEqual(self.shared_count(), before)
        listed = [ln[9:] for ln in git(self.main, "worktree", "list", "--porcelain").splitlines()
                  if ln.startswith("worktree ")]
        self.assertEqual(len(listed), 1, listed)

    def test_link_to_a_checkout_is_named(self):  # the shape that can delete another worktree's .git
        link_dir(self.main, os.path.join(self.wt, "shared-link"))
        code, out, err = self.run_main(self.wt, "--apply")
        self.assertEqual(code, 0, out + err)
        self.assertIn("points at a git checkout", out)
        self.assertTrue(os.path.isfile(os.path.join(self.main, "a.txt")))
        self.assertTrue(os.path.isdir(os.path.join(self.main, ".git")))

    def test_main_worktree_is_refused(self):
        code, _, err = self.run_main(self.main, "--apply")
        self.assertEqual(code, 2)
        self.assertIn("main worktree", err)
        self.assertTrue(os.path.isdir(os.path.join(self.main, ".git")))

    def test_not_a_worktree_is_refused(self):
        plain = os.path.join(self.tmp, "plain")
        os.makedirs(plain)
        code, _, err = self.run_main(plain, "--apply")
        self.assertEqual(code, 2)
        self.assertTrue(os.path.isdir(plain))

    def test_dirty_worktree_is_kept(self):
        Path(self.wt, "a.txt").write_text("changed\n")
        link_dir(self.shared, os.path.join(self.wt, "node_modules"))
        code, out, err = self.run_main(self.wt, "--apply")
        self.assertEqual(code, 2, out + err)
        self.assertTrue(os.path.isdir(self.wt))
        self.assertEqual(len(wr.find_links(self.wt)), 1)  # nothing unlinked on a refusal
        self.assertIn("uncommitted", err)

    def test_a_tracked_link_is_refused_and_kept(self):
        real = wr.find_links  # Windows may not allow a real symlink, so a tracked file plays the link
        wr.find_links = lambda root: [os.path.join(root, "a.txt")]
        try:
            code, out, err = self.run_main(self.wt, "--apply")
        finally:
            wr.find_links = real
        self.assertEqual(code, 2, out + err)
        self.assertIn("git tracks these links", err)
        self.assertTrue(os.path.isfile(os.path.join(self.wt, "a.txt")))

    def test_link_that_will_not_unlink_refuses_the_removal(self):
        link_dir(self.shared, os.path.join(self.wt, "node_modules"))
        real = wr.unlink
        wr.unlink = lambda path: False
        try:
            code, out, err = self.run_main(self.wt, "--apply")
        finally:
            wr.unlink = real
        self.assertEqual(code, 2, out + err)
        self.assertIn("did not unlink", err)
        self.assertTrue(os.path.isdir(self.wt))
        self.assertEqual(self.shared_count(), 20)


if __name__ == "__main__":
    unittest.main()
