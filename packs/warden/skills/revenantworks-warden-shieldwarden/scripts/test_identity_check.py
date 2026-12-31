"""Tests for identity_check.py. Run: python -m unittest discover -s scripts -p "test_*.py"

Every fixture is invented. Each test runs git in a temporary repo with an isolated global config
(GIT_CONFIG_GLOBAL points at a temp file, GIT_CONFIG_NOSYSTEM=1), so no real identity or config
is read or changed. The canary values must never appear in stdout or stderr, on success or crash.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import identity_check as ic  # noqa: E402

NO_WINDOW = 0x08000000 if os.name == "nt" else 0
# Test addresses are assembled at run time from invented parts on the reserved .test domain,
# so the tracked file holds no address literal and a repo-wide email guard stays meaningful.
def at(local, domain):
    return local + chr(64) + domain


CANARY_EMAIL = at("q.marrowby", "canarymail.test")
ASSISTANT_EMAIL = at("noreply", "assistant.test")
NOREPLY = "4242+octo-handle@users.noreply.github.com"
CANARIES = (CANARY_EMAIL, "marrowby", "canarymail")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.globalcfg = self.root / "global.gitconfig"
        self.globalcfg.write_text("", encoding="utf-8")
        self.home = self.root / "home"
        self.home.mkdir()
        env = {"GIT_CONFIG_GLOBAL": str(self.globalcfg), "GIT_CONFIG_NOSYSTEM": "1",
               "GIT_TERMINAL_PROMPT": "0", "HOME": str(self.home), "USERPROFILE": str(self.home)}
        self.env = mock.patch.dict(os.environ, env)
        self.env.start()
        self.git("init", "-q", "-b", "main")

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def git(self, *args, env=None):
        e = dict(os.environ, **(env or {}))
        return subprocess.run(["git", "-C", str(self.repo), *args], capture_output=True, text=True,
                              env=e, check=True, creationflags=NO_WINDOW).stdout

    def commit(self, name, msg, an="Octo", ae=NOREPLY, cn="Octo", ce=NOREPLY, body="x\n"):
        (self.repo / name).write_text(body, encoding="utf-8")
        self.git("add", name)
        self.git("commit", "-q", "-m", msg, env={"GIT_AUTHOR_NAME": an, "GIT_AUTHOR_EMAIL": ae,
                                                 "GIT_COMMITTER_NAME": cn, "GIT_COMMITTER_EMAIL": ce})
        return self.git("rev-parse", "HEAD").strip()

    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ic.main(list(argv))
        self.assert_no_canary(out.getvalue() + err.getvalue())
        data = json.loads(out.getvalue()) if out.getvalue().strip() else {}
        return code, data

    def assert_no_canary(self, text):
        low = text.lower()
        for c in CANARIES:
            self.assertNotIn(c.lower(), low, "a banned value reached the output")

    def rules(self, data):
        return [f["rule"] for f in data.get("findings", [])]


class IdentityMode(Base):
    def test_range_flags_middle_commit_only(self):
        self.commit("1.txt", "first")
        bad = self.commit("2.txt", "second", cn="Octo", ce=CANARY_EMAIL)
        self.commit("3.txt", "third")
        code, data = self.run_main("identity", "--repo", str(self.repo),
                                   "--range", "HEAD")
        self.assertEqual(code, 1)
        hits = [f for f in data["findings"] if f["rule"] == "non-noreply-committer"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["commit"], bad[:12])
        self.assertNotIn("non-noreply-author", self.rules(data))

    def test_trailer_address(self):
        self.commit("1.txt", f"feat\n\nCo-authored-by: Pal <{CANARY_EMAIL}>\nCo-authored-by: Assistant <{ASSISTANT_EMAIL}>\n")
        code, data = self.run_main("identity", "--repo", str(self.repo),
                                   "--range", "HEAD")
        tr = [f for f in data["findings"] if f["rule"] == "trailer-email-not-allowed"]
        self.assertEqual(len(tr), 1)
        self.assertEqual(tr[0]["field"], "trailer:co-authored-by")

    def test_global_fallback_named_with_one_fix(self):
        self.globalcfg.write_text(f"[user]\n\temail = {NOREPLY}\n\tname = Octo\n", encoding="utf-8")
        code, data = self.run_main("identity", "--repo", str(self.repo))
        self.assertEqual(code, 1)
        nl = [f for f in data["findings"] if f["rule"] == "no-local-identity"]
        self.assertEqual(len(nl), 1)
        self.assertEqual(nl[0]["source"], "global-default")
        self.assertIn("config --local user.email", nl[0]["fix"])
        self.assertIn("use-config-only-off", self.rules(data))

    def test_local_identity_ok(self):
        self.git("config", "--local", "user.email", NOREPLY)
        self.git("config", "--local", "user.useConfigOnly", "true")
        code, data = self.run_main("identity", "--repo", str(self.repo))
        self.assertEqual((code, self.rules(data)), (0, ["identity-ok"]))

    def test_a_variable_that_overrides_the_config_is_judged(self):
        for key, val in (("email", NOREPLY), ("name", "Octo"), ("useConfigOnly", "true")):
            self.git("config", "--local", f"user.{key}", val)
        for who in ("author", "committer"):
            var = f"GIT_{who.upper()}_EMAIL"
            with mock.patch.dict(os.environ, {var: CANARY_EMAIL}):
                code, data = self.run_main("identity", "--repo", str(self.repo))
            self.assertEqual((code, self.rules(data)), (1, ["identity-email-not-allowed"]))
            self.assertEqual((data["findings"][0]["field"], data["findings"][0]["source"]), (f"{who}-email", var))
        with mock.patch.dict(os.environ, {"GIT_AUTHOR_EMAIL": "7+other@users.noreply.github.com"}):
            self.assertEqual(self.run_main("identity", "--repo", str(self.repo))[0], 0)

    def test_no_identity_anywhere(self):
        code, data = self.run_main("identity", "--repo", str(self.repo))
        self.assertEqual(code, 1)
        self.assertEqual(self.rules(data), ["no-identity"])

    def test_root_sweep(self):
        other = self.root / "repo2"
        other.mkdir()
        subprocess.run(["git", "init", "-q", str(other)], check=True, capture_output=True, creationflags=NO_WINDOW)
        subprocess.run(["git", "-C", str(other), "config", "--local", "user.email", CANARY_EMAIL],
                       check=True, capture_output=True, creationflags=NO_WINDOW)
        code, data = self.run_main("identity", "--root", str(self.root))
        self.assertEqual(code, 1)
        wheres = {f["where"] for f in data["findings"]}
        self.assertEqual(wheres, {"repo", "repo2"})
        self.assertIn("identity-email-not-allowed",
                      [f["rule"] for f in data["findings"] if f["where"] == "repo2"])

    def test_a_new_user_needs_no_setup(self):
        """No policy file and no private list: the host's no-reply form is the default rule."""
        self.git("config", "--local", "user.useConfigOnly", "true")
        for address, code, rule in ((NOREPLY, 0, "identity-ok"), (at("octo", "users.noreply.gitlab.com"), 0, "identity-ok"),
                                    (CANARY_EMAIL, 1, "identity-email-not-allowed")):
            with self.subTest(rule=rule, domain=address.partition("@")[2]):
                self.git("config", "--local", "user.email", address)
                got, data = self.run_main("identity", "--repo", str(self.repo))
                self.assertEqual((got, self.rules(data)), (code, [rule]))

    def test_an_address_the_user_allows(self):
        self.git("config", "--local", "user.useConfigOnly", "true")
        self.git("config", "--local", "user.email", CANARY_EMAIL)
        code, data = self.run_main("identity", "--repo", str(self.repo), "--allow-email", r"@canarymail\.test$")
        self.assertEqual((code, self.rules(data)), (0, ["identity-ok"]))

    def test_bad_input_is_one_line_and_exit_3(self):
        for argv in (("identity", "--repo", str(self.home)), ("identity", "--repo", str(self.repo), "--range", "no..such"),
                     ("identity", "--root", str(self.home)), ("identity", "--root", str(self.root / "none")),
                     ("identity", "--repo", str(self.repo), "--allow-email", "(")):
            with self.subTest(argv=argv[-1]):
                code, data = self.run_main(*argv)
                self.assertEqual((code, data["error"]), (3, "input"))

    def test_crash_prints_type_only(self):
        boom = RuntimeError("failed on " + CANARY_EMAIL)
        with mock.patch.object(ic, "folder_identity", side_effect=boom):
            code, data = self.run_main("identity", "--repo", str(self.repo))
        self.assertEqual((code, data), (4, {"error": "internal", "type": "RuntimeError"}))


if __name__ == "__main__":
    unittest.main()
