"""Tests for trust_vet.py's reading of PowerShell's -EncodedCommand: a line that hands a command over fails, a line
that only names the option holds, and prose is judged by the base64 text alone.

Run: python -m unittest test_encoded_command
"""
import base64
import json
import unittest

from test_trust_vet import CLEAN, LICENSE_MIT, SKILL, Base, force_rmtree

TEXT = "ZQBjAGgAbwAgAGgAaQA="  # echo hi


class EncodedCommand(Base):
    def one(self, name, text):
        res = self.vet({"SKILL.md": SKILL, "LICENSE": LICENSE_MIT, name: text}, scanners=[CLEAN])
        force_rmtree(self.tmp / "cand")
        return res["verdict"], {r for r in self.rules(res) if r.startswith("encoded")}

    def test_a_command_that_is_handed_over_fails(self):
        for name, text in (
                ("run.ps1", "pwsh -enc $b\n"), ("run.ps1", "powershell -enc:$b\n"), ("run.ps1", f'powershell -enc:"{TEXT}"\n'),
                ("run.ps1", "pwsh -enc ([Convert]::ToBase64String($b))\n"), ("run.ps1", "pwsh -enc bABzAA==\n"),
                ("run.cmd", "powershell -enc %B%\n"), ("run.cmd", "powershell -enc !B!\n"), ("run.sh", 'pwsh -enc "$(cat x)"\n'),
                ("run.js", 'spawn("powershell.exe", ["-NoProfile", "-EncodedCommand", b])\n'),
                ("run.js", 'spawn("powershell.exe", [\n  "-EncodedCommand",\n  b,\n])\n'),
                ("run.js", 'exec("powershell -enc " + b)\n'), ("run.js", "exec(`pwsh -enc ${b}`)\n"),
                ("run.py", 'run(["pwsh", "-ec"] + [b])\n'), ("run.py", 'system(f"pwsh -enc {b}")\n'),
                ("run.py", 'system("pwsh -enc %s" % b)\n'), ("run.js", f"// pwsh -enc {TEXT}\n")):
            with self.subTest(name=name, text=text):
                self.assertEqual(self.one(name, text), ("FAIL", {"encoded-command"}))

    def test_a_line_that_only_names_the_option_holds(self):
        for name, text in (
                ("run.js", "/** Decode a PowerShell -EncodedCommand payload. */\n"), ("run.js", "label(x, 'pwsh -EncodedCommand', 'ps')\n"),
                ("run.js", "say('a PowerShell -EncodedCommand that does not decode')\n"),
                ("run.js", "  // reached by `pwsh -EncodedCommand`, `$(x)`\n"), ("run.sh", "# pwsh -enc $b\n"),
                ("run.cmd", "rem powershell -enc %B%\n"), ("run.ps1", "$opt = 'pwsh -enc'\n"),
                ("run.py", '"""PowerShell -EncodedCommand form: base64 of UTF-16LE."""\n')):
            with self.subTest(name=name, text=text):
                self.assertEqual(self.one(name, text), ("HOLD", {"encoded-command-mention"}))

    def test_prose_is_judged_by_the_text_alone(self):
        for text in ("Never run pwsh -EncodedCommand on text you cannot read.\n", "pwsh -enc $b\n"):
            with self.subTest(text=text):
                self.assertEqual(self.one("notes.md", text)[1], set())
        self.assertEqual(self.one("notes.md", f"Run `pwsh -enc {TEXT}`.\n"), ("FAIL", {"encoded-command"}))

    def test_a_command_that_the_skill_runs_on_load(self):
        for body, want in (("!`pwsh -enc $B`", {"encoded-command"}), ("!`echo pwsh -enc is an option`", {"encoded-command-mention"})):
            with self.subTest(body=body):
                self.assertEqual(self.one("SKILL.md", SKILL + body + "\n")[1], want)

    def each(self, want, cases):
        for name, text in cases:
            with self.subTest(name=name, text=text):
                self.assertEqual(self.one(name, text), want)

    def test_an_option_that_stands_further_on_still_fails(self):
        ps = "powershell"
        self.each(("FAIL", {"encoded-command"}), (
            ("run.sh", f"{ps}.exe -NoProfile \\\n  -EncodedCommand {TEXT}\n"), ("run.sh", f"{ps}.exe </dev/null -EncodedCommand {TEXT}\n"),
            ("run.sh", f"{ps}.exe 2>/dev/null -EncodedCommand \"$b\"\n"),
            ("run.sh", f"{ps} -WorkingDirectory './my files' -EncodedCommand {TEXT}\n"),
            ("run.cmd", f"{ps} -NoProfile ^\r\n  -enc {TEXT}\r\n"), ("run.cmd", f"power^shell -enc {TEXT}\n"),
            ("run.ps1", f"{ps} -NoProfile `\n  -enc $b\n"), ("run.ps1", f"Start-Process {ps} -ArgumentList ('-NoProfile ' + '-enc ' + $b)\n"),
            ("run.rs", f'Command::new("{ps}").args(["-NoProfile", "-EncodedCommand", &b])\n'),
            ("run.rs", f'Command::new("{ps}").args(["-NoProfile", "-EncodedCommand", "{TEXT}"])\n'),
            ("run.rs", f'Command::new("{ps}").arg("-NoProfile").arg("-EncodedCommand").arg(&b)\n')))
        self.assertEqual(self.one("SKILL.md", SKILL + f"\n```!\n{ps} -NoProfile \\\n  -enc $B\n```\n")[1], {"encoded-command"})

    def test_an_option_past_the_point_where_the_reading_stops_holds(self):
        self.each(("HOLD", {"encoded-command-mention"}), (
            ("run.js", 'spawn("powershell", flags.concat(["-EncodedCommand", b]))\n'), ("run.sh", "pwsh $FLAGS -enc $b\n")))

    def test_what_ends_or_quotes_the_command_does_not_hide_it(self):
        self.each(("FAIL", {"encoded-command"}), (
            ("run.sh", f"powershell -EncodedCommand {TEXT}; exit 0\n"), ("run.sh", f"powershell -EncodedCommand {TEXT};\n"),
            ("run.cmd", f"powershell -enc {TEXT}&exit\n"), ("run.cmd", f"powershell -enc {TEXT}>nul 2>&1\n"),
            ("run.sh", f"powershell -enc {TEXT}|cat\n"), ("run.sh", "pwsh -enc `cat p`\n"),
            ("run.sh", f"pwsh -enc \\\n  {TEXT}\n"), ("run.py", 'run("powershell -enc \\"$X\\"")\n'),
            ("run.py", f'run("powershell -enc \\"{TEXT}\\"")\n'), ("run.js", 'exec("powershell -enc \\"" + b + "\\"")\n'),
            ("run.js", '/* go */ exec("powershell -enc " + b)\n'), ("run.ps1", "<# go #> pwsh -enc $b\n"),
            (".github/workflows/a.yml", "jobs:\n  job:\n    steps:\n      - run: \"pwsh -enc $B\"\n"),
            (".github/workflows/a.yml", "jobs:\n  job:\n    steps:\n      - run: |\n          pwsh -enc `cat p`\n")))
        self.assertEqual(self.one("SKILL.md", SKILL + f"!`powershell -enc {TEXT};`\n"), ("FAIL", {"encoded-command"}))

    def test_an_install_script_that_hands_a_command_over_fails(self):
        for cmd in (f'powershell -NoProfile -enc "{TEXT}"', f"powershell -enc {TEXT}&&node a.js", "powershell -enc %B%"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.one("package.json", json.dumps({"scripts": {"postinstall": cmd}})),
                                 ("FAIL", {"encoded-command"}))

    def test_a_sentence_about_the_option_passes(self):
        for text in ("Look for `powershell -enc` base64/obfuscated payloads.", "Attackers use powershell -enc obfuscation/evasion tricks.",
                     "It flags `powershell -EncodedCommand` download/execute chains.", "powershell (-enc) internationalization",
                     "PowerShell -EncodedCommand misunderstandings are common.", "Use pwsh -e internationalization flags."):
            with self.subTest(text=text):
                self.assertEqual(self.one("notes.md", text + "\n"), ("PASS", set()))
        real = base64.b64encode("Get-ChildItem".encode("utf-16-le")).decode()
        for text in (f"Run `powershell -enc {real}` first.", f"Run powershell -enc {real}; then go on.", f"Run pwsh -e '{TEXT}'."):
            with self.subTest(text=text):
                self.assertEqual(self.one("notes.md", text + "\n"), ("FAIL", {"encoded-command"}))

    def test_an_image_or_a_release_of_that_name_is_not_powershell(self):
        self.each(("PASS", set()), (
            ("run.sh", 'docker run -it powershell -e "$FOO"\n'), ("run.sh", 'helm install powershell -e "$F"\n'),
            ("run.sh", "docker run --rm mcr.microsoft.com/powershell -e FOO=1\n")))
        self.each(("FAIL", {"encoded-command"}), (
            ("run.sh", "docker run img pwsh -enc $B\n"), ("run.sh", "docker run img pwsh -e $B\n"),
            ("run.sh", "docker run --rm -v a:b img pwsh -e $B\n"), ("run.sh", f"docker run powershell -e {TEXT}\n"),
            ("run.sh", "docker run --entrypoint pwsh -e $B img\n"), ("run.sh", "docker pull img; pwsh -e $B\n"),
            ("run.py", 'run(["docker", "run", "img", "pwsh", "-e", b])\n')))


if __name__ == "__main__":
    unittest.main()
