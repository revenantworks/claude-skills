#!/usr/bin/env python3
"""Harmless calls the hooks refused, each beside its nearest harmful form, plus the forms a hook missed.

Every must-pass case here has a must-refuse twin: a guard that lets a twin through has been loosened.

Run: python -m unittest test_hooks_false_refusals
"""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from _scratch import force_rmtree
from test_hooks_shapes import G, U, PushShapeBase, bash, run_hook

CP = "check" + "point"
RESET = f"{G} reset --hard"


class HookBase(unittest.TestCase):
    HOOK = ""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="gw-false-")
        self.addCleanup(force_rmtree, self.tmp)
        self.env = {"GATEWARDEN_STATE": os.path.join(self.tmp, "state")}

    def put(self, name: str, text: str) -> None:
        with open(os.path.join(self.tmp, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)

    def expect(self, code, cmds, tool="Bash", reason=""):
        for cmd in cmds:
            got, _, err = run_hook(self.HOOK, bash(cmd, self.tmp, tool), env=self.env)
            self.assertEqual(got, code, f"{tool}: {cmd!r}: {err.strip()}")
            self.assertIn(reason, err)


class CaseArms(PushShapeBase):
    """`/*)` on a line of its own is a `case` pattern when nothing opened a parenthesis: a `)` that closes
    nothing is a syntax error anywhere else, so the shell never runs it as a command."""

    def script(self, body, name="s.sh"):
        with open(os.path.join(self.work, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(body)
        return f"bash {name} ."

    PASS = ['case "$1" in\n  /*)\n    echo abs ;;\n  *) echo rel ;;\nesac\n',
            'd="$(cd "$1" && pwd)"\ncase "$d" in\n  /*) ;;\n  *) exit 1 ;;\nesac\n',
            'abs() {\n  case "$1" in\n    /*|[A-Za-z]:*) echo "$1" ;;\n    *) echo "$PWD/$1" ;;\n  esac\n}\nabs "$1"\n']

    def test_a_script_with_a_lone_case_pattern_passes(self):
        for body in self.PASS:
            self.expect(0, [self.script(body)])
        self.expect(0, ["case $x in\n/*)\n echo a;;\nesac"])

    def test_a_glob_that_can_run_stays_refused(self):
        for body in ["/*\n", "/* )\n(\n", "x=$(echo hi\n/*)\n", "(echo hi\n/*)\n", "echo $(echo case x in\n/*)\n",
                     "x=$(echo \")\"\n/*)\n", "x=$(echo a # )\n/*)\n", "x=$(echo \\)\n/*)\n", "x=$(echo ')'\n/*)\n",
                     "x=$(case a in a) echo b; esac\n/*)\n", "x=$(echo ${y%)}\n/*)\n", "x=$(cat <<E )\nE\n/*)\n",
                     "case $1 in\n  a) /* ;;\nesac\n", "case $1 in\n  /*)\n    /*\n  ;;\nesac\n",
                     "/*|cat\ncase $1 in\n  a) ;;\nesac\n", "/*|\nfoo)\n",
                     f"case $1 in\n  /*)\n    {G[:2]}? {U} origin main ;;\nesac\n",
                     f"case $1 in\n  a|/*) {G} {U} --force origin main ;;\nesac\n",
                     f"case $1 in\n  /*)\n    {G} {U} --force origin main ;;\nesac\n"]:
            self.expect(2, [self.script(body)], reason="push gate")

    def test_reads_that_name_the_gate_pass(self):
        self.expect(0, [f'for f in {U}_gate.py hooklib.py; do wc -l "$D/$f"; done',
                        f"for f in test_hooks_{U}_fp.py; do grep -c def $D/scripts/$f; done",
                        'find . -not -path "*/.godot/*"', 'find . -name "*.gd" -not -path "*/.godot/*" | wc -l'])
        self.expect(2, [f"for f in a; do $D/{G} {U} --force origin main; done",
                        f"for f in a; do {G} {U} --force origin $f; done",
                        f"find . -not -path '*/.godot/*' -exec {G} {U} --force origin main ';'"])


class MergeHelp(HookBase):
    HOOK = "work_guard.py"

    def test_the_help_page_of_a_merge_passes(self):
        self.expect(0, ["gh pr checks --help; gh pr merge --help", "gh pr merge --help; gh pr checks --help",
                        "gh pr checks 5; gh pr merge -h"])

    def test_a_merge_chained_to_a_checks_read_stays_refused(self):
        self.expect(2, ["gh pr checks 5 && gh pr merge 5", "gh pr checks --help; gh pr merge 5",
                        "gh pr checks 5; gh pr merge 5 --body --help", "gh pr checks 5; gh pr merge 5 -t -h",
                        "gh pr checks 5; gh pr merge 5 --help", "gh pr checks 5; gh pr merge --help; gh pr merge 5",
                        "gh pr checks 5; gh pr merge -- --help"], reason="work guard")


class AssignmentValue(PushShapeBase):
    """`x=$(rm y) <command>`: the words of the value are not the command; what follows them is."""

    VALUES = ["x=$(rm y)", "x=$(ls a) y=2", "x=1 y=$(ls a b)", "x=`rm y`", "x=$(a $(b c) d)", "x=$(ls 'a)' b)",
              "x=$(command grep a)", "x=<(rm y)"]

    def test_the_push_after_a_value_is_seen(self):
        Path(self.work, "p.sh").write_text(f"{G} {U} --force origin main\n", encoding="utf-8")
        for v in self.VALUES:
            self.expect(2, [f"{v} {G} {U} --force origin main", f"{v}; {G} {U} --force origin main",
                            f"{v} ./p.sh", f"{v} bash p.sh", f"{v} {G[:2]}? {U} origin main"], reason="push gate")

    def test_plain_values_pass(self):
        for v in self.VALUES:
            self.expect(0, [v, f"{v} {G} status", f"{v}; {G} {U} origin main"])

    def test_the_work_guard_sees_the_command_after_a_value(self):
        Path(self.work, "a.txt").write_text("changed\n", encoding="utf-8")
        for cmd in [f"{v} {RESET}" for v in self.VALUES] + [f"x='$(' {RESET} ')'"]:
            got, _, err = run_hook("work_guard.py", bash(cmd, self.work), env=self.env)
            self.assertEqual(got, 2, f"{cmd!r}: {err.strip()}")
        for v in self.VALUES:
            got, _, err = run_hook("work_guard.py", bash(f"{v} {G} status", self.work), env=self.env)
            self.assertEqual(got, 0, f"{v!r}: {err.strip()}")


if __name__ == "__main__":
    unittest.main()
