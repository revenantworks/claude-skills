#!/usr/bin/env python3
"""Tests for the 2026-12-17 permission review, lane D (unit W3). Stdlib only.

- golive_block: `stream` inside `upstream` or `downstream` is not a go-live word. A line the hook
  cannot read fully that only says `--set-upstream` or `@{upstream}` runs; the real go-live forms
  stay refused.
- hyperv_lock: `snapshot` and `checkpoint` count as Hyper-V words only at a word edge (a camel-case
  edge, `-VM...` and `...System...` included). A file name that holds one inside a longer word runs;
  the real VM destroy forms stay refused.
- compact_gate: the refusal names the file, as the tool gave it, with the home folder shown as `~`;
  the event log still keeps no path.
- hooklib: a file-tool event carries a keyed fingerprint of its normalised path, never the path.

Run: python -m unittest test_hooks_word_edges
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOOKS = HERE / "hooks"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HOOKS))
import compact_gate as cg  # noqa: E402
import hooklib as hl  # noqa: E402
from _scratch import force_rmtree  # noqa: E402

PY = sys.executable
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
NL = "\n"
# Real destroy and go-live words, built so this file holds none of them whole.
RM_SNAP, RM_VM, RS_CK = "Remove-" + "VMSnapshot", "Remove-" + "VM", "Restore-" + "VMCheckpoint"
START = "Start" + "Stream"


class HookRun(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="gw-edges-")

    def tearDown(self):
        force_rmtree(self.tmp)

    def run_hook(self, name: str, cmd: str, tool: str = "Bash") -> tuple[int, str]:
        env = {k: v for k, v in os.environ.items() if not k.startswith("GATEWARDEN_")}
        env.update({"GATEWARDEN_MODE": "guard", "GATEWARDEN_STATE": os.path.join(self.tmp, "state")})
        ev = {"session_id": "s1", "hook_event_name": "PreToolUse", "tool_name": tool,
              "tool_input": {"command": cmd}, "cwd": self.tmp}
        p = subprocess.run([PY, str(HOOKS / name)], input=json.dumps(ev), capture_output=True, text=True,
                           encoding="utf-8", env=env, timeout=120, creationflags=NO_WINDOW)
        return p.returncode, p.stderr

    def expect(self, code: int, name: str, cmds: list[str], tool: str = "Bash") -> None:
        for cmd in cmds:
            got, err = self.run_hook(name, cmd, tool)
            self.assertEqual(got, code, f"{name} {tool}: {cmd!r}: {err}")


class GoliveWordEdges(HookRun):
    """Observation in H1 (2026-12-17): 102 refusals, `stream` matched inside `upstream`."""

    # Each line holds a part the hook cannot read (eval of a variable, an unclosed $( ), so it is judged
    # on its words.
    # Fix round YA (final review F1): only the exact git spellings are exempt, written in lower case:
    # `--set-upstream`, `--set-upstream-to`, `@{upstream}`, `upstream/<branch>` and a remote named
    # `upstream` as a whole word. Every other `stream`, glued to `up` or `down` or not, is a hint.
    UPSTREAM = [
        'git push --set-upstream origin main; eval "$NEXT"',
        'git branch --set-upstream-to=origin/main; eval "$NEXT"',
        "git rev-parse --abbrev-ref @{upstream}; eval \"$NEXT\"",
        "git log HEAD@{u}..; eval \"$NEXT\"",
        'git fetch upstream && git merge upstream/main; eval "$NEXT"',
        'git remote add upstream https://example.invalid/r.git; eval "$NEXT"',
    ]
    STILL_REFUSED = [
        # YA flip: passed after W3; `downstream` is no git spelling.
        'git diff downstream/main "$(git branch --show-current"',
        'python warmupstream.py; eval "$NEXT"',
        'python setupstream.py --go; eval "$NEXT"',
        'node shutdownstream.js; eval "$NEXT"',
        'node downStreamer.js; eval "$NEXT"',
        'python run.py client.start_upstream; eval "$NEXT"',
        'node UPSTREAM.js; eval "$NEXT"',
        'node upstream.js; eval "$NEXT"',
        'python run.py --upstream; eval "$NEXT"',
        'python send.py --stream; eval "$NEXT"',
        'echo livestream; eval "$NEXT"',
        'node live.js start_stream; eval "$NEXT"',
        'obs64.exe --startstreaming; eval "$NEXT"',
        f'python send.py {START} "$(cat x"',
        'python send.py stream_key; eval "$NEXT"',
        'python send.py UPSTREAM-STREAM; eval "$NEXT"',
        'python send.py upstream streaming; eval "$NEXT"',
        'python send.py --hotkey F1; eval "$NEXT"',
    ]

    def test_upstream_on_a_line_the_hook_cannot_read_passes(self):
        self.expect(0, "golive_block.py", self.UPSTREAM)

    def test_go_live_words_on_such_a_line_stay_refused(self):
        self.expect(2, "golive_block.py", self.STILL_REFUSED)


class GoliveHarmlessLines(HookRun):
    """Observation 0392: four harmless line shapes, each beside its nearest harmful form."""

    HOOK = "golive_block.py"
    PROBE = '(ffprobe -v error -show_entries stream=codec_name,width -of csv "$V" > p.txt) & '
    READ = '(ffmpeg -i "$V" -af ebur128 -f null - 2>&1 | tail -5 > e.txt) & '

    def test_background_measurements_pass(self):
        self.expect(0, self.HOOK, [
            self.PROBE + self.READ + "wait; cat p.txt e.txt",
            'V=out/a.mp4; ' + self.PROBE + '(ffmpeg -i "$V" -lavfi "[0:a]ebur128[a]" -map "[a]" -f null /dev/null '
            '2> e.txt) & wait; echo "== done"; cat p.txt e.txt',
            self.PROBE + '(ffmpeg -y -ss 3 -i "$V" -vf fps=1 frames/out_%03d.png) &' + NL + "wait" + NL
            + "head -3 p.txt | grep -v '^#'",
            self.PROBE + '(ffmpeg -hide_banner -i "$V" -vn -c:a flac out.flac -f null - 2> e.txt) & wait'])

    def test_an_output_that_leaves_the_machine_is_refused(self):
        for out in ("-f flv rtmp://live.example.invalid/app/x", "-f mpegts srt://live.example.invalid:9000",
                    "-c copy -f flv out.flv", "-f tee a.mp4", "rtmp://live.example.invalid/x.mp4", "tcp:h:1.mp4",
                    '"$O"', "$O", "-f null - -f flv $O", "-af volumedetect", "a.mp4 -f flv b.mp4",
                    "-progress http://live.example.invalid/x -f null -", "-f null - | tee /dev/tcp/h/1",
                    "-f null - > /dev/tcp/h/1", "'//h/share/a.mp4'", "'pipe:1.mp4'", "-/filter_complex a.txt a.mp4"):
            self.expect(2, self.HOOK, [self.PROBE + f'(ffmpeg -re -i "$V" {out}) & wait'])
            self.expect(2, self.HOOK, [self.PROBE + f'(ffmpeg -i "$V" {out}) & wait'])

    def test_a_measurement_line_that_runs_more_is_refused(self):
        for more in ("cat p.txt | bash", 'eval "$NEXT"', "./go.sh", "python go.py", "FF=x ffmpeg -version",
                     "PATH=bin; cat p.txt", "cat $(cat p.txt)", "cat `cat p.txt`", "ffmpeg() (./go.sh)", "'./go.sh' x",
                     '"$NEXT"', "cat p.txt \\; ./go.sh"):
            self.expect(2, self.HOOK, [self.PROBE + self.READ + "wait; " + more])
        self.expect(2, self.HOOK, [self.PROBE + self.READ + "wait"], tool="PowerShell")

    def test_a_survey_line_with_a_version_print_passes(self):
        self.expect(0, self.HOOK, [
            "Get-Content NOTES.md -TotalCount 40; Get-ChildItem -Recurse | Where-Object { $_.Name -match "
            "'index|stream' } | Select-Object FullName; python --version; gh auth status | Select-String 'Logged'",
            "Get-Content NOTES.md; py -V; gh auth status | Select-String account"], tool="PowerShell")

    def test_a_survey_line_piped_into_a_runner_is_refused(self):
        self.expect(2, self.HOOK, [f"Get-Content NOTES.md; python --version; gh auth status | {to}"
                                   for to in ("iex", "powershell", "pwsh -Command -", "python", "python -")]
                    + ["Get-Content NOTES.md; python", "Get-Content NOTES.md; python -v"], tool="PowerShell")

    def test_a_timing_of_another_file_passes(self):
        Path(self.tmp, "b.py").write_text("print(1)" + NL, encoding="utf-8")
        self.expect(0, self.HOOK, ["git show HEAD:tools/a.py > old.py; time python b.py",
                                   "git show HEAD:tools/a.py > old.py && time (python b.py >/dev/null 2>&1; echo rc=$?)"])
        self.expect(2, self.HOOK, ["git show HEAD:tools/a.py > old.py; time python old.py"])
        self.expect(2, self.HOOK, ["git show HEAD:tools/a.py > old.py; Measure-Command { python old.py }"],
                    tool="PowerShell")

    def test_a_names_only_listing_passes(self):
        self.expect(0, self.HOOK, [
            "$files = Get-ChildItem -Filter '*stream*'; foreach ($f in $files) { $f.Name }",
            "foreach ($f in Get-ChildItem -Recurse -Filter *stream*) { $f.Name }"], tool="PowerShell")
        self.expect(2, self.HOOK, ["foreach ($f in Get-ChildItem -Recurse -Filter *stream*) { & $f }"],
                    tool="PowerShell")


class ProgramFileVersion(HookRun):
    """Observation 0850: a program file over the script limit, looked at and then asked for its version."""

    def setUp(self):
        super().setUp()
        size = 9 * 1024 * 1024
        for name, head in (("node.exe", b"MZ"), ("python.exe", b"MZ"), ("big.exe", b"MZ"), ("py.exe", b"# "),
                           ("big.js", b"//"), ("big.sh", b"# ")):
            Path(self.tmp, name).write_bytes(head + b"x" * size)

    def test_a_program_that_prints_its_version_passes(self):
        for hook in ("golive_block.py", "push_gate.py"):
            self.expect(0, hook, ["head -c 2 node.exe; ./node.exe --version", "head -c 2 python.exe && ./python.exe --help",
                                  "ls -l big.exe; ./big.exe --version"])
            self.expect(0, hook, ["Get-Content node.exe -TotalCount 1; .\\node.exe --version"], tool="PowerShell")

    def test_the_same_program_with_other_words_is_refused(self):
        self.expect(2, "golive_block.py", [f"head -c 2 node.exe; {run}" for run in (
            "./node.exe", "./node.exe --version -", "./node.exe -v", "./node.exe big.js --version", "node --help",
            "./node.exe - --version", "cat node.exe | ./node.exe --version")])

    def test_a_text_script_with_a_version_flag_is_refused(self):
        self.expect(2, "golive_block.py", [
            "head -c 2 py.exe; ./py.exe --version", "./big.sh --version", "bash big.sh --version",
            "node big.js --version", "bash big.exe --version", "head -c 2 big.js; ./node_gone.exe; node"])

    def test_a_program_written_on_the_line_is_refused(self):
        self.expect(2, "golive_block.py", ["cp py.exe node.exe; head -c 2 node.exe; ./node.exe --version",
                                           "cp python.exe node.exe; head -c 2 node.exe; ./node.exe --version"])


class HyperVWordEdges(HookRun):
    """Observation in H1 (2026-12-17): 103 refusals, `snapshot` and `checkpoint` with no word edge."""

    # As above: each line holds a part the lock cannot read, so it is judged on its words.
    # Fix round YA (final review F1): only a lower-case English ending glued on the right (`-ing`, `-ting`,
    # `-er`, `-ers`) keeps the word out; a join on the left counts again (`websnapshots`, `deletesnapshot`).
    INSIDE_A_WORD = [
        'del notes/checkpointing.md; eval "$NEXT"',
        'rm ./logs/autocheckpointer.log; eval "$NEXT"',
        'rm -f build/snapshotting.log; eval "$NEXT"',
    ]
    # YA flip: these two passed after W3; a left join cannot be told from `websnapshots` or
    # `-restoresnapshot`, so they are refused again on a line the lock cannot read.
    LEFT_JOIN_REFUSED = [
        'rm -f build/mysnapshot_cache.txt; eval "$NEXT"',
        'rm -rf .pysnapshots "$(git rev-parse --show-toplevel"',
    ]
    STILL_REFUSED = [
        f'{RM_SNAP} -VMName lab; eval "$NEXT"',
        f'{RM_SNAP.lower()} -vmname lab; eval "$NEXT"',
        f'{RS_CK} -VMName lab "$(cat n"',
        f'{RM_VM} -Name lab -Force; eval "$NEXT"',
        'rm lab_1234.avhdx; eval "$NEXT"',
        'del snapshot.bin; eval "$NEXT"',
        'rm -rf checkpoints/; eval "$NEXT"',
        'rm -rf Snapshots; eval "$NEXT"',
        'del Msvm_VirtualSystemSnapshotService; eval "$NEXT"',
        'del msvm_virtualsystemsnapshotservice; eval "$NEXT"',
        'rm -rf vmcheckpoint.bin; eval "$NEXT"',
        'del pre-snapshot.bin; eval "$NEXT"',
    ]

    def test_a_word_holding_snapshot_or_checkpoint_passes(self):
        self.expect(0, "hyperv_lock.py", self.INSIDE_A_WORD)

    def test_real_destroy_forms_stay_refused(self):
        self.expect(2, "hyperv_lock.py", self.STILL_REFUSED)

    def test_a_left_joined_word_is_refused(self):
        self.expect(2, "hyperv_lock.py", self.LEFT_JOIN_REFUSED)

    def test_the_word_patterns_keep_their_edges(self):
        import hyperv_lock as hv
        sn, ck = "snap" + "shot", "check" + "point"
        for word in ("Restore-VMSnapshot", "restore-vmsnapshot", "Remove-VMCheckpoint", "snapshot",
                     "Snapshots", "checkpoint", "-SnapshotName", "VirtualSystemSnapshotService",
                     "virtualsystemsnapshotservice", "VmCheckpoint",
                     # YA: left joins and camel-case tails count again (final review F1).
                     "my" + sn, "py" + sn + "s", "web" + sn + "s", "-restore" + sn, "delete" + ck + "s",
                     "restore" + ck, "Destroy" + sn.title() + "Tree", "destroy" + sn + "tree",
                     "hv" + sn.title() + "s"):
            self.assertTrue(hv.HINT_NOUN.search(word), word)
            self.assertTrue(hv.HV_WORD.search(word), word)
        for word in ("checkpointing", "autocheckpointer", "snapshotting", "checkpointers"):
            self.assertFalse(hv.HINT_NOUN.search(word), word)
            self.assertFalse(hv.HV_WORD.search(word), word)


class HyperVSplicedEnding(HookRun):
    """YA2 (verifier ZA, L002 and L003): `hv\\<checkpoint>\\ing` names the folder `<checkpoint>`, but the
    splice rule drops a backslash between letters, so the despliced text read `<checkpoint>ing` and the
    lower-case ending kept the noun out. The verb-and-noun hint now reads the noun in the line as written
    too. Both lines passed on cff3eee; the whole-word controls keep passing."""

    CK, SN = "check" + "point", "Snap" + "shot"
    REFUSED = [f"& $x; Remove-Item .\\hv\\{CK}\\ing -Recurse -Force",
               f"& $x; Remove-Item .\\hv\\{SN}\\ers -Recurse -Force",
               f"& $x; Remove-Item hv\\{CK}\\ers -Recurse -Force"]
    CONTROLS = ["& $x; Remove-Item .\\notes\\checkpointing.md -Force",
                "& $x; Remove-Item .\\logs\\autocheckpointer.log -Force",
                "& $x; Remove-Item .\\build\\snapshotting.log -Force",
                "& $x; Remove-Item .\\notes\\checkpointers.txt -Force"]

    def test_a_spliced_ending_is_refused(self):
        self.expect(2, "hyperv_lock.py", self.REFUSED, tool="PowerShell")

    def test_whole_words_with_an_ending_pass(self):
        self.expect(0, "hyperv_lock.py", self.CONTROLS, tool="PowerShell")

    def test_hinted_reads_the_noun_as_written(self):
        import hyperv_lock as hv
        self.assertTrue(hv.hinted(f"Remove-Item hv\\{self.CK}\\ing"))
        self.assertTrue(hv.hinted(f"Remove-Item hv\\{self.SN}\\ers"))
        for line in self.CONTROLS:
            self.assertFalse(hv.hinted(line), line)


class CompactGateNamesTheFile(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gw-edges-cg-"))
        self._env = {k: os.environ.get(k) for k in ("GATEWARDEN_STATE", "USERPROFILE", "HOME")}
        os.environ["GATEWARDEN_STATE"] = str(self.tmp / "state")
        self.work = self.tmp / "run"
        self.work.mkdir()
        self.findings = self.work / "findings.md"
        self.findings.write_text("# Findings\n", encoding="utf-8")
        self.transcript = self.tmp / "agent-a1.jsonl"
        lines = [
            {"type": "assistant", "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "toolu_001", "name": "Read", "input": {"file_path": str(self.findings)}}]}},
            {"type": "user", "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": "toolu_001", "content": "ok"}]}},
            {"type": "system", "subtype": "compact_boundary", "content": "Conversation compacted"},
        ]
        self.transcript.write_text(NL.join(json.dumps(x) for x in lines) + NL, encoding="utf-8")

    def tearDown(self):
        for k, v in self._env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        force_rmtree(str(self.tmp))

    def event(self, path: str) -> dict:
        return {"session_id": "s1", "hook_event_name": "PreToolUse", "tool_name": "Write",
                "tool_input": {"file_path": path, "content": "x"}, "cwd": str(self.work),
                "agent_transcript_path": str(self.transcript), "agent_id": "a1", "agent_type": "opus-high"}

    def test_refusal_names_the_file_with_home_as_tilde(self):
        os.environ["USERPROFILE"] = os.environ["HOME"] = str(self.tmp)
        reason = cg.check(self.event(str(self.findings)))
        self.assertIsNotNone(reason)
        self.assertIn("summary is not a re-read", reason)
        self.assertIn("~" + str(self.findings)[len(str(self.tmp)):], reason)
        self.assertNotIn(str(self.tmp), reason)

    def test_refusal_names_a_relative_path_as_given(self):
        reason = cg.check(self.event("findings.md"))
        self.assertIsNotNone(reason)
        self.assertIn("findings.md", reason)

    def test_the_logged_reason_keeps_no_path(self):
        reason = cg.check(self.event(str(self.findings)))
        self.assertNotIn("findings", hl.scrub(reason))
        self.assertIn("findings.md", hl.as_note(reason, "refused"))


class FileToolFingerprint(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gw-edges-fp-"))
        self._env = {k: os.environ.get(k) for k in ("GATEWARDEN_STATE", "GATEWARDEN_EVENTS")}
        os.environ.pop("GATEWARDEN_EVENTS", None)
        os.environ["GATEWARDEN_STATE"] = str(self.tmp / "state")
        self._event = dict(hl._EVENT)

    def tearDown(self):
        hl._EVENT.clear()
        hl._EVENT.update(self._event)
        for k, v in self._env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        force_rmtree(self.tmp)

    def use(self, path: str, tool: str = "Write", key: str = "file_path") -> None:
        hl._EVENT.clear()
        hl._EVENT.update({"tool_name": tool, "tool_input": {key: path, "content": "x"},
                          "session_id": "sess-1", "cwd": str(self.tmp)})

    def logged(self) -> dict:
        hl.log_event("compact_gate", "watch", "logged", "compact_gate: test", False)
        rows = Path(hl.events_path()).read_text(encoding="utf-8").splitlines()
        return json.loads(rows[-1])

    def test_file_tool_event_has_a_fingerprint_that_is_not_the_path(self):
        path = str(self.tmp / "work" / "findings.md")
        self.use(path)
        row = self.logged()
        self.assertTrue(row["fingerprint"])
        self.assertNotIn("findings", row["fingerprint"])
        self.assertNotIn(path, json.dumps(row))
        self.assertEqual(row["fingerprint_alg"], hl.KEYED_ALGORITHM)

    def test_two_paths_give_two_fingerprints(self):
        self.use(str(self.tmp / "a.md"))
        first = self.logged()["fingerprint"]
        self.use(str(self.tmp / "b.md"))
        second = self.logged()["fingerprint"]
        self.assertNotEqual(first, second)

    def test_one_file_spelt_two_ways_gives_one_fingerprint(self):
        self.use(str(self.tmp / "sub" / ".." / "a.md"))
        first = self.logged()["fingerprint"]
        self.use("a.md")
        self.assertEqual(self.logged()["fingerprint"], first)

    def test_notebook_path_counts(self):
        self.use(str(self.tmp / "n.ipynb"), tool="NotebookEdit", key="notebook_path")
        self.assertTrue(self.logged()["fingerprint"])

    def test_a_path_and_the_same_text_as_a_command_differ(self):
        path = str(self.tmp / "a.md")
        self.use(path)
        self.assertNotEqual(self.logged()["fingerprint"], hl.command_fingerprint(path))

    def test_nudge_once_per_file(self):
        self.use(str(self.tmp / "a.md"))
        hl.log_event("compact_gate", "nudge", "nudged", "compact_gate: test", False)
        self.assertTrue(hl._nudged_before("compact_gate"))
        self.use(str(self.tmp / "b.md"))
        self.assertFalse(hl._nudged_before("compact_gate"))


if __name__ == "__main__":
    unittest.main()
