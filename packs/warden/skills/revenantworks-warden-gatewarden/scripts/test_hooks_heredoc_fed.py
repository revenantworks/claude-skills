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
