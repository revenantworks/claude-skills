#!/usr/bin/env python3
"""The tokenizer audit after PGFIX (unit HOOKAUDIT, observations 0823 and 0824), each case with a twin
that must still refuse.

0823: shlex in non-POSIX mode ignores a quote that opens inside a word, so `X='a b'` split at its blank.
Every hook was audited for its own shlex or ad hoc split of a command line:
- ci_stamp.split_step split a Windows step with a backslash that way, so `--msg='a b'` reached the
  program as two words. It now uses hooklib.argv_words (hooklib's tokenizer, quotes then removed).
- heredoc_guard._shell_tokens uses shlex in POSIX mode, which joins a mid-word quote already; the
  tests below pin that, in both directions.
- push_gate (PGFIX), hyperv_lock, golive_block and work_guard tokenize through hooklib.tokens.

0824: hyperv_lock refused `sed 's/../../' src > f.py && python f.py` as "a script this line writes from
content the hook cannot see" when src was a readable file. hooklib.sed_derive applied only literal
patterns. It now also applies a small regex subset where Python's match is GNU sed's match (single
characters, `.`, bracket lists, `*` and ERE `+ ?` on one character, `^` and `$` at the ends, `&` in
the replacement), so the hook checks what sed writes. A Hyper-V, go-live or push word in that text is
still refused, and every other regex (groups, back-references, alternation, a pattern that can match
nothing) keeps the file hidden.

Guarded words are built by concatenation so the live hooks do not refuse this file's writes.
Run: python -m unittest discover -s scripts -p "test_*.py"
"""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

from _load import sed_sandbox_works
from test_hooks_shapes import G, U, DirectShapeBase, HOOKS

sys.path.insert(0, str(HOOKS))
import ci_stamp  # noqa: E402
import hooklib as hl  # noqa: E402

PYN = "py" + "thon"
RVM = "Remove" + "-VM"
REQ = "Start" + "Stream"
V, C = "V" + ":", "C" + ":"  # literal drive paths fail the public repo's path test


class CiStampQuotedWords(unittest.TestCase):
    """ci_stamp.split_step on Windows with a backslash in the step: a quote inside a word keeps its blanks."""

    def test_a_quoted_assignment_is_one_word(self):
        step = "py " + V + r"\x\check.py --msg='a b' X=" + '"c d" --k=1'
        self.assertEqual(ci_stamp.split_step(step, nt=True), ["py", V + r"\x\check.py", "--msg=a b", "X=c d", "--k=1"])

    def test_whole_quoted_words_and_paths_are_unchanged(self):
        self.assertEqual(ci_stamp.split_step("py " + V + r'\a\check.py "' + C + r'\x y\z.md" --k=1', nt=True),
                         ["py", V + r"\a\check.py", C + r"\x y\z.md", "--k=1"])
        self.assertEqual(ci_stamp.split_step(r"py " + V + r"\a.py 'a b' """ + '""', nt=True),
                         ["py", V + r"\a.py", "a b", ""])
        self.assertEqual(ci_stamp.split_step("py -m unittest --msg='a b'", nt=False),
                         ["py", "-m", "unittest", "--msg=a b"])

    def test_an_open_quote_still_splits(self):
        self.assertEqual(ci_stamp.split_step("py " + V + r"\a.py --msg='a b", nt=True),
                         ["py", V + r"\a.py", "--msg='a", "b"])

    def test_a_mangled_path_beside_a_quoted_assignment_is_still_refused(self):
        bent = "V;" + C + r"\Git\x\words.txt"  # Git Bash rewrote /v/x/words.txt
        step = "py " + V + r"\x\check.py --msg='a b' --words " + bent
        self.assertEqual(ci_stamp.msys_mangled([step]), step)  # what main() checks, before any split
        self.assertEqual(ci_stamp.msys_mangled(ci_stamp.split_step(step, nt=True)), bent)


class HeredocGuardQuotedWords(DirectShapeBase):
    """heredoc_guard's own tokenizer is shlex in POSIX mode: `X='a b'` is one word already."""

    def test_quoted_assignments_pass(self):
        self.expect("heredoc_guard.py", 0, ["X='a b' echo hi", f"Y=\"a {PYN} -\" true", f"echo X='a {PYN} -' ok",
                                            f"X='a b' {PYN} x.py", f"X='a b' {PYN} -c 'print(1)'"])

    def test_python_on_stdin_behind_a_quoted_assignment_is_still_refused(self):
        # Owner 2026-12-17: a closed heredoc with a body feeds the call, so the refused heredoc twin is empty.
        self.expect("heredoc_guard.py", 2, [f"X='a b' {PYN} -", f"X='a b c' {PYN} - <<'EOF'\nEOF",
                                            f"A=\"x y\" B='p q' {PYN}"])


class HyperVQuotedWords(DirectShapeBase):
    """hyperv_lock tokenizes through hooklib.tokens: a quoted assignment is one word, both ways."""

    def test_quoted_assignments_pass(self):
        self.expect("hyperv_lock.py", 0, ["X='a b' echo done", "MSG='Remove the lab later' git status"])

    def test_a_hyper_v_call_behind_a_quoted_assignment_is_still_refused(self):
        self.expect("hyperv_lock.py", 2, [f"X='a b' {RVM} -Name lab -Force", f"X='a b'; {RVM} lab"])


class ArgvWords(unittest.TestCase):
    """hooklib.argv_words: hooklib's tokenizer with the quote characters removed, backslashes kept."""

    def test_words(self):
        self.assertEqual(hl.argv_words(r"a --m='x y' \b\c " + '"d e"f'), ["a", "--m=x y", r"\b\c", "d ef"])
        self.assertEqual(hl.argv_words("X=\"it's\" y"), ["X=it's", "y"])
        self.assertEqual(hl.argv_words(""), [])


class SedRegexDerive(DirectShapeBase):
    """0824: a sed regex from the exact subset is applied for real, so a readable source passes and a
    domain word in what sed writes is still refused."""

    HOOKS3 = ("hyperv_lock.py", "golive_block.py", "push_gate.py")

    def setUp(self):
        super().setUp()
        os.makedirs(os.path.join(self.tmp, "prior"))
        self.put("build.py", 'print("2026-11-18")\n')
        self.put("hv.sh", f"xx; {RVM} -Name lab\n")
        self.put("hv.py", f'import subprocess\nsubprocess.run(["pwsh", "-c", "{RVM} lab"])\n')
        self.put("split.sh", "Remove-VMX -Name lab\n")
        self.put("live.py", f'req = "{REQ}"\n')
        self.put("send.sh", f"{G} pQQsh --force origin main\n")

    def put(self, name, body):
        Path(self.tmp, "prior", name).write_text(body, encoding="utf-8", newline="\n")

    def test_the_observation_shape_passes(self):
        for hook in self.HOOKS3:
            self.expect(hook, 0, ["sed 's/../../' prior/build.py > f.py && python f.py",
                                  "sed 's/2026-..-18/2026-11-19/' prior/build.py > f.py && python f.py",
                                  "sed -E 's/[0-9]+-11/2027-11/g' prior/build.py > f.py && python f.py",
                                  "sed -e 's/^print/print/' -e 's/18\")$/19\")/' prior/build.py > f.py && python f.py",
                                  "sed 's/[[:digit:]]*-//' prior/build.py > f.py; true",
                                  "sed 's/1.*/&/' prior/build.py > f.sh && bash f.sh"])

    def test_a_hyper_v_call_in_the_same_shape_is_still_refused(self):
        self.expect("hyperv_lock.py", 2, ["sed 's/../../' prior/hv.sh > f.sh && bash f.sh",
                                          "sed 's/^Remove/Remove/' prior/hv.py > f.py && python f.py",
                                          "sed 's/M[X]/M/' prior/split.sh > f.sh && bash f.sh",
                                          "sed -E 's/X+//' prior/split.sh > f.sh && bash f.sh",
                                          "sed 's/^Get/Get/' prior/build.py > f.sh && bash f.sh && " + RVM + " lab"])

    def test_other_domains_read_the_derived_text_too(self):
        self.expect("golive_block.py", 2, ["sed 's/^r.q/req/' prior/live.py > f.py && python f.py"])
        self.expect("push_gate.py", 2, ["sed 's/p[A-Z]*sh/" + U + "/' prior/send.sh > f.sh && bash f.sh",
                                        "sed -E 's/pQ+sh/" + U + "/' prior/send.sh > f.sh && bash f.sh",
                                        "sed -r 's/Q+/u/;' prior/send.sh > f.sh && bash f.sh"])

    def test_an_ere_quantifier_is_not_read_as_a_literal(self):
        # Before 1.1.17 `+` counted as a literal character, so with -E the derived text kept `pQQsh` and
        # the line passed, while sed wrote the push.
        self.expect("push_gate.py", 2, ["sed -E 's/Q+/u/' prior/send.sh > f.sh && bash f.sh",
                                        "sed --regexp-extended -e 's/pQ+s/pus/' prior/send.sh > f.sh && bash f.sh"])

    @unittest.skipUnless(sed_sandbox_works(), "needs GNU sed with --sandbox")
    def test_hyperv_reads_a_regex_outside_the_subset_through_its_sandbox(self):
        # hyperv_lock alone runs the real sed with --sandbox (0824), so a regex outside the subset is
        # read exactly: harmless text passes, and a VM call in what sed writes is still refused.
        self.expect("hyperv_lock.py", 0, ["sed 's/\\(2\\)0/\\1/' prior/build.py > f.py && python f.py"])
        self.expect("hyperv_lock.py", 2, ["sed 's/\\(x\\)x/\\1/' prior/hv.sh > f.sh && bash f.sh"])

    def test_a_regex_outside_the_subset_stays_hidden(self):
        # golive_block has no sandbox: outside the subset the written text stays hidden, so it refuses.
        for line in ("sed 's/\\(2\\)0/\\1/' prior/build.py > f.py && python f.py",
                     "sed -E 's/(18|19)/20/' prior/build.py > f.py && python f.py",
                     "sed 's/x*/y/g' prior/build.py > f.py && python f.py",
                     "sed 's/[\\d]/y/' prior/build.py > f.py && python f.py",
                     "sed 's/\\bprint/y/' prior/build.py > f.py && python f.py",
                     "sed 's/a\\|b/y/' prior/build.py > f.py && python f.py",
                     "sed 's/1/\\n/' prior/build.py > f.py && python f.py",
                     "sed 's/1/\\U&/' prior/build.py > f.py && python f.py",
                     "sed -E 's/a{2}/y/' prior/build.py > f.py && python f.py",
                     "sed 's/1^/y/' prior/missing.py > f.py && python f.py"):
            self.expect("golive_block.py", 2, [line])
        self.expect("hyperv_lock.py", 2, ["sed 's/1^/y/' prior/missing.py > f.py && python f.py"])


class SedRegexExact(unittest.TestCase):
    """The subset's output against what GNU sed writes for the same script (each checked with GNU sed 4.9)."""

    CASES = [  # (script, ere, line, GNU sed's output)
        ("s/../../", False, "abcdef", "..cdef"),
        ("s/../X/g", False, "abcde", "XXe"),
        ("s/a*b/X/g", False, "aab ab b", "X X X"),
        ("s/^a/X/", False, "aa", "Xa"),
        ("s/a$/X/", False, "aa", "aX"),
        ("s/a^/X/", False, "a^b", "Xb"),
        ("s/$a/X/", False, "$ab", "Xb"),
        ("s/*a/X/", False, "*ab", "Xb"),
        ("s/^*a/X/", False, "*ab", "Xb"),
        ("s/a\\+/X/", False, "baaa", "bX"),
        ("s/ba\\?/X/g", False, "b ba baa", "X X Xa"),
        ("s/a+/X/", False, "aa+", "aX"),
        ("s/a+/X/", True, "baa+", "bX+"),
        ("s/[^a-c]/X/g", False, "abcd", "abcX"),
        ("s/[]a]/X/g", False, "]ab", "XXb"),
        ("s/[a-]/X/g", False, "-ab", "XXb"),
        ("s/[[:digit:]]*-/X/", False, "2026-11", "X11"),
        ("s/a.*/[&]/", False, "bab", "b[ab]"),
        ("s/b/\\&/", False, "abc", "a&c"),
        ("s/a.c/X/2", False, "abc axc abc", "abc X abc"),
        ("s/a/X/2g", False, "aaaa", "aXXX"),
        ("s/x.*y/Q/", False, "x1y2y3", "Q3"),
        ("s/\\./,/g", False, "a.b.c", "a,b,c"),
    ]

    def test_cases(self):
        for script, ere, line, want in self.CASES:
            with self.subTest(script=script, ere=ere, line=line):
                self.assertEqual(hl.sed_apply([script], ere, line), want)

    def test_outside_the_subset_is_none(self):
        for script, ere in (("s/\\(a\\)/\\1/", False), ("s/(a|b)/c/", True), ("s/a*/x/", False),
                            ("s/a\\{2\\}/x/", False), ("s/\\w/x/", False), ("s/a/\\n/", False),
                            ("s/a//I", False), ("s/a?/x/", True), ("s/^/x/", False), ("s/a**/x/", False),
                            ("s/a/x/w f", False), ("s/a/x/e", False), ("s/[[:foo:]]/x/", False)):
            with self.subTest(script=script):
                self.assertIsNone(hl.sed_apply([script], ere, "abc"))


if __name__ == "__main__":
    unittest.main()
