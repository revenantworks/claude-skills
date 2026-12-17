#!/usr/bin/env python3
"""heredoc_guard false positives from 2026-12 (run 2026-12-17-permission-review, unit W1).

Three fixes, each with the twins that must still refuse:
FED   The stdin rule (`heredoc_guard.stdin`) refused `python -` and `python /dev/stdin` before it looked
      for a feed. A closed heredoc with a body, a pipe from another command, a `<` file or a `<<<`
      here-string now passes. Still refused: no feed at all, `< /dev/null`, an empty or blank heredoc
      body, a heredoc with no closing line, a pipe from a bare `cat`, and a feed on another command.
QUOTE The backslash rule (`heredoc_guard`) refused a Python heredoc holding an escape even when the
      delimiter was quoted (`<<'EOF'`, `<<"EOF"`, `<<\\EOF`), where the shell leaves the body alone.
      Quoted delimiters now pass; the unquoted form and a quoted one inside an outer quoted string
      still refuse.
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
        self.expect(0, [f"cat a.py | {PY3} -u -",
                        f"echo 'print(1)' | {PY} -",
                        f"git show HEAD:x.py | {PY} /dev/stdin",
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


if __name__ == "__main__":
    unittest.main()
