#!/usr/bin/env python3
"""Tests for rewrite_tools.py (stdlib unittest). Run from scripts/: python -m unittest test_rewrite_tools"""
from __future__ import annotations

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _scratch import force_rmtree  # noqa: E402  (pack-shared: clears git's read-only objects)
import rewrite_tools  # noqa: E402
TOOL = HERE / "rewrite_tools.py"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

OLD_A, NEW_A = "a" * 40, "1" * 40
OLD_B, NEW_B = "b" * 40, "2" * 40
OLD_C = "c" * 40                      # dropped by the rewrite
OLD_D, OLD_E = "d" * 7 + "e" * 33, "d" * 7 + "f" * 33   # share a short id


def run(*args):
    return subprocess.run([sys.executable, str(TOOL), *args], capture_output=True, text=True,
                          creationflags=NO_WINDOW)


def git(cwd, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t", "-c", "commit.gpgsign=false",
                           "-c", "core.hooksPath=", *args], cwd=cwd, capture_output=True, text=True,
                          check=True, creationflags=NO_WINDOW).stdout.strip()


class RepointTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="rw-repoint-"))
        self.map = self.tmp / "commit-map.txt"
        self.map.write_text("old new\n" + "\n".join(
            [f"{OLD_A} {NEW_A}", f"{OLD_B} {NEW_B}", f"{OLD_C} {'0' * 40}", f"{OLD_D} {'3' * 40}",
             f"{OLD_E} {'4' * 40}"]) + "\n")
        self.runs = self.tmp / "runs"
        self.runs.mkdir()
        (self.runs / "ledger.md").write_bytes(f"row done at {OLD_A[:7]}\r\nland {OLD_B}\r\n".encode())
        (self.runs / "brief.md").write_bytes(f"confirm {OLD_A}\nnot an id: {OLD_A[:7]}9\n".encode())
        (self.runs / "odd.md").write_bytes(f"dropped {OLD_C[:7]}; shared {OLD_D[:7]}\n".encode())

    def tearDown(self):
        force_rmtree(self.tmp)

    def test_a_wrong_path_is_one_line_and_changes_nothing(self):
        p = run("repoint", "--map", str(self.tmp / "none.txt"), str(self.runs), "--apply")
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(len(p.stderr.strip().splitlines()), 1, p.stderr)

    def test_dry_run_counts_and_writes_nothing(self):
        before = (self.runs / "ledger.md").read_bytes()
        p = run("repoint", "--map", str(self.map), str(self.runs))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("found: 3 id(s) in 2 file(s)", p.stdout)
        self.assertIn("dropped commit", p.stdout)
        self.assertIn("ambiguous short id: ddddddd", p.stdout)
        self.assertEqual((self.runs / "ledger.md").read_bytes(), before)

    def test_apply_rewrites_ids_and_keeps_line_endings(self):
        p = run("repoint", "--map", str(self.map), str(self.runs), "--apply")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("replaced: 3 of 3; left after a second search: 0", p.stdout)
        self.assertEqual((self.runs / "ledger.md").read_bytes(),
                         f"row done at {NEW_A[:7]}\r\nland {NEW_B}\r\n".encode())
        self.assertEqual((self.runs / "brief.md").read_bytes(),
                         f"confirm {NEW_A}\nnot an id: {OLD_A[:7]}9\n".encode())
        # Never guessed: the dropped and the ambiguous ids stay as written.
        self.assertEqual((self.runs / "odd.md").read_bytes(),
                         f"dropped {OLD_C[:7]}; shared {OLD_D[:7]}\n".encode())


    def test_a_link_is_named_and_never_written_through(self):
        before, out = (self.runs / "brief.md").read_bytes(), io.StringIO()
        with mock.patch.object(rewrite_tools, "is_link", lambda p: str(p).endswith("brief.md")), \
                contextlib.redirect_stdout(out):
            code = rewrite_tools.main(["repoint", "--map", str(self.map), str(self.runs), "--apply"])
        self.assertEqual(code, 0, out.getvalue())
        self.assertRegex(out.getvalue(), r"NOT-RUN: .*brief\.md: a link")
        self.assertEqual((self.runs / "brief.md").read_bytes(), before)
        self.assertIn("replaced: 2 of 2", out.getvalue())


class RestoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="rw-restore-"))
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-b", "main")
        (self.repo / "logs").mkdir()
        for i in range(3):
            (self.repo / "logs" / f"run{i}.log").write_text(f"log {i}\n")
        (self.repo / "keep.txt").write_text("keep\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "with logs")
        git(self.repo, "tag", "pre-rewrite")

    def tearDown(self):
        force_rmtree(self.tmp)

    def test_restore_brings_back_stripped_files_and_counts(self):
        # The rewrite's checkout removed the stripped files from disk.
        git(self.repo, "rm", "-r", "-q", "logs")
        git(self.repo, "commit", "-m", "strip logs")
        self.assertFalse((self.repo / "logs" / "run0.log").exists())
        p = run("restore", "--ref", "pre-rewrite", "--repo", str(self.repo), "logs")
        self.assertIn("expected from pre-rewrite: 3 file(s); missing on disk: 3", p.stdout)
        self.assertFalse((self.repo / "logs" / "run0.log").exists())
        p = run("restore", "--ref", "pre-rewrite", "--repo", str(self.repo), "logs", "--apply")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("expected 3 = present 3", p.stdout)
        self.assertEqual((self.repo / "logs" / "run2.log").read_text(), "log 2\n")


    def test_restore_never_writes_through_a_linked_folder(self):
        git(self.repo, "rm", "-r", "-q", "logs")
        outside = self.tmp / "outside"
        outside.mkdir()
        link = self.repo / "logs"
        if os.name == "nt":
            import _winapi
            _winapi.CreateJunction(str(outside), str(link))
        else:
            link.symlink_to(outside, target_is_directory=True)
        try:
            self.assertTrue(rewrite_tools.is_link(link))
            p = run("restore", "--ref", "pre-rewrite", "--repo", str(self.repo), "logs", "--apply")
            self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
            self.assertEqual(list(outside.iterdir()), [])
        finally:
            os.rmdir(link) if os.name == "nt" else link.unlink()


def has_filter_repo():
    return subprocess.run(["git", "filter-repo", "--version"], capture_output=True, creationflags=NO_WINDOW).returncode == 0


@unittest.skipUnless(has_filter_repo(), "git filter-repo is not installed")
class WholeRewriteTests(unittest.TestCase):
    """The commands of references/rewrite-recipes.md, from the backup to the repaired ids. Nothing is pushed."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="rw-whole-"))
        self.home = self.tmp / "home"
        self.home.mkdir()

    def tearDown(self):
        force_rmtree(self.tmp)

    def shield(self, *args):
        env = {k: v for k, v in os.environ.items() if k != "WARDEN_NAMES_FILE"}
        env.update(HOME=str(self.home), USERPROFILE=str(self.home), SHIELD_SALT="s")
        return subprocess.run([sys.executable, str(HERE / "shield_scan.py"), *args], capture_output=True, text=True,
                              env=env, creationflags=NO_WINDOW)

    LEAK = "jo.fixture" + "@" + "leak-fixture.zz"
    SAFE = "octo" + "@" + "users.noreply.github.com"

    def leaking_repo(self, *steps):
        """One commit per (text, author address), and the tag v1 on the last. Returns the repo and its commit ids."""
        repo, ids = self.tmp / "repo", []
        repo.mkdir()
        git(repo, "init", "-q", "-b", "main")
        git(repo, "config", "user.name", "Octo")
        for n, (text, mail) in enumerate(steps):
            (repo / "page.md").write_text(text)
            git(repo, "add", "-A")
            git(repo, "-c", "user.email=" + mail, "commit", "-q", "-m", f"step {n}")
            ids.append(git(repo, "rev-parse", "HEAD"))
        git(repo, "tag", "v1")
        return repo, ids

    def rewrite(self, repo, *ranges):
        """Gates 1 to 3 of the recipe; returns the clone."""
        clone, filters, bundle = self.tmp / "clone", self.tmp / "filters", self.tmp / "pre-rewrite.bundle"
        git(repo, "bundle", "create", str(bundle), "--all")
        self.assertEqual(self.shield("verify", str(repo)).returncode, 1)
        out = self.shield("emit", str(repo), "--out", str(filters), "--mailmap-to", f"Octo <{self.SAFE}>")
        self.assertEqual(out.returncode, 0, out.stdout)
        git(self.tmp, "clone", "-q", "--no-local", str(repo), str(clone))
        git(clone, "filter-repo", "--refs", *ranges, "--replace-text", str(filters / "replace-text.txt"),
            "--replace-message", str(filters / "replace-message.txt"), "--mailmap", str(filters / "mailmap.txt"))
        git(clone, "remote", "remove", "origin")
        out = self.shield("verify", str(clone), "--bundle", str(bundle), "--json")
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertNotIn(self.LEAK, git(clone, "log", "--all", "-p", "--format=%ae %ce %B"))
        return clone

    def test_a_leak_leaves_history_and_cited_ids_follow(self):
        repo, ids = self.leaking_repo((f"write to {self.LEAK}\n", self.SAFE), ("write to us\n", self.LEAK), ("all\n", self.SAFE))
        clone = self.rewrite(repo, "main", "v1")
        self.assertEqual(git(clone, "rev-list", "--count", "main"), "3")
        self.assertEqual(git(clone, "rev-parse", "v1"), git(clone, "rev-parse", "main"))
        notes = self.tmp / "notes"
        notes.mkdir()
        (notes / "log.md").write_text(f"done in {ids[0][:7]} and {ids[2]}\n")
        p = run("repoint", "--map", str(clone / ".git" / "filter-repo" / "commit-map"), str(notes), "--apply")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("replaced: 2 of 2", p.stdout)
        self.assertIn(git(clone, "rev-parse", "main"), (notes / "log.md").read_text())

    def test_a_range_leaves_the_commits_before_it_alone(self):
        repo, ids = self.leaking_repo(("one\n", self.SAFE), (f"write to {self.LEAK}\n", self.SAFE), ("two\n", self.SAFE))
        clone = self.rewrite(repo, f"{ids[0]}..main", f"{ids[0]}..v1")
        kept = git(clone, "rev-list", "main").split()
        self.assertEqual((len(kept), kept[-1]), (3, ids[0]))
        self.assertNotIn(ids[1], kept)


if __name__ == "__main__":
    unittest.main()
