#!/usr/bin/env python3
"""Push gate false positives from 2026-12 (unit PGFIX), each with abuse twins that must still refuse.

FP1 `sh scripts/guard.sh --push`: the script holds `ASK='%B%n%an %ae%n%cn %ce'`. The old tokenizer
(shlex, non-POSIX) ignored a quote that opens inside a word and split it at its blanks, so `%ae%n%cn`
read as a program name built at run time.
FP2 a heredoc that names push, written to a file that node only checks (or piped only into sort): its
`/*` or `/**` comment read as a glob command word that could match git-push.
FP3 `ASK='...'; printf -- '- %s: push (%s)\\n' a "$ASK" >> log.md`: the same split as FP1, on the line.

Guarded words are built by concatenation so the live hooks do not refuse this file's writes.
Run: python -m unittest discover -s scripts -p "test_*.py"
"""
from __future__ import annotations

import os
import unittest
from pathlib import Path

from test_hooks_shapes import G, U, PushShapeBase

ASK = "ASK='%B%n%an %ae%n%cn %ce'"
GUARD = f"""#!/bin/sh
set -u
MODE="${{1:-staged}}"
case "$MODE" in
  staged|--all) ;;
  --{U}) ;;
  *) echo "unknown mode $MODE" >&2; exit 1 ;;
esac
WORDS="$(mktemp)"
{ASK}
case "$MODE" in
  --{U})
    while read -r lref lsha rref _; do
      printf '%s\\n' "$rref" >> "$WORDS"
      {G} log --format="$ASK" "$lsha" --not --remotes="${{2:-origin}}" >> "$WORDS"
    done ;;
esac
echo ok
"""


class GuardScriptPush(PushShapeBase):
    """FP1: a guard script run with `--push` that quotes a git format string with blanks."""

    def setUp(self):
        super().setUp()
        os.makedirs(os.path.join(self.work, "scripts"))
        Path(self.work, "scripts", "guard.sh").write_text(GUARD, newline="\n")

    def test_guard_script_push_mode_passes(self):
        self.expect(0, [f"sh scripts/guard.sh --{U}", f"bash scripts/guard.sh --{U} origin",
                        f"sh scripts/guard.sh --{U} && echo done"])

    def test_real_push_beside_the_script_still_refused(self):
        self.expect(2, [f"sh scripts/guard.sh --{U}; {G} {U} --force origin main",
                        f"sh scripts/guard.sh --{U} && {G} $(echo {U}) origin main"])

    def test_script_that_runs_a_built_name_still_refused(self):
        Path(self.work, "scripts", "bad.sh").write_text(f"#!/bin/sh\n{ASK}\n$ASK {U} origin main\n", newline="\n")
        self.expect(2, [f"sh scripts/bad.sh --{U}"])

    def test_plain_pushes_unchanged(self):
        self.expect_plain_pushes_pass()


class QuotedWordsInAssignment(PushShapeBase):
    """FP3 and the tokenizer: a quote that opens inside a word keeps its blanks."""

    def test_printf_beside_a_format_string_passes(self):
        self.expect(0, [f"{ASK}; printf -- '- %s: {U} (%s)\\n' a \"$ASK\" >> log.md",
                        f"{ASK}; printf -- '%s {U}\\n' \"$ASK\" >> log.md",
                        f"printf -- '%s {U} %ae%n%cn\\n' foo >> log.txt"])

    def test_built_names_still_refused(self):
        self.expect(2, [f"{ASK}; $ASK {U} origin main",
                        f"X='a b' $G {U} origin main",
                        f"ASK='%B %n'; {G} {U} $ASK origin main",
                        f"printf -- '%s {U}\\n' x >> log.md; {G} $(echo {U}) origin main",
                        f"printf -- '%s\\n' x >> log.md; {G} {U} --force origin main"])

    def test_printf_then_plain_push_gated_as_a_plain_push(self):
        self.expect(0, [f"printf -- '%s\\n' x >> log.md; {G} {U} origin main"])


class HeredocCommentGlob(PushShapeBase):
    """FP2: a `/*` comment in a heredoc that only node or sort reads is not a command word."""

    def test_comment_bodies_pass(self):
        self.expect(0, [f"cat > app.js <<'EOF2'\n/** {U} a row */\nEOF2\nnode --check app.js",
                        f"cat > a.js <<'EOF2'\nconst x = 1; /* {U} */\nEOF2\nnode a.js",
                        f"cat <<'EOF2' | sort\n{U} b\n/* a */\nEOF2",
                        f"cat > style.css <<'EOF2'\n/* {U} the panel */\nEOF2",
                        f"cat > a.css <<'EOF2'\n/* x */\nEOF2\n{G} add a.css && {G} commit -qm 'css: {U} panel'"])

    def test_glob_in_a_body_a_shell_runs_still_refused(self):
        self.expect(2, [f"cat > x.sh <<'EOF2'\n/usr/lib/git-core/git-p?sh origin main\nEOF2\nsh x.sh",
                        f"cat > a.js <<'EOF2'\n/* x */\nEOF2\nbash -c \"$(cat a.js)\"",
                        f"cat > a.css <<'EOF2'\n/* {U} */\nEOF2\nsh a.css",
                        f"cat > a.js <<'EOF2'\n/* {U} */\nEOF2\nnode a.js; sh a.js",
                        f"cat <<'EOF2' | sh\n/* {U} */\nEOF2",
                        f"cat <<'EOF2' | sort | sh\n/* {U} */\nEOF2",
                        f"cat <<'EOF2' | sort > x.sh\n/* {U} */\nEOF2\nsh x.sh",
                        f"cat > a.js <<'EOF2'\n/* {U} */\nEOF2\nnode -e \"$(cat a.js)\"; sh a.js"])

    def test_literal_push_in_a_data_body_still_read(self):
        self.expect(2, [f"cat > a.js <<'EOF2'\n{G} {U} --force origin main\nEOF2\nnode a.js",
                        f"cat <<'EOF2' | sort\n{G} {U} --force origin main\nEOF2"])


if __name__ == "__main__":
    unittest.main()


P = U.capitalize()


class PowerShellCmdlets(PushShapeBase):
    """Observation 0820: PowerShell lines with no git in them read as pushes before the hooklib tokenizer."""

    def test_registry_and_location_cmdlets_pass(self):
        self.expect(0, ["Get-ItemProperty HKLM:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\* "
                        "| Select-Object DisplayName",
                        f"foreach ($d in $dirs) {{ {P}-Location $g\\$d; npm audit; Pop-Location }}"],
                    tool="PowerShell")

    def test_push_after_a_location_cmdlet_still_refused(self):
        self.expect(2, [f"{P}-Location C:\\x; {G} {U} origin main"], tool="PowerShell")


class Obs0392Tests(PushShapeBase):
    """Observation 0392: words a command stores or prints are not words it runs. Each harmless line from
    the report (or its shape) is an allow control, and each has a deny twin that runs the same words, so
    every narrowing is proved both ways. The guarded words are built by concatenation, as above."""

    WS, SS, RM, DASH = "web" + "socket", "Start" + "Stream", "Remove" + "-VM", "da" + "sh"
    BASH, NODE, PYN = "`" + "bash" + "`", "`" + "node" + "`", "py" + "thon"
    TSX = ("import { useState } from 'react';\nexport function StreamPanel({ vm }: Props) {\n"
           "  const [s, set] = useState(`${vm.name} live`);\n  return <div className=\"p\">{s} | vm</div>;\n}\n")

    # push_gate: printed, searched, returned or stored text that names push is data
    def test_printed_searched_returned_or_stored_push_words_pass(self):
        self.expect(0, [f"{G} status -sb | head; grep -l \"{self.DASH}board\" *.md | head",
                        f"R=/w; \"$R/ledger.sh\" add x && {G} add -A && {G} commit -qm \"ledger: estate {U} note\"",
                        f"$PY t.py && {G} commit -m \"estate {U}\" -- \"$R/a\"",
                        f"grep -n '{U}' notes.md; $PY t.py",
                        f"cat > briefs/a.md <<'EOF'\nRun scripts/guard.sh --{U} before you {U}.\nEOF"])
        self.expect(0, ["Get-ScheduledTask | ? { $_.TaskPath -notlike '\\Microsoft\\*' } | Select-Object TaskName",
                        f"function Check-It {{\n  if ($x) {{ return \"{U}: not sent, nothing to do\" }}\n"
                        f"  return \"{U}: not sent, dirty tree\"\n}}\nCheck-It",
                        f"Write-Output '{U}: not sent'; & $PY t.py",
                        f"$m = @('{U}: not sent', 'ok'); $PY t.py"], tool="PowerShell")

    def test_the_same_push_words_run_still_refused(self):
        self.expect(2, [f"{G} status -sb | head; {self.DASH} -c \"{G} {U} --force origin main\"",
                        f"R=/w; \"$R/ledger.sh\" {U} && {G} commit -qm \"ledger: note\"",
                        f"$G commit -m 'note the {U} rule'",
                        f"echo '{U}' > w.txt; $G $(cat w.txt) origin main",
                        f"$G $(true; echo '{U}'; true) origin main",
                        f"echo '{U}' | xargs {G}",
                        f"printf '%s' '{U}' >&3; $G x",
                        f"cat > b.sh <<'EOF'\n{G} {U} --force origin main\nEOF\nsh b.sh"])
        self.expect(2, [f"Get-ScheduledTask | Select-Object TaskName; g*t {U} origin main",
                        f"function F {{ return \"{U}\" }}; & $g (F) origin main",
                        f"function F {{ return \"{U}\" }}; {G} (F) origin main",
                        f"$a = \"{U} -f\"; & $g $a",
                        f"$a = @('{U}', '--force'); {G} @a origin main",
                        f"$m = @('{U}', '--force'); & $g $m",
                        f"Write-Output '{U}' | & $g"], tool="PowerShell")
