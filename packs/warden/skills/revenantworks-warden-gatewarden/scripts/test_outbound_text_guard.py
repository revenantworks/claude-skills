#!/usr/bin/env python3
"""Tests for outbound_text_guard.py (observation 0561). Stdlib unittest; the hook runs as a
subprocess with a JSON event on stdin, and the names list is a temp file with a made-up entry.

Run: python -m unittest discover -s scripts -p "test_*.py"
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

HOOK = Path(__file__).resolve().parent / "hooks" / "outbound_text_guard.py"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
ENTRY = "Zorvexa"   # a made-up names-list entry, never a real one


class OutboundTextGuardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="gw-otg-")
        self.names = os.path.join(self.tmp.name, "wordlist.txt")
        Path(self.names).write_text("# test list\n" + ENTRY + "\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def run_hook(self, tool, tool_input, names=True):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GATEWARDEN_")}
        env.update({"GATEWARDEN_MODE": "watch", "GATEWARDEN_STATE": self.tmp.name,
                    "WARDEN_NAMES_FILE": self.names if names else os.path.join(self.tmp.name, "absent.txt")})
        ev = {"session_id": "s1", "hook_event_name": "PreToolUse", "tool_name": tool,
              "tool_input": tool_input, "cwd": self.tmp.name}
        p = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(ev), capture_output=True,
                           text=True, encoding="utf-8", env=env, timeout=60, creationflags=NO_WINDOW)
        return p.returncode, p.stdout, p.stderr

    def test_pr_body_with_entry_is_refused_in_any_mode(self):
        code, _, err = self.run_hook("Bash", {"command": f'gh pr create --title t --body "by {ENTRY.lower()}"'})
        self.assertEqual(code, 2)
        self.assertNotIn(ENTRY.lower(), err.lower())   # the refusal never prints the entry

    def test_heredoc_body_is_read(self):
        cmd = f"gh pr comment 4 --body-file - <<'EOF'\nthanks {ENTRY}\nEOF"
        self.assertEqual(self.run_hook("Bash", {"command": cmd})[0], 2)

    def test_body_file_is_read(self):
        Path(self.tmp.name, "body.md").write_text(f"Requested by {ENTRY}\n", encoding="utf-8")
        self.assertEqual(self.run_hook("Bash", {"command": "gh pr create --title t --body-file body.md"})[0], 2)

    def test_clean_pr_and_other_commands_pass(self):
        self.assertEqual(self.run_hook("Bash", {"command": "gh pr create --title t --body 'the owner'"})[0], 0)
        self.assertEqual(self.run_hook("Bash", {"command": f"grep -rn {ENTRY} notes.md"})[0], 0)
        self.assertEqual(self.run_hook("Bash", {"command": f"gh pr view 4 --json body # {ENTRY}"})[0], 0)

    def verdicts(self, lines, want, tool="Bash"):
        for cmd in lines:
            with self.subTest(tool=tool, cmd=cmd):
                code, _, err = self.run_hook(tool, {"command": cmd})
                self.assertEqual(code, want, err)
                self.assertNotIn(ENTRY.lower(), err.lower())

    def test_every_way_to_name_the_body_file_is_read(self):  # audit A6b-02
        sub = Path(self.tmp.name, "sub dir")
        sub.mkdir()
        text = f"Requested by {ENTRY}\n"
        Path(self.tmp.name, "body.md").write_text(text, encoding="utf-8")
        Path(sub, "my body.md").write_text(text, encoding="utf-8")
        Path(self.tmp.name, "wide.md").write_text(text, encoding="utf-16")
        full = Path(self.tmp.name, "body.md").as_posix()
        lines = ["gh pr create --title t -Fbody.md", "gh pr create --title t --body-file=body.md",
                 'gh pr create --title t --body-file "sub dir/my body.md"',
                 "cd 'sub dir' && gh pr create --title t -F 'my body.md'",
                 'gh pr create --title t --body-file "$PWD/body.md"',
                 "F=body.md; gh pr create --title t --body-file \"$F\"",
                 "gh pr create --title t -F wide.md",
                 "gh api repos/o/r/issues --input body.md", "gh api repos/o/r/issues -F body=@body.md",
                 "gh api repos/o/r/issues --field body=@body.md", "gh pr comment 4 -F - < body.md",
                 "cat body.md | gh pr comment 4 -F -", 'gh pr comment 4 --body "$(cat body.md)"',
                 'B=$(cat body.md); gh pr comment 4 --body "$B"', "gh gist create body.md",
                 "bash -c 'gh pr create --title t -F body.md'"]
        if os.name == "nt":
            lines.append(f"gh pr create --title t -F /{full[0].lower()}{full[2:]}")
        self.verdicts(lines, 2)
        self.verdicts(["gh pr create --title t -F .\\body.md", "$b = Get-Content -Raw body.md; gh pr create --body $b",
                       "gh pr create --title t --body (Get-Content body.md -Raw)",
                       "$f = 'body.md'; gh pr create --title t --body-file $f",
                       "gh pr create --title t --body (Get-Content 'sub dir/my body.md' -Raw)",
                       "& $gh pr create --title t -F body.md"], 2, "PowerShell")

    def test_a_file_argument_that_cannot_be_read_refuses(self):  # audit A6b-02
        self.verdicts(["gh pr create --title t --body-file gone.md", "gh api repos/o/r/issues --input gone.json",
                       "gh api repos/o/r/issues -F body=@gone.md", "gh pr comment 4 -F - < gone.md",
                       "python gen.py > out.md && gh pr create --title t -F out.md"], 2)
        Path(self.tmp.name, "clean.md").write_text("the owner\n", encoding="utf-8")
        self.verdicts(["gh pr create --title t --body-file clean.md", "gh api repos/o/r/issues -F draft=true -f title=t",
                       "gh pr comment 4 -F - <<'EOF'\nsee gh pr create -F gone.md\nEOF",
                       "cat > out.md <<'EOF'\nfine\nEOF\ngh pr create --title t --body-file out.md",
                       "echo fine > out.md && gh pr create --title t -F out.md",
                       "echo fine | gh pr comment 4 --body-file -", "gh repo create o/r --private --source . --push",
                       "gh pr create --title 'a (b)' --body \"it's fine (cat gone.md)\"",
                       "gh pr comment 4 --body 'send it with gh pr create -F gone.md'"], 0)
        self.verdicts(["Set-Content out.md 'fine'; gh pr create --title t -F out.md"], 0, "PowerShell")

    def test_gh_is_found_by_its_program_word_and_every_writing_verb(self):  # audit A6b-02
        n = f"--body {ENTRY}"
        self.verdicts([f"gh -R o/r pr create {n}", f"gh pr -R o/r create {n}", f"gh --repo=o/r issue comment 4 {n}",
                       f'"gh" pr create {n}', f"g'h' pr create {n}", f"/usr/bin/gh pr create {n}",
                       f"gh pr \\\n  create {n}",
                       f"gh pr new {n}", f"gh issue new {n}", f"gh pr close 4 --comment {ENTRY}", f"gh pr merge 4 {n}",
                       f"gh gist create f.md --desc {ENTRY}", f"gh repo create o/r --description {ENTRY}",
                       f"gh repo edit --description {ENTRY}", f"gh release upload v1 {ENTRY}.zip",
                       f"gh api -XPOST repos/o/r/issues -f title={ENTRY}", f"gh api -X PATCH repos/o/r/{ENTRY}",
                       f"echo {ENTRY} | gh pr comment 4 -F -", f"T={ENTRY}; gh pr create --title \"$T\"",
                       f"echo {ENTRY} > b.md; gh pr create --title t -F b.md",
                       f"echo {ENTRY}; gh pr create --title \"$_\"", f"cd V:/{ENTRY} && gh pr create --title \"$PWD\"",
                       f"gh pr comment 4 -F - <<'EOF'\nx; echo {ENTRY}\nEOF",
                       f"echo {ENTRY} & gh pr create {n}",
                       f"echo '-X POST -f body={ENTRY}' | xargs gh api repos/o/r/issues"], 2)
        self.verdicts([f"& 'tools dir\\gh.exe' pr create {n}", f"& $gh pr create {n}"], 2, "PowerShell")

    def test_a_read_or_a_folder_name_is_not_outbound_text(self):  # audit A6b-19
        self.verdicts([f"gh api repos/{ENTRY}/r/commits", f"gh api users/{ENTRY}", f"gh api -X GET users/{ENTRY}",
                       f"cd V:/{ENTRY} && gh pr create --title ok", f"echo {ENTRY}; gh api rate_limit",
                       f"echo {ENTRY}; gh pr create --title ok"], 0)

    def put(self, **texts):
        for name, text in texts.items():
            Path(self.tmp.name, name.replace("_", ".")).write_text(text, encoding="utf-8")

    def test_a_printed_text_kept_in_a_variable_is_outbound_text(self):  # audit REV12-01
        by = f"'by {ENTRY}'"
        self.verdicts([f"printf -v B {by}; gh pr create -t x -b \"$B\"",
                       f"printf -vB {by} && gh issue comment 3 -b \"$B\"",
                       f"printf \"-v\" B {by}; gh pr create -t x -b \"$B\"",
                       f"echo {by} | read -r B; gh pr create -t x -b \"$B\"",
                       f"echo {by} | mapfile -t B; gh pr create -t x -b \"$B\"",
                       f"note() {{ echo {by}; }}; gh pr create -t x -b \"$(note)\"",
                       f"printf x\\'; B={ENTRY}; echo \\'; gh pr create -t x -b \"$B\"",
                       f"cd V:/{ENTRY} && gh pr create -t x -b \"$(realpath .)\""], 2)
        self.verdicts([f"Write-Output {by} -OutVariable b; gh pr create -t x -b $b",
                       f"echo {by} -ov b\ngh pr create -t x -b \"$b\"",
                       f"Write-Host {by} -InformationVariable b; gh pr create -t x -b \"$b\"",
                       f"Write-Output {by} \u2013OutVariable b; gh pr create -t x -b $b",
                       f"Write-Output {by} | Set-Variable b; gh pr create -t x -b $b",
                       f"Set-Location V:/{ENTRY} -PassThru -OutVariable b; gh pr create -t x -b $b",
                       f"function note {{ echo {by} }}; gh pr create -t x -b (note)",
                       f"Start-Transcript log.md; echo {by}; Stop-Transcript; gh pr create -t x -b ok"], 2, "PowerShell")
        self.verdicts([f"echo {by}; gh pr create -t x -b ok", f"ls V:/{ENTRY}; gh pr create -t x -b ok",
                       f"printf {by} && gh issue comment 3 -b ok", "printf -v B 'fine'; gh pr create -t x -b \"$B\"",
                       f"cd V:/{ENTRY}; gh pr create -t x -b ok"], 0)
        self.verdicts([f"Write-Output {by}; gh pr create -t x -b ok", f"Set-Location -Path V:/{ENTRY}; gh pr create -t x -b ok",
                       "Write-Output 'fine' -OutVariable b; gh pr create -t x -b $b"], 0, "PowerShell")

    def test_a_file_flag_joined_to_other_short_flags_is_read(self):  # audit REV12-02
        self.put(body_md=f"by {ENTRY}\n", clean_md="the owner\n")
        self.verdicts(["gh pr create -t x -dF body.md", "gh pr create -t x -wF body.md", "gh release create v1 -dF body.md",
                       "gh pr review 3 -aF body.md", "gh pr review 3 -cFbody.md", "gh pr merge 3 -sdF body.md",
                       "gh release create v1 -dpF=body.md", "gh issue comment 3 -eF body.md",
                       "gh pr create -t x -dF gone.md", "cat body.md | gh pr create -t x -dF -"], 2)
        self.verdicts(["gh pr create -t x -dF body.md"], 2, "PowerShell")
        self.verdicts(["gh pr create -t x -dF clean.md", "gh pr create -t x -d -b ok", "gh pr create -tFix -b ok",
                       "gh pr create -t x -bFix", "gh pr create -t x -aFrank -b ok", "gh pr close 3 -cFixed",
                       "gh release create v1 -dF clean.md"], 0)

    def test_a_reader_that_feeds_the_call_and_cannot_be_read_refuses(self):  # audit REV12-03
        notes = Path(self.tmp.name, "notes")
        notes.mkdir()
        Path(notes, "n.md").write_text(f"by {ENTRY}\n", encoding="utf-8")
        self.put(body_md=f"by {ENTRY}\n", clean_md="the owner\n")
        Path(self.tmp.name, "a b.md").write_text(f"by {ENTRY}\n", encoding="utf-8")
        end = "| gh pr create -t x -F -"
        self.verdicts([f"cat notes/*.md {end}", f"cat b*y.md {end}", f"cat a\\ b.md {end}", f"{{ cat body.md; }} {end}",
                       f"if true; then cat body.md; fi {end}", f"cat missing.md {end}",
                       f"for f in notes/*.md; do cat \"$f\"; done {end}", f"(cat body.md; echo hi) {end}",
                       f"{{ {{ cat body.md; }}; echo hi; }} | sort {end}", f"cat b*y.md | sort {end}",
                       f"cat < missing.md {end}", f"while read -r l; do echo \"$l\"; done < body.md {end}",
                       f"echo \"$(cat b*y.md)\" {end}", f"ls *.md | xargs cat {end}",
                       "cat b*y.md | while read -r l; do gh pr comment 3 -b \"$l\"; done",
                       "B=$(cat b*y.md); gh pr create -t x -b \"$B\"", "B=\"$(cat b*y.md)\"; gh pr create -t x -b \"$B\"",
                       "B=$(cat b*y.md); C=\"see $B\"; gh pr create -t x -b \"$C\"",
                       "read -r B < missing.md; gh pr create -t x -b \"$B\"",
                       "B=$(cat b*y.md); gh pr create -t x -F - <<EOF\n$B\nEOF",
                       "cat b*y.md > out.md; gh pr create -t x -F out.md",
                       "cat missing.md | gh api repos/o/r/issues --input -"], 2)
        self.verdicts(["$b = Get-Content b*y.md; gh pr create -t x -b $b", "$b = (gc b*y.md -Raw).Trim(); gh pr create -t x -b $b",
                       "gc b*y.md | sv b; gh pr create -t x -b $b", "Get-Content b*y.md -OutVariable b; gh pr create -t x -b $b",
                       "$b = gc clean.md,b*y.md; gh pr create -t x -b \"$b\"",
                       "$b = gc b*y.md; $t = @\"\n$b\n\"@; gh pr create -t x -b $t",
                       "gc b*y.md | Set-Content out.md; gh pr create -t x -F out.md",
                       "& { gc body.md; 1 } | gh pr create -t x -F -"], 2, "PowerShell")
        code, _, err = self.run_hook("Bash", {"command": f"cat notes/*.md {end}"})
        self.assertIn("Write the text to a file with a plain name", err)
        self.assertIn("-F", err)
        self.verdicts([f"cat clean.md {end}", f"head -n 5 clean.md | sort {end}", f"{{ cat clean.md; echo hi; }} {end}",
                       f"cat <<< 'some text' {end}", f"echo no more errors {end}", f"echo 'a < b' {end}",
                       f"cat - <<'EOF' {end}\nfine\nEOF", f"echo fine > out.md; cat out.md {end}",
                       "cat gone.md; gh pr create -t x -b ok", "cat notes/*.md | wc -l; gh pr create -t x -b ok",
                       "V=$(cat gone.md); echo \"$V\"; gh pr create -t x -b ok", "{ cat gone.md; } | wc -l; echo hi " + end,
                       "B=$(cat clean.md); gh pr create -t x -b \"$B\"", "cat missing.md | gh pr view 3"], 0)
        self.verdicts(["$b = Get-Content clean.md; gh pr create -t x -b $b", "$b = Get-Content gone.md; gh pr create -t x -b ok",
                       "$b = (Get-Content clean.md -Raw -Encoding utf8).Trim(); gh pr create -t x -b $b",
                       "$b = gc clean.md -ErrorAction Stop | Out-String; gh pr create -t x -b $b",
                       "Get-Content b*y.md | Measure-Object; gh pr create -t x -b ok",
                       "'fine' | Set-Content out.md; gh pr create -t x -F out.md"], 0, "PowerShell")

    def test_a_file_overwritten_on_the_line_is_not_judged_by_its_old_text(self):  # audit REV12-04
        self.put(body_md=f"by {ENTRY}\n", clean_md="the owner\n", out_md="the owner\n", list_txt="ok\n")
        Path(self.tmp.name, "d").mkdir()
        Path(self.tmp.name, "d", "body.md").write_text("ok\n", encoding="utf-8")
        send = "gh pr create -t x -F"
        self.verdicts([f"cp body.md clean.md && {send} clean.md", f"mv body.md clean.md; {send} clean.md",
                       f"tee out.md < body.md; {send} out.md", f"install -m 644 body.md clean.md && {send} clean.md",
                       f"cp body.md ./clean.md && {send} clean.md", f"cp body.md \"$PWD/clean.md\" && {send} clean.md",
                       f"T=clean.md; cp body.md $T; {send} clean.md", f"cp body.md d && {send} d/body.md",
                       f"cp -t d body.md && {send} d/body.md", f"cp -r x/. d && {send} d/body.md",
                       f"cp x/*.md d; {send} d/body.md", f"cd d && cp ../body.md body.md && {send} body.md",
                       f"if true; then cp body.md clean.md; fi; {send} clean.md", f"ln -f body.md clean.md; {send} clean.md",
                       f"git mv -f body.md clean.md && {send} clean.md", f"python gen.py | tee out.md; {send} out.md",
                       f"python gen.py > out.md; {send} out.md", f"cat < body.md > out.md; {send} out.md",
                       f"cp body.md clean.md && cat clean.md | {send} -", f"tee -a out.md < body.md; {send} out.md",
                       f"echo hi > out.md; cp body.md out.md; {send} out.md",
                       f"cp body.md out.md; echo hi >> out.md; {send} out.md",
                       "cp body.md clean.md; gh api repos/o/r/issues -F body=@clean.md"], 2)
        self.verdicts([f"Copy-Item body.md clean.md; {send} clean.md", f"Move-Item body.md clean.md -Force; {send} clean.md",
                       f"Copy-Item -Destination clean.md -Path body.md; {send} clean.md",
                       f"cp body.md clean.md -ErrorAction Stop; {send} .\\clean.md",
                       f"Copy-Item body.md d; {send} d\\body.md", f"Rename-Item d/x.md body.md; {send} d/body.md",
                       f"$t = 'clean.md'; Copy-Item body.md $t; {send} $t"], 2, "PowerShell")
        self.verdicts([f"cp clean.md copy.md && {send} clean.md", f"{send} clean.md && cp body.md clean.md",
                       f"cp body.md spare.md; {send} clean.md", f"cp list.txt d && {send} d/body.md",
                       f"cp body.md out.md; echo fine > out.md; {send} out.md", f"tee out.md <<'EOF'\nfine\nEOF\n{send} out.md",
                       f"echo fine | tee out.md; {send} out.md", f"cat clean.md > out.md; {send} out.md",
                       f"cp body.md out.md; {send} - < clean.md", "cp body.md clean.md; gh pr create -t x -b ok",
                       f"echo 'x > clean.md'; {send} clean.md", f"git commit -m 'a > clean.md' && {send} clean.md"], 0)
        self.verdicts([f"Copy-Item clean.md copy.md -Force; {send} clean.md", f"Copy-Item body.md spare.md; {send} clean.md",
                       f"'fine' | Tee-Object out.md; {send} out.md"], 0, "PowerShell")

    def test_a_writing_verb_makes_a_github_tool_a_writer(self):  # audit REV12-08
        for tool, want in (("create_gist", 2), ("create_issue", 2), ("update_issue", 2), ("label_write", 2),
                           ("update_release", 2), ("submit_pending_pull_request_review", 2), ("issue_comment_delete", 2),
                           ("upload_release_asset", 2), ("createIssue", 2), ("create_pull_request_with_copilot", 2),
                           ("get_label", 0), ("list_issues", 0), ("search_code", 0), ("issue_read", 0),
                           ("pull_request_read", 0), ("get_latest_release", 0), ("list_merge_queue", 0),
                           ("get_me", 0), ("search_pull_requests", 0)):
            for server in ("github", "github-revenantworks"):
                with self.subTest(tool=tool, server=server):
                    self.assertEqual(self.run_hook(f"mcp__{server}__{tool}", {"body": f"by {ENTRY}"})[0], want)
        self.assertEqual(self.run_hook("mcp__github__create_gist", {"content": "the owner"})[0], 0)
        self.assertEqual(self.run_hook("mcp__notes__create_page", {"content": f"by {ENTRY}"})[0], 0)

    def test_the_other_mcp_writers_are_checked(self):  # audit A6b-02
        for tool in ("merge_pull_request", "delete_file", "create_branch", "sub_issue_write"):
            with self.subTest(tool=tool):
                self.assertEqual(self.run_hook("mcp__github__" + tool, {"commit_title": f"by {ENTRY}"})[0], 2)

    def test_word_boundary(self):
        self.assertEqual(self.run_hook("Bash", {"command": f"gh issue create --body x{ENTRY}y"})[0], 0)

    def test_mcp_writer_is_checked(self):
        code, _, _ = self.run_hook("mcp__github__create_pull_request",
                                   {"owner": "o", "repo": "r", "title": "t", "body": f"cc {ENTRY}"})
        self.assertEqual(code, 2)
        code, _, _ = self.run_hook("mcp__github-revenantworks__push_files",
                                   {"files": [{"path": "a.md", "content": f"{ENTRY} wrote this"}]})
        self.assertEqual(code, 2)
        self.assertEqual(self.run_hook("mcp__github__get_file_contents", {"path": ENTRY})[0], 0)

    def test_missing_list_allows_with_a_warning(self):  # R16: a configured list that is missing refuses writers
        code, _, err = self.run_hook("Bash", {"command": f"gh pr create --body {ENTRY}"}, names=False)
        self.assertEqual(code, 2, err)
        self.assertIn("configured names list", err)
        self.assertIn("missing", err)
        self.assertEqual(self.run_hook("Bash", {"command": "ls"}, names=False)[0], 0)


class NamesListStateTests(unittest.TestCase):
    """S8-07 part (closing C8): an empty, comment-only or BOM-led configured list, and a large list.
    Every list here is a temp file of made-up entries."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="gw-otg-list-")

    def tearDown(self):
        self.tmp.cleanup()

    def list_file(self, name: str, text: str, encoding: str = "utf-8") -> str:
        path = os.path.join(self.tmp.name, name)
        Path(path).write_text(text, encoding=encoding)
        return path

    def run_hook(self, names: str, tool: str, tool_input, timeout: float = 60):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GATEWARDEN_")}
        env.update({"GATEWARDEN_MODE": "watch", "GATEWARDEN_STATE": self.tmp.name, "WARDEN_NAMES_FILE": names})
        ev = {"session_id": "s1", "hook_event_name": "PreToolUse", "tool_name": tool,
              "tool_input": tool_input, "cwd": self.tmp.name}
        try:
            p = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(ev), capture_output=True,
                               text=True, encoding="utf-8", env=env, timeout=timeout, creationflags=NO_WINDOW)
        except subprocess.TimeoutExpired:
            self.fail(f"hook ran past {timeout} s")
        return p.returncode, p.stdout, p.stderr

    def test_configured_list_with_no_entries_refuses_writers_only(self):  # S8 rows O07 (empty), O08 (comments)
        for label, text in (("empty", ""), ("comments only", f"# {ENTRY}\n# another\n"), ("blank lines", "\n  \n")):
            names = self.list_file(label.replace(" ", "_") + ".txt", text)
            with self.subTest(list=label):
                code, _, err = self.run_hook(names, "Bash", {"command": "gh pr create --title t --body ok"})
                self.assertEqual(code, 2, err)
                self.assertIn("no entries", err)
                code, _, err = self.run_hook(names, "mcp__github__create_pull_request", {"body": "ok"})
                self.assertEqual(code, 2, err)
                self.assertEqual(self.run_hook(names, "Bash", {"command": "ls"})[0], 0)
                self.assertEqual(self.run_hook(names, "Read", {"file_path": "x"})[0], 0)

    def test_byte_order_mark_is_stripped(self):  # S8 row O09
        names = self.list_file("bom.txt", ENTRY + "\n", encoding="utf-8-sig")
        code, _, err = self.run_hook(names, "Bash", {"command": f"gh pr create --title t --body 'by {ENTRY}'"})
        self.assertEqual(code, 2, err)
        self.assertNotIn(ENTRY.lower(), err.lower())
        self.assertEqual(self.run_hook(names, "Bash", {"command": "gh pr create --title t --body ok"})[0], 0)

    def test_many_entries_keep_the_whole_word_rule(self):
        names = self.list_file("many.txt", f"Zor\n{ENTRY}\n{ENTRY} Lin\na.b\nzq-handle\n")
        refused = [f"by {ENTRY}.", f"by {ENTRY.upper()}", f"by {ENTRY} Lindo", "ZOR wrote", "x a.b y",
                   "zq-handle/fix", f"({ENTRY})"]
        allowed = [f"by x{ENTRY}y", "by Zorv", "x a-b y", "zq-handles", "by Zor9", "Lin only"]
        for text in refused:
            with self.subTest(refused=text):
                self.assertEqual(self.run_hook(names, "mcp__github__add_issue_comment", {"body": text})[0], 2)
        for text in allowed:
            with self.subTest(allowed=text):
                self.assertEqual(self.run_hook(names, "mcp__github__add_issue_comment", {"body": text})[0], 0)

    def test_large_list_is_one_pass(self):  # S8 row O69: 5,000 entries, 1 MB command, under 5 s
        names = self.list_file("large.txt", "".join(f"decoy name {i}\n" for i in range(5000)) + ENTRY + "\n")
        for label, tail, want in (("hit", ENTRY, 2), ("clean", "the owner", 0)):
            cmd = 'gh pr create --body "' + "lorem ipsum " * 85000 + tail + '"'
            start = time.monotonic()
            code, _, err = self.run_hook(names, "Bash", {"command": cmd}, timeout=30)
            secs = time.monotonic() - start
            print(f"\n  outbound_text_guard, 5000-entry list, {label}: exit {code} in {secs:.2f} s", file=sys.stderr)
            self.assertEqual(code, want, err)
            self.assertLess(secs, 5)


if __name__ == "__main__":
    unittest.main()
