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

XA (permission review 2026-12-17, cold review RA): the searcher prints the lines it finds, and those lines
hold the two words, so a program after the pipe that runs its input runs them. The pattern is now blanked
only when every segment after the searcher reads and prints text (head, wc, sort, Select-Object and the
like, with no flag that writes or runs), or when the searcher ends the pipe. Into anything else (python,
perl, sed, awk, xargs, a shell, crontab, ForEach-Object) the line is refused again, as it was before 0850;
the nine W2 pass-tests in SearchPatternPasses now expect that refusal.

YA (permission review 2026-12-17, final review F1): XA still let a writer count as a reader (`tee`,
Out-File, Set-Content, Add-Content) when its file was not runnable by name, and `tee -a .git/hooks/x`,
`tee -a .bashrc` or `tee -a Makefile` write the matched lines where a shell runs them later. A writer is no
longer a reader, and neither is a reader whose output goes to a file (`| head -1 >> ~/.bashrc`): the reader
list holds only programs that read and print. The data-file pass-tests (test_data_file_writers, and the
Out-File line of NamedFormsControls) now expect the refusal. Since fix round YA3 a searcher that writes its
own output to a file (`grep ... > hits.txt`) is refused too, as `| tee hits.txt` is.

Guarded words are built by concatenation so the live hooks do not refuse this file's writes.
Run: python -m unittest test_hooks_push_words
"""
from __future__ import annotations

import base64
import os
import unittest

from test_hooks_shapes import G, U, PushShapeBase

GP = f"{G} {U}"
FORCED = f"{G} {U} -f origin main"
CANNOT_PARSE = "cannot parse"
PS = "PowerShell"


class SearchPatternPasses(PushShapeBase):
    """W2 passed these nine (observation 0850). XA flips each to a refusal: the searcher's output lines hold
    the two words, and the program after the pipe (python, awk, sed, a script, jq, ForEach-Object,
    Group-Object) is not a plain text reader, so the gate cannot tell it does not run them. The class
    name is kept so the flip is visible in the history."""

    def test_bash_grep_into_python(self):  # XA flip: python reads the matched lines
        self.expect(2, [f"grep -rnE '{GP}' . | python x.py"], reason=CANNOT_PARSE)

    def test_bash_grep_into_awk(self):  # XA flip: awk can system() its input
        self.expect(2, [f"grep -n \"{GP}\" a.txt | awk -F: '{{print $1}}'"], reason=CANNOT_PARSE)

    def test_bash_rg_with_glob_into_sed(self):  # XA flip: sed can run its input (the e flag)
        self.expect(2, [f"rg -n '{GP}' -g '*.md' | sed 's/^/  /'"], reason=CANNOT_PARSE)

    def test_bash_grep_file_list_into_script_with_log(self):  # XA flip: a script reads the lines
        self.expect(2, [f"grep -rl \"{GP}\" . | python tools/report.py > out.log"], reason=CANNOT_PARSE)

    def test_bash_fgrep_with_pattern_option_into_jq(self):  # XA flip: jq is not on the reader list
        self.expect(2, [f"fgrep -n -e '{GP} ' a.txt | jq -R ."], reason=CANNOT_PARSE)

    def test_powershell_select_string_into_foreach(self):  # XA flip: a script block reads the matches
        self.expect(2, [f"Select-String -Pattern '{GP}' -Path a.txt | ForEach-Object {{ $_.LineNumber }}"],
                    tool=PS, reason=CANNOT_PARSE)

    def test_powershell_select_string_into_group_object(self):  # XA flip: Group-Object is not on the list
        self.expect(2, [f"Select-String -Pattern '{GP}' -Path *.md | Group-Object Path"], tool=PS,
                    reason=CANNOT_PARSE)

    def test_powershell_positional_select_string_into_python(self):  # XA flip: python reads the matches
        self.expect(2, [f"Select-String '{GP}' a.txt | python x.py"], tool=PS, reason=CANNOT_PARSE)

    def test_powershell_rg_into_python(self):  # XA flip: python reads the matches
        self.expect(2, [f"rg -n '{GP}' . | python x.py"], tool=PS, reason=CANNOT_PARSE)


RUN_STDIN = "import os,sys; os.system(sys.stdin.read())"


class SearchOutputRunRefused(PushShapeBase):
    """XA (cold review RA): the searcher's matched lines piped into a program that can run them. Every
    form here passed (exit 0) on 6d74708, because the pattern was blanked whatever came after the pipe,
    except the three in test_already_refused_controls."""

    def test_review_lines(self):
        self.expect(2, [f"grep '{GP}' notes.txt | python -c \"{RUN_STDIN}\"",
                        f"grep '{GP}' notes.txt | perl -ne 'system $_'",
                        f"grep '{GP}' notes.txt | sed 's/^//e'",
                        f"grep '{GP}' notes.txt | python -",
                        f"grep '{GP}' notes.txt | crontab -"])
        self.expect(2, [f"(sls '{GP}' notes.txt).Line | python -c \"{RUN_STDIN}\""], tool=PS)

    def test_neighbour_runners(self):
        self.expect(2, [f"grep '{GP}' notes.txt | awk '{{system($0)}}'",
                        f"grep '{GP}' notes.txt | node -e \"require('child_process').execSync(require('fs')"
                        f".readFileSync(0, 'utf8'))\"",
                        f"grep '{GP}' notes.txt | ruby -ne 'system $_'",
                        f"grep '{GP}' notes.txt | tee run.sh",
                        f"grep '{GP}' notes.txt | xargs -L1 env",
                        f"grep '{GP}' notes.txt | at now"])

    def test_reader_then_runner(self):
        self.expect(2, [f"grep '{GP}' notes.txt | sort | python -",
                        f"grep '{GP}' notes.txt | head -1 | perl -ne 'system $_'",
                        f"git ls-files | grep '{GP}' | python -",
                        f"grep '{GP}' notes.txt | ./head"])

    def test_already_refused_controls(self):
        """Refused on 6d74708 too (an unknown rg flag, an evaluator on the line); kept as controls."""
        self.expect(2, [f"rg -N '{GP}' notes.txt | python -"])
        self.expect(2, [f"sls '{GP}' notes.txt | ForEach-Object {{ iex $_.Line }}",
                        f"sls '{GP}' notes.txt | % {{ Invoke-Expression $_.Line }}"], tool=PS)

    def test_powershell_runners(self):
        self.expect(2, [f"Select-String '{GP}' notes.txt | Sort-Object {{ iex $_.Line }}",
                        f"Select-String '{GP}' notes.txt | Select-Object -ExpandProperty Line | python -"],
                    tool=PS)


class SearchOutputReadPasses(PushShapeBase):
    """XA controls: the searcher's output read and printed only, alone, into head, wc, sort and uniq, or
    Select-Object, keeps passing, also after a program the gate does not treat as prose (find, git ls-files,
    Get-ChildItem)."""

    def test_bash_readers(self):
        self.expect(0, [f"grep -rn '{GP}' .", f"grep -rn '{GP}' . | wc -l", f"rg -n '{GP}' . | head",
                        f"grep -rh '{GP}' . | sort | uniq -c", f"grep -rn '{GP}' . | cut -d: -f1 | sort -u",
                        f"git ls-files | grep -n '{GP}' | head -5", f"find . -name '*.md' | grep -n '{GP}'",
                        f"git ls-files | grep '{GP}' | sort | uniq -c"])

    def test_searcher_output_to_a_file_refused(self):
        """YA3 flip (verifier ZC Q02): a searcher's own `> file` writes the matched lines like a writer
        after it, whatever the file is named; these five were passes in test_bash_readers,
        test_streams_close_and_null_pass, test_named_forms_pass and test_feeders_pass (two)."""
        self.expect(2, [f"find . | grep '{GP}' > hits.txt", f"grep -h '{FORCED}' notes.md > hits.txt",
                        f"grep -E \"{GP}|force\" a.txt > hits.txt",
                        f"git ls-files | xargs -I{{}} grep -n '{GP}' {{}} > hits.txt",
                        f"git ls-files | xargs grep -n '{GP}' > hits.txt"], reason=CANNOT_PARSE)

    def test_powershell_readers(self):
        self.expect(0, [f"Select-String '{GP}' a.txt | Select-Object -First 5",
                        f"Select-String '{GP}' a.txt | Measure-Object",
                        f"Get-ChildItem -Recurse | Select-String '{GP}' | Select-Object -First 5",
                        f"Get-ChildItem -Recurse | Select-String '{GP}' | Format-Table -AutoSize"], tool=PS)

    def test_data_file_writers(self):  # YA flip: a writer is not a reader, whatever its file is named
        self.expect(2, [f"git ls-files | grep -n '{GP}' | tee hits.txt",
                        f"git ls-files | grep -n '{GP}' | tee -a hits.txt | wc -l"], reason=CANNOT_PARSE)
        self.expect(2, [f"Get-ChildItem -Recurse | Select-String '{GP}' | Out-File hits.txt",
                        f"Get-ChildItem -Recurse | Select-String '{GP}' | Set-Content hits.txt"], tool=PS,
                    reason=CANNOT_PARSE)

    def test_reader_output_to_null_or_a_stream(self):
        self.expect(0, [f"grep -rn '{GP}' . | wc -l 2>&1", f"grep -rn '{GP}' . | sort > /dev/null",
                        f"grep -rn '{GP}' . | head -3 2>/dev/null"])
        self.expect(0, [f"Select-String '{GP}' a.txt | Measure-Object 2>&1"], tool=PS)


class SearchOutputWriterRefused(PushShapeBase):
    """YA (final review F1): the matched lines written to a file by a program after the pipe. Every line
    here passed on f0ce06f (tee, Out-File, Set-Content and Add-Content to a file not runnable by name, or a
    reader whose output went to a file); each file can be run later (a hook, an rc file, a Makefile) or is
    a writer the gate does not read (sponge, dd)."""

    def test_tee_and_redirects(self):
        self.expect(2, [f"grep -h '{FORCED}' notes.md | tee -a .{G}/hooks/post-commit",
                        f"grep -h '{FORCED}' notes.md | tee -a .bashrc",
                        f"grep -h '{FORCED}' notes.md | tee -a Makefile",
                        f"grep -h '{FORCED}' notes.md | tee run.sh:x",
                        f"grep -h '{FORCED}' notes.md | tee /proc/self/fd/1",
                        f"grep -h '{FORCED}' notes.md | head -1 >> ~/.bashrc",
                        f"grep -h '{FORCED}' notes.md | cat >> .{G}/hooks/post-commit",
                        f"grep -h '{FORCED}' notes.md | sort > notes.txt",
                        f"grep -h '{FORCED}' notes.md | sponge Makefile",
                        f"grep -h '{FORCED}' notes.md | dd of=Makefile"], reason=CANNOT_PARSE)

    def test_powershell_writers(self):
        self.expect(2, [f"sls -Raw '{FORCED}' notes.md | tee -a .{G}\\hooks\\pre-commit",
                        f"sls -Raw '{FORCED}' notes.md | Out-File hits.txt",
                        f"sls -Raw '{FORCED}' notes.md | Add-Content hits.txt",
                        f"sls -Raw '{FORCED}' notes.md | Tee-Object -FilePath hits.txt",
                        f"sls -Raw '{FORCED}' notes.md | Select-Object -First 1 > hits.txt"], tool=PS,
                    reason=CANNOT_PARSE)


class AmpersandRedirectRefused(PushShapeBase):
    """YA2 (verifier ZA, N01-N16): in bash `>&word`, `1>&word`, `&>word` and `&>>word` write to the file
    `word`. Each `>&` line passed on cff3eee, because a target that began with `&` was always read as a
    stream; only a digit or `-` after `>&` names a stream or a close."""

    def test_amp_file_targets(self):
        self.expect(2, [f"grep -h '{FORCED}' notes.md | head >& .{G}/hooks/pre-commit",
                        f"grep -h '{FORCED}' notes.md | head >&.bashrc",
                        f"grep -h '{FORCED}' notes.md | cat >& ~/.bashrc",
                        f"grep -h '{FORCED}' notes.md | head 1>&.bashrc",
                        f"grep -h '{FORCED}' notes.md | sort | cat >&Makefile",
                        f"grep -h '{FORCED}' notes.md | head &>.bashrc",
                        f"grep -h '{FORCED}' notes.md | head &>> .bashrc"], reason=CANNOT_PARSE)


class AmpersandRedirectControls(PushShapeBase):
    """YA2 controls: a stream, a close or a null target after the reader keeps passing."""

    def test_streams_close_and_null_pass(self):
        self.expect(0, [f"grep -h '{FORCED}' notes.md | head 2>&1",
                        f"grep -h '{FORCED}' notes.md | head >&2",
                        f"grep -h '{FORCED}' notes.md | head 1>&2",
                        f"grep -h '{FORCED}' notes.md | head >&-",
                        f"grep -h '{FORCED}' notes.md | head > /dev/null 2>&1",
                        f"grep -h '{FORCED}' notes.md | head &>/dev/null",
                        f"grep -h '{FORCED}' notes.md | head >& /dev/null",
                        f"grep -h '{FORCED}' notes.md | head > nul"])
        self.expect(0, [f"Select-String '{FORCED}' a.txt | Measure-Object 2>&1"], tool=PS)

    def test_output_to_file_decides_each_target(self):
        """The rule itself: `$null` is a null target here, though a reader segment holding `$` is refused
        for its variable before this rule is asked."""
        import importlib.util
        from pathlib import Path
        spec = importlib.util.spec_from_file_location(
            "push_gate_amp", Path(__file__).resolve().parent / "hooks" / "push_gate.py")
        g = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(g)
        for seg in ("head 2>&1", "head >&2", "head 1>&2", "head >&-", "head 2>&1-", "head >& 2",
                    "head > /dev/null", "head > $null", "head > nul", "head &>/dev/null", "head >& /dev/null"):
            with self.subTest(seg=seg):
                self.assertFalse(g.output_to_file(seg))
        for seg in ("head >& x.sh", "head >&.bashrc", "head 1>&.bashrc", "head >&2x", "head >&-x",
                    "head &>x.sh", "head &>> x.sh", "head > hits.txt", "head >& nul.sh", "head >&"):
            with self.subTest(seg=seg):
                self.assertTrue(g.output_to_file(seg))


class NamedFormsControls(PushShapeBase):
    """Controls, passing before and after: the forms the brief names that the gate already reads
    (`git stash push`, a file name, a commit message, a pattern piped only into printers)."""

    def test_named_forms_pass(self):
        self.expect(0, [f"{G} stash {U} -m wip", f"{G} stash {U} -m wip && {G} status",
                        f"python -m unittest test_hooks_{U}_fp > out.log 2>&1",
                        f"{G} commit -m 'gate: narrow the {GP} words'",
                        f"cat \"$F\" | grep {U}"])
        self.expect(0, [f"{G} stash {U} -m wip", f"{G} commit -m \"gate: narrow the {GP} words\""], tool=PS)

    def test_searcher_into_a_writer_refused(self):  # YA flip: was a pass in test_named_forms_pass
        self.expect(2, [f"Select-String -Pattern '{GP}' -Path a.txt | Out-File hits.txt"], tool=PS,
                    reason=CANNOT_PARSE)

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
                        "echo a.txt | xargs -I{} git add {}",
                        "ls | parallel wc -l {}"])

    def test_quoted_search_globs_before_a_feeder_pass(self):
        """A6b-05: a quoted search glob on an xargs line was read as a command word, and `*` can match any
        program name. No shell expands a quoted word."""
        self.expect(0, ["find . -name '*.py' -not -path '*/__pycache__/*' -print0 | xargs -0 cat",
                        f"{G} ls-files 'packs/*' 'mods/*' 'tools/*' | grep -v x | xargs wc -l",
                        "find . -name '*' | xargs cat", "rg --files -g 'src/*' | xargs wc -l"])

    def test_a_glob_that_can_name_the_push_program_is_still_refused(self):
        core = f"/usr/lib/{G}-core/"
        self.expect(2, [f"{G}-p?sh origin main", f"{core}{G}-p?sh origin main", f"{core}*", "/* x */",
                        f"{G}-p?sh", "???-????", "$D/*", f"* {U} origin main",
                        "/*", "./*", "../*", "bin/../*", "C:" + "/x/*", "~/x/*", f"x/{G}-core/*", "bin/*", "*",
                        "find . -name '*' | xargs cat; *", "find . -name 'bin/*' | xargs cat && bin/*",
                        "ls | xargs sh -c 'bin/*'", "ls | xargs -I{} bash -c '*'", "eval 'bin/*' | xargs cat",
                        f"find . -path '/usr/lib/{G}-core/*' | xargs cat"])


class SubtreePushRefused(PushShapeBase):
    """A6b-20: `subtree push` sends a commit made at run time, so no range or CI stamp can be read for it."""

    def test_subtree_push_is_refused(self):
        sub = f"{G} subtree {U}"
        self.expect(2, [f"{sub} --prefix=site origin pages", f"{sub} -P site origin pages",
                        f"{G} subtree --prefix site {U} origin pages", f"{G} subtree -P site -q {U} origin pages",
                        f"{G} -C . subtree {U} --prefix site origin pages",
                        f"{G} config alias.st 'subtree {U}' && {G} st --prefix site origin pages"])

    def test_the_other_subtree_verbs_pass(self):
        self.expect(0, [f"{G} subtree split --prefix=site -b pages", f"{G} subtree add --prefix=lib up main",
                        f"{G} subtree pull --prefix {U} up main", f"{G} subtree merge -P lib up/main",
                        f"{G} subtree split -P site -b {U}"])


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


class VersionPrintBesideAScript(PushShapeBase):
    """Observation 0392: `python --version` runs nothing, and what the line has read before it still counts: a
    script fed to a shell in the same line is read."""

    def setUp(self):
        super().setUp()
        for name, body in (("x.sh", FORCED), ("n.md", "notes")):
            with open(os.path.join(self.work, name), "w", encoding="utf-8") as fh:
                fh.write(body + "\n")

    def test_a_script_fed_to_a_shell_past_a_version_print_is_refused(self):
        for show in ("python --version", "py -V", "node --version"):
            self.expect(2, [f"{{ cat x.sh; {show}; }} | bash", f"(cat x.sh; {show}) | bash",
                            f"for i in 1; do cat x.sh; {show}; done | bash", f"cat x.sh | {{ {show}; bash; }}",
                            f"{{ {show}; cat x.sh; }} | bash", f"cat n.md; {show}; cat x.sh | bash"])
        self.expect(2, ["(Get-Content x.sh; python --version) | iex", "& { Get-Content x.sh; py -V } | iex"], tool=PS)


class PowerShellFileLoop(PushShapeBase):
    """Observation 0392: a foreach over written-out file names that only reads each file. The word stands
    in a file name, and no word of the line can become a program."""

    FILES = f"'references/hooks.md','scripts/hooks/{U}_gate.py'"

    def loop(self, body, files=None, head="foreach($f in "):
        return f"{head}{files or self.FILES}){{ {body} }}"

    def test_a_loop_that_only_reads_passes(self):
        self.expect(0, [self.loop(b) for b in (
            f"{G} show HEAD:$f", f'{G} show "HEAD:$f" | Measure-Object -Line', "Get-Content $f",
            f'"== $f"; {G} show HEAD:$f', f"Get-Content -Path $f -TotalCount 5; {G} show HEAD~2:$f",
            "Select-String -Pattern 'def main' -Path $f | Select-Object -First 3")], tool=PS)
        self.expect(0, [self.loop(f"{G} show HEAD:$f", head="foreach ($f in "),
                        f"foreach($f in @({self.FILES})) {{\n  {G} show HEAD:$f\n  Get-Content $f\n}}"], tool=PS)

    def test_a_loop_that_runs_the_file_is_refused(self):
        for head in ("foreach($f in ", "foreach ($f in "):
            self.expect(2, [self.loop(b, head=head) for b in (
                "& $f", ". $f", '. "$f"', f"{G} $f", f"{G} show HEAD:$f; & $f", f"{G} show HEAD:$f; . $f",
                f"{G} show HEAD:$f; {G} $f", f"{G} show HEAD:$f | iex")], tool=PS)

    def test_a_list_element_that_is_a_command_is_refused(self):
        self.expect(2, [self.loop(f"{G} show HEAD:$f", files=f) for f in (
            f"'{U}','a.py'", f"'{G} {U}','a.py'", f"'a.py','{G} {U} -f origin main'", f"$x,'{U}_gate.py'",
            f"'{U}_gate.py',(Get-Content a.txt)")], tool=PS)

    def test_a_variable_set_again_is_refused(self):
        self.expect(2, [self.loop(b) for b in (
            f"$f = '{U}'; {G} show HEAD:$f", f"{G} show HEAD:$f; $f = '{U}'; {G} $f")]
            + [f"$f = '{U}'; " + self.loop(f"{G} show HEAD:$f"), self.loop(f"{G} show HEAD:$f") + f"; {G} $f"], tool=PS)

    def test_a_body_with_more_than_readers_is_refused(self):
        self.expect(2, [self.loop(b) for b in (
            f"{G} show HEAD:$f > $f.ps1", f"{G} show $(iex $f)", f"{G} show HEAD:$f | ForEach-Object {{ & $_ }}",
            f"{G} -c alias.show=x show HEAD:$f", "python $f", f"{G} show --output=$f HEAD:$f",
            f'"== \u201d; & $f "; {G} show HEAD:$f', f"Get-Content $f\r& $f", f"{G} show HEAD:$x")], tool=PS)

    def test_the_same_text_in_bash_keeps_the_refusal(self):
        self.expect(2, [self.loop(f"{G} show HEAD:$f")])


if __name__ == "__main__":
    unittest.main()
