#!/usr/bin/env python3
"""push_gate.public_branch: a branch carrying commits not on the remote's main is not pushed to a
public repository (observation 0441; owner decision 2026-10-17), unless it is a fast-forward of that
main with no merge commit (P-2026-11-04-01, owner 2026-11-04) whose range passes the leak checks
(push_gate.public_leak, hard). Main itself is not pushed to a public repo (push_gate.public_main):
the PR is the merge path there.

Fixture repos only, no network: the remote's URL reads as a GitHub repository, and a git
`insteadOf` rewrite sends every git call to a local bare repo. The visibility lookup is stubbed: a
seeded cache file in the test state folder, or a stub `gh` named by GATEWARDEN_GH.

Run: python -m unittest test_hooks_public_branch
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOOKS = HERE / "hooks"
PY = sys.executable
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
SLUG = "acme/widgets"
URL = f"https://github.com/{SLUG}.git"
RULE = "push_gate.public_branch"
MAIN_RULE = "push_gate.public_main"
LEAK_RULE = "push_gate.public_leak"

sys.path.insert(0, str(HOOKS))
import push_gate  # noqa: E402
from _scratch import force_rmtree  # noqa: E402
from _load import budget_env, copy_template, make_template, run_git  # noqa: E402
import _inproc


def git(cwd, *args):
    return run_git(["git", "-c", "user.name=gatewarden-test", "-c", "user.email=gatewarden-test",
                    "-c", "commit.gpgsign=false", *args], cwd, capture_output=True, text=True,
                   creationflags=NO_WINDOW, stdin=subprocess.DEVNULL).stdout.strip()


def commit(work, name, text):
    Path(work, name).write_text(text)
    git(work, "add", name)
    git(work, "commit", "-m", f"add {name}")


class PublicBranchBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        make_template(cls, cls.build)

    @staticmethod
    def build(tmp):
        remote, work = os.path.join(tmp, "remote.git"), os.path.join(tmp, "work")
        os.makedirs(os.path.join(tmp, "state"))
        git(tmp, "init", "--bare", "-b", "main", remote)
        git(tmp, "clone", remote, work)
        git(work, "checkout", "-b", "main")
        commit(work, "a.txt", "0\n")
        git(work, "push", "-u", "origin", "main")
        # The remote reads as a GitHub repo; insteadOf keeps every git call local.
        git(work, "config", "remote.origin.url", URL)
        git(work, "config", f"url.{Path(remote).as_posix()}.insteadOf", URL)
        git(work, "fetch", "origin")
        # The repo's pre-push leak check (pii_guard's place on the rig): a stub that refuses an added
        # line holding LEAKME and records each run, armed repo-locally so no machine hook is read.
        hooks_dir = os.path.join(tmp, "githooks")
        os.makedirs(hooks_dir)
        with open(os.path.join(hooks_dir, "pre-push"), "w", newline="\n") as fh:
            fh.write("#!/bin/sh\n"
                     "echo \"$1\" >> \"$(dirname \"$0\")/ran.txt\"\n"
                     "while read lref lsha rref rsha; do\n"
                     "  if git log -p --format= \"$lsha\" \"^$rsha\" | grep -q LEAKME; then\n"
                     "    echo \"leak check: an added line holds a listed word\" >&2; exit 1\n"
                     "  fi\n"
                     "done\n"
                     "exit 0\n")
        os.chmod(os.path.join(hooks_dir, "pre-push"), 0o755)  # git ignores a hook without the bit (Linux)
        git(work, "config", "core.hooksPath", Path(hooks_dir).as_posix())

    def setUp(self):
        self.tmp = copy_template(self.template, "gw-public-")
        self.addCleanup(force_rmtree, self.tmp)
        self.state = os.path.join(self.tmp, "state")
        self.remote = os.path.join(self.tmp, "remote.git")
        self.work = os.path.join(self.tmp, "work")
        self.mode = "guard"
        self.gh = os.path.join(self.tmp, "no-such-gh")  # a lookup that fails unless a test stubs one
        self.ssh = os.path.join(self.tmp, "no-such-ssh")  # never the machine's own ssh
        self.hooks_dir = os.path.join(self.tmp, "githooks")
        self.hook_log = os.path.join(self.hooks_dir, "ran.txt")

    def env(self):
        return {"GATEWARDEN_STATE": self.state, "GATEWARDEN_MODE": self.mode, "GATEWARDEN_GH": self.gh,
                "GATEWARDEN_SSH": self.ssh}

    def run_hook(self, cmd):
        full = {k: v for k, v in os.environ.items() if not k.startswith("GATEWARDEN_")}
        full.update(self.env())
        ev = {"session_id": "s1", "hook_event_name": "PreToolUse", "tool_name": "Bash",
              "tool_input": {"command": cmd}, "cwd": self.work}
        if os.environ.get("GATEWARDEN_TEST_SUBPROCESS") != "1":
            return _inproc.run_hook("push_gate.py", json.dumps(ev), full)  # in this process (observation 0725)
        budget_env(full)  # load tolerance (_load.py)
        p = subprocess.run([PY, str(HOOKS / "push_gate.py")], input=json.dumps(ev), capture_output=True,
                           text=True, encoding="utf-8", env=full, timeout=60, creationflags=NO_WINDOW)
        return p.returncode, p.stdout, p.stderr

    def seed(self, private, age=0.0):
        with open(os.path.join(self.state, "repo-visibility.json"), "w", encoding="utf-8") as fh:
            json.dump({f"github.com/{SLUG}": {"private": private, "checked_at": time.time() - age}}, fh)

    def cache(self):
        with open(os.path.join(self.state, "repo-visibility.json"), encoding="utf-8") as fh:
            return json.load(fh)

    def stub_gh(self, answer):
        """A stub gh that records its arguments and prints `answer` (true/false)."""
        script = os.path.join(self.tmp, "gh_stub.py")
        self.gh_log = os.path.join(self.tmp, "gh-called.txt")
        Path(script).write_text(
            "import sys\n"
            f"open({self.gh_log!r}, 'a').write(' '.join(sys.argv[1:]) + '\\n')\n"
            f"print({answer!r})\n")
        self.gh = json.dumps([PY, script])

    def ready(self, n):
        """A live intent and a CI stamp for HEAD, so only the public-branch rule can refuse."""
        # Signed under the gate's own scratch key (R6): the writers use the same state folder.
        env = {**os.environ, "GATEWARDEN_STATE": self.state}
        p = subprocess.run([PY, str(HOOKS / "push_gate.py"), "intend", "--repo", self.work, "--max", str(n)],
                           capture_output=True, text=True, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL,
                           env=env)
        self.assertEqual(p.returncode, 0, p.stderr)
        p = subprocess.run([PY, str(HOOKS / "ci_stamp.py"), "run", "--repo", self.work, "--", PY, "-c",
                            "raise SystemExit(0)"], capture_output=True, text=True, creationflags=NO_WINDOW,
                           stdin=subprocess.DEVNULL, env=env)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def feature(self, n=2):
        git(self.work, "checkout", "-b", "feature")
        for i in range(n):
            commit(self.work, f"f{i}.txt", f"{i}\n")

    def stale_feature(self, n=2):
        """A branch whose base is no longer the remote's main tip: not a fast-forward."""
        self.feature(n)
        git(self.work, "checkout", "main")
        commit(self.work, "m.txt", "moved\n")
        git(self.work, "push", "origin", "main")  # fixture step, outside the hook
        git(self.work, "checkout", "feature")

    def events(self):
        try:
            with open(os.path.join(self.state, "events.jsonl"), encoding="utf-8") as fh:
                return [json.loads(x) for x in fh if x.strip()]
        except OSError:
            return []


class PublicBranchGuardTests(PublicBranchBase):
    def test_public_branch_with_commits_off_main_is_refused(self):
        self.seed(private=False)
        self.stale_feature(2)
        self.ready(2)
        code, _, err = self.run_hook("git push -u origin feature")
        self.assertEqual(code, 2, err)
        self.assertIn("feature", err)
        self.assertIn("2 commits not on origin/main", err)
        self.assertIn("public", err)
        self.assertIn("not a fast-forward", err)
        self.assertIn("rebase", err)
        self.assertIn("private remote", err)
        self.assertEqual([e["outcome"] for e in self.events() if e["rule"] == RULE], ["blocked"])

    def test_refused_before_the_intent_and_stamp_are_asked_for(self):
        self.seed(private=False)
        self.stale_feature(1)
        code, _, err = self.run_hook("git push origin feature")
        self.assertEqual(code, 2)
        self.assertIn("1 commit not on origin/main", err)
        self.assertNotIn("intent", err.split("\n")[1])

    def test_main_pushed_straight_to_a_public_repo_is_refused(self):
        # P-2026-11-04-01: the PR is the merge path on a public repo; main itself is never pushed.
        self.seed(private=False)
        commit(self.work, "b.txt", "1\n")
        self.ready(1)
        code, _, err = self.run_hook("git push origin main")
        self.assertEqual(code, 2, err)
        self.assertIn("main", err)
        self.assertIn("PR", err)
        self.assertEqual([e["outcome"] for e in self.events() if e["rule"] == MAIN_RULE], ["blocked"])

    def test_branch_pushed_onto_the_public_main_is_refused(self):
        self.seed(private=False)
        self.feature(1)
        self.ready(1)
        code, _, err = self.run_hook("git push origin feature:main")
        self.assertEqual(code, 2, err)
        self.assertIn("PR", err)

    def test_private_main_push_is_unchanged(self):
        self.seed(private=True)
        commit(self.work, "b.txt", "1\n")
        self.ready(1)
        code, out, err = self.run_hook("git push origin main")
        self.assertEqual(code, 0, err)
        self.assertNotIn("public", out)

    def test_force_push_of_a_fast_forward_branch_is_refused(self):
        self.seed(private=False)
        self.feature(1)
        self.ready(1)
        for cmd in ("git push --force origin feature", "git push origin +feature", "git push -f origin feature"):
            with self.subTest(line=cmd):
                code, _, err = self.run_hook(cmd)
                self.assertEqual(code, 2, cmd)
                self.assertIn("force", err, cmd)

    def test_delete_of_a_public_branch_is_refused(self):
        self.seed(private=False)
        code, _, err = self.run_hook("git push origin :feature")
        self.assertEqual(code, 2, err)
        self.assertIn("delete", err)

    def test_tag_push_is_never_passed_as_a_fast_forward_branch(self):
        self.seed(private=False)
        commit(self.work, "b.txt", "1\n")
        git(self.work, "tag", "v1")
        self.ready(1)
        _, out, _ = self.run_hook("git push origin v1")
        self.assertNotIn("fast-forward", out)
        self.assertFalse(os.path.exists(self.hook_log))

    def test_private_repo_branch_push_is_unchanged(self):
        self.seed(private=True)
        self.feature(2)
        self.ready(2)
        code, out, err = self.run_hook("git push -u origin feature")
        self.assertEqual(code, 0, err)
        self.assertNotIn("visibility unknown", out)
        self.assertFalse(os.path.exists(self.hook_log))  # no leak check run on a private push

    def test_unknown_visibility_falls_back_and_says_so(self):
        self.feature(2)
        self.ready(2)
        code, out, err = self.run_hook("git push -u origin feature")
        self.assertEqual(code, 0, err)
        self.assertIn("visibility unknown", json.loads(out)["hookSpecificOutput"]["additionalContext"])

    def test_branch_with_nothing_off_main_passes(self):
        self.seed(private=False)
        git(self.work, "branch", "mirror-of-main")
        commit(self.work, "b.txt", "1\n")
        git(self.work, "push", "origin", "main")  # fixture step, outside the hook
        git(self.work, "checkout", "mirror-of-main")
        git(self.work, "merge", "--ff-only", "main")
        code, out, err = self.run_hook("git push origin mirror-of-main")
        self.assertEqual(code, 0, err)

    def test_branch_built_on_a_stale_local_main_is_refused(self):
        # 0441: the public main was fresh-started; the local main still holds the old history.
        self.seed(private=False)
        for i in range(3):
            commit(self.work, f"old{i}.txt", f"{i}\n")
        fresh = os.path.join(self.tmp, "fresh")
        git(self.tmp, "init", "-b", "main", fresh)
        commit(fresh, "new.txt", "new\n")
        git(fresh, "push", "--force", self.remote, "main")  # fixture step: the rewrite on the remote
        self.feature(1)
        self.ready(5)
        code, _, err = self.run_hook("git push -u origin feature")
        self.assertEqual(code, 2, err)
        self.assertIn("not in this clone", err)
        self.assertIn("feature", err)


    def test_refusal_and_pass_use_the_global_rule_words(self):
        # Observation 0734: the owner's rule and the hook name one stop point, before the branch push.
        self.seed(private=False)
        self.stale_feature(2)
        self.ready(2)
        code, _, err = self.run_hook("git push -u origin feature")
        self.assertEqual(code, 2, err)
        self.assertIn("a public repo: stop before the branch push; a pushed branch is already public",
                      " ".join(err.split()))

    def test_fast_forward_pass_says_a_pushed_branch_is_already_public(self):
        self.seed(private=False)
        self.feature(2)
        self.ready(2)
        code, out, err = self.run_hook("git push -u origin feature")
        self.assertEqual(code, 0, err)
        note = " ".join(json.loads(out)["hookSpecificOutput"]["additionalContext"].split())
        self.assertIn("a pushed branch is already public", note)

    def test_fast_forward_branch_passes_and_says_it_goes_public(self):
        # P-2026-11-04-01: a branch built on today's main with linear new work passes; the PR lands it.
        self.seed(private=False)
        self.feature(2)
        self.ready(2)
        code, out, err = self.run_hook("git push -u origin feature")
        self.assertEqual(code, 0, err)
        note = json.loads(out)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("fast-forward of origin/main", note)
        self.assertIn("2 new commits become public", note)
        self.assertIn("leak check passed", note)
        self.assertEqual([e["outcome"] for e in self.events() if e["rule"] == RULE], ["passed"])
        self.assertEqual(Path(self.hook_log).read_text().split(), ["origin"])  # the hook ran once, before the pass

    def test_leak_in_the_pushed_range_is_refused(self):
        self.seed(private=False)
        self.feature(1)
        commit(self.work, "notes.txt", "LEAKME\n")
        self.ready(2)
        code, _, err = self.run_hook("git push -u origin feature")
        self.assertEqual(code, 2, err)
        self.assertIn("leak check", err)
        self.assertIn("pre-push", err)
        self.assertEqual([e["outcome"] for e in self.events() if e["rule"] == LEAK_RULE], ["blocked"])

    def test_leak_refusal_holds_in_watch_mode(self):
        self.mode = "watch"
        self.seed(private=False)
        self.feature(1)
        commit(self.work, "notes.txt", "LEAKME\n")
        self.ready(2)
        code, _, err = self.run_hook("git push -u origin feature")
        self.assertEqual(code, 2, err)

    def test_secret_shaped_value_in_the_range_is_refused_unechoed(self):
        self.seed(private=False)
        self.feature(1)
        token = "ghp_" + "Ab3" * 12
        commit(self.work, "cfg.txt", f"token = {token}\n")
        self.ready(2)
        code, out, err = self.run_hook("git push -u origin feature")
        self.assertEqual(code, 2, err)
        self.assertIn("secret-shaped", err)
        self.assertNotIn(token, err + out)
        self.assertFalse(os.path.exists(self.hook_log))  # refused before the hook ran

    @unittest.skipIf(os.name == "nt", "Windows has no executable bit")
    def test_non_executable_leak_check_is_refused_never_passed(self):
        self.seed(private=False)
        os.chmod(os.path.join(self.hooks_dir, "pre-push"), 0o644)
        self.feature(1)
        self.ready(1)
        code, _, err = self.run_hook("git " + "push -u origin feature")
        self.assertEqual(code, 2, err)
        self.assertIn("not run", err)
        self.assertFalse(os.path.exists(self.hook_log))

    def test_no_armed_leak_check_is_refused_never_passed(self):
        self.seed(private=False)
        os.remove(os.path.join(self.hooks_dir, "pre-push"))
        self.feature(1)
        self.ready(1)
        code, _, err = self.run_hook("git push -u origin feature")
        self.assertEqual(code, 2, err)
        self.assertIn("not run", err)
        self.assertEqual([e["outcome"] for e in self.events() if e["rule"] == LEAK_RULE], ["blocked"])

    def test_fast_forward_pass_still_asks_for_the_intent_and_stamp(self):
        self.seed(private=False)
        self.feature(1)
        code, _, err = self.run_hook("git push origin feature")
        self.assertEqual(code, 2, err)
        self.assertIn("intent", err)
        self.assertNotIn("not a fast-forward", err)

    def test_merge_commit_in_the_range_is_refused(self):
        # A merge can carry history the remote's main never had, even when main's tip is an ancestor.
        self.seed(private=False)
        git(self.work, "checkout", "-b", "side")
        commit(self.work, "s.txt", "side\n")
        git(self.work, "checkout", "main")
        git(self.work, "checkout", "-b", "feature")
        commit(self.work, "f.txt", "f\n")
        git(self.work, "merge", "--no-ff", "-m", "merge side", "side")
        self.ready(5)
        code, _, err = self.run_hook("git push -u origin feature")
        self.assertEqual(code, 2, err)
        self.assertIn("merge commit", err)


class PublicBranchModeTests(PublicBranchBase):
    def test_watch_logs_and_lets_the_push_run(self):
        self.mode = "watch"
        self.seed(private=False)
        self.stale_feature(2)
        self.ready(2)
        code, out, err = self.run_hook("git push -u origin feature")
        self.assertEqual(code, 0, err)
        self.assertNotIn("public", out)
        self.assertEqual([e["outcome"] for e in self.events() if e["rule"] == RULE], ["logged"])

    def test_nudge_tells_claude_and_lets_the_push_run(self):
        self.mode = "nudge"
        self.seed(private=False)
        self.stale_feature(2)
        self.ready(2)
        code, out, err = self.run_hook("git push -u origin feature")
        self.assertEqual(code, 0, err)
        self.assertIn("2 commits not on origin/main", json.loads(out)["hookSpecificOutput"]["additionalContext"])
        self.assertEqual([e["outcome"] for e in self.events() if e["rule"] == RULE], ["nudged"])

    def test_public_main_watch_logs_and_lets_the_push_run(self):
        self.mode = "watch"
        self.seed(private=False)
        commit(self.work, "b.txt", "1\n")
        self.ready(1)
        code, _, err = self.run_hook("git push origin main")
        self.assertEqual(code, 0, err)
        self.assertEqual([e["outcome"] for e in self.events() if e["rule"] == MAIN_RULE], ["logged"])

    def test_rule_is_settable_by_the_review_tool(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GATEWARDEN_")}
        env["GATEWARDEN_STATE"] = self.state
        for rule in (RULE, MAIN_RULE):
            p = subprocess.run([PY, str(HOOKS / "warden_review.py"), "set", rule, "guard"], capture_output=True,
                               text=True, env=env, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_leak_rule_is_hard_and_cannot_be_relaxed(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GATEWARDEN_")}
        env["GATEWARDEN_STATE"] = self.state
        p = subprocess.run([PY, str(HOOKS / "warden_review.py"), "set", LEAK_RULE, "watch"], capture_output=True,
                           text=True, env=env, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)
        self.assertNotEqual(p.returncode, 0, p.stdout + p.stderr)


class VisibilityLookupTests(PublicBranchBase):
    def test_fresh_cache_makes_no_lookup(self):
        self.seed(private=False)
        self.stub_gh("true")
        self.stale_feature(1)
        self.ready(1)
        code, _, _ = self.run_hook("git push origin feature")
        self.assertEqual(code, 2)
        self.assertFalse(os.path.exists(self.gh_log))

    def test_stale_cache_is_refreshed_by_one_read_only_call(self):
        self.seed(private=True, age=10 * 86400)
        self.stub_gh("false")
        self.stale_feature(1)
        self.ready(1)
        code, _, err = self.run_hook("git push origin feature")
        self.assertEqual(code, 2, err)
        self.assertEqual(Path(self.gh_log).read_text().split(), ["api", f"repos/{SLUG}", "--jq", ".private"])
        self.assertIs(self.cache()[f"github.com/{SLUG}"]["private"], False)

    def test_failed_lookup_is_not_cached(self):
        self.stub_gh("not json")
        self.feature(1)
        self.ready(1)
        code, out, err = self.run_hook("git push origin feature")
        self.assertEqual(code, 0, err)
        self.assertIn("visibility unknown", out)
        self.assertFalse(os.path.exists(os.path.join(self.state, "repo-visibility.json")))

    def test_visibility_command_reads_the_cache(self):
        self.seed(private=False)
        env = {k: v for k, v in os.environ.items() if not k.startswith("GATEWARDEN_")}
        env.update(self.env())
        p = subprocess.run([PY, str(HOOKS / "push_gate.py"), "visibility", "--repo", self.work],
                           capture_output=True, text=True, env=env, creationflags=NO_WINDOW,
                           stdin=subprocess.DEVNULL)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn(f"{SLUG}: public", p.stdout)


class HostAliasTests(PublicBranchBase):
    """Observation 0976: an ssh host alias in a remote address is still GitHub when ssh says so. ssh is always
    a stub here; the machine's own ssh configuration is never read."""
    ALIAS = f"git@work-alias:{SLUG}.git"

    def alias(self, answer="", url=ALIAS, code=0):
        """origin at `url`, and a stub ssh that records its arguments and prints `answer`."""
        git(self.work, "config", "--add", f"url.{Path(self.remote).as_posix()}.insteadOf", url)
        git(self.work, "config", "remote.origin.url", url)
        script = os.path.join(self.tmp, "ssh_stub.py")
        self.ssh_log = os.path.join(self.tmp, "ssh-called.txt")
        Path(script).write_text(
            "import sys\n"
            f"open({self.ssh_log!r}, 'a').write(' '.join(sys.argv[1:]) + '\\n')\n"
            f"print({answer!r})\n"
            f"sys.exit({code})\n")
        self.ssh = json.dumps([PY, script])

    def asked(self):
        return Path(self.ssh_log).read_text().splitlines() if os.path.exists(self.ssh_log) else []

    def visibility(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GATEWARDEN_")}
        env.update(self.env())
        p = subprocess.run([PY, str(HOOKS / "push_gate.py"), "visibility", "--repo", self.work],
                           capture_output=True, text=True, env=env, creationflags=NO_WINDOW,
                           stdin=subprocess.DEVNULL)
        self.assertEqual(p.returncode, 0, p.stderr)
        return p.stdout + p.stderr

    def test_an_alias_of_github_is_held_to_the_public_branch_rule(self):
        self.seed(private=False)
        self.alias("user git\nhostname github.com\nidentityfile some-file")
        self.stale_feature(1)
        self.ready(1)
        code, _, err = self.run_hook("git push origin feature")
        self.assertEqual(code, 2, err)
        self.assertIn(f"{SLUG} is a public repository", err)
        self.assertNotIn("some-file", err)
        self.assertEqual(set(self.asked()), {"-G -- work-alias"})

    def test_main_through_an_alias_of_github_is_refused(self):
        self.seed(private=False)
        self.alias("hostname ssh.github.com\nport 443", f"ssh://git@work-alias/{SLUG}.git")
        commit(self.work, "b.txt", "1\n")
        self.ready(1)
        code, _, err = self.run_hook("git push origin main")
        self.assertEqual(code, 2, err)
        self.assertEqual([e["outcome"] for e in self.events() if e["rule"] == MAIN_RULE], ["blocked"])

    def test_visibility_command_reads_an_alias(self):
        self.seed(private=False)
        self.alias("hostname github.com\nidentityfile some-file")
        said = self.visibility()
        self.assertIn(f"{SLUG}: public", said)
        self.assertNotIn("some-file", said)

    def test_a_github_name_counts_when_ssh_cannot_say(self):
        self.seed(private=False)
        for answer, code in (("", 255), ("user git", 0), ("hostname github-work", 0)):
            self.alias(answer, f"git@github-work:{SLUG}.git", code)
            self.assertIn(f"{SLUG}: public", self.visibility(), answer)
        self.alias("", f"GitHub-Work:{SLUG}")
        self.assertIn(f"{SLUG}: public", self.visibility())
        self.assertEqual(self.asked()[-1], "-G -- GitHub-Work")  # ssh matches an alias as written
        self.ssh = os.path.join(self.tmp, "no-such-ssh")
        self.assertIn(f"{SLUG}: public", self.visibility())

    def test_an_alias_of_another_host_is_no_github_remote(self):
        self.seed(private=False)
        for host, answer, code in (("github-mirror", "hostname gitlab.com", 0),
                                   ("work-alias", "hostname github.com.evil.example", 0),
                                   ("work-alias", "hostname work-alias", 0), ("work-alias", "", 255),
                                   ("github.example.com", "", 255)):
            self.alias(answer, f"git@{host}:{SLUG}.git", code)
            self.assertIn("not a GitHub remote", self.visibility(), host)

    def test_a_branch_to_another_host_still_goes_as_before(self):
        self.seed(private=False)
        self.alias("hostname gitlab.com")
        self.stale_feature(1)
        self.ready(1)
        code, out, err = self.run_hook("git push origin feature")
        self.assertEqual(code, 0, err)
        self.assertIn("visibility unknown (not a GitHub remote)", out)

    def test_a_private_repo_through_an_alias_is_unchanged(self):
        self.seed(private=True)
        self.alias("hostname github.com")
        self.stale_feature(1)
        self.ready(1)
        code, _, err = self.run_hook("git push origin feature")
        self.assertEqual(code, 0, err)

    def test_ssh_is_asked_only_for_a_plain_host_word(self):
        for url in (URL, f"git@github.com:{SLUG}.git", Path(self.remote).as_posix(), "../repos/widgets.git",
                    f"file:///srv/{SLUG}.git", f"https://gitlab.com/{SLUG}.git", f"-oProxyCommand=x:{SLUG}.git",
                    f"ssh://-oProxyCommand=x/{SLUG}.git", f"git@-x:{SLUG}.git", f"git@a b:{SLUG}.git"):
            self.alias("hostname github.com", url)
            self.visibility()
            self.assertEqual(self.asked(), [], url)


class SlugTests(unittest.TestCase):
    def test_github_urls_name_the_repo(self):
        for url in ("https://github.com/Acme/Widgets.git", "https://github.com/acme/widgets",
                    "git@github.com:acme/widgets.git", "ssh://git@github.com/acme/widgets.git",
                    "https://token@github.com/acme/widgets.git/"):
            self.assertEqual(push_gate.github_slug(url), SLUG, url)

    def test_other_remotes_have_no_slug(self):
        for url in ("../repos/widgets.git", "/srv/git/widgets.git", "file:///srv/git/widgets.git", "https://gitlab.com/acme/widgets.git",
                    "https://github.com.evil.example/acme/widgets.git", ""):
            self.assertIsNone(push_gate.github_slug(url), url)


if __name__ == "__main__":
    unittest.main()
