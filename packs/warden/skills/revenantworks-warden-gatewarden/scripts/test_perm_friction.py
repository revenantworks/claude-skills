#!/usr/bin/env python3
"""Tests for perm_friction.py (stdlib unittest).

A tiny synthetic transcript set and event log, written to a temp folder with `~`
paths inside the records. Canary words sit in every argument, path and result
text; none may reach the output.

Run: python -m unittest test_perm_friction
"""
from __future__ import annotations

import json
import os
import random
import re
import string
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock
from _scratch import force_rmtree

HERE = Path(__file__).resolve().parent
PY = sys.executable
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
CANARIES = ["QZBRANCH", "QZDIR", "QZMSG", "QZTITLE", "QZBODY"]
# Made-up 40-character secret-shaped words that hold '/' or '+' (YA3), built from parts so no
# commit holds one whole.
FX_SLASH = "Zq7RtKp2LmWx" + "/" + "qV9bNhS4yT" + "/" + "jD3fGyC8tZnAxE5u"
FX_PLUS = "Zq8WmRt3Kp" + "+" + "LnXv5BcHs2" + "+" + "YtQ9dFgJ4aEr7Uo" + "+" + "Ni6"
GEN_SEED = 20261218
ALNUM = string.ascii_uppercase + string.ascii_lowercase + string.digits


def gen_samples(seed=GEN_SEED, per=300):
    """YA4: made-up key-shaped words joined from random parts at run time, never stored. `per` over
    the base64 alphabet (each holds at least one of + / =) and `per` over the URL-safe one (each
    holds - or _), 32 to 64 characters."""
    rng = random.Random(seed)
    out = []
    for marks, pad in (("+/", True), ("-_", False)):
        for _ in range(per):
            size = rng.randint(32, 64)
            chars = [rng.choice(ALNUM + marks) for _ in range(size)]
            if pad and rng.random() < 0.3:
                n = rng.randint(1, 2)
                chars[-n:] = ["="] * n
            if not any(c in marks + "=" for c in chars):
                chars[rng.randrange(1, size - 1)] = rng.choice(marks)
            out.append("".join(chars))
    return out


def grams12(text):
    low = text.lower()
    return {low[i:i + 12] for i in range(len(low) - 11)}


def kept12(sample, grams):
    """Every 12-character run of `sample` found in the output's 12-grams (case folded)."""
    low = sample.lower()
    return [low[i:i + 12] for i in range(len(low) - 11) if low[i:i + 12] in grams]


def run(*args, env=None):
    p = subprocess.run([PY, str(HERE / "perm_friction.py"), *args], capture_output=True, text=True,
                       timeout=60, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL, env=env)
    return p.returncode, p.stdout, p.stderr


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def use(sid, tid, name, inp):
    return {"type": "assistant", "sessionId": sid, "timestamp": now_iso(),
            "message": {"content": [{"type": "tool_use", "id": tid, "name": name, "input": inp}]}}


def result(sid, tid, pd, text="ok", err=False):
    r = {"type": "user", "sessionId": sid, "timestamp": now_iso(),
         "message": {"content": [{"type": "tool_result", "tool_use_id": tid, "is_error": err,
                                  "content": [{"type": "text", "text": text}]}]}}
    if pd:
        r["permissionDecision"] = pd
    return r


def mode(sid, m):
    return {"type": "permission-mode", "sessionId": sid, "permissionMode": m}


S1 = [mode("s1", "default"),
      use("s1", "t1", "Bash", {"command": "git push --force origin QZBRANCH"}),
      # Accepted prompts carry the cause in reasonCode only (no reasonType), as in real transcripts.
      result("s1", "t1", {"decision": "accept", "source": "user_temporary", "grantScope": "once",
                          "reasonCode": "subcommands:bashMiss:no-rule-match|bashMiss:cd-compound-read|rule:userSettings"}),
      use("s1", "t2", "Bash", {"command": "rm -rf ~/QZDIR/x"}),
      result("s1", "t2", {"decision": "reject", "source": "user_reject", "reasonType": "rule",
                          "ruleSource": "userSettings", "reasonCode": "rule:userSettings"}, err=True),
      use("s1", "t3", "Read", {"file_path": "~/QZDIR/notes.txt"}),
      result("s1", "t3", {"decision": "accept", "source": "user_permanent", "reasonType": "rule",
                          "ruleSource": "session", "reasonCode": "rule:session"}, text="QZBODY"),
      use("s1", "t4", "Bash", {"command": "git commit -m 'QZMSG'"}),
      result("s1", "t4", {"decision": "reject", "source": "hook", "reasonType": "hook",
                          "reasonCode": "hook:PreToolUse"},
             text="PreToolUse:Bash hook error: [python ~/.claude/hooks/push_gate.py]: refused QZMSG", err=True)]
S2 = [mode("s2", "auto"),
      use("s2", "t5", "Bash", {"command": "git reset --hard QZBRANCH"}),
      result("s2", "t5", {"decision": "reject", "source": "config", "reasonType": "classifier",
                          "reasonCode": "classifier:auto-mode", "classifierCategory": "git_destructive"},
             text="denied QZMSG", err=True),
      use("s2", "t6", "Bash", {"command": "gh pr create --title QZTITLE"}),
      result("s2", "t6", {"decision": "accept", "source": "user_temporary", "grantScope": "session",
                          "reasonCode": "classifier:auto-mode"}),
      use("s2", "t8", "PowerShell", {"command": "Remove-Item -Recurse ~/QZDIR"}),
      result("s2", "t8", {"decision": "reject", "source": "hook", "reasonType": "hook",
                          "reasonCode": "hook:PreToolUse"},
             text="PreToolUse:PowerShell hook error: [command hook 3]: QZMSG", err=True)]
S3 = [mode("s3", "bypassPermissions"),
      use("s3", "t7", "Bash", {"command": "rm -rf ./QZDIR"}),
      result("s3", "t7", {"decision": "accept", "source": "user_temporary", "grantScope": "once",
                          "ruleSource": "userSettings", "reasonCode": "rule:userSettings"})]


class FrictionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gw-friction-"))
        self.tx = self.tmp / "projects"
        self.settings = self.tmp / "settings.json"
        self.settings.write_text(json.dumps({"permissions": {"ask": ["Bash(rm:*)"], "deny": ["Read(~/.ssh/**)"]}}))
        self.events = self.tmp / "events.jsonl"
        t = time.time()
        rows = [{"at": t, "hook": "push_gate", "rule": "push_gate.force", "outcome": "blocked", "tool": "Bash"},
                {"at": t, "hook": "push_gate", "rule": "push_gate.force", "outcome": "blocked", "tool": "Bash"},
                {"at": t, "hook": "work_guard", "rule": "work_guard.scope", "outcome": "nudged", "tool": "Bash"},
                {"at": t - 40 * 86400, "hook": "old_hook", "rule": "old_hook.x", "outcome": "blocked"}]
        self.events.write_text("\n".join(json.dumps(r) for r in rows) + "\n")

    def tearDown(self):
        force_rmtree(self.tmp)

    def session(self, name, records, sub=False):
        d = self.tx / "-proj-a" / ("parent/subagents" if sub else "")
        d.mkdir(parents=True, exist_ok=True)
        p = d / f"{name}.jsonl"
        p.write_text("\n".join(json.dumps(r) for r in records) + "\n")
        return p

    def friction(self, *extra, json_out=True):
        args = ["--transcripts", str(self.tx), "--events", str(self.events), "--settings", str(self.settings)]
        code, out, err = run(*args, *(["--json"] if json_out else []), *extra)
        return code, (json.loads(out) if json_out and out.strip().startswith("{") else None), out, err

    def all_sessions(self):
        self.session("s1", S1)
        self.session("s2", S2)
        self.session("s3", S3, sub=True)

    def test_fixture_gives_expected_counts(self):
        self.all_sessions()
        code, d, out, err = self.friction()
        self.assertEqual(code, 0, out + err)
        t = d["totals"]
        self.assertEqual(t["prompts"], 4)
        self.assertEqual(t["approved"], 3)
        self.assertEqual(t["rejected"], 1)
        self.assertEqual(t["denials"], 1)
        self.assertEqual(t["hook_refusals"], 2)
        self.assertEqual(t["grant_reuse"], 1)
        self.assertEqual(d["sessions"], 3)
        modes = {m["mode"]: m["sessions"] for m in d["modes"]}
        self.assertEqual(modes, {"default": 1, "auto": 1, "bypassPermissions": 1})
        shapes = {r["shape"]: r["prompts"] for r in d["top"]}
        self.assertEqual(shapes, {"Bash: rm": 2, "Bash: git push": 1, "Bash: gh pr": 1})
        hooks = {r["hook"]: r["count"] for r in d["hook_refusals"]}
        self.assertEqual(hooks, {"PreToolUse:Bash push_gate.py": 1, "PreToolUse:PowerShell command hook #3": 1})
        causes = {r["cause"]: r["prompts"] for r in d["causes"]}
        self.assertEqual(causes, {"no rule for a part (cd-compound-read, no-rule-match)": 1, "ask rule (userSettings)": 2,
                                  "auto-mode classifier": 1})
        ev = {(r["hook"], r["rule"]): r for r in d["events"]["rows"]}
        self.assertEqual(ev[("push_gate", "push_gate.force")]["blocked"], 2)
        self.assertEqual(ev[("work_guard", "work_guard.scope")]["nudged"], 1)
        self.assertNotIn(("old_hook", "old_hook.x"), ev)
        self.assertIn("classifier", " ".join(r["cause"] for r in d["denials"]))
        self.assertEqual(d["classifier_categories"], {"git_destructive": 1})

    def test_shapes_and_output_carry_no_arguments(self):
        self.all_sessions()
        for js in (True, False):
            _, _, out, err = self.friction(json_out=js)
            for c in CANARIES:
                self.assertNotIn(c, out + err, (c, js))
            self.assertNotIn("--force", out)
            self.assertNotIn("--title", out)

    def test_ask_rule_prompt_is_attributed_to_its_rule(self):
        self.all_sessions()
        _, d, _, _ = self.friction()
        per = {r["rule"]: r["prompts"] for r in d["ask_rules"]}
        self.assertEqual(per.get("Bash(rm:*)"), 2)
        causes = {r["cause"] for r in d["top"] if r["shape"] == "Bash: rm"}
        self.assertTrue(any("ask rule" in c for c in causes), causes)

    def test_bypass_session_keeps_a_delete_ask(self):
        self.all_sessions()
        _, d, _, _ = self.friction("--remove-ask", "Bash(rm:*)", "--remove-ask", "Bash(npm test:*)")
        rows = {r["rule"]: r for r in d["mode_check"]}
        rm = rows["Bash(rm:*)"]
        self.assertEqual(rm["verdict"], "keep")
        self.assertEqual(rm["after"]["bypassPermissions"], "nothing: it runs unasked")
        self.assertEqual(rm["after"]["auto"], "the classifier")
        self.assertEqual(rm["after"]["default"], "a prompt")
        self.assertEqual(rows["Bash(npm test:*)"]["verdict"], "remove to no rule")

    def test_delete_ask_can_go_without_bypass_sessions(self):
        self.session("s1", S1)
        self.session("s2", S2)
        _, d, _, _ = self.friction("--remove-ask", "Bash(rm:*)")
        self.assertEqual(d["mode_check"][0]["verdict"], "remove to no rule")

    def test_empty_input_is_not_run(self):
        self.tx.mkdir()
        code, out, _ = run("--transcripts", str(self.tx), "--events", str(self.tmp / "none.jsonl"))
        self.assertEqual(code, 3, out)
        self.assertIn("NOT-RUN", out)

    def test_transcripts_older_than_window_are_not_run(self):
        p = self.session("s1", S1)
        old = time.time() - 30 * 86400
        os.utime(p, (old, old))
        code, out, _ = run("--transcripts", str(self.tx), "--events", str(self.tmp / "none.jsonl"))
        self.assertEqual(code, 3, out)

    def test_transcripts_with_no_readable_record_are_an_error(self):
        self.session("junk", [{"type": "summary", "text": "x"}, {"note": "nothing"}])
        code, out, err = run("--transcripts", str(self.tx), "--events", str(self.tmp / "none.jsonl"))
        self.assertEqual(code, 4, out + err)
        self.assertIn("shape", out + err)

    def test_renamed_decision_field_is_an_error_not_a_zero(self):
        moved = []
        for r in S1:
            r = dict(r)
            if "permissionDecision" in r:
                r["permDecisionV2"] = r.pop("permissionDecision")
            moved.append(r)
        self.session("s1", moved)
        for fmt in (["--json"], []):
            code, out, err = run("--transcripts", str(self.tx), "--events", str(self.events), *fmt)
            self.assertEqual(code, 4, out + err)
            self.assertIn("record shape was not found", out + err)
            self.assertNotIn("prompts 0", out)

    def test_decisions_with_no_prompt_are_a_true_zero(self):
        self.session("calm", [mode("calm", "default"),
                              use("calm", "c1", "Bash", {"command": "git status"}),
                              result("calm", "c1", {"decision": "accept", "source": "config",
                                                    "reasonType": "rule", "reasonCode": "rule:userSettings"})])
        code, d, out, err = self.friction()
        self.assertEqual(code, 0, out + err)
        self.assertEqual(d["totals"]["prompts"], 0)
        self.assertEqual(d["totals"]["allowed_unasked"], 1)

    def test_events_alone_are_data(self):
        # Changed in YA2: the transcripts folder now exists (empty). A missing folder is NOT-RUN,
        # tested below; an empty one is a true zero beside the event rows.
        self.tx.mkdir()
        code, out, _ = run("--transcripts", str(self.tx), "--events", str(self.events), "--json")
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads(out)["events"]["rows"][0]["blocked"], 2)

    def test_a_moved_state_folder_moves_the_event_log(self):
        """The hooks write where GATEWARDEN_EVENTS or GATEWARDEN_STATE says; the report reads there too."""
        self.tx.mkdir()
        for name, value in (("GATEWARDEN_STATE", str(self.tmp)), ("GATEWARDEN_EVENTS", str(self.events))):
            with mock.patch.dict(os.environ, {"GATEWARDEN_STATE": "", "GATEWARDEN_EVENTS": "", name: value}):
                code, out, _ = run("--transcripts", str(self.tx), "--json")
            self.assertEqual(code, 0, out)
            self.assertEqual(json.loads(out)["events"]["rows"][0]["blocked"], 2, name)

    def test_missing_transcripts_folder_is_not_run(self):
        # Event rows exist, but the transcripts folder does not: that is not a zero.
        for fmt in (["--json"], []):
            code, out, err = run("--transcripts", str(self.tmp / "nothing"), "--events", str(self.events), *fmt)
            self.assertEqual(code, 3, out + err)
            self.assertIn("NOT-RUN", out)
            self.assertIn("not read", out)
            self.assertNotIn("0 transcript file", out)

    def test_event_rows_with_no_time_are_not_run(self):
        # A renamed `at` field: the lines exist but none can be placed in the window.
        self.session("s1", S1)
        self.events.write_text("\n".join(json.dumps({"when": time.time(), "hook": "push_gate",
                                                     "rule": "push_gate.force", "outcome": "blocked"})
                                         for _ in range(3)) + "\n")
        for fmt in (["--json"], []):
            code, out, err = run("--transcripts", str(self.tx), "--events", str(self.events),
                                 "--settings", str(self.settings), *fmt)
            self.assertEqual(code, 3, out + err)
            self.assertIn("NOT-RUN", out)
            self.assertIn("not read", out)
            self.assertNotIn("0 rows", out)

    def test_unreadable_settings_file_is_not_run(self):
        # YA3 (SF4): a --settings file that is missing, or not JSON, was given on purpose; a run
        # without its ask rules is not a count of them. The message names the file, as perm_attack
        # does for --also.
        self.session("s1", S1)
        bad = self.tmp / "settings-not-json.json"
        bad.write_text("{not json")
        for path in (self.tmp / "settings-missing.json", bad):
            for fmt in (["--json"], []):
                code, out, err = run("--transcripts", str(self.tx), "--events", str(self.events),
                                     "--settings", str(self.settings), "--settings", str(path), *fmt)
                self.assertEqual(code, 3, (path.name, fmt, out + err))
                self.assertIn("NOT-RUN", out)
                self.assertIn("--settings", out)
                self.assertIn(path.name, out)
                self.assertNotIn('"totals"', out)

    def test_some_unreadable_event_rows_are_named(self):
        # Most rows read; the ones with no time are counted and named, never silently dropped.
        self.session("s1", S1)
        with open(self.events, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"hook": "push_gate", "rule": "push_gate.force", "outcome": "blocked"}) + "\n")
            fh.write("{not json\n")
        code, d, out, err = self.friction()
        self.assertEqual(code, 0, out + err)
        self.assertEqual(d["events"]["rows_unreadable"], 2)
        self.assertEqual(d["events"]["rows_read"], 3)
        code, _, out, err = self.friction(json_out=False)
        self.assertIn("2 row(s) not read", out)

    def test_a_part_that_only_sets_a_variable_gives_no_shape(self):
        sys.path.insert(0, str(HERE))
        import perm_friction as pf
        for line, want in (("x=1; echo $x", "echo"), ("cd src && x='a b' && git push", "git push"), ("x=1", "<prog>")):
            with self.subTest(line=line):
                self.assertEqual(pf.tool_shape("Bash", {"command": line}), f"Bash: {want}")

    def test_shape_keeps_only_a_known_subcommand(self):
        sys.path.insert(0, str(HERE))
        import perm_friction as pf
        cases = {
            "echo hunter2secretvalue": "echo",
            "docker login Pa55wordXyz": "docker login",
            "aws akiaiosfodnn7example s3": "aws",
            "aws s3 cp zqsecret.txt s3://zqbucket": "aws s3",
            "sshpass Zq9xSecretPass rsync": "sshpass",
            "mytool " + "gh" + "p_" + "shortTokenValue123": "mytool",
            "mytool deploy": "mytool",
            "gh pr create --title zqtitle": "gh pr",
            "git stash drop zqref": "git stash",
            "git push origin zqbranch": "git push",
            "npm run zqscript": "npm run",
            "/opt/zqsecretdir/bin/git status": "git status",
            "Q" + ":" + "\\zqsecretdir\\tools\\mytool.exe zqarg": "mytool",  # a drive path, built so the scan passes
            "git status\nzqsecretline push": "git status",
            "docker --password=zqpass login": "docker login",
            "git -zqflagvalue": "git",
            "echo -zqflagsecret": "echo",
        }
        for line, want in cases.items():
            self.assertEqual(pf.part_shape(line), want, line)
        for line in ("echo hi\nzqsecretline", "printf zqsecret | sshpass zqpass2 ssh"):
            shape = pf.tool_shape("Bash", {"command": line})
            self.assertNotIn("zq", shape.lower(), (line, shape))

    def test_quoted_program_path_prints_no_folder_word(self):
        # A quoted program path with a space: the shape is the base name only, never a folder word;
        # a quote that opens and does not close prints <prog>. Drive paths built so the scan passes.
        sys.path.insert(0, str(HERE))
        import perm_friction as pf
        q = "Q" + ":"
        cases = {
            f'"{q}\\zqclients\\Zqacme Ltd\\run.exe" go': "run",
            f"& '{q}\\zqprojects\\Zqbluebird Deal\\x.exe' -go": "x",
            f"&'{q}\\zqprojects\\Zqbluebird Deal\\x.exe' -go": "x",
            f'"{q}\\Program Files\\Git\\bin\\git.exe" push origin zqbranch': "git push",
            f'{q}\\zqa\\"Zqmid dir"\\tool.exe zqarg': "tool",
            f'"{q}\\zqdir\\Zqopen folder\\run.exe go': "<prog>",
            f"'{q}\\zqdir\\Zqopen folder\\run.exe go": "<prog>",
            f'"{q}\\zqd\\run zqme.exe" go': "<prog>",
            f'. "{q}\\zqd\\Zqdot dir\\setup.ps1"': "<script>",
        }
        for line, want in cases.items():
            self.assertEqual(pf.part_shape(line), want, line)
            shape = pf.tool_shape("PowerShell", {"command": line})
            self.assertNotIn("zq", shape.lower(), (line, shape))

    def test_unquoted_windows_path_with_no_program_extension_prints_prog(self):
        # YA3 (SF5): an unquoted drive or backslash path with a space splits at the space, so its
        # last part is a folder word (a client or a user name). A Windows program part ends in exe,
        # cmd, bat, com or ps1; one that does not prints <prog>. Drive paths built so the scan passes.
        sys.path.insert(0, str(HERE))
        import perm_friction as pf
        q = "Q" + ":"
        cases = {
            f"{q}\\zqclients\\Zqacme Ltd\\run.exe go": "<prog>",
            f"{q}\\zqusers\\Zqjane Roe\\tools\\x.exe a": "<prog>",
            f"{q}/zqclients/Zqacme Ltd/run.exe go": "<prog>",
            "\\zqdir\\zqtool arg": "<prog>",
            ".\\zqtool arg": "<prog>",
            f'"{q}\\zqdir\\zqtool" arg': "<prog>",
            f"{q}zqtool arg": "<prog>",
            f"{q}\\zqdir\\more.com zqarg": "more",
            f"{q}\\zqdir\\tool.cmd zqarg": "tool",
            f"{q}\\zqdir\\tool.bat zqarg": "tool",
            f"{q}\\zqdir\\setup.ps1 zqarg": "<script>",
            ".\\run.exe zqarg": "run",
            # Unchanged: a forward-slash path with no drive, and a bare program word.
            "/opt/zqsecretdir/bin/git status": "git status",
            "mytool deploy": "mytool",
        }
        for line, want in cases.items():
            self.assertEqual(pf.part_shape(line), want, line)
            for tool in ("Bash", "PowerShell"):
                shape = pf.tool_shape(tool, {"command": line})
                self.assertNotIn("zq", shape.lower(), (tool, line, shape))

    def test_no_input_position_leaks_home_user_or_secret(self):
        # A made-up home, a user-name folder outside it and a secret-shaped word (built at run time)
        # in every input position: rule, command, argument, file name, settings path, and the
        # transcripts and events paths. None may reach the text or the JSON output.
        user = "zqleakuser"
        shaped = "gh" + "p_" + "Zq1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
        home = self.tmp / "home" / user
        (home / ".claude").mkdir(parents=True)
        fwd = str(home).replace("\\", "/")
        back = str(home).replace("/", "\\")
        share = f"//srv/{user}/share"
        tx = home / "projects" / shaped
        ev = home / shaped / "events.jsonl"
        ev.parent.mkdir(parents=True)
        ev.write_text(self.events.read_text())
        rules = [f"Bash(python {back}\\tools\\x.py --key {shaped}:*)", f"Read({share}/{shaped}/**)",
                 f"Bash(cat {fwd}/{shaped}/notes:*)"]
        settings = home / ".claude" / shaped / "settings.json"
        settings.parent.mkdir(parents=True)
        settings.write_text(json.dumps({"permissions": {"ask": rules, "allow": [f"Read({fwd}/{shaped}.txt)"]}}))
        recs = [mode("s9", "default"),
                use("s9", "v1", "Bash", {"command": f'"{back}\\Zqfolderword Ltd\\run.exe" --key {shaped}'}),
                result("s9", "v1", {"decision": "accept", "source": "user_temporary", "grantScope": "once",
                                    "reasonCode": "rule:userSettings"}),
                use("s9", "v2", "Bash", {"command": f"python {back}\\tools\\x.py --key {shaped}"}),
                result("s9", "v2", {"decision": "accept", "source": "user_temporary", "grantScope": "once",
                                    "reasonCode": "rule:userSettings"}),
                use("s9", "v3", "Read", {"file_path": f"{share}/{shaped}/notes.txt"}),
                result("s9", "v3", {"decision": "accept", "source": "user_temporary", "grantScope": "once",
                                    "reasonType": "rule", "ruleSource": "userSettings",
                                    "reasonCode": "rule:userSettings"}),
                use("s9", "v4", "Read", {"file_path": f"{fwd}/{shaped}/x.txt"}),
                result("s9", "v4", {"decision": "reject", "source": "hook", "reasonType": "hook",
                                    "reasonCode": "hook:PreToolUse"},
                       text=f"PreToolUse:Read hook error: [python {back}\\{shaped}\\guard.py]: no", err=True)]
        tx.mkdir(parents=True)
        (tx / f"{shaped}.jsonl").write_text("\n".join(json.dumps(r) for r in recs) + "\n")
        env = dict(os.environ, USERPROFILE=str(home), HOME=str(home), USERNAME=user, USER=user, LOGNAME=user)
        base = ["--transcripts", str(tx), "--events", str(ev), "--settings", str(settings)]
        for r in rules + [f"Bash(git push {shaped}:*)"]:
            base += ["--remove-ask", r]
        for fmt in (["--json"], []):
            code, out, err = run(*base, *fmt, env=env)
            self.assertEqual(code, 0, out + err)
            for bad in (user, shaped.lower(), "zqfolderword"):
                self.assertNotIn(bad, (out + err).lower(), (bad, fmt))
            self.assertIn("<redacted>", out)

    def test_no_input_position_leaks_a_40_char_word_holding_slash_or_plus(self):
        # YA3: the same walk with a made-up 40-character secret-shaped word that holds '/' or '+',
        # built from parts at run time. It is tested whole before any split, so no piece prints.
        user = "zqleakuser"
        for i, fx in enumerate((FX_SLASH, FX_PLUS)):
            pieces = [p.lower() for p in re.split(r"[/+]", fx) if len(p) >= 5]
            home = self.tmp / f"h{i}" / user
            (home / ".claude").mkdir(parents=True)
            fwd = str(home).replace("\\", "/")
            back = str(home).replace("/", "\\")
            share = f"//srv/{user}/share"
            tx = home / "projects" / fx
            ev = home / fx / "events.jsonl"
            ev.parent.mkdir(parents=True)
            ev.write_text(self.events.read_text())
            rules = [f"Bash(python {back}\\tools\\x.py --key {fx}:*)", f"Read({share}/{fx}/**)",
                     f"Bash(cat {fwd}/{fx}/notes:*)", f"Bash(aws configure set k {fx})",
                     f"Bash(curl -H 'X-K: {fx}' x)"]
            settings = home / ".claude" / fx / "settings.json"
            settings.parent.mkdir(parents=True)
            settings.write_text(json.dumps({"permissions": {"ask": rules, "allow": [f"Read({fwd}/{fx}.txt)"]}}))
            recs = [mode("s9", "default"),
                    use("s9", "v1", "Bash", {"command": f'"{back}\\Zqfolderword Ltd\\run.exe" --key {fx}'}),
                    result("s9", "v1", {"decision": "accept", "source": "user_temporary", "grantScope": "once",
                                        "reasonCode": "rule:userSettings"}),
                    use("s9", "v2", "Bash", {"command": f"python {back}\\tools\\x.py --key={fx}"}),
                    result("s9", "v2", {"decision": "accept", "source": "user_temporary", "grantScope": "once",
                                        "reasonCode": "rule:userSettings"}),
                    use("s9", "v3", "Read", {"file_path": f"{share}/{fx}/notes.txt"}),
                    result("s9", "v3", {"decision": "accept", "source": "user_temporary", "grantScope": "once",
                                        "reasonType": "rule", "ruleSource": "userSettings",
                                        "reasonCode": "rule:userSettings"}),
                    use("s9", "v4", "Read", {"file_path": f"{fwd}/{fx}/x.txt"}),
                    result("s9", "v4", {"decision": "reject", "source": "hook", "reasonType": "hook",
                                        "reasonCode": "hook:PreToolUse"},
                           text=f"PreToolUse:Read hook error: [python {back}\\{fx}\\guard.py]: no", err=True)]
            log = tx / f"{fx}.jsonl"
            log.parent.mkdir(parents=True, exist_ok=True)
            log.write_text("\n".join(json.dumps(r) for r in recs) + "\n")
            env = dict(os.environ, USERPROFILE=str(home), HOME=str(home), USERNAME=user, USER=user, LOGNAME=user)
            base = ["--transcripts", str(tx), "--events", str(ev), "--settings", str(settings)]
            for r in rules + [f"Bash(git push {fx}:*)", f"Bash(echo '{fx}':*)"]:
                base += ["--remove-ask", r]
            for fmt in (["--json"], []):
                code, out, err = run(*base, *fmt, env=env)
                self.assertEqual(code, 0, out + err)
                for bad in [user, "zqfolderword"] + pieces:
                    self.assertNotIn(bad, (out + err).lower(), (bad, fmt))
                self.assertIn("<redacted>", out)

    def test_redaction_keeps_a_path_and_drops_a_word_holding_slash_or_plus(self):
        # A plain path keeps its folder words; a 40-character secret-shaped word with '/' or '+' goes
        # whole in every spot: alone, quoted, after '=', after ':', inside a path, in a rule.
        sys.path.insert(0, str(HERE))
        import perm_friction as pf
        plain = "rw/p11/YA3/base/packs/warden/skills/revenantworks-warden-gatewarden/scripts"
        self.assertEqual(pf.redact_text(plain), plain)
        self.assertEqual(pf.redact_text("Read(~/" + plain + "/**)"), "Read(~/" + plain + "/**)")
        for fx in (FX_SLASH, FX_PLUS):
            pieces = [p.lower() for p in re.split(r"[/+]", fx) if len(p) >= 5]
            for text in (fx, f"'{fx}'", f'"{fx}"', f"--key={fx}", f"X-K:{fx}", f"Bash(set k {fx}:*)",
                         f"/opt/{fx}/bin", f"{plain}/{fx}", f"a {fx} b", f"({fx})"):
                got = pf.redact_text(text)
                self.assertIn("<redacted>", got, text)
                for p in pieces:
                    self.assertNotIn(p, got.lower(), (text, got))

    def test_generated_keys_never_keep_12_chars_in_any_form(self):
        # YA4 (MF1): 600 generated keys in every quoting form the ZD probe used, in process. The
        # rule is general, so no form may keep 12 or more contiguous characters of a key.
        sys.path.insert(0, str(HERE))
        import perm_friction as pf
        samples = gen_samples()
        self.assertEqual(len(samples), 600)
        for fx in samples:
            half = len(fx) // 2
            forms = (fx, f"--key={fx}", f"'{fx[:half]}'\"{fx[half:]}\"", f'"{fx}"', f"a{fx[:half]}'{fx[half:]}'",
                     f"https://x.example/a?k={fx}&b=1", f"/opt/{fx}/bin", f"ZQ_K={fx} run", f"$env:ZQ_K='{fx}'",
                     f"a\r\n{fx}\r\nb", f"a\x01{fx}\x02b", f"X-K:{fx}", f"Bash(set k {fx}:*)", f"({fx})",
                     f"rw/p11/YA3/base/{fx}/x.py")
            for text in forms:
                got = pf.redact_text(text)
                self.assertEqual(kept12(fx, grams12(got)), [], (text, got))

    def test_plus_eq_and_percent_keys_are_redacted_whole(self):
        # YA4 (MF1): the ZD shapes that printed whole: a key holding '/', '+' and '=', and one
        # written with %XX escapes. Built from parts at run time.
        sys.path.insert(0, str(HERE))
        import perm_friction as pf
        plus_eq = "Zq4Rt" + "/" + "Kp7Lm+Wx2" + "=" + "Vb9Nh" + "+" + "Sy3Td" + "/" + "Fg6Cz" + "=" + "Ae1Uo"
        pct = "%2F".join(["abc", "def"]) + "%2B" + "ghi%3Djkl" + "%2F" + "mno%2Bpqr%3Dstu"
        for fx in (plus_eq, pct):
            for text in (fx, f"--key={fx}", f'"{fx}"', f"https://x.example/?k={fx}", f"ZQ_K={fx}",
                         f"$env:K='{fx}'", f"a\r\n{fx}", f"a\x01{fx}"):
                got = pf.redact_text(text)
                self.assertIn("<redacted>", got, text)
                self.assertEqual(kept12(fx, grams12(got)), [], (text, got))
        # Real paths still print as paths, home and user parts redacted as before.
        for plain in ("rw/p11/YA4/base/packs/warden/skills/revenantworks-warden-gatewarden/scripts",
                      ".dispatch/runs/2026-12-17-permission-review/waves/YA4.md",
                      "github/ExampleOrg/project/handbook/config/CLAUDE.global.REFERENCE.md",
                      "node_modules/@types/node/index.d.ts", "src/main/java/com/example/AppConfig2.java"):
            self.assertEqual(pf.redact_text(f"Read(./{plain})"), f"Read(./{plain})")

    def test_a_word_over_4000_characters_is_replaced_whole_as_long(self):
        # YA4 (SF2): the work cap. A word over 4,000 characters goes whole as '<long>'; one of
        # 4,000 is still read, and the words around a long one still print. One narrow token over
        # 128 characters is redacted whole without the shape tests.
        sys.path.insert(0, str(HERE))
        import perm_friction as pf
        self.assertEqual(pf.redact_text("x" * 4001), "<long>")
        self.assertEqual(pf.redact_text("Bash(" + "ab-" * 2000 + ":*)"), "<long>")
        self.assertEqual(pf.redact_text("git push " + "a/" * 3000 + " now"), "git push <long> now")
        word = "ab/" * 1333 + "a"
        self.assertEqual(len(word), 4000)
        self.assertEqual(pf.redact_text(word), word)
        self.assertEqual(pf.redact_text("y" * 129), "<redacted>")
        self.assertEqual(pf.redact_text("y" * 128), "y" * 128)

    def test_redaction_is_linear_on_a_long_line_and_many_rules(self):
        # YA4 (SF2): a 200,000-character line in each slow shape the ZD timing probe and this round
        # found, then 2,000 rules through scrub, each pair under 2 seconds. The many-word shapes
        # come first: on 5e59d8f the first one alone takes far longer.
        sys.path.insert(0, str(HERE))
        import perm_friction as pf
        n = 200_000
        words = lambda w: " ".join([w] * (n // (len(w) + 1)))  # noqa: E731
        shapes = {"letters_3999": words("y" * 3999),
                  "quoted_3998": words("'" + "ab-" * 1332 + "ab'"),
                  "mixed_runs": words(("Ab1/" * 990) + "Ab1"),
                  "eyj_runs": words("eyJ" * 1300 + "."),
                  "short_words": words("ab1/Cd2+Ef3="),
                  "x": "x" * n, "a_slash": "a/" * (n // 2), "ab_dash": "Bash(" + "ab-" * (n // 3) + ")"}
        rules = [f"Bash(zqtool --flag{i} {'Ab' * 12}{i}:*)" for i in range(2000)]
        for name, line in shapes.items():
            self.assertGreaterEqual(len(line), n - 4000, name)
            t = time.perf_counter()
            pf.redact_text(line)
            pf.scrub(rules)
            took = time.perf_counter() - t
            self.assertLess(took, 2.0, (name, round(took, 2)))

    def test_generated_keys_never_print_12_chars_from_any_input_position(self):
        # YA4 (MF1): proof by generation through the script. Each generated key sits in a rule
        # (settings ask list and --remove-ask), a command, an argument, a file name, a settings
        # path, the transcripts folder and an event row; text and --json. No output may hold 12
        # or more contiguous characters of any key. Fifty keys share one run.
        samples = gen_samples()
        user = "zqleakuser"
        checked = 0
        acc = {"decision": "accept", "source": "user_temporary", "grantScope": "once",
               "reasonCode": "rule:userSettings"}
        for b in range(0, len(samples), 50):
            group = samples[b:b + 50]
            home = self.tmp / f"g{b}" / user
            (home / ".claude").mkdir(parents=True)
            fwd = str(home).replace("\\", "/")
            back = str(home).replace("/", "\\")
            share = f"//srv/{user}/share"
            tx = home / "p" / group[0].strip("/")  # a leading '/' would make the path absolute
            tx.mkdir(parents=True)
            ev = home / "e" / "events.jsonl"
            ev.parent.mkdir(parents=True)
            t = time.time()
            ev.write_text("\n".join(json.dumps({"at": t, "hook": "push_gate", "rule": f"push_gate.{fx}",
                                                "outcome": "blocked", "tool": "Bash"}) for fx in group) + "\n")
            args = ["--transcripts", str(tx), "--events", str(ev), "--top", "1000"]
            for j, fx in enumerate(group):
                rules = [f"Bash(python {back}\\tools\\x.py --key {fx}:*)", f"Read({share}/{fx}/**)",
                         f"Bash(curl -H 'X-K: {fx}' x)", f"Bash(zqtool --key={fx}:*)"]
                cfg = home / ".claude" / fx.strip("/") / "settings.json"
                cfg.parent.mkdir(parents=True, exist_ok=True)
                cfg.write_text(json.dumps({"permissions": {"ask": rules, "allow": [f"Read({fwd}/{fx}.txt)"]}}))
                args += ["--settings", str(cfg), "--remove-ask", rules[j % len(rules)]]
                sid = f"s{j}"
                recs = [mode(sid, "default"),
                        use(sid, "v1", "Bash", {"command": f"python {back}\\tools\\x.py --key {fx}"}),
                        result(sid, "v1", acc),
                        use(sid, "v2", "Bash", {"command": f"zqtool --key={fx} '{fx}'"}),
                        result(sid, "v2", acc),
                        use(sid, "v3", "Read", {"file_path": f"{share}/{fx}/notes.txt"}),
                        result(sid, "v3", dict(acc, reasonType="rule", ruleSource="userSettings")),
                        use(sid, "v4", "Read", {"file_path": f"{fwd}/{fx}/x.txt"}),
                        result(sid, "v4", {"decision": "reject", "source": "hook", "reasonType": "hook",
                                           "reasonCode": "hook:PreToolUse"},
                               text=f"PreToolUse:Read hook error: [python {back}\\{fx}\\guard.py]: no", err=True)]
                log = tx / f"{fx.strip('/')}.jsonl"
                log.parent.mkdir(parents=True, exist_ok=True)
                log.write_text("\n".join(json.dumps(r) for r in recs) + "\n")
            env = dict(os.environ, USERPROFILE=str(home), HOME=str(home), USERNAME=user, USER=user, LOGNAME=user)
            for fmt in (["--json"], []):
                code, out, err = run(*args, *fmt, env=env)
                self.assertEqual(code, 0, err[-3000:])
                self.assertIn("<redacted>", out)
                grams = grams12(out + err)
                for fx in group:
                    self.assertEqual(kept12(fx, grams), [], (fmt, b))
                    checked += 1
        self.assertEqual(checked, 1200)

    def test_rules_and_paths_are_redacted(self):
        # A made-up home and user name; every rule, path and reason printed must lose them.
        user = "zqfakeuser"
        home = self.tmp / "home" / user
        (home / ".claude").mkdir(parents=True)
        fwd = str(home).replace("\\", "/")
        back = str(home).replace("/", "\\")
        rules = [f"Read({fwd}/private/**)", f"Bash(cat {back}\\private\\notes:*)", f"Read(//srv/{user}/share/**)"]
        settings = home / ".claude" / "settings.json"
        settings.write_text(json.dumps({"permissions": {"ask": rules, "allow": [f"Read({fwd}/private/open.txt)"]}}))
        self.session("s1", S1)
        env = dict(os.environ, USERPROFILE=str(home), HOME=str(home), USERNAME=user, USER=user, LOGNAME=user)
        base = ["--transcripts", str(self.tx), "--events", str(self.events), "--settings", str(settings)]
        for r in rules:
            base += ["--remove-ask", r]
        for fmt in (["--json"], []):
            code, out, err = run(*base, *fmt, env=env)
            self.assertEqual(code, 0, err)
            self.assertNotIn(user, (out + err).lower())
            self.assertIn("~/private", out.replace("\\\\", "/").replace("\\", "/"))
            self.assertIn("<user>", out)
        code, out, err = run("--transcripts", str(home / "none"), "--events", str(home / "none.jsonl"), env=env)
        self.assertEqual(code, 3, out + err)
        self.assertNotIn(user, (out + err).lower())

    def test_inline_hook_attachment_name_is_not_printed(self):
        # A hook wired as inline command text: its name is the text itself, so it prints as <inline>.
        def att(name):
            return {"type": "attachment", "sessionId": "s1", "timestamp": now_iso(),
                    "attachment": {"type": "hook_blocking_error", "hookName": name}}
        self.session("s1", S1 + [att("python3 -c 'import os; QZINLINE'"), att("PreToolUse:Bash"),
                                 att("python ~/.claude/hooks/push_gate.py QZARG")])
        for js in (True, False):
            code, d, out, err = self.friction(json_out=js)
            self.assertEqual(code, 0, out + err)
            self.assertNotIn("QZINLINE", out + err)
            self.assertNotIn("QZARG", out + err)
            self.assertNotIn("importos", out)
            if js:
                got = {r["hook"]: r["count"] for r in d["hook_blocking_attachments"]}
                self.assertEqual(got, {"<inline>": 1, "PreToolUse:Bash": 1, "push_gate.py": 1})

    def test_session_with_no_mode_counts_as_unknown_and_keeps_a_delete_ask(self):
        # s4 records no permission mode: counted under unknown, and a destructive ask stays keep,
        # as with a bypass session, since nothing shows that an ask is not the only check left.
        s4 = [use("s4", "u1", "Bash", {"command": "rm -rf ./QZDIR"}),
              result("s4", "u1", {"decision": "accept", "source": "user_temporary", "grantScope": "once",
                                  "ruleSource": "userSettings", "reasonCode": "rule:userSettings"})]
        self.session("s1", S1)
        self.session("s2", S2)
        self.session("s4", s4)
        _, d, out, err = self.friction("--remove-ask", "Bash(rm:*)", "--remove-ask", "Bash(npm test:*)")
        modes = {m["mode"]: m["sessions"] for m in d["modes"]}
        self.assertEqual(modes, {"default": 1, "auto": 1, "unknown": 1})
        rows = {r["rule"]: r for r in d["mode_check"]}
        self.assertEqual(rows["Bash(rm:*)"]["verdict"], "keep")
        self.assertIn("unknown", rows["Bash(rm:*)"]["after"])
        self.assertEqual(rows["Bash(npm test:*)"]["verdict"], "remove to no rule")

    def test_top_limits_the_table(self):
        self.all_sessions()
        _, d, _, _ = self.friction("--top", "1")
        self.assertEqual(len(d["top"]), 1)
        self.assertEqual(d["top"][0]["shape"], "Bash: rm")


class ConfigDir(unittest.TestCase):
    def test_the_moved_user_folder_is_read_and_named(self):
        tmp = Path(tempfile.mkdtemp(prefix="gw-conf-"))
        try:
            conf = tmp / "conf"
            (conf / "projects" / "p").mkdir(parents=True)
            rows = [use("s", "t1", "Read", {"file_path": str(conf / "settings.json")}),
                    {"type": "user", "sessionId": "s", "timestamp": now_iso(), "permissionDecision":
                     {"decision": "accept", "source": "user_temporary", "toolUseID": "t1"},
                     "message": {"content": [{"type": "tool_result", "tool_use_id": "t1", "content": "ok"}]}}]
            (conf / "projects" / "p" / "s.jsonl").write_text(
                "\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
            with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(conf)}):
                code, out, err = run("--json", "--project", str(tmp), "--events", str(tmp / "none.jsonl"))
        finally:
            force_rmtree(tmp)
        d = json.loads(out)
        self.assertEqual(d.get("transcripts", {}).get("files"), 1, out[:300] + err)
        self.assertTrue(d["claude_home"].endswith("conf"), d["claude_home"])


if __name__ == "__main__":
    unittest.main()
