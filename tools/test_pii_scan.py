"""tools/pii_scan.py: the PII barrier behind .githooks/pre-commit and the pii-scan CI job.

Every value here is invented and assembled from pieces, so this file scans clean under the
rules it tests. Every run points the home folder at an empty temp folder and sets CI, so a
real names list and this machine's own names are never read.
"""
import atexit
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tools" / "pii_scan.py"
HOOK = ROOT / ".githooks" / "pre-commit"
HOME = Path(tempfile.mkdtemp(prefix="pii-home-"))
atexit.register(shutil.rmtree, HOME, True)

BS = "\\"
FAKE_USER = "zq" + "testacct"
FAKE_HOME = "C:" + BS + "Users" + BS + FAKE_USER + BS + "notes.txt"
FAKE_DRIVE = "Q:" + BS + "Shelf" + BS + "x.txt"
SYSTEM_DRIVE = "C:" + BS + "Program Files" + BS + "Git"
FAKE_MAIL = "jane.q" + "@" + "corp-" + "mail.net"
NOREPLY = "1+" + "someone" + "@" + "users.noreply.github.com"
FAKE_TERM = "zorbl" + "axian"


def _env(**extra):
    env = {k: v for k, v in os.environ.items() if k != "WARDEN_NAMES_FILE"}
    env.update(HOME=str(HOME), USERPROFILE=str(HOME), CI="1")
    env.update(extra)
    return env


class PiiScan(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.repo = base / "repo"
        self.repo.mkdir()
        self.outside = base / "outside"
        self.outside.mkdir()
        self.git("init", "-q")
        self.git("config", "user.name", "someone")
        self.git("config", "user.email", NOREPLY)

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo), *args], check=True,
                              capture_output=True, env=_env())

    def stage(self, name, text):
        p = self.repo / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        self.git("add", name)

    def scan(self, *args):
        r = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(self.repo), *args],
                           capture_output=True, text=True, env=_env())
        return r.returncode, r.stdout + r.stderr

    def test_clean_staged_diff_passes(self):
        self.stage("a.md", "A plain line with " + SYSTEM_DRIVE + " and " + NOREPLY + ".\n")
        rc, out = self.scan("--staged")
        self.assertEqual(rc, 0, out)
        self.assertIn("0 hit(s)", out)

    def test_home_path_blocks_and_never_echoes(self):
        self.stage("a.md", "one\nsee " + FAKE_HOME + "\n")
        rc, out = self.scan("--staged")
        self.assertEqual(rc, 1, out)
        self.assertIn("a.md:2  user-folder", out)
        self.assertNotIn(FAKE_USER, out)

    def test_drive_path_blocks(self):
        self.stage("b.md", "path " + FAKE_DRIVE + "\n")
        rc, out = self.scan("--staged")
        self.assertEqual(rc, 1, out)
        self.assertIn("drive-path", out)
        self.assertNotIn("Shelf", out)

    def test_double_escaped_path_blocks(self):
        self.stage("c.json", '{"p": "' + FAKE_HOME.replace(BS, BS * 4) + '"}\n')
        rc, out = self.scan("--staged")
        self.assertEqual(rc, 1, out)
        self.assertIn("user-folder", out)

    def test_email_blocks_noreply_passes(self):
        self.stage("d.md", "mail " + FAKE_MAIL + "\n")
        rc, out = self.scan("--staged")
        self.assertEqual(rc, 1, out)
        self.assertIn("email-address", out)
        self.assertNotIn(FAKE_MAIL, out)

    def test_added_text_that_looks_like_a_file_header_hides_nothing(self):
        self.stage("f.md", "++ a line git prints as three plus signs\n++ /dev/null\nsee " + FAKE_HOME + "\n")
        rc, out = self.scan("--staged")
        self.assertEqual(rc, 1, out)
        self.assertIn("f.md:3  user-folder", out)

    def test_removed_text_that_looks_like_a_header_hides_nothing(self):
        self.stage("g.md", "-- old\nkeep\n")
        self.git("commit", "-q", "-m", "one")
        self.stage("g.md", "@@ new\nkeep\nsee " + FAKE_HOME + "\n")
        rc, out = self.scan("--staged")
        self.assertEqual(rc, 1, out)
        self.assertIn("g.md:3  user-folder", out)

    def test_diff_settings_of_the_user_hide_nothing(self):
        for key, value in (("diff.noprefix", "true"), ("diff.mnemonicPrefix", "true"), ("diff.interHunkContext", "9")):
            with self.subTest(key):
                self.git("config", key, value)
                self.stage("h.md", "one\ntwo\nthree\n")
                self.git("commit", "-q", "--allow-empty", "-m", "base")
                self.stage("h.md", "ONE\ntwo\nsee " + FAKE_HOME + "\n")
                rc, out = self.scan("--staged")
                self.assertEqual(rc, 1, out)
                self.assertIn("h.md:3  user-folder", out)
                self.git("config", "--unset", key)

    def test_a_file_marked_as_no_text_is_read(self):
        self.stage(".gitattributes", "*.svg -diff\n*.min.js binary\n")
        for name in ("x.svg", "y.min.js"):
            with self.subTest(name):
                self.stage(name, "one\nsee " + FAKE_HOME + "\n")
                rc, out = self.scan("--staged")
                self.assertEqual(rc, 1, out)
                self.assertIn(name + ":2  user-folder", out)
                self.assertNotIn("not read", out)
                self.stage(name, "one\n")

    def test_a_file_that_is_not_read_is_named(self):
        self.stage("a.md", "plain\n")
        rc, out = self.scan("--staged")
        self.assertNotIn("not read", out)
        for name, data in (("u16.txt", ("see " + FAKE_HOME + "\n").encode("utf-16")), ("zero.txt", b"one\0two\n")):
            (self.repo / name).write_bytes(data)
            self.git("add", name)
        rc, out = self.scan("--staged")
        self.assertEqual(rc, 0, out)
        self.assertIn("not read (NUL bytes): u16.txt", out)
        self.assertIn("not read (NUL bytes): zero.txt", out)
        self.assertNotIn("a.md", out)
        rc, out = self.scan("--staged", "--json")
        self.assertEqual(json.loads(out)["unread"], ["u16.txt", "zero.txt"])

    def test_every_line_of_a_copied_or_renamed_file_is_read(self):
        body = "".join(f"line {i}\n" for i in range(12)) + "see " + FAKE_HOME + "\n"
        self.stage("old.txt", body)
        self.git("commit", "-q", "-m", "base")
        for copies in (True, False):
            with self.subTest(copies=copies):
                if copies:
                    self.git("config", "diff.renames", "copies")
                    self.stage("old.txt", body + "more\n")
                else:
                    self.git("config", "--unset", "diff.renames")
                    self.git("rm", "-q", "-f", "old.txt")
                self.stage("new.txt", body + "last\n")
                rc, out = self.scan("--staged")
                self.assertEqual(rc, 1, out)
                self.assertIn("new.txt:13  user-folder", out)

    def test_a_hit_carries_the_real_file_name(self):
        text = "see " + FAKE_HOME + "\n"
        for name in ("with space.txt", "we" + chr(34) + "ird.txt", "ta" + chr(9) + "b x.txt", "back" + BS + "t.txt",
                     "bell" + chr(7) + ".txt", "plain.txt", "caf" + chr(233) + ".txt"):
            with self.subTest(name):
                blob = self.outside / "blob.txt"
                blob.write_text(text, encoding="utf-8")
                sha = self.git("hash-object", "-w", str(blob)).stdout.decode().strip()
                self.git("read-tree", "--empty")
                self.git("-c", "core.protectNTFS=false", "update-index", "--add", "--cacheinfo",
                         "100644," + sha + "," + name)
                rc, out = self.scan("--staged", "--json")
                self.assertEqual([h["where"] for h in json.loads(out)["hits"]], [name], out)
                accept = [{"rule": "user-folder", "file": name, "reason": "an invented path"}]
                (self.repo / ".pii-scan.json").write_text(json.dumps({"accepted": accept}), encoding="utf-8")
                rc, out = self.scan("--staged")
                (self.repo / ".pii-scan.json").unlink()
                self.assertEqual(rc, 0, out)

    def test_a_scan_from_a_subfolder_reads_the_whole_diff(self):
        self.git("config", "diff.relative", "true")
        self.stage("sub/a.md", "plain\n")
        self.stage("top.md", "see " + FAKE_HOME + "\n")
        r = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(self.repo / "sub"), "--staged"],
                           capture_output=True, text=True, env=_env())
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("top.md:1  user-folder", r.stdout)

    def test_a_link_that_became_a_file_is_read(self):
        self.stage("i.md", "target")
        sha = self.git("rev-parse", ":i.md").stdout.decode().strip()
        self.git("update-index", "--cacheinfo", "120000," + sha + ",i.md")
        self.git("commit", "-q", "-m", "a link")
        blob = self.outside / "new.md"
        blob.write_text("see " + FAKE_HOME + "\n", encoding="utf-8")
        sha = self.git("hash-object", "-w", str(blob)).stdout.decode().strip()
        self.git("update-index", "--cacheinfo", "100644," + sha + ",i.md")
        rc, out = self.scan("--staged")
        self.assertEqual(rc, 1, out)
        self.assertIn("i.md:1  user-folder", out)

    def test_a_file_name_is_read_when_no_line_changed(self):
        self.stage("old.md", "the same text\n")
        self.git("commit", "-q", "-m", "one")
        self.git("mv", "old.md", FAKE_MAIL + ".md")
        rc, out = self.scan("--staged")
        self.assertEqual(rc, 1, out)
        self.assertIn("email-address", out)
        self.assertNotIn(FAKE_MAIL, out)
        self.git("commit", "-q", "-m", "two")
        for text in ("", "a\0b"):  # an empty file, a binary one
            with self.subTest(text):
                self.stage(FAKE_MAIL + ".bin", text)
                rc, out = self.scan("--staged")
                self.assertEqual(rc, 1, out)
                self.assertIn("email-address", out)

    def test_identity_blocks_a_personal_address(self):
        self.git("config", "user.email", FAKE_MAIL)
        self.stage("e.md", "clean\n")
        rc, out = self.scan("--staged")
        self.assertEqual(rc, 1, out)
        self.assertIn("author-email", out)
        self.assertNotIn(FAKE_MAIL, out)

    def test_names_list_runs_when_present(self):
        names = self.outside / "names.txt"
        names.write_text("# invented\n" + FAKE_TERM + "\n", encoding="utf-8")
        self.stage("f.md", "a note about " + FAKE_TERM + " here\n")
        rc, out = self.scan("--staged", "--names-file", str(names))
        self.assertEqual(rc, 1, out)
        self.assertIn("owner-name  entry #1", out)
        self.assertNotIn(FAKE_TERM, out)

    def test_no_names_list_is_a_note_not_a_failure(self):
        self.stage("g.md", "clean\n")
        rc, out = self.scan("--staged")
        self.assertEqual(rc, 0, out)
        self.assertIn("NOT-RUN", out)

    def test_policy_accepts_one_fixture_file(self):
        self.stage(".pii-scan.json", '{"accepted": [{"rule": "drive-path", "file": "fixture.py"}]}\n')
        self.stage("fixture.py", "P = '" + FAKE_DRIVE + "'\n")
        rc, out = self.scan("--staged")
        self.assertEqual(rc, 0, out)
        self.assertIn("1 accepted", out)

    def test_tree_and_identities(self):
        self.stage("h.md", "clean\n")
        self.git("commit", "-q", "-m", "init", "--no-verify")
        rc, out = self.scan("--tree", "--identities")
        self.assertEqual(rc, 0, out)
        (self.repo / "h.md").write_text("see " + FAKE_HOME + "\n", encoding="utf-8")
        self.git("add", "h.md")
        rc, out = self.scan("--tree")
        self.assertEqual(rc, 1, out)

    def arm(self):
        """Commit the real hook plus a shim that runs the real scanner on the hook's work tree."""
        shim = ("import os, runpy, sys\nsys.argv = [" + repr(str(SCRIPT)) + "] + sys.argv[1:] + "
                "['--repo', os.getcwd()]\nrunpy.run_path(" + repr(str(SCRIPT)) + ", run_name='__main__')\n")
        self.stage("tools/pii_scan.py", shim)
        (self.repo / ".githooks").mkdir()
        shutil.copy(HOOK, self.repo / ".githooks" / "pre-commit")
        self.git("add", ".githooks/pre-commit")
        self.git("commit", "-q", "-m", "arm")
        self.git("config", "core.hooksPath", ".githooks")

    def commit(self, where, env):
        return subprocess.run(["git", "-C", str(where), "commit", "-q", "-m", "x"],
                              capture_output=True, text=True, env=env)

    def history_repo(self):
        """An address in a file since removed, and one in a commit message: both only in history."""
        self.stage("a.md", "write to " + FAKE_MAIL + "\n")
        self.git("commit", "-q", "--no-verify", "-m", "add the address")
        self.stage("a.md", "gone\n")
        self.git("commit", "-q", "--no-verify", "-m", "drop it, says " + FAKE_MAIL)
        r = self.git("log", "--reverse", "--format=%H")
        return r.stdout.decode().split()

    def policy(self, *entries):
        (self.repo / ".pii-scan.json").write_text(json.dumps({"accepted": list(entries)}), encoding="utf-8")

    def test_history_finds_what_the_tree_no_longer_holds(self):
        first, second = self.history_repo()
        self.assertEqual(self.scan("--tree")[0], 0)
        rc, out = self.scan("--history")
        self.assertEqual(rc, 1, out)
        self.assertIn(f"history {first[:7]}", out)
        self.assertIn(f"message {second[:7]}", out)
        self.assertNotIn(FAKE_MAIL, out)

    def test_history_hit_is_accepted_by_rule_and_commit(self):
        first, second = self.history_repo()
        self.policy({"rule": "email-address", "commit": first[:7]}, {"rule": "email-address", "commit": second})
        rc, out = self.scan("--history")
        self.assertEqual(rc, 0, out)
        self.assertIn("0 hit(s), 2 accepted", out)

    def test_a_commit_entry_accepts_nothing_else(self):
        first, second = self.history_repo()
        for entry in ({"rule": "email-address", "commit": first[:7]},   # the other commit still blocks
                      {"rule": "user-folder", "commit": second[:7]},    # another rule
                      {"rule": "*", "commit": second[:7]},              # a wildcard rule is not taken
                      {"rule": "email-address", "commit": ""},          # nor an empty or short commit
                      {"rule": "email-address", "commit": second[:4]},
                      {"rule": "email-address", "commit": second[:7], "file": "a.md"}):  # a file, not the message
            self.policy(entry)
            rc, out = self.scan("--history")
            self.assertEqual(rc, 1, (entry, out))
            self.assertIn(f"message {second[:7]}", out)

    def test_an_entry_with_a_file_accepts_that_file_only(self):
        for name in ("a.md", "b.md"):
            self.stage(name, "write to " + FAKE_MAIL + "\n")
        self.git("commit", "-q", "--no-verify", "-m", "add two")
        for name in ("a.md", "b.md"):
            self.stage(name, "gone\n")
        self.git("commit", "-q", "--no-verify", "-m", "drop both")
        first = self.git("log", "--reverse", "--format=%H").stdout.decode().split()[0]
        self.policy({"rule": "email-address", "commit": first[:7], "file": "a.md"})
        rc, out = self.scan("--history")
        self.assertEqual(rc, 1, out)
        self.assertIn("1 hit(s), 1 accepted", out)
        self.assertIn("b.md", out)

    def test_a_commit_entry_does_not_open_the_tree(self):
        first, _ = self.history_repo()
        self.stage("a.md", "write to " + FAKE_MAIL + "\n")
        self.policy({"rule": "email-address", "commit": first[:7]})
        self.assertEqual(self.scan("--tree")[0], 1)
        self.assertEqual(self.scan("--staged")[0], 1)

    @unittest.skipUnless(shutil.which("sh"), "no POSIX shell")
    def test_hook_blocks_a_commit(self):
        self.arm()
        self.stage("i.md", "see " + FAKE_HOME + "\n")
        r = self.commit(self.repo, _env())
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("PII barrier blocked", r.stderr)
        self.assertNotIn(FAKE_USER, r.stdout + r.stderr)
        self.git("rm", "-q", "--cached", "i.md")
        self.stage("j.md", "clean\n")
        r = self.commit(self.repo, _env())
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    @unittest.skipUnless(shutil.which("sh"), "no POSIX shell")
    def test_hook_blocks_in_a_worktree_with_a_names_list(self):
        # core.hooksPath is the clone's config, so a worktree runs the same hook. The names list
        # sits outside every repo; inside a worktree hook it must still read as outside.
        names = self.outside / "names.txt"
        names.write_text(FAKE_TERM + "\n", encoding="utf-8")
        env = _env(WARDEN_NAMES_FILE=str(names))
        self.arm()
        wt = self.outside / "wt"
        self.git("worktree", "add", "-q", str(wt), "-b", "wt-branch")
        got = subprocess.run(["git", "-C", str(wt), "config", "--get", "core.hooksPath"],
                             capture_output=True, text=True).stdout.strip()
        self.assertEqual(got, ".githooks")
        (wt / "k.md").write_text("see " + FAKE_HOME + " and " + FAKE_TERM + "\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(wt), "add", "k.md"], check=True, env=env)
        r = self.commit(wt, env)
        out = r.stdout + r.stderr
        self.assertNotEqual(r.returncode, 0, out)
        self.assertIn("user-folder", out)
        self.assertIn("owner-name  entry #1", out)
        self.assertNotIn("NOT-RUN", out)
        self.assertNotIn(FAKE_TERM, out)
        subprocess.run(["git", "-C", str(wt), "rm", "-q", "--cached", "k.md"], check=True, env=env)
        (wt / "l.md").write_text("clean\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(wt), "add", "l.md"], check=True, env=env)
        r = self.commit(wt, env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
