#!/usr/bin/env python3
"""heredoc_guard.py: PreToolUse hook (matcher Bash|PowerShell) that refuses Python code with
backslash escapes written through a shell heredoc, and Python left waiting on standard input.

A heredoc passes through the shell before Python sees it; an unquoted delimiter
collapses `\\\\` and a mixed quoting habit loses escapes, so a regex such as
`\\bword\\b` can land as something that matches nothing, silently. The Write tool
writes bytes exactly. This hook blocks a heredoc whose target is Python
(`python`, `python3`, `py`, or `cat > *.py`) when its body holds a backslash
escape outside a raw string literal, and says to use the Write tool (rule `heredoc_guard`, soft).
A quoted delimiter (`<<'EOF'`, `<<"EOF"`) the shell itself reads keeps the body byte for byte, so it
passes (owner 2026-12-17); inside an outer string (`bash -c "..."`, backticks) or another heredoc's
body it is refused as before.

It also refuses Python told to read its program from standard input when nothing feeds it (rule
`heredoc_guard.stdin`, hard): a dash, `/dev/stdin`, `/dev/fd/0` or `/proc/self/fd/0` where the
script name goes, for any Python name (python, python3.12t, python2, pythonw, pypy3, py, a full
Windows path), also inside `sh -c`, `bash -c`, `eval`, `pwsh -Command` strings and after a line
continuation or `${IFS}`. A `<` file, a `<<<` here-string or a closed heredoc with a body feeds the
call, and it passes (owner 2026-12-17); so does a pipe from a known producer with its own input in
view: `echo`, `printf` or `Write-Output`, `cat`, `type` or `Get-Content` naming files, or a filter
(`sed`, `tr`, `grep`, `head`, ...) whose own input is such a feed (review RA). No feed, `< /dev/null`,
an empty or unclosed heredoc, and a pipe from anything else (a bare or `-` reader, a filter with no fed
input, a group, a subshell, a variable as the command word, `Read-Host`, any other program) are refused.
In Bash `python <(echo '...')` has a script when the `<( )` holds one `echo` of quoted literal words and
nothing else, so it passes in that plain spelling (owner 2026-12-24; ECHOED, _plain_program and BENT say
which). The raw-text fallback below still refuses every shape.
A Python REPL started with no script, `-c` or `-m` (bare `python`, `python -u`, `python -i`), at the start of a command, is the same hang unless a pipe, a `<` file or a
`<<<` here-string feeds it; so are `ipython`, `python -m code` and `winpty python` (V-K8w2 B10). The
same rule covers bare `node`, `node -`, `node -i`, a bare `sh`/`bash`/`zsh`, `bash -s`, `bash -i` and
`pwsh -Command -` at the start of a command, unless a pipe, a `<` file, a `<<<` here-string or a
heredoc feeds them. `--version`, `-h` and `py --list` pass. An empty or missing heredoc leaves
the call waiting on stdin until it times out; briefs forbade it in prose and it still recurred
(observation 0352), so the barrier is here. Heredoc bodies and quoted strings are not read for the
token: a commit message may name it.

It also refuses a follow with no end (rule `heredoc_guard.follow`, hard): `tail -f`, `tail -F` or
`tail --follow` without `--pid`, and PowerShell `Get-Content -Wait`. Such a watcher never exits when
its wait or its session ends; 24 of them piled up over five days (observation 0403). In Bash
`timeout <n> tail -f` with n up to an hour ends by itself and passes, unless the command can run it again or
give a name on it another meaning (BENT, BENT_FOLLOW), and a comment on the command line names no follow
(owner 2026-12-24). The session-start sweep in follow_sweep.py stops any that slip
through another path.

Fail mode: closed on input it cannot read. An event that is not a JSON object, or a shell call with
no command string, is refused (rule `heredoc_guard.input`, hard; red-team R16, 2026-12-18). The stdin
rule also fails closed: a command over 256 KB, a crash or a check past its time budget is matched as
raw text, and a hit is refused (V-K8w F8, F9). A crash with no hit, a crash outside the check, and a
missing or broken hooklib at import are refused too, with a one-line reason: the guard cannot decide,
so it ends in exit 2, never in exit 1, which would let the call run (S8-06, 2026-12-18).
"""
from __future__ import annotations

import os
import re
import shlex
import sys

CANNOT_DECIDE = ("heredoc guard: the check could not finish (a crash, or its helper module hooklib is "
                 "missing or broken), so the call was refused to be safe; send the command again.")


def _cannot_decide() -> None:
    """S8-06: an error the guard cannot decide past (a crash, or no usable hooklib at import) ends in
    exit 2 with a one-line reason, never in exit 1 (a non-blocking hook error that lets the call run)."""
    try:
        sys.stderr.write(CANNOT_DECIDE + "\n")
        sys.stderr.flush()
    finally:
        sys.exit(2)


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import hooklib as hl  # noqa: E402
except Exception:  # S8-06: missing, or broken (a syntax error, a crash at its import)
    if __name__ == "__main__":
        _cannot_decide()
    raise

HEREDOC = re.compile(r"(?<!<)<<-?\s*(['\"]?)([A-Za-z_][\w]*)\1")
PY_TARGET = re.compile(r"(?i)(?:^|[\s;&|(])(?:[\w./\\-]*[/\\])?(?:python3?|py)(?:\.exe)?(?:\s|$)|>\s*\S+\.py\b")
RAW_STR = re.compile(r"[rR][bB]?(\"\"\"[\s\S]*?\"\"\"|'''[\s\S]*?'''|\"[^\"\n]*\"|'[^'\n]*')"
                     r"|[bB][rR](\"[^\"\n]*\"|'[^'\n]*')")
ESCAPE = re.compile(r"\\[abfnrtv0xuUNdDsSwWbB\\'\"]")


def _outer_quoted(text: str) -> bool:
    """True when `text` ends inside a quote (', $', ", or a backtick): a heredoc opened there sits in
    a string some other shell will read, so its own quotes do not keep the body as typed."""
    state, i, word_start = "", 0, True
    while i < len(text):
        c = text[i]
        if state == "'":
            if c == "'":
                state = ""
        elif state == "$'":
            if c == "\\":
                i += 1
            elif c == "'":
                state = ""
        elif state in ('"', "`"):
            if c == "\\":
                i += 1
            elif c == state:
                state = ""
        elif c == "\\":
            i += 1
        elif c == "#" and word_start:
            nl = text.find("\n", i)
            i = len(text) if nl == -1 else nl
            continue
        elif c == "$" and text.startswith("$'", i):
            state, i = "$'", i + 1
        elif c in ("'", '"', "`"):
            state = c
        word_start = c in " \t\r\n;&|()<>"
        i += 1
    return bool(state)


def _head_lines(lines: list[str]) -> set[int]:
    """Indices of the lines the shell reads as commands: not a heredoc body, not its end line."""
    heads, pending = set(), []
    for n, line in enumerate(lines):
        if pending:
            if line.strip() == pending[0]:
                pending.pop(0)
            continue
        heads.add(n)
        pending = [m.group(2) for m in HEREDOC.finditer(line)]
    return heads


def _literal_heredoc(cmd: str, m: re.Match, lines: list[str], heads: set[int]) -> bool:
    """Owner 2026-12-17: a quoted delimiter (<<'EOF', <<"EOF") the shell itself reads keeps the body
    byte for byte. Not when the heredoc sits in another heredoc's body or inside an outer string
    (`bash -c "..."`, backticks): that text passes through one more round of escape handling."""
    if not m.group(1):
        return False
    n = cmd.count("\n", 0, m.start())
    if n not in heads:
        return False
    col = m.start() - (cmd.rfind("\n", 0, m.start()) + 1)
    before = [lines[k] for k in sorted(heads) if k < n] + [lines[n][:col]]
    return not _outer_quoted("\n".join(before))


def offending(cmd: str) -> bool:
    lines = cmd.split("\n")
    heads = _head_lines(lines)
    for m in HEREDOC.finditer(cmd):
        if _literal_heredoc(cmd, m, lines, heads):
            continue
        head = cmd[:m.start()].splitlines()[-1] if cmd[:m.start()].splitlines() else ""
        line_end = cmd.find("\n", m.end())
        head += cmd[m.end():line_end if line_end != -1 else len(cmd)]
        if not PY_TARGET.search(head):
            continue
        rest = cmd[line_end + 1:] if line_end != -1 else ""
        end = re.search(rf"(?m)^\s*{re.escape(m.group(2))}\s*$", rest)
        body = rest[:end.start()] if end else rest
        if ESCAPE.search(RAW_STR.sub("", body)):
            return True
    return False


# Every Python a shell can start by name: python, python3, python3.12, python3.13t (free-threaded),
# python2, pythonw, pypy, pypy3.10, the py launcher; .exe or not (V-K8w F7).
PY_NAME = re.compile(r"(?i)^(?:i?python(?:\d+(?:\.\d+)*t?)?w?|pypy(?:\d+(?:\.\d+)*)?|py)(?:\.exe)?$")
REPL_MODULES = {"code", "asyncio", "IPython"}  # `python -m code` with nothing after it is a REPL (V-K8w2 B10)
# V-K8w2 B10: other programs that sit waiting on stdin when nothing feeds them.
NODE_NAME = re.compile(r"(?i)^node(?:js)?(?:\.exe)?$")
SH_NAME = re.compile(r"(?i)^(?:sh|bash|zsh|dash|ksh|ash)(?:\.exe)?$")
PWSH_NAME = re.compile(r"(?i)^(?:pwsh|powershell)(?:\.exe)?$")
NODE_DONE = {"-e", "--eval", "-p", "--print", "-v", "--version", "-h", "--help", "--test", "--run", "-c", "--check",
             "--v8-options"}
NODE_VALUE = {"-r", "--require", "--import", "--loader", "--experimental-loader", "--env-file", "--conditions", "-C",
              "--title", "--input-type", "--inspect-port"}
SH_VALUE = {"-o", "+o", "-O", "+O", "--rcfile", "--init-file"}
PWSH_VALUE = {"-executionpolicy", "-ep", "-ex", "-workingdirectory", "-wd", "-outputformat", "-of", "-o",
              "-inputformat", "-if", "-in", "-windowstyle", "-w", "-win", "-configurationname", "-config",
              "-settingsfile", "-settings", "-custompipename"}
OTHER_TAIL = " (nothing feeds its input)"
STDIN_ARGS = {"-", "/dev/stdin", "/dev/fd/0", "/proc/self/fd/0"}
OPT_WITH_VALUE = {"-W", "-X", "-Q"}
INFO_FLAGS = {"-V", "-VV", "--version", "-h", "-?", "--help", "--help-env", "--help-xoptions", "--help-all",
              "-0", "-0p", "--list", "--list-paths"}
OPERATORS = set("();<>|&\n")
LAUNCH = {"time", "nohup", "exec", "env", "sudo", "doas", "nice", "&", "call", "timeout", "!", "winpty"}
RUNNERS = {"uv", "poetry", "pipenv", "pdm", "hatch", "rye", "conda"}  # `<runner> run python`
WRAPPERS = hl.SHELLS | {"eval", "iex", "invoke-expression", "su", "sudo", "doas", "ssh", "watch", "script",
                        "flock", "runuser", "xargs", "nohup", "timeout", "start-process", "saps", "env"}
# The plain branch takes no backslash, so an escape has one reading and an unclosed $'... fails in
# linear time (CodeQL py/redos).
ANSI_C = re.compile(r"\$(['\"])((?:\\.|(?!\1)[^\\])*)\1")
# The stdin shape as raw text, for an event the parser does not read (bad JSON, over 256 KB, a crash).
RAW_STDIN = re.compile(r"(?i)(?:^|[\s;&|(`\"'=])(?:[^\s;&|()]*[\\/])?(?:python[\d.]*t?w?|pypy[\d.]*|py)(?:\.exe)?"
                       r"['\"]?(?:\s+-[^\s;&|]*)*?\s+['\"$]*(?:-|/dev/stdin|/dev/fd/0|/proc/self/fd/0)['\"]*"
                       r"(?=$|[\s;&|)'\"`])")


def raw_reads_stdin(text: str) -> bool:
    joined = hl.CONT_PS.sub(r"\1", hl.CONT_SH.sub(r"\1", text or ""))  # both shells' continuations
    return bool(RAW_STDIN.search(hl.IFS.sub(" ", joined)))


# Owner 2026-12-17: a closed heredoc with a body feeds the call. The stdin view marks each such heredoc
# with this token right after its delimiter; a NUL never comes from a typed command, and any copy in the
# text is removed first, so only the marker step can make one.
FED_MARK = "\x00fed\x00"
# A6b-18 (owner 2026-12-24): `python <(echo 'print(1)')` has a script, and it is plain on the line, so the other
# hooks read it as they read `python -c`. Only one spelling counts (REV33): `echo`, at most `-n`, then words that
# are each in quotes, hold no backslash (an `echo` may read it as an escape) and do not start with a dash. In that
# spelling the word `echo` becomes ECHO_MARK. One pass from left to right takes every quoted text as a unit, so a
# `<(echo …)` inside one is not touched.
MARK = "\x00echoed\x00"
ECHO_MARK = "echo" + MARK
ECHOED = re.compile(r"""(?s)\\.|'[^']*'|"(?:\\.|[^"\\])*"|(?P<open>['"])|"""
                    r"""(?<=[ \t])(?P<sub><\([ \t]*echo)(?P<words>(?:[ \t]+-n)?(?:[ \t]+(?:'(?!-)[^'\\]*'|"(?!-)[^"\\$`\n]*"))+"""
                    r"""[ \t]*\))(?=$|[\s;&|)])""")
# The programs and the flags with no value that may stand before that `<(` (REV33-04): behind any other option the
# `<(…)` can be the option's value, and Python then starts with no program.
ECHO_PROG = re.compile(r"python(?:\d+(?:\.\d+)*)?|py")
ECHO_FLAG = re.compile(r"-[bBdEIOPqRsSuv]+")


def _word(names: str) -> str:
    """A pattern for one of the names as a word of its own: a path may lead to it, `build/watch.log` is not it."""
    return rf"(?<![\w.-])(?:{names})(?:\.exe)?(?![\w./=-])"


# REV33-03 and -05: the two forms above and below pass only while the names on them mean what they say. BENT is what can
# change a name, or hide a word that does: an alias, a function, `source`, `enable`, `hash`, a changed PATH, a command
# word that is a variable or a substitution. It is asked of the whole call, nested and outer texts included, comments
# and quoted text too: a word that is only text costs the loosened form, never more than the refusal from before it.
BENT = re.compile(r"(?i:alias)|\bBASH_|\b(?:PATH|IFS)\b|\bENV=|" + _word("function|sal|nal|enable|hash|source|eval") +
                  r"|(?:^|[\s;&|(){}`])\.[ \t]+[^\s;&|)]"  # `. lib.sh`
                  r"|(?:^|[\s;&|(=])\$['\"]|\$'[^'\n]*\\"
                  r"|(?:^|[;&|(){}\n`!]|\b(?:then|do|else|elif|if|time|command|builtin|exec|env|nohup)[ \t])[ \t]*"
                  r"(?:\w+=\S*[ \t]+)*[^\s=;&|()<>#{`!$]*(?:\$[\w{@*(]|`)")
BENT_ECHO = re.compile(r"\b(?:echo|uv|py[\w.]*)[ \t]*\([ \t\n]*\)|PYTHON(?:INSPECT|STARTUP)")
# A bounded follow must also run once: no loop, no program that repeats a command, no function or array that holds the
# follow, no `$0` (a script's own name), no ignored TERM (a child inherits it), no other shell with its own `timeout`.
BENT_FOLLOW = re.compile(_word("while|until|do|select|repeat|foreach|watch|xargs|parallel|entr|fd|trap|pwsh|powershell|cmd") +
                         r"|\bfor[ \t]*\(\(|\$\{?0(?!\d)|\([ \t\n]*\)|\w\+?=\(|(?:^|\s)-(?:exec|ok)|--exec|ignore-signal|\.ps1\b"
                         r"|[/\\]timeout(?![\w.-])")


def _bent(texts: list[str], also: re.Pattern) -> bool:
    """True when a text holds BENT or `also`, read as typed and with its quotes and backslashes gone (`so''urce`). A
    text of one word is an argument a wrapper's reading split off (`timeout 5 tail -f "$LOG"`); its line is read too."""
    for text in dict.fromkeys(texts):
        hl.check_budget()
        if re.fullmatch(r"[^\s;&|()<>`]*", text):
            continue
        plain = hl.real_marks(hl.join_lines(text))
        if any(p.search(v) for v in (plain, re.sub(r"\$(?=['\"])|['\"\\]", "", plain)) for p in (BENT, also)):
            return True
    return False


MARK_END = re.compile(r"$|[\s;&|<>()]")


def _fed_heredocs(lines: list[str], h: int, names: list[str]) -> list[bool]:
    """For the heredocs opened on head line h, in order: True when the closing line is there and the
    body between holds a non-blank line. Bodies follow one another, as the shell reads them."""
    out, k = [], h + 1
    for name in names:
        body, closed = False, False
        while k < len(lines):
            line = lines[k]
            k += 1
            if line.strip() == name:
                closed = True
                break
            body = body or bool(line.strip())
        out.append(closed and body)
    return out


def _without_heredoc_bodies(cmd: str, mark: bool = False) -> str:
    """The command with every heredoc body (and its end line) removed; head lines stay. With `mark`, a
    heredoc that is closed and holds a body gets FED_MARK after its delimiter (the stdin rule's feed)."""
    if mark:
        cmd = cmd.replace(FED_MARK, " ")
    lines = cmd.split("\n")
    out, pending = [], []
    for h, line in enumerate(lines):
        if pending:
            if line.strip() == pending[0]:
                pending.pop(0)
            continue
        found = list(HEREDOC.finditer(line))
        pending = [m.group(2) for m in found]
        if mark and found:
            for m, fed in reversed(list(zip(found, _fed_heredocs(lines, h, pending)))):
                if fed and MARK_END.match(line, m.end()):
                    line = line[:m.end()] + " " + FED_MARK + " " + line[m.end():]
        out.append(line)
    return "\n".join(out)


def _mark_echo(text: str, plain: bool) -> str:
    """The text with ECHO_MARK for the `echo` of each `<(echo '…')` in its one spelling. Left as it is when `plain`
    is False (PowerShell, or a call that can give a name another meaning) or a quote never closes."""
    text = text.replace(MARK, " ")
    if not plain or "<(" not in text or any(m.group("open") for m in ECHOED.finditer(text)):
        return text
    return ECHOED.sub(lambda m: m.group("sub") + MARK + m.group("words") if m.group("sub") else m.group(0), text)


def _shell_tokens(text: str) -> list[str]:
    """Words outside quotes, with shell operators as their own tokens. A quoted string is one
    word (its quotes removed), so `echo "python -"` never reads as a python call."""
    try:
        lex = shlex.shlex(text, posix=True, punctuation_chars="();<>|&\n")
        lex.whitespace = " \t\r"
        lex.whitespace_split = True
        lex.commenters = ""
        return list(lex)
    except ValueError:  # an unbalanced quote: drop quoted spans, split the rest
        rough = re.sub(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", " _q_ ", text)
        return re.sub(r"([();<>|&\n])", r" \1 ", rough).split()


def _command_start(toks: list[str], i: int) -> bool:
    """True when toks[i] is the program a simple command runs (past assignments and launchers)."""
    k = i - 1
    while k >= 0 and not set(toks[k]) <= OPERATORS:
        k -= 1
    k += 1
    while k < i:
        t = toks[k]
        if hl.ASSIGNS.match(t) or t.lower() in LAUNCH or t.startswith("-") or re.fullmatch(r"\d+[smhd]?", t):
            k += 1
        elif t.lower() in RUNNERS and k + 1 < i and toks[k + 1].lower() == "run":
            k += 2
        else:
            return False
    return True


def _fed(toks: list[str], i: int, j: int) -> bool:
    """True when something feeds the call's stdin: a pipe before it, a `<` file or `<<<` after it."""
    k = i - 1
    while k >= 0 and not set(toks[k]) <= OPERATORS:
        k -= 1
    if k >= 0 and toks[k] in ("|", "|&"):
        return True
    while j < len(toks) and toks[j] not in (";", "|", "||", "&&", "&", "\n", "(", ")"):
        if toks[j] in ("<", "<<<"):
            return True
        j += 1
    return False


SEG_END = {";", "|", "|&", "||", "&&", "&", "\n", "(", ")"}
NULL_INPUTS = {"null", "nul", "con", "$null", "-"}
# Review RA, unit XA: a pipe feeds only from a known producer with its own input in view. PRINTERS print
# their arguments; READERS print the files they name; FILTERS read stdin to its end and pass it on, so
# they feed only when their own input does (a `<` file, a fed heredoc, or a fed producer up the chain).
# Any other program on the left of the pipe, a group, a subshell or a variable as the command word, is
# not a feed: the hook cannot see that it ends.
# Fix round YA (final review F1): `write` left PRINTERS (in Bash it is the terminal-message program, which
# reads stdin) and `awk`/`gawk` left FILTERS (a BEGIN block may never read its input or never end).
PRINTERS = {"echo", "printf", "write-output"}
READERS = {"cat", "tac", "type", "get-content", "gc"}
FILTERS = {"cat", "tac", "tr", "base64", "sed", "grep", "egrep", "fgrep", "head", "sort",
           "uniq", "cut", "rev", "nl", "fold", "fmt", "tee"}
# YA: a Windows device name read as a file (`cat COM1`, `< LPT1`), with or without an extension or colon,
# waits on the device; `$input` is PowerShell's pipeline enumerator, not text the hook can see.
# YA2 (verifier ZA L007, K23, K25): a device name followed by a space, a colon or a dot is the device too
# (`CON .txt`, `COM1:.txt`, `"CON "`), so the name is matched at the start of the file name, up to one of
# those or the end; `com10.py`, `console_notes.py` and `con_notes.py` stay files.
DEVICE = re.compile(r"(?i)(?:con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³]|conin\$|conout\$)(?=$|[\s:.])")
HOST_INPUT = re.compile(r"(?i)\$(?:\{input\}|input\b)")


def _stdin_dup(t: str) -> bool:
    """YA: a stdin operator the hook cannot follow: `<&3` (a copy of another descriptor), `<&-` (closed),
    `<>` (read-write). Its source is out of view, so it never counts as a feed."""
    return t.startswith("<") and t not in ("<", "<<", "<<<") and "(" not in t
PS_VALUE_PARAMS = {"-encoding", "-totalcount", "-tail", "-head", "-first", "-last", "-readcount", "-delimiter",
                   "-stream", "-filter", "-include", "-exclude", "-credential"}
PS_PATH_PARAMS = {"-path", "-literalpath", "-pspath", "-lp"}


def _segment(toks: list[str], i: int) -> tuple[int, int]:
    """The bounds [a, b) of the simple command that holds toks[i]."""
    a = i
    while a > 0 and toks[a - 1] not in SEG_END:
        a -= 1
    b = i
    while b < len(toks) and toks[b] not in SEG_END:
        b += 1
    return a, b


def _null_input(word: str) -> bool:
    """True for a `<` file that gives nothing: /dev/... and /proc/..., NUL, CON, $null, `-`, or a
    word the hook cannot read (a variable or substitution)."""
    w = word.strip("'\"")
    if not w or "$" in w or "`" in w or set(w) <= OPERATORS:
        return True
    low = w.replace("\\", "/").lower()
    base = low.rsplit("/", 1)[-1].rstrip(":")
    return (low.lstrip("/").startswith(("dev/", "proc/")) or base in NULL_INPUTS
            or bool(DEVICE.match(base)))


def _stdin_fed(toks: list[str], i: int) -> bool:
    """Owner 2026-12-17: True when something the hook can see feeds the stdin of the command at toks[i].
    The last stdin redirect of the command decides: a `<` file (not /dev/null and the like), a `<<<`
    word, or a heredoc the stdin view marked as closed with a body. With no redirect, a pipe feeds it
    only from a known producer with its own input in view (_pipe_fed, review RA).
    A redirect on a numbered descriptor (`3<<EOF`) is not stdin."""
    a, b = _segment(toks, i)
    verdict = None
    for k in range(a, b):
        t = toks[k]
        if t not in ("<", "<<", "<<<") and not _stdin_dup(t):
            continue
        if k > a and toks[k - 1].isdigit() and toks[k - 1] != "0":
            continue
        if _stdin_dup(t):
            verdict = False
            continue
        nxt = toks[k + 1] if k + 1 < b else ""
        if t == "<":
            verdict = not _null_input(nxt)
        elif t == "<<<":
            verdict = bool(nxt) and not set(nxt) <= OPERATORS
        else:
            verdict = k + 2 < b and toks[k + 2] == FED_MARK
    if verdict is not None:
        return verdict
    return _pipe_fed(toks, a)


def _launched(words: list[str]) -> list[str]:
    """The words past leading assignments and plain launchers (`command`, `builtin`, `stdbuf`, `nice`,
    `time`, `env` with only assignments). A launcher used another way (`command -v`, `env -i`) is left
    as the command word, which no producer list holds."""
    while words and SH_ASSIGN.match(words[0]):
        words = words[1:]
    while words:
        w = words[0].lower()
        rest = words[1:]
        if w in ("command", "builtin"):
            if rest and rest[0].startswith("-"):
                if rest[0] != "-p":
                    return words
                rest = rest[1:]
        elif w == "time":
            rest = rest[1:] if rest and rest[0] == "-p" else rest
        elif w in ("stdbuf", "nice"):
            while rest and rest[0].startswith("-") and rest[0] != "-":
                opt, rest = rest[0], rest[1:]
                if opt in ("-i", "-o", "-e", "-n") and rest:
                    rest = rest[1:]
        elif w == "env":
            while rest and SH_ASSIGN.match(rest[0]):
                rest = rest[1:]
        else:
            return words
        words = rest
    return words


def _reader_files(args: list[str]) -> bool:
    """True when a reader (`cat`, `type`, `Get-Content`) names at least one file and every operand it
    reads is a file: no `-`, /dev/stdin and the like, variable or substitution, and no `-Wait`."""
    ops, k = [], 0
    while k < len(args):
        w, low = args[k], args[k].lower()
        k += 1
        if w == "--":
            ops.extend(args[k:])
            break
        if w.startswith("-") and w != "-":
            if low.startswith("-w"):
                return False  # Get-Content -Wait follows the file and never ends
            if low in PS_PATH_PARAMS and k < len(args):
                ops.append(args[k])
                k += 1
            elif low in PS_VALUE_PARAMS:
                k += 1
            continue
        ops.append(w)
    return bool(ops) and not any(_null_input(w) for w in ops)


def _pipe_fed(toks: list[str], a: int) -> bool:
    """Review RA, unit XA: True when the command left of the pipe that ends at toks[a - 1] is a known
    producer with its own input in view. A printer (`echo`, `printf`, `Write-Output`) feeds; a reader
    feeds when it names files only; a filter, or a reader with no file, feeds only when its own stdin is
    fed (a `<` file, a fed heredoc or `<<<` word, or a fed producer up the chain). Anything else is not
    a feed: a group, a subshell, a variable or substitution as the command word or in an argument, any
    other program, or a PowerShell command that reads the host (`Read-Host`, `$input`)."""
    if a == 0 or toks[a - 1] not in ("|", "|&"):
        return False
    s = a - 1
    while s > 0 and toks[s - 1] not in SEG_END:
        s -= 1
    seg, words, redir, k = toks[s:a - 1], [], None, 0
    while k < len(seg):
        t = seg[k]
        if not set(t) <= OPERATORS:
            words.append(t)
            k += 1
            continue
        fd = words.pop() if words and words[-1].isdigit() and k > 0 and seg[k - 1] == words[-1] else None
        nxt = seg[k + 1] if k + 1 < len(seg) else ""
        if _stdin_dup(t) and fd in (None, "0"):
            redir = False
        elif t in ("<", "<<", "<<<") and fd in (None, "0"):
            if t == "<":
                redir = not _null_input(nxt)
            elif t == "<<<":
                redir = bool(nxt) and not set(nxt) <= OPERATORS
            else:
                redir = k + 2 < len(seg) and seg[k + 2] == FED_MARK
        k += 2
        if k < len(seg) and seg[k] == FED_MARK:
            k += 1
    if any("$(" in w or "`" in w or "<(" in w or HOST_INPUT.search(w) for w in words):
        return False
    words = _launched(words)
    if not words or words[0][:1] in ("$", "{", "}", "@", "`", "'", '"'):
        return False
    prog = re.sub(r"(?i)\.exe$", "", re.split(r"[\\/]", words[0])[-1]).lower()
    if prog in PRINTERS:
        return True
    if prog in READERS and _reader_files(words[1:]):
        return True
    if prog not in FILTERS or any(w.lower().startswith("-w") for w in words[1:] if prog in READERS):
        return False
    if redir is not None:
        return redir
    return _pipe_fed(toks, s)


SH_ASSIGN = re.compile(r"^[A-Za-z_]\w*=")


def _plain_program(toks: list[str], i: int, j: int) -> bool:
    """True when toks[i:j] is python, python3, a versioned python or py with only flags that take no value, at the
    start of its command or right behind `uv run`, and `<(echo '…')` in its one spelling follows."""
    if toks[j:j + 2] != ["<(", ECHO_MARK] or not ECHO_PROG.fullmatch(toks[i]) or \
            not all(ECHO_FLAG.fullmatch(a) for a in toks[i + 1:j]):
        return False
    k = i - 2 if toks[max(0, i - 2):i] == ["uv", "run"] else i
    before = toks[k - 1] if k else "\n"
    if before.startswith("(") and k > 1 and toks[k - 2].endswith("="):
        return False  # `a=(python <(…))` is a list of words
    return before == "<(" or set(before) <= set(";&|\n(")


def _drop_echo_value(toks: list[str], j: int) -> bool:
    """REV33-07: when, in Bash, a `<(echo …)` of literal words is the value of the option at toks[j], take both out and return
    True, so what stands behind them (a script, `-c`, a `-`, nothing) is judged by itself."""
    if hl.is_powershell() or toks[j + 1:j + 2] != ["<("] or toks[j + 2:j + 3] not in (["echo"], [ECHO_MARK]):
        return False
    k = j + 3
    while k < len(toks) and not set(toks[k]) <= OPERATORS and not set(toks[k]) & set("$`"):
        k += 1
    if k == len(toks) or not toks[k].startswith(")"):
        return False
    toks[j:k + 1] = [toks[k][1:]] if toks[k][1:] else []
    return True


def _check_tokens(toks: list[str]) -> str:
    toks = list(toks)
    for i, tok in enumerate(toks):
        if SH_ASSIGN.match(tok):
            continue  # `py=/x/python3`: a value, never a program (observation 0384)
        name = re.split(r"[\\/]", tok)[-1]
        runtime = tok.startswith("$") and "py" in tok.lower()  # $PY -, ${PYTHON} -
        if not (PY_NAME.match(name) or runtime):
            continue
        j, script, info, interactive, fed = i + 1, False, False, False, False
        while j < len(toks) and not set(toks[j]) <= OPERATORS:
            a = toks[j]
            if a in STDIN_ARGS:
                if not _stdin_fed(toks, i):
                    return f"{name} {a}"
                fed = True
                break
            if a == "--":
                if j + 1 < len(toks) and toks[j + 1] in STDIN_ARGS:
                    if not _stdin_fed(toks, i):
                        return f"{name} -- {toks[j + 1]}"
                    fed = True
                    break
                script = j + 1 < len(toks) and not set(toks[j + 1]) <= OPERATORS
                break
            if a == "-m" and j + 1 < len(toks) and toks[j + 1] in REPL_MODULES and \
                    (j + 2 >= len(toks) or set(toks[j + 2]) <= OPERATORS):
                interactive = True
                break
            if a in ("-c", "-m") or not a.startswith("-"):
                script = True
                break
            if a in INFO_FLAGS:
                info = True
            if not a.startswith("--") and a[1:2] not in ("W", "X", "Q") and "i" in a[1:]:
                interactive = True
            if a in OPT_WITH_VALUE and _drop_echo_value(toks, j):
                continue
            j += 2 if a in OPT_WITH_VALUE else 1
        script = script or _plain_program(toks, i, j)
        if fed or runtime or not _command_start(toks, i):
            continue
        if ((not script and not info) or interactive) and not _fed(toks, i, j):
            return f"{name} (an interactive Python with no script)"
    return ""


def _waits(toks: list[str], i: int, j: int, name: str) -> bool:
    """Scan one call's arguments toks[i+1:j]; True when node, a POSIX shell or PowerShell would sit
    reading stdin: no script and no inline code, a `-` script, `bash -s`, `-i`, `pwsh -Command -`."""
    args = toks[i + 1:j]
    if NODE_NAME.match(name):
        k, interactive = 0, False
        while k < len(args):
            a = args[k]
            if a == "-":
                return True
            if a in NODE_DONE or a.split("=", 1)[0] in NODE_DONE:
                return False
            if a in ("-i", "--interactive"):
                interactive = True
            elif a in NODE_VALUE:
                k += 1
            elif not a.startswith("-"):
                return interactive
            k += 1
        return True
    if SH_NAME.match(name):
        k, stdin = 0, False
        while k < len(args):
            a = args[k]
            if a in ("--version", "--help"):
                return False
            if a in SH_VALUE:
                k += 2
                continue
            if a in ("-", "--"):
                return stdin or k + 1 >= len(args)
            if a.startswith("-") and not a.startswith("--"):
                if "c" in a[1:]:
                    return False
                stdin = stdin or "s" in a[1:]  # `-i` with no script is caught at the end anyway
            elif not a.startswith("-"):
                return stdin
            k += 1
        return True
    if PWSH_NAME.match(name):
        k = 0
        while k < len(args):
            a = args[k]
            low = a.lower()
            n = low.lstrip("-/")
            if hl.is_encoded_flag(a) or low in ("-v", "-version", "-h", "-help", "-?", "/?"):
                return False
            if a[:1] in "-/" and n and ("command".startswith(n) or "file".startswith(n)):
                return k + 1 < len(args) and args[k + 1] == "-"
            if low in PWSH_VALUE:
                k += 2
                continue
            if not a.startswith(("-", "/")):
                return False
            k += 1
        return True
    return False


def _check_others(toks: list[str]) -> str:
    """V-K8w2 B10: node, sh/bash/zsh, pwsh at the start of a command, left reading stdin with nothing
    feeding it. A pipe, a `<` file, a `<<<` here-string or a heredoc feeds it."""
    for i, tok in enumerate(toks):
        if SH_ASSIGN.match(tok):
            continue  # `src=/x/mods/dash`: a value, never a program (observation 0384)
        name = re.split(r"[\\/]", tok)[-1]
        if not (NODE_NAME.match(name) or SH_NAME.match(name) or PWSH_NAME.match(name)):
            continue
        if not _command_start(toks, i):
            continue
        j = i + 1
        while j < len(toks) and not set(toks[j]) <= OPERATORS:
            j += 1
        if not _waits(toks, i, j, name) or _fed(toks, i, j):
            continue
        if any(t == "<<" for t in toks[j:next((m for m in range(j, len(toks)) if toks[m] in
                                                  (";", "|", "||", "&&", "&", "\n")), len(toks))]):
            continue  # a heredoc feeds it
        return " ".join([name] + toks[i + 1:j]) + OTHER_TAIL
    return ""


# Observation 0384: a quoted string assigned to a variable is a value, never a program. Once the tokenizer
# drops its quotes, `$src='x/mods/dash'` would read as the dash shell at the start of a command, so the
# value becomes a placeholder first. PowerShell allows spaces around `=`; a shell assignment has none. A
# double-quoted value that holds `$` or a backtick is left alone: a substitution in it is read on its own.
QUOTED_ASSIGN = re.compile(r"""(?<![\w$])(\$[A-Za-z_][\w:]*\s*=\s*|[A-Za-z_]\w*=)('[^'\n]*'|"[^"$`\n]*")""")
RUNTIMES = (PY_NAME, NODE_NAME, SH_NAME, PWSH_NAME)


def _resolve_runtime_vars(t: str) -> str:
    """A quoted runtime name assigned to a variable: each later `$x` or `${x}` reads as that runtime, so
    `$x='bash'; & $x -c 'python -'` stays a shell in program position once the value itself is neutral
    (ADV1 HK-1, a regression from the 0384 fix). A path or plain value is untouched."""
    for m in list(QUOTED_ASSIGN.finditer(t)):
        base = re.split(r"[\\/]", m.group(2)[1:-1].strip())[-1]
        if not any(r.match(base) for r in RUNTIMES):
            continue
        name = re.escape(m.group(1).lstrip("$").split("=")[0].strip())
        tail = re.sub(rf"\$\{{{name}\}}|\${name}\b", lambda _: base, t[m.end():], flags=re.I)
        t = t[:m.end()] + tail
    return t


def _views(text: str, plain: bool) -> list[str]:
    """The text as the shell reads it: continuations joined, ${IFS} as a space, $'-' as '-', comments and
    heredoc bodies gone, quoted assignment values neutral, `<(echo '…')` marked when `plain`; plus the same with
    backslashes as slashes (C:\\Python313\\python.exe)."""
    t = hl.IFS.sub(" ", hl.real_marks(hl.join_lines(text)))
    t = ANSI_C.sub(lambda m: "'" + m.group(2) + "'", t)
    t = _mark_echo(_without_heredoc_bodies(hl.strip_comments(t), mark=True), plain)
    t = QUOTED_ASSIGN.sub(lambda m: m.group(1) + "_q_", _resolve_runtime_vars(t))
    # B1 (observation 0392): a quoted element of a literal array or list (`@('dash', 'privacy')`) is a
    # value. After `@(` or a comma, or before a comma, no shell runs it as a program.
    t = ARRAY_HEAD.sub(lambda m: m.group(1) + "_q_", t)
    t = ARRAY_TAIL.sub(lambda m: "_q_" + m.group(2), t)
    return [t, t.replace("\\", "/")] if "\\" in t else [t]


ARRAY_HEAD = re.compile(r"""(@\(\s*|,\s*)('[^'\n]*'|"[^"$`\n]*")""")
ARRAY_TAIL = re.compile(r"""('[^'\n]*'|"[^"$`\n]*")(\s*,)""")


# Observation 0384 (the 0377 program-position rule, applied to shell names): a wrapper runs a string only
# when it is a program. A wrapper name counts in program position: first on the segment (past `NAME=` and
# `$name =` assignments), right after a launcher such as sudo, env, xargs, nohup, time, exec, nice, timeout
# or command (its flags and counts skipped), after `<runner> run`, or after a flag that hands a program on
# (find -exec, rg --pre). Past that position a path (`-Path x/mods/dash`), a quoted string
# (`grep -n "dash"`), a quoted assignment value and a word a plain reader only reads (hooklib.plain_args)
# never count. A bare word beside an unknown program (`docker exec c bash -c ...`) keeps the old reading.
PASS_ON = hl.LAUNCHERS | LAUNCH | WRAPPERS | hl.EXECUTORS
ASSIGN_TOK = re.compile(r"^(\$?)[A-Za-z_][\w:]*\s*=(.*)$", re.S)


def _program_positions(toks: list[str]) -> set[int]:
    found, expect = set(), True
    for k, t in enumerate(toks):
        if not expect:
            expect = bool(hl.HANDS_ON.match(hl.unquote(t)))
            continue
        a = ASSIGN_TOK.match(t)
        if a:
            value = a.group(2)
            if not (a.group(1) and value and value[:1] not in "'\""):
                continue  # NAME=value, `$name=`, `$name='literal'`: a value; the program comes after it
        elif t == "=" or (re.match(r"^\$[A-Za-z_][\w:]*$", t) and k + 1 < len(toks) and toks[k + 1][:1] == "="):
            continue  # `$x = prog`: the program follows the `=`
        elif t[:1] == "=" or (k and toks[k - 1] == "=" and t[:1] in "'\""):
            value = t[1:] if t[:1] == "=" else t
            if not value or value[:1] in "'\"":
                continue  # `$x ='literal'`, `$x = 'literal'`: a value
        elif k and (t.startswith("-") or hl.COUNT_ARG.match(t)):
            continue  # a launcher's own flag or count (nice -n 10, timeout 5)
        else:
            value = t
        found.add(k)
        p = hl.prog(value)
        if p in PASS_ON or t in PASS_ON or (p in RUNNERS and k + 1 < len(toks) and toks[k + 1].lower() == "run"):
            continue
        if p == "run" and k and hl.prog(toks[k - 1]) in RUNNERS:
            continue
        expect = False
    return found


def _runs_wrapper(toks: list[str]) -> bool:
    """True when a shell wrapper on the segment is a program, so its quoted strings are what it runs."""
    pos = _program_positions(toks)
    plain = hl.plain_args(toks)
    for k, t in enumerate(toks):
        a = ASSIGN_TOK.match(t)
        value = a.group(2) if a else t
        if hl.prog(value) not in WRAPPERS:
            continue
        if k in pos:
            return True
        if a or value[:1] in "'\"" or re.search(r"[\\/]", hl.unquote(value.strip("(){}&@ \t"))):
            continue  # an assignment value, a quoted string or a path segment
        if plain and plain[0] <= k < plain[1]:
            continue  # a word a plain reader or printer only reads (observation 0377)
        return True
    return False


def _names_program(toks: list[str], k: int, pos: set[int]) -> bool:
    """A quoted word in program position is the program itself (`"$X/pwsh.exe" -Command ...`), never a string a
    wrapper runs; unwrapping it read the bare path as a pwsh with no arguments. A quoted word after a flag
    (`bash -c "..."`) or a wrapper (`eval '...'`) is still code the wrapper runs."""
    return k in pos and (k == 0 or (not toks[k - 1].startswith("-") and hl.prog(toks[k - 1]) not in WRAPPERS))


def _inner_texts(text: str, depth: int = 0) -> list[str]:
    """The text, and every string a shell wrapper on it runs (sh -c, bash -c, eval, pwsh -Command,
    an -EncodedCommand), recursively (V-K8w F6). A wrapper unwraps only its own command's strings."""
    out = [text]
    if depth >= hl.MAX_DEPTH:
        return out
    try:
        # A backtick inside a printed single-quoted word or a quoted heredoc body that cat, git or an
        # interpreter reads is a character, not a command (observation 0392); a wrapper's string is still
        # unwrapped below and scanned on its own.
        subs = hl.substitutions(hl.literal_view(text, hl.is_powershell()))
    except hl.Unparseable:
        subs = []
    joined, *calm = hl.readings(text)
    out += calm  # an odd quote that is only text hides commands from the plain reading: read both
    subs += [s for s in hl.shell_reading(joined, bool(hl.is_powershell())).inner if s.strip() and s not in subs]
    for s in subs:
        out += _inner_texts(s, depth + 1)
    for seg in [s for t in (joined, *calm) for s in hl.segments(_without_heredoc_bodies(hl.strip_comments(t)))]:
        # An array element is a value, never a wrapper or the string a wrapper runs (B1, 0392).
        toks = hl.tokens(ARRAY_TAIL.sub(lambda m: "_q_" + m.group(2), ARRAY_HEAD.sub(lambda m: m.group(1) + "_q_", seg)))
        progs = [hl.prog(t) for t in toks]
        if not _runs_wrapper(toks):
            continue
        pos = _program_positions(toks)
        for k, t in enumerate(toks):
            if _names_program(toks, k, pos):
                continue
            if len(t) > 2 and t[0] == t[-1] and t[0] in "'\"":
                out += _inner_texts(t[1:-1], depth + 1)
            elif hl.is_encoded_flag(t) and k + 1 < len(toks) and any(p in hl.PS for p in progs):
                try:
                    out += _inner_texts(hl.decode_ps(toks[k + 1]), depth + 1)
                except hl.Unparseable:
                    pass
    for words, k, inner in [] if hl.is_powershell() else hl.handed_words(_without_heredoc_bodies(joined)):
        if _runs_wrapper(words) and not _names_program(words, k, _program_positions(words)):
            out += _inner_texts(inner, depth + 1)
    return out


def python_reads_stdin(cmd: str) -> str:
    """The offending call (`python -`), or "" when no Python call waits on stdin."""
    resolved = _resolve_runtime_vars(cmd)  # `$x='bash'; & $x -c '...'` unwraps like `bash -c '...'`
    texts = _inner_texts(cmd) + (_inner_texts(resolved) if resolved != cmd else [])
    plain = "<(" in cmd and not hl.is_powershell() and not _bent([cmd, *texts], BENT_ECHO)
    for text in dict.fromkeys(texts):
        hl.check_budget()
        for view in _views(text, plain):
            toks = _shell_tokens(view)
            slip = _check_tokens(toks) or _check_others(toks)
            if slip:
                return slip
    return ""


FOLLOW_TAIL = re.compile(r"(?:^|[\s;&|(`])((?:[\w./\\:-]*[/\\])?tail(?:\.exe)?)(?=\s)([^;&|\n]*)")
FOLLOW_FLAG = re.compile(r"(?:^|\s)(?:-[A-Za-z0-9]*[fF][A-Za-z0-9]*|--follow(?:=\S*)?)(?=\s|$)")
FOLLOW_PID = re.compile(r"--pid[=\s]")
FOLLOW_PS = re.compile(r"(?i)(?:^|[\s;|(])(?:Get-Content|gc)(?=\s)[^;|\n]*\s-Wait\b")
QUOTED = re.compile(r"'[^'\n]*'|\"[^\"\n]*\"")
# A6b-18 (owner 2026-12-24): `timeout 60 tail -f x` ends by itself. Only this shape counts: `timeout` as the first
# word of its command (a line start, or behind `;`, `&`, `|` or `(`), a plain number up to an hour, no option (`-s0`
# sends no signal that ends anything), tail right behind it, and nothing in the call that BENT or BENT_FOLLOW names.
TIMED = re.compile(r"(?:^|(?<![<>\\])[&|]|(?<!\\)[\n;(])[ \t]*timeout[ \t]+(\d{1,4}(?:\.\d{1,3})?)([smh]?)[ \t]+$")
FOLLOW_REASON = ("heredoc guard: `{slip}` follows a file with no end: the process outlives the wait and the "
                 "session, and 24 such watchers once piled up for days (observation 0403). Wait with an end "
                 "condition instead: the Bash tool's run_in_background notice, an `until grep -q <marker> <log>; "
                 "do sleep 30; done` loop, `tail --pid=<producer pid> -f`, or `timeout 60 tail -f` (up to an hour).")


def raw_follow(text: str) -> bool:
    """A follow with no end, sought in the raw text: for a line that ran out of time."""
    return bool(FOLLOW_PS.search(text)) or any(FOLLOW_FLAG.search(m.group(2)) and not FOLLOW_PID.search(m.group(2))
                                               for m in FOLLOW_TAIL.finditer(text))


SCRIPT_WORD = re.compile(r"(?i)\.(?:sh|bash|zsh|ps1)$")


def _scripts_run(text: str) -> list[str]:
    """Script files the text runs (B8, observation 0439): `bash x.sh`, `sh x.sh`, `pwsh -File x.ps1`,
    or a script path as the command word (`./x.sh`)."""
    found = []
    for seg in [s for t in hl.readings(text) for s in hl.segments(_without_heredoc_bodies(hl.strip_comments(t)))]:
        line = hl.Words(hl.tokens(seg))
        for at in hl.command_places(line.words):
            first, rest = hl.unquote(line.words[at]), line.words[at + 1:at + 65]
            name = re.split(r"[\\/]", first)[-1]
            if SH_NAME.match(name):
                script = hl.script_word(hl.prog(name), rest)
                opts = rest[:rest.index(script)] if script else rest
                if not any("c" in t[1:] for t in opts if t.startswith("-") and not t.startswith("--")):
                    found += [hl.unquote(t) for t in ([script] if script else line.inputs)]
            elif PWSH_NAME.match(name):
                found += [hl.unquote(b) for a, b in zip(rest, rest[1:]) if a.lower() in ("-file", "-f")]
            elif SCRIPT_WORD.search(first):
                found.append(first)
    return found


def _timed(view: str, at: int) -> bool:
    """True when `timeout <n>` starts the program at view[at] and ends it within an hour (TIMED)."""
    m = None if hl.is_powershell() else TIMED.search(view, max(0, at - 80), at)
    return bool(m) and 0 < float(m.group(1)) * {"m": 60, "h": 3600}.get(m.group(2), 1) <= 3600


def unbounded_follow(cmd: str, cwd: str = "", depth: int = 0, outer: tuple[str, ...] = (), ran: tuple[str, ...] = (),
                     again: bool = False) -> str:
    """The offending follow (`tail -f`, `tail -F`, `tail --follow`, `Get-Content -Wait`) with no --pid
    or `timeout` bound, or "". Quoted text is not read (a commit message may name it), nor is a comment on
    the command line itself; a wrapper's string is, and so is a script file the line runs (B8, observation
    0439), both with their comments. For a script file, `outer` holds the texts that led to it, `ran` the names
    of the scripts on the way, and `again` says that one of those names itself or an earlier one (REV33-03)."""
    again = again or any(name in cmd for name in ran)
    once = None
    texts = list(dict.fromkeys(_inner_texts(cmd)))
    line = [] if depth else [cmd, *hl.readings(cmd)]
    for text in texts:
        plain = hl.real_marks(hl.join_lines(text))
        # A quoted word stays a word in the view: `timeout "-s0" 5 tail -f x` has an option.
        view = QUOTED.sub(" ' ", _without_heredoc_bodies(hl.strip_comments(plain) if text in line else plain))
        for m in FOLLOW_TAIL.finditer(view):
            args = m.group(2)
            if not FOLLOW_FLAG.search(args) or FOLLOW_PID.search(args):
                continue
            if once is None and _timed(view, m.start(1)):  # a script that runs scripts may come back to itself
                once = not (again or _bent([cmd, *texts, *outer], BENT_FOLLOW) or depth and any(map(_scripts_run, texts)))
            if not (once and _timed(view, m.start(1))):
                return ("tail" + args).strip()[:60]
        m = FOLLOW_PS.search(view)
        if m:
            return m.group(0).strip()[:60]
    if depth >= 2:
        return ""
    for text in texts:
        for path in _scripts_run(text):
            body = hl.read_small(hl.resolve(path, cwd)) if cwd or os.path.isabs(path) else hl.read_small(path)
            if body and len(body) <= hl.BIG:
                slip = unbounded_follow(body, cwd, depth + 1, (*outer, cmd, *texts), (*ran, os.path.basename(path)), again)
                if slip:
                    return f"{os.path.basename(path)}: {slip}"[:80]
    return ""


STDIN_REASON = ("heredoc guard: `{slip}` makes Python read its program from standard input, and nothing "
                "this hook can see feeds it. A feed is a `<` file, a closed heredoc with a body, a `<<<` word, "
                "or a pipe from a known producer with its own input in view (`echo`, `printf`, "
                "`Write-Output`, a `cat` or `Get-Content` of named files, or `sed`, `grep`, `head` and kin fed "
                "in turn); any other program, `awk`, a device, `<&3` or `$input` is not. An empty, unclosed "
                "or missing heredoc, or `< /dev/null`, leaves the call waiting until it times out "
                "(observation 0352). Write the script with the Write tool, then run `python <file>`.")
OTHER_REASON = ("heredoc guard: `{slip}` starts a shell or REPL that reads standard input, and nothing feeds "
                "it; the call waits until it times out. Run a script file, pass the code inline (`-c`, `-e`, "
                "`-Command \"...\"`), or pipe the input in.")
UNREADABLE = ("heredoc guard: the hook input could not be read as a shell command, so the call was "
              "refused to be safe; send the command again.")


def main() -> None:
    ev, raw = hl.read_event()
    cmd = hl.command_of(ev) if ev else ""
    hl.start_budget("heredoc_guard.stdin", "heredoc guard: this command could not be checked in time for a program "
                    "that waits for input, or a follow with no end.",
                    lambda: raw_reads_stdin(cmd or raw) or any(map(raw_follow, [cmd or raw, *hl.FILES_READ])))
    try:
        if ev is None:  # V-K8w F9: an unreadable event is matched as raw text for the hard rule
            if raw_reads_stdin(raw):
                hl.block(STDIN_REASON.format(slip="python -") + " (hook input could not be read)",
                         rule="heredoc_guard.stdin", hard=True)
            hl.block(UNREADABLE, rule="heredoc_guard.input", hard=True)  # R16: refused, never allowed
        # The stdin rule covers both shell tools: `python -` hangs from PowerShell too (K7-4-11).
        if ev.get("tool_name") not in hl.SHELL_TOOLS:
            hl.allow()
        ti = ev.get("tool_input")
        if not isinstance(ti, dict) or not isinstance(ti.get("command"), str):  # R16: no command to read
            hl.block(UNREADABLE, rule="heredoc_guard.input", hard=True)
        if len(cmd) > hl.BIG:  # V-K8w F8: a regex scan, never a word-by-word parse
            if raw_reads_stdin(cmd):
                hl.block(STDIN_REASON.format(slip="python -") + " (a command over 256 KB, read as raw text)",
                         rule="heredoc_guard.stdin", hard=True)
            hl.allow()
        slip = python_reads_stdin(cmd)
        if slip:
            reason = OTHER_REASON if slip.endswith(OTHER_TAIL) else STDIN_REASON
            hl.block(reason.format(slip=slip), rule="heredoc_guard.stdin", hard=True)
        follow = unbounded_follow(cmd, str(ev.get("cwd") or ""))
        if follow:  # owner 2026-10-11: leftovers must not happen again, so it refuses in every mode
            hl.block(FOLLOW_REASON.format(slip=follow), rule="heredoc_guard.follow", hard=True)
        if ev.get("tool_name") == "Bash" and offending(cmd):
            hl.block("heredoc guard: this heredoc feeds Python code that holds a backslash escape. The shell "
                     "can change it before Python reads it. Write the file with the Write tool, then run it.", rule="heredoc_guard")
        hl.allow()
    except SystemExit:
        raise
    except Exception:
        if raw_reads_stdin(cmd or raw):
            hl.block(STDIN_REASON.format(slip="python -") + " (the hook could not finish; blocked to be safe)",
                     rule="heredoc_guard.stdin", hard=True)
        hl.block(CANNOT_DECIDE, rule="heredoc_guard.input", hard=True)  # S8-06: refused, never allowed


def run() -> None:
    """S8-06: main(), and any crash outside its own try (before it, or in block() itself), ends in exit 2."""
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        _cannot_decide()


if __name__ == "__main__":
    run()
