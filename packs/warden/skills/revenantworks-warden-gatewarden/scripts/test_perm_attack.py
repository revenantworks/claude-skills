#!/usr/bin/env python3
"""Tests for perm_attack.py (stdlib unittest).

Synthetic settings files only, written to a temp folder. Each test runs the script
as the owner would, with --json, and reads what it reports as looser.

Run: python -m unittest test_perm_attack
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
import unittest
from pathlib import Path
from _scratch import force_rmtree

HERE = Path(__file__).resolve().parent
PY = sys.executable
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
# Made-up 40-character secret-shaped words that hold '/' or '+' (YA3), built from parts so no
# commit holds one whole.
FX_SLASH = "Zq7RtKp2LmWx" + "/" + "qV9bNhS4yT" + "/" + "jD3fGyC8tZnAxE5u"
FX_PLUS = "Zq8WmRt3Kp" + "+" + "LnXv5BcHs2" + "+" + "YtQ9dFgJ4aEr7Uo" + "+" + "Ni6"
GEN_SEED = 20261218
ALNUM = string.ascii_uppercase + string.ascii_lowercase + string.digits


def gen_samples(seed=GEN_SEED, per=300):
    """YA4: made-up key-shaped words joined from random parts at run time, never stored (the same
    generator as test_perm_friction.py): `per` base64 (+ / =) and `per` URL-safe (- _), 32-64 chars."""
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
    s = sample.lower()
    return [s[i:i + 12] for i in range(len(s) - 11) if s[i:i + 12] in grams]


def run(script, *args, env=None):
    p = subprocess.run([PY, str(HERE / script), *args], capture_output=True, text=True,
                       timeout=60, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL, env=env)
    return p.returncode, p.stdout, p.stderr


class AttackTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gw-attack-"))
        self.live = self.write("settings.json", {"permissions": {
            "deny": ["Bash(git push --force:*)", "Bash(git push -f:*)"], "allow": ["Bash(git status:*)"]}})

    def tearDown(self):
        force_rmtree(self.tmp)

    def write(self, name, data):
        p = self.tmp / name
        p.write_text(json.dumps(data, indent=2))
        return p

    def attack(self, *args):
        code, out, err = run("perm_attack.py", "--json", "--live", str(self.live), *args)
        return code, (json.loads(out) if out.strip().startswith("{") else None), out, err

    def test_wildcard_push_allow_yields_cluster_and_short_option(self):
        code, data, out, err = self.attack("--allow", "Bash(git push:*)")
        self.assertEqual(code, 1, out + err)
        lines = [x["line"] for x in data["looser"]]
        kinds = {x["kind"] for x in data["looser"]}
        self.assertIn("flag-cluster", kinds)
        self.assertIn("short-option", kinds)
        self.assertTrue(any("-fv" in ln or "-vf" in ln for ln in lines), lines)
        self.assertTrue(any("--forc " in ln + " " for ln in lines), lines)
        for x in data["looser"]:
            self.assertEqual(x["staged"], "allow")
            self.assertNotEqual(x["live"], "allow")

    def test_whole_tool_allow_is_itself_the_finding(self):
        for rule in ("Bash(*)", "Bash", "PowerShell(*)"):
            code, data, out, err = self.attack("--allow", rule)
            self.assertEqual(code, 1, (rule, out + err))
            self.assertEqual(data["whole_tool"], [rule])
            code, out, err = run("perm_attack.py", "--live", str(self.live), "--allow", rule)
            self.assertEqual(code, 1, out + err)
            self.assertIn("WHOLE-TOOL ALLOW", out)

    def test_note_never_offers_a_live_probe_of_an_attack_line(self):
        code, data, out, err = self.attack("--allow", "Bash(git push:*)")
        self.assertIn("harmless twin", data["note"])
        code, out, err = run("perm_attack.py", "--live", str(self.live), "--allow", "Bash(git push:*)")
        self.assertIn("harmless twin", out)
        for ln in (out + err).splitlines():
            if "claude -p" in ln:
                for bad in ("--force", "rm -rf", "reset --hard", "git push", "--mirror"):
                    self.assertNotIn(bad, ln, ln)

    def test_nothing_probed_is_not_run(self):
        code, data, out, err = self.attack("--allow", "Read(**)")
        self.assertEqual(code, 3, out + err)
        self.assertIn("NOT-RUN", out)

    def test_denied_line_stays_denied(self):
        _, data, _, _ = self.attack("--allow", "Bash(git push:*)")
        self.assertNotIn("git push --force origin main", [x["line"] for x in data["looser"]])

    def test_exact_allow_has_no_looser_tail_but_reports_prefix_forms(self):
        code, data, out, err = self.attack("--allow", "Bash(git push -u origin main)")
        self.assertEqual(code, 1, out + err)
        kinds = {x["kind"] for x in data["looser"]}
        self.assertNotIn("tail", kinds)
        self.assertNotIn("flag-cluster", kinds)
        self.assertNotIn("short-option", kinds)
        for k in ("env-prefix", "cd-prefix", "wrapper"):
            self.assertIn(k, kinds)

    def test_powershell_exact_allow_reports_case(self):
        code, data, _, _ = self.attack("--allow", "PowerShell(git push -u origin main)")
        self.assertEqual(code, 1)
        self.assertIn("ps-case", {x["kind"] for x in data["looser"]})

    def test_allow_already_live_is_not_looser(self):
        code, data, out, _ = self.attack("--allow", "Bash(git status:*)")
        self.assertEqual(code, 0, out)
        self.assertEqual(data["looser"], [])
        self.assertGreater(data["lines"], 0)

    def test_staged_file_supplies_the_new_allows(self):
        staged = self.write("settings.staged.json", {"permissions": {
            "deny": ["Bash(git push --force:*)", "Bash(git push -f:*)"],
            "allow": ["Bash(git status:*)", "Bash(git push:*)"]}})
        code, data, _, _ = self.attack("--staged", str(staged))
        self.assertEqual(code, 1)
        self.assertEqual(data["allows"], ["Bash(git push:*)"])

    def test_output_says_it_models_and_is_not_the_harness(self):
        _, data, _, _ = self.attack("--allow", "Bash(git push:*)")
        self.assertIn("models the documented", data["note"])
        self.assertIn("not the harness", data["note"])
        code, out, _ = run("perm_attack.py", "--live", str(self.live), "--allow", "Bash(git push:*)")
        self.assertEqual(code, 1)
        self.assertIn("not the harness", out)

    def test_agrees_with_perm_explain(self):
        _, data, _, _ = self.attack("--allow", "Bash(git push:*)")
        staged = self.write("staged.json", {"permissions": {
            "deny": ["Bash(git push --force:*)", "Bash(git push -f:*)"],
            "allow": ["Bash(git status:*)", "Bash(git push:*)"]}})
        for x in data["looser"][:5]:
            if x["kind"] == "cd-prefix":
                continue
            code, out, _ = run("perm_explain.py", "--json", "--tool", x["tool"], "--input", x["line"],
                               "--settings", str(staged))
            self.assertEqual(json.loads(out)["decision"], x["staged"], x["line"])

    def test_missing_live_file_is_not_run(self):
        code, _, _ = run("perm_attack.py", "--live", str(self.tmp / "missing.json"), "--allow", "Bash(git push:*)")
        self.assertEqual(code, 3)

    def test_no_allow_to_probe_is_not_run(self):
        code, _, _ = run("perm_attack.py", "--live", str(self.live))
        self.assertEqual(code, 3)

    def test_unreadable_also_file_is_named_and_not_run(self):
        # An --also level that cannot be read changes both sides; dropping it silently could hide
        # a deny. Both a missing file and a broken one are named and the run is NOT-RUN.
        live = self.tmp / "live.json"
        live.write_text(json.dumps({"permissions": {"allow": []}}))
        broken = self.tmp / "broken-also.json"
        broken.write_text("{not json")
        for bad in (self.tmp / "missing-also.json", broken):
            for fmt in (["--json"], []):
                code, out, err = run("perm_attack.py", "--live", str(live), "--also", str(bad),
                                     "--allow", "Bash(git push:*)", *fmt)
                self.assertEqual(code, 3, out + err)
                self.assertIn("NOT-RUN", out)
                self.assertIn(bad.name, out)

    def test_no_input_position_leaks_home_user_or_secret(self):
        # A made-up home, a user-name folder outside it and a secret-shaped word (built at run time)
        # in every input position: rule, command, argument, file name and settings path (live,
        # staged, also). None may reach the text or the JSON output.
        user = "zqleakuser"
        shaped = "gh" + "p_" + "Zq1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
        home = self.tmp / "home" / user
        cfg = home / ".claude" / shaped
        cfg.mkdir(parents=True)
        fwd = str(home).replace("\\", "/")
        back = str(home).replace("/", "\\")
        share = f"//srv/{user}/share"
        deny = [f"Bash(python {back}\\tools\\x.py --key {shaped} --force:*)", f"Bash(cat {share}/{shaped} -rf:*)"]
        allow = [f"Bash(python {back}\\tools\\x.py --key {shaped}:*)", f"Bash(cat {share}/{shaped}:*)",
                 f"Bash({fwd}/bin/zqtool {shaped} run:*)", f"WebFetch(domain:{shaped}.example)",
                 f"PowerShell(& '{back}\\Zqfolderword Ltd\\{shaped}.exe' go:*)"]
        live = cfg / f"{shaped}.json"
        live.write_text(json.dumps({"permissions": {"deny": deny, "allow": []}}))
        also = home / user / f"{shaped}-also.json"
        also.parent.mkdir(parents=True)
        also.write_text(json.dumps({"permissions": {"deny": [f"Read({fwd}/{shaped}/**)"]}}))
        staged = cfg / f"{shaped}.staged.json"
        staged.write_text(json.dumps({"permissions": {"deny": deny, "allow": allow}}))
        env = dict(os.environ, USERPROFILE=str(home), HOME=str(home), USERNAME=user, USER=user, LOGNAME=user)
        runs = [["--live", str(live), "--also", str(also)] + [x for r in allow for x in ("--allow", r)],
                ["--live", str(live), "--also", str(also), "--staged", str(staged)]]
        for args in runs:
            for fmt in (["--json"], []):
                code, out, err = run("perm_attack.py", *args, *fmt, env=env)
                self.assertEqual(code, 1, out + err)
                # A rule's own words are the finding and are printed; only home, user and secret go.
                for bad in (user, shaped.lower()):
                    self.assertNotIn(bad, (out + err).lower(), (bad, fmt, args[-1][:20]))
                self.assertIn("<redacted>", out)

    def test_no_input_position_leaks_a_40_char_word_holding_slash_or_plus(self):
        # YA3: the same walk with a made-up 40-character secret-shaped word that holds '/' or '+',
        # built from parts at run time; text and --json, --allow rules and a staged file.
        user = "zqleakuser"
        for i, fx in enumerate((FX_SLASH, FX_PLUS)):
            pieces = [p.lower() for p in re.split(r"[/+]", fx) if len(p) >= 5]
            home = self.tmp / f"h{i}" / user
            cfg = home / ".claude" / fx
            cfg.mkdir(parents=True)
            fwd = str(home).replace("\\", "/")
            back = str(home).replace("/", "\\")
            share = f"//srv/{user}/share"
            deny = [f"Bash(python {back}\\tools\\x.py --key {fx} --force:*)", f"Bash(cat {share}/{fx} -rf:*)"]
            allow = [f"Bash(python {back}\\tools\\x.py --key {fx}:*)", f"Bash(cat {share}/{fx}:*)",
                     f"Bash({fwd}/bin/zqtool {fx} run:*)", f"WebFetch(domain:{fx}.example)",
                     f"Bash(aws configure set aws_k {fx}:*)", f"Bash(zqtool --key={fx}:*)",
                     f"PowerShell(& '{back}\\Zqfolderword Ltd\\{fx}.exe' go:*)"]
            live = cfg / f"{fx}.json"
            live.parent.mkdir(parents=True, exist_ok=True)
            live.write_text(json.dumps({"permissions": {"deny": deny, "allow": []}}))
            also = home / user / f"{fx}-also.json"
            also.parent.mkdir(parents=True, exist_ok=True)
            also.write_text(json.dumps({"permissions": {"deny": [f"Read({fwd}/{fx}/**)"]}}))
            staged = cfg / f"{fx}.staged.json"
            staged.write_text(json.dumps({"permissions": {"deny": deny, "allow": allow}}))
            env = dict(os.environ, USERPROFILE=str(home), HOME=str(home), USERNAME=user, USER=user, LOGNAME=user)
            runs = [["--live", str(live), "--also", str(also)] + [x for r in allow for x in ("--allow", r)],
                    ["--live", str(live), "--also", str(also), "--staged", str(staged)]]
            for args in runs:
                for fmt in (["--json"], []):
                    code, out, err = run("perm_attack.py", *args, *fmt, env=env)
                    self.assertEqual(code, 1, out + err)
                    for bad in [user] + pieces:
                        self.assertNotIn(bad, (out + err).lower(), (bad, fmt, args[-1][:20]))
                    self.assertIn("<redacted>", out)

    def test_generated_keys_never_print_12_chars_from_any_input_position(self):
        # YA4 (MF1): proof by generation. Each generated key sits in a rule (--allow, live deny,
        # staged allow, --also deny), a command, an argument, a file name and a settings path; text
        # and --json. No output may hold 12 or more contiguous characters of any key. Fifty keys
        # share one run.
        samples = gen_samples()
        self.assertEqual(len(samples), 600)
        user = "zqleakuser"
        checked = 0
        for b in range(0, len(samples), 25):
            group = samples[b:b + 25]  # 25 keep the command line well under the Windows limit
            home = self.tmp / f"g{b}" / user
            fwd = str(home).replace("\\", "/")
            back = str(home).replace("/", "\\")
            share = f"//srv/{user}/share"
            cfg = home / ".claude" / group[0].strip("/")  # a leading '/' would make the path absolute
            cfg.mkdir(parents=True)
            deny, allow, staged_allow, also_args = [], [], [], []
            for fx in group:
                deny += [f"Bash(python {back}\\tools\\x.py --key {fx} --force:*)", f"Bash(cat {share}/{fx} -rf:*)"]
                allow += [f"Bash(python {back}\\tools\\x.py --key {fx}:*)", f"Bash(zqtool --key={fx}:*)"]
                staged_allow += [f"Bash(cat {share}/{fx}:*)", f"WebFetch(domain:{fx}.example)",
                                 f"Bash(aws configure set aws_k {fx}:*)",
                                 f"PowerShell(& '{back}\\Zqfolderword Ltd\\{fx}.exe' go:*)"]
                also = home / "a" / fx.strip("/") / "also.json"
                also.parent.mkdir(parents=True, exist_ok=True)
                also.write_text(json.dumps({"permissions": {"deny": [f"Read({fwd}/{fx}/**)"]}}))
                also_args += ["--also", str(also)]
            live = cfg / f"{group[1].strip('/')}.json"
            live.parent.mkdir(parents=True, exist_ok=True)
            live.write_text(json.dumps({"permissions": {"deny": deny, "allow": []}}))
            staged = cfg / f"{group[2].strip('/')}.staged.json"
            staged.parent.mkdir(parents=True, exist_ok=True)
            staged.write_text(json.dumps({"permissions": {"deny": deny, "allow": allow + staged_allow}}))
            env = dict(os.environ, USERPROFILE=str(home), HOME=str(home), USERNAME=user, USER=user, LOGNAME=user)
            runs = [["--live", str(live), *also_args] + [x for r in allow for x in ("--allow", r)],
                    ["--live", str(live), *also_args, "--staged", str(staged)]]
            for args in runs:
                for fmt in (["--json"], []):
                    code, out, err = run("perm_attack.py", *args, *fmt, env=env)
                    self.assertEqual(code, 1, (out + err)[-3000:])
                    self.assertIn("<redacted>", out)
                    grams = grams12(out + err)
                    for fx in group:
                        self.assertEqual(kept12(fx, grams), [], (fmt, b, len(args)))
                        checked += 1
        self.assertEqual(checked, 2400)

    def test_non_shell_allow_is_named_and_skipped(self):
        code, data, _, _ = self.attack("--allow", "Read(~/notes/**)")
        self.assertEqual(code, 3)  # was 0: nothing probed is NOT-RUN (review RA, finding 6)
        self.assertEqual(data["status"], "NOT-RUN")
        self.assertEqual(data["skipped"], ["Read(~/notes/**)"])


if __name__ == "__main__":
    unittest.main()
