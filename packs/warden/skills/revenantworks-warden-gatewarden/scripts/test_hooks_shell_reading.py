#!/usr/bin/env python3
"""The hooks read a line as its own shell does (found 2026-12-24 with random lines; bash and PowerShell's
own parser were the judges).

Plain quote counting took one odd quote that is only text (in a comment, behind an escape, in a here-string
or a heredoc body) for an open quote, and every hook then read the commands behind it as quoted words.
hooklib.shell_reading walks the text by the shell's rules, and where plain counting splits the line at other
places each hook reads it both ways. ODD holds the lines: the guarded command X stands where the shell runs
it. TEXT holds twins in which the same words are only text and must pass.

Guarded words are built by concatenation so the live hooks do not refuse this file's writes.
Run: python -m unittest test_hooks_shell_reading
"""
from __future__ import annotations

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

from _scratch import force_rmtree
from test_hooks_shapes import G, U, PushShapeBase, bash, run_hook, run_hook_process

sys.path.insert(0, str(Path(__file__).resolve().parent / "hooks"))
import hooklib as hl  # noqa: E402

PS = "PowerShell"
PY = "py" + "thon"
ENTRY = "Zorvexa"  # a made-up names-list entry, never a real one

# (tool, what stands before X, what stands behind it)
ODD = [
    ("Bash", 'echo "a\\" # b"; ', ""),
    ("Bash", 'echo "$(echo "a # b")"; ', ""),
    ("Bash", 'echo "`echo "a # b"`"; ', ""),
    ("Bash", 'echo "${x:-"a # b"}"; ', ""),
    ("Bash", "echo $'it\\'s # b'; ", ""),
    ("Bash", "echo it\\'s 'a # b'; ", ""),
    ("Bash", "echo ${x: #a}; ", ""),
    ("Bash", "# look in data\\\n", ""),
    ("Bash", "ls  # look in data\\\n", ""),
    ("Bash", "cat <<'EOF' > a.txt\ndata\\\nEOF\n", ""),
    ("Bash", "cat <<'EOF'\ndon't\nEOF\n", "\necho 'x'"),
    ("Bash", "cat <<EOF\nthe \"word\nEOF\n", '\necho "x"'),
    ("Bash", "echo it\\'s; ", "; echo 'x'"),
    ("Bash", 'echo "a\\""; ', '; echo "x"'),
    ("Bash", "echo a # don't\n", "\necho b # don't"),
    ("Bash", 'echo "$(echo "it\'s")"; ', "; echo 'x'"),
    ("Bash", 'echo "${x:-it\'s}"; ', "; echo 'x'"),
    ("Bash", G + ' commit -m "$(cat <<\'EOF\'\nfix: don\'t break\nEOF\n)"; ', "; echo 'x'"),
    ("Bash", "echo \"<<'EOF'\"\n", "\nEOF"),
    ("Bash", "echo '<<EOF'\n", "\nEOF"),
    ("Bash", "cat a.txt # <<'EOF'\n", "\nEOF"),
    (PS, 'Write-Host "a`" # b"; ', ""),
    (PS, 'Write-Host "$(Write-Output "a # b")"; ', ""),
    (PS, "Write-Host it`'s 'a # b'; ", ""),
    (PS, "cd data\\\n", ""),
    (PS, "Copy-Item a.txt data\\\r\n", ""),
    (PS, "# look in data\\\n", ""),
    (PS, "Write-Host a # see `\n", ""),
    (PS, "$m = @'\ndon't\n'@\n", "\nWrite-Host 'x'"),
    (PS, '$m = @"\nthe "word\n"@\n', '\nWrite-Host "x"'),
    (PS, "Write-Host it`'s; ", "; Write-Host 'x'"),
    (PS, "Write-Host \u201cdon't\u201d; ", "; Write-Host 'x'"),
    (PS, 'Write-Host "don\u2019t"; ', "; Write-Host 'x'"),
    (PS, "<# don't #> ", "; Write-Host 'x'"),
    (PS, "Write-Host a # don't\n", "\nWrite-Host b # don't"),
    (PS, "cmd /c echo --% don't\n", "\nWrite-Host 'x'"),
    # an end word that is no plain name, on a line whose comment holds an apostrophe (audit REV31-01)
    ("Bash", "cat <<END! # it's\nEND!\n", " # don't"),
    ("Bash", "cat <<E:F # it's\na\nE:F\n", " # don't"),
    ("Bash", "cat <<\\%% # it's\n%%\n", " # don't"),
    ("Bash", "cat <<$'E' # it's\nE\n", " # don't"),
    ("Bash", "cat <<\"a\\\"b\" # it's\na\"b\n", " # don't"),
    ("Bash", "cat <<END! # it's\nEND!\n", "\necho 'done'"),
    ("Bash", "cat <<-E:F # it's\na\n\tE:F\n", ""),
    # a backslash at a line's end in a text PowerShell runs (audit REV31-02)
    (PS, "iex 'cd data\\\n", "'"),
    (PS, "Invoke-Expression \"cd data\\\n", '"'),
    (PS, "& ([scriptblock]::Create('cd data\\\n", "'))"),
    (PS, "$s = @'\ncd data\\\n", "\n'@\niex $s"),
    # a comment right behind a bracket or a quote (audit REV31-05)
    ("Bash", "(echo a)# don't\n", " # don't"),
    (PS, "# \\\n(echo a)# don't\n", " # don't"),
    (PS, "if ($a) { ls }# don't\n", " # don't"),
    (PS, "$a = $b[1]# don't\n", " # don't"),
    (PS, "Write-Host 'a'# don't\n", " # don't"),
    (PS, "$a =# don't\n1\n", " # don't"),
    (PS, "Write-Host a=#c; ", ""),
    # a `#` that is part of a pattern (audit REV33-01)
    ("Bash", "[[ $a =~ ^( |#) ]] || ", ""),
    ("Bash", "[[ $a =~ ^(#|a) ]] && ", ""),
    ("Bash", "[[ $a =~ ^(a|#) ]]; ", ""),
    ("Bash", "[[ $a == @(#*|b) ]] && ", ""),
    ("Bash", "[[ $a == @(b|#*) ]] && ", ""),
    ("Bash", "echo a@(#|b); ", ""),
    # a lone carriage return ends a PowerShell line (audit REV33-08)
    (PS, "ls # a\r", ""),
    (PS, "ls # don't\r", " # don't"),
]
# The same words, only printed, stored or commented.
TEXT = [
    ("Bash", 'echo "it\'s; ', "\"; echo 'x'"),
    ("Bash", "echo x # don't run ", ""),
    ("Bash", "echo \"it's\" 'a # b; ", "'"),
    ("Bash", G + " commit -F - <<'EOF'\nfix: don't say\n", "\nEOF"),
    (PS, 'Write-Host "it\'s; ', "\"; Write-Host 'x'"),
    (PS, "Write-Host x # don't run ", ""),
    (PS, "Write-Host 'a # b; ", "'"),
]
# A text a shell runs, with X on its second line and the line end written as an escape (audit REV31-06, REV31-07).
DECODED = [("Bash", before + "true\\n", behind) for before, behind in [
    ("bash -c $'", "'"), ("sh -c $'", "'"), ("bash -lc $'", "'"), ("timeout 60 bash -c $'", "'"), ("eval $'", "'"),
    ("bash -c \"$(printf '", "')\""), ("echo it\\'s; bash -c $'", "'; echo 'x'"),
    ("bash -c 'bash -c $'\"'\"'", "'\"'\"''")]] + [
    ("Bash", "bash -c \"eval \\$'true\\\\n", "'\""), ("Bash", "eval \"bash -c \\$'true\\\\n", "'\"")]


class ShellReading(unittest.TestCase):
    """hooklib's walk over the text, piece by piece."""

    def test_where_a_comment_starts(self):
        for ps, text, want in [
                (False, "echo a # b", [7]), (False, "echo a#b", []), (False, "echo '# b' # c", [11]),
                (False, 'echo "$(echo "a # b")" # c', [23]), (False, 'echo "a\\" # b" # c', [15]),
                (False, "echo \\# a", []), (False, "echo ${#x} ${x# a} # c", [19]),
                (False, "cat <<'E'\n# a\nE\n# c", [16]), (False, "case x in x) echo a;; esac # c", [27]),
                (False, "echo $(( 1 # 2 ))", [11]),  # not sure what the shell makes of it: a comment for both
                (True, "echo a # b", [7]), (True, "echo a`# b", []), (True, 'echo "a`" # b" # c', [15]),
                (True, "$m = @'\n# a\n'@\n# c", [15]), (True, "<# a # b #> x # c", [14]),
                (False, "(echo a)#b", [8]), (False, "echo $(echo a)#b", []), (False, "echo 'a'#b", []), (False, "a=(#b\n)", [3]),
                (False, "[[ a =~ ^(#|x) ]] # c", [18]), (False, "[[ a =~ ^(x| #) ]] # c", [19]), (False, "[[ a == @(#*|x) ]] # c", [19]),
                (False, "echo @(#|x) !(x|#) # c", [19]), (False, "[[ a || (b == c) ]]; (a) # c", [25]),
                (True, "(echo a)#b", [8]), (True, "{ a }#b", [5]), (True, "$a[1]#b", [5]), (True, "a 1,#b", [4]),
                (True, "$a =#b", [4]), (True, "a 'b'#c", [5]), (True, "a \"b\"#c", [5]), (True, "a b=#c", []), (True, "a \"b\"c#d", []),
                (True, "a # b\r# c", [2, 6])]:
            with self.subTest(ps=ps, text=text):
                self.assertEqual(sorted(hl.comment_starts(text, ps)), want)

    def test_which_lines_join(self):
        same = [(False, "echo a # b\\\nx"), (False, "cat <<'E'\na\\\nE\nx"), (True, "cd data\\\nx"),
                (True, "echo a # b `\nx"), (True, "$m = @'\na `\n'@\nx"), (False, "echo a\\\\\nx"), (True, "echo a``\nx"),
                (True, "iex 'cd a\\\nx'"), (True, "[scriptblock]::Create(\"cd a\\\nx\")"), (True, "$s = @'\ncd a\\\nx\n'@\niex $s")]
        for ps, text in same:
            with self.subTest(ps=ps, text=text):
                self.assertEqual(hl.join_lines(text, ps), text)
        for ps, text, want in [
                (False, "echo a \\\n  b", "echo a   b"), (False, 'echo "a\\\nb"', 'echo "ab"'),
                (False, "cat <<E\na\\\nb\nE", "cat <<E\nab\nE"), (False, "echo a \\\r\nb", "echo a b"),
                (False, "# a\\\necho b \\\nc", "# a\\\necho b c"), (True, "echo a `\n  b", "echo a   b"),
                (True, "bash -c \"a \\\n b\"", 'bash -c "a  b"'), (True, "echo a # b `\necho c `\nd", "echo a # b `\necho c d"),
                (True, "wsl sh -c 'a \\\nb'", "wsl sh -c 'a b'"), (True, "a # b\rc", "a # b\nc")]:
            with self.subTest(ps=ps, text=text):
                self.assertEqual(hl.join_lines(text, ps), want)

    def test_the_calm_text(self):
        for ps, text, want in [
                (False, "echo it\\'s; a; echo 'x'", "echo it\\_s; a; echo 'x'"),
                (False, "cat <<'E'\ndon't\nE\nb\necho 'x'", "cat <<'E'\ndon_t\nE\nb\necho 'x'"),
                (False, "cat <<'E'\nan 'even' one\nE\necho it\\'s; b 'x'", "cat <<'E'\nan 'even' one\nE\necho it\\_s; b 'x'"),
                (True, "$m = @'\ndon't\n'@\nb\necho 'x'", "$m = @'\ndon_t\n'@\nb\necho 'x'"),
                (True, "echo \u201cdon't\u201d; b; echo 'x'", "echo \"don't\"; b; echo 'x'")]:
            with self.subTest(ps=ps, text=text):
                self.assertEqual(hl.calm_text(text, ps), want)
                self.assertEqual(len(want), len(text))
        for ps, text in [(False, "echo 'a' \"b\"; c"), (False, 'echo "it\'s"; c'), (True, 'Write-Host "it\'s"; c'),
                         (False, "echo a # don't\nb\necho # don't"), (True, "$m = @'\nan 'even' one\n'@\nc")]:
            with self.subTest(ps=ps, text=text):
                self.assertEqual(hl.calm_text(text, ps), "")

    def test_a_heredoc_mark_that_is_only_text(self):
        for text, want in [
                ("echo \"<<'E'\"\na\nE", "echo \"__'E'\"\na\nE"), ("echo '<<E'\na\nE", "echo '__E'\na\nE"),
                ("echo a # <<E\nb\nE", "echo a # __E\nb\nE"), ("cat <<E\na\nE", "cat <<E\na\nE"),
                ("bash -c 'cat <<E\na\nE'\nb", "bash -c 'cat <<E\na\nE'\nb")]:
            with self.subTest(text=text):
                self.assertEqual(hl.real_marks(text, False), want)

    def test_a_text_read_twice_counts_once(self):
        def total(line: str, ps: bool = False) -> int:
            out = hl.expand(line, ps=ps, files=False)
            return hl.counted_once(out, [t.count("run-me") for t, _ in out.shells])

        for ps, line, want in [
                (False, "run-me; run-me", 2), (False, "echo it\\'s; run-me; echo 'x'", 1),
                (False, "echo it\\'s; run-me; run-me; echo 'x'", 2), (False, "(run-me)", 1),
                (True, "$m = @'\ndon't\n'@\nrun-me\nWrite-Host 'x'", 1)]:
            with self.subTest(ps=ps, line=line):
                self.assertEqual(total(line, ps), want)

    def test_a_long_text_is_read_in_one_pass(self):
        for name, text in [("quotes", "'" * 120_001), ("escapes", "\\'" * 60_000), ("joined lines", "a \\\n" * 40_000),
                           ("marks", "echo '<<E'\n" * 12_000), ("bodies", "cat <<'E'\ndon't\nE\n" * 6_000),
                           ("comments", "a # don't \\\n" * 10_000), ("open brackets", "$(" * 60_000)]:
            for ps in (False, True):
                with self.subTest(text=name, ps=ps):
                    start = time.process_time()
                    hl.shell_reading(text, ps)
                    self.assertLess(time.process_time() - start, 6)


    def test_a_word_that_names_a_shell_keeps_the_readings(self):
        """`grep -rn a .` holds the name of a program that runs files; the line is read once, or twice, all the same."""
        for ps in (False, True):
            for line, more in (("grep -rn a .", 0), ("echo bash", 0), ("grep -rn a . 'b", 1), ("echo 'a\ngrep -rn a .", 1)):
                with self.subTest(ps=ps, line=line):
                    self.assertEqual(len(hl.expand(line, ps=ps).again), more)

    def test_every_text_has_a_reading(self):
        for ps in (False, True):
            for text, count in (("", 1), ("echo a", 1), ("echo it\\'s; b; echo 'x'" if not ps else "echo it`'s; b; echo 'x'", 2),
                                ("echo 'a", 2)):  # a quote with no end: the walk is not sure, so plain counting has its say too
                with self.subTest(ps=ps, text=text):
                    self.assertEqual(len(hl.readings(text, ps)), count)

    def test_the_options_that_hand_an_interpreter_its_program(self):
        for p, rest, want in [
                (PY, ["-c", "'a'"], ["a"]), (PY, ["-c'a'"], ["a"]), (PY, ["-uc", "'a'"], ["a"]), (PY, ["-W", "ignore", "-Ic", "a"], ["a"]),
                (PY, ["-W", "-c", "x.py"], []), (PY, ["-", "-c", "a"], ["a"]), (PY, ["x.py", "-uc", "a"], []), (PY, ["-m", "pytest"], []),
                ("node", ["-e", "a"], ["a"]), ("node", ["--eval=a"], ["a"]), ("node", ["-pe", "a"], ["a"]), ("node", ["-r", "dotenv", "x.js"], []),
                ("node", ["-r", "dotenv", "-p", "a"], ["a"]), ("perl", ["-lane", "a"], ["a"]), ("perl", ["-pi", "-e", "a"], ["a"]),
                ("perl", ["-I", "lib", "x.pl"], []), ("ruby", ["-rjson", "-ne", "a"], ["a"]), ("php", ["--run", "a"], ["a"])]:
            with self.subTest(p=p, rest=rest):
                self.assertEqual([text for _, _, text in hl.code_options(p, rest)], want)

    def test_the_end_word_of_a_heredoc(self):
        for line, want in [
                ("<<EOF\nx", (False, "EOF", 5)), ("<<-  'E F'; ls", (True, "'E F'", 10)), ("<<a'b'\"c\"$'d'|x", (False, "a'b'\"c\"$'d'", 13)),
                ("<<$(x)`y`\\z", (False, "$(x)`y`\\z", 11)), ("<<-\nx", (False, "-", 3)), ("<<'a\\'\n", (False, "'a\\'", 6)),
                ("<< #x", None), ("<<'a", None), ("<<a(", None), ("<<", None), ("<a", None)]:
            with self.subTest(line=line):
                self.assertEqual(hl._here_doc(line, 0), want)
        for tok, name in [("[void](./x.ps1)", "./x.ps1"), ("[a][b](./x.ps1)", "./x.ps1"), ("[a]x", "[a]x"), ("[](x)", "[](x)")]:
            with self.subTest(tok=tok):
                self.assertEqual(hl.script_name(tok, True), name)

    def test_every_python_is_python(self):
        for name in ("python", "python3", "python3.12", "python3.13t", "python2", "pypy3", "ipython", "C:" + "/Py/python3.12.exe"):
            with self.subTest(name=name):
                self.assertIn(hl.prog(name), ("python", "python3"))
        for name in ("python-config", "pythonize", "pypyx", "monty" + "python3"):
            with self.subTest(name=name):
                self.assertNotIn(hl.prog(name), hl.INTERPRETERS)

    def test_the_text_a_program_gets(self):
        for line, want in [
                ('bash -c "echo \\"a b\\"; ls"', ['echo "a b"; ls']), ("bash -c $'echo it\\'s\\nls'", ["echo it's\nls"]),
                ("bash -c $'\\x6c\\163'", ["ls"]), ('echo "a" \'b\' c', []), ("bash -c 'echo \"a \\\"b\\\"\"'", []),
                ('git commit -m "a \\"b\\""; ls', ['a "b"'])]:
            with self.subTest(line=line):
                self.assertEqual([text for _, _, text in hl.handed_words(line)], want)


# How a line hands an interpreter its program: {c} is the code, {q} the same with its quotes escaped once.
HANDED = [
    ("Bash", PY + " -c '{c}'"), ("Bash", PY + " -uc '{c}'"), ("Bash", PY + " -c'{c}'"), ("Bash", PY + "3.12 -W ignore -Ic '{c}'"),
    ("Bash", "ipython -c '{c}'"), ("Bash", PY + " <(echo '{c}')"), ("Bash", PY + " < <(echo '{c}')"), ("Bash", PY + " - <<< '{c}'"),
    ("Bash", "echo '{c}' | " + PY + " -"), ("Bash", "echo '{c}' | " + PY), ("Bash", "echo '{c}' | cat | " + PY + " -"),
    ("Bash", "printf 'import os\\n{c}\\n' | " + PY + " -"), ("Bash", "{ echo '{c}'; } | " + PY + " -"),
    ("Bash", "cat <<'EOF' | " + PY + " -\n{c}\nEOF"), ("Bash", PY + " - <<EOF\n{c}\nEOF"), ("Bash", PY + " - <<'EOF'\n{c}\nEOF"),
    ("Bash", 'bash -c "' + PY + " -c '{q}'\""), ("Bash", "bash -c \"echo '{q}' | " + PY + ' -"'),
    ("Bash", 'bash -c "' + PY + " <(echo '{q}')\""), ("Bash", "sh -c 'cd x; echo \"{q}\" | " + PY + " -'"),
    (PS, "'{c}' | " + PY + " -"), (PS, "Write-Output '{c}' | " + PY + " -"), (PS, "@'\n{c}\n'@ | " + PY + " -"), (PS, PY + " -c '{c}'"),
]


def handed(code: str) -> list[tuple[str, str, str]]:
    """Each row of HANDED with the code in it, as a row of ODD. The code holds no apostrophe."""
    return [(tool, line.replace("{c}", code).replace("{q}", code.replace('"', '\\"')), "") for tool, line in HANDED]


class PushGateReadsTheLine(PushShapeBase):
    X = f"{G} {U} --force origin main"

    def test_code_is_read_however_the_line_hands_it_over(self):
        for tool, line, _ in handed(f'import subprocess as s; s.run(["{G}", "{U}", "--force", "origin", "main"])'):
            self.expect(2, [line], tool)
        for tool, line, _ in handed('import json; print(json.dumps(["a", "b"]))'):
            self.expect(0, [line], tool)
        self.expect(2, [f"node -e 'require(\"child_process\").spawnSync(\"{G}\", [\"{U}\"])'", f"node -pe 'spawnSync(\"{G}\", [\"{U}\"])'",
                        f"perl -lne 'system(\"{G}\", \"{U}\")' x", f"php --run 'system(\"{G}\", \"{U}\");'"])

    def test_text_beside_an_interpreter_passes(self):
        self.expect(0, [f"echo '{G}, then {U}' | {PY} -c 'import sys; print(sys.stdin.read())'", f"{PY} -c 'print(\"{G}, {U}\")'",
                        f"echo 'import subprocess' > a.txt; echo '{G}, {U}' > b.txt", f"{PY} - <<'EOF'\nprint(\"{G}, {U}\")\nEOF"])

    def test_behind_an_escaped_quote_in_a_quoted_word(self):
        q = f'\\"{G}\\" {U} --force origin main'
        self.expect(2, [f'bash -c "echo \\"a\\"; {q}"', f'sh -lc "cd \\"x y\\" && {q}"', f'eval "echo \\"a\\"; {q}"', f'trap "echo \\"a\\"; {q}" EXIT',
                        f"bash -c $'echo a\\n{self.X}'", f"bash -c $'echo it\\'s\\n{self.X}'",
                        f'bash -c "bash -c \\"echo \\\\\\"a\\\\\\"; {self.X}\\""'])
        self.expect(0, [f'{G} commit -m "say \\"{G} {U}\\" twice"', 'bash -c "echo \\"a\\"; ls"', "printf $'a\\tb\\n'"])

    def test_a_body_whose_quotes_do_not_pair_up(self):
        x = f'"x\n" ; {self.X}; "\n"'
        self.expect(2, [f"echo it\\'s; bash <<'EOF'\necho {x}\necho it's\nEOF", f"bash <<'EOF'\necho {x}\necho it's\nEOF",
                        f"echo it\\'s; bash <<'EOF'\n{self.X}\necho it's\nEOF", f"cat <<'EOF'\na \"b\n' c\nEOF\n{self.X}",
                        f"cat <<'EOF'\nit's\nEOF\nbash <<'EOF'\necho {x}\necho it's\nEOF\necho done"])
        self.expect(2, [f"$m = @'\ndon't \"a\nb\" 'c\n'@\n{self.X}"], PS)
        rows = f'hit = ["true & {self.X}", \'echo it\']'
        self.expect(0, [f"cat > t1.txt <<'PYEOF'\n# it's\n{rows}\nPYEOF\nls", f"cat > t1.txt <<'PYEOF'\n{rows}\n# it's\nPYEOF\nls"])

    def test_refused_behind_an_odd_quote(self):
        for tool, before, behind in ODD:
            self.expect(2, [before + self.X + behind], tool)

    def test_many_short_parts_are_read_in_time(self):
        """A pattern that tries every split of such a word never ends, and the budget's thread cannot speak meanwhile
        (CodeQL, 2026-12-27). A process of its own: a hook that hangs fails this test after its 60 s, not the run."""
        for tool, word in [("Bash", "cat <<" + "'a'" * 400 + "("), ("Bash", "cat <<" + "$'a'" * 400 + "("), ("Bash", "cat <<" + '$"a"' * 400 + "("),
                           (PS, "[a]" * 400), (PS, "[a" + ",][" * 400 + "a]!")]:
            with self.subTest(tool=tool, word=word[:12]):
                code, _, err = run_hook_process("push_gate.py", bash(f"{word}\n{self.X}", self.tmp, tool))
                self.assertEqual(code, 2, err)
                self.assertNotIn("time budget", err)

    def test_text_passes(self):
        for tool, before, behind in TEXT:
            self.expect(0, [before + self.X + behind], tool)

    def test_in_a_text_another_shell_runs(self):
        q = f"'{G}' {U} --force origin main"
        self.expect(2, [f"bash -c \"echo \\\"don't\\\"; {self.X}\"", f"bash -c $'echo it\\'s; {self.X}'",
                        f"echo it\\'s; bash -c \"{q}\"; echo 'x'", f"bash <<'EOF'\necho \"don't\"\n{self.X}\nEOF\necho 'x'",
                        f"x=$(echo \")\"; {self.X})"])
        self.expect(2, [f"$m = @'\ndon't\n'@\npwsh -c \"& {q}\"\nWrite-Host 'x'",
                        f"$m = @'\ndon't\n'@\n{PY} -c \"import subprocess; subprocess.run(['{G}','{U}','-f'])\"\nWrite-Host 'x'",
                        f"iex @'\nWrite-Host \"don't\"\n{self.X}\n'@"], PS)

    def test_a_push_it_cannot_place_is_not_covered_by_one_read_twice(self):
        # The line holds two pushes, and only the first can be checked. Read twice, that one must not stand for both.
        plain = f"{G} {U} origin main"
        self.expect(2, [f"echo it\\'s; {plain}; sudo --weird {plain}; echo 'x'"])


class OtherHooksReadTheLine(unittest.TestCase):
    """The same lines, with a command of its own for each of the other hooks."""

    WORDS = {"push_gate.py": f"{G} {U} --force origin main", "golive_block.py": f"obs-cli {'Start' + 'Stream'}",
             "hyperv_lock.py": f"Remove-{'V' + 'M'} -Name lab", "outbound_text_guard.py": f"gh pr comment 4 --body {ENTRY}",
             "work_guard.py": "gh pr checks 5; gh pr mer" + "ge 5 --merge", "heredoc_guard.py": PY + " -"}

    def setUp(self):
        self.work = tempfile.mkdtemp(prefix="gw-reading-")
        self.addCleanup(force_rmtree, self.work)
        state, names = os.path.join(self.work, ".state"), os.path.join(self.work, "names.txt")
        os.makedirs(state)
        Path(names).write_text(ENTRY + "\n", encoding="utf-8")
        self.env = {"GATEWARDEN_STATE": state, "GATEWARDEN_MODE": "guard", "WARDEN_NAMES_FILE": names}

    def rows(self, hook: str, x: str, table: list, want: int) -> None:
        for tool, before, behind in table:
            line = before + x + behind
            with self.subTest(tool=tool, line=line):
                got, _, err = run_hook(hook, bash(line, self.work, tool=tool), self.env)
                self.assertEqual(got, want, err.strip()[:300])

    def test_a_text_with_its_line_ends_written_as_escapes(self):
        for hook in ("push_gate.py", "golive_block.py", "outbound_text_guard.py"):  # the work guard reads no handed text
            self.rows(hook, self.WORDS[hook], DECODED, 2)
        self.rows("hyperv_lock.py", f"pwsh -c \"{self.WORDS['hyperv_lock.py']}\"", DECODED[:5], 2)
        self.rows("outbound_text_guard.py", "gh pr comment 4 --body thanks", DECODED, 0)

    # One hook call on a text this long, with the word it guards behind it: seconds of this process.
    LONG = {
        "open brackets in a heredoc": "cat > a.txt <<'EOF'\n" + "(" * 66_000 + "''" * 17_000 + "\nEOF\n",
        "odd quotes in a heredoc": "cat > a.txt <<'EOF'\n" + "it's (a\n" * 12_000 + "EOF\n",
        "open dollars in quotes": ": '" + "$(" * 50_000 + "'\n",
        "comments": "# don't (say\n" * 7_700,
        "heredoc marks": "cat " + "<<'E' " * 12_000 + "\n" + "E\n" * 12_000,
        "here-strings": "cat <<< 'a (b'\n" * 6_600,
    }

    def test_no_hook_loses_its_time_on_a_long_text(self):
        for hook, word in self.WORDS.items():
            for name, text in self.LONG.items():
                if (hook, name) == ("heredoc_guard.py", "heredoc marks"):
                    continue  # its own pass over the marks still takes a square of them: the budget refuses it
                with self.subTest(hook=hook, text=name):
                    start = time.process_time()
                    code, _, err = run_hook(hook, bash(text + word, self.work), self.env)
                    self.assertEqual(code, 2, err.strip()[:300])
                    self.assertLess(time.process_time() - start, 15)

    def test_a_text_that_outlasts_the_time(self):
        """Past its budget a hook refuses a text that runs what was not read, and says what helps."""
        env = {**self.env, "GATEWARDEN_BUDGET": "0.001"}
        text = self.LONG["odd quotes in a heredoc"]
        for hook, word in self.WORDS.items():
            decoded = "gh pr comment 4 --body a; " if hook == "outbound_text_guard.py" else ""
            for x in ('eval "$(echo bHM= | base64 -d)"', "bash -c 'ls'", "echo ls | sh"):
                with self.subTest(hook=hook, line=x):
                    event = bash(text + decoded + x, self.work)
                    code, _, err = run_hook_process(hook, event, env)
                    said = " ".join(err.split())
                    self.assertEqual(code, 2, said[:300])
                    if "too long to read" in said:
                        self.assertIn("script file", said)
                    else:  # the hook's own check ended before the clock's thread spoke: it refuses with time to spare too
                        self.assertNotIn("time budget", said)
                        self.assertEqual(run_hook_process(hook, event, self.env)[0], 2, said[:300])
            with self.subTest(hook=hook, line="ls"):
                self.assertEqual(run_hook_process(hook, bash(text + "ls", self.work), env)[0], 0)
        follow = "tai" + "l"
        for want, x in ((2, f"{follow} -f x.log"), (2, f"{follow} --follow=name x.log"), (0, f"{follow} -n 5 x.log"),
                        (0, f"{follow} --pid=7 -f x.log")):
            with self.subTest(hook="heredoc_guard.py", line=x):
                self.assertEqual(run_hook_process("heredoc_guard.py", bash(text + x, self.work), env)[0], want)
        with self.subTest(hook="heredoc_guard.py", line="Get-Content"):
            line = "Get-Content x.log " + "-Wa" + "it"
            self.assertEqual(run_hook_process("heredoc_guard.py", bash("# a\n" * 9_000 + line, self.work, tool=PS), env)[0], 2)

    # A block comment right before a program hides it from the rules that ask for the segment's first word.
    AT_THE_START = [row for row in ODD if row[1] != "<# don't #> "]
    # Known limits: the heredoc guard's own pass knows no bare end word with `!` or `:`, and finds a program in a
    # script block's text only by its follow; the work guard reads the top level of a line alone.
    PLAIN_END = [row for row in ODD if "<<END!" not in row[1] and "E:F" not in row[1]]
    HANDED_ON = ("iex 'cd", "Invoke-Expression", "& ([scriptblock]", "$s = @'")

    def test_heredoc_guard(self):
        follow = "tai" + "l -f x.log"
        self.rows("heredoc_guard.py", follow, self.PLAIN_END, 2)
        self.rows("heredoc_guard.py", PY + " -", [row for row in self.PLAIN_END if row in self.AT_THE_START
                                                  and not row[1].startswith(self.HANDED_ON[2:])], 2)
        self.rows("heredoc_guard.py", follow, TEXT, 0)

    def test_heredoc_guard_behind_an_escaped_quote(self):
        for x in ("tai" + "l -f x.log", PY + " -"):
            lines = [f'bash -c "echo \\"a\\"; {x}"', f'sh -lc "cd \\"x y\\" && {x}"', f"bash -c $'echo a\\n{x}'", f"bash -c $'echo it\\'s; {x}'"]
            self.rows("heredoc_guard.py", "", [("Bash", line, "") for line in lines], 2)
        self.rows("heredoc_guard.py", "", [("Bash", 'bash -c "echo \\"a\\"; ls"', "")], 0)

    def test_golive_block(self):
        self.rows("golive_block.py", f"obs-cli {'Start' + 'Stream'}", ODD, 2)
        self.rows("golive_block.py", "", handed('import json as o; o.Client().sta' + 'rt_stream(); print("x")'), 2)

    def test_hyperv_lock(self):
        words = f"Remove-{'V' + 'M'} -Name lab"
        self.rows("hyperv_lock.py", words, [row for row in ODD if row[0] == PS], 2)
        self.rows("hyperv_lock.py", "", handed(f'import subprocess as s; s.run(["pwsh", "-c", "{words}"])'), 2)

    def test_work_guard(self):
        chain = "gh pr checks 5; gh pr mer" + "ge 5 --merge"
        self.rows("work_guard.py", chain, [row for row in self.AT_THE_START if not row[1].startswith(self.HANDED_ON)], 2)
        self.rows("work_guard.py", chain, TEXT, 0)

    def test_outbound_text_guard(self):
        self.rows("outbound_text_guard.py", f"gh pr comment 4 --body {ENTRY}", ODD, 2)

    def test_outbound_text_guard_reads_heredocs_once(self):
        """The calm text is made before the heredocs are replaced: made after, the rest of a script counted as
        the body of the replaced mark, and a `<b>` in a comment became a file bound for GitHub."""
        send = "gh pr comment 4 --body"
        self.rows("outbound_text_guard.py", "", [("Bash", line, "") for line in (
            f"echo it\\'s; {send} \"$(cat missing.md)\"; echo 'x'",
            f"echo it\\'s\ncat <<EOF | {send}-file -\n$(cat missing.md)\nEOF\necho 'x'",
            f"echo it\\'s\n{send} \"$(cat <<EOF\n$(cat missing.md)\nEOF\n)\"\necho 'x'",
            f"echo it\\'s\nbash <<EOF\n{send}-file missing.md\nEOF\necho 'x'")], 2)
        self.rows("outbound_text_guard.py", "", [("Bash", line, "") for line in (
            "set -f  # split with words\nparse \"$(printf '%s\\n' \"$s\" | tr -d \"\\\"'\\\\\\\\\")\"\ndone <<EOF\n$dirs\nEOF\n"
            "# `branch.<b>.remote` decides\nlogin=$(gh api user -q .login 2>/dev/null) || login=\"\"",
            f"echo it\\'s\n{send} \"done\"\necho 'x'")], 0)


if __name__ == "__main__":
    unittest.main()
