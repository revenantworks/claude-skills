#!/usr/bin/env python3
"""outbound_text_guard.py: PreToolUse hook (matcher Bash|PowerShell|mcp__.*) that refuses text bound
for a GitHub page when it holds an entry of the private names list.

The pii_guard git hook reads commits only. A PR title, a PR body, an issue or a comment goes out
through `gh` or a GitHub MCP tool and never meets it, and GitHub keeps a body's edit history, so a
scrub after posting undoes nothing. One harness attribution template put the owner's display name
and login into a PR body that way. This hook checks the text before it is sent.

Checked:
  - a shell line that writes text through `gh` (GH_VERB below; `gh api` only with a method other
    than GET or a field or input flag), by its bare name, a quoted name or a full path, with flags
    before the verb. The line is searched with its heredoc bodies; a leading `cd` and a segment that
    only prints to the terminal are left out. A printing segment with a word that starts with a dash
    stays in: that word can store the text in a variable (`printf -v`, `-OutVariable`);
  - each file the text comes from: `--body-file`, `--notes-file`, `-F` (also joined to other short
    flags, `-dF`), `--input`, a `@file` field, a gist's files, `< file`, and a `cat` or `Get-Content`
    that feeds the call through a pipe, a group, a loop, a function or a variable. The line and the
    text that a `$'…'`, a printf or an escaped quote hands to a shell are both read. A file that cannot
    be read refuses, unless the same line writes it in plain sight. So does a file the same line
    overwrites with text that does not stand in the line (`cp`, `mv`, `Copy-Item`, a program's output);
  - a GitHub MCP tool that writes text or files (MCP_WRITERS, or a writing verb in the tool's name):
    every string in its input. The file tools commit on the host, so pii_guard never sees them either.

The names list is pii_guard's: `WARDEN_NAMES_FILE`, else `~/.warden/wordlist.txt`. An entry matches
case-insensitively as a whole word. A byte order mark at the start of the file is stripped. The
whole list is one compiled pattern, so a list of thousands of entries costs one pass over the text.
The refusal never prints the entry it matched.

Fail mode: closed for a hit (rule `outbound_text_guard`, hard: the text is published the moment
the call runs). With `WARDEN_NAMES_FILE` unset and no `~/.warden/wordlist.txt` the guard is off:
it allows with a "not checked" warning. A configured list that is missing, unreadable, empty or
comments only, an unreadable event that reads like a writer, a crash, a missing or broken hooklib,
or a check that runs past its time budget refuses an outward writer and allows every other tool, so a
crash never blocks every call. Where even the tool cannot
be told (a crash before the event was read, or in the writer test itself) the call is refused. Every
path ends in exit 0 or 2.
"""
from __future__ import annotations

import fnmatch
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import hooklib as hl  # noqa: E402
except Exception:  # a missing or broken hooklib still ends in a decision (see run())
    hl = None

RULE = "outbound_text_guard"
NAMES_VAR = "WARDEN_NAMES_FILE"
_FLAGS = r"""(?:\s+-\S+(?:\s+(?:"[^"]*"|'[^']*'|[^-\s'"]\S*))?){0,8}"""  # flags, each with its value, before a verb
_GH = r"""(?i)(?:^|[\s;&|(){}$`'"/\\=])gh(?:\.exe)?['"]?""" + _FLAGS + r"\s+"
GH_VERB = re.compile(_GH + r"(?:(?:pr|issue)" + _FLAGS + r"\s+(?:create|new|edit|comment|review|close|merge|reopen)"
                     r"|release" + _FLAGS + r"\s+(?:create|new|edit|upload)"
                     r"|(?:gist|repo)" + _FLAGS + r"\s+(?:create|new|edit))\b")
GH_API = re.compile(_GH + r"api\b")
# What makes a `gh api` call write: a method other than GET, a field, an input file, or arguments that
# come from a variable, so they cannot be told.
API_FLAG = re.compile(r"""(?<![\w-])(?:-i*[fF]|-i*X(?![=\s'"]*(?i:get)\b)|--method(?![=\s'"]*(?i:get)\b)"""
                      r"""|--(?:raw-)?field\b|--input\b)""")
API_VAR = re.compile(r"""(?<=\s)["']?[$@`]""")
ESCAPED = re.compile(r"(?<!\\)\\+(?:x([0-9a-fA-F]{1,2})|[uU]([0-9a-fA-F]{1,8})|0?([0-7]{1,3})|([abefnrtv]))|`([nrt])")
MCP_WRITERS = ("create_pull_request", "update_pull_request", "add_issue_comment", "issue_write",
               "update_issue_comment", "add_reply_to_pull_request_comment", "add_comment_to_pending_review",
               "pull_request_review_write", "create_or_update_file", "push_files", "create_repository",
               "merge_pull_request", "delete_file", "create_branch", "sub_issue_write")
WRITE_VERBS = {"create", "update", "write", "add", "merge", "delete", "reply", "submit", "push", "upload"}
READ_VERBS = {"get", "list", "search", "read"}
REASON = ("outbound text holds an entry of the private names list ({where}). PR and issue titles, "
          "bodies and comments are published, and GitHub keeps their edit history: remove the name "
          "(write \"the owner\"), drop any attribution line that names the owner or the account, and "
          "send again.")
UNREAD = ("the text bound for GitHub comes from a file this hook could not read, or that the same line "
          "fills from somewhere else ({name}), so it was not checked for names. Write the text to a file "
          "with a plain name in one call, then pass that file with -F (`--input` for `gh api`) in the next.")
MISSING = ("outbound_text_guard: names list not found ({var} or ~/.warden/wordlist.txt), so this "
           "PR or comment text was not checked for names.")
LIST_MISSING = ("outbound_text_guard: the configured names list ({var}) is missing or unreadable, so "
                "this text bound for GitHub cannot be checked and was refused. Restore the list, or "
                "unset {var} to turn the check off.")
UNREADABLE = ("outbound_text_guard: the hook input could not be read, and it looks like text bound "
              "for GitHub, so it was refused to be safe; send the call again.")
CRASH = ("outbound_text_guard: the check could not finish on text bound for GitHub, so it was "
         "refused to be safe; send the call again.")
SLOW = ("outbound_text_guard: this text bound for GitHub could not be checked for names in time, so it was "
        "refused.")
LIST_EMPTY = ("outbound_text_guard: the configured names list ({var}) has no entries (empty or comments "
              "only), so this text bound for GitHub cannot be checked and was refused. Fill the list, or "
              "unset {var} to turn the check off.")
NO_HELPER = ("outbound_text_guard: the check could not run (its helper module hooklib is missing or "
             "broken), so this call, bound for GitHub or not told apart, was refused to be safe.")
EMPTY = "empty"  # load_names(): a configured list with no entries


def names_pattern(entries: list[str]) -> re.Pattern:
    """One compiled pattern for the whole list: the entries as a prefix tree, so each text
    position costs the length of the longest shared prefix, not one search per entry. Each entry still
    matches case-insensitively as a whole word, exactly as one `re.escape(entry)` pattern did."""
    trie: dict = {}
    for e in entries:
        node = trie
        for ch in e:
            node = node.setdefault(ch, {})
        node[""] = {}

    def emit(node: dict) -> str:
        end = "" in node
        alts = [re.escape(ch) + emit(child) for ch, child in sorted(node.items()) if ch]
        if not alts:
            return ""
        body = alts[0] if len(alts) == 1 else "(?:" + "|".join(alts) + ")"
        if end:
            return ("(?:" + body + ")?") if len(alts) == 1 else body + "?"
        return body

    return re.compile(r"(?i)(?<![A-Za-z0-9])(?:" + emit(trie) + r")(?![A-Za-z0-9])")


def load_names() -> re.Pattern | str | None:
    """The compiled list; None when missing or unreadable; EMPTY when it has no entries."""
    path = os.environ.get(NAMES_VAR) or os.path.join(os.path.expanduser("~"), ".warden", "wordlist.txt")
    try:
        with open(path, encoding="utf-8-sig") as f:  # a byte order mark is stripped
            entries = [s.strip() for s in f if s.strip() and not s.strip().startswith("#")]
    except (OSError, UnicodeError, ValueError):  # R16: unreadable counts as missing
        return None
    if not entries:
        return EMPTY
    return names_pattern(entries)


def hits(text: str, names: re.Pattern) -> bool:
    return bool(names.search(text or ""))


def strings_of(value) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for v in value.values() for s in strings_of(v)]
    if isinstance(value, list):
        return [s for v in value for s in strings_of(v)]
    return []


def spelled(text: str) -> str:
    """The text with its typed escapes (`\\n`, `\\x20`, `\\012`, a PowerShell `` `n ``) as the characters that a
    `$'…'`, a printf or a nested shell makes of them. The text itself when it holds none."""
    def char(m: re.Match) -> str:
        code = int(m.group(1) or m.group(2) or "0", 16) or int(m.group(3) or "0", 8)
        name = m.group(4) or m.group(5)
        return {"n": "\n", "r": "\r", "t": "\t"}.get(name, " ") if name else chr(code) if code < 0x110000 else " "
    return ESCAPED.sub(char, text)


def api_writes(text: str) -> bool:
    """Does a `gh api` call in this text write? One pass: an argument behind `api` is sought to the end of its
    own command only."""
    if not GH_API.search(text):
        return False
    if API_FLAG.search(text):
        return True
    for part in re.split(r"[;|&\n]", re.sub(r"(?<=\s)api\s+", "api ", text)):
        at = re.search(r"(?:^|\s)api\s", part)
        if at and API_VAR.search(part, at.end()):
            return True
    return False


def gh_writes(cmd: str) -> bool:
    """Does this shell text send text through gh? Read as written, without its quotes, and without its
    backslashes, so `"gh" pr create`, `g"h" pr create` and a full path all count; then the same with its
    typed escapes decoded, so a call on the second line of a `$'…'` counts too."""
    cmd = cmd or ""
    for form in dict.fromkeys((cmd, spelled(cmd))):
        joined = re.sub(r"[\\`^]\r?\n", " ", form)
        cut = joined.rfind("}") + 1  # past it no `${IFS` ends, and seeking its end from each one takes too long
        bare = re.sub(r"\$\{IFS[^}]*\}|\$IFS(?!\w)", " ", joined[:cut]) + re.sub(r"\$IFS(?!\w)", " ", joined[cut:])
        bare = re.sub(r"['\"`^]", "", bare)
        if any(GH_VERB.search(text) or api_writes(text) for text in (joined, bare, bare.replace("\\", ""))):
            return True
    return False


SPLIT_UNSAFE = re.compile(r"""[(){}`#]|<<|@['"]""")  # from here on a separator may sit inside something else
BLOCK_WORDS = {"for", "while", "until", "if", "case", "select", "function", "begin", "try", "foreach", "exec"}
LAST_WORD = re.compile(r"\$(?:[_$^]|\{_)")  # the last word of the command before
_AT = r"(?:^|[;|&({`\n])[^\S\n]*"  # where a command starts
# What reads back a printed line, and what reads back the folder a `cd` went to.
READ_BACK = re.compile(r"(?i)start-transcript|\$\{?BASH_(?:COMMAND|EXECUTION)|\$\{?MyInvocation"
                       r"|\$\{?PSDefaultParameterValues|get-history|" + _AT + r"(?:history|fc)\b")
FOLDER_BACK = re.compile(r"(?i)pwd|\$_|get-location|dirstack|realpath|readlink|(?:resolve|convert)-path"
                         r"|show-toplevel|getcwd|" + _AT + r"(?:dirs|gl)\b")
MAX_READ = 8_000_000
MAX_SEGMENTS = 800  # a longer line is not followed: its readers all count as feeding the call
DASHES = ("-", "\u2013", "\u2014", "\u2015")  # PowerShell takes each of them for a dash


def sent_text(cmd: str) -> str:
    """The command without the segments that cannot reach the gh call: a `cd`, and a program that only
    prints to the terminal. Everything that is not plainly one of those stays in."""
    if len(cmd) > hl.BIG or LAST_WORD.search(cmd) or READ_BACK.search(cmd) or hl.calm_text(cmd) or hl.plain_text(cmd):
        return cmd
    unsafe = SPLIT_UNSAFE.search(cmd)
    stop = unsafe.start() if unsafe else len(cmd)
    segs = hl.split_ops(cmd[:stop])
    kept = []
    for i, (seg, sep) in enumerate(segs):
        words = hl.tokens(seg)
        first = hl.prog(words[0]) if words else ""
        if first in BLOCK_WORDS:
            kept += [s + p for s, p in segs[i:]]
            break
        cut_off = unsafe is not None and i == len(segs) - 1
        # a word that starts with a dash may store the text in a variable (`-v B`, `-OutVariable b`)
        stores = any(re.sub(r"[\"'`\\]", "", w)[:1] in DASHES for w in words[1:])
        loose = cut_off or sep == "|" or re.search(r"[&<>$]|\bgh\b|\\[\"']", seg, re.I)
        moves = hl.cd_target(seg) is not None and not FOLDER_BACK.search(cmd)
        if loose or not (moves or (first in hl.PLAIN_PROGS and not stores)):
            kept.append(seg + sep)
    return " ".join(kept) + cmd[stop:]


WORD = re.compile(r"""(?:"(?:[^"\\]|\\.)*"|'[^']*'|\\.|[^\s;|&<>()"'\\])+""", re.S)
HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)([A-Za-z_]\w*)")
HERE_STRING = re.compile(r"@(['\"])[ \t]*\r?\n")
QUOTED = re.compile(r""""(?:[^"\\]|\\.)*"|'[^']*'""", re.S)
QUOTED_ALL = re.compile(QUOTED.pattern + r"|\\.", re.S)  # past an open quote each `\\"` would seek its end again
PS_PAREN = re.compile(QUOTED.pattern + r"|(?<![\w$@<>])\(", re.S)
REDIRECT_IN = re.compile(r"(?<![<&\d])<[ \t]*(?![<(&])(" + WORD.pattern + ")", re.S)
FILE_FLAG = re.compile(r"(?s)^(--body-file|--notes-file|--input|-F)(?:=?(.+))?$")
PLAIN_FLAG = re.compile(r"(?:--body-file|--notes-file|-[acdefmprsw]*F)[=\s]+(['\"]?)([^\s'\"]+)\1")
GH_WORD = re.compile(r"(?i)(?:^|[/\\$])gh(?:\.exe)?$")
FIELD_FLAG = re.compile(r"(?s)^(?:--field|-i*F)(?:=?(.+))?$")
# The short flags without a value that may stand before `F` in one word (`-dF body.md`), by verb.
JOINED = {"create": "defw", "new": "defw", "comment": "ew", "review": "acr", "merge": "dmrs",
          "edit": "", "close": "", "reopen": "", "upload": ""}
VISIBLE_WRITERS = {"echo", "printf", "write-output", "set-content", "sc", "add-content", "ac", "out-file", "tee",
                   "tee-object", "cat"}
TEXT_WRITERS = VISIBLE_WRITERS - {"echo", "printf", "write-output", "cat"}
# Programs whose output stands in the line, or is the text a segment before them passed on.
PRINTS = {"", "echo", "printf", "write-output", "write-host", "write", "tee", "tee-object", "tr", "out-string",
          "true", ":", "test", "[", "[[", "for", "done", "fi", "read"} | TEXT_WRITERS
FILTERS = {"sort", "uniq", "sort-object"}  # with no file argument they only pass text on
STREAM = re.compile(r"(?i)-|/dev/(?:stdin|null|tty|fd/\d+)|\$null|nul")
VAR_USE = re.compile(r"[$@]\{?[#!]?([A-Za-z_]\w*)(?::([A-Za-z_]\w*))?")
PAREN = re.compile(r"\\.|" + QUOTED.pattern + r"|[()]", re.S)
REDIRECT = re.compile(r"\\.|" + QUOTED.pattern + r"|(<<<|<<-?|(?:(?<!\d)\d+|\*|&)?>[>|&]?"
                      r"|(?<!<)(?:(?<!\d)\d+)?<(?![<(&]))[ \t]*(" + WORD.pattern + ")?", re.S)
# Words in front of a program that are not its name: an assignment, `=`, a variable, a type, a flag, a count.
BEFORE = re.compile(r"(?s)=|\w+(?:\[[^\]]*\])?\+?=.*|\$.*|\[[^\]]*\].*|-.*|\d+[smhd]?")
KEYWORDS = {"then", "do", "else", "elif", "if", "while", "until", "!", "&", "call"}
# PowerShell options whose value is no file, by the start of their name.
PS_VALUE = re.compile(r"(?i)-(?:(?:enc|errora|errorv|tot|hea|fir|tai|las|rea|del|str|war|inf|outv|outb|pipelinev"
                      r"|fi|inc|exc|cr)\w*|ea|ev|wa|wv|iv|ov|ob|pv)$")
TARGET_FLAG = re.compile(r"(?s)(?:-[abdfilnprsuvxHLPRTZ]*t|--target-directory=?)(.*)|(?i:-des\w*):?(.*)")


def words_of(seg: str) -> list[str]:
    """The words of a segment with their quotes removed; a Windows backslash stays."""
    return [re.sub(r"""(["'])(.*?)\1""", r"\2", m.group(0), flags=re.S) for m in WORD.finditer(seg)]


def here_strings(text: str, change) -> str:
    """The text with `change(quote, here-string)` in the place of each PowerShell here-string. One pass."""
    out, at, open_ones = [], 0, set()
    for m in HERE_STRING.finditer(text):
        quote = m.group(1)
        if m.start() < at or quote in open_ones:
            continue
        end = text.find(f"\n{quote}@", m.end())
        if end < 0:
            open_ones.add(quote)
            continue
        out += [text[at:m.start()], change(quote, text[m.start():end + 3])]
        at = end + 3
    return "".join(out) + text[at:]


def heredocs(text: str, change) -> str:
    """The text with `change(quote, the line before the mark, the line behind it, body)` in the place of each
    heredoc, from its mark to its end line. One pass; a body with no end line runs to the end of the text."""
    out, at = [], 0
    for m in HEREDOC.finditer(text):
        quote, name = m.groups()
        behind = m.end() + len(quote)
        if m.start() < at or not text.startswith(quote, m.end()):
            continue
        line_end = text.find("\n", behind)
        if line_end < 0:
            break
        end = re.compile(r"\n[ \t]*" + name + r"[ \t]*(?=\n|$|\))").search(text, line_end)
        body = text[line_end + 1:max(line_end + 1, end.start() if end else len(text))]
        before = text[text.rfind("\n", 0, m.start()) + 1:m.start()]
        out += [text[at:m.start()], change(quote, before, text[behind:line_end], body)]
        at = end.end() if end else len(text)
    return "".join(out) + text[at:]


def uses(text: str) -> set[str]:
    """The names of the variables the text reads."""
    return {n for pair in VAR_USE.findall(text) for n in pair if n}


def redirects(seg: str) -> tuple[str, list[str], list[tuple[str, bool]]]:
    """The segment without its redirects, the files it reads with `<`, and the files it writes with `>`,
    each with True when the text is added to the end."""
    ins: list[str] = []
    outs: list[tuple[str, bool]] = []

    def drop(m: re.Match) -> str:
        op, name = m.group(1), "".join(words_of(m.group(2) or ""))
        if not op:
            return m.group(0)
        if op.endswith("<") and "<<" not in op and name:
            ins.append(name)
        elif ">" in op and name and not (op[-1] == "&" and re.fullmatch(r"\d+|-", name)):
            outs.append((name, op.endswith(">>")))
        return " "
    return REDIRECT.sub(drop, seg), ins, outs


def command(words: list[str]) -> tuple[str, list[str]]:
    """The program a segment runs and its arguments, past keywords, launchers and assignments."""
    launched = False
    for k, w in enumerate(words):
        if re.match(r"\$[\w:]+\+?=.", w):  # `$b=gc file`
            w = w.split("=", 1)[1]
        name = hl.prog(w)
        if name in hl.LAUNCHERS:
            launched = launched or name not in KEYWORDS
        elif name and not BEFORE.fullmatch(w):
            if launched and name not in hl.READERS:  # `sudo -u someone cat file`: a flag's value came first
                at = next((j for j in range(k + 1, len(words)) if hl.prog(words[j]) in hl.READERS), k)
                return hl.prog(words[at]), words[at + 1:]
            return name, words[k + 1:]
    return "", []


def visible_write(seg: str, progs: list[str]) -> bool:
    """Does this segment write a file with text that stands in the line, or that a reader took?"""
    if not progs or not VISIBLE_WRITERS.intersection(progs) or "gh" in progs:
        return False
    return "cat" not in progs or "<<" in seg or bool(re.search(r"\bcat\s+[^\s>-]", seg))


def read_text(path: str) -> str | None:
    try:
        if os.path.getsize(path) > MAX_READ:
            return None
        with open(path, "rb") as f:
            data = f.read()
    except (OSError, ValueError):
        return None
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", "replace")
    return data.decode("utf-8", "replace").replace("\0", "")


class Files:
    """The files whose text a gh line sends. `read` holds their text, `unread` the first file argument
    that could not be read."""

    def __init__(self, cmd: str, cwd: str, ps: bool):
        self.read: list[tuple[str, str]] = []
        self.unread = ""
        self.ps = ps
        self.written: set[str] = set()
        self.count = 0  # orders the writes, so the last one to a file decides
        self.state: dict[str, tuple[int, bool]] = {}  # file: its last write, and whether that hid its text
        self.filled: list[tuple[int, str, str, bool]] = []  # copies into a folder: order, folder, names, deep
        self.lost = False  # more writes than are followed: no file is trusted
        self.walk(cmd, cwd or ".", 0, False)
        for m in PLAIN_FLAG.finditer(cmd):  # a flag the walk did not reach, and a command too long for it
            self.take(m.group(2), cwd or ".", [], 0, False)

    def locate(self, raw: str, cwd: str, segs: list[str], upto: int) -> tuple[str, str]:
        """The path as the line gives it, and the file it names."""
        path = re.sub(r"(?i)\$\{?(?:env:)?PWD(?:\.path)?\}?|\$\(pwd\)|%cd%", lambda m: cwd, raw)
        path = re.sub(r"(?i)^(?:\$\{?(?:env:)?(?:HOME|USERPROFILE)\}?|%USERPROFILE%)", lambda m: "~", path)
        held = hl.literal_var(path, segs, upto)
        if held is None and self.ps:
            held = self.ps_literal(path, segs[:upto])
        return path, hl.resolve(held if held is not None else path, cwd)

    def take(self, raw: str, cwd: str, segs: list[str], upto: int, must: bool) -> None:
        path, full = self.locate(raw, cwd, segs, upto)
        text = read_text(full)
        if text is not None:
            self.read.append((os.path.basename(path), text))
        if must and (self.hidden(full) or (text is None and raw not in self.written)):
            self.miss(os.path.basename(path.replace("\\", "/")) or path)

    def miss(self, name: str) -> None:
        self.unread = self.unread or name

    @staticmethod
    def ps_literal(tok: str, segs: list[str]) -> str | None:
        m = re.fullmatch(r"\$([A-Za-z_]\w*)", tok)
        sets = [s for s in segs if m and re.match(r"(?i)\s*\$" + m.group(1) + r"\s*=", s)]
        lit = re.fullmatch(r"""\s*\$\w+\s*=\s*(?:"([^"$`]*)"|'([^']*)')\s*""", sets[0]) if len(sets) == 1 else None
        return (lit.group(1) or lit.group(2)) if lit else None

    @staticmethod
    def live(text: str) -> str:
        """One quoted word that keeps what the shell fills in inside a here-document: its variables and
        the commands it runs. The words around them are searched in the line itself."""
        text = re.sub(r"[\"'>]", " ", text).replace("\\", "/")
        try:
            inner = hl.substitutions(text)
        except hl.Unparseable:
            inner = []
        kept = [f"${n}" for n in sorted(uses(text))] + ["$(" + re.sub(r"\n\s*", "; ", s) + ")" for s in inner]
        return '"' + " ".join(["HERE", *kept]) + '"'

    def walk(self, text: str, cwd: str, depth: int, feeds: bool, calmed: bool = False) -> None:
        """Every gh call, reader and write in the text. `feeds`: its output goes into a gh call. `calmed`:
        the text is the calm or the plain one already."""
        if depth > 4 or len(text) > hl.BIG:
            return
        hl.check_budget()
        text = here_strings(text, lambda quote, s: '"HERE"' if quote == "'" else self.live(s.replace("`", "")))
        others = [] if calmed else [hl.plain_text(text, self.ps)]
        text = hl.real_marks(hl.join_lines(text, self.ps), self.ps)
        others += [] if calmed else [hl.calm_text(text, self.ps)]
        for other in filter(None, others):  # an odd quote that is only text hides commands from the reading below
            self.walk(other, cwd, depth, feeds, True)
        run_bodies = []

        def body(quote: str, before: str, behind: str, inside: str) -> str:
            if any(hl.prog(w) in hl.SHELLS for w in words_of(before + " " + behind)):
                run_bodies.append(inside)
            return " <<HERE" + ("" if quote else self.live(inside)) + behind
        text = heredocs(text, body)
        pairs = hl.split_ops(text, ps=self.ps)
        segs = [s for s, _ in pairs]
        flow = Flow(pairs, self.ps)
        self.lost = self.lost or flow.big
        for i, (seg, sep) in enumerate(pairs):
            to = hl.cd_target(seg)
            if to is not None:
                cwd = hl.resolve(to, cwd)
                continue
            words = words_of(seg)
            progs = [hl.prog(w) for w in words]
            fed = feeds or i in flow.fed
            self.note_writes(seg, words, progs)
            self.note_state(flow, seg, progs, cwd, segs, i)
            calls_gh = i in flow.calls
            onward = feeds or sep == "|" or ">" in seg or re.match(r"\s*\$?\w+\s*=", seg)
            if calls_gh:
                at = next((k for k, w in enumerate(words) if GH_WORD.search(w)), -1)
                self.gh_files(words[at + 1:], cwd, segs, i)
                for m in REDIRECT_IN.finditer(seg):
                    self.take("".join(words_of(m.group(1))), cwd, segs, i, True)
            if onward or calls_gh:
                self.reader_files(seg, words, progs, cwd, segs, i, feeds)
            if fed:
                self.fed_files(seg, cwd, segs, i)
            if any(p in hl.SHELLS | {"eval", "iex", "invoke-expression"} for p in progs):
                handed = [t for _, _, t in hl.handed_words(seg)] if not self.ps else []
                for w in dict.fromkeys(words + [spelled(w) for w in words] + handed):
                    if " " in w and gh_writes(w):
                        self.walk(w, cwd, depth + 1, False)
            for s in self.inner(seg):
                self.walk(s, cwd, depth + 1, calls_gh or fed)
        for b in run_bodies:
            self.walk(b, cwd, depth + 1, False)

    def inner(self, seg: str) -> list[str]:
        """The commands a segment runs inside itself."""
        live = QUOTED_ALL.sub(lambda m: m.group(0) if m.group(0)[0] != "'" else "''", seg)
        if self.ps:  # a plain (…) runs its text there, and a backtick is only an escape
            live = PS_PAREN.sub(lambda m: "$(" if m.group(0) == "(" else m.group(0), seg.replace("`", ""))
        try:
            return hl.substitutions(live)
        except hl.Unparseable:
            return []

    def note_writes(self, seg: str, words: list[str], progs: list[str]) -> None:
        """Files this line writes with text that stands in the line, or that a reader above took."""
        if not visible_write(seg, progs):
            return
        self.written.update("".join(words_of(m.group(1))) for m in
                            re.finditer(r">[>|]?[ \t]*(" + WORD.pattern + ")", seg, re.S))
        if TEXT_WRITERS.intersection(progs) and not {"echo", "printf", "cat", "write-output"}.intersection(progs[:1]):
            self.written.update(w for w in words[1:] if not w.startswith("-"))

    def note_state(self, flow: Flow, seg: str, progs: list[str], cwd: str, segs: list[str], i: int) -> None:
        """What each write does to a file: its new text stands in the line, or the file is hidden."""
        plain, _, outs = redirects(seg)
        head, args = command(words_of(plain))
        if head in TEXT_WRITERS:
            more = head in ("add-content", "ac") or any(re.match(r"(?i)-(?:a$|-append|app)", w) for w in args)
            outs = outs + [(re.sub(r"(?i)^-\w*path:", "", w), more) for w in args]
        if outs and not self.lost:
            seen = visible_write(seg, progs) or (head in ("", ":", "true") and not re.search(r"[)}]|\bdone\b|\bfi\b", seg))
            hidden = not seen or any(self.opaque(k, flow, cwd, segs) for k in sorted(flow.feeders(i) | {i}))
            for raw, more in outs:
                if (hidden or not more) and not raw.startswith("-") and not STREAM.fullmatch(raw):
                    self.mark(self.locate(raw, cwd, segs, i)[1], hidden)
        if head == "git" and "mv" in args:
            head, args = "mv", args[args.index("mv") + 1:]
        if head in hl.COPIERS and not self.lost:
            self.note_copy(head, args, cwd, segs, i)

    def note_copy(self, head: str, args: list[str], cwd: str, segs: list[str], i: int) -> None:
        """The files a copy or a move overwrites; their new text does not stand in the line."""
        plain = [w for w in args if not w.startswith("-")]
        named = []
        for k, w in enumerate(args):
            m = TARGET_FLAG.fullmatch(w) if self.ps or head in ("cp", "mv", "install", "ln") else None
            if m and (m.group(2) is not None) == self.ps:
                named.append(m.group(1) or m.group(2) or "".join(args[k + 1:k + 2]))
        many = self.ps or head in ("copy", "move", "xcopy", "robocopy", "ren", "rename-item")
        targets = named or (plain[1:] if many else plain[-1:])
        sources = [w for w in plain if w not in targets] or plain[:1]
        flag = r"(?i)-r(?:ec\w*)?$" if self.ps else r"-[a-zA-Z]*[rRa][a-zA-Z]*$|--(?:rec|arc)"
        deep = head in ("robocopy", "xcopy") or any(re.match(flag, w) for w in args)
        for raw in targets:
            path, full = self.locate(raw, cwd, segs, i)
            base = re.split(r"[\\/]", path)[-1]
            self.mark(full, True)
            if head in ("ren", "rename-item") and plain:  # the new name stands in the old one's folder
                self.mark(os.path.join(os.path.dirname(self.locate(plain[0], cwd, segs, i)[1]), base), True)
            if "$" in path and base and "$" not in base:  # a folder that cannot be told: the name decides
                self.filled.append((self.count, "", os.path.normcase(base), False))
            for src in sources if os.path.isdir(full) else []:
                path, whole = self.locate(src, cwd, segs, i)
                name = re.split(r"[\\/]", path.rstrip("\\/"))[-1]
                tree = name in ("", ".", "..") or os.path.isdir(whole) or (deep and not os.path.isfile(whole))
                self.filled.append((self.count, os.path.normcase(full),
                                    "*" if tree or re.search(r"[${]", name) else os.path.normcase(name), tree))
        self.lost = self.lost or len(self.filled) > 200

    def mark(self, full: str, hidden: bool) -> None:
        self.count += 1
        self.state[os.path.normcase(full)] = (self.count, hidden)

    def hidden(self, full: str) -> bool:
        """Did the line overwrite this file with text that does not stand in the line?"""
        key = os.path.normcase(full)
        when, hid = self.state.get(key, (0, False))
        folder, name = os.path.split(key)
        return hid or self.lost or any(
            n >= when and fnmatch.fnmatchcase(name, pattern)
            and (not into or folder == into or (deep and key.startswith(into.rstrip("\\/") + os.sep)))
            for n, into, pattern, deep in self.filled)

    def opaque(self, k: int, flow: Flow, cwd: str, segs: list[str]) -> bool:
        """Is the text this segment prints not to be told: an unknown program, or a file it cannot read?"""
        if k not in flow.dark:
            plain, _, _ = redirects(segs[k])
            head, args = command(words_of(plain))
            known = head in PRINTS | hl.READERS or (head in FILTERS and all(w.startswith("-") for w in args)) or (
                self.ps and re.match(r"[(&{\s]*(?:['\"@]|\$\w)", segs[k]))
            kept, self.unread = self.unread, ""
            self.fed_files(segs[k], cwd, segs, k)
            for s in self.inner(segs[k]):
                for part, _ in hl.split_ops(s, ps=self.ps):
                    self.fed_files(part, cwd, segs, k)
            flow.dark[k] = not known or bool(self.unread)
            self.unread = kept
        return flow.dark[k]

    def fed_files(self, seg: str, cwd: str, segs: list[str], i: int) -> None:
        """The files whose text this segment passes on to a gh call. One that cannot be read refuses."""
        plain, ins, _ = redirects(seg)
        for raw in ins:
            if not STREAM.fullmatch(raw):
                self.take(raw, cwd, segs, i, True)
        at, own = 0, not gh_writes(seg)  # the words of the gh call itself are gh_files' business
        for m in PAREN.finditer(plain + ")"):
            if m.group(0) not in ("(", ")"):
                continue
            part, at = plain[at:m.start()], m.end()
            words = words_of(part)
            head, args = command(words)
            if own and head in hl.READERS and (self.ps or head != "type"):
                if any(hl.prog(w) == "xargs" for w in words):
                    self.miss("the files xargs names")
                if m.group(0) == "(" and not part.endswith("<"):
                    self.miss("a name another command prints")
                value = False
                for w in args:
                    if w.startswith("-") or value:
                        value = self.ps and bool(PS_VALUE.match(w))
                        continue
                    for name in w.split(",") if self.ps else [w]:
                        if name and not re.fullmatch(r"\+?\d+\w?|[{}]+", name) and not STREAM.fullmatch(name):
                            self.take(name, cwd, segs, i, True)
            own = True

    def reader_files(self, seg, words, progs, cwd, segs, i, must) -> None:
        at = next((k for k, p in enumerate(progs) if p in hl.READERS and (k == 0 or not gh_writes(seg))), None)
        if at is None:
            return
        plain = re.sub(r"<<+-?\s*(?:HERE\"[^\"]*\"|\S+)|(?:(?<!\d)\d+)?>[>|]?\s*\S+", " ", seg)
        for w in words_of(plain)[at + 1:]:
            if w == "|":
                break
            if not w.startswith("-") and not w.isdigit() and w.lower() not in ("utf8", "utf-8"):
                self.take(w, cwd, segs, i, must)

    def gh_files(self, args: list[str], cwd: str, segs: list[str], i: int) -> None:
        low = [w.lower() for w in args]
        noun = next((w for w in low if w in ("api", "pr", "issue", "release", "gist", "repo")), "")
        letters = JOINED.get(next((w for w in low if w in JOINED), ""), "") + ("p" if noun == "release" else "")
        flag = re.compile(FILE_FLAG.pattern.replace("-F", f"-[{letters}]*F")) if letters else FILE_FLAG
        k = 0
        while k < len(args):
            w, k = args[k], k + 1
            m = (FIELD_FLAG if noun == "api" and not w.startswith("--input") else flag).match(w)
            if m:
                value = m.group(m.lastindex or 1) if m.lastindex and m.group(m.re.groups) else None
                if value is None:
                    value, k = (args[k] if k < len(args) else ""), k + 1
                if noun == "api" and not w.startswith("--input"):
                    _, eq, value = value.partition("=")
                    if not (eq and value.startswith("@")):
                        continue
                    value = value[1:]
                if value and value != "-":
                    self.take(value, cwd, segs, i, True)
            elif noun == "gist" and k > 1 and w.lower() not in ("gist", "create", "new", "edit"):
                before = args[k - 2]
                if not w.startswith("-") and not (before.startswith("-") and before not in ("-p", "--public", "-w",
                                                                                           "--web")):
                    self.take(w, cwd, segs, i, "edit" not in [a.lower() for a in args[:4]])
                elif before in ("-a", "--add"):
                    self.take(w, cwd, segs, i, True)


class Flow:
    """Which segments of a line print text that ends in a gh call that writes: through a pipe, out of a
    group, a loop or an `if`, by a function, or by way of a variable."""

    def __init__(self, pairs: list[tuple[str, str]], ps: bool):
        self.segs = [s for s, _ in pairs]
        self.seps = [p for _, p in pairs]
        self.ps = ps
        self.calls = {k for k, s in enumerate(self.segs) if gh_writes(s)}
        self.dark: dict[int, bool] = {}  # Files.opaque, kept for each segment
        self.big = len(pairs) > MAX_SEGMENTS
        self.fed = set(range(len(pairs))) if self.big else set()
        if not self.big:
            self.layout()
            self.follow()

    def layout(self) -> None:
        """For each segment: where the outermost group it closes began, where a group it opens ends, and
        the group it stands in."""
        n = len(self.segs)
        self.first, self.last, self.up = list(range(n)), list(range(n)), [-1] * n
        stack: list[int] = []

        def close(k: int) -> None:
            at = stack.pop() if stack else 0
            self.first[k] = min(self.first[k], at)
            self.last[at] = max(self.last[at], k)
        for k, seg in enumerate(self.segs):
            self.up[k] = stack[-1] if stack else -1
            bare = re.sub(r"\\.|\$\{[^{}]*\}", "", QUOTED_ALL.sub(lambda m: "" if m.group(0)[0] == "\\" else "''", seg))
            word = re.match(r"[\s!({]*(?:(?:then|do|else|elif|time)\b[\s!({]*)*(\w*)", bare).group(1)
            if not self.ps and word in ("if", "while", "until", "for", "case", "select"):
                stack.append(k)
            elif not self.ps and word in ("fi", "done", "esac"):
                close(k)
            for ch in re.findall(r"[(){}]", bare):
                if ch in "({":
                    stack.append(k)
                else:
                    close(k)

    def feeders(self, k: int) -> set[int]:
        """The segments whose output this one reads, through its own pipe or its group's."""
        out: set[int] = set()
        todo, seen = [k], set()
        while todo:
            k = todo.pop()
            if k in seen or k < 0:
                continue
            seen.add(k)
            todo.append(self.up[k])
            for at in {k, self.first[k]}:
                if at > 0 and self.seps[at - 1] == "|":
                    out.update(range(self.first[at - 1], at))
                    todo.append(at - 1)
        return out

    def sets(self, seg: str) -> set[str]:
        """The variables this segment may give a value."""
        words = [w.strip("(){}") for w in words_of(seg)]
        if self.ps:  # `$b =`, `foreach ($b in …)`, and a bare name (`-OutVariable b`, `Set-Variable b`)
            found = re.findall(r"\$\{?(?:\w+:)?(\w+)\}?[\w.\[\]$]*\s*[+.]?=|\$(\w+)\s+in\b", seg)
            return {n.lower() for pair in found for n in pair if n} | {
                re.split(r"[:=+]", w)[-1].lower() for w in words if w and w[0] != "$"}
        out = {re.split(r"\+?=|\[", w)[0] for w in words if "=" in w} | set(re.findall(r"\$\{(\w+):?=", seg))
        if {hl.prog(w) for w in words} & {"read", "mapfile", "readarray", "printf", "for", "select"}:
            out |= set(words) | {w[2:] for w in words if w.startswith("-v")} | {"REPLY", "MAPFILE"}
        return out

    def follow(self) -> None:
        funcs = {m.group(1) or m.group(2): k for k, s in enumerate(self.segs)
                 for m in [re.match(r"\s*(?:function\s+([\w-]+)|([\w-]+)\s*\(\s*\))", s)] if m}
        gives = [self.sets(s) for s in self.segs] if self.calls else []
        names: set[str] = set()
        todo, done = list(self.calls), set()
        while todo:
            k = todo.pop()
            if k in done:
                continue
            done.add(k)
            more = self.feeders(k)
            if k not in self.calls or (self.last[k] > k and re.search(r"[$<]\(", self.segs[k])):
                self.fed.add(k)  # with the rest of its group, or of a `$(` that ends in a later segment
                more |= set(range(k, self.last[k] + 1))
            for name in funcs.keys() & set(re.findall(r"[\w-]+", self.segs[k])):
                more |= set(range(funcs[name], self.last[funcs[name]] + 1))
            names |= {n.lower() if self.ps else n for n in uses(self.segs[k])}
            todo += [j for j in more if j not in self.calls and j not in done]
            if not todo and names:
                todo = [j for j, given in enumerate(gives) if j not in done and j not in self.calls and given & names]


def shell_where(cmd: str, cwd: str, names: re.Pattern, ps: bool = False) -> tuple[str, str]:
    """(where a names-list hit sits in a gh line bound for GitHub, the file argument that could not be
    read); each is '' when there is none."""
    if not gh_writes(cmd):
        return "", ""
    sent = sent_text(cmd)
    if hits(sent, names) or hits(spelled(sent), names):
        return "in the command or its heredoc", ""
    files = Files(cmd, cwd, ps)
    for name, text in files.read:
        if hits(text, names):
            return "in the body file" + ("" if hits(name, names) else f" {name}"), ""
    return "", "its name holds a private entry" if hits(files.unread, names) else files.unread


def mcp_writer(tool: str) -> bool:
    """A GitHub tool that writes: one of MCP_WRITERS, or one whose name holds a writing verb and is not
    plainly a reading one (`list_merge_queue`, `issue_read`)."""
    low = tool.lower()
    if not low.startswith("mcp__") or "github" not in low:
        return False
    if any(low.endswith("__" + w) for w in MCP_WRITERS):
        return True
    words = re.findall(r"[a-z0-9]+", re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", tool.split("__")[-1]).lower())
    reads = bool(words) and (words[0] in READ_VERBS or words[-1] == "read")
    return not reads and bool(WRITE_VERBS.intersection(words))


def raw_writer(raw: str) -> bool:
    """An unreadable event that still reads like an outward writer."""
    low = (raw or "").lower()
    return bool(GH_VERB.search(raw or "") or GH_API.search(raw or "")) or (
        "mcp__" in low and "github" in low and any(w in low for w in MCP_WRITERS)) or any(
        mcp_writer(m) for m in re.findall(r"mcp__[\w-]+", raw or ""))


def outward(ev) -> bool:
    """Is this event an outward writer? Kept apart from hooklib so a crash there cannot hide it."""
    if not isinstance(ev, dict):
        return raw_writer(_RAW)
    tool = str(ev.get("tool_name") or "")
    ti = ev.get("tool_input")
    cmd = ti.get("command") if isinstance(ti, dict) else None
    if tool in ("Bash", "PowerShell"):
        return gh_writes(cmd if isinstance(cmd, str) else str(ti or ""))
    return mcp_writer(tool)


_SEEN = None  # the event main() read, for the crash path
_RAW = ""
_READ = False  # False until the event was read; a crash before that cannot tell the tool


def main() -> None:
    global _SEEN, _RAW, _READ
    ev, _RAW = hl.read_event()
    _SEEN, _READ = ev, True
    if ev is None:  # R16: unreadable, so refuse it when it reads like an outward writer
        if raw_writer(_RAW):
            hl.block(UNREADABLE, rule=RULE, hard=True)
        hl.allow()
        return
    tool = str(ev.get("tool_name") or "")
    ti = ev.get("tool_input") or {}
    shell = tool in hl.SHELL_TOOLS and gh_writes(hl.command_of(ev))
    mcp = mcp_writer(tool)
    if not (shell or mcp):
        hl.allow()
        return
    names = load_names()
    if names is EMPTY:  # a configured list with no entries checks nothing, so it refuses
        if os.environ.get(NAMES_VAR):
            hl.block(LIST_EMPTY.format(var=NAMES_VAR), rule=RULE, hard=True)
        hl.allow()  # the default list, unconfigured, keeps its old verdict
        return
    if names is None:
        if os.environ.get(NAMES_VAR):  # R16: a list was configured, so its loss is not "off"
            hl.block(LIST_MISSING.format(var=NAMES_VAR), rule=RULE, hard=True)
        hl.allow(context=MISSING.format(var=NAMES_VAR))
        return
    hl.start_budget(RULE, SLOW, lambda: True)  # from here on the call is an outward writer
    if shell:
        where, unread = shell_where(hl.command_of(ev), str(ev.get("cwd") or ""), names, tool == "PowerShell")
        if unread and not where:
            hl.block(UNREAD.format(name=unread), rule=RULE, hard=True)
    else:
        where = "in the tool input" if any(hits(s, names) for s in strings_of(ti)) else ""
    if where:
        hl.block(REASON.format(where=where), rule=RULE, hard=True)
    hl.allow()


def no_helper() -> None:
    """hooklib is missing or broken. Read the event here; refuse an outward writer, or any
    call whose tool cannot be told; allow the rest. Always ends in exit 0 or 2."""
    global _RAW
    try:
        _RAW = sys.stdin.read()
        try:
            ev = json.loads(_RAW)
        except ValueError:
            ev = None
        refuse = outward(ev if isinstance(ev, dict) else None)
    except Exception:
        refuse = True
    if not refuse:
        sys.exit(0)
    sys.stderr.write(NO_HELPER + "\n")
    sys.exit(2)


def run() -> None:
    if hl is None:
        no_helper()
    try:
        main()
    except SystemExit:
        raise
    except Exception:  # R16: a crash refuses an outward writer and lets every other tool through
        try:  # a crash before the event was read, or one in outward(), cannot tell: refuse
            refuse = outward(_SEEN) if _READ else True
        except Exception:
            refuse = True
        if not refuse:
            sys.exit(0)
        try:
            hl.block(CRASH, rule=RULE, hard=True)
        except SystemExit:
            raise
        except Exception:
            pass
        sys.stderr.write(CRASH + "\n")
        sys.exit(2)


if __name__ == "__main__":
    if sys.argv[1:2] in (["-h"], ["--help"]):  # typed by a person; a hook call has no argument
        print(__doc__.strip() + "\n\nexample: echo '{}' | python outbound_text_guard.py  (Claude Code sends the event on stdin)")
        sys.exit(0)
    run()
