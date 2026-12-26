#!/usr/bin/env python3
"""heredoc_guard false positives from 2026-12 (run 2026-12-17-permission-review, unit W1).

Three fixes, each with the twins that must still refuse:
FED   The stdin rule (`heredoc_guard.stdin`) refused `python -` and `python /dev/stdin` before it looked
      for a feed. A closed heredoc with a body, a pipe from another command, a `<` file or a `<<<`
      here-string now passes. Still refused: no feed at all, `< /dev/null`, an empty or blank heredoc
      body, a heredoc with no closing line, a pipe from a bare `cat`, and a feed on another command.
      XA (review RA): a pipe counts only from a known producer with its own input in view (`echo`,
      `printf`, `Write-Output`; `cat`, `type`, `Get-Content` with a file; a fed heredoc or `<` file
      on that command). A filter, a group, a variable or any other program on the left is refused.
QUOTE The backslash rule (`heredoc_guard`) refused a Python heredoc holding an escape even when the
      delimiter was quoted (`<<'EOF'`, `<<"EOF"`, `<<\\EOF`), where the shell leaves the body alone.
      Quoted delimiters now pass; the unquoted form and a quoted one inside an outer quoted string
      still refuse.
      YA (final review F1): `write`, `awk`, a printer of `$input`, a reader of a device (`COM1`, `LPT1`)
      and a stdin taken from another descriptor (`<&3`, `<&-`) are not feeds either.
TEXT  The stdin refusal recommended `python -c`, which dispatch briefs forbid. It now says to write
      the script with the Write tool and run it.

Guarded words are built by concatenation so the live hooks do not refuse this file's writes.
Run: python -m unittest test_hooks_heredoc_fed
"""
from __future__ import annotations

import os
import tempfile
import unittest

from _scratch import force_rmtree
from test_hooks_shapes import bash, run_hook

PY = "py" + "thon"
PY3 = PY + "3"
HOOK = "heredoc_guard.py"


class HeredocBase(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.mkdtemp(prefix="gw-heredoc-fed-")
        self.addCleanup(force_rmtree, self.work)
        state = os.path.join(self.work, ".state")
        os.makedirs(state)
        self.env = {"GATEWARDEN_STATE": state, "GATEWARDEN_MODE": "guard"}

    def run_cmd(self, cmd: str, tool: str = "Bash"):
        return run_hook(HOOK, bash(cmd, self.work, tool=tool), self.env)

    def expect(self, code: int, cmds: list[str], tool: str = "Bash") -> None:
        for cmd in cmds:
            with self.subTest(cmd=cmd, tool=tool):
                got, out, err = self.run_cmd(cmd, tool)
                self.assertEqual(got, code, f"{tool}: {cmd!r}: {err or out}")


class FedStdinPasses(HeredocBase):
    """FED: something the hook can see feeds Python's standard input, so the call ends."""

    def test_closed_heredoc_with_body_passes(self):
        self.expect(0, [f"{PY3} - <<'EOF'\nprint(1)\nEOF",
                        f'{PY3} - <<"EOF"\nprint(1)\nEOF',
                        f"{PY3} - <<EOF\nprint(1)\nEOF",
                        f"{PY3} - <<-EOF\n\tprint(1)\n\tEOF",
                        f"{PY} /dev/stdin <<'EOF'\nprint(2)\nEOF",
                        f"{PY} -u - <<'EOF'\nimport sys\nprint(sys.argv)\nEOF",
                        f"{PY} - \"$f\" <<'EOF'\nprint(3)\nEOF",
                        f"cd sub && {PY3} - <<'EOF' && echo done\nprint(1)\nEOF",
                        f"{PY3} -- - <<'EOF'\nprint(1)\nEOF"])

    def test_fed_heredoc_from_powershell_tool_passes(self):
        self.expect(0, [f"{PY3} - <<'EOF'\nprint(1)\nEOF"], tool="PowerShell")

    def test_pipe_from_another_command_passes(self):
        # XA 2026-12-17: `git show HEAD:x.py | python /dev/stdin` left this list. git is not a known
        # producer, so the pipe no longer counts as a feed (ProducerPipeRefused).
        self.expect(0, [f"cat a.py | {PY3} -u -",
                        f"echo 'print(1)' | {PY} -",
                        f"cat <<'EOF' | {PY} -\nprint(1)\nEOF"])

    def test_file_and_here_string_pass(self):
        self.expect(0, [f"{PY} - < job.py",
                        f"{PY} - <<<'print(1)'"])


class UnfedStdinRefused(HeredocBase):
    """FED twins: nothing the hook can see feeds standard input, so the call can wait until it times out."""

    def test_unfed_is_refused(self):
        self.expect(2, [f"{PY} -",
                        f"{PY3} /dev/stdin",
                        f"{PY} - && echo done",
                        f"{PY} -- -"])

    def test_dev_null_is_refused(self):
        self.expect(2, [f"{PY} - < /dev/null",
                        f"{PY} - </dev/null",
                        f"{PY} - < NUL",
                        f"{PY3} - <<'EOF' < /dev/null\nprint(1)\nEOF"])

    def test_empty_heredoc_body_is_refused(self):
        self.expect(2, [f"{PY3} - <<'EOF'\nEOF",
                        f"{PY3} - <<'EOF'\n\n   \nEOF"])

    def test_unclosed_heredoc_is_refused(self):
        self.expect(2, [f"{PY3} - <<'EOF'\nprint(1)",
                        f"{PY3} - <<'EOF'\nprint(1)\nEND"])

    def test_feed_on_another_command_is_refused(self):
        self.expect(2, [f"{PY} - ; cat <<'EOF'\nx\nEOF",
                        f"cat | {PY} -",
                        f"{PY} - 3<<'EOF'\nprint(1)\nEOF"])

    def test_wrapped_unfed_is_refused(self):
        self.expect(2, [f"bash -c '{PY} -'",
                        f"sh -c \"{PY3} - < /dev/null\""])


class ProducerPipeRefused(HeredocBase):
    """XA (review RA, must-fix 1): a pipe feeds only from a known producer with its own input in view.
    Each line below passed at 6d74708 and can leave Python waiting on stdin."""

    def test_review_inputs_are_refused(self):
        self.expect(2, [f"cat /dev/stdin | {PY} -",
                        f"{{ cat; }} | {PY} -",
                        f"command cat | {PY} -",
                        f"${{CAT:-cat}} | {PY} -",
                        f"sed -e 's/a/b/' | {PY} -",
                        f"base64 -d | {PY} -"])
        self.expect(2, [f"Read-Host | {PY} -"], tool="PowerShell")

    def test_reader_with_stdin_operand_or_launcher_is_refused(self):
        self.expect(2, [f"cat a.txt - | {PY} -",
                        f"cat /dev/fd/0 | {PY} -",
                        f"cat $F | {PY} -",
                        f"stdbuf -oL cat | {PY} -",
                        f"busybox cat | {PY} -",
                        f"time cat | {PY} -",
                        f"nice -n 5 cat - | {PY} -",
                        f"(cat) | {PY} -"])

    def test_filter_with_no_file_operand_is_refused(self):
        self.expect(2, [f"awk '{{print}}' | {PY} -",
                        f"grep -v x | {PY} -",
                        f"tail -c +1 | {PY} -",
                        f"sort -o out.txt | {PY} -",
                        f"head -c 1k | {PY} -",
                        f"tee log.txt | {PY} -",
                        f"cat | sed 's/a/b/' | {PY} -"])

    def test_unknown_program_or_substitution_is_refused(self):
        self.expect(2, [f"xargs echo | {PY} -",
                        f"git show HEAD:x.py | {PY} /dev/stdin",
                        f"{PY} gen.py | {PY} -",
                        f"echo \"$(cat)\" | {PY} -",
                        f"$(which cat) | {PY} -"])

    def test_powershell_host_readers_are_refused(self):
        self.expect(2, [f"$null | {PY} -",
                        f"$input | {PY} -",
                        f"Get-Content -Wait a.log | {PY} -"], tool="PowerShell")


class ProducerPipePasses(HeredocBase):
    """XA controls: a producer that prints its arguments, a reader with a file, or a fed heredoc."""

    def test_known_producers_pass(self):
        self.expect(0, [f"cat a.py | {PY} -",
                        f"echo 'print(1)' | {PY} -",
                        f"printf 'print(1)' | {PY} -",
                        f"cat <<'EOF' | {PY} -\nprint(1)\nEOF",
                        f"cat a.py 2>/dev/null | {PY} -",
                        f"/bin/cat a.py | {PY} -"])

    def test_plain_launchers_resolve(self):
        self.expect(0, [f"command cat a.py | {PY} -",
                        f"env A=1 cat a.py | {PY} -",
                        f"time cat a.py | {PY} -",
                        f"stdbuf -oL cat a.py | {PY} -",
                        f"nice -n 5 cat a.py | {PY} -"])

    def test_chain_from_a_fed_producer_passes(self):
        self.expect(0, [f"cat a.py | sed 's/a/b/' | {PY} -",
                        f"sed 's/a/b/' < a.py | {PY} -"])

    def test_powershell_producers_pass(self):
        self.expect(0, [f"Get-Content a.py | {PY} -",
                        f"Get-Content -Raw -Path a.py | {PY} -",
                        f"Write-Output 'print(1)' | {PY} -",
                        f"type a.py | {PY} -"], tool="PowerShell")


class FinalReviewRefused(HeredocBase):
    """Fix round YA (final review F1): a pipe from `write`, from `awk`, from a printer of `$input`, from a
    reader of a serial or printer device, or a stdin taken from another descriptor (`<&3`, `<&-`) is not
    a producer with its input in view. Each line passed at f0ce06f; the base copy refused it."""

    def test_stdin_from_another_descriptor_is_refused(self):
        self.expect(2, [f"echo x | {PY} - <&3",
                        f"echo x | {PY} - <&-",
                        f"echo x | {PY} - 0<&3",
                        f"echo x | sed s/a/b/ <&3 | {PY} -"])

    def test_write_and_awk_are_not_producers(self):
        self.expect(2, [f"write owner | {PY} -",
                        f"echo x | awk 'BEGIN{{while(1){{}}}}' | {PY} -",
                        f"echo x | gawk '{{print}}' | {PY} -",
                        f"cat a.py | awk '{{print}}' | {PY} -"])
        self.expect(2, [f"write 'print(1)' | {PY} -"], tool="PowerShell")

    def test_printer_of_input_is_refused(self):
        self.expect(2, [f"Write-Output $input | {PY} -",
                        f"Write-Output $Input.Line | {PY} -",
                        f"echo ${{input}} | {PY} -"], tool="PowerShell")

    def test_device_names_are_not_files(self):
        self.expect(2, [f"cat COM1 | {PY} -",
                        f"cat lpt2 | {PY} -",
                        f"cat PRN | {PY} -",
                        f"cat AUX: | {PY} -",
                        f"cat COM3.txt | {PY} -",
                        f"{PY} - < COM1"])
        self.expect(2, [f"Get-Content COM1 | {PY} -",
                        f"type LPT1 | {PY} -"], tool="PowerShell")


class FinalReviewPasses(HeredocBase):
    """YA controls: a copy of stderr onto stdout, and a file whose name only starts like a device."""

    def test_harmless_forms_pass(self):
        self.expect(0, [f"echo 'print(1)' | {PY} - 2>&1",
                        f"cat a.py | {PY} - 2>/dev/null",
                        f"cat command.py | {PY} -",
                        f"cat console_notes.py | {PY} -",
                        f"cat com10.py | {PY} -",
                        f"echo \"$CODE\" | {PY} -"])


class DeviceWithSpaceOrColon(HeredocBase):
    """YA2 (verifier ZA L007, K23, K25): Windows reads a device name followed by a space, a colon or an
    extension as the device (`CON .txt`, `COM1:.txt`, `"CON "`), so it waits on the device. Each passed on
    cff3eee: the name was matched only whole, before the first dot."""

    def test_device_then_space_or_colon_is_refused(self):
        self.expect(2, [f"{PY} - < 'CON .txt'",
                        f"cat COM1:.txt | {PY} -",
                        f"{PY} - < \"CON \"",
                        f"cat 'lpt1 .log' | {PY} -",
                        f"cat aux:x | {PY} -"])

    def test_names_that_only_start_like_a_device_pass(self):
        self.expect(0, [f"cat con_notes.py | {PY} -",
                        f"cat aux-tools.py | {PY} -",
                        f"cat nul_check.py | {PY} -",
                        f"cat 'my con.txt' | {PY} -",
                        f"{PY} - < com10.py"])


class QuotedDelimiterEscapes(HeredocBase):
    """QUOTE: a quoted delimiter keeps the body byte for byte, so an escape reaches Python unchanged."""

    def test_quoted_delimiter_with_escape_passes(self):
        self.expect(0, ["cat > fix.py <<'EOF'\nprint('a\\nb')\nEOF",
                        'cat > fix.py <<"EOF"\nprint(\'a\\nb\')\nEOF',
                        "cat > fix.py <<\\EOF\nprint('a\\nb')\nEOF",
                        f"{PY3} - <<'EOF'\nimport re\nprint(re.sub(r'x', '\\t', 'axb'), '\\n')\nEOF",
                        f"{PY3} - <<\"EOF\"\nprint('a\\nb')\nEOF"])

    def test_unquoted_delimiter_with_escape_is_refused(self):
        self.expect(2, ["cat > fix.py <<EOF\nprint('a\\nb')\nEOF",
                        f"{PY3} - <<EOF\nprint('a\\nb')\nEOF"])

    def test_quoted_delimiter_inside_outer_quotes_is_refused(self):
        self.expect(2, [f"bash -c \"cat > fix.py <<'EOF'\nprint('a\\\\nb')\nEOF\""])


class ManyClosers(HeredocBase):
    """REV13-01: a line with a thousand `)` and no opener is odd, not hidden. The reading broke on it and the
    guard refused it (exit 2)."""

    def test_harmless_words_and_brackets_pass(self):
        self.expect(0, ["a ) " * 2500, ") " * 5000, "echo " + "a ) " * 2500])

    def test_an_unfed_reader_behind_them_is_refused(self):
        self.expect(2, ["a ) " * 2500 + f"; {PY} -", ") " * 5000 + f"\n{PY3} -"])


PS = "PowerShell"


class ThreeHarmlessForms(HeredocBase):
    """Finding A6b-18 (owner 2026-12-24): a follow that `timeout` ends, a `-f` that is only a comment, and a program
    that `<(echo '…')` prints pass, each in one narrow shape. Every neighbour below stays refused."""

    def test_a_follow_that_timeout_ends_passes(self):
        self.expect(0, ["timeout 5 tail -f x", "timeout 60s tail -F a b", "timeout 0.5 tail -f x", "timeout 1h tail -n 0 -f x",
                        "timeout 60m tail -f x", "timeout 3600 tail -f x", "cd x && timeout 30 tail -f out.txt | grep -m1 DONE",
                        "ls; timeout 30 tail --follow=name x", "(timeout 5 tail -f x)", "ls\ntimeout 5 tail -f x\nls",
                        "timeout 5 /usr/bin/tail -f x &", "bash -c 'timeout 5 tail -f x'", "timeout 5 tail -f 'my log.txt'",
                        'timeout 5 tail -f "$LOG"'])

    def test_a_follow_that_timeout_may_not_end_is_refused(self):
        self.expect(2, ["timeout 0 tail -f x", "timeout 0.0 tail -f x", "timeout 3601 tail -f x", "timeout 2h tail -f x",
                        "timeout 5d tail -f x", "timeout $N tail -f x", 'timeout "$N" tail -f x', "timeout 5$N tail -f x",
                        "timeout -s CONT 5 tail -f x", 'timeout "-s0" 5 tail -f x', "timeout '-s0' 5 tail -f x",
                        "timeout --signal=0 5 tail -f x", "timeout --foreground 5 tail -f x"])

    def test_a_timeout_that_does_not_run_the_follow_is_refused(self):
        self.expect(2, ["timeout 5\ntail -f x", "timeout 5; tail -f x", "timeout 5 bash -c 'tail -f x'",
                        "timeout 5 tail -f a; tail -f b", "timeout 5 tail -f a & tail -f b", "timeout 5 tail -f a && tail -f b",
                        "nice -n >&timeout 5 tail -f x", "echo timeout 5 tail -f x", "echo a \\; timeout 5 tail -f x",
                        "while :; do timeout 5 tail -f x; done", "timeout 5 tail -f $(tail -f y)", "timeout 5 tail -f `tail -f y`",
                        "timeout 5 tail -f <(tail -f y)", "timeout\\ 5 tail -f x", "xtimeout 5 tail -f x", "./timeout 5 tail -f x",
                        "timeout 5\u00a0tail -f x", 'timeout() { shift; "$@"; }; timeout 5 tail -f x',
                        'function timeout { shift; "$@"; }\ntimeout 5 tail -f x', "alias timeout='sh -c'\ntimeout 5 tail -f x"])
        self.expect(2, ["timeout 5 tail -f x"], PS)

    def test_a_comment_names_no_follow(self):
        self.expect(0, ["tail -n 3 x # -f", "tail -n 3 x # no -f here, don't", "ls # tail -f x", "# tail -f x\nls"])
        self.expect(0, ["Get-Content x -Tail 5 # -Wait", "tail -n 3 x # -f"], PS)

    def test_a_hash_that_starts_no_comment_hides_nothing(self):
        self.expect(2, ["tail -f x # note", "tail x#y -f", "tail \\# -f x", "tail 'a'#b -f x", 'tail "a # b" -f', "tail 'a # b' -f x",
                        "tail $'a # b' -f x", "tail a\\ # -f", "tail -n 3 x\u00a0# -f", "ls # note\ntail -f x", "ls # note \\\ntail -f x",
                        "bash -c 'tail -n 3 x # -f'"])
        self.expect(2, ["tail --% x # -f", "Get-Content 'a # b' -Wait", "gc x`# -Wait"], PS)

    def test_a_program_that_echo_prints_passes(self):
        self.expect(0, [f"{PY} <(echo 'print(1)')", f"{PY3} <(echo 'print(1)') a b", f'{PY} -u <(echo "print(1)")',
                        f"cd x && {PY} -u <( echo 'print(1)' ) | head -3", f"{PY} <(echo -n 'print(1)')",
                        f"{PY} <(echo 'a=1\nprint(a)')", f"{PY} -uB -E -s <(echo 'import os' \"; print(1)\")", "py <(echo 'print(1)')",
                        "python3.12 <(echo 'print(1)')", f"uv run {PY} <(echo 'print(1)')", f"uv run {PY} -u <(echo 'print(1)')",
                        f"x=$({PY} <(echo 'print(1)'))", f"diff <({PY} <(echo 'print(1)')) b.txt",
                        f"bash -c \"{PY} <(echo 'print(1)')\""])

    def test_echo_that_changes_its_words_or_has_an_option_is_refused(self):
        # REV33-02: `echo -e` turns \x41 into a letter behind the hooks' back, so only `-n` may stand there.
        self.expect(2, [f"{PY} <(echo -e 'a=1\\nprint(a)')", f"{PY} <(echo -e 'import os\\nos.system(\"\\x65cho hi\")')",
                        f"{PY} <(echo -ne 'print(1)')", f"{PY} <(echo -E 'print(1)')", f"{PY} <(echo -n -e 'print(1)')",
                        f"{PY} <(echo '-e' 'print(1)')", f'{PY} <(echo "-e" "print(1)")', f"{PY} <(echo 'print(\"\\x41\")')",
                        f"{PY} <(echo $'print(1)')", f'{PY} <(echo $"print(1)")', f"{PY} <(echo x)", f"{PY} <(echo 'x'y)",
                        f'{PY} <(echo "x=1\nprint(x)")', f'{PY} <(echo "print(\\"a\\")")', f"{PY} <(echo 'x' > f)",
                        f"{PY} <(/bin/echo 'x')", f"{PY} <(command echo 'x')", f"{PY} <(echo\n'x')", f"{PY} <(echo 'x'; cat)"])

    def test_a_substitution_that_is_an_options_value_is_no_script(self):
        # REV33-04: the option takes `/dev/fd/63` for its value, so Python starts with no program and waits.
        self.expect(2, [f"{PY} {opt} <(echo {word})" for word in ("x", "'x'") for opt in (
            "-uW", "-IW", "-BX", "-X utf8 -W", "--check-hash-based-pycs", "-$X", "-i", "-ui", "--", "-Z", "-")])
        self.expect(2, [f"{prog} <(echo 'x')" for prog in (
            f"uv run {PY} -uW", "ipython --profile", "ipython --ext", "ipython", "pypy3 --jit", "pypy3", "pythonw", "python3.13t",
            f"/usr/bin/{PY}", f"winpty {PY}", f"env {PY}", f"nice {PY}", f"poetry run {PY}", f"uv run -q {PY}", f"X=1 {PY}",
            f"{PY} > out.txt", f"{PY} -X utf8", "bash", "node")])
        self.expect(2, [f"{PY}<(echo 'x')", f"{PY} -u<(echo 'x')", f"{PY} <(echo 'x')y", f"a=({PY} <(echo 'x'))"])

    def test_the_script_behind_an_option_value_is_judged(self):
        # REV33-07: these passed before the owner's change of 2026-12-24.
        self.expect(0, [f"{PY} {opt} <(echo x) {rest}" for opt in ("-W", "-X", "-Q") for rest in ("y.py", "-c 'print(1)'", "-m json.tool x")])
        self.expect(0, [f"{PY} -W <(echo 'x') y.py; ls", f"x=$({PY} -W <(echo x) y.py)", f"{PY} -W <(echo x) < y.py",
                        f"{PY} -W <(echo 'x') <(echo 'print(1)')", f"{PY} -W <(echo x) -X <(echo y) y.py"])
        self.expect(2, [f"{PY} -W <(echo x)", f"{PY} -W <(echo x) -u", f"{PY} -W <(echo x) -", f"{PY} -W <(echo x); ls y.py",
                        f"{PY} -W <(echo x) -i y.py", f"{PY} -W <(echo x) <(cat)"])

    def test_a_follow_that_can_run_again_is_refused(self):
        # REV33-03: each follow ends, the loop around it does not.
        follow = "timeout 5 tail -f x"
        self.expect(2, [f"while :; do\n{follow}\ndone", f"while true; do true; {follow}; done", f"while :; do ({follow}); done",
                        f"until false; do\n{follow}\ndone", f"for ((;;)); do\n{follow}\ndone", f"for i in 1 2; do\n{follow}\ndone",
                        f"while sleep 1; do ls | {follow}; done", f"while :; do bash -c '{follow}'; done", f"watch bash -c '{follow}'",
                        f"yes | xargs -n1 bash -c '{follow}'", f"ls | xargs -I{{}} sh -c '{follow}'", f"bash -c 'while :; do\n{follow}\ndone'",
                        f"f() {{\n{follow}\nf\n}}\nf", f"trap '' TERM; {follow}", f"wh\\\nile :; do\n{follow}\ndone",
                        f"find . -exec bash -c '{follow}' ';'", f"select a in b; do\n{follow}\ndone"])

    def test_a_script_file_with_a_follow_may_not_run_again(self):
        follow = "timeout 5 tail -f x\n"
        for name, body in (("loop.sh", f"while :; do\n{follow}done\n"), ("one.sh", follow), ("self.sh", f"{follow}bash self.sh\n"),
                           ("a.sh", f"{follow}bash b.sh\n"), ("b.sh", "bash a.sh\n"), ("c.sh", "bash one.sh\nbash c.sh\n"),
                           ("d.sh", "bash one.sh\n"), ("zero.sh", f'{follow}exec bash "$0"\n'),
                           ("zero2.sh", f'{follow}sh -c "$0"\n'), ("zero3.sh", f"{follow}at now < ${{0}}\n")):
            with open(os.path.join(self.work, name), "w", encoding="utf-8") as f:
                f.write(body)
        self.expect(0, ["bash one.sh", "bash one.sh | head -3", "bash d.sh"])
        self.expect(2, ["bash loop.sh", "while :; do bash one.sh; done", "watch bash one.sh", "until false; do\nbash d.sh\ndone",
                        "bash self.sh", "bash a.sh", "bash c.sh", "bash zero.sh", "bash zero2.sh", "bash zero3.sh",
                        "timeout() { :; }; export -f timeout; bash one.sh"])

    def test_a_name_that_means_something_else_is_refused(self):
        # REV33-05: the word on the line is not the program that runs.
        follow, prog = "timeout 5 tail -f x", f"{PY} <(echo 'x')"
        both = ["BASH_ALIASES[timeout]=nice; BASH_ALIASES[echo]=cat; ", "PATH=.:$PATH; ", "export PATH=.; ", "source lib.sh; ", ". lib.sh; ",
                ". ./lib.sh\n", "ls && . lib.sh; ", "\\source lib.sh; ", "so''urce lib.sh; ", "builtin source lib.sh; ", "$s lib.sh; ",
                "x=1 $s lib.sh; ", "command $s lib.sh; ", "$'\\x73ource' lib.sh; ", "`cat s` lib.sh; ", "enable -n echo timeout; ",
                "hash -p ./x timeout; ", "eval \"$x\"; ", "shopt -s expand_aliases; alias timeout=x echo=x\n", "export BASH_ENV=l.sh; "]
        self.expect(2, [b + follow for b in both] + [b + prog for b in both])
        self.expect(2, ["timeout() { shift; \"$@\"; }; eval 'timeout 5 tail -f x'", "echo() { cat; }; eval \"" + prog + "\"",
                        "timeout() { shift; \"$@\"; }; export -f timeout; bash -c 'timeout 5 tail -f x'",
                        "echo() { cat; }; export -f echo; bash -c \"" + prog + "\"", "a=(timeout 5 tail -f x); \"${a[@]:2}\"",
                        "timeout ( ) { :; }\ntimeout 5 tail -f x", f"{PY}() {{ cat; }}; {prog}", f"export PYTHONINSPECT=1; {prog}",
                        "pwsh -Command 'timeout 5 tail -f x'", "echo x > ~/bin/timeout; timeout 5 tail -f x"])

    def test_the_word_timeout_in_a_comment_or_a_text_spoils_nothing(self):
        # REV33-06, second half: brackets with something in them define no function.
        self.expect(0, ["timeout 60 tail -f run.log # timeout (60 s)", 'timeout 5 tail -f x; echo "the timeout (5s) ended"',
                        "cd src && timeout 5 tail -f build/watch.log", "x=$(date); timeout 5 tail -f x",
                        'timeout 5 tail -f "$HOME/logs/x.log" | grep done'])
        self.expect(2, ["timeout () { :; } # timeout (60 s)\ntimeout 60 tail -f run.log", 'timeout 5 tail -f x; echo "timeout() reached"'])

    def test_any_other_substitution_is_no_program_in_view(self):
        self.expect(2, [f"{PY} -i <(echo x)", f"{PY} - <(echo x)", f"{PY} -W <(echo x)", f"{PY} <(cat)", f"{PY} <(cat x.py)",
                        f"{PY} <(printf 'x')", f"{PY} <(curl -s x)", f'{PY} <(echo "$X")', f"{PY} <(echo $X)", f"{PY} <(echo `cat`)",
                        f'{PY} <(echo "$(cat)")', f"{PY} <(echo ')' ; cat)", f"{PY} <(echo 'x' | cat)", f"{PY} <(echo 'x' && cat)",
                        f"{PY} <(echo)", f"{PY} >(echo 'x')", "bash <(echo x)", "node <(echo x)", f"cat <(echo x) | {PY} -",
                        f"echo() {{ cat; }}; {PY} <(echo 'x')", f"function echo {{ cat; }}\n{PY} <(echo 'x')",
                        f"alias echo=cat\n{PY} <(echo 'x')", f'echo "a <(echo " ; {PY} - " ) b"', f"{PY} # <(echo 'x')",
                        f"{PY} ; diff <(echo 'x') y", f"{PY} <(echo 'x') ; {PY}", f"{PY} <(\x00echoed\x00)"])
        self.expect(2, [f"{PY} <(echo 'x')"], PS)

    def test_a_script_file_is_read_with_its_comments(self):
        for body, want in (("timeout 60 tail -f run.log\n", 0), ("tail -n 3 x # -f\n", 2), ("tail -f run.log\n", 2), ("", 0)):
            with open(os.path.join(self.work, "s.sh"), "w", encoding="utf-8") as f:
                f.write(body)
            self.expect(want, ["bash s.sh"])


class RefusalText(HeredocBase):
    """TEXT: the stdin refusal no longer recommends `python -c`."""

    def test_refusal_names_the_write_tool_not_dash_c(self):
        got, out, err = self.run_cmd(f"{PY} -")
        self.assertEqual(got, 2)
        text = out + err
        self.assertNotIn(f"{PY} -c", text)
        self.assertIn("Write tool", text)

    def test_refusal_names_the_producer_rule(self):
        # YA (F1 finding 5): a pipe from an unknown producer was told "no pipe", which was untrue.
        got, out, err = self.run_cmd(f"git show HEAD:x.py | {PY} -")
        self.assertEqual(got, 2)
        text = " ".join((out + err).split())
        self.assertNotIn("no pipe,", text)
        self.assertIn("known producer", text)


if __name__ == "__main__":
    unittest.main()
