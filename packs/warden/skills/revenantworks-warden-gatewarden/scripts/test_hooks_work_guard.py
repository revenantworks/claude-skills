#!/usr/bin/env python3
"""Tests for work_guard.py (observations 0563, 0632, 0671, 0711, 0691 via 0725; controls from 0392).

Most cases call work_guard.check() in-process: one import, no Python spawn per case (observation 0725:
per-case process spawns dominate the hook suites on Windows). A few run the hook as Claude Code does,
to prove the exit code and the hard mode.

Run: python -m unittest test_hooks_work_guard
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

from _scratch import force_rmtree

HERE = Path(__file__).resolve().parent
HOOKS = HERE / "hooks"
sys.path.insert(0, str(HOOKS))
import work_guard as wg  # noqa: E402

PY = sys.executable
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def git(cwd, *args):
    return subprocess.run(["git", "-c", "user.name=gatewarden-test", "-c", "user.email=gatewarden-test",
                           "-c", "commit.gpgsign=false", "-c", "core.hooksPath=", *args], cwd=cwd,
                          capture_output=True, text=True, check=True, creationflags=NO_WINDOW,
                          stdin=subprocess.DEVNULL).stdout.strip()


def event(cmd: str, cwd: str, tool: str = "Bash", session: str = "s1") -> dict:
    return {"session_id": session, "hook_event_name": "PreToolUse", "tool_name": tool,
            "tool_input": {"command": cmd}, "cwd": cwd}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="gw-work-")
        self.state = os.path.join(self.tmp, "state")
        self._env = os.environ.get("GATEWARDEN_STATE")
        os.environ["GATEWARDEN_STATE"] = self.state
        self.repo = os.path.join(self.tmp, "repo")
        os.makedirs(self.repo)
        git(self.repo, "init", "-b", "main")
        Path(self.repo, "a.txt").write_text("0\n")
        git(self.repo, "add", "a.txt")
        git(self.repo, "commit", "-m", "base")

    def tearDown(self):
        if self._env is None:
            os.environ.pop("GATEWARDEN_STATE", None)
        else:
            os.environ["GATEWARDEN_STATE"] = self._env
        force_rmtree(self.tmp)

    def rule(self, cmd, tool="Bash", session="s1", cwd=None):
        hit = wg.check(event(cmd, cwd or self.repo, tool, session))
        return hit.rule if hit else None

    def refused(self, rule, cmds, tool="Bash", cwd=None):
        for cmd in cmds:
            self.assertEqual(self.rule(cmd, tool, cwd=cwd), rule, f"{tool}: {cmd!r}")

    def passes(self, cmds, tool="Bash", cwd=None):
        for cmd in cmds:
            self.assertIsNone(self.rule(cmd, tool, cwd=cwd), f"{tool}: {cmd!r}")

    def add_worktree(self):
        git(self.repo, "worktree", "add", "--detach", os.path.join(self.tmp, "wt"))


class StashTests(Base):  # observations 0559, 0563
    def test_one_worktree_stash_passes(self):  # positive control
        self.passes(["git stash", "git stash pop", "git stash -u"])

    def test_shared_checkout_stash_is_refused(self):
        self.add_worktree()
        self.refused("work_guard.stash", ["git stash", "git stash pop", "git stash -u", "git stash push -m wip",
                                          "git stash drop", "git status && git stash apply",
                                          f'git -C "{self.repo}" stash', f'cd "{self.repo}" && git stash',
                                          "bash <<'EOF'\ngit stash\nEOF"])
        self.refused("work_guard.stash", ["git stash", f'Set-Location "{self.repo}"; git stash'], tool="PowerShell")
        self.refused("work_guard.stash", [f'git -C "{self.repo}" stash'], cwd=self.tmp)

    def test_stash_reads_and_text_pass(self):
        self.add_worktree()
        self.passes(["git stash list", "git stash show -p", 'git commit -m "never git stash here"',
                     "echo 'git stash'", "grep -n \"git stash\" notes.md",
                     "cat > notes.md <<'EOF'\ngit stash\nEOF"])


class SedTests(Base):  # observation 0632
    def test_in_place_is_refused(self):
        self.refused("work_guard.sed_inplace", [
            "sed -i 's/a/b/' a.txt", "sed -Ei 's/a/b/' a.txt", "sed -i.bak 's/a/b/' a.txt",
            "sed --in-place=.b 's/a/b/' a.txt", "sed -n -i 's/a/b/' a.txt",
            "find . -name '*.md' -exec sed -i 's/a/b/' {} +", "git ls-files | xargs sed -i 's/a/b/'",
            "python x.py && sed -i 's/a/b/' a.txt && python -m unittest"])

    def test_other_sed_and_text_pass(self):
        self.passes(["sed -n '1,5p' a.txt", "sed -e 's/i/x/' a.txt > b.txt", "sed -f fix.sed a.txt",
                     "sed -ne 's/i/x/p' a.txt", "grep -n \"sed -i\" notes.md",
                     'git commit -m "no sed -i here"', "cat > n.md <<'EOF'\nsed -i 's/a/b/' x\nEOF"])


class NoVerifyTests(Base):  # observation 0711
    def test_hook_skips_are_refused(self):
        cmds = ["git commit --no-verify -m x", "git commit -n -m x", "git commit -anm x",
                "git commit --no-veri -m x", "git push --no-verify origin main",
                "git -c core.hooksPath=/dev/null commit -m x", "git merge --no-verify feat",
                "git add -A && git commit -q --no-verify -m wip"]
        self.refused("work_guard.no_verify", cmds)
        self.refused("work_guard.no_verify", ["git commit --no-verify -m x"], tool="PowerShell")

    def test_lookalikes_pass(self):
        self.passes(['git commit -m "-n is banned"', "git push -n origin main", 'git commit -am "x --no-verify"',
                     "git log -n 3", "git commit -F msg.txt", "git commit -C HEAD", "git commit -m n",
                     "git commit -m x -- -n", "git commit -q -m x"])

    def test_owner_word_lets_one_skip_through_until_it_expires(self):
        gate = str(HOOKS / "work_guard.py")
        run = lambda *a: subprocess.run([PY, gate, "owner-ok", "--repo", self.repo, *a], capture_output=True,
                                        text=True, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)
        self.assertNotEqual(run("--said", " ").returncode, 0)
        self.assertEqual(run("--said", "skip the hook this once").returncode, 0)
        self.passes(["git commit --no-verify -m x"])
        self.assertEqual(run("--said", "skip the hook this once", "--ttl", "-1").returncode, 0)
        self.refused("work_guard.no_verify", ["git commit --no-verify -m x"])


class BranchMovedTests(Base):  # observation 0671
    def test_branch_switched_by_another_session_is_refused(self):
        self.assertIsNone(self.rule("git commit -m one"))  # learns main
        git(self.repo, "checkout", "-q", "-b", "other-session")  # not this session's call
        self.assertEqual(self.rule("git commit -m two"), "work_guard.branch_moved")
        self.assertEqual(self.rule("git commit -m two"), "work_guard.branch_moved")  # still, until it acts
        self.assertIsNone(self.rule("git commit -m two", session="s2"))  # a session that never saw main

    def test_own_switch_relearns(self):
        self.assertIsNone(self.rule("git commit -m one"))
        git(self.repo, "checkout", "-q", "-b", "feat")
        self.assertIsNone(self.rule("git switch feat"))  # this session's own switch clears the record
        self.assertIsNone(self.rule("git commit -m two"))
        git(self.repo, "checkout", "-q", "main")
        self.assertIsNone(self.rule("git switch -c feat2 && git commit -m three"))  # same line moves it

    def test_own_switch_from_another_folder_relearns(self):  # observation 0918, second instance
        wt = os.path.join(self.tmp, "wt")
        git(self.repo, "worktree", "add", "-q", "-b", "one", wt)
        self.assertIsNone(self.rule("git commit -m x", cwd=wt))
        self.assertIsNone(self.rule("git fetch origin && git -C ../wt switch --no-track -c two && git status"))
        git(wt, "switch", "-q", "-c", "two")
        self.assertIsNone(self.rule("git commit -m x", cwd=wt))

    def test_a_worktree_made_again_at_the_same_path_relearns(self):  # observation 0918
        wt = os.path.join(self.tmp, "wt")
        for branch in ("one", "two"):
            self.assertIsNone(self.rule(f"git worktree add -b {branch} ../wt"))
            git(self.repo, "worktree", "add", "-q", "-b", branch, wt)
            self.assertIsNone(self.rule("git commit -m x", cwd=wt))
            if branch == "one":
                self.assertIsNone(self.rule("git worktree remove ../wt"))
                git(self.repo, "worktree", "remove", wt)

    def test_a_worktree_removed_or_moved_by_hand_relearns(self):
        wt, moved = os.path.join(self.tmp, "wt"), os.path.join(self.tmp, "moved")
        git(self.repo, "worktree", "add", "-q", "-b", "one", wt)
        self.assertIsNone(self.rule("git commit -m x", cwd=wt))
        git(self.repo, "worktree", "remove", wt)  # not seen by the hook
        self.assertIsNone(self.rule(f'git worktree add -b two "{wt}"'))
        git(self.repo, "worktree", "add", "-q", "-b", "two", wt)
        self.assertIsNone(self.rule("git commit -m x", cwd=wt))
        self.assertIsNone(self.rule("git worktree move ../wt ../moved"))
        git(self.repo, "worktree", "move", wt, moved)
        git(self.repo, "worktree", "add", "-q", "-b", "three", wt)
        self.assertIsNone(self.rule("git commit -m x", cwd=wt))

    def test_another_worktree_call_keeps_the_record(self):
        wt = os.path.join(self.tmp, "wt")
        git(self.repo, "worktree", "add", "-q", "-b", "one", wt)
        self.assertIsNone(self.rule("git commit -m x", cwd=wt))
        self.assertIsNone(self.rule("git worktree add -b other ../other"))
        git(wt, "checkout", "-q", "-b", "switched")
        self.assertEqual(self.rule("git commit -m x", cwd=wt), "work_guard.branch_moved")

    def test_no_session_id_is_not_tracked(self):
        self.assertIsNone(self.rule("git commit -m one", session=""))
        git(self.repo, "checkout", "-q", "-b", "x")
        self.assertIsNone(self.rule("git commit -m one", session=""))


class MergeChainTests(Base):  # observation 0691, carried by 0725
    def test_merge_after_checks_read_on_one_line_is_refused(self):
        self.refused("work_guard.merge_chain", [
            "gh pr checks 5 && gh pr merge 5 --merge", "gh run view 1; gh pr merge 5 --merge",
            "gh pr view 5 --json statusCheckRollup && gh pr merge 5 --merge",
            "gh api repos/o/r/commits/abc/check-runs | head; gh pr merge 5 --squash"])
        self.refused("work_guard.merge_chain", ["gh pr checks 5; gh pr merge 5 --merge"], tool="PowerShell")

    def test_separate_calls_pass(self):
        self.passes(["gh pr merge 5 --merge", "gh pr checks 5", "gh pr view 5 --json title && gh pr merge 5 --merge",
                     "gh pr merge 5 --merge && gh run list --limit 1"])


class HookProcessTests(Base):
    def hook(self, ev, env=None, raw=None):
        full = {k: v for k, v in os.environ.items() if not k.startswith("GATEWARDEN_")}
        full.update({"GATEWARDEN_STATE": self.state, **(env or {})})
        p = subprocess.run([PY, str(HOOKS / "work_guard.py")], input=raw if raw is not None else json.dumps(ev),
                           capture_output=True, text=True, encoding="utf-8", env=full, timeout=60,
                           creationflags=NO_WINDOW)
        return p.returncode, p.stderr

    def test_refusal_is_hard_in_watch_mode(self):
        self.add_worktree()
        code, err = self.hook(event("git stash", self.repo), env={"GATEWARDEN_MODE": "watch"})
        self.assertEqual(code, 2, err)
        self.assertIn("work guard", err)
        self.assertIn("worktree add --detach", err)

    def test_ordinary_and_unreadable_pass(self):
        self.assertEqual(self.hook(event("git status", self.repo))[0], 0)
        self.assertEqual(self.hook({}, raw="not json")[0], 0)
        self.assertEqual(self.hook({"tool_name": "Read", "tool_input": {"file_path": "x"}})[0], 0)


class UnfinishedCheckTests(Base):  # audit REV13-01
    """A crash, or a check past its budget, refuses a line that names what the hook guards."""
    HARNESS = """import os, runpy, sys, time
hook, how = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.dirname(hook))
import hooklib
def broken(*a, **k):
    if how == "raise":
        raise RecursionError("test crash")
    time.sleep(1)
    hooklib.check_budget()
hooklib.tokens = broken
sys.argv = [hook]
runpy.run_path(hook, run_name="__main__")
"""
    NAMED = ["git reset --hard", "git -C . reset --har", "sed -i s/a/b/ a.txt", "sed -nEi.bak p a.txt",
             "git commit -nm x", "git push --no-verify", "git -c core.hooksPath=/x commit -m y", "git stash",
             "git checkout .", "git switch -f main", "git clean -fd", "git read-tree --reset -u HEAD",
             "gh pr checks 1; gh pr merge 1", "schtasks /create /tn x", "git re'set' --hard"]
    PLAIN = ["git status", "git commit -m x", "git checkout main", "git restore a.txt", "git reset HEAD a.txt",
             "git clean -nd", "gh pr merge 1", "sed -n 1,5p a.txt", "schtasks /query", "ls -la", "npm run build",
             "Get-ScheduledTask x"]

    def broken(self, how, cmd, tool="Bash"):
        path = Path(self.tmp, "harness.py")
        path.write_text(self.HARNESS, encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if not k.startswith("GATEWARDEN_")}
        env.update({"GATEWARDEN_STATE": self.state, "GATEWARDEN_MODE": "watch", "GATEWARDEN_BUDGET": "0.5"})
        p = subprocess.run([PY, str(path), str(HOOKS / "work_guard.py"), how], input=json.dumps(
            event(cmd, self.repo, tool=tool)), capture_output=True, text=True, encoding="utf-8", env=env,
            timeout=60, creationflags=NO_WINDOW)
        return p.returncode, p.stderr

    def test_a_crash_refuses_a_line_that_names_a_guarded_command(self):
        for cmd in self.NAMED:
            with self.subTest(cmd=cmd):
                code, err = self.broken("raise", cmd)
                self.assertEqual(code, 2, err)
                self.assertIn("did not finish", err)
        self.assertEqual(self.broken("raise", "Set-ScheduledTask x", tool="PowerShell")[0], 2)

    def test_a_crash_passes_a_harmless_line(self):
        for cmd in self.PLAIN:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.broken("raise", cmd)[0], 0)

    def test_a_check_past_its_budget_does_the_same(self):
        code, err = self.broken("slow", "git reset --hard")
        self.assertEqual(code, 2, err)
        self.assertIn("time budget", err)
        self.assertEqual(self.broken("slow", "git status")[0], 0)

    def test_the_word_scan_is_one_pass(self):
        t0 = time.monotonic()
        for text in ("git reset " * 25_000, "sed -n p; " * 25_000, "a" * 250_000, "- " * 125_000):
            wg.names_guarded(text)
        self.assertLess(time.monotonic() - t0, 10)


class ResetHardTests(Base):  # git's global options slipped the bare-text deny
    def test_every_spelling_is_refused(self):
        self.refused("work_guard.reset_hard", [
            "git reset --hard", "git reset --har", "git -C . reset --hard", "git -C. reset --hard",
            "git --git-dir=.git reset --hard", "git --work-tree . reset --hard HEAD~1",
            "git -c core.pager=cat -C . reset --hard", "git --no-pager -C . reset -q --hard",
            "git status && git -C . reset --hard", "git reset --merge", "git reset --merge HEAD"])
        self.refused("work_guard.reset_hard", ["git -C . reset --hard"], tool="PowerShell")

    def test_other_resets_and_data_pass(self):
        self.passes(["git reset --soft HEAD", "git reset HEAD a.txt", "git reset --keep HEAD",
                     "git reset -- --hard", 'git commit -m "never git reset --hard"', "echo git reset --hard"])

    def test_note_lists_the_uncommitted_files(self):
        Path(self.repo, "a.txt").write_text("changed\n")
        rows = dict(wg.check(event("git reset --hard", self.repo)).rows)
        self.assertIn("a.txt", rows["uncommitted"])
        Path(self.repo, "a.txt").write_text("0\n")
        self.assertNotIn("uncommitted", dict(wg.check(event("git reset --hard", self.repo)).rows))


class ManyClosersTests(Base):
    """Closing change of the 2026-12 audit (REV13-01): the reading of a line called itself once for each
    `)` with no opener before it. Past about a thousand it broke, the hook ended with an error, and the
    hard reset behind the brackets passed. One loop now, whatever the count."""

    hook = HookProcessTests.hook
    DEEP = "false && " + "( " * 1200 + "true; " + ") " * 1200

    def test_a_hard_reset_behind_many_brackets_is_refused(self):
        for sep in ("; ", "\n"):
            for tail in ("git reset --hard", "git reset --hard HEAD~1"):
                code, err = self.hook(event(self.DEEP + sep + tail, self.repo))
                self.assertEqual(code, 2, f"{sep!r} {tail}: {err[-300:]}")
        Path(self.repo, "new.txt").write_text("1\n")
        code, err = self.hook(event(self.DEEP + "; git clean -fdx", self.repo))
        self.assertEqual(code, 2, err[-300:])

    def test_five_thousand_lone_closers(self):
        closers = ") " * 5000
        self.assertEqual(self.hook(event(closers + "\ngit reset --hard", self.repo))[0], 2)
        self.assertEqual(self.hook(event(closers + "git reset --hard", self.repo))[0], 2)
        self.assertEqual(self.hook(event(closers, self.repo))[0], 0)

    def test_harmless_lines_with_many_brackets_pass(self):
        for cmd in (self.DEEP + "; git status", self.DEEP + "\ngit reset HEAD a.txt", self.DEEP + "; git clean -n",
                    "echo " + "a ) " * 2500, "a ) " * 2500 + "; git log --oneline"):
            code, err = self.hook(event(cmd, self.repo))
            self.assertEqual((code, err), (0, ""), cmd[-60:])

    def test_the_value_and_the_brackets_name_the_same_starts(self):
        for toks, starts in ((["x=$(rm", "y)", "./run.sh"], [2]), (["b)", "./run.sh"], [1]),
                             (["x=1", "./run.sh"], []), (["a", ")", "b", ")", "c"], [2, 4]),
                             (["b)", "y=$(rm", "z)", "./run.sh"], [1, 3]), (["x=`rm", "y`", "./run.sh"], [2])):
            self.assertEqual(sorted(wg.hl.after_values(toks)), starts, toks)
        self.assertEqual(wg.hl.after_values([")"] * 5000), list(range(1, 5000)))
        self.assertEqual(wg.hl.after_values(["b)", "./run.sh"], cut=False), [])


class AssignmentTests(Base):  # audit REV12-06, REV13-05
    def test_a_command_behind_an_assignment_is_seen(self):
        self.refused("work_guard.reset_hard", ["z+=2 git reset --hard", "y=1 z+=2 git reset --hard",
                                    'x="$(printf "%s" "a b")" git reset --hard'])

    def test_harmless_neighbours_pass(self):
        self.passes(["z+=2 git status", 'x="$(printf "%s" "a b")" git status', 'x="$(echo "a b" git reset --hard)"',
                     "z+=2 echo git reset --hard"])


class GroupTests(Base):  # audit REV13-01
    def test_a_command_in_a_group_is_seen(self):
        self.refused("work_guard.reset_hard", [
            "{ git reset --hard; }", "( git reset --hard )", "f() { git reset --hard; }; f", "time -p git reset --hard",
            "if true; then { git reset --hard; }; fi", "{ y=1 git reset --hard; }"])
        self.refused("work_guard.reset_hard", ["if ($a) { git reset --hard }"], tool="PowerShell")
        self.refused("work_guard.sed_inplace", ["{ sed -i s/a/b/ a.txt; }"])

    def test_harmless_neighbours_pass(self):
        self.passes(["{ git status; }", "{ echo git reset --hard; }", "f() { git log; }; f", "echo { a; echo b"])
        self.passes(["if ($a) { git status } else { git log }"], tool="PowerShell")


class DiscardTests(Base):  # whole-tree discards; the note names what would be lost
    def dirty(self):
        Path(self.repo, "a.txt").write_text("changed\n")
        Path(self.repo, "scratch.tmp").write_text("new\n")

    def test_whole_tree_discards_are_refused(self):
        self.dirty()
        self.refused("work_guard.discard", [
            "git checkout -- .", "git checkout .", "git checkout HEAD -- .", "git restore .",
            "git restore -- :/", "git restore --worktree .", "git restore -SW .", "git restore --source=HEAD .",
            "git restore -s HEAD .", "git status && git checkout -- .",
            "git clean -f", "git clean -fd", "git clean -xdf", "git clean --force -d", "git clean -d -f",
            "git clean -f -- scratch.tmp", f'git -C "{self.repo}" clean -fd'])
        self.refused("work_guard.discard", ["git checkout -- ."], tool="PowerShell")
        self.refused("work_guard.discard", [f'git -C "{self.repo}" restore .'], cwd=self.tmp)

    def test_notes_name_the_files(self):
        self.dirty()
        lose = dict(wg.check(event("git checkout -- .", self.repo)).rows)["would lose"]
        self.assertTrue(lose.startswith("1 file:") and "a.txt" in lose, lose)
        self.assertIn("scratch.tmp", dict(wg.check(event("git clean -fd", self.repo)).rows)["would delete"])

    def test_safe_shapes_pass(self):
        self.dirty()
        self.passes(["git restore a.txt", "git checkout -- a.txt", "git restore --staged .", "git restore -S .",
                     "git checkout main", "git checkout -b feature", "git clean -n -d", "git clean -fdn",
                     "git clean --dry-run -f", "git clean -i", "git clean -d",
                     'git commit -m "never git checkout -- ."', "echo git clean -fd"])

    def test_nothing_to_lose_passes(self):
        self.passes(["git checkout -- .", "git restore .", "git clean -fd", "git clean -xdf"])


    def test_forced_switches_are_refused(self):  # no path named, so the whole tree is overwritten
        self.dirty()
        lines = ["git checkout -f", "git checkout -f main", "git checkout --force HEAD", "git checkout -qf main",
                 "git checkout -f -b other main", "git switch -f main", "git switch --discard-changes main",
                 "git switch -fc other", "git read-tree -u --reset HEAD", "git read-tree --reset -u HEAD",
                 "git restore ':(top)*'"]
        self.refused("work_guard.discard", lines)
        git(self.repo, "add", "a.txt")  # staged only: the same lines drop the index too
        self.refused("work_guard.discard", lines[:-1] + ["git checkout HEAD -- ."])

    def test_unforced_and_one_file_forms_pass(self):
        self.dirty()
        self.passes(["git switch main", "git switch -c feature", "git checkout -bfix", "git switch -cfix",
                     "git checkout -f -- a.txt", "git checkout -f a.txt", "git checkout -f main -- a.txt",
                     "git read-tree HEAD", "git read-tree -m -u HEAD"])

    def test_forced_switch_on_a_clean_tree_passes(self):
        self.passes(["git checkout -f", "git checkout -f main", "git switch -f main",
                     "git read-tree -u --reset HEAD"])


class NestedTextTests(Base):  # a substitution runs, and so does a heredoc piped on to a shell
    def test_substitutions_are_read(self):
        self.refused("work_guard.reset_hard", [
            "$(git reset --hard)", "`git reset --hard`", "x=$(git reset --hard)", 'echo "$(git reset --hard)"',
            'echo "it is `git reset --hard`"', "cat <(git reset --hard)", 'cd "$(git reset --hard)"',
            'echo "$(echo "$(git reset --hard)")"', "x=$(git status; git reset --hard)"])
        self.refused("work_guard.reset_hard", ['"$(git reset --hard)"'], tool="PowerShell")

    def test_a_heredoc_a_shell_reads_is_read(self):
        body = "\ngit reset --hard\nEOF"
        self.refused("work_guard.reset_hard", [
            "cat <<EOF | bash" + body, "cat <<'EOF' | sudo bash" + body, "cat <<EOF | tee x.sh | sh -s" + body,
            "cat <<EOF |" + body + "\nbash", "bash 2>&1 <<EOF" + body, "sudo -u x bash <<EOF" + body,
            "x=$(cat <<EOF | bash" + body + "\n)"])

    def test_a_quoted_marker_is_no_heredoc(self):
        self.refused("work_guard.reset_hard", [
            "echo '<< EOF'\ngit reset --hard\nEOF", 'echo "<< EOF"\ngit reset --hard\nEOF',
            "# << EOF\ngit reset --hard\nEOF"])

    def test_text_that_names_them_passes(self):
        self.passes(["echo '$(git reset --hard)'", "grep -n '`git reset --hard`' notes.md",
                     'echo "\\$(git reset --hard)"', "git commit -m 'never $(git reset --hard)'",
                     "git status # $(git reset --hard)",
                     "git commit -m \"$(cat <<'EOF'\nnever `git reset --hard`\ngit reset --hard\nEOF\n)\"",
                     "cat > x.md <<'EOF'\ngit reset --hard\nEOF",
                     "# don't stop\ncat > x.md <<'EOF'\ngit reset --hard\nEOF",
                     "cat <<'EOF' | grep bash\ngit reset --hard\nEOF",
                     "cat <<'EOF' | tee x.md; bash --version\ngit reset --hard\nEOF"])
        self.passes(["Write-Output '$(git reset --hard)'", 'Write-Output "`$(git reset --hard)"'],
                    tool="PowerShell")


class LiveTaskTests(Base):  # observation 0808: a unit's test re-registered three live Windows tasks
    CHANGES = ["Register-ScheduledTask -TaskName 'Rig Daily' -Xml $x",
               "$t | Set-ScheduledTask", "Unregister-ScheduledTask -TaskName x -Confirm:$false",
               "schtasks /create /tn x /tr y /sc daily", "schtasks.exe /Change /TN x /ENABLE",
               "SCHTASKS /delete /tn x /f", "schtasks -create -tn x"]
    READS = ["Get-ScheduledTask -TaskName x", "Get-ScheduledTaskInfo -TaskName x",
             "schtasks /query /tn x /v", "Start-ScheduledTask -TaskName x",
             'echo "Register-ScheduledTask"', 'git commit -m "never Register-ScheduledTask from a test"']

    def setUp(self):
        super().setUp()
        self._scratch = os.environ.pop("GATEWARDEN_SCRATCH", None)

    def tearDown(self):
        if self._scratch is not None:
            os.environ["GATEWARDEN_SCRATCH"] = self._scratch
        super().tearDown()

    def test_worktree_changes_are_refused(self):
        self.add_worktree()
        wt = os.path.join(self.tmp, "wt")
        self.refused("work_guard.live_task", self.CHANGES, tool="PowerShell", cwd=wt)
        self.refused("work_guard.live_task", ["schtasks /create /tn x /tr y /sc daily"], cwd=wt)
        self.refused("work_guard.live_task", [f'cd "{wt}" && schtasks /change /tn x /disable'], cwd=self.tmp)

    def test_reads_in_a_worktree_pass(self):
        self.add_worktree()
        self.passes(self.READS, tool="PowerShell", cwd=os.path.join(self.tmp, "wt"))

    def test_main_checkout_and_plain_folder_pass(self):  # the owner's own setup runs from the main clone
        self.add_worktree()
        self.passes(self.CHANGES, tool="PowerShell")
        plain = os.path.join(self.tmp, "plain")
        os.makedirs(plain)
        self.passes(["schtasks /create /tn x /tr y /sc daily"], cwd=plain)

    def test_scratch_root_counts_as_a_test_run(self):
        scratch = os.path.join(self.tmp, "scratch")
        os.makedirs(os.path.join(scratch, "t"))
        old = os.environ.get("GATEWARDEN_SCRATCH")
        os.environ["GATEWARDEN_SCRATCH"] = scratch
        try:
            self.refused("work_guard.live_task", ["Register-ScheduledTask -TaskName x"], tool="PowerShell",
                         cwd=os.path.join(scratch, "t"))
        finally:
            if old is None:
                os.environ.pop("GATEWARDEN_SCRATCH", None)
            else:
                os.environ["GATEWARDEN_SCRATCH"] = old

    def test_note_names_the_folder(self):
        self.add_worktree()
        wt = os.path.join(self.tmp, "wt")
        hit = wg.check(event("schtasks /create /tn x", wt))
        self.assertIn("worktree", hit.why)
        self.assertIn("dry run", hit.fix)


if __name__ == "__main__":
    unittest.main()
