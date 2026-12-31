#!/usr/bin/env python3
"""preflight.py - what a credential command prints when it fails (stdlib only).

  check --command "<cmd>"   static check of a command line against the shapes in
                            references/dangerous-shapes.md. JSON out; the command
                            itself is never echoed. Exit 0 NO-KNOWN-SHAPE (no listed
                            shape matched; not a promise), 1 findings.
  run -- <program> [args]   run a command with stdout and stderr captured, then print
                            them with every secret-named environment value, its
                            base64 forms, token shapes, credential header values and
                            URL passwords replaced by <masked:class:fingerprint>.
                            Exit: the program's own code; 3 if it could not start;
                            4 crash (message withheld).

`run` does not use a shell: pass the program and its arguments as separate words.
Add --mask-env NAME for a variable whose name does not look secret.

Example: python preflight.py check --command "gh auth status --show-token"
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys

import kw_common

SECRET_NAMES = (r"\.env(\.[\w.-]+)?|\.git-credentials|hosts\.ya?ml|credentials\.json|\.netrc|_netrc|\.npmrc|\.pypirc|id_rsa|id_ed25519|[\w.-]+\.pem|[\w.-]+\.pfx|[\w.-]+\.key"
               r"|\.mcp\.json|\.claude\.json|\.claude[\\/]settings(\.local)?\.json|\.docker[\\/]config\.json|\.aws[\\/]credentials"
               # the settings and sign-in files of other AI tools
               r"|\.(codex|gemini|grok|antigravity)([\\/][^\s'\"|;&\\/]+)*\.(json|toml)|oauth_creds\.json|\.credentials\.json")
# After a gap one character of a `name.pem` is enough, and a long word is then read once.
SECRET_FILE = "(" + SECRET_NAMES.replace(r"[\w.-]+\.", r"[\w.-]\.") + "|credentials)"


class Near:
    """`first`, then each of `rest` in order, with no `stop` character between two of them. One pattern
    with a gap for each word tries every pair of places; this reads a long command once."""

    def __init__(self, stop: str, first: str, *rest: str):
        self.stop = re.compile(stop)
        self.first, *self.rest = [re.compile(word, re.I) for word in (first, *rest)]

    def starts(self, command: str) -> set[int]:
        """Each place where `first` stands with the rest behind it."""
        seen: dict = {}

        def next_of(key, rx, at):
            if key not in seen or (seen[key] and seen[key].start() < at):
                seen[key] = rx.search(command, at)
            return seen[key]

        found = set()
        for m in self.first.finditer(command):
            at = m.end()
            for i, rx in enumerate(self.rest):
                word, stop = next_of((i, "word"), rx, at), next_of((i, "stop"), self.stop, at)
                if not word or (stop and stop.start() < word.start()):
                    break
                at = word.end()
            else:
                found.add(m.start())
        return found

    def search(self, command: str) -> bool:
        return bool(self.starts(command))


PART, LINE = r"[|;&]", r"\n"  # where a gap ends: at the end of a simple command, or of a line
CURL = r"\bcurl(\.exe)?\b"
CURL_TRACES = Near(LINE, CURL, r"\s-v\b|--verbose|--trace|\s-(?=\w*v)\w+\s")
CURL_AUTH = Near(LINE, CURL, r"authorization|-u\s|--user\b|x-api-key|private-token|token\s")
OP_INJECT = re.compile(r"\bop\s+inject\b", re.I)
OP_INJECT_TO_FILE = Near(LINE, OP_INJECT.pattern, r"\s-o\s")
AWS_ECR = Near(PART, r"\baws\b", r"\becr\b", r"\bget-login-password\b")
AWS_LOGIN = Near(PART, r"\baws\b", r"\bget-login-password\b")
AWS_DEBUG = Near(PART, r"\baws\b", r"--debug")
LOGIN_PIPE = re.compile(r"\|\s*(sudo\s+)?(docker|podman)\s+login\b[^|;&]*--password-stdin", re.I)

# The rule, its patterns (None: a function in `check` decides), why, and the safe form.
RULES = [
    ("git-credential-fill",
     re.compile(r"\bgit\s+credential(-manager)?\s+(fill|get)\b|\bgit-credential-\w+\s+get\b", re.I),
     "prints the stored password or token on success",
     "Test access without reading the credential: git ls-remote <url> > NUL; echo exit $?"),
    ("gh-auth-token", re.compile(r"\bgh\s+auth\s+token\b", re.I),
     "prints the token on success",
     "gh auth status (no --show-token), or python scripts/scope_check.py"),
    ("gh-show-token", Near(LINE, r"\bgh\s+auth\s+status\b", r"--show-token|\s-t\b"),
     "prints the token in full",
     "gh auth status, without --show-token"),
    ("curl-verbose-auth", None,
     "verbose and trace modes print request headers, the credential header included, on success and on failure",
     "curl -sS -o NUL -w \"%{http_code}\\n\" -H @<header-file> <url> (header file outside the repo), "
     "or wrap it: python scripts/preflight.py run -- curl ..."),
    ("http-client-debug", (re.compile(r"GH_DEBUG=api|GIT_CURL_VERBOSE=1|GIT_TRACE_CURL|\bhttp\s+-v\b", re.I),
                           Near(LINE, "HTTPIE", "--verbose"), Near(LINE, "Invoke-WebRequest", "-Verbose")),
     "debug tracing prints request headers, the credential included",
     "drop the debug switch; print only the status code"),
    ("echo-secret-var",
     (Near(PART, r"\b(echo|printf|print|Write-(Output|Host)|printenv)\b",
           r"(\$\{?|\$env:|%)[A-Za-z_]*(TOKEN|SECRET|KEY|PASS|PWD|CREDENTIAL|AUTH)"),
      re.compile(r"\bprintenv\s+[A-Za-z_]*(TOKEN|SECRET|KEY|PASS|PWD|CREDENTIAL|AUTH)"
                 r"|(^|[;&|]\s*)\$\{?env:(?=[A-Za-z_]*(TOKEN|SECRET|KEY|PASS|CREDENTIAL|AUTH))[A-Za-z_]+\}?\s*($|[;|])", re.I)),
     "prints the value",
     "print whether it is set, never the value: python -c \"import os;print(bool(os.environ.get('NAME')))\""),
    ("env-dump",
     re.compile(r"(^|[;&|]\s*)(printenv|env|set|export\s+-p|Get-ChildItem\s+env:|gci\s+env:|dir\s+env:|ls\s+env:)\s*($|[;&|])", re.I),
     "dumps every variable, secrets included",
     "list names only: python -c \"import os;print(sorted(os.environ))\""),
    ("read-secret-file",
     Near(PART, r"\b(cat|type|more|less|head|tail|Get-Content|gc|bat|nl|strings|xxd)\b", SECRET_FILE + r"(\s|$|['\"])"),
     "prints the file, values included",
     "python scripts/cred_inventory.py --root <folder> --stores files (fingerprints only)"),
    ("cloud-token-print",
     (re.compile(r"\baz\s+account\s+get-access-token\b|\baws\s+configure\s+export-credentials\b"
                 r"|\baz\s+keyvault\s+secret\s+show\b|\bheroku\s+config(:get)?(?![\w:-])", re.I),
      Near(PART, r"\bgcloud\b", r"\bprint-(access|identity)-token\b"),
      Near(PART, r"\baws\b", r"\bsecretsmanager\b", r"\bget-secret-value\b"),
      Near(PART, r"\bkubectl\b", r"\bget\s+secrets?\b",
           r"(\s-o[=\s]*|--output[=\s]\s*)['\"]?(yaml|json|go-template|custom-columns)")),
     "prints a live token or the stored secret on success",
     "test access without the token: gcloud auth list, az account show, aws sts get-caller-identity, "
     "aws secretsmanager describe-secret, kubectl get secret <name> -o name"),
    ("vault-read-prints",
     (re.compile(r"\bop\s+read\b|\bbw\s+(get\b|list\s+items\b)|\bbws\s+secret\s+get\b|\bvault\s+kv\s+get\b", re.I),
      Near(LINE, r"\bop\s+item\s+get\b", "--reveal"), Near(LINE, r"\bop\s+run\b", "--no-masking")),
     "prints the stored value from the vault",
     "inject without printing: op run --env-file .env.tpl -- <cmd> (bws run -- <cmd> for Secrets Manager)"),
    ("ps-convertfrom-secure",
     (Near(LINE, "ConvertFrom-SecureString", "-AsPlainText"),
      re.compile(r"GetNetworkCredential\(\)\.Password|Get-StoredCredential", re.I)),
     "turns a protected value into plain text in the output",
     "keep it a SecureString; pass the credential object, never its .Password"),
]
SCRIPT_RUN = re.compile(r"\b(python3?|py|node|deno|ruby|pwsh|powershell|bash|sh|npx|uv\s+run)\b", re.I)
SECRET_REF = re.compile(r"(\$\{?|\$env:|%)([A-Za-z_][A-Za-z0-9_]*)", re.I)

# An environment read inside a script. The key is group "key"; an empty key means
# the whole environment, or a name the check cannot see.
ENV_READ = re.compile(
    r"\bos\.environ(?:\.get\s*\(|\[)\s*(?:['\"](?P<k1>\w+)['\"])?|\bos\.getenv\s*\(\s*(?:['\"](?P<k2>\w+)['\"])?"
    r"|\bprocess\.env(?:\.(?P<k3>\w+)|\[\s*['\"](?P<k4>\w+)['\"])"
    r"|\bGetEnvironmentVariables?\s*\(\s*(?:['\"](?P<k5>\w+)['\"])?"
    r"|\bos\.environ\b(?!\.(?:keys|setdefault|update|pop)\b)|\bprocess\.env\b", re.I)
# Forms that print whether a name is set, or a length.
ENV_SAFE_BEFORE = re.compile(
    r"(\b(bool|len|Boolean|IsNullOrEmpty)\s*\(\s*(\[[\w.]*Environment\]::)?|!!|\[bool\]\s*(\[[\w.]*Environment\]::)?)$", re.I)
ENV_SET_AFTER = re.compile(r"['\"\w]*\]?\s*=(?!=)")
ENV_LOOK_BACK = 80  # a safe form further back than this counts as none
# Forms that are safe for the whole environment only: its names, and an
# environment handed to a child process or kept under the name `env`.
ENV_NAMES_BEFORE = re.compile(r"\b(sorted|list|Object\.keys)\s*\(\s*$", re.I)
ENV_IN_BEFORE = re.compile(r"\bin\s+$")
ENV_HANDED_ON = re.compile(r"\benv\s*[=:]\s*$")
ENV_KEPT = re.compile(r"(^|[;\n\"'{]|\b(const|let|var)\s)\s*env\s*=\s*$")
LAUNCHERS = {"run", "Popen", "call", "check_call", "check_output", "spawn", "spawnSync", "exec", "execSync", "execFile",
             "execFileSync", "fork", "execve", "execvpe", "create_subprocess_exec", "create_subprocess_shell", "execa",
             "Worker"}
OS_NAMES = re.compile(r"\bfrom\s+os\s+import\s+\(?([\w \t,*]+)")
OS_ALIAS = re.compile(r"(?<![\w.])os\s+as\s+(\w+)")
FIND_BUDGET = 500_000  # characters of `find -exec` commands to spell out; a command over it counts as a read
# A code search. Its words run nothing, unless the line can hand them to an interpreter.
CODE_SEARCH = re.compile(r"\s*(([\w.:/\\-]*[\\/])?(e|f)?grep(\.exe)?|([\w.:/\\-]*[\\/])?rg(\.exe)?"
                         r"|git(\.exe)?(\s+-C\s+\S+|\s+--no-pager)*\s+grep)\s(?!\s*=)")
SEARCH_CAN_RUN = re.compile(
    r"<<|[@\\]['\"]|`|\$\(|(^|\s)(#|-\w*(?-i:O)|--open|--pre)|(?<!-t )(?<!--type )(?<![\w.-])"
    r"(python[\d.]*w?|pypy3?|ipython|py|uv|node|deno|bun|tsx|npx|ruby|perl|pwsh|powershell|bash|zsh|sh|cmd|ssh|eval|iex|xargs)"
    r"(\.exe)?(?=[\s'\";|&)]|$)", re.I)
SEGMENT = re.compile(r"(?:'[^']*'|\"[^\"]*\"|[^'\"|;&\n()])+")

# Verbs that print the lines of a file. A search verb takes its pattern first, so
# only what follows the pattern is a file.
READ_VERBS = {"cat", "type", "more", "less", "head", "tail", "get-content", "gc", "bat", "nl", "strings", "xxd", "cut",
              "sort", "tac", "base64", "od", "uniq"}
SEARCH_VERBS = {"grep", "egrep", "fgrep", "rg", "sed", "awk", "gawk", "jq", "findstr", "select-string", "sls"}
GREPS = {"grep", "egrep", "fgrep"}
# Options that take the next word as their value.
VALUE_OPTS = {"grep": "ABCDdefm", "rg": "ABCEMTefgjmrt", "sed": "efl", "awk": "Fvf", "jq": "f", "cut": "bcdf",
              "sort": "kotST", "od": "AjNtw", "base64": "w", "uniq": "fsw"}
LONG_VALUE_OPTS = {"--after-context", "--before-context", "--context", "--max-count", "--glob", "--iglob", "--type",
                   "--type-not", "--regexp", "--file", "--expression", "--from-file", "--indent", "--replace",
                   "--field-separator", "--delimiter", "--fields", "--output", "--key"}
PRINTS_NO_VALUE = {"--quiet", "--silent", "--count", "--files-with-matches", "--files-without-match", "--files",
                   "--in-place", "-quiet"}
JQ_NAMES_ONLY = re.compile(r"(^|\|)\s*(keys|keys_unsorted|length|type)\s*$")
# The bare word `credentials` is left out: as a search word it names no file.
FILE_OPERAND = re.compile(r"(^|[\\/=:@])(\.env[.*?][\w.*?-]*|" + SECRET_NAMES + r")$", re.I)
ENV_SAMPLE = re.compile(r"\.env\.(example|sample|template|dist|tpl)$", re.I)
PRINTENV = re.compile(r"\bprintenv((?:\s+['\"]?[\w-]+['\"]?)+)", re.I)
GIT_NO_LINES = {"--stat", "--shortstat", "--numstat", "--summary", "--name-only", "--name-status", "--no-patch", "-s",
                "--quiet"}
FIND_NAMES = {"-name", "-iname", "-path", "-ipath", "-wholename"}


PLAIN_RUN = re.compile(r"[^'\" \t|;&\n()`<>]+")


def _segments(command: str) -> list[list[tuple[str, bool]]]:
    """Split a command line into simple commands of (word, was quoted)."""
    segments, words, word, quoted, at = [], [], [], False, 0

    def end_word():
        nonlocal word, quoted
        if word or quoted:
            words.append(("".join(word), quoted))
        word, quoted = [], False

    while at < len(command):
        ch = command[at]
        if ch in "'\"":
            end = command.find(ch, at + 1)
            end = len(command) if end < 0 else end
            word.append(command[at + 1:end])
            quoted, at = True, end + 1
            continue
        if ch in " \t":
            end_word()
        elif ch in "|;&\n()`":
            end_word()
            segments.append(words)
            words = []
        elif ch in "<>":
            end_word()
            words.append((ch, False))
        else:
            run = PLAIN_RUN.match(command, at)
            word.append(run.group(0))
            at = run.end()
            continue
        at += 1
    end_word()
    segments.append(words)
    return [s for s in segments if s]


def _file_operands(verb: str, args: list[tuple[str, bool]]) -> list[str]:
    """The files a read or search verb prints from; [] when it prints no line."""
    family = "grep" if verb in GREPS else "awk" if verb == "gawk" else verb
    shell_ps = verb in ("select-string", "sls")
    short = VALUE_OPTS.get(family, "")
    files, pattern_seen, i = [], verb in READ_VERBS, 0
    options_done = False
    while i < len(args):
        word, quoted = args[i]
        i += 1
        following = args[i][0] if i < len(args) else ""
        low = word.lower()
        if word == ">" and not quoted:
            i += 1
        elif word == "<" and not quoted:
            files.append(following)
            i += 1
        elif word == "--":
            options_done = True
        elif options_done or not word.startswith("-") or word == "-":
            if verb == "findstr" and re.match(r"/[a-z]", low):
                pattern_seen = pattern_seen or low.startswith(("/c:", "/g:"))
            elif pattern_seen:
                files.append(word)
            else:
                pattern_seen = True
                if verb == "jq" and JQ_NAMES_ONLY.search(word):
                    return []
        elif low.split("=")[0] in PRINTS_NO_VALUE and verb not in READ_VERBS:
            return []
        elif shell_ps:
            if low.startswith("-patt"):
                pattern_seen = True
                i += 1
            elif low.startswith(("-pa", "-lit")):
                files.append(following)
                i += 1
            elif low.startswith(("-con", "-enc", "-inc", "-exc")):
                i += 1
        elif word.startswith("--"):
            name, eq, value = word.partition("=")
            if name in ("--regexp", "--file", "--expression", "--from-file"):
                pattern_seen = True
            if name in ("--arg", "--argjson", "--slurpfile", "--rawfile"):
                i += 2
            elif name in LONG_VALUE_OPTS and not eq:
                value = following
                i += 1
            if name in ("--glob", "--iglob", "--include"):
                files.append(value)
        elif family in VALUE_OPTS:
            for at, letter in enumerate(word[1:], 1):
                if (letter in "qcl" and family in ("grep", "rg")) or (letter == "L" and family == "grep") \
                        or (letter == "i" and family == "sed"):
                    return []
                if letter in short:
                    value = word[at + 1:]
                    if not value:
                        value = following
                        i += 1
                    if letter in "ef" and family != "cut":
                        pattern_seen = True
                    if letter == "g" and family == "rg":
                        files.append(value)
                    break
    return files


def _git_operands(args: list[tuple[str, bool]]) -> list[str]:
    """What `git diff`, `git show` or `git log -p` prints lines of; [] for the rest."""
    words, at = [w for w, _ in args], 0
    while at < len(words) and words[at].startswith("-"):
        at += 2 if words[at] in ("-C", "-c") else 1
    words = words[at:]
    if not words or words[0] not in ("diff", "show", "log"):
        return []
    options = [w for w in words if w.startswith("-")]
    asked = any(w in ("-p", "-u") or w.startswith(("--patch", "-U", "--unified", "-L")) for w in options)
    if not asked and (words[0] == "log" or any(w.split("=")[0] in GIT_NO_LINES for w in options)):
        return []
    return [w for before, w in zip(words, words[1:]) if before != ">" and (w[:2] == "-L" or w[:1] != "-")]


def _found_by_find(words: list[tuple[str, bool]], left: list[int]):
    """The command after each `find ... -exec`, once per name that find looks for; None when `left`,
    the characters that may still be spelled out, is used up."""
    at = next((i for i, (w, quoted) in enumerate(words) if not quoted and _verb(w) == "find"), None)
    runs = [i for i, (w, _) in enumerate(words) if w in ("-exec", "-execdir", "-ok", "-okdir")]
    if at is None or not runs:
        return
    names = []
    for before, (word, _) in zip(words[at:], words[at + 1:]):
        if before[0].lower() in FIND_NAMES:
            names += [word, word.lstrip("*"), re.sub(r"[*?]", "x", word)]
    names = list(dict.fromkeys(names))
    for i in runs:
        size = sum(len(w) + 8 for w, _ in words[i + 1:])
        holes = sum(w.count("{}") for w, _ in words[i + 1:])
        for name in names if holes else names[:1]:
            left[0] -= size + holes * len(name)
            if left[0] < 0:
                yield None
                return
            yield [(w.replace("{}", name), quoted) for w, quoted in words[i + 1:]]


def _words_read_secret(words: list[tuple[str, bool]], depth: int, left: list[int]) -> bool:
    if len(words) == 1 and not words[0][1]:
        return False
    files, verbs = [], ["" if quoted else _verb(w) for w, quoted in words]
    at = next((i for i, verb in enumerate(verbs) if verb in READ_VERBS or verb in SEARCH_VERBS), None)
    if at is not None:
        files += _file_operands(verbs[at], words[at + 1:])
    if "git" in verbs:
        files += _git_operands(words[verbs.index("git") + 1:])
    if any(FILE_OPERAND.search(f) and not ENV_SAMPLE.search(f) for f in files):
        return True
    return depth < 3 and (any(quoted and " " in w and reads_secret_file(w, depth + 1, left) for w, quoted in words)
                          or any(run is None or _words_read_secret(run, depth + 1, left)
                                 for run in _found_by_find(words, left)))


def reads_secret_file(command: str, depth: int = 0, left: list[int] | None = None) -> bool:
    """True when a command that prints lines is given a file that holds credentials."""
    left = [FIND_BUDGET] if left is None else left
    return any(_words_read_secret(words, depth, left) for words in _segments(command))


def prints_env_name(command: str) -> bool:
    return any(kw_common.secret_named(name) for m in PRINTENV.finditer(command) for name in re.findall(r"\w+", m.group(1)))


def traces_auth(command: str) -> bool:
    """True when one curl has both a verbose or trace option and a credential."""
    return bool(CURL_TRACES.starts(command) & CURL_AUTH.starts(command))


def prints_ecr_password(command: str) -> bool:
    """A password piped straight into a login prints nothing, unless --debug traces it."""
    return bool(AWS_LOGIN.starts(command) & AWS_DEBUG.starts(command)) or any(
        AWS_ECR.search(part.group(0)) and not LOGIN_PIPE.match(command, part.end())
        for part in re.finditer(r"[^|;&]+", command))


def injects_to_screen(command: str) -> bool:
    return bool({m.start() for m in OP_INJECT.finditer(command)} - OP_INJECT_TO_FILE.starts(command))


def _verb(word: str) -> str:
    return word.replace("\\", "/").rsplit("/", 1)[-1].lower().removesuffix(".exe")


def _without_code_search(command: str) -> str:
    """The command with each grep, rg or git grep blanked; unchanged when in doubt."""
    if SEARCH_CAN_RUN.search(command) or re.search(r"['\"]", re.sub(r"'[^']*'|\"[^\"]*\"", "", command)):
        return command
    return SEGMENT.sub(lambda m: " " * len(m.group(0)) if CODE_SEARCH.match(m.group(0)) else m.group(0), command)


def _with_full_os_names(command: str) -> str:
    """Spell out names bound by `from os import environ as e` and `import os as o`."""
    bound: dict = {}

    def spell_out(text: str) -> str:
        return re.sub(r"(?<![\w.])\w+", lambda n: "os." + bound[n.group(0)] if n.group(0) in bound else n.group(0),
                      text) if bound else text

    out, end = [], 0
    for m in OS_NAMES.finditer(command):
        out.append(spell_out(command[end:m.end()]))
        end, new = m.end(), {}
        for part in m.group(1).split(","):
            words = part.split()
            if words and words[0] in ("environ", "getenv"):
                new[words[2] if len(words) > 2 and words[1] == "as" else words[0]] = words[0]
            elif words and words[0] == "*":
                new.update(environ="environ", getenv="getenv")
        bound = {**new, **bound} if new else bound
    command = "".join(out) + spell_out(command[end:])
    aliases = set(OS_ALIAS.findall(command))
    return re.sub(r"(?<![\w.])(\w+)\.(?=environ\b|getenv\b)",
                  lambda n: "os." if n.group(1) in aliases else n.group(0), command)


class _OpenCalls:
    """The name of the innermost call that is still open at a place; asked from left to right."""

    def __init__(self, text: str):
        self.text, self.brackets, self.open = text, re.finditer(r"[()\[\]{}]", text), [""]
        self.next = next(self.brackets, None)

    def name(self, end: int) -> str:
        while self.next and self.next.start() < end:
            at, bracket = self.next.start(), self.next.group(0)
            if bracket == "(":
                last = at
                while last and self.text[last - 1].isspace():
                    last -= 1
                first = last
                while first and re.match(r"\w", self.text[first - 1]):
                    first -= 1
                self.open.append(self.text[first:last])
            elif bracket in "[{":
                self.open.append(self.open[-1])
            elif len(self.open) > 1:
                self.open.pop()
            self.next = next(self.brackets, None)
        return self.open[-1]


def reads_env_value(command: str) -> bool:
    """True when a script reads a secret-named variable, or the whole environment."""
    command = _with_full_os_names(_without_code_search(command))
    calls = _OpenCalls(command)
    for m in ENV_READ.finditer(command):
        key = next((k for k in m.groupdict().values() if k), "")
        if key and not kw_common.secret_named(key):
            continue

        def before(rx):
            return rx.search(command, max(0, m.start() - ENV_LOOK_BACK), m.start())

        def after(rx):
            return re.compile(rx).match(command, m.end())

        if before(ENV_SAFE_BEFORE) or ENV_SET_AFTER.match(command, m.end()):
            continue
        if m.group(0).lower() in ("os.environ", "process.env"):
            if before(ENV_NAMES_BEFORE) and after(r"\s*[),]"):
                continue
            if before(ENV_IN_BEFORE) and not after(r"\s*[.\[]"):
                continue
            if before(ENV_KEPT) or (before(ENV_HANDED_ON) and calls.name(m.start()) in LAUNCHERS):
                continue
        return True
    return False


def literal_values(command: str) -> list[str]:
    """Credentials typed into the command: a token shape, an opaque header value,
    or an opaque value assigned to a secret-named variable."""
    values = [m.group(0) for m in kw_common.SHAPE_RE.finditer(command)]
    opaque = [m.group(4) for m in kw_common.HEADER_RE.finditer(command)]
    opaque += [m.group(2) for m in ASSIGNMENT.finditer(command) if kw_common.secret_named(m.group(1))]
    for v in opaque:
        if OPAQUE.match(v) and re.search(r"\d", v) and not kw_common.is_reference(v) \
                and not any(v in seen or seen in v for seen in values):
            values.append(v)
    return values


ASSIGNMENT = re.compile(r"\b([A-Za-z_]\w*)\s*=\s*['\"]?([^\s'\";&|]+)")
OPAQUE = re.compile(r"[A-Za-z0-9+_][A-Za-z0-9._~+/=-]{15,}$")

def check(command: str, salt: str) -> dict:
    findings = []
    by_words = {"read-secret-file": reads_secret_file, "echo-secret-var": prints_env_name, "curl-verbose-auth": traces_auth,
                "cloud-token-print": prints_ecr_password, "vault-read-prints": injects_to_screen}
    for rule, shapes, why, rewrite in RULES:
        shapes = shapes if isinstance(shapes, tuple) else (shapes,) if shapes else ()
        if any(shape.search(command) for shape in shapes) or (rule in by_words and by_words[rule](command)):
            findings.append({"rule": rule, "why": why, "safe_rewrite": rewrite})
    if reads_env_value(command):
        findings.append({
            "rule": "env-read-in-script",
            "why": "reads a secret-named variable, or the whole environment, in a script that can print it",
            "safe_rewrite": "print whether it is set: python -c \"import os;print(bool(os.environ.get('NAME')))\"; for a "
                            "script that uses the value: python scripts/preflight.py run -- <program> <args>"})
    refs = [m.group(2) for m in SECRET_REF.finditer(command) if kw_common.secret_named(m.group(2))]
    if refs and SCRIPT_RUN.search(command) and not any(f["rule"] in ("curl-verbose-auth",) for f in findings):
        findings.append({
            "rule": "unknown-failure-path",
            "why": "a script that takes a credential can print it on failure (an HTTP error body, a "
                   "traceback that reprs the request, a debug log); its failure output is unknown",
            "safe_rewrite": "python scripts/preflight.py run -- <the same command, as separate words>"})
    literals = []
    for v in literal_values(command):
        literals.append({"prefix_class": kw_common.prefix_class(v), "length": len(v),
                         "fingerprint": kw_common.fingerprint(v, salt)})
    if literals:
        findings.append({
            "rule": "literal-secret",
            "why": "a credential typed into a command line is already in the transcript and the shell history",
            "safe_rewrite": "treat it as leaked: shieldwarden leak (rotate first); reference it from a store next time"})
    return {"tool": "preflight", "version": kw_common.VERSION,
            "verdict": "NO-KNOWN-SHAPE" if not findings else "REWRITE",
            "findings": findings, "literal_secrets": literals,
            "note": "the command line is not echoed; NO-KNOWN-SHAPE means no listed shape matched, not that it is safe"}


def known_values(extra_names: list[str]) -> list[str]:
    vals = []
    for k, v in os.environ.items():
        if v and (kw_common.secret_named(k) or k in extra_names) and k != "SHIELD_SALT":
            vals.append(v)
            vals.append(kw_common.strip_scheme(v))
    return vals


def run(cmd: list[str], extra_names: list[str], salt: str) -> int:
    if not cmd:
        sys.stderr.write("nothing to run\n")
        return kw_common.NOT_RUN
    try:
        proc = subprocess.run(cmd, capture_output=True, timeout=600)
    except FileNotFoundError:
        sys.stderr.write("NOT-RUN: program not found (first word of the command)\n")
        return kw_common.NOT_RUN
    except (OSError, subprocess.SubprocessError) as e:
        sys.stderr.write(f"NOT-RUN: could not start ({type(e).__name__})\n")
        return kw_common.NOT_RUN
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):  # a legacy console code page must not stop the masked output
            stream.reconfigure(errors="backslashreplace")
    known = known_values(extra_names)
    total = 0
    for data, stream in ((proc.stdout, sys.stdout), (proc.stderr, sys.stderr)):
        text = data.decode("utf-8", errors="replace")
        masked, n = kw_common.mask_text(text, known, salt)
        total += n
        stream.write(masked)
        stream.flush()
    sys.stderr.write(f"\n[preflight] exit {proc.returncode}; masked {total} occurrence(s)\n")
    return proc.returncode


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog="example: python preflight.py check --command \"gh auth status --show-token\"")
    sub = ap.add_subparsers(dest="mode", required=True)
    c = sub.add_parser("check")
    c.add_argument("--command", help="the command line; read from stdin when absent")
    r = sub.add_parser("run")
    r.add_argument("--mask-env", action="append", default=[])
    r.add_argument("cmd", nargs=argparse.REMAINDER)
    for p in (c, r):
        p.add_argument("--salt-env", default="SHIELD_SALT")
    args = ap.parse_args(argv)
    salt, _ = kw_common.get_salt(args.salt_env)
    if args.mode == "check":
        command = args.command if args.command is not None else sys.stdin.read()
        doc = check(command, salt)
        print(json.dumps(doc, indent=2))
        return kw_common.CLEAN if not doc["findings"] else kw_common.FINDINGS
    cmd = args.cmd[1:] if args.cmd and args.cmd[0] == "--" else args.cmd
    if len(cmd) == 1 and " " in cmd[0]:
        cmd = shlex.split(cmd[0], posix=os.name != "nt")
    return run(cmd, args.mask_env, salt)


if __name__ == "__main__":
    sys.exit(kw_common.run_guarded(main))
