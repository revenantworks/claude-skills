"""Tests for vault_snapshot.py. Stdlib unittest only; every source tree and vault is invented and
written into a temporary folder.

Run: python -m unittest discover -s <skill>/scripts -p "test_*.py"
"""
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vault_snapshot  # noqa: E402

LIST = """# living sources
team/handbook:README.md
team/handbook:docs/onboarding.md
team/tools:README.md
"""


class Fixture:
    def __init__(self, test, listing=LIST):
        base = Path(tempfile.mkdtemp())
        test.addCleanup(shutil.rmtree, base, ignore_errors=True)
        self.src, self.vault = base / "clones", base / "vault"
        (self.vault / "raw").mkdir(parents=True)
        self.put(self.src / "team/handbook/README.md", b"Handbook v1\n")
        self.put(self.src / "team/handbook/docs/onboarding.md", b"Day one: read the handbook.\r\n")
        self.put(self.src / "team/tools/README.md", b"Tools v1\n")
        self.put(self.vault / "tools/snapshot-sources.txt", listing.encode("utf-8"))

    @staticmethod
    def put(path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def run(self, *args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = vault_snapshot.main(["--root", str(self.src), "--vault", str(self.vault), *args])
        return code, buf.getvalue()


class Copy(unittest.TestCase):
    def test_copies_bytes_into_dated_folder(self):
        f = Fixture(self)
        code, out = f.run("--date", "2026-11-01")
        self.assertEqual(code, 0, out)
        self.assertIn("3 copied, 0 missing", out)
        snap = f.vault / "raw/snapshots/2026-11-01/team/handbook/docs/onboarding.md"
        self.assertEqual(snap.read_bytes(), b"Day one: read the handbook.\r\n")

    def test_never_overwrites_a_date(self):
        f = Fixture(self)
        f.run("--date", "2026-11-01")
        f.put(f.src / "team/handbook/README.md", b"Handbook v2\n")
        code, out = f.run("--date", "2026-11-01")
        self.assertEqual(code, 1)
        self.assertIn("never overwritten", out)
        old = f.vault / "raw/snapshots/2026-11-01/team/handbook/README.md"
        self.assertEqual(old.read_bytes(), b"Handbook v1\n")

    def test_a_source_added_the_same_day_is_copied_and_nothing_else_changes(self):
        f = Fixture(self)
        f.run("--date", "2026-11-01")
        f.put(f.src / "team/handbook/README.md", b"Handbook v2\n")
        f.put(f.src / "team/wiki/README.md", b"Wiki\n")
        f.put(f.vault / "tools/snapshot-sources.txt", (LIST + "team/wiki:README.md\n").encode("utf-8"))
        code, out = f.run("--date", "2026-11-01")
        self.assertEqual(code, 0, out)
        self.assertIn("1 copied, 0 missing, 3 kept", out)
        day = f.vault / "raw/snapshots/2026-11-01"
        self.assertEqual((day / "team/wiki/README.md").read_bytes(), b"Wiki\n")
        self.assertEqual((day / "team/handbook/README.md").read_bytes(), b"Handbook v1\n")
        self.assertEqual(f.run("--date", "2026-11-01")[0], 1)

    def test_a_second_run_still_names_a_listed_file_that_is_gone(self):
        f = Fixture(self)
        (f.src / "team/tools/README.md").unlink()
        f.run("--date", "2026-11-01")
        code, out = f.run("--date", "2026-11-01")
        self.assertEqual(code, 1, out)
        self.assertIn("missing: team/tools:README.md", out)
        self.assertIn("refused: nothing to add to raw/snapshots/2026-11-01", out)

    def test_a_compact_date_lands_in_the_dashed_folder(self):
        f = Fixture(self)
        self.assertEqual(f.run("--date", "20261101")[0], 0)
        self.assertEqual([p.name for p in (f.vault / "raw/snapshots").iterdir()], ["2026-11-01"])

    def test_a_list_with_a_byte_order_mark_is_read(self):
        f = Fixture(self, "\ufeff" + LIST.split("\n", 1)[1])
        code, out = f.run("--date", "2026-11-01")
        self.assertEqual(code, 0, out)
        self.assertIn("3 copied, 0 missing", out)

    def test_dry_run_writes_nothing_and_missing_is_named(self):
        f = Fixture(self)
        (f.src / "team/tools/README.md").unlink()
        code, out = f.run("--date", "2026-11-01", "--dry-run")
        self.assertEqual(code, 0)
        self.assertIn("missing: team/tools:README.md", out)
        self.assertIn("2 copied, 1 missing (dry run)", out)
        self.assertFalse((f.vault / "raw/snapshots").exists())

    def test_unsafe_list_lines_refused_before_any_copy(self):
        for bad in ("team/handbook:../../secret.txt", "/etc:passwd", "team/handbook:/abs.md",
                    "C:x:README.md", "no-colon-line"):
            with self.subTest(bad=bad):
                f = Fixture(self, LIST + bad + "\n")
                code, out = f.run("--date", "2026-11-01")
                self.assertEqual(code, 2, out)
                self.assertIn("not a safe", out)
                self.assertFalse((f.vault / "raw/snapshots/2026-11-01").exists())

    def test_a_link_that_leads_out_of_its_group_is_refused_before_any_copy(self):
        f = Fixture(self, LIST + "team/tools:out/secret.txt\n")
        f.put(f.src.parent / "private/secret.txt", b"not for the vault\n")
        link, target = f.src / "team/tools/out", f.src.parent / "private"
        if sys.platform == "win32":  # a junction needs no administrator
            import _winapi
            _winapi.CreateJunction(str(target), str(link))
        else:
            link.symlink_to(target, target_is_directory=True)
        for args in (("--date", "2026-11-01"), ("--date", "2026-11-01", "--dry-run")):
            code, out = f.run(*args)
            self.assertEqual(code, 2, out)
            self.assertIn("leads out of team/tools", out)
        self.assertFalse((f.vault / "raw/snapshots").exists())

    def test_usage_errors(self):
        f = Fixture(self)
        self.assertEqual(f.run("--date", "tomorrow")[0], 2)
        shutil.rmtree(f.vault / "raw")
        code, out = f.run()
        self.assertEqual(code, 2)
        self.assertIn("no raw/ folder", out)

    def test_a_list_that_is_no_utf_8_is_named(self):
        f = Fixture(self)
        f.put(f.vault / "tools/snapshot-sources.txt", b"team/h\xffndbook:README.md\n")
        code, out = f.run()
        self.assertEqual(code, 2)
        self.assertIn("snapshot-sources.txt is not UTF-8 text", out)

    def test_a_target_that_cannot_be_written_is_one_line(self):
        f = Fixture(self)
        f.put(f.vault / "raw/snapshots", b"a file stands where the folder goes\n")
        code, out = f.run("--date", "2026-11-01")
        self.assertEqual((code, out.count("\n")), (2, 1), out)

    def test_help_shows_an_example(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), self.assertRaises(SystemExit) as stop:
            vault_snapshot.main(["--help"])
        self.assertEqual(stop.exception.code, 0)
        self.assertIn("python tools/vault_snapshot.py --check --root", buf.getvalue())


class Check(unittest.TestCase):
    def test_no_snapshot_is_not_run(self):
        code, out = Fixture(self).run("--check")
        self.assertEqual(code, 3)
        self.assertIn("NOT-RUN", out)

    def test_fresh_snapshot_ignores_line_endings(self):
        f = Fixture(self)
        f.run("--date", "2026-11-01")
        f.put(f.src / "team/handbook/docs/onboarding.md", b"Day one: read the handbook.\n")
        code, out = f.run("--check")
        self.assertEqual(code, 0, out)
        self.assertIn("snapshot 2026-11-01: 0 stale", out)

    def test_changed_gone_not_in_snapshot_and_new_repo(self):
        f = Fixture(self)
        f.run("--date", "2026-11-01")
        f.put(f.src / "team/handbook/README.md", b"Handbook v2\n")
        (f.src / "team/tools/README.md").unlink()
        f.put(f.src / "team/wiki/README.md", b"Wiki\n")
        f.put(f.vault / "tools/snapshot-sources.txt", (LIST + "team/wiki:README.md\n").encode("utf-8"))
        code, out = f.run("--check", "--expect", "team/handbook,team/tools,team/wiki,team/site")
        self.assertEqual(code, 1)
        self.assertIn("CHANGED: team/handbook:README.md", out)
        self.assertNotIn("CHANGED: team/handbook:docs/onboarding.md", out)
        self.assertIn("GONE: team/tools:README.md", out)
        self.assertIn("NOT-IN-SNAPSHOT: team/wiki:README.md", out)
        self.assertIn("NEW-REPO: team/site", out)
        self.assertIn("4 stale", out)

    def test_check_reads_the_newest_snapshot_and_writes_nothing(self):
        f = Fixture(self)
        f.run("--date", "2026-10-01")
        f.put(f.src / "team/handbook/README.md", b"Handbook v2\n")
        f.run("--date", "2026-11-01")
        before = sorted(p.as_posix() for p in f.vault.rglob("*"))
        code, out = f.run("--check")
        self.assertEqual(code, 0, out)
        self.assertIn("snapshot 2026-11-01", out)
        self.assertEqual(before, sorted(p.as_posix() for p in f.vault.rglob("*")))


@unittest.skipUnless(shutil.which("git"), "git not installed")
class Ref(unittest.TestCase):
    """`--ref`: team/handbook is a clone that stands behind its remote and is edited; team/tools is a plain folder."""
    NEW, OLD = b"Handbook v2\n", b"Handbook, edited here\n"

    def git(self, folder, *args):
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@users.noreply.github.com",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@users.noreply.github.com")
        no_window = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
        done = subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *args], cwd=folder,
                              env=env, check=True, capture_output=True, stdin=subprocess.DEVNULL, **no_window)
        return done.stdout.decode().strip()

    def fixture(self):
        f = Fixture(self)
        remote, clone = f.src.parent / "remote", f.src / "team/handbook"
        shutil.move(clone, remote)
        self.git(remote, "init", "-q", "-b", "main")
        self.git(remote, "add", "-A")
        self.git(remote, "commit", "-q", "-m", "one")
        self.git(f.src, "clone", "-q", str(remote), "team/handbook")
        f.put(remote / "README.md", self.NEW)
        self.git(remote, "commit", "-q", "-a", "-m", "two")
        self.git(clone, "fetch", "-q")
        f.put(clone / "README.md", self.OLD)
        return f, clone, self.git(remote, "rev-parse", "HEAD")

    def test_copy_takes_the_ref_not_the_working_tree(self):
        f, _, head = self.fixture()
        code, out = f.run("--date", "2026-11-01", "--ref", "origin/main")
        self.assertEqual(code, 0, out)
        self.assertIn(f"from: team/handbook origin/main at {head[:12]}", out)
        self.assertIn("from: team/tools its folder (no git clone)", out)
        self.assertIn("3 copied, 0 missing", out)
        day = f.vault / "raw/snapshots/2026-11-01/team"
        self.assertEqual((day / "handbook/README.md").read_bytes(), self.NEW)
        self.assertEqual((day / "handbook/docs/onboarding.md").read_bytes(), b"Day one: read the handbook.\r\n")
        self.assertEqual((day / "tools/README.md").read_bytes(), b"Tools v1\n")

    def test_without_the_option_the_file_is_copied_and_no_commit_named(self):
        f, _, _ = self.fixture()
        code, out = f.run("--date", "2026-11-01")
        self.assertEqual(code, 0, out)
        self.assertNotIn("from:", out)
        self.assertEqual((f.vault / "raw/snapshots/2026-11-01/team/handbook/README.md").read_bytes(), self.OLD)

    def test_check_compares_with_the_ref(self):
        f, clone, head = self.fixture()
        f.run("--date", "2026-11-01", "--ref", "origin/main")
        (clone / "docs/onboarding.md").unlink()
        code, out = f.run("--check", "--ref", "origin/main")
        self.assertEqual(code, 0, out)
        self.assertIn(f"from: team/handbook origin/main at {head[:12]}", out)
        code, out = f.run("--check")
        self.assertEqual(code, 1)
        self.assertIn("CHANGED: team/handbook:README.md", out)
        self.assertIn("GONE: team/handbook:docs/onboarding.md", out)

    def test_a_path_that_is_no_file_at_the_ref_is_missing(self):
        f, clone, _ = self.fixture()
        f.put(clone / "draft.md", b"only here\n")
        f.put(f.vault / "tools/snapshot-sources.txt", b"team/handbook:draft.md\nteam/handbook:docs\nteam/handbook:README.md\n")
        code, out = f.run("--date", "2026-11-01", "--ref", "origin/main")
        self.assertEqual(code, 0, out)
        self.assertIn("missing: team/handbook:draft.md", out)
        self.assertIn("missing: team/handbook:docs\n", out)
        self.assertIn("1 copied, 2 missing", out)

    def test_a_file_that_a_partial_clone_has_not_fetched_is_never_called_gone(self):
        f, clone, _ = self.fixture()
        remote = f.src.parent / "remote"
        self.git(remote, "config", "uploadpack.allowFilter", "true")
        shutil.move(clone, f.src.parent / "whole")
        self.git(f.src, "clone", "-q", "--filter=blob:none", remote.as_uri(), "team/handbook")
        self.assertEqual(f.run("--date", "2026-11-01", "--ref", "origin/main")[0], 0)
        f.put(remote / "README.md", b"Handbook v3\n")
        self.git(remote, "commit", "-q", "-a", "-m", "three")
        self.git(clone, "fetch", "-q")
        for args in (("--check",), ("--date", "2026-11-02")):
            with self.subTest(args=args):
                code, out = f.run(*args, "--ref", "origin/main")
                self.assertEqual(code, 2, out)
                self.assertIn("team/handbook:README.md", out)
                self.assertNotIn("GONE", out)
        f.put(f.vault / "tools/snapshot-sources.txt", b"team/handbook:none.md\n")
        self.assertIn("GONE: team/handbook:none.md", f.run("--check", "--ref", "origin/main")[1])

    def test_a_bad_ref_is_a_usage_error_and_nothing_is_copied(self):
        f, _, _ = self.fixture()
        for bad in ("origin/none", "", "-q", "origin/main:docs"):
            with self.subTest(bad=bad):
                code, out = f.run("--date", "2026-11-01", f"--ref={bad}")
                self.assertEqual(code, 2, out)
                self.assertIn("usage error: team/handbook has no commit", out)
                self.assertFalse((f.vault / "raw/snapshots").exists())
        f.run("--date", "2026-11-01")
        self.assertEqual(f.run("--check", "--ref", "origin/none")[0], 2)

    def test_a_broken_clone_never_reads_the_repo_around_it(self):
        f, clone, _ = self.fixture()
        shutil.move(clone / ".git", f.src.parent / "away")
        (clone / ".git").mkdir()
        self.git(f.src, "init", "-q", "-b", "main")
        self.git(f.src, "add", "team/tools")
        self.git(f.src, "commit", "-q", "-m", "outer")
        self.assertEqual(f.run("--date", "2026-11-01", "--ref", "main")[0], 2)

    def test_a_git_folder_named_in_the_environment_is_not_read(self):
        f, _, head = self.fixture()
        other = f.src.parent / "other"
        other.mkdir()
        self.git(other, "init", "-q", "-b", "main")
        with unittest.mock.patch.dict(os.environ, {"GIT_DIR": str(other / ".git")}):
            code, out = f.run("--date", "2026-11-01", "--ref", "origin/main")
        self.assertEqual(code, 0, out)
        self.assertIn(head[:12], out)

    def test_no_git_is_a_usage_error(self):
        f, _, _ = self.fixture()
        with unittest.mock.patch.object(vault_snapshot.subprocess, "run", side_effect=OSError("no git")):
            code, out = f.run("--date", "2026-11-01", "--ref", "origin/main")
        self.assertEqual(code, 2, out)
        self.assertFalse((f.vault / "raw/snapshots").exists())


if __name__ == "__main__":
    unittest.main()
