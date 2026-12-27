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
import sys
import tempfile
import time
import unittest
from pathlib import Path

from _scratch import force_rmtree
from test_hooks_shapes import G, U, bash, run_hook, run_hook_process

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



URL = "rtmp://live.example.invalid/app/made-up-key"
WHIP = "https://live.example.invalid/whip"
READS_IT = "ffmpeg -re -i a.mp4 -c copy -f flv "


class SentToAnAddress(GoliveBase):
    """Observation 0392: ffmpeg or GStreamer sending to a stream address is a go-live without OBS. Reading
    from one, or only naming one, is not."""

    def test_an_output_address_is_refused(self):
        self.expect(2, [READS_IT + URL,
                        READS_IT + f'"{URL}"',
                        "ffmpeg -i a.mp4 -f flv rtmps://live.example.invalid:443/app/x",
                        "ffmpeg -i a.mp4 -f mpegts 'srt://live.example.invalid:9000?mode=caller'",
                        f"ffmpeg -i a.mp4 -c:v h264 -f whip {WHIP}",
                        f'ffmpeg -i a.mp4 -map 0 -f tee "keep.mp4|[f=flv]{URL}"',
                        f"ffmpeg -i {URL} -c copy -f flv rtmp://other.example.invalid/app/x",
                        "gst-launch-1.0 filesrc location=a.flv ! flvdemux ! rtmpsink location=" + URL,
                        "gst-launch-1.0 -e videotestsrc ! x264enc ! mpegtsmux ! srtsink uri=srt://h.invalid:9000"])

    def test_it_is_refused_in_each_shell_form(self):
        self.put("go.sh", READS_IT + URL + "\n")
        self.expect(2, ["cd tools && nohup /usr/bin/" + READS_IT + URL + " > log.txt 2>&1 &",
                        "ffmpeg -re -i a.mp4 \\\n  -c copy -f flv \\\n  " + URL,
                        f"bash -c '{READS_IT}{URL}'",
                        "sh go.sh",
                        f"cat > new.sh <<'EOF'\n{READS_IT}{URL}\nEOF\nsh new.sh",
                        f"sh <<'EOF'\n{READS_IT}{URL}\nEOF",
                        f"U={URL}; {READS_IT}\"$U\"",
                        f"FF=/opt/ffmpeg; $FF -re -i a.mp4 -f flv {URL}",
                        f"for u in {URL} srt://h.invalid:1; do {READS_IT}$u; done",
                        READS_IT + "'rt'mp://live.example.invalid/app/x"])

    def test_it_is_refused_in_powershell(self):
        self.expect(2, [f"& 'tools/ffmpeg.exe' -re -i a.mp4 -c copy -f flv {URL}",
                        f"$u = '{URL}'; {READS_IT}$u",
                        f"$ff = 'tools/ffmpeg.exe'; & $ff -re -i a.mp4 -f flv {URL}",
                        f"$a = @('-re', '-i', 'a.mp4', '-f', 'flv', '{URL}'); ffmpeg @a",
                        f"Start-Process ffmpeg -ArgumentList '-re -i a.mp4 -f flv {URL}'",
                        f"Start-Process -FilePath ffmpeg.exe -ArgumentList '-i','a.mp4','-f','flv','{URL}'",
                        "ffmpeg -re -i a.mp4 `\n  -f flv `\n  " + URL], tool="PowerShell")

    def test_reading_from_an_address_passes(self):
        self.expect(0, [f"ffmpeg -i {URL} -c copy -t 10 out.mp4",
                        f"ffmpeg -rtmp_live live -rtmp_tcurl rtmp://h.invalid/app -i '{URL}' out.mkv",
                        f"U={URL}; ffmpeg -i \"$U\" -c copy out.mp4",
                        f"for u in {URL} srt://h.invalid:1; do ffmpeg -i $u -t 5 out.mp4; done",
                        f"ffprobe -v error -show_streams {URL}",
                        f"gst-launch-1.0 rtmpsrc location={URL} ! flvdemux ! filesink location=a.h264"])
        self.expect(0, [f"$a = '-i', '{URL}', 'out.mp4'; ffmpeg @a",
                        f"Start-Process ffmpeg -ArgumentList '-i {URL} -t 5 out.mp4'"], tool="PowerShell")

    def test_a_line_that_only_names_one_passes(self):
        self.expect(0, [f"grep -rn 'ffmpeg .*{URL}' docs",
                        f"grep -n ffmpeg notes.md {URL}",
                        f"echo '{READS_IT}{URL}'",
                        f"git commit -m 'docs: why {READS_IT}{URL} is refused'",
                        f"git commit -F - <<'EOF'\ndocs: a page\n\n{READS_IT}{URL}\nEOF",
                        f"cat > page.md <<'EOF'\n{READS_IT}{URL}\nEOF",
                        f"ls  # {READS_IT}{URL}",
                        f"ffmpeg -i a.mp4 -metadata comment='from {URL}' -c copy b.mp4",
                        f"ffmpeg -i a.mp4 -metadata comment={URL} -c copy b.mp4"])

    def test_plain_ffmpeg_work_passes(self):
        self.expect(0, ["ffmpeg -y -i a.mp4 -c copy -f flv out.flv",
                        "ffmpeg -i https://example.invalid/a.mp4 -vn a.wav",
                        "ffmpeg -hide_banner -h muxer=whip",
                        "ffmpeg -protocols | grep -E 'rtmp|srt'",
                        "gst-inspect-1.0 rtmpsink"])

    def test_the_refusal_names_the_rule_and_not_the_key(self):
        got, out, err = run_hook(self.HOOK, bash(READS_IT + URL, self.work), self.env)
        self.assertEqual(got, 2, err or out)
        self.assertIn("golive_block.send-address", err)
        self.assertNotIn("made-up-key", err)
        log = "".join(p.read_text() for p in Path(self.work, ".state").rglob("*") if p.is_file())
        self.assertNotIn("made-up-key", log)


class QuotedFilterRun(GoliveBase):
    """Observation 0392: a quoted file filter picks the scripts a foreach runs, so its words are live."""

    def test_a_foreach_that_runs_what_the_filter_finds_is_refused(self):
        self.expect(2, ["foreach ($f in Get-ChildItem *stream*) { & $f }",
                        "foreach ($f in Get-ChildItem '*stream*') { & $f }",
                        'foreach ($f in Get-ChildItem "*stream*.ps1") { & $f }',
                        "foreach ($f in (gci -Path tools -Filter '*stream*')) { . $f.FullName }",
                        "foreach ($f in @(Get-ChildItem '*stream*' -Recurse)) {\n  Write-Output $f\n"
                        "  & \"$($f.FullName)\"\n}",
                        "$found = Get-ChildItem '*stream*'; foreach ($f in $found) { & $f.FullName }"],
                    tool="PowerShell")

    def test_a_foreach_that_only_reads_or_hands_on_passes(self):
        self.expect(0, ["foreach ($f in Get-ChildItem '*stream*') { Get-Content $f }",
                        "foreach ($f in gci -Filter '*stream*') { & $probe $f.FullName }",
                        "foreach ($f in Get-ChildItem '*stream*') { $f.Name }; & $tool --version",
                        "foreach ($f in Get-ChildItem '*.ps1') { & $f }",
                        "foreach ($p in 'streamlit', 'ruff') { & $p --version }",
                        "Select-String 'stream' notes.md; foreach ($f in gci '*.ps1') { & $f }"], tool="PowerShell")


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


class ProfileFolderReaders(GoliveBase):
    """A6b-09 and V1b-01: a search of an OBS profile folder, or of a folder above it, prints the stream key
    just as reading the file does. All paths are made up: the home folder here is a temp folder."""

    def setUp(self):
        GoliveBase.setUp(self)
        outside = tempfile.mkdtemp(prefix="gw-golive-home-")  # not in self.work: a search of the cwd is no search of it
        self.addCleanup(force_rmtree, outside)
        self.home = os.path.join(outside, "home")
        self.roaming = os.path.join(self.home, "AppData", "Roaming")
        self.obs = os.path.join(self.roaming, "obs" + "-studio").replace("\\", "/")
        self.prof = self.obs + "/basic/profiles/A"
        os.makedirs(self.prof)
        os.makedirs(os.path.join(self.home, "docs"))
        os.makedirs(os.path.join(self.work, "src", "obs" + "-studio", "plugins"))  # the program's source code
        self.env = {**self.env, "HOME": self.home, "USERPROFILE": self.home, "APPDATA": self.roaming}

    def grep(self, code: int, **ti) -> None:
        cwd = ti.pop("cwd", self.work)
        got, out, err = run_hook(self.HOOK, {"tool_name": "Grep", "cwd": cwd, "tool_input": ti}, self.env)
        self.assertEqual(got, code, f"Grep {ti} in {cwd}: {err or out}")
        if code:
            self.assertIn("rule golive_block.service-json", " ".join((err or out).split()))

    def test_grep_tool_on_or_above_the_folder(self):
        text = {"pattern": "key", "output_mode": "content"}
        for path in (self.prof, self.obs + "/basic/profiles", self.obs + "/basic", self.obs, self.roaming, self.home):
            self.grep(2, path=path, **text)
            self.grep(2, cwd=path, **text)
        self.grep(2, path=self.prof + "/service" + ".json", pattern="key")
        self.grep(2, path=self.home, glob="**/obs" + "-studio/**/service" + ".json", pattern="key")
        self.grep(2, path=self.home, glob="*.json", **text)
        self.grep(2, path="~", **text)

    def test_grep_tool_elsewhere_passes(self):
        text = {"pattern": "key", "output_mode": "content"}
        self.grep(0, **text)
        self.grep(0, path=self.obs, pattern="key")  # file names only
        for path in (self.home + "/docs", self.obs + "/logs", self.prof + "/basic.ini", self.work + "/src/obs-studio"):
            self.grep(0, path=path, **text)
        self.grep(0, path=self.home, glob="*.md", **text)
        self.grep(0, path=self.home, type="py", **text)

    def test_grep_recursive(self):
        self.expect(2, [f"grep -r key {self.prof}", f"grep -rn key {self.obs}", f"grep -R -e key '{self.obs}/basic'",
                        f"egrep --recursive key {self.obs}/*", f"grep -r key {self.home}", "grep -ri key ~",
                        "grep -r key ~/.config/obs" + "-studio", f"cd {self.obs} && grep -r key .",
                        f"cd {self.obs} && grep -r key", f"git grep --no-index key {self.obs}",
                        f"timeout 5 grep -r key {self.prof} | head -3"])

    def test_rg(self):
        self.expect(2, [f"rg key {self.prof}", f"rg -A 3 key {self.obs}", f"rg -g '*.json' key {self.home}",
                        f"cd {self.prof} && rg key", f"rg --files {self.obs} | xargs cat"])
        self.expect(2, ["rg key $env:APPDATA", "rg key $env:APPDATA\\obs" + "-studio"], tool="PowerShell")

    def test_findstr(self):
        win = self.obs.replace("/", "\\")
        self.expect(2, [f"findstr /s key '{win}\\*'", f"findstr /si /c:key '{win}\\basic\\*.json'",
                        f"cd '{win}'; findstr /s key *.json", f"findstr /s /d:{win} key *.json"], tool="PowerShell")

    def test_select_string(self):
        self.expect(2, [f"Select-String key {self.prof}/*", f"sls -Path {self.obs}/basic/profiles/A/* -Pattern key",
                        f"Get-ChildItem -Recurse {self.obs} | Select-String key",
                        "gci ~ -Recurse -File | sls key"], tool="PowerShell")

    def test_listing_piped_to_a_reader(self):
        self.expect(2, [f"Get-ChildItem {self.prof} | Get-Content", f"gci -r {self.obs} | gc",
                        f"gci -Recurse {self.home} | Where-Object Name -like '*.json' | Get-Content",
                        f"ls {self.prof} | % {{ Get-Content $_ }}"], tool="PowerShell")
        self.expect(2, [f"find {self.obs} -type f | xargs cat", f"find {self.home} -name '*.json' -exec cat {{}} +"])

    def test_lines_that_read_no_key_pass(self):
        self.expect(0, [f"grep -rn 'obs-studio' {self.home}/docs", "grep -rn obs-studio .", "rg -A 3 obs-studio tools",
                        "rg obs-studio", f"rg key {self.obs}/logs", f"grep -r key {self.work}/src/obs-studio",
                        f"grep key {self.prof}/basic.ini", f"grep -r --include='*.md' key {self.home}",
                        f"rg -g '*.py' key {self.home}", f"ls -R {self.obs} | grep ini", f"rg --files {self.obs}",
                        f"find {self.obs} -type f | xargs wc -c", f"find {self.home} -name '*.md' -exec cat {{}} +",
                        f"ls {self.home}", f"rg key {self.home}/docs > {self.home}/out.txt"])
        self.expect(0, [f"Get-ChildItem -Recurse {self.obs}", f"gci {self.obs} | Select-Object Name",
                        f"Select-String obs-studio {self.home}/docs/*.md", "gci -Recurse . | Select-String key",
                        "Get-ChildItem ~ -Filter *.md -Recurse | Get-Content"], tool="PowerShell")

    # REV32: every line is asked for a refusal beside the everyday line nearest to it. @O is OBS's own
    # folder, @R the roaming folder, @H the home folder; the session stands in home where `home` says so.

    def ask(self, code: int, lines: list[str], tool: str = "Bash", home: bool = False) -> None:
        for line in lines:
            line = line.replace("@O", self.obs).replace("@R", self.roaming.replace("\\", "/"))
            line = line.replace("@H", self.home.replace("\\", "/")).replace("@S", "obs" + "-studio")
            with self.subTest(line=line):
                event = bash(line, self.home if home else self.work, tool=tool)
                got, out, err = run_hook(self.HOOK, event, self.env)
                self.assertEqual(got, code, f"{tool}: {line!r}: {err or out}")

    def test_powershell_path_is_no_pattern(self):  # REV32-01, beside REV32-10
        self.ask(2, ["Get-ChildItem -Path @O -Recurse | Select-String key",
                     'Get-ChildItem -Path "$env:APPDATA\\@S" -Recurse -File | Select-String -Pattern "key"',
                     "Get-ChildItem -Path $env:APPDATA -Recurse -Filter *.json | Select-String key",
                     "Get-ChildItem -Path @O -Recurse -File | Get-Content", "gci -Path @O -r | sls key",
                     "Select-String -Path @O/basic/*/*/* -Pattern key", "gci -Path:$env:APPDATA -r | sls key"],
                 tool="PowerShell")
        self.ask(0, ["Get-ChildItem -Path docs -Recurse | Select-String foo",
                     "Get-ChildItem -Path docs -Recurse -File | Get-Content",
                     "Get-ChildItem -Path /work -Recurse -Filter *.json | sls foo",
                     "sls -Path docs/* -Pattern foo"], tool="PowerShell", home=True)

    def test_grep_tool_globs_and_types(self):  # REV32-02, beside REV32-15
        text = {"pattern": "key", "output_mode": "content"}
        for path in (self.obs, self.prof, self.roaming, self.home):
            for glob in ("*.md *.json", "*.md,*.json", "*.json, *.ini", "*.json !*.md", "[^x]ervice" + ".json",
                         "*.{md,json}", "service.*", "**"):
                with self.subTest(path=path, glob=glob):
                    self.grep(2, path=path, glob=glob, **text)
            self.grep(2, path=path, type="all", **text)
            self.grep(2, path=path, type="json", **text)
            self.grep(0, path=path, type="py", **text)
        for glob in ("docs/**", "*.{ts,tsx}", "*.md *.txt", "*.md, *.txt"):
            with self.subTest(glob=glob):
                self.grep(0, path=self.home, glob=glob, **text)

    def test_options_with_a_value(self):  # REV32-03, beside REV32-10 and -11
        self.ask(2, ["grep -r -E key @O", 'grep -rn -E "key|token" ~/AppData/Roaming/@S',
                     "grep -r --color key @O", "grep -r -T key @O", "grep -r -ekey @O", "grep -rekey @O", "rg -ekey @O",
                     'rg "" @O', 'grep -r "" @O', "rg --max-columns 200 key @O", "rg -nM 200 key @O",
                     "rg --replace X key @O"])
        self.ask(0, ["grep -rn -E foo docs", "grep -r --color foo docs", "grep -rekey docs"], home=True)
        self.ask(0, ["rg --max-columns 200 @S docs", "rg -nM 200 @S docs", "rg --replace X @S docs",
                     "rg --max-filesize 1M @S", "rg --sortr path @S docs", "rg key docs/@S",
                     "grep -rn key vendor/@S/basic", "rg -A 3 @S tools", "git grep -n @S"])
        work = self.work.replace("\\", "/")  # a full path is the project's below its folder only, not beside it
        self.ask(0, [f"rg key {work}/docs/@S"])
        self.ask(2, [f"rg key {work}2/docs/@S", "rg key /gw-nowhere/docs/@S", "rg key ../gw-nowhere/docs/@S"])
        self.ask(0, ["sls -Path docs/* @S", "sls @S docs/*.md"], tool="PowerShell")

    def test_powershell_blocks_and_variables(self):  # REV32-04
        self.ask(2, ["$r = rg key @O; $r", "$r = Get-ChildItem -Recurse @O | Select-String key; $r",
                     "$f = gci -r @O; $f | gc", "try { rg key @O } catch {}", "if ($true) { rg key @O }",
                     "1..1 | % { rg key @O }", "& { rg key @O }", "foreach ($p in '@O') { rg key $p }"],
                 tool="PowerShell")
        self.ask(0, ["$r = rg key docs; $r", "$f = gci -r docs; $f | gc", "try { rg key docs } catch {}",
                     "$n = (gci -r @O).Count; $n", "if (Test-Path @O) { 'here' }"], tool="PowerShell")

    def test_a_listing_that_is_read_on(self):  # REV32-05
        self.ask(2, ['find @O -type f | while read -r f; do cat "$f"; done',
                     "for f in $(find @O -type f); do cat $f; done", "cat $(find @O -type f)",
                     "grep key $(find @O -type f)", "cat $(rg --files @O)", "fd . @O -x cat",
                     "find @O -type f |& xargs cat", "find @O -type f -exec base64 {} +",
                     "find @O -type f | xargs cut -c1-", "find @O -type f | xargs perl -pe 1",
                     "cat `find @O -type f`", "while read -r f; do cat $f; done < <(find @O -type f)"])
        self.ask(2, ["gc (gci -r -File @O)", "(gci -r @O).FullName | Get-Content", "foreach ($f in gci -r @O) { gc $f }",
                     "gci -r @O | % { $_.FullName; gc $_.FullName }", "gci -r @O | Format-Hex"], tool="PowerShell")
        self.ask(0, ["find @O -type f | while read -r f; do echo \"$f\"; done", "find @O -type f | sort | head -3",
                     "find @O -type f | xargs wc -c", "for f in $(find docs -type f); do cat $f; done",
                     "cat $(rg --files docs)", "find @O -type f -printf '%s %p\\n'"])
        self.ask(0, ["(gci -r @O).FullName", "gci -r @O | % { $_.FullName }", "gci -r @O | select Name, Length",
                     "gci -r @O | ? Length -gt 1000 | sort Length"], tool="PowerShell")

    def test_a_line_that_steps_into_the_folder(self):  # REV32-06, beside REV32-09
        self.ask(2, ["(cd @O && rg key)", "cd -- @O && rg key", "cd @O 2>/dev/null; rg key",
                     'cd "$APPDATA" && grep -rn key .', "D=@O; grep -r key $D", "pushd @O && rg key",
                     "cd ~ && cd AppData/Roaming && rg key"])
        self.ask(2, ["Set-Location -LiteralPath @O; rg key", "Push-Location @O; rg key",
                     "Set-Location $env:APPDATA; Get-ChildItem -Recurse | Select-String key",
                     '$d = "$env:APPDATA\\@S"; rg key $d', "rg key ${env:APPDATA}", "rg key $($env:APPDATA)"],
                 tool="PowerShell")
        self.ask(0, ["(cd @O && ls)", "cd @O && ls -la logs", "D=docs; grep -r key $D", "cd @O && cd ~/docs && rg key",
                     "(cd @O); rg key"])
        self.ask(0, ["docker ps | rg web", "git log --oneline | rg foo", "ps aux | rg node", "cat docs/a.txt | rg foo",
                     "rg foo < docs/a.txt", "rg --version", "rg --help", "rg --type-list"], home=True)
        self.ask(2, ["rg foo", "rg foo .", "echo x | rg foo .", "cat docs/a.txt; rg foo"], home=True)
        self.ask(0, ["docker ps | rg web"], tool="PowerShell", home=True)

    def test_wildcards_level_by_level(self):  # REV32-07
        self.ask(2, ["cat @O/basic/*/*/*.json", "grep key @O/basic/*/*/*", "sed -n p @O/basic/*/*/*.json",
                     "rg key @R/@S/{basic,logs}", "grep -r key ~/AppData/{Roaming,Local}", "cat @O/*/*/*/s*",
                     "cat @R/*/basic/*/*/*"])
        self.ask(2, ["gc @O\\basic\\*\\*\\*.json", "Get-Item @O/basic/*/*/* | gc"], tool="PowerShell")
        self.ask(0, ["ls @O/basic/*/*", "cat @O/global.ini", "tail -50 '@O/logs/2026-12-24 10-00-00.txt'",
                     "grep -r key ~/{docs,Music}", "cat @O/basic/scenes/Main.json", "grep -c x @O/logs/a.txt",
                     "cp docs/a.json @O/basic/scenes/"])

    def test_a_listing_of_home_that_does_not_go_down(self):  # REV32-12
        self.ask(0, ["Get-ChildItem ~ -Force | Select-String foo", "gci ~ -Directory | sls Projects",
                     "gci -ErrorAction SilentlyContinue ~ | sls foo", "dir ~ -Attributes Hidden | sls x"],
                 tool="PowerShell")
        self.ask(2, ["Get-ChildItem ~ -Force -Recurse | Select-String foo", "gci ~ -File -r | sls Projects",
                     "gci -ErrorAction SilentlyContinue ~ -Recurse | sls foo", "dir ~ -s | sls x"], tool="PowerShell")

    def test_a_search_of_home_that_cannot_print_the_key(self):  # REV32-15
        self.ask(0, ["grep -rl foo ~", "rg -l foo ~", "rg -c foo ~", "rg -tpy foo ~", "rg -g'*.py' foo ~",
                     "grep -r foo ~ --exclude-dir=AppData", "rg foo ~ -g '!AppData'",
                     "find ~ -maxdepth 1 -type f -exec cat {} +", "grep -rn --include='*.{ts,tsx}' foo ~",
                     "rg --max-depth 1 foo ~"])
        self.ask(2, ["grep -r foo ~", "rg foo ~", "rg -tjson foo ~", "rg -g'*.js*' foo ~",
                     "grep -r foo ~ --exclude-dir=Local", "rg foo ~ -g '!Local'", "rg --max-depth 9 foo ~",
                     "find ~ -maxdepth 9 -type f -exec cat {} +", "grep -rn --include='*.{ts,json}' foo ~",
                     "rg -l foo ~ | xargs cat"])

    def test_other_ways_to_name_or_take_the_folder(self):  # REV32-04 to -07: the reader or the path in another form
        self.ask(2, ['cmd /c "for /r @O %f in (*.json) do type %f"', "gci -r @O | % FullName | % { type $_ }",
                     "$p = Join-Path $env:APPDATA '@S'; gci $p -r | gc", "Copy-Item @O -Recurse docs", "robocopy @O docs /e",
                     'gci "@H/../$who/AppData" -r | gc'], tool="PowerShell")
        self.ask(2, ["cp -r @O docs/", "tar cf - @O | cat", "diff -r @O docs", "X=@O; Y=$X/basic; grep -r key $Y",
                     "grep -r key @H/../$WHO/AppData/Roaming", "cat ~/AppData/Roaming/*/basic/profiles/*/*.json"])
        self.ask(0, ["cat ~/AppData/Roaming/$APP/config.json", "rg foo $DIR/docs", "rg foo ~/docs/@S", "cp -r docs @O/basic/",
                     "tar cf - docs | cat", "diff -r docs src"])
        self.ask(0, ['cmd /c "for /r docs %f in (*.json) do type %f"', "gci -r docs | % FullName | % { type $_ }",
                     "Copy-Item docs/s.json @O/basic/scenes/"], tool="PowerShell")
        # A target such as /tmp is a folder, not a switch, and a copy function takes two paths, it joins none.
        self.ask(2, ["cp -r @O /tmp", "rsync -a @O /backup", "mv @O /old", "ln -s @O /link", "ln -s @O",
                     "python -c \"import shutil; shutil.copytree('@O', 'x')\"",
                     "node -e \"require('fs').cpSync('@O', 'x', {recursive: true})\""])
        self.ask(0, ["cp @O/logs/a.txt /tmp", "cp -r /tmp/made-up @O/basic/profiles/", "cp -r docs /tmp",
                     "python -c \"import os; print(open(os.path.join('@O', 'logs', 'a.txt')).read())\""])
        for path in ("$APPDATA/obs" + "-studio", "${APPDATA}/obs" + "-studio", "%APPDATA%/obs" + "-studio"):
            with self.subTest(path=path):
                self.grep(2, path=path, pattern="key", output_mode="content")
                self.grep(0, path=path, pattern="key", output_mode="count")

    def test_the_refusal_says_what_passes(self):  # REV32-08
        got, out, err = run_hook(self.HOOK, bash(f"rg key {self.obs}", self.work), self.env)
        text = " ".join((err or out).split())
        self.assertEqual(got, 2)
        for part in ("rule golive_block.service-json", "OBS's own folder", "What passes", "named in full"):
            self.assertIn(part, text)


class ClientOptions(GoliveBase):
    """An option before the verb, with a value of its own or without, does not hide the verb (found 2026-12-24)."""

    CLIENTS = ("obs" + "-cmd", "obs" + "-cli")
    ADDRESS = "obsws" + "://localhost:4455/made-up"

    def test_an_option_before_the_verb_hides_nothing(self):
        live = "stream" + "ing start"
        for client in self.CLIENTS:
            self.expect(2, [f"{client} --websocket {self.ADDRESS} {live}", f"{client} -w {self.ADDRESS} {live}",
                            f"{client} -w '{self.ADDRESS}' {live}", f'{client} --websocket "{self.ADDRESS}" {live}',
                            f"{client} --websocket={self.ADDRESS} {live}", f"{client} --password 'made up' {live}",
                            f"{client} -v -w {self.ADDRESS} -q virtual-camera toggle",
                            f"{client} stream --host localhost " + "start", f"{client} -v stream -q --host 'a b' " + "stop"])
            self.expect(2, [f"{client}.exe -w {self.ADDRESS} {live}"], tool="PowerShell")

    def test_other_verbs_pass_with_options(self):
        for client in self.CLIENTS:
            self.expect(0, [f"{client} --host localhost recording start", f"{client} -v scene current",
                            f"{client} --host localhost stream" + "ing status", f"{client} stream --host localhost status"])

    def test_a_long_line_of_options_is_read_fast(self):
        hooks = str(Path(__file__).resolve().parent / "hooks")
        sys.path.insert(0, hooks)
        try:
            import golive_block
        finally:
            sys.path.remove(hooks)
        for front in ("", "stream "):
            for word in ("-a ", "-a b ", "-a 'b' ", '-a "b" ', "-a stream "):
                line = self.CLIENTS[0] + " " + front + word * 4000 + "scene current"
                start = time.process_time()
                golive_block.CLI.search(line)
                self.assertLess(time.process_time() - start, 2.0, (front, word))


class OddLines(GoliveBase):
    """The reader behind the folder rule stays small and fast on a line that nobody writes by hand."""

    def setUp(self):
        GoliveBase.setUp(self)
        hooks = str(Path(__file__).resolve().parent / "hooks")
        sys.path.insert(0, hooks)
        self.addCleanup(sys.path.remove, hooks)
        import golive_block
        self.hook = golive_block

    def test_a_value_that_doubles_stays_small(self):
        for ps, line in ((False, "a=xxxxxxxx; " + "a=$a$a; " * 20), (True, "$a='xxxxxxxx'; " + '$a="$a$a"; ' * 20),
                         (True, "$a='xxxxxxxx'; " + "$a=($a -replace 'n','n') + $a; " * 20),
                         (True, "$a='xxxxxxxx'; " + "$a=('{0}{0}' -f $a); " * 20),
                         (True, "$a='xxxxxx'; " + "$a=$a.Replace('x',$a); " * 3)):
            walk = self.hook.Walk("", ps)
            walk.run(line + "ls $a")
            self.assertLess(max(map(len, walk.vars["a"].vals)), 1_000_000, line[:60])

    def test_a_long_list_of_words_in_a_variable_is_still_read(self):
        folder = "/".join(self.hook.roots()[0][0][:-1])
        walk = self.hook.Walk("", False)
        with self.assertRaises(self.hook.Found):
            walk.run("a='" + "docs/a.txt " * 2000 + folder + "/service.json'; cat $a")

    def test_a_path_of_many_double_stars_is_read_fast(self):
        target = self.hook.roots()[0][0]
        for parts, left in ((["**"] * 15 + ["x.y.json"], [self.hook.KEY]), (["**"] * 15, []),
                            (["**", "**", "obs" + "-studio", "**", "**", "service.json"], []),
                            (["**", "obs" + "-studio", "**", "logs", "a.txt"], None),
                            (["**", "a"] * 12, [])):  # too many to follow: it counts as the way there
            start = time.process_time()
            self.assertEqual(self.hook.below(parts, target), left, parts)
            self.assertLess(time.process_time() - start, 1.0, parts)

    def test_past_the_time_budget_a_line_with_the_folder_is_refused(self):
        env = {**self.env, "GATEWARDEN_BUDGET": "0.000001"}
        for code, line in ((2, "ls ~/AppData/Roaming/obs" + "-studio/logs"), (0, "ls ~/docs")):
            got, out, err = run_hook_process(self.HOOK, bash(line, self.work), env)
            self.assertEqual(got, code, f"{line}: {err or out}")


if __name__ == "__main__":
    unittest.main()
