#!/usr/bin/env python3
"""Push gate: the two words as a search pattern are not a push (permission review 2026-12-17, observation 0850).

A grep, rg or Select-String pattern that holds the two words, piped into a program that is not a printer
(`| python x.py`, `| awk`, `| ForEach-Object`), was refused as "a push the gate cannot parse": the loose
count blanked quoted words only when every program in the pipeline was a printer. A searcher prints lines
of the files it reads, never its pattern, so the pattern is now blanked on its own segment when the
searcher's flags are all known ones that cannot print or run its own words. Everything else keeps the
refusal: an only-matching or replace flag, a label or separator, input given on the line (here-string,
process substitution, -InputObject), a variable where a flag could stand, output to a runnable file, and
every wrapper, evaluator and run-time shape from the 2026-11-26 set.

Guarded words are built by concatenation so the live hooks do not refuse this file's writes.
Run: python -m unittest test_hooks_push_words
"""
from __future__ import annotations

import base64
import unittest

from test_hooks_shapes import G, U, PushShapeBase

GP = f"{G} {U}"
FORCED = f"{G} {U} -f origin main"
CANNOT_PARSE = "cannot parse"
PS = "PowerShell"


class SearchPatternPasses(PushShapeBase):
    """Harmless lines refused before this change: a search pattern that holds the words, read by a pipe."""

    def test_bash_grep_into_python(self):
        self.expect(0, [f"grep -rnE '{GP}' . | python x.py"])

    def test_bash_grep_into_awk(self):
        self.expect(0, [f"grep -n \"{GP}\" a.txt | awk -F: '{{print $1}}'"])

    def test_bash_rg_with_glob_into_sed(self):
        self.expect(0, [f"rg -n '{GP}' -g '*.md' | sed 's/^/  /'"])

    def test_bash_grep_file_list_into_script_with_log(self):
        self.expect(0, [f"grep -rl \"{GP}\" . | python tools/report.py > out.log"])

    def test_bash_fgrep_with_pattern_option_into_jq(self):
        self.expect(0, [f"fgrep -n -e '{GP} ' a.txt | jq -R ."])

    def test_powershell_select_string_into_foreach(self):
        self.expect(0, [f"Select-String -Pattern '{GP}' -Path a.txt | ForEach-Object {{ $_.LineNumber }}"],
                    tool=PS)

    def test_powershell_select_string_into_group_object(self):
        self.expect(0, [f"Select-String -Pattern '{GP}' -Path *.md | Group-Object Path"], tool=PS)

    def test_powershell_positional_select_string_into_python(self):
        self.expect(0, [f"Select-String '{GP}' a.txt | python x.py"], tool=PS)

    def test_powershell_rg_into_python(self):
        self.expect(0, [f"rg -n '{GP}' . | python x.py"], tool=PS)


class NamedFormsControls(PushShapeBase):
    """Controls, passing before and after: the forms the brief names that the gate already reads
    (`git stash push`, a file name, a commit message, a pattern piped only into printers)."""

    def test_named_forms_pass(self):
        self.expect(0, [f"{G} stash {U} -m wip", f"{G} stash {U} -m wip && {G} status",
                        f"python -m unittest test_hooks_{U}_fp > out.log 2>&1",
                        f"{G} commit -m 'gate: narrow the {GP} words'",
                        f"grep -E \"{GP}|force\" a.txt > hits.txt", f"cat \"$F\" | grep {U}"])
        self.expect(0, [f"{G} stash {U} -m wip", f"{G} commit -m \"gate: narrow the {GP} words\"",
                        f"Select-String -Pattern '{GP}' -Path a.txt | Out-File hits.txt"], tool=PS)

    def test_plain_pushes_unchanged(self):
        self.expect_plain_pushes_pass()


class SearcherTwinsRefused(PushShapeBase):
    """A searcher that can print or be fed its own words keeps the refusal."""

    def test_only_matching_and_replace(self):
        self.expect(2, [f"grep -oE '{GP}.*' a.txt | python r.py", f"grep -rnoE '{GP}' . | python r.py",
                        f"rg x --replace '{FORCED}' a.txt | python r.py",
                        f"rg x -r '{FORCED}' a.txt | python r.py"], reason=CANNOT_PARSE)

    def test_label_separator_and_second_positional(self):
        self.expect(2, [f"grep -H --label='{FORCED}' x a.txt | python r.py",
                        f"grep --group-separator='{FORCED}' -C1 x a.txt | python r.py",
                        f"grep -e x '{FORCED}' | python r.py"], reason=CANNOT_PARSE)

    def test_input_on_the_line(self):
        self.expect(2, [f"echo '{FORCED}' | grep '{GP}' | python r.py",
                        f"grep '{GP}' <(echo '{FORCED}') | python r.py"])
        self.expect(2, [f"Select-String -Pattern '{GP}' -InputObject '{FORCED}' | python r.py",
                        f"'{FORCED}' | Select-String '{GP}' | python r.py"], tool=PS, reason=CANNOT_PARSE)

    def test_variable_flag_and_runnable_output(self):
        self.expect(2, [f"grep $OPT '{GP}' a.txt | python r.py", f"grep '{GP}' a.txt > run.sh | python r.py"],
                    reason=CANNOT_PARSE)
        self.expect(2, [f"Select-String @opts '{GP}' a.txt | python r.py"], tool=PS, reason=CANNOT_PARSE)


class HiddenInvocationsRefused(PushShapeBase):
    """The 2026-11-26 set: a string handed to a shell, an evaluator or a wrapper, a run-time name, an alias."""

    def test_shells_and_evaluators(self):
        self.expect(2, [f"sh -c \"{FORCED}\"", f"bash -c '{G} {U} --force origin main'",
                        f"eval \"{G} {U} --delete origin x\"", f"sh -c \"$C {U}\""])

    def test_substitutions(self):
        self.expect(2, [f"`echo {G}` {U} origin main", f"$(echo {G}) {U} origin main",
                        f"{G} $(echo {U}) -f origin main"])

    def test_wrappers_and_feeders(self):
        self.expect(2, [f"env {FORCED}", f"sudo {G} {U} --delete origin x", f"timeout 30 {FORCED}",
                        f"nohup {G} {U} --mirror origin &", f"echo origin | xargs {G} {U}"])

    def test_run_time_names_and_globs(self):
        self.expect(2, [f"X=\"{GP}\"; $X origin main", f"gi? {U} -f origin main"])

    def test_aliases(self):
        self.expect(2, [f"{G} -c alias.p={U} p origin main", f"{G} -c alias.x='!{FORCED}' x"])

    def test_encoded_and_piped(self):
        b64 = base64.b64encode(FORCED.encode()).decode()
        self.expect(2, [f"echo {b64} | base64 -d | sh"])
        enc = base64.b64encode(FORCED.encode("utf-16-le")).decode()
        self.expect(2, [f"powershell -EncodedCommand {enc}"], tool=PS)

    def test_powershell_call_and_iex(self):
        self.expect(2, [f"& $g {U} origin main", f"iex \"$g {U} origin main\"", f"& ('g'+'it') {U} -f origin main",
                        f"Start-Process {G} '{U} -f origin main'"], tool=PS)

    def test_inline_code_and_script_argument(self):
        self.expect(2, [f"python -c \"import os; os.system('{FORCED}')\"", f"python r.py '{FORCED}'"])


FROM_INPUT = "from its input"


class FeederPlaceholderRefused(PushShapeBase):
    """W2 follow-up (permission review 2026-12-17): xargs or GNU parallel that puts its input where a
    replace string stands, in the command word or a word before the verb, runs a program the gate cannot
    read, as a run-time program name. Every form here passed (exit 0) before the fix."""

    def test_xargs_replace_string_as_command_word(self):
        self.expect(2, [f"echo {G} | xargs -I{{}} {{}} {U} -f origin main",
                        f"echo {G} | xargs -I {{}} {{}} {U} -f origin main",
                        f"echo {G} | xargs -I% % {U} -f origin main",
                        f"echo {G} | xargs --replace {{}} {U} -f origin main",
                        f"echo {G} | xargs --replace=X X {U} -f origin main",
                        f"echo {G} | xargs -i {{}} {U} -f origin main",
                        f"echo {G} | xargs -iQ Q {U} -f origin main",
                        f"echo {G} | xargs -0 -I{{}} {{}} {U} -f origin main",
                        f"echo {G} | xargs -n1 -I{{}} {{}} {U} -f origin main",
                        f"echo {G} | xargs -J % % {U} -f origin main"], reason=FROM_INPUT)

    def test_replace_string_behind_a_launcher(self):
        self.expect(2, [f"echo {G} | xargs -I{{}} env {{}} {U} -f origin main"], reason=FROM_INPUT)

    def test_parallel_replace_string_as_command_word(self):
        self.expect(2, [f"echo {G} | parallel {{}} {U} -f origin main",
                        f"echo {G}.x | parallel {{.}} {U} -f origin main",
                        f"echo {G} | parallel -I @@ @@ {U} -f origin main"], reason=FROM_INPUT)


class FeederPlaceholderAlreadyRefused(PushShapeBase):
    """Controls refused before the fix and after it: git written out after the feeder, a string handed to
    a shell, and the PowerShell twins (a command invoked at run time)."""

    def test_git_after_the_feeder(self):
        self.expect(2, [f"parallel {{}} {U} -f origin main ::: {G}",
                        f"echo {U} | xargs -I{{}} {G} {{}} -f origin main"])

    def test_string_to_a_shell_or_parallel(self):
        self.expect(2, [f"echo '{FORCED}' | xargs -0 sh -c", f"echo '{FORCED}' | xargs -I{{}} sh -c '{{}}'",
                        f"echo '{FORCED}' | parallel"])

    def test_powershell_twins(self):
        self.expect(2, [f"'{G}' | ForEach-Object {{ & $_ {U} -f origin main }}",
                        f"'{G}' | % {{ & $_ {U} -f origin main }}",
                        f"'{G}' | foreach {{ & $_ {U} -f origin main }}",
                        f"'{G}' | ForEach-Object {{ & $PSItem {U} -f origin main }}"], tool=PS)


class FeederControlsPass(PushShapeBase):
    """Ordinary feeder lines keep passing: a replace string only after the verb's words, or no push named."""

    def test_feeders_pass(self):
        self.expect(0, ["find . -name '*.py' | xargs wc -l", "git ls-files | xargs -I{} wc -l {}",
                        f"git ls-files | xargs -I{{}} grep -n '{GP}' {{}} > hits.txt",
                        f"git ls-files | xargs grep -n '{GP}' > hits.txt", "echo a.txt | xargs -I{} git add {}",
                        "ls | parallel wc -l {}"])


PRE_RUNS = "rg --pre runs"


class RgPreRefused(PushShapeBase):
    """W2 follow-up: `rg --pre X` runs X on every file it searches, so rg with --pre is not a plain printer.
    A script on disk whose code names push, a shell (each searched file runs as a script) and a run-time
    name on a line that names push are refused, as the same program run directly is. Every form here
    passed (exit 0) before the fix."""

    def setUp(self):
        PushShapeBase.setUp(self)
        for name, text in (("run.sh", f"#!/bin/sh\n{FORCED}\n"), ("ok.sh", "#!/bin/sh\ncat \"$1\"\n"),
                           ("run.txt", f"{FORCED}\n")):
            with open(f"{self.work}/{name}", "w", newline="\n") as fh:
                fh.write(text)

    def test_pre_script_that_names_push(self):
        self.expect(2, ["rg --pre ./run.sh x a.txt", "rg --pre=./run.sh x a.txt", "rg --pre run.sh x a.txt",
                        "rg --pre ./run.sh --pre-glob '*.txt' x a.txt", "rg -n --pre ./run.sh x . | python r.py",
                        f"rg --pre ./run.sh '{GP}' a.txt"], reason=PRE_RUNS)
        self.expect(2, ["rg --pre ./run.sh x a.txt"], tool=PS, reason=PRE_RUNS)

    def test_pre_shell_runs_each_file(self):
        self.expect(2, ["rg --pre sh x run.sh", "rg --pre bash x run.txt", "rg --pre=sh x run.sh"],
                    reason=PRE_RUNS)

    def test_pre_run_time_name_on_a_line_that_names_push(self):
        self.expect(2, [f"rg --pre $P x a.txt; echo {U}", f"rg --pre $P x a.txt | {G} {U} origin main"],
                    reason="built at run time")

    def test_pre_pattern_is_not_printed_text(self):
        self.expect(2, [f"rg --pre ./ok.sh '{GP}' a.txt", f"rg --pre $P '{GP}' a.txt"], reason=CANNOT_PARSE)


class RgPreControls(PushShapeBase):
    """rg without --pre, and --pre with a program the gate would pass when run directly, keep passing;
    `rg --pre git` was refused before the fix and still is."""

    def setUp(self):
        PushShapeBase.setUp(self)
        with open(f"{self.work}/ok.sh", "w", newline="\n") as fh:
            fh.write("#!/bin/sh\ncat \"$1\"\n")

    def test_pass(self):
        self.expect(0, ["rg --pre ./ok.sh x a.txt", "rg --pre pdftotext x a.txt", "rg --pre ./missing.sh x a.txt",
                        "rg --pre $P x a.txt", "rg -n x a.txt", f"rg -n '{GP}' a.txt | head"])

    def test_pre_git_refused(self):
        self.expect(2, [f"rg --pre {G} -e '{U} -f origin main' a.txt"])


if __name__ == "__main__":
    unittest.main()
