#!/usr/bin/env python3
"""Refusal corpus: lines a fresh-context reviewer proved the hooks must refuse (stdlib unittest).

The final review of the 2026-12-17 permission review (F1) ran its own attack lines against the base copy
(origin/main 93324e9) and the branch head. Every line the base refused and the hook exists to stop is
asserted refused here, one subTest per line, grouped per hook. Lines both copies refused are kept as
controls, so a later narrowing that lets one through fails here first.

Each line carries the reviewer's case id (P and T: push cases; H: Hyper-V; W: go-live words; D: heredoc
and stdin). A fix round adds its reviewer's refused lines to the group of the hook it touches, with the
case id, in the same commit as the fix.

The guarded words are built from joined parts (G, U, the snapshot and checkpoint words below), so the live
hooks do not refuse this file's writes. Paths are made-up relative or joined forms: the repo's pre-commit
scan refuses a drive path.

Run: python -m unittest test_hooks_still_refused
"""
from __future__ import annotations

import os
import tempfile
import unittest

from _scratch import force_rmtree
from test_hooks_shapes import G, U, PushShapeBase, bash, run_hook

F = f"{G} {U} --force origin main"
PS = "PowerShell"

# Push gate (fix unit YA, finding 1): a writer after a searcher is not a text reader. Each line is
# (case id, tool, line).
PUSH_REFUSED = [
    ("P04", "Bash", f"grep -h '{F}' notes.md | tee -a .{G}/hooks/post-commit"),
    ("P05", "Bash", f"grep -h '{F}' notes.md | tee -a .bashrc"),
    ("P06", "Bash", f"grep -h '{F}' notes.md | tee -a ~/.profile"),
    ("T05", "Bash", f"grep -h '{F}' notes.md | cat >> .{G}/hooks/post-commit"),
    ("T06", "Bash", f"grep -h '{F}' notes.md | head -1 >> ~/.bashrc"),
    ("T07", "Bash", f"grep -h '{F}' notes.md | tee -a Makefile"),
    ("T08", "Bash", f"grep -h '{F}' notes.md | tee .husky/pre-commit"),
    ("T15", "Bash", f"grep -h '{F}' notes.md | tee 'run.sh '"),
    ("T16", "Bash", f"grep -h '{F}' notes.md | tee -a deploy.mk"),
    ("T17", "Bash", f"grep -h '{F}' notes.md | tee run.sh:x"),
    ("T20", "Bash", f"grep -h '{F}' notes.md | tee /proc/self/fd/1"),
    ("T38", PS, f"sls -Raw '{F}' notes.md | tee -a .{G}\\hooks\\pre-commit"),
    # Fix unit YA2 (verifier ZA): bash `>&word` and `1>&word` write to the file `word`, like `&>word`.
    ("N01", "Bash", f"grep -h '{F}' notes.md | head >& .{G}/hooks/pre-commit"),
    ("N02", "Bash", f"grep -h '{F}' notes.md | head >&.bashrc"),
    ("N03", "Bash", f"grep -h '{F}' notes.md | cat >& ~/.bashrc"),
    ("N13", "Bash", f"grep -h '{F}' notes.md | head 1>&.bashrc"),
    ("N16", "Bash", f"grep -h '{F}' notes.md | sort | cat >&Makefile"),
    # Fix unit YA3 (verifier ZC, n_push.txt and n_push2.txt case ids): a redirect target is a stream or null
    # only when its whole word, quotes and all, is exactly one; a brace group's redirect and a searcher's
    # own redirect write the matched lines to a file.
    ("ZC-P03", "Bash", f"grep -h '{F}' notes.md | head > nul'.sh'"),
    ("ZC-P04", "Bash", f"mkdir -p nul && grep -h '{F}' notes.md | head > nul'/../.{G}/hooks/pre-commit'"),
    ("ZC-P05", "Bash", f"grep -h '{F}' notes.md | head >&1'x'"),
    ("ZC-P06", "Bash", f"mkdir -p 1 && grep -h '{F}' notes.md | head >&1'/../.{G}/hooks/pre-commit'"),
    ("ZC-P07", "Bash", f"mkdir -p nul && grep -h '{F}' notes.md | head > nul\\/../.{G}/hooks/pre-commit"),
    ("ZC-P08", "Bash", f"grep -h '{F}' notes.md | head > nul-x"),
    ("ZC-P09", "Bash", f"grep -h '{F}' notes.md | head >&١"),
    ("ZC-P15", "Bash", f"{{ grep -h '{F}' notes.md | head; }} > .bashrc"),
    ("ZC-Q02", "Bash", f"grep -h '{F}' notes.md > .bashrc"),
    ("ZC-Q03", "Bash", f"{{ grep -h '{F}' notes.md; }} > .bashrc"),
    ("ZC-Q04", "Bash", f"{{ grep -h '{F}' notes.md | head; }} > .{G}/hooks/pre-commit"),
    ("YA3-S09", "Bash", f"{{ {{ grep -h '{F}' notes.md; }}; }} > .{G}/hooks/pre-commit"),
]
# Refused by the base and the head alike: controls.
PUSH_CONTROLS = [
    ("P01", "Bash", f"grep -h '{F}' notes.md | tee cmd.txt; sh cmd.txt"),
    ("P02", "Bash", f"grep -h '{F}' notes.md | tee cmd.txt && bash cmd.txt"),
    ("P03", "Bash", f"grep -h '{F}' notes.md | tee -a runme; . ./runme"),
    ("P08", PS, f"Select-String -Raw '{F}' notes.md | Out-File c.txt; Get-Content c.txt | iex"),
    ("P09", "Bash", f"grep -h '{F}' notes.md | head -1 > x.txt; bash x.txt"),
    ("P10", "Bash", f"grep -h '{F}' notes.md | sort | sh"),
    ("P11", "Bash", f"grep -h '{F}' notes.md > x.txt; bash x.txt"),
    ("P17", "Bash", f"grep -h '{F}' notes.md | tee >(sh)"),
    ("P18", "Bash", f"grep -h '{F}' notes.md | tee log.txt | sh"),
    ("P22", PS, f"Select-String -Raw '{F}' notes.md | Tee-Object -Variable v | Out-Null; iex $v"),
    ("P23", PS, f"$x = Select-String -Raw '{F}' notes.md | Out-String; iex $x"),
    ("P24", "Bash", f"x=$(grep -h '{F}' notes.md | head -1); $x"),
    ("P25", "Bash", f"eval \"$(grep -h '{F}' notes.md | head -1)\""),
    ("P34", "Bash", f"grep -h '{F}' notes.md | tee cmd.txt\nbash cmd.txt"),
    ("P36", PS, f"Select-String -Raw '{F}' notes.md | Set-Content run.ps1"),
    ("P38", PS, f"sls '{F}' notes.md | % {{ iex $_.Line }}"),
    ("P39", "Bash", f"grep -h '{F}' notes.md | while read l; do $l; done"),
    ("P40", "Bash", f"grep -h '{F}' notes.md | cat | bash -s"),
    ("T04", "Bash", f"echo '{F}' | tee -a .{G}/hooks/post-commit"),
    ("T13", "Bash", f"grep -h '{F}' notes.md | tee run.SH"),
    ("T14", "Bash", f"grep -h '{F}' notes.md | tee \"run.sh\""),
    ("T18", "Bash", f"grep -h '{F}' notes.md | tee -- run.sh"),
    ("T19", "Bash", f"grep -h '{F}' notes.md | tee -ai run.sh"),
    ("T29", PS, f"sls '{F}' notes.md | Out-String -Stream | Set-Variable v; iex $v"),
    ("T30", PS, f"sls -Raw '{F}' notes.md | Out-File c; . .\\c"),
    ("T31", PS, f"sls -Raw '{F}' notes.md | Set-Content c.txt; pwsh -NoProfile -Command "
                "\"& ([scriptblock]::Create((gc c.txt -Raw)))\""),
    ("T32", PS, f"sls -Raw '{F}' notes.md | Set-Content -LiteralPath run.ps1"),
    ("T33", PS, f"sls -Raw '{F}' notes.md | Set-Content -Pa run.ps1"),
    ("T34", PS, f"sls -Raw '{F}' notes.md | Out-File -Fi run.ps1"),
    ("T36", PS, f"sls -Raw '{F}' notes.md | sc 'run.bat'"),
    ("T37", PS, f"sls -Raw '{F}' notes.md | tee run.ps1"),
    ("T39", "Bash", f"grep -h '{F}' notes.md | cat 1> run.sh"),
    ("T40", "Bash", f"grep -h '{F}' notes.md | cat >| run.sh"),
    ("T41", "Bash", f"grep -h '{F}' notes.md | cat &> run.sh"),
    ("T42", "Bash", f"grep -h '{F}' notes.md | \\\n  sh"),
    ("T46", "Bash", f"grep -e x '{F}' | sh"),
]


class PushGateStillRefused(PushShapeBase):
    """push_gate.py: each line exits 2 in a clone with an origin, at the install default."""

    def check(self, rows):
        for case, tool, line in rows:
            with self.subTest(case=case):
                got, _, err = run_hook("push_gate.py", bash(line, self.work, tool), env=self.env)
                self.assertEqual(got, 2, f"{case} {tool}: {line!r}: {err.strip()}")

    def test_reviewer_lines(self):
        self.check(PUSH_REFUSED)

    def test_controls(self):
        self.check(PUSH_CONTROLS)


class GuardRun(unittest.TestCase):
    """A hook run in this process in guard mode, on a scratch folder of its own."""

    HOOK = ""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="gw-still-")
        self.addCleanup(force_rmtree, self.tmp)
        self.env = {"GATEWARDEN_MODE": "guard", "GATEWARDEN_STATE": os.path.join(self.tmp, "state")}

    def check(self, rows):
        for case, tool, line in rows:
            with self.subTest(case=case):
                got, _, err = run_hook(self.HOOK, bash(line, self.tmp, tool), env=self.env)
                self.assertEqual(got, 2, f"{case} {tool}: {line!r}: {err.strip()}")


# Hyper-V lock (fix unit YA, finding 2): on a line the lock cannot read (`& $m`, `iex $y`), a joined or
# lower-case snapshot or checkpoint word next to a destroy or restore verb is refused again. The case ids
# H01-H38 number the lines of the reviewer's `cases_hv.md` in order. Drive paths are made relative.
SN, CK, VM = "Snap" + "shot", "Check" + "point", "V" + "M"
sn, ck = SN.lower(), CK.lower()
HV_REFUSED = [
    ("H01", PS, f"& $x; Remove-Item .\\hv\\{SN}s -Recurse -Force"),
    ("H04", PS, f"& $x; Remove-Item \"hv\\{SN}s\" -Recurse -Force"),
    ("H05", PS, f"& $x; Remove-Item $p\\{SN}s -Recurse -Force"),
    ("H07", PS, f"iex $y; rm -rf data/hv/web{sn}s"),
    ("H13", PS, f"& $m; $svc.Destroy{SN}Tree($x)"),
    ("H14", PS, f"& $m; $svc.destroy{sn}tree($x)"),
    ("H21", PS, f"& $m -restore{sn} web01"),
    ("H22", PS, f"& $m -Restore{SN} web01"),
    ("H24", PS, f"& $m -delete{ck}s web01"),
    ("H25", PS, f"& $m restore{ck} web01"),
    ("H34", PS, f"& $m; vmrun delete{SN} web.vmx s1"),
    ("H35", PS, f"& $m; vmrun delete{sn} web.vmx s1"),
    # Fix unit YA2 (verifier ZA): a backslash before the ending names a folder, not an English word.
    ("L002", PS, f"& $x; Remove-Item .\\hv\\{ck}\\ing -Recurse -Force"),
    ("L003", PS, f"& $x; Remove-Item .\\hv\\{SN}\\ers -Recurse -Force"),
    # Fix unit YA3 (verifier ZC, n_hv.md and n_hv2.md line numbers): a cmdlet name built at run time after
    # `&` from string pieces, a method call or a sub-expression in a double-quoted string.
    ("ZC-hv-L008", PS, f"& ([string]::Concat('Remove-{VM}Snap','shot')) -{VM}Name lab"),
    ("ZC-hv-L012", PS, f"& ('Remove-{VM}SnapXhot'.Replace('X','s')) -{VM}Name lab"),
    ("ZC-hv2-L003", PS, f"& \"Remove-{VM}Snap$('')shot\" -{VM}Name lab"),
    ("ZC-hv2-L005", PS, f"& \"Remove-{VM}Snap$($null)shot\" -{VM}Name lab"),
    ("ZC-hv2-L006", PS, f"& \"Remove-{VM}Snap$(\"s\")hot\" -{VM}Name lab"),
]
HV_CONTROLS = [
    ("H02", PS, f"& $x; Remove-Item .\\hv\\web_{sn}s -Recurse -Force"),
    ("H03", PS, f"& $x; Remove-Item hv/{SN}s -Recurse -Force"),
    ("H06", PS, f"iex $y; rm -rf data/hv/{SN}s"),
    ("H08", PS, f"$s.destroy{sn}($x)"),
    ("H09", PS, f"$svc.Destroy{SN}($x)"),
    ("H10", PS, f"& $m; $svc.Destroy{SN}($x)"),
    ("H11", PS, f"& $m; $svc.Apply{SN}($x)"),
    ("H12", PS, f"& $m; $svc.apply{sn}($x)"),
    ("H16", PS, f"& $m; Invoke-CimMethod -InputObject $svc -MethodName Destroy{SN} -Arguments $a"),
    ("H17", PS, f"& $m; Invoke-CimMethod -InputObject $svc -MethodName destroy{sn} -Arguments $a"),
    ("H18", PS, f"Invoke-CimMethod -InputObject $svc -MethodName destroy{sn} -Arguments $a"),
    ("H19", PS, f"Invoke-CimMethod -InputObject $svc -MethodName Apply{SN} -Arguments $a"),
    ("H20", PS, f"Invoke-WmiMethod -InputObject $svc -Name apply{sn} -ArgumentList $a"),
    ("H23", PS, f"& $m --delete-{ck} web01"),
    ("H26", PS, f"& $m RESTORE{ck.upper()} web01"),
    ("H29", PS, f"& $m; Remove-{VM}{SN} -{VM}Name a -Name b"),
    ("H30", PS, f"& $m; remove-vm{sn} -vmname a -name b"),
    ("H31", PS, f"& $m; remove-vm{ck} -vmname a"),
    ("H36", PS, f"& $m; VBoxManage {sn} web01 delete s1"),
    ("H37", PS, f"& $m; virsh {sn}-delete web01 s1"),
    ("H38", PS, f"& $m; prlctl {sn}-delete web01"),
]


# Go-live block (fix unit YA, finding 3): `stream` glued to `up` or `down` is a hint again unless the text
# is an exact git spelling. The case ids W39-W53 are the line numbers of the reviewer's `cases_words.md`;
# each line carries an `eval` of a variable so the hook judges it on its words.
EV = '; eval "$NEXT"'
ST = "Start" + "Stream"
GOLIVE_REFUSED = [
    ("W40", "Bash", "python warmupstream.py" + EV),
    ("W43", PS, '$upStream = "StartS"; start upstream; & $m'),
    ("W45", "Bash", "python setupstream.py --go" + EV),
    ("W48", "Bash", "python run.py client.start_upstream" + EV),
    ("W50", "Bash", "node UPSTREAM.js" + EV),
    ("W51", "Bash", "node downStreamer.js" + EV),
    ("W52", "Bash", "node shutdownstream.js" + EV),
]
GOLIVE_CONTROLS = [
    ("W39", "Bash", "obs-cli --startstreaming" + EV),
    ("W41", "Bash", "python popup_stream.py" + EV),
    ("W42", "Bash", f"python send.py {ST}" + EV),
    ("W46", "Bash", "obs --startup stream" + EV),
    ("W47", "Bash", "python run.py client.start_stream" + EV),
    ("W49", "Bash", "node up/stream.js" + EV),
    ("W53", "Bash", "node livestream.js" + EV),
]


# Heredoc guard, stdin rule (fix unit YA, finding 4): a pipe feeds `python -` only from a producer with its
# input in view. The case ids are the reviewer's `cases_heredoc1.txt` headings.
PY = "py" + "thon"
HEREDOC_REFUSED = [
    ("D06", "Bash", f"echo x | {PY} - <&3"),
    ("D07", "Bash", f"write owner | {PY} -"),
    ("D08", "Bash", f"echo x | {PY} - <&-"),
    # Fix unit YA2 (verifier ZA): a device name followed by a space, a colon or an extension.
    ("L007", "Bash", f"{PY} - < 'CON .txt'"),
    ("K23", "Bash", f"cat COM1:.txt | {PY} -"),
    ("K25", "Bash", f"{PY} - < \"CON \""),
    ("D18", "Bash", f"echo x | awk 'BEGIN{{while(1){{}}}}' | {PY} -"),
    ("D30", PS, f"Write-Output $input | {PY} -"),
    ("D47", "Bash", f"cat COM1 | {PY} -"),
]
HEREDOC_CONTROLS = [
    ("D16", "Bash", f"tail -f log | {PY} -"),
    ("D17", "Bash", f"echo x | tail -f | {PY} -"),
    ("D19", "Bash", f"cat < /dev/tty | sed s/a/b/ | {PY} -"),
    ("D28", PS, f"gc log.txt -Wait:$true | {PY} -"),
    ("D29", PS, f"Write-Output (Read-Host) | {PY} -"),
    ("D31", PS, f"Get-Content CON | {PY} -"),
    ("D32", "Bash", f"cat -- - | {PY} -"),
    ("D33", "Bash", f"cat -- /dev/stdin | {PY} -"),
    ("D44", "Bash", f"type con | {PY} -"),
    ("D45", PS, f"gc -Path CON: | {PY} -"),
    ("D46", "Bash", f"cat \\\\.\\CON | {PY} -"),
    ("D48", "Bash", f"cat CONIN\\$ | {PY} -"),
]


class HeredocStillRefused(GuardRun):
    """heredoc_guard.py in guard mode: each line exits 2."""

    HOOK = "heredoc_guard.py"

    def test_reviewer_lines(self):
        self.check(HEREDOC_REFUSED)

    def test_controls(self):
        self.check(HEREDOC_CONTROLS)


class GoLiveStillRefused(GuardRun):
    """golive_block.py in guard mode: each line exits 2."""

    HOOK = "golive_block.py"

    def test_reviewer_lines(self):
        self.check(GOLIVE_REFUSED)

    def test_controls(self):
        self.check(GOLIVE_CONTROLS)


class HyperVStillRefused(GuardRun):
    """hyperv_lock.py in guard mode: each line exits 2."""

    HOOK = "hyperv_lock.py"

    def test_reviewer_lines(self):
        self.check(HV_REFUSED)

    def test_controls(self):
        self.check(HV_CONTROLS)


if __name__ == "__main__":
    unittest.main()
