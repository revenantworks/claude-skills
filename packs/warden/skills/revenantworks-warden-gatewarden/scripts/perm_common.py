#!/usr/bin/env python3
"""perm_common.py: settings discovery, masked loading, rule matching and redaction
shared by the perm_* scripts. Stdlib only.

Matching follows the Claude Code permissions docs as read on 2026-12-24
(references/rule-grammar.md): deny, then ask, then allow, first match wins; a
shell line is read once, quotes, here-docs and blocks included, and each command in it
is checked (read_line); wrappers such as timeout and nohup are stripped; PowerShell
ignores case and reads aliases. shell_limits names what an allow rule does not approve.
This is a model of the documented behaviour for audit and explanation, not the
harness itself: `perm_explain.py` says so on every answer.
"""
from __future__ import annotations

import bisect
import functools
import hashlib
import json
import os
import posixpath
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "hooks"))
import hooklib as hl  # noqa: E402
import warden_fs as wfs  # noqa: E402

HOME = os.path.expanduser("~")
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
RULE_RE = re.compile(r"^\s*([A-Za-z_*][\w*-]*)\s*(?:\((.*)\))?\s*$", re.S)
SHELL_FAMILY = {"Bash", "PowerShell"}
WRAPPERS = {"time", "nice", "nohup", "stdbuf", "command", "builtin", "noglob", "timeout"}  # docs list; not xargs
PRIMARY_FIELD = {"Bash": "command", "PowerShell": "command", "Read": "file_path", "Edit": "file_path",
                 "Write": "file_path", "MultiEdit": "file_path", "Grep": "path", "Glob": "path",
                 "NotebookEdit": "notebook_path", "WebFetch": "url"}
# A path rule for one of these tools is accepted and never matched; the value is the tool whose rule is.
DEAD_TOOLS = {"Write": "Edit", "MultiEdit": "Edit", "NotebookEdit": "Edit", "Glob": "Read", "Grep": "Read"}
PATH_TOOLS = {"Read", "Edit", *DEAD_TOOLS}
# An allow Tool(*) for one of these covers the working folders only; the bare name covers every path.
STAR_TOOLS = {"Read", "Edit", "Write", "NotebookEdit"}
PARAM_RE = re.compile(r"\s*(-[A-Za-z]|[A-Za-z_]\w+)\s*:")  # param:value; a drive letter is one letter
# Tool(param:value) forms need the call's other fields, which a one-line input does not carry.
SHELL_PARAMS = {"run_in_background", "timeout", "description", "dangerouslyDisableSandbox"}
AGENT_PARAMS = {"model", "isolation", "run_in_background", "name", "mode"}
# PowerShell's own aliases (Get-Alias). A rule for the cmdlet also matches these.
PS_ALIASES = {alias: cmdlet for cmdlet, names in {
    "Clear-Content": "clc", "Copy-Item": "copy cp cpi", "Get-ChildItem": "dir gci ls", "Get-Content": "cat gc type",
    "Invoke-Expression": "iex", "Invoke-RestMethod": "irm", "Invoke-WebRequest": "iwr", "Move-Item": "mi move mv",
    "New-Item": "ni", "Remove-Item": "del erase rd ri rm rmdir", "Rename-Item": "ren rni", "Set-Item": "si",
    "Set-Location": "cd chdir sl", "Start-Process": "saps start", "Stop-Process": "kill spps"}.items()
    for alias in names.split()}


@functools.lru_cache(maxsize=8192)
def parse_rule(rule: str) -> tuple[str, str | None]:
    m = RULE_RE.match(rule or "")
    if not m:
        return (rule or "", None)
    return m.group(1), m.group(2)


def dead_path_rule(tool: str, spec: str | None) -> bool:
    """A rule with a path for a tool of DEAD_TOOLS. The bare name, `*` and param:value are live."""
    return tool in DEAD_TOOLS and (spec or "").strip() not in ("", "*") and not PARAM_RE.match(spec)


VAR_HEAD = re.compile(r"(?:%(\w+)%|\$env:(\w+)|\$\{(?:env:)?(\w+)\}|\$(\w+))(?=[\\/])", re.I)
VAR_HOMES = {"userprofile": "~", "home": "~", "appdata": "~/AppData/Roaming", "localappdata": "~/AppData/Local"}


def drive_form(path: str) -> str:
    """A path in the form a rule matches: //<letter>/rest for a drive letter, ~/rest for a variable that names
    a folder of the home. Any other path unchanged."""
    if re.match(r"[A-Za-z]:[\\/]", path):
        return f"//{path[0].lower()}/{path[3:]}".replace("\\", "/")
    m = VAR_HEAD.match(path)
    home = VAR_HOMES.get(next(g for g in m.groups() if g).lower()) if m else None
    return f"{home}{path[m.end():]}".replace("\\", "/") if m and home else path


def live_form(tool: str, spec: str | None) -> str | None:
    """The rule to write in place of a path rule that is never matched, or None for a live rule."""
    if dead_path_rule(tool, spec) or (tool in ("Read", "Edit") and spec and drive_form(spec) != spec):
        return f"{DEAD_TOOLS.get(tool, tool)}({drive_form(spec)})"
    return None


def fingerprint(value) -> str:
    raw = json.dumps(value, sort_keys=True) if not isinstance(value, str) else value
    return "sha256:" + hashlib.sha256(raw.encode("utf-8", "replace")).hexdigest()[:12]


def is_tracked(path: str) -> bool:
    d, name = os.path.split(os.path.abspath(path))
    try:
        p = subprocess.run(["git", "ls-files", "--error-unmatch", name], cwd=d, capture_output=True,
                           timeout=15, creationflags=NO_WINDOW)
        return p.returncode == 0
    except Exception:
        return False


def hook_text(hook: dict) -> str:
    """What a hook entry runs: its command (or url) and its args."""
    args = hook.get("args")
    return " ".join([str(hook.get("command") or hook.get("url") or "")]
                    + [str(a) for a in (args if isinstance(args, list) else [])])


def claude_home() -> str:
    """The folder Claude Code keeps its user files in: CLAUDE_CONFIG_DIR, else ~/.claude."""
    return os.path.abspath(os.path.expanduser(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join("~", ".claude")))


def discover(project: str) -> list[tuple[str, str]]:
    """(scope, path) for every settings file that exists, managed first."""
    program_files = os.environ.get("ProgramFiles")  # Windows managed-settings folder, read live
    cands = [
        ("managed", os.path.join(program_files, "ClaudeCode", "managed-settings.json") if program_files else ""),
        ("managed", "/Library/Application Support/ClaudeCode/managed-settings.json"),
        ("managed", "/etc/claude-code/managed-settings.json"),
        ("local", os.path.join(project, ".claude", "settings.local.json")),
        ("project", os.path.join(project, ".claude", "settings.json")),
        ("user", os.path.join(claude_home(), "settings.json")),
    ]
    return [(s, p) for s, p in cands if os.path.isfile(p)]


def load(path: str) -> dict:
    """Load one settings file. Never returns or raises with file content in it."""
    info = {"path": path, "data": None, "raw": "", "error": None, "eol": "\n"}
    try:
        with open(path, encoding="utf-8", newline="") as fh:
            raw = fh.read()
    except OSError as exc:
        info["error"] = f"unreadable ({type(exc).__name__})"
        return info
    info["raw"] = raw
    info["eol"] = "\r\n" if "\r\n" in raw else "\n"
    try:
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("top level is not an object")
        info["data"] = data
    except json.JSONDecodeError as exc:
        info["error"] = f"invalid JSON at line {exc.lineno} column {exc.colno}"
    except ValueError as exc:
        info["error"] = str(exc)
    return info


def line_of(raw: str, needle: str, kind: str = "") -> int:
    """The line a string stands on, 0 when it is not found; kind: look in the deny, ask or allow list."""
    idx = raw.find(json.dumps(needle), max(raw.find(f'"{kind}"'), 0) if kind else 0)
    return raw.count("\n", 0, idx) + 1 if idx >= 0 else 0


def added_dirs(data: dict) -> list[str]:
    """The additionalDirectories of one settings file."""
    dirs = (data.get("permissions") or {}).get("additionalDirectories")
    return [d for d in (dirs if isinstance(dirs, list) else []) if isinstance(d, str) and d.strip()]


def rules_of(data: dict) -> dict[str, list[str]]:
    perms = data.get("permissions") or {}
    return {k: [r for r in (perms.get(k) or []) if isinstance(r, str)] for k in ("deny", "ask", "allow")}


# ---------------------------------------------------------------- matching

def posix(path: str) -> str:
    """A path as rules see it: forward slashes, the drive `C:/` as `/c/`."""
    p = path.replace("\\", "/")
    return f"/{p[0].lower()}{p[2:]}" if re.match(r"[A-Za-z]:(?:/|$)", p) else p


def absolute(text: str, cwd: str) -> str:
    p = posix(text.strip())
    if p == "~" or p.startswith("~/"):
        p = posix(os.path.expanduser("~")) + p[1:]
    elif not p.startswith("/"):
        p = posix(cwd) + "/" + p
    return "/" + posixpath.normpath(p).lstrip("/")


def rule_root(source: str | None, cwd: str) -> str:
    """The folder a `/path` rule starts from: the project, or the user folder for the user file."""
    if not source:
        return cwd
    folder = os.path.dirname(os.path.abspath(source))
    user = {os.path.normcase(p) for p in (claude_home(), os.path.join(os.path.expanduser("~"), ".claude"))}
    if os.path.basename(folder) == ".claude" and os.path.normcase(folder) not in user:
        return os.path.dirname(folder)
    return folder


GLOB_PART = re.compile(r"(/\*\*/|\*\*|\*|\?|\[[!^]?\]?[^\]/]*\])")


@functools.lru_cache(maxsize=8192)
def glob_text(spec: str) -> str | None:
    """A gitignore pattern as a regular expression, or None when a `[` in it has no reading here."""
    known = {"/**/": "/(?:.*/)?", "**": ".*", "*": "[^/]*", "?": "[^/]"}
    out = []
    for k, p in enumerate(GLOB_PART.split(spec)):
        if k % 2 and p[0] == "[":
            no = p[1] in "!^"
            inner = re.sub(r"([\\\[\]^&|~])", r"\\\1", p[1 + no:-1])
            if not inner or r"\[:" in inner:
                return None
            p = f"(?!/)[{'^' * no}{inner}]"
        elif k % 2:
            p = known[p]
        elif "[" in p:
            return None
        else:
            p = re.escape(p)
        out.append(p)
    try:
        return re.compile("".join(out)).pattern
    except re.error:
        return None


def unread_path_rule(rule: str, tool: str) -> bool:
    """A path rule for this tool whose pattern glob_text cannot read."""
    rt, spec = parse_rule(rule)
    return bool(spec) and tool in PATH_TOOLS and not spec.startswith("!") and tool_family_match(rt, tool) and \
        not dead_path_rule(rt, spec) and glob_text(spec.strip().replace("\\", "/")) is None


def path_matches(spec: str, text: str, kind: str, source: str | None, cwd: str, roots=()) -> bool:
    """roots: the added working folders, where a relative deny or ask starts too."""
    s = spec.strip().replace("\\", "/")
    if s.startswith("!"):
        return False
    tops = [""]
    if s.startswith("//"):
        s = s[1:]
    elif s == "~" or s.startswith("~/"):
        tops, s = [posix(os.path.expanduser("~"))], s[1:]
    elif s.startswith("/"):
        tops = [posix(rule_root(source, cwd))]
    elif posix(s) != s:
        s = posix(s)
    else:
        # A bare name floats; `one-folder/**` and `one-folder/` float in a deny or an ask, never in an allow.
        floats = "/" not in s or (kind != "allow" and re.fullmatch(r"(?!\.\.?/)[^/]+/(?:\*\*)?", s))
        tops = [posix(cwd), *(() if kind == "allow" or s.startswith("./") else roots)]
        s = ("/**/" if floats else "/") + s.removeprefix("./")
    pat = glob_text(s.rstrip("/"))
    if pat is None:
        return False
    # A matched folder covers what is under it; an allow for `folder/` covers only that.
    tail = "/.*" if kind == "allow" and s.endswith("/") else "(?:/.*)?"
    full, flags = absolute(text, cwd), re.S | (re.I if os.name == "nt" else 0)     # Windows paths ignore case
    return any(re.fullmatch(re.escape(top.rstrip("/")) + pat + tail, full, flags) for top in tops)


@functools.lru_cache(maxsize=8192)
def text_pattern(spec: str, flags: int) -> re.Pattern:
    if spec.endswith((":*", " *")):          # both mean: these words, then more words, or nothing more
        only = "*" not in spec[:-2]          # when this is the rule's only wildcard
        return re.compile(re.escape(spec[:-2]).replace(r"\*", ".*") + (r"(?:\s.*)?" if only else r"\s.*"), flags)
    return re.compile(re.escape(spec).replace(r"\*", ".*"), flags)


def spec_matches(tool: str, spec: str | None, text: str, kind: str = "deny", source: str | None = None,
                 cwd: str | None = None, roots=()) -> bool:
    """Does the rule text in the parentheses match this input? source: the settings file it is in."""
    if spec is None or spec.strip() in ("", "*"):
        return True
    text = text.strip()
    if tool in PATH_TOOLS:
        return path_matches(spec, text, kind, source, os.path.abspath(cwd or os.getcwd()), roots)
    flags = re.S
    if tool == "WebFetch" and spec.startswith("domain:"):
        host = re.split(r"[/?#]", re.sub(r"^\w+://", "", text))[0].split("@")[-1]
        spec, host = spec[7:].strip().rstrip("."), re.sub(r":\d+$", "", host).rstrip(".")
        front, rest = (r".*\.", spec[2:]) if spec.startswith("*.") else ("", spec)
        # Any other star stays between two dots.
        return spec == "*" or re.fullmatch(front + re.escape(rest).replace(r"\*", "[^.]*"), host, re.I) is not None
    texts = [text]
    if tool == "PowerShell":
        flags |= re.I
        first, _, rest = text.partition(" ")
        if first.lower() in PS_ALIASES:
            texts.append(f"{PS_ALIASES[first.lower()]} {rest}".strip())
    return any(text_pattern(spec, int(flags)).fullmatch(t) for t in texts)


def tool_family_match(rule_tool: str, tool: str, kind: str = "deny") -> bool:
    if rule_tool == tool:
        return True
    if "*" in rule_tool:                     # an allow glob counts only after a literal server name
        return ((kind != "allow" or re.match(r"mcp__[^*]+?__", rule_tool) is not None)
                and re.fullmatch(re.escape(rule_tool).replace(r"\*", ".*"), tool) is not None)
    if rule_tool.startswith("mcp__") and tool.startswith(rule_tool + "__"):
        return kind != "allow" or "__" not in tool[len(rule_tool) + 2:]
    return (rule_tool == "Read" and tool in ("Grep", "Glob")) or \
           (rule_tool == "Edit" and tool in ("Write", "MultiEdit", "NotebookEdit"))


def rule_matches(rule: str, kind: str, tool: str, text: str, source: str | None, cwd: str | None, roots=()) -> bool:
    rt, spec = parse_rule(rule)
    if dead_path_rule(rt, spec):
        return False
    reached = tool_family_match(rt, tool, kind) or (  # a Read path deny also blocks Edit and Write there
        kind == "deny" and rt == "Read" and bool(spec) and tool in ("Edit", "Write", "MultiEdit"))
    return reached and spec_matches(tool, spec, text, kind, source, cwd, roots)


def out_of_reach(rule: str, text: str, files: list[dict], cwd: str | None) -> bool:
    """An allow Edit(*), Write(*), NotebookEdit(*) or Read(*) on a path outside the working folders: cwd
    and every file's `dirs`. False with no cwd: the caller does not know the folders."""
    rt, spec = parse_rule(rule)
    if cwd is None or rt not in STAR_TOOLS or (spec or "").strip() != "*":
        return False
    return not in_work_folders(text, files, os.path.abspath(cwd))


def added_roots(files: list[dict], cwd: str | None, tool: str = "Read") -> list[str]:
    base = os.path.abspath(cwd or os.getcwd())
    return [absolute(d, base) for f in files for d in f.get("dirs", [])] if tool in PATH_TOOLS else []


def in_work_folders(text: str, files: list[dict], base: str) -> bool:
    fold = str.casefold if os.name == "nt" else str
    path = fold(absolute(text, base))
    return any(path == r or path.startswith(r.rstrip("/") + "/")
               for r in map(fold, [absolute(base, base), *added_roots(files, base)]))


# Protected paths, as code.claude.com/docs/en/permission-modes lists them on 2026-12-24: "`permissions.allow`
# rules in settings files do not pre-approve protected-path writes."
PROTECTED = set(""".git .vscode .idea .husky .cargo .devcontainer .yarn .mvn .claude .gitconfig .gitmodules .bashrc
    .bash_profile .bash_login .bash_aliases .bash_logout .zshrc .zprofile .zshenv .zlogin .zlogout .profile .envrc
    .npmrc .yarnrc .yarnrc.yml .pnp.cjs .pnp.loader.mjs .pnpmfile.cjs bunfig.toml .bunfig.toml .bazelrc .bazelversion
    .bazeliskrc .pre-commit-config.yaml lefthook.yml lefthook.yaml .lefthook.yml .lefthook.yaml
    gradle-wrapper.properties maven-wrapper.properties .devcontainer.json .ripgreprc pyrightconfig.json .mcp.json
    .claude.json remote-settings.json""".split())
# What the same list leaves open under a .claude folder; ~ stands for the one in the user folder.
CLAUDE_OPEN = re.compile(r"worktrees/[^/]+/.|agent-memory[^/]*/.*\.md$|~projects/[^/]+/memory/.*\.md$|~jobs/[^/]+/tmp/.")


def never_allowed(tool: str, path: str, cwd: str) -> str | None:
    """Why no allow rule approves this path for this tool, or None: a network path, or a write to a protected one."""
    full = absolute(path, cwd)
    if re.match(r"//[^/]", path.strip().replace("\\", "/")) or full.startswith("/net/"):
        return "a network path"
    if tool == "Read" or DEAD_TOOLS.get(tool) == "Read" or tool not in PATH_TOOLS:
        return None
    # Windows opens `.git.` and `.git::$DATA` as `.git`.
    names = [n.split(":")[0].rstrip(". ") for n in full.lower().strip("/").split("/")]
    home = absolute("~", cwd).lower().strip("/")
    for i, name in enumerate(names):
        rest = "/".join(names[i + 1:])
        if name == ".claude" and (CLAUDE_OPEN.match(rest) or (
                "/".join(names[:i]) == home and CLAUDE_OPEN.match("~" + rest))):
            continue
        if name in PROTECTED or names[i:i + 2] == [".config", "git"]:
            return "a protected path"
    return None


def decide(tool: str, text: str, files: list[dict], cwd: str | None = None) -> dict:
    """First-match walk for one simple input. files: [{path, rules, dirs}]; dirs is optional."""
    roots = added_roots(files, cwd, tool)
    for kind in ("deny", "ask", "allow"):
        texts = [text]
        if kind == "allow" and tool == "Bash":
            if isinstance(text, Part) and text.lead:       # the rule may spell out the variables in front
                texts.append(text.full)
            texts += re.findall(r"^xargs\s+(grep(?:\s.*)?)$", text, re.S)     # with no flags of its own
        for f in files:
            for r in f["rules"][kind]:
                if any(rule_matches(r, kind, tool, t, f["path"], cwd, roots) for t in texts) and not (
                        kind == "allow" and out_of_reach(r, text, files, cwd)):
                    return {"decision": kind, "rule": r, "file": f["path"]}
    return {"decision": "default", "rule": None, "file": None}


def short_rules(tool: str, text: str, files: list[dict], cwd: str) -> list[dict]:
    """The allow rules that name this tool and stop at the working folders, short of this path."""
    return [{"rule": r, "kind": "allow", "file": f["path"]} for f in files for r in f["rules"]["allow"]
            if tool in PATH_TOOLS and rule_matches(r, "allow", tool, text, f["path"], cwd)
            and out_of_reach(r, text, files, cwd)]


def dead_rules(tool: str, text: str, files: list[dict], cwd: str | None = None) -> list[dict]:
    """The dead path rules whose text fits this input: they look as if they decide the call and never do."""
    out, roots = [], added_roots(files, cwd, tool)
    for kind in ("deny", "ask", "allow"):
        for f in files:
            for r in f["rules"][kind]:
                rt, spec = parse_rule(r)
                if rt == tool and dead_path_rule(rt, spec) and spec_matches(tool, spec, text, kind, f["path"], cwd, roots):
                    out.append({"rule": r, "kind": kind, "file": f["path"], "live": live_form(rt, spec)})
    return out


def not_modelled(d: dict, tool: str, text: str, files: list[dict], cwd: str | None = None) -> str | None:
    """The first rule that could change decision d and is in a form this model cannot read, or None."""
    order, roots = ("deny", "ask", "allow", "default"), added_roots(files, cwd, tool)
    for kind in order[:order.index(d["decision"]) + 1]:
        for f in files:
            for r in f["rules"].get(kind, []):
                rt, spec = parse_rule(r)
                if not spec or dead_path_rule(rt, spec) or not tool_family_match(rt, tool, kind):
                    continue
                if tool in PATH_TOOLS and spec.startswith("!"):
                    if d["decision"] == kind and d["file"] == f["path"] and \
                            spec_matches(tool, spec[1:], text, kind, f["path"], cwd, roots):
                        return r             # a carve-out from the rule that decided
                    continue
                if kind == d["decision"] and r != d["rule"]:
                    continue
                if kind != "allow" and unread_path_rule(r, tool):
                    return r
                if tool in PATH_TOOLS and re.match(r"[A-Za-z]:[\\/]", spec):
                    if spec_matches(tool, spec, text, kind, f["path"], cwd):
                        return r             # the documented spelling is //c/path
                    continue
                param = PARAM_RE.match(spec)
                if not param or kind == d["decision"] or param.group(1) == PRIMARY_FIELD.get(tool) or tool == "Skill":
                    continue
                if tool in SHELL_FAMILY and param.group(1) not in SHELL_PARAMS:
                    continue
                if tool in ("Agent", "Task") and param.group(1) not in AGENT_PARAMS:
                    continue
                if tool == "WebFetch" and param.group(1) in ("domain", "http", "https"):
                    continue
                return r
    # `xargs` with no flags: the docs name grep as covered, rm and sed as not, and no other command.
    behind = re.match(r"xargs\s+(?!-|(?:grep|rm|sed)(?:\s|$))(\S.*)", text, re.S) if tool == "Bash" else None
    if behind and d["decision"] == "default":
        return decide(tool, behind[1], files, cwd)["rule"]
    return None


# ---------------------------------------------------------------- reading a shell line

MAX_LINE = 10_000                            # the docs: a longer command always prompts
CLOSED_BY = {"if": "fi", "{": "}", "while": "done", "until": "done"}
WRAPPER_VALUES = {"timeout": {"-k", "-s", "--kill-after", "--signal"}, "nice": {"-n", "--adjustment"},
                  "stdbuf": {"-i", "-o", "-e", "--input", "--output", "--error"},
                  "time": {"-f", "-o", "--format", "--output"}}
ASSIGNED = re.compile(r"([A-Za-z_]\w*)(?:\[[^\]]*\])?\+?=")
BINDS = {"&&", "||", "|", "|&"}              # a separator with a command on both sides
WORD_END = r"(?=[\s;&|()<>]|$)"
HEAD = re.compile(rf"""
      (?P<skip>(?:then|else|elif|do|!){WORD_END} | time(?:\s+-p)?(?=\s+[^-\s]) | coproc(?:\s+\w+(?=\s+[{{(]))?(?=\s)
             | function\s+[^\s()]+\s*(?:\(\s*\))? | [^\s()<>;&|'"\\$`=\#]+[ \t]*\(\s*\))
    | (?P<open>if|while|until|\{{){WORD_END} | (?P<shut>fi|done|esac|\}}){WORD_END}
    | (?P<loop>(?:for|select)\s+\w+)\s+do{WORD_END} | (?P<head>for|select|case)(?=[\s(])
    | (?P<test>\[\[)(?=\s) | (?P<math>\(\() | (?P<sub>\()""", re.X)
CASE_GAP = re.compile(r"(?:\s|#[^\n]*)*")
REDIRECT = re.compile(r"(\d+|\{\w+\})?(?:&>>?|<<<|<<-?|<>|<&|>&|>>|>\||>|<)")
DOC_TAG = re.compile(r"""[ \t]*((?:'[^']*'|"[^"]*"|\\.|[^\s;&|()<>'"\\])+)""", re.S)
SEPARATOR = re.compile(r";;&|;;|;&|;|&&|\|\||\|&|\||&")
PLAIN_RUN = re.compile(r"""[^\s'"\\$`#;&|()<>]+""")
SPAN_RUN = re.compile(r"""[^\\'"$`()\]}<>#]+""")
BACKTICKS = re.compile(r"`((?:[^`\\]|\\.)*)`", re.S)
ANSI_QUOTE = re.compile(r"\$'(?:[^'\\]|\\.)*'", re.S)
PS_QUOTE = re.compile(r"'(?:[^']|'')*'")
PS_HERE = re.compile(r"@(['\"])[ \t]*\r?\n")
PS_REDIRECT = re.compile(r"([1-6*])?>>?(?:&[1-6])?")
PS_RUN = re.compile(r"""[^\s'"`#;&|(){}<>@$\u2018-\u201f]+""")
PS_BLOCK = re.compile(r"(?i)(?:if|elseif|else|for|foreach|while|do|until|switch|try|catch|finally|trap|function|filter)\b")


class Op(str):
    """A redirect operator among the words. glue: no space before its target; body: a here-doc's text."""
    glue, body = False, ""


class Part(str):
    """One simple command, as a rule sees it. toks: its words and redirect operators; lead: the variables
    set in front of it; full: the text with those variables and with the wrappers."""
    toks, lead, full = (), (), ""


class _Reader:
    """One pass over a shell line. `out` lists collect the words of each command; faults: what could not
    be read; soft: a form that is read, and that no allow rule approves."""

    def __init__(self, text: str, up: "_Reader | None" = None):
        self.t, self.n, self.docs = text, len(text), []
        self.inner, self.faults, self.soft, self.level = (
            (up.inner, up.faults, up.soft, up.level) if up else ([], [], [], [0]))

    def fault(self, what: str) -> int:
        """Name what stopped the reading, the first one only, and go to the end of the text."""
        if not self.faults:
            self.faults.append(what)
        return self.n

    def closed(self, live: bool, op: str) -> None:
        if op and not live:
            self.soft.append(f"`{op}` with no command after it")

    def split(self, live: bool, op: str, sep: str) -> str:
        """The separator that still waits for a command, after `sep` was read."""
        if sep in BINDS and not live:
            self.soft.append(f"`{sep}` with no command before it")
        elif sep != "\n":
            self.closed(live, op)
        return sep if sep in BINDS else op if sep == "\n" and not live else ""

    # -- Bash

    def bash(self, i: int, close: str | None, out: list) -> int:
        """Read commands from i to the closing bracket, or to the end; the index after it."""
        t, n = self.t, self.n
        toks, word, blocks = [], [], []      # blocks: what closes each open block; a case is head, pattern or body
        live, op = False, ""                 # live: a command was read since the last separator
        self.level[0] += 1
        if self.level[0] > 60:
            return self.fault("more than 60 brackets inside each other")

        def flush() -> bool:
            nonlocal toks
            if word:
                toks.append("".join(word))
                word.clear()
            if toks:
                out.append(toks)
                toks = []
                return True
            return live

        while i < n:
            c, at = t[i], i
            state = blocks[-1] if blocks else ""
            if state == "pattern":
                i = CASE_GAP.match(t, i).end()
                if re.compile("esac" + WORD_END).match(t, i):
                    blocks.pop()
                    i, live = i + 4, True
                elif i < n:
                    i = self.span(i + (t[i] == "("), ")", "data")
                    blocks[-1] = "body"
                continue
            if c in " \t\r" or (c == "\n" and state == "head"):
                if word:
                    toks.append("".join(word))
                    word.clear()
                i += 1
                continue
            if state == "head" and not word and len(toks) > 1 and re.compile(r"in(?=\s)").match(t, i):
                toks.append("in")
                live, blocks[-1], i = flush(), "pattern", i + 2
                continue
            m = HEAD.match(t, i) if not toks and not word else None
            if m:
                i = m.end()
                if m["open"]:
                    blocks.append(CLOSED_BY[m["open"]])
                elif m["shut"]:
                    if state != {"esac": "body"}.get(m["shut"], m["shut"]):
                        return self.fault(f"a `{m['shut']}` that closes nothing")
                    blocks.pop()
                    live = True
                elif m["loop"]:
                    out.append(m["loop"].split())
                    blocks.append("done")
                elif m["head"]:
                    toks.append(m["head"])
                    blocks.append("head" if m["head"] == "case" else "done")
                elif m["sub"]:
                    i, live = self.bash(i, ")", out), True
                elif m["test"] or m["math"]:
                    i = self.span(i, "]]", "test") if m["test"] else self.span(i, "))", "arith")
                    word.append(t[at:i])
                continue
            fd = REDIRECT.match(t, i) if c in "<>&{" or c.isdigit() else None
            if c == "'":
                i = t.find("'", i + 1) + 1 or self.fault("a quote with no end")
                word.append(t[at:i])
            elif c == '"':
                i = self.span(i + 1, '"', "dq")
                word.append(t[at:i])
            elif c == "\\":
                i += 2
                if t[at + 1:i] != "\n":      # a line that goes on
                    word.append(t[at:i])
            elif c in "$`" or t.startswith(("<(", ">("), i):
                i = self.substitution(i, "")
                word.append(t[at:i])
            elif c == "#" and not word:
                i = t.find("\n", i)
                i = n if i < 0 else i
            elif fd and not (fd[1] and word):
                if word:
                    toks.append("".join(word))
                    word.clear()
                o, i = Op(fd[0]), fd.end()
                o.glue = i < n and t[i] not in " \t\r\n"
                toks.append(o)
                if re.search(r"(?<!<)<<-?$", o):
                    tag = DOC_TAG.match(t, i)
                    if not tag:
                        return self.fault("a here-doc with no end")
                    self.docs.append((o, re.sub(r"""['"\\]""", "", tag[1]), re.search(r"""['"\\]""", tag[1])))
            elif c == "\n":
                live = flush()
                op, live = self.split(live, op, c), False
                i = self.here_docs(i + 1)
            elif c in ";&|":
                sep = SEPARATOR.match(t, i)[0]
                i += len(sep)
                live = flush()
                if sep in (";;", ";&", ";;&"):
                    if state != "body":
                        return self.fault(f"a `{sep}` outside a case")
                    blocks[-1] = "pattern"
                    self.closed(live, op)
                    op = ""
                else:
                    op = self.split(live, op, sep)
                live = False
            elif c == "(" and word and word[-1][-1] in "=?*+@!":
                i = self.span(i + 1, ")", "array" if word[-1][-1] == "=" else "data")
                word.append(t[at:i])
            elif t.startswith("((", i) and toks == ["for"]:
                i = self.span(i + 2, "))", "arith")
                word.append(t[at:i])
                live = flush()
            elif c == "(":
                return self.end(flush, "a `(` in the middle of a command")
            elif c == ")":
                if close != ")":
                    return self.end(flush, "a `)` with no `(`")
                self.closed(flush(), op)
                self.level[0] -= 1
                return i + 1 if not blocks else self.fault(f"a block with no `{blocks[-1]}`")
            else:
                run = PLAIN_RUN.match(t, i)
                i = run.end() if run else i + 1
                word.append(t[at:i])
        live = flush()
        self.closed(live, op)
        self.level[0] -= 1
        if close or blocks:
            return self.fault("a `(` with no end" if close else "a block with no end")
        return self.fault("a here-doc with no end") if self.docs else n

    def end(self, flush, what: str) -> int:
        flush()
        return self.fault(what)

    def here_docs(self, i: int) -> int:
        """Take the bodies that start at line start i away from the commands; the index after them."""
        for o, tag, quoted in self.docs:
            tabs = r"\t*" if o.endswith("-") else ""
            m = re.compile(rf"^{tabs}{re.escape(tag)}\r?$", re.M).search(self.t, i)
            if not m:
                return self.fault("a here-doc with no end")
            o.body = self.t[i:m.start()]
            if not quoted:
                _Reader(o.body, self).span(0, None, "doc")
            i = min(m.end() + 1, self.n)
        self.docs = []
        return i

    def span(self, i: int, end: str | None, kind: str) -> int:
        """Pass over text that is no command (quotes, arithmetic, `${ }`, arrays, tests, here-docs) and
        read the substitutions in it; the index after `end`."""
        t, depth = self.t, 0
        while i < self.n:
            run = SPAN_RUN.match(t, i)
            if run:
                i = run.end()
                continue
            c = t[i]
            if end and not depth and t.startswith(end, i):
                return i + len(end)
            if c == "\\":
                i += 2
            elif c in "$`" or (kind in ("data", "array", "test") and t.startswith(("<(", ">("), i)):
                i = self.substitution(i, kind)
            elif c == '"' and kind not in ("dq", "doc"):
                i = self.span(i + 1, '"', "dq")
            elif c == "'" and kind in ("data", "array", "test", "param"):
                i = t.find("'", i + 1) + 1 or self.fault("a quote with no end")
            elif c == "#" and kind == "array" and t[i - 1].isspace():
                i = t.find("\n", i) + 1 or self.n
            elif c == "(" and kind in ("data", "array", "arith"):
                i, depth = i + 1, depth + 1
            elif c == ")" and kind in ("data", "array", "arith"):
                if not depth:
                    return self.fault("a `((` that is no arithmetic")
                i, depth = i + 1, depth - 1
            else:
                i += 1
        return self.n if end is None else self.fault(f"a quote or bracket with no `{end}`")

    def substitution(self, i: int, kind: str) -> int:
        """Read what a `$`, a backtick or a `<(` at i starts; the index after it."""
        t = self.t
        if t[i] == "`":
            m = BACKTICKS.match(t, i)
            if not m:
                return self.fault("a backtick with no end")
            if "\\`" in m[1]:
                return self.fault("backticks inside backticks")
            _Reader(re.sub(r"\\([$\\])", r"\1", m[1]), self).bash(0, None, self.inner)
            return m.end()
        if t.startswith("$((", i):
            return self.span(i + 3, "))", "arith")
        if t[i + 1:i + 2] == "(":
            return self.bash(i + 2, ")", self.inner)
        quoted = kind in ("dq", "doc", "quoted param")
        if t.startswith("${", i):
            return self.nest(i + 2, "}", "quoted param" if quoted else "param")
        if t.startswith("$'", i) and not quoted:
            m = ANSI_QUOTE.match(t, i)
            return m.end() if m else self.fault("a quote with no end")
        return i + 1

    def nest(self, i: int, end: str, kind: str) -> int:
        self.level[0] += 1
        i = self.span(i, end, kind) if self.level[0] <= 60 else self.fault("more than 60 brackets inside each other")
        self.level[0] -= 1
        return i

    # -- PowerShell

    def posh(self, i: int, close: str | None, out: list, table: bool = False) -> int:
        """The PowerShell counterpart of bash(). table: the text of an `@{ }`, where a value is a command."""
        t, n = self.t, self.n
        toks, word, live, op = [], [], False, ""
        self.level[0] += 1
        if self.level[0] > 60:
            return self.fault("more than 60 brackets inside each other")

        def flush() -> bool:
            nonlocal toks
            if word:
                toks.append("".join(word))
                word.clear()
            found, toks = toks, []
            if found:
                out.append(value_of(found) or [found[0]] if table else found)
            return bool(found) or live

        while i < n:
            c, at = t[i], i
            redirect = PS_REDIRECT.match(t, i) if c in ">*123456" else None
            if c in " \t\r":
                if word:
                    toks.append("".join(word))
                    word.clear()
                i += 1
            elif c == "`":
                i += 3 if t.startswith("\r\n", i + 1) else 2
                if t[at + 1:i].strip("\r\n"):
                    word.append(t[at:i])
            elif "\u2018" <= c <= "\u201f":
                return self.end(flush, "a curly quote")
            elif t.startswith("<#", i):
                i = t.find("#>", i) + 2
                if i < 2:
                    return self.end(flush, "a `<#` with no end")
            elif c == "#" and not word:
                i = t.find("\n", i)
                i = n if i < 0 else i
            elif c == "'":
                m = PS_QUOTE.match(t, i)
                i = m.end() if m else self.fault("a quote with no end")
                word.append(t[at:i])
            elif c == '"':
                i = self.posh_quote(i + 1, '"')
                word.append(t[at:i])
            elif c == "@" and PS_HERE.match(t, i):
                m = PS_HERE.match(t, i)
                i = t.find(f"\n{m[1]}@", m.end() - 1) + 3
                if i < 3:
                    i = self.fault("a here-string with no end")
                elif m[1] == '"':
                    _Reader(t[m.end():i - 2], self).posh_quote(0, "")
                word.append(t[at:i])
            elif t.startswith("${", i):
                i = t.find("}", i) + 1 or self.fault("a `${` with no end")
                word.append(t[at:i])
            elif c in "({" or t.startswith(("$(", "@(", "@{"), i):
                first = c in "({"
                kind = c if first else t[i + 1]
                i = self.posh(i + (1 if first else 2), ")" if kind == "(" else "}", self.inner, c == "@" and kind == "{")
                word.append(t[at:i])
                if c == "{" and PS_BLOCK.match(toks[0] if toks else word[0]):
                    live = flush()           # the block ends the statement; no separator has to follow
            elif c in ")}":
                if c != close:
                    return self.end(flush, f"a `{c}` that closes nothing")
                self.closed(flush(), op)
                self.level[0] -= 1
                return i + 1
            elif redirect and not (redirect[1] and word):
                if word:
                    toks.append("".join(word))
                    word.clear()
                o, i = Op(redirect[0]), redirect.end()
                o.glue = i < n and t[i] not in " \t\r\n" and "&" not in o
                toks.append(o)
            elif c == "&" and not toks and not word and not t.startswith("&&", i):
                toks.append("&")             # the call operator
                i += 1
            elif c in ";|&\n":
                sep = t[i:i + 2] if t.startswith(("&&", "||"), i) else c
                live = flush()
                op, live, i = self.split(live, op, sep), False, i + len(sep)
            elif t.startswith("--%", i) and not word:
                return self.end(flush, "the stop-parsing mark `--%`")
            else:
                run = PS_RUN.match(t, i)
                i = run.end() if run else i + 1
                word.append(t[at:i])
        self.closed(flush(), op)
        self.level[0] -= 1
        return self.fault(f"a bracket with no `{close}`") if close else n

    def posh_quote(self, i: int, end: str) -> int:
        """Pass over a PowerShell "..." or, with no end, a here-string's text, and read its `$( )`."""
        t = self.t
        while i < self.n:
            if t[i] == "`" or (end and t.startswith('""', i)):
                i += 2
            elif end and t[i] == end:
                return i + 1
            elif t.startswith("$(", i):
                i = self.posh(i + 2, ")", self.inner)
            else:
                i += 1
        return self.fault("a quote with no end") if end else self.n


def value_of(toks: list) -> list:
    """The words after the `=` of a PowerShell `name = value`, or [] when there is none."""
    for k, w in enumerate(toks):
        eq = re.sub(r"""'[^']*'|"[^"]*"|\[[^\]]*\]|[({].*""", lambda m: "_" * len(m[0]), w, flags=re.S).find("=")
        if eq >= 0:
            return ([w[eq + 1:]] if w[eq + 1:] else []) + toks[k + 1:]
    return []


def posh_values(toks: list) -> list[list]:
    """The commands a PowerShell statement runs for their value: `$x = cmd`, `return cmd`, `$x in cmd`."""
    out = []
    while toks:
        first = toks[0].lower()
        if first in ("return", "throw", "exit"):
            toks = toks[1:]
        elif first[:1] in "$[" and len(toks) > 2 and toks[1].lower() == "in":
            toks = toks[2:]
        elif first[:1] in "$[":
            toks = value_of(toks)
        else:
            break
        out.append(toks)
    return [x for x in out if x]


def join_words(toks) -> str:
    text = "".join(w if isinstance(w, Op) and w.glue else w + " " for w in toks).strip()
    return text + "".join("\n" + w.body.rstrip("\n") for w in toks if isinstance(w, Op) and w.body)


def unwrap(toks: list) -> tuple[list, list[str]]:
    """The words without the variables and the documented wrappers in front, and those variables' names."""
    i, names = 0, []
    while i < len(toks) and not isinstance(toks[i], Op):
        name = ASSIGNED.match(toks[i])
        if name:
            names.append(name[1])
            i += 1
            continue
        w = toks[i]
        if w not in WRAPPERS or (w == "command" and re.match(r"-p?[vV]", "".join(toks[i + 1:i + 2]))):
            break                            # `command -v x` asks about x and does not run it
        i += 1
        while i < len(toks) and toks[i].startswith("-"):
            i += 2 if toks[i] in WRAPPER_VALUES.get(w, ()) else 1
        i += w == "timeout"                  # its duration
    return (toks[i:], names) if toks[i:] else (toks, [])


def part_of(toks: list) -> Part:
    rest, names = unwrap(toks)
    p = Part(join_words(rest))
    p.toks, p.lead, p.full = tuple(rest), tuple(names), join_words(toks)
    return p


@functools.lru_cache(maxsize=1024)
def read_line(tool: str, command: str) -> tuple[tuple, tuple, tuple, tuple]:
    """(the commands of the line itself, those inside a substitution or block, what could not be read,
    what is read and never approved by an allow rule)."""
    r, top = _Reader(command), []
    if tool == "PowerShell":
        r.posh(0, None, top)
        inner = [x for toks in r.inner for x in [toks] + posh_values(toks)]
        inner = [x for toks in top for x in posh_values(toks)] + inner
        inner = [x for x in inner if re.match(r"[A-Za-z&.]", x[0])]  # a value such as $x is no command
    else:
        r.bash(0, None, top)
        inner = r.inner
    soft = list(r.soft)
    if len(command) > MAX_LINE:
        soft.append(f"a command of more than {MAX_LINE:,} characters")
    return tuple(map(part_of, top)), tuple(map(part_of, inner)), tuple(r.faults), tuple(soft)


def split_command(tool: str, command: str, nested: bool = True) -> list[str]:
    """The simple commands of a line; with nested, those inside a substitution or a PowerShell block come
    last, each once."""
    if tool not in SHELL_FAMILY:
        return [command]
    top, inner, _, _ = read_line(tool, command)
    return list(dict.fromkeys(top + inner) if nested else top) or [command]


# ---------------------------------------------------------------- what a shell rule does not approve

SAFE_VARIABLES = {"NODE_ENV"}                # the only one the docs name
EXEC_WRAPPERS = {"watch", "setsid", "ionice", "flock"}
FIND_ACTION = re.compile(r"-(?:exec|execdir|ok|okdir|delete|rm|fprint|fprint0|fprintf|fls|files0-from)$")
FILE_COMMANDS = set("""less more grep egrep fgrep rg awk cut sort uniq wc od xxd strings nl tac diff cmp cp mv rm touch
    ln dd truncate chmod base64 source . get-content set-content add-content clear-content out-file select-string
    copy-item move-item remove-item rename-item""".split())
SHOWN_COMMANDS = {"cat", "head", "tail", "sed"}   # the docs: a Read or Edit deny covers the files these name
CHANGE_FOLDER = {"cd", "pushd", "popd", "set-location", "push-location", "pop-location"}


def unquote(word: str, ps: bool) -> str:
    """The word without its quotes and escapes."""
    if ps:
        return re.sub(r"""['"`]""", "", word)
    return re.sub(r"""\$?'([^']*)'|\$?"((?:[^"\\]|\\.)*)"|\\(.)""", lambda m: m[1] or m[2] or m[3] or "", word, flags=re.S)


def plain_word(word: str, ps: bool) -> str | None:
    """The one path a word stands for, or None when the shell still fills it in."""
    bare = re.sub(r"'[^']*'" if ps else r"'[^']*'|\\.", "", word, flags=re.S)
    opened = re.sub(r'"[^"]*"', "", bare)    # a glob or a brace inside double quotes is text
    return None if re.search(r"[$`]", bare) or re.search(r"[*?\[{]", opened) else unquote(word, ps)


def critical_path(word: str, cwd: str) -> bool:
    """Is it a root, a top-level or home folder, the working folder or one above it, or all of `$X/`?"""
    base = re.sub(r"(?:^|(?<=[/\\]))\*+$", "", word)
    if re.fullmatch(r"\$\{?\w+\}?[/\\]?", base):
        return True
    path = absolute(base or ".", cwd).rstrip("/").lower()
    kept = [absolute(p, cwd).lower() + "/" for p in (cwd, "~")]
    drive = re.match(r"/[a-z](?=/|$)", path) if os.name == "nt" else None
    return path.count("/") <= (2 if drive else 1) or any(k.startswith(path + "/") for k in kept)


def shell_limits(tool: str, line: str, files: list[dict], cwd: str) -> tuple[list[dict], list[str]]:
    """What the shell rules leave open on a line: the Read and Edit denies that surely apply to a file it
    names, as decisions, and the forms no allow rule approves, or that this model cannot place."""
    if tool not in SHELL_FAMILY:
        return [], []
    ps, base = tool == "PowerShell", os.path.abspath(cwd)
    denies, doubts = [], list(read_line(tool, line)[3])
    parts = [p for p in split_command(tool, line) if isinstance(p, Part)]
    allows = [(r, f["path"]) for f in files for r in f["rules"]["allow"]]
    shut = {parse_rule(r)[0] for f in files for r in f["rules"]["deny"] if parse_rule(r)[1]}

    def words_of(p: Part) -> tuple[str, list, list]:
        words, targets, it = [], [], iter(p.toks)
        for w in it:
            if not isinstance(w, Op):
                words.append(w)
            elif not re.search(r"<<|&\d$", w):
                targets.append((w, next(it, "")))
            elif "<<" in w:
                next(it, None)
        while words and unquote(words[0], ps) in ("xargs", "&") + ((".",) if ps else ()):
            words = words[1:]
            while words and words[0].startswith("-"):
                words = words[1:]
        name = re.split(r"[\\/]", unquote(words[0], ps))[-1].lower().removesuffix(".exe") if words else ""
        return PS_ALIASES.get(name, name).lower() if ps else name, words[1:], targets

    read = [(p, *words_of(p)) for p in parts]
    moved = any(name in CHANGE_FOLDER for _, name, _, _ in read)

    def place(word: str) -> str | None:
        """The file a word names, or None when that depends on the shell or on a `cd`."""
        path = plain_word(word, ps)
        return None if path is None or (moved and not re.match(r"[~/\\]|[A-Za-z]:", path)) else path

    def refused(kind: str, path: str, p: Part, sure: bool = True) -> bool:
        d = decide(kind, path, files, base)
        if d["decision"] != "deny":
            doubts.extend(f"deny {r} and the file {path}" for f in files for r in f["rules"]["deny"]
                          if unread_path_rule(r, kind))
            return False
        if sure and parse_rule(d["rule"])[1]:
            denies.append({**d, "segment": str(p)})
        else:
            doubts.append(f"deny {d['rule']} and the file {path}")
        return True

    def write_target(word: str, p: Part) -> None:
        path = place(word)
        if path is None or word.startswith("~"):
            doubts.append(f"output to {word}")
        elif not refused("Edit", path, p):
            d = decide("Edit", path, files, base)["decision"]
            if d != "allow" or never_allowed("Edit", path, base):
                doubts.append(f"output to {word}: " + ("a protected or network path" if d == "allow" else
                                                       "an ask rule" if d == "ask" else "no Edit rule allows it"))

    for p, name, words, targets in read:
        if [v for v in p.lead if v not in SAFE_VARIABLES] and not any(
                rule_matches(r, "allow", tool, p.full, src, base) for r, src in allows):
            doubts.append(f"the variable {p.lead[0]} in front of a command")
        if not ps and (name in EXEC_WRAPPERS or (name == "find" and any(FIND_ACTION.match(w) for w in words))) and \
                not any("*" not in (parse_rule(r)[1] or "*") and rule_matches(r, "allow", tool, p, src, base)
                        for r, src in allows):
            doubts.append(f"`{name}` that runs, deletes or writes, without an exact rule")
        if name in ("rm", "rmdir", "remove-item") and any(critical_path(unquote(w, ps), base) for w in words):
            doubts.append(f"`{name}` of a critical path")
        if os.name == "nt" and any(re.match(r"//[^/]+/|\\\\[^\\]+\\", unquote(w, True)) for w in words):
            doubts.append("a network path")
        if re.fullmatch(r"(?:ba|z|da|k)?sh", name) and any(isinstance(w, Op) and "<<" in w for w in p.toks):
            doubts.append(f"a here-doc that `{name}` runs")
        for o, word in targets:
            if word in ("/dev/null", "$null") or (o.endswith("&") and re.fullmatch(r"\d*-?", word)):
                continue
            if "<" not in o:
                write_target(word, p)
                continue
            path = place(word)
            if path is None:
                doubts.append(f"input from {word}")
            elif not refused("Read", path, p):
                d = decide("Read", path, files, base)["decision"]
                if d == "ask" or never_allowed("Read", path, base) or (
                        d == "default" and not in_work_folders(path, files, base)):
                    doubts.append(f"input from {word}")
        if "Read" in shut and not ps and "xargs" in p.toks and (name in FILE_COMMANDS or name in SHOWN_COMMANDS):
            doubts.append(f"the Read denies and the files `xargs {name}` reads")
        plain = [w for w in words if not w.startswith("-")]
        in_place = name == "sed" and any(re.match(r"-[a-zA-Z]*i|--in-place", w) for w in words)
        if name == "sed" and not any(re.match(r"-[a-zA-Z]*[ef]$|--(?:expression|file)", w) for w in words):
            plain = plain[1:]                # its script
        if name == "tee":
            for w in plain:
                write_target(w, p)
        elif name in SHOWN_COMMANDS and not ps:
            for kind in ["Read"] * ("Read" in shut) + ["Edit"] * in_place:
                for w in plain:
                    path = place(w)
                    if path is None and kind in shut:
                        doubts.append(f"the {kind} denies and the file {w}")
                    elif path is not None and not refused(kind, path, p) and kind == "Edit" and never_allowed(kind, path, base):
                        doubts.append(f"output to {w}: a protected or network path")
        elif name in FILE_COMMANDS:
            for path in filter(None, map(place, plain)):
                refused("Read", path, p, sure=False) or refused("Edit", path, p, sure=False)
        kept = [w for k, w in enumerate(p.toks) if not isinstance(w, Op) and (k == 0 or not isinstance(p.toks[k - 1], Op))]
        bare = unwrap([unquote(w, ps) for w in kept if not (ps and w in ("&", "."))])[0]
        ran = re.sub(r"^xargs\s+(?:-\S*\s+)*", "", p)
        for text in sorted({p.full, join_words(kept), join_words(bare), ran} - {str(p)}):
            d = decide(tool, text, files, base)
            if d["decision"] in ("deny", "ask") and decide(tool, p, files, base)["decision"] not in ("deny", d["decision"]):
                doubts.append(f"{d['decision']} {d['rule']} and the quotes, wrapper or redirect in `{p}`")
    return denies, list(dict.fromkeys(doubts))


def sample_of(spec: str, tool: str = "", source: str | None = None) -> str:
    """One input the rule text matches. A `/path` rule is spelled out from its settings file's folder."""
    s = spec[:-2] if spec.endswith(":*") or spec.endswith(" *") else spec
    if tool in PATH_TOOLS and s.startswith("/") and not s.startswith("//"):
        s = posix(rule_root(source, os.getcwd())) + s
    return s.replace("*", "x")


# ---------------------------------------------------------------- redaction

def redact(path: str) -> str:
    p = os.path.abspath(path)
    if HOME and p.lower().startswith(HOME.lower()):
        p = "~" + p[len(HOME):]
    return redact_text(p.replace("\\", "/"))


def _home_res() -> list[re.Pattern]:
    """One pattern per home form: either slash, any drive-letter case, and the Git Bash /c/ form."""
    out = []
    for h in wfs.HOMES:
        parts = [re.escape(s) for s in h.split("/") if s]
        if not parts:
            continue
        body = r"[\\/]+".join(parts)
        m = re.match(r"^([a-z]):$", parts[0])
        if m:
            tail = r"[\\/]+".join(parts[1:])
            body = rf"(?:{m.group(1)}:|/{m.group(1)})" + (r"[\\/]+" + tail if tail else "")
        elif h.startswith("/"):
            body = "/" + body
        out.append(re.compile(body + r"(?![A-Za-z0-9_.\-])", re.I))
    return out


HOME_RES = _home_res()
TOKEN = re.compile(r"[^\s/\\:()'\"=,|;]+")
# One folder-name word of a path: lower case and digits, a capitalised or CamelCase word (trailing
# capitals or digits allowed), or a short capitals-and-digits id. A random key piece is none of these.
PATH_WORD = re.compile(r"(?:[a-z0-9]+|[A-Z]?[a-z]+(?:[A-Z][a-z]+)*[A-Z0-9]*|[A-Z0-9]{1,8})")
SUB_WORD = re.compile(r"[_\-]")


def _path_span(span: str) -> bool:
    """True when a secret-shaped span holding '/' reads as a path: no '+', and every '/' part is
    folder words joined by '_' or '-'. Such a span keeps the narrower per-part test."""
    if "/" not in span or "+" in span:
        return False
    return all(PATH_WORD.fullmatch(w) for part in span.split("/") for w in SUB_WORD.split(part) if w)


WORD = re.compile(r"\S+")
QUOTES = "'\"`"
# The general key test (YA4): a run over the base64 and URL-safe alphabets, %XX escapes included.
KEY_RUN = re.compile(r"(?:[A-Za-z0-9+/=_\-]|%[0-9A-Fa-f]{2})+")
KEY_MIN = 20
PLAIN_PART = re.compile(r"[A-Za-z0-9_\-]*")
# 'name=' in front of a value (--key=, ZQ_K=): one-case name, so only the value is replaced.
NAME_EQ = re.compile(r"-{0,2}(?:[a-z][a-z0-9_\-]{0,31}|[A-Z][A-Z0-9_\-]{0,31})=+")
# The warden_fs 40-character shape, found linearly: its lookaheads rescan a long run from every
# start. A maximal run of these characters, 40 or more, holding a digit and a letter, is a match.
RUN40 = re.compile(r"[A-Za-z0-9+/_\-]{40,}")
UPPER, LOWER, DIGIT, ALPHA = (re.compile(c) for c in ("[A-Z]", "[a-z]", "[0-9]", "[A-Za-z]"))
# The work cap: a longer word is replaced whole as '<long>'; a longer narrow token is replaced
# whole without the warden_fs shapes (they can rescan it from every start).
LONG_WORD = 4000
LONG_TOKEN = 128
CUT_RUN = re.compile(rb"\x00+|\x01+|\x02+")
_USER_RES: dict = {}


def _mixed(w: str) -> bool:
    return bool(DIGIT.search(w)) and bool(ALPHA.search(w))


def _plain(run: str) -> bool:
    """True when every '/' part of a run is a plain path part: letters, digits, '_' and '-' only,
    each '_'/'-' word a folder word (PATH_WORD) and none a 20-character digit-and-letter mix."""
    for part in run.split("/"):
        if not PLAIN_PART.fullmatch(part):
            return False
        for w in SUB_WORD.split(part):
            if w and ((len(w) >= KEY_MIN and _mixed(w)) or not PATH_WORD.fullmatch(w)):
                return False
    return True


def _keyish(run: str) -> bool:
    """The general rule: 20 or more characters that mix two of upper case, lower case and digits,
    and do not read as a plain path."""
    if len(run) < KEY_MIN:
        return False
    kinds = bool(UPPER.search(run)) + bool(LOWER.search(run)) + bool(DIGIT.search(run))
    return kinds >= 2 and not _plain(run)


def _user_re():
    """One compiled pattern for every user-name form, built once per name set."""
    names = tuple(sorted(wfs.USERS, key=len, reverse=True))
    if names not in _USER_RES:
        _USER_RES[names] = re.compile(
            r"(?<![A-Za-z0-9])(?:" + "|".join(re.escape(u) for u in names) + r")(?![A-Za-z0-9])", re.I
        ) if names else None
    return _USER_RES[names]


def _word_cuts(x: str, mark) -> None:
    """Every cut one word needs, marked through mark(a, b) as spans of x. Linear in len(x)."""
    pieces = [(m.start(), m.end()) for m in TOKEN.finditer(x)]
    starts = [p[0] for p in pieces]

    def piece_at(i):
        k = bisect.bisect_right(starts, i) - 1
        return pieces[k] if k >= 0 and pieces[k][0] <= i < pieces[k][1] else None

    for a, b in pieces:
        if b - a > LONG_TOKEN or wfs.looks_secret(x[a:b]):
            mark(a, b)
    for m in RUN40.finditer(x):
        run = m.group()
        if not _mixed(run) or _path_span(run):
            continue
        a, b = m.start(), m.end()
        # Widened to the narrow token edges, as the old character-by-character walk did.
        left, right = piece_at(a - 1) if a else None, piece_at(b)
        mark(left[0] if left else a, right[1] if right else b)
    for m in KEY_RUN.finditer(x):
        run = m.group()
        if not _keyish(run):
            continue
        a = m.start()
        n = NAME_EQ.match(run)
        if n and not _keyish(run[:n.end()]) and _keyish(run[n.end():]):
            a += n.end()
        mark(a, m.end())


def redact_text(s: str) -> str:
    """Home folder -> '~', the user name as a word -> '<user>', a secret-shaped token -> '<redacted>'.

    Every whitespace-delimited word is tested whole, and again with its quote marks taken out (a
    quoted span, or a key split across quotes), before any narrower split. In each, a run of 20 or
    more characters from the base64 and URL-safe alphabets (A-Z a-z 0-9 + / = _ - and %XX escapes)
    that mixes two of upper case, lower case and digits is replaced whole, unless every '/' part is
    a plain path part (see _plain); after a one-case 'name=' only the value goes. The warden_fs
    secret shapes still run on each narrow token, and a 40-character secret-shaped span that does
    not read as a path (see _path_span) is widened to the narrow token edges around it.

    The work is linear in the input: every pattern is compiled once and none rescans a long run,
    a word over 4,000 characters is replaced whole as '<long>', and a narrow token over 128 is
    replaced whole without the warden_fs shapes.
    """
    s = str(s)
    for r in HOME_RES:
        s = r.sub("~", s)
    user_re = _user_re()
    if user_re:
        s = user_re.sub("<user>", s)
    cut = bytearray(len(s))  # 0 kept, 1 '<redacted>', 2 '<long>'
    for wm in WORD.finditer(s):
        w, o = wm.group(), wm.start()
        if len(w) > LONG_WORD:
            cut[o:o + len(w)] = b"\x02" * len(w)
            continue

        def mark(a, b, o=o):
            cut[o + a:o + b] = b"\x01" * (b - a)

        _word_cuts(w, mark)
        keep = [i for i, c in enumerate(w) if c not in QUOTES]
        if len(keep) < len(w):

            def mark_d(a, b, o=o, keep=keep):
                if b > a:
                    lo, hi = o + keep[a], o + keep[b - 1] + 1
                    cut[lo:hi] = b"\x01" * (hi - lo)

            _word_cuts("".join(w[i] for i in keep), mark_d)
    out = []
    for m in CUT_RUN.finditer(cut):
        v = cut[m.start()]
        out.append(s[m.start():m.end()] if v == 0 else ("<long>" if v == 2 else "<redacted>"))
    return "".join(out)


def scrub(obj):
    """Every printed string, keys included, through redact_text."""
    if isinstance(obj, str):
        return redact_text(obj)
    if isinstance(obj, dict):
        return {scrub(k) if isinstance(k, str) else k: scrub(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [scrub(v) for v in obj]
    return obj
