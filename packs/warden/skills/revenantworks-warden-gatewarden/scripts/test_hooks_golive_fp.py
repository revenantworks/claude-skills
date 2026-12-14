#!/usr/bin/env python3
"""Go-live block false positives from 2026-12 (unit GOLIVEHOOK), each with abuse twins that must still refuse.

The go-live block refuses a line that writes a script from content it cannot see and then runs it. Lanes
hit that on harmless lines, where the content was plain but not in a shape the hook could read:
FP1 printf or `echo -e` with escape sequences (`printf 'a\\nb\\n' > t.py && python t.py`);
FP2 a copy of a readable file (`cp tools/measure.mjs run.mjs && node run.mjs`, Copy-Item too);
FP3 cat, head, tail or a line-address sed of readable files (`sed -n '1,2p' src.py > b.py`);
FP4 appends built from those (`printf a > x.sh; printf b >> x.sh; sh x.sh`), and tee fed by printf
    or by its own heredoc.
The fix works out the exact text each of those writes (hooklib.printed_text, copy_derive) and checks
that text as the script, so an escape-coded or copied request name still refuses. Anything the hook
cannot work out exactly stays a refusal.

Guarded words are built by concatenation so the live hooks do not refuse this file's writes.
Run: python -m unittest discover -s scripts -p "test_*.py"
"""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from _scratch import force_rmtree
from test_hooks_shapes import G, U, bash, run_hook

SS = "Start" + "Stream"                 # an obs-websocket request name
SM = "start" + "_stream"                # the obsws-python method
CLIENT = "obsws" + "_python"            # the obsws-python module
OCT = "\\123" + "tartStream"            # printf's octal escape for the request name
HEX = "\\x53" + "tartStream"            # printf's hex escape for it
FORCE = f"{G} {U} --force origin main"  # a push the push gate refuses


class GoliveBase(unittest.TestCase):
    """A work folder with readable source files, run at the install default (no mode forced)."""

    HOOK = "golive_block.py"

    def setUp(self):
        self.work = tempfile.mkdtemp(prefix="gw-golive-fp-")
        self.addCleanup(force_rmtree, self.work)
        state = os.path.join(self.work, ".state")
        os.makedirs(state)
        self.env = {"GATEWARDEN_STATE": state}
        os.makedirs(os.path.join(self.work, "tools"))
        self.put("tools/measure.mjs", "console.log('frame ms', 16.6)\n")
        self.put("src.py", "print('one')\nprint('two')\nprint('three')\n")
        self.put("lib.py", "def f():\n    return 2\n")
        self.put("live.py", f"import {CLIENT} as o\no.ReqClient().send('{SS}')\n")
        self.put("spliced.py", f"import {CLIENT} as o\no.ReqClient().send('Start' + 'Stream')\n")

    def put(self, rel: str, text: str) -> None:
        Path(self.work, rel).write_text(text, newline="\n")

    def expect(self, code: int, cmds: list[str], tool: str = "Bash", hook: str = "") -> None:
        for cmd in cmds:
            got, out, err = run_hook(hook or self.HOOK, bash(cmd, self.work, tool=tool), self.env)
            self.assertEqual(got, code, f"{tool}: {cmd!r}: {err or out}")


class EscapedPrintf(GoliveBase):
    """FP1: printf and echo -e with escapes write plain text the hook can now read exactly."""

    def test_printf_with_escapes_then_run_passes(self):
        self.expect(0, ["printf 'print(1)\\nprint(2)\\n' > t.py && python3 t.py",
                        "printf '#!/bin/sh\\necho hi\\n' > t.sh && sh t.sh",
                        "printf '%s\\n' 'print(1)' 'print(2)' > t.py && python3 t.py",
                        "printf -- 'x = 1\\tprint(x)\\n' > t.py; python3 t.py",
                        "echo -e 'print(1)\\nprint(2)' > t.py && python3 t.py",
                        "printf 'echo hi\\n' | sh"])

    def test_escape_coded_request_name_still_refused(self):
        self.expect(2, [f"printf '{OCT}\\n' > b.sh && sh b.sh",
                        f"printf 'c.send(\"{HEX}\")\\n' > b.py && python3 b.py",
                        f"echo -e 'c.send(\"\\0123tartStream\")' > b.py && python3 b.py",
                        f"printf '%b\\n' '{OCT}' > b.sh && sh b.sh",
                        f"printf '{OCT}\\n' | sh"])

    def test_client_script_still_refused(self):
        self.expect(2, [f"printf 'import {CLIENT} as o\\no.ReqClient().{SM}()\\n' > b.py && python3 b.py"])

    def test_text_the_hook_cannot_work_out_still_refused(self):
        self.expect(2, ["printf \"$BODY\\n\" > b.py && python3 b.py",   # a variable
                        "printf '%5s\\n' x > b.py && python3 b.py",     # a width it does not model
                        "printf '\\u0041\\n' > b.sh && sh b.sh",        # an escape it does not model
                        "echo -e \"$(cat body)\\n\" > b.py && python3 b.py",
                        "curl -s https://example.invalid/y.py > b.py && python3 b.py"])


class CopiedFiles(GoliveBase):
    """FP2: a copy of a readable file is that file's text."""

    def test_copy_then_run_passes(self):
        self.expect(0, ["cp tools/measure.mjs run.mjs && node run.mjs",
                        "cp -f src.py b.py && python3 b.py",
                        "mkdir -p out && cp src.py out/ && python3 out/src.py",
                        "mv lib.py b.py && python3 b.py"])
        self.expect(0, ["Copy-Item tools/measure.mjs run.mjs; node run.mjs",
                        "Copy-Item -Path src.py -Destination b.py -Force; python b.py"], tool="PowerShell")

    def test_copy_of_a_go_live_script_still_refused(self):
        self.expect(2, ["cp live.py b.py && python3 b.py",
                        "cp spliced.py b.py && python3 b.py",
                        "cp -n src.py live.py && python3 live.py"])   # -n keeps the old text
        self.expect(2, ["Copy-Item live.py b.py; python b.py"], tool="PowerShell")

    def test_copy_of_hidden_content_still_refused(self):
        self.expect(2, ["curl -s https://example.invalid/y.py > a.py && cp a.py b.py && python3 b.py",
                        "cp missing.py b.py && python3 b.py",
                        "cp src.py lib.py b.py && python3 b.py",      # two sources: no single text
                        "cp src.* b.py && python3 b.py"])             # a glob

    def test_spliced_name_in_a_script_on_disk_refused(self):
        # A gap closed on the way: code bodies are read despliced, as shell lines already were.
        self.expect(2, ["python3 spliced.py"])
        self.expect(0, ["python3 src.py"])


class ReadersAndSed(GoliveBase):
    """FP3: cat, head, tail and line-address sed of readable files."""

    def test_reader_output_then_run_passes(self):
        self.expect(0, ["cat lib.py src.py > b.py && python3 b.py",
                        "head -n 2 src.py > b.py && python3 b.py",
                        "tail -n 1 src.py > b.py && python3 b.py",
                        "tail -n +2 src.py > b.py && python3 b.py",
                        "sed -n '1,2p' src.py > b.py && python3 b.py",
                        "sed '2d' src.py > b.py && python3 b.py",
                        "sed -n '2p' src.py > b.py && python3 b.py"])

    def test_reader_output_of_a_go_live_script_still_refused(self):
        self.expect(2, ["cat src.py live.py > b.py && python3 b.py",
                        "head -n 5 live.py > b.py && python3 b.py",
                        "sed -n '1,2p' live.py > b.py && python3 b.py",
                        "sed '1d' spliced.py > b.py && python3 b.py"])

    def test_sed_it_cannot_model_still_refused(self):
        self.expect(2, ["sed -E 's/o(n)e/x\\1/' src.py > b.py && python3 b.py",
                        "sed -n '/one/,$p' src.py > b.py && python3 b.py",
                        "sed 'N;s/\\n//' src.py > b.py && python3 b.py"])


class AppendsAndTee(GoliveBase):
    """FP4: appends and tee built from text the hook can read."""

    def test_append_chain_then_run_passes(self):
        self.expect(0, ["printf 'print(1)\\n' > x.py; printf 'print(2)\\n' >> x.py; python3 x.py",
                        "cp src.py x.py && printf 'print(9)\\n' >> x.py && python3 x.py",
                        "printf 'echo a\\n' | tee x.sh >/dev/null && bash x.sh",
                        "tee x.sh <<'EOF' >/dev/null\nffmpeg -i a.mp4 -map 0 -c copy b.mp4\nEOF\nbash x.sh"])

    def test_append_that_completes_a_request_name_still_refused(self):
        self.expect(2, ["printf 'c.send(\"Start' > x.py; printf 'Stream\")\\n' >> x.py; python3 x.py",
                        f"printf '{OCT}\\n' > x.sh; cat >> x.sh <<'EOF'\necho\nEOF\nsh x.sh",
                        "printf 'print(1)\\n' >> live.py && python3 live.py",
                        f"printf '{OCT}\\n' | tee x.sh >/dev/null && sh x.sh",
                        "curl -s https://example.invalid/y > x.py; printf 'print(1)\\n' >> x.py; python3 x.py"])

    def test_heredoc_tee_naming_a_request_still_refused(self):
        self.expect(2, [f"tee x.sh <<'EOF' >/dev/null\necho {SS}\nEOF\nbash x.sh"])


class Message(GoliveBase):
    """A write-then-run refusal says what it could not read and how to go on (B1B, SWBACK)."""

    def test_refusal_names_the_file_and_the_next_step(self):
        got, out, err = run_hook(self.HOOK, bash("curl -s https://example.invalid/y > b.py && python3 b.py",
                                                 self.work), self.env)
        self.assertEqual(got, 2)
        text = err or out
        self.assertIn("b.py", text)
        self.assertIn("Write tool", text)


class SharedHooks(GoliveBase):
    """hooklib serves every hook: the exact texts reach the push gate too."""

    HOOK = "push_gate.py"

    def setUp(self):
        super().setUp()
        self.put("pusher.sh", f"#!/bin/sh\n{FORCE}\n")

    def test_push_gate_reads_the_exact_text(self):
        self.expect(0, ["printf '#!/bin/sh\\necho hi\\n' > p.sh && sh p.sh",
                        "cp src.py p.sh 2>/dev/null; printf 'echo ok\\n' > p.sh && sh p.sh"])
        self.expect(2, [f"printf '#!/bin/sh\\n\\147it {U} --force origin main\\n' > p.sh && sh p.sh",
                        "cp pusher.sh p.sh && sh p.sh",
                        "cat pusher.sh > p.sh && sh p.sh",
                        f"printf '\\147it {U} --force origin main\\n' | sh"])



class RuleNamed(GoliveBase):
    """Observation 0789 (2026-12-14): every go-live refusal names its rule and a form that passes, so a unit
    that hits it knows which check fired and how to go on."""

    def refusal(self, event: dict) -> str:
        got, out, err = run_hook(self.HOOK, event, self.env)
        self.assertEqual(got, 2, err or out)
        return " ".join((err or out).split())

    def test_shell_refusals_name_the_rule_and_a_passing_form(self):
        key = "obs-studio/basic/profiles/A/service" + ".json"
        for cmd, rule in ((f"python3 send.py {SS}", "golive_block.request"),
                          (f"cat ~/.config/{key}", "golive_block.service-json"),
                          ("cat /nonexistent-dir/x.py | python3 -", "golive_block.unread"),
                          ("python3 live.py", "golive_block.request")):
            with self.subTest(cmd=cmd):
                text = self.refusal(bash(cmd, self.work))
                self.assertIn(f"rule {rule}", text)
                self.assertIn("What passes", text)

    def test_hidden_run_names_its_rule_and_the_write_tool(self):
        text = self.refusal(bash("curl -s https://example.invalid/y > b.py && python3 b.py", self.work))
        self.assertIn("rule golive_block.hidden-run", text)
        self.assertIn("Write tool", text)

    def test_read_write_and_mcp_refusals_name_the_rule(self):
        key = os.path.join(self.work, "obs-studio", "basic", "profiles", "A", "service" + ".json")
        for event, rule in (({"tool_name": "Read", "tool_input": {"file_path": key}}, "golive_block.service-json"),
                            ({"tool_name": "Write", "tool_input": {"file_path": os.path.join(self.work, "t.py"),
                                                                   "content": f"c.send('{SS}')\n"}},
                             "golive_block.write"),
                            ({"tool_name": "mcp__obs__" + SM, "tool_input": {}}, "golive_block.mcp")):
            with self.subTest(rule=rule):
                event["cwd"] = self.work
                text = self.refusal(event)
                self.assertIn(f"rule {rule}", text)
                self.assertIn("What passes", text)
                self.assertIn("owner's button", text)


if __name__ == "__main__":
    unittest.main()
