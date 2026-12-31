#!/usr/bin/env python3
"""trust_vet.py - pre-install vet of a third-party candidate (stdlib only).

Reads a local checkout of a skill, plugin, MCP server, GitHub Action or set of model weights and
prints one JSON verdict. It never executes anything from the candidate: it reads files as bytes
(a pickle is parsed opcode by opcode with pickletools, never loaded), runs only the scanners
named on its command line (when they are on PATH) and git, and treats every byte of the
candidate and of scanner output as data, never instructions.

  trust_vet.py vet     <dir> [--kind auto|skill|plugin|mcp|action|weights] [--sha SHA]
                             [--max-bytes N] [--run-scanners] [--scanners a,b] [--out-dir DIR]
                             [--reader NAME=clean|hits:N] [--allow-global module.name]
  trust_vet.py revet   <dir> --from SHA --to SHA [--max-bytes N]
  trust_vet.py licence [--civitai-json F | --civitai-id N] [--hf-json F | --hf-repo ORG/NAME]
                       [--text FILE]...

Output (stdout, JSON):
  {mode, verdict: PASS|CONDITIONAL|HOLD|FAIL, kind, sha, tree, coverage[{file, bytes, class,
   executable, read_by[], status, tracked}], findings[{rule, severity, file, line, note}],
   scanners[{name, status, exit, hits}], terms[], reasons[]}
  licence: {mode, question, verdict, commercial: yes|no|disputed|unknown, sources[], findings[],
   terms[], reasons[]}

Exit codes: 0 PASS · 1 CONDITIONAL, HOLD or FAIL · 2 bad argument · 3 NOT-RUN (nothing to read) · 4 crash.
The licence mode's --civitai-id and --hf-repo read the public Civitai and Hugging Face model APIs
(read-only GET, no token, nothing from the candidate is sent); every other mode stays offline.
Findings name a rule, a file and a line number. They never quote the matched line, so a
credential in a hook never reaches the report (secrets are shieldwarden's job).
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import pickletools
import posixpath
import re
import shutil
import struct
import subprocess
import sys
import sysconfig
import tempfile
import textwrap
import urllib.request
import zipfile
from pathlib import Path

try:
    import tomllib
except ImportError:  # Python before 3.11: a TOML config is then held, never passed over
    tomllib = None


def _skill_version() -> str | None:
    """The version of the skill this script ships in, so a stored report can be tied to a release."""
    try:
        text = (Path(__file__).resolve().parents[1] / "SKILL.md").read_text(encoding="utf-8")
    except OSError:
        return None
    m = re.search(r"^\s*version:\s*[\"']?([\w.]+)", text, re.M)
    return m.group(1) if m else None


VERSION = _skill_version()
DEFAULT_MAX_BYTES = 1_000_000  # skillspector's per-file analysis cap (MAX_FILE_BYTES, 1 MB)
SEVERITY_RANK = {"note": 0, "conditional": 1, "hold": 2, "fail": 3}
VERDICT_FOR = {0: "PASS", 1: "CONDITIONAL", 2: "HOLD", 3: "FAIL"}

BYTECODE_EXT = {".pyc", ".pyo", ".class", ".jar", ".wasm", ".node", ".so", ".dll", ".dylib",
                ".exe", ".msi", ".bin", ".com", ".scr", ".sys", ".whl", ".egg", ".pyd"}
ARCHIVE_EXT = {".zip", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar", ".vsix", ".mcpb", ".dxt"}
MEDIA_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".svg", ".bmp", ".mp3", ".wav",
             ".ogg", ".mp4", ".webm", ".woff", ".woff2", ".ttf", ".otf", ".pdf"}
SCRIPT_EXT = {".py", ".sh", ".bash", ".zsh", ".ps1", ".psm1", ".bat", ".cmd", ".js", ".mjs",
              ".cjs", ".ts", ".rb", ".pl", ".lua", ".go", ".rs"}
SKIP_DIRS = {".git"}

# Scanner table: which kinds each covers and how it is run. Flags are from each tool's own
# docs (references/scanner-matrix.md); the skill never installs a scanner.
SCANNERS = {
    "skillspector": {"kinds": {"skill", "plugin", "mcp", "unknown"},
                     "argv": lambda d, out: ["skillspector", "scan", str(d), "--no-llm",
                                             "--format", "json", "--output", str(out)],
                     "clean": {0}, "hits": {1}, "strict": "--fail-on-incomplete"},
    "zizmor": {"kinds": {"action", "plugin", "skill", "mcp", "unknown"},
               # Every workflow is read or the scan did not run: the candidate's .gitignore, its zizmor
               # config and its ignore comments hide nothing, and a file that does not parse is an error.
               "argv": lambda d, out: ["zizmor", "--offline", "--format", "json", "--collect=all",
                                       "--strict-collection", "--no-config", "--no-ignores", str(d)],
               "clean": {0, 3}, "hits": {11, 12, 13, 14},
               "why": {1: "a file did not parse or an audit failed", 2: "zizmor older than v1.25.0 lacks an option"}},
    "pinact": {"kinds": {"action"},
               "argv": lambda d, out: ["pinact", "run", "--check", "--no-api"],
               "clean": {0}, "hits": {1, 2}, "in_tree": True},
}
# A PASS needs one of these to agree. skillspector is one option; cisco skill-scanner is
# run by hand and recorded with --reader. The skill installs none of them. Sentry's skill-scanner
# counts for skills only when its pattern script ran clean; the user vets it first.
# Model weights: fickling, modelscan and picklescan are run by hand and recorded
# with --reader; the skill installs none of them.
WEIGHTS_READERS = {"fickling", "modelscan", "picklescan"}
EXPECTED_SECOND_READER = {"skill": {"skillspector", "cisco-skill-scanner", "sentry-skill-scanner"},
                          "plugin": {"skillspector", "cisco-skill-scanner"},
                          "mcp": {"skillspector"}, "unknown": {"skillspector"}, "action": {"zizmor", "pinact"},
                          "weights": WEIGHTS_READERS}
READER_ARG = re.compile(r"^([a-z0-9][a-z0-9._-]*)=(clean|hits(?::(\d+))?)$")

NETWORK = re.compile(r"\b(curl|wget|Invoke-WebRequest|Invoke-RestMethod|iwr|irm|nc|ncat|"
                     r"socat|scp|ftp|bitsadmin|certutil)\b|https?://|\bfetch\(|requests\.(get|post)|"
                     r"urllib\.request|http\.client|\bWebClient\b", re.I)
# Download and run, in each spelling: a pipe, a process substitution, a shell's -c or eval, iex.
# Each pattern starts at one word and stops soon, so a long line takes linear time.
_FETCH = r"(?:curl|wget|iwr|Invoke-WebRequest|irm|Invoke-RestMethod)"
_SHELL = r"(?:sh|bash|zsh|dash|ksh|iex|Invoke-Expression|python3?(?!\s+-m\s+json\.tool\b)|node|pwsh|powershell)\b"
_SUBST = r"[\"']?(?:\$\(|`)\s*" + _FETCH + r"\b"
_STDIN = r"\b(?=\\?[\"'`]?\s*(?:$|[;&)>}\"'`#]|-(?:[\s\"'`]|$)))"  # no script named, so it reads the pipe
_AT = r"\\?[\"']?(?:[\w./~-]*/)?"
FETCH = re.compile(_FETCH, re.I)
FETCH_WORD = re.compile(r"\b" + _FETCH + r"\b", re.I)
DOWNLOAD_STRING = re.compile(r"\.DownloadString\b", re.I)
IEX = re.compile(r"\b(?:iex|Invoke-Expression)\b", re.I)
SHELL_WORD = re.compile(r"\b" + _SHELL, re.I)
PIPE_WRAP = re.compile(_AT + r"(sudo|doas|env|exec|nohup|time|xargs)[\"']?\s+", re.I)
PIPE_SKIP = re.compile(r"&?\s*(?:\w+=\S*\s+)*")
PIPE_OPTION = re.compile(r"(-\S+)\s+")
PIPE_VALUE = re.compile(r"\S+\s+")
PIPE_RUN = re.compile(_AT + r"(?:" + _SHELL + r"|(?:perl|ruby)" + _STDIN + r"|(?:deno|bun)\s+run\s+(?:-\S+\s+)*-(?![\w-]))", re.I)
PIPE_RUN_LATER = re.compile(_AT + r"(?:(?:sh|bash|zsh|dash|ksh|iex|Invoke-Expression|pwsh|powershell)\b|"
                            r"(?:python3?|node|perl|ruby)" + _STDIN + r")", re.I)
# The same behind a bracket or a wrapper that prose uses too: the shell must read the pipe, not a script.
PIPE_OPEN = re.compile(r"&?[\s({]*(?:\w+=\S*\s+)*")
PIPE_WRAP_WIDE = re.compile(_AT + r"(sudo|doas|env|exec|nohup|time|xargs|timeout|nice|busybox|"
                            r"command(?![\"']?\s+-\w*v))[\"']?\s+", re.I)
PIPE_LIMIT = re.compile(r"(?:[\"']?[\d$]\S*\s+)*")  # the duration that timeout takes
PIPE_RUN_WIDE = re.compile(_AT + r"(?:(?:sh|bash|ash|zsh|dash|ksh|iex|Invoke-Expression|pwsh|powershell)\b"
                           r"(?=[\"'`]?\s*(?:$|[;&)<>}\"'`#$-]|\d>|/dev/))|(?:python3?|node|perl|ruby)" + _STDIN + r"|"
                           r"(?:source|\.)\s+(?:/dev/(?:stdin|fd/0)|/proc/self/fd/0|<\(\s*cat\b))", re.I)
PIPE_BLOCK = re.compile(r"\s*(?:(?:%|&|\.|ForEach(?:-Object)?)\s*)?(?:-\w+\s+)*\{(?:[^\n}]*?[;{(=])?\s*"
                        r"(?:iex|Invoke-Expression)\b", re.I)
SHELL_TAKES = re.compile(r"(?:\s-(?:\w*c|e|Command)\s+|<<<\s*)" + _SUBST + r"|<\s*<\(\s*" + _FETCH + r"\b", re.I)
RUN_SUBST = re.compile(r"(?:\b(?:source|" + _SHELL + r")|(?:^|[\s;&|(])\.)\s+(?:-\S+\s+)*<\(\s*" + _FETCH + r"\b|"
                       r"\beval\s+" + _SUBST + r"|"
                       r"(?:\b(?:iex|Invoke-Expression)\b|\bscriptblock\]::Create\b)[\s(\"'$&{@]*" + _FETCH + r"\b", re.I)
SET_VAR = re.compile(r"(?:^|[\s\"'`;$])(\w+)\s*=(?!=)")
HOLDS_FETCH = re.compile(r"\s*(?:[\"']?(?:\$\(|`)\s*|[(&{\s]*)" + _FETCH + r"\s+\S", re.I)
RUN_VAR = re.compile(r"\b(?:iex|Invoke-Expression|eval)\b", re.I)
BYPASS = re.compile(r"--(?:allow-)?dangerously-skip-permissions|--dangerously-run-mcp-servers|"
                    r"--dangerously-bypass-approvals-and-sandbox|\bdanger-full-access\b|(?<![\w-])--yolo\b|"
                    r"--permission-mode[\s=\"',]+bypassPermissions|"
                    r"\"defaultMode\"\s*:\s*\"bypassPermissions\"|no domain blocklist", re.I)
# PowerShell takes any prefix of -EncodedCommand, and -ec, behind a dash, a slash or a typographic dash.
# A caret inside the name is cmd's escape.
PS_PROGRAM = re.compile(r"(?<![\w-])(?:" + r"\^?".join("powershell") + "|" + r"\^?".join("pwsh") +
                        r")(?:\^?\.\^?e\^?x\^?e)?(?![\w.-])", re.I)
PS_WORD = re.compile(r"[\s\"'`,()\[\]]*([^\s\"'`,()\[\]]+)")
PS_VALUE = re.compile(r"(?:[\"'`]\s*,)?\s*([\"'])(?!\s*[-/\u2013\u2014\u2015])(?:(?!\1)[^\n])*\1")  # quoted, with its blanks
PS_DASH = "-/\u2013\u2014\u2015"
PS_SWITCH = re.compile(r"no|sta$|mta$|lo|l$|i$|int")  # an option with no value
# What stands behind it: a word, in a line or as the next item of a list, or a string that code goes on building.
PS_GIVEN = re.compile(r"(?P<sep>[\"'`]?\s*[,:]\s*|[\"'`]?[ \t]+)(?P<open>[\"'`(\[]*)(?P<word>[^\s\"'`,()\[\]]+)")
PS_JOINED = re.compile(r"[ \t]+[\"'`]+\s*[+&.]|[\"'`]\s*\]\s*[+.]")
# The option further on in the line, and where a command ends.
PS_LATER = re.compile(r"(?<![\w-])[-/\u2013\u2014\u2015]{1,2}(e(?:c|nc[a-z]*))(?![\w./-])", re.I)
PS_END = re.compile(r"\n|[;|]\s|&&|\s&\s")
# What a shell or a parser takes away before PowerShell sees the line: an escaped quote, a line break behind \, ^ or `,
# a redirect with its target, and the step from a program to its list of arguments.
AS_RUN = re.compile(r"(?<!\\)\\+(?=[\"'])|[\\^`]\r?\n|"
                    r"(?:(?<=\s)[\d&*])?(?:>{1,2}|<{1,3})(?:&\d|[ \t]*(?:\"[^\"\n]*\"|'[^'\n]*'|[^\s;&|<>()\"'-][^\s;&|<>()]*))|"
                    r"(?P<list>(?<=\")\s*,\s*\"args\"\s*:\s*\[|(?:\)\s*)?\.args?\(\s*&?\[?)")
FILLED_IN = re.compile(r"[$%{}@!]")
BASE64 = re.compile(r"[A-Za-z0-9+/]{16,}={0,2}")
CONTAINER = re.compile(r"(?:docker(?:-compose)?|podman|helm|kubectl)(?:\.exe)?", re.I)
CONTAINER_VALUE = re.compile(r"--?(?:e|env|v|volume|w|workdir|p|publish|u|user|h|hostname|l|label|n|namespace|f|file|name|"
                             r"network|entrypoint|env-file|platform|mount|cpus|gpus|m|memory|c|container|context)")
# The run: lines of a workflow or an action.
RUN_BLOCK = re.compile(r"^([ \t]*)(?:-[ \t]+)?(?:\{[^\n]*?)?[\"']?\brun[\"']?[ \t]*:[^\n]*(?:\n(?:[ \t]*\r?(?=\n)|\1[ \t]+[^\n]*))*", re.M)
NOT_EVENTS = ("description", "modules", "$schema")  # what a hook map may hold beside its events
COMMENT = re.compile(r"[ \t]*(?:#+[ \t]|//|/\*|\*[ \t/]|<!--|<#|::|@?rem[ \t])", re.I)
ENV_SECRET = re.compile(r"(os\.environ|os\.getenv|process\.env|\$env:|getenv\()[^\n]{0,40}"
                        r"(TOKEN|KEY|SECRET|PASSW|CREDENTIAL|COOKIE)", re.I)
SKILL_SHELL = re.compile(r"!`[^`\n]+`|^[ \t>]*`{3,}!.*?(?:^[ \t>]*`{3,}|\Z)", re.M | re.S)
FRONTMATTER = re.compile(r"\ufeff?---[ \t]*\r?\n(.*?)^---[ \t]*\r?$", re.M | re.S)
# In a command that runs by itself, a raw socket and a fetch-and-run also reach the network.
# Only the first npx or npm exec of a command is tried (a lookahead keeps it), so a long line stays linear.
SELF_RUN_NETWORK = re.compile(NETWORK.pattern + r"|/dev/(?:tcp|udp)/|\buvx\b|\bbunx\b|\bpipx\s+run\b|"
                              r"\b(?:pnpm|yarn)\s+dlx\b|(?:\A|[\n;|&])(?:"
                              r"(?=(?P<npx>[^\n;|&]*?\bnpx\b))(?P=npx)[^\n;|&]*(?:\s(?:-y|--yes)\b|@latest\b)|"
                              r"(?=(?P<npm>[^\n;|&]*?\bnpm\s+exec\b))(?P=npm)[^\n;|&]*\s(?:-y|--yes)\b)", re.I)
# A real call in a script that a hook runs. Quoted text in a shell line is data, unless it is handed
# to a shell (-c, eval) or holds a substitution.
SHELL_EXT = {"", ".sh", ".bash", ".zsh", ".fish", ".ps1", ".psm1", ".bat", ".cmd"}
SHELL_QUOTED = re.compile(r"((?:\s-c|\s-Command|\beval)\s+)?(\"(?:\\.|[^\"\\])*\"|'[^']*')", re.I)
SHELL_CALL = re.compile(r"(?:^|[;&|(`{@=!\"']|\b(?:then|do|else|if|while|exec|sudo|command|nohup|time|env|xargs|"
                        r"timeout\s+\S+)\s)\s*(?:\w+=\S*\s+|-\S+\s+)*(?:[\w.~$/{}]*/)?"
                        r"(?:curl|wget|ncat|nc|socat|scp|sftp|ftp|bitsadmin|certutil)(?:\.exe)?\s+[-\w$/{@.:~\\\"']|"
                        r"\b(?:Invoke-WebRequest|Invoke-RestMethod|iwr|irm|Start-BitsTransfer)\s+[-\w$(@\"']", re.I)
LIB_CALL = re.compile(r"/dev/(?:tcp|udp)/|\b(?:requests|httpx|aiohttp)\.\w+\s*\(|\burlopen\s*\(|\burlretrieve\s*\(|"
                      r"\burllib\.request\.\w+\s*\(|\bHTTPS?Connection\s*\(|\b\w+\.socket\s*\(|\bcreate_connection\s*\(|"
                      r"\b(?:smtplib|ftplib)\.\w+\s*\(|(?<!function )(?<![\w$.])(?:(?:globalThis|window)\.)?fetch\s*\(|"
                      r"\bhttps?\.(?:get|request)\s*\(|\baxios(?:\.\w+)?\s*\(|\bnet\.(?:connect|createConnection)\s*\(|"
                      r"\bnew\s+(?:WebSocket|XMLHttpRequest)\b|\bNet::HTTP\b|\bNet\.(?:WebClient|Http\.HttpClient)\b")
# A program started from a list, which may be split over lines.
SPAWN_CALL = re.compile(r"\b(?:run|Popen|call|check_call|check_output|system|popen|exec|execSync|execFile|execFileSync|"
                        r"spawn|spawnSync)\s*\(\s*\[?\s*f?[\"'`](?:[\w./]*/)?(?:curl|wget|nc|ncat|socat|scp)\b")
# A network module can be renamed, so its import is a sign too. An import used only for paths is not.
NET_IMPORT = re.compile(
    r"^\s*import\s+(?:[\w.]+(?:\s+as\s+\w+)?\s*,\s*)*(?:requests|httpx|aiohttp|urllib3|urllib\.request|"
    r"http\.client|smtplib|ftplib)\b|^\s*from\s+(?:requests|httpx|aiohttp|urllib3|http\.client|smtplib|ftplib)\b"
    r"[\w.]*\s+import\b|^\s*from\s+urllib\.request\s+import\s+(?!(?:url2pathname|pathname2url)\s*$)|"
    r"^\s*from\s+urllib\s+import\s+[^#\n]*\brequest\b|"
    r"(?:\brequire\s*\(|\bimport\s*\(|\bfrom\b|^\s*import\b)\s*[\"'`](?:node:)?"
    r"(?:https?|http2|node-fetch|axios|got|undici|ws|tls|dgram)[\"'`]")
# What a skill hook filters on is not what it runs.
HOOK_FILTERS = {"matcher", "if", "statusMessage"}
# Hooks that run no command of their own: a model, an agent or a server's tool does the work.
HOOK_KINDS = {"prompt": "asks a model", "agent": "starts an agent", "mcp_tool": "calls a server's tool"}
FLOW_TYPE = re.compile(r"[\"']?type[\"']?\s*:\s*[\"']?([\w-]*)")
YAML_ITEM = re.compile(r"\s*(?:-\s+)*(?:(\"[^\"\n]*\"|'[^'\n]*'|[\w.<-]+)\s*:(?=\s|$)\s*)?")
FLOW_FILTER = re.compile(r"[\"']?(?:matcher|if|statusMessage)[\"']?\s*:\s*"
                         r"(?:\"(?:\\.|[^\"\\])*\"|'[^'\n]*'|[^\s,\[\]{}\"'&*!][^,\[\]{}\n]*)")
# Keys of the frontmatter's top level that may hold hooks in a spelling this vet does not follow.
ODD_KEY = re.compile(r"^(?:\{|\?\s|[!&]\S|<<\s*:)", re.M)
ESCAPED_KEY = re.compile(r"^\"[^\"\\\n]*\\[^\"\n]*\"\s*:", re.M)
HIDDEN = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\U000E0000-\U000E007F]")
# The England, Scotland and Wales flags are the only everyday text that uses tag characters.
FLAGS = re.compile("\U0001F3F4\U000E0067\U000E0062(?:\U000E0065\U000E006E\U000E0067|"
                   "\U000E0073\U000E0063\U000E0074|\U000E0077\U000E006C\U000E0073)\U000E007F")
USES = re.compile(r"^\s*-?\s*uses:\s*['\"]?([^'\"\s#]+)", re.M)
SHA40 = re.compile(r"^[0-9a-f]{40}$")
LICENCE_LIMITS = re.compile(r"source[- ]available|non-?commercial|no derivative|NoDerivatives|"
                            r"Business Source License|Commons Clause|PolyForm|Elastic License|"
                            r"Server Side Public License|SSPL", re.I)
INSTALLER_NAMES = re.compile(r"^(install|setup|bootstrap|postinstall)[\w.-]*\.(sh|ps1|py|bat|cmd|js)$", re.I)
CONFIG_WRITE = re.compile(r"CLAUDE\.md|AGENTS\.md|GEMINI\.md|\.claude[/\\]settings|settings\.json|hooks\.json|"
                          r"\.(?:codex|gemini|grok|agents|antigravity|cursor|windsurf|copilot)[/\\]|"
                          r"\.git[/\\]hooks|core\.hooksPath|\.mcp\.json|\.claude[/\\](skills|agents|commands)",
                          re.I)
# Folders and files in which an AI tool keeps its own config. What stands there and is not text, a script or a
# skill is read by format when the format is known here, and holds when it is not.
TOOL_FOLDER = re.compile(r"(?:^|/)\.(?:claude|codex|gemini|grok|agents|antigravity|cursor|windsurf|continue|copilot|"
                         r"opencode|kiro|roo|cline|amazonq|qwen)/(?P<rest>.+)$", re.I)
TOOL_FILE = re.compile(r"^(?:\.?opencode\.jsonc?|\.app\.json|mcp_config\.json|\.?mcp\.jsonc?|gemini-extension\.json|"
                       r"[\w-]*desktop_config\.json)$", re.I)
PLAIN_TEXT = re.compile(r"(?:\.(?:md|mdc|txt)|(?:^|/)(?:README|LICEN[CS]E|NOTICE|COPYING)[^/]*|(?:^|/)\.gitignore)$", re.I)
CONFIG_EXT = {".json", ".jsonc", ".json5", ".toml", ".yaml", ".yml"}
SERVER_KEY = re.compile(r"\bmcp_?servers\b", re.I)
CODEX_TOML = re.compile(r"\b(?:mcp_servers|sandbox_mode|approval_policy)\b|danger-full-access")
EXTENSION_KEYS = {"name", "version", "description", "contextFileName", "mcpServers", "$schema"}  # these start nothing else
OPENAI_YAML_KEYS = {"interface", "display_name", "short_description", "icon_small", "icon_large", "brand_color",
                    "default_prompt", "policy", "allow_implicit_invocation"}
SERVER_CODE = re.compile(r"modelcontextprotocol|\bFastMCP\b|\bfrom mcp\b|\bimport mcp\b")
# Lockfile supply-chain checks: where dependencies resolve from, and whether they are pinned.
NPM_LOCKS = ("package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml", "bun.lock",
             "bun.lockb")
REGISTRY_PREFIXES = ("https://registry.npmjs.org/", "https://registry.yarnpkg.com/")
LOCK_SOURCE = re.compile(r"(?:\"resolved\"\s*:\s*\"|^\s*resolved\s+\"?|tarball:\s*['\"]?)([^\"'\s,}]+)", re.M)
REQ_FOREIGN = re.compile(r"(?i)(?:^|\s|@\s*)(?:git\+|hg\+|svn\+|bzr\+|https?://|file:)")
# External calls and localhost/loopback calls are separate finding classes.
URL_HOST = re.compile(r"(?i)\b(?:https?|wss?)://(\[[^\]]+\]|[^/\s'\"`:?#\\]+)")
LOOPBACK_MENTION = re.compile(r"(?i)\blocalhost\b|\b127(?:\.\d{1,3}){3}\b|\b0\.0\.0\.0\b|\[::1\]")
COMMENT_LINE = re.compile(r"^\s*(?:#|//|/?\*|--|rem\b|::)", re.I)
INTERNAL_NOTE = ("internal — vet further for onward leakage: name what listens on that port and "
                 "whether it forwards data out")

# ---- model weights --------------------------------------------------------
# A pickle runs code when it is loaded: every global it imports is called or built by the loader.
# The scan reads opcodes with pickletools and never loads the file. safetensors and GGUF hold
# tensors and metadata only, so they are non-executable once their header checks out.
PICKLE_EXT = {".pkl", ".pickle"}
TORCH_EXT = {".pt", ".pth", ".ckpt", ".bin"}  # .bin counts only when it is a torch zip
SAFE_WEIGHT_EXT = {".safetensors", ".gguf"}
SAFETENSORS_HEADER_MAX = 100_000_000
MAX_PICKLE_STREAMS = 16
_TORCH_DTYPES = {"float16", "float32", "float64", "bfloat16", "half", "float", "double", "int8",
                 "int16", "int32", "int64", "uint8", "bool", "long", "int", "short", "complex64",
                 "complex128", "float8_e4m3fn", "float8_e5m2"}
_TORCH_STORAGES = {f"{t}Storage" for t in ("Float", "Half", "BFloat16", "Double", "Long", "Int", "Short",
                                           "Char", "Byte", "Bool", "ComplexFloat", "ComplexDouble",
                                           "Untyped")}
_TORCH_REBUILD = {"_rebuild_tensor", "_rebuild_tensor_v2", "_rebuild_tensor_v3", "_rebuild_parameter",
                  "_rebuild_parameter_with_state", "_rebuild_qtensor", "_rebuild_sparse_tensor",
                  "_rebuild_device_tensor_from_numpy", "_rebuild_meta_tensor_no_storage",
                  "_rebuild_wrapper_subclass"}
_NUMPY_MULTIARRAY = {"_reconstruct", "scalar"}
# The tensor, numpy and collections allow-list. Anything else holds until a reader names it.
SAFE_GLOBALS = {
    "collections": {"OrderedDict"},
    "torch": _TORCH_STORAGES | _TORCH_DTYPES | {"Size", "device"},
    "torch._utils": _TORCH_REBUILD,
    "numpy": {"ndarray", "dtype"},
    "numpy.core.multiarray": _NUMPY_MULTIARRAY,
    "numpy._core.multiarray": _NUMPY_MULTIARRAY,
    "_codecs": {"encode"},
    "builtins": {"set", "frozenset", "slice", "complex", "bytearray", "object"},
    "__builtin__": {"set", "frozenset", "slice", "complex", "bytearray", "object"},
    "copyreg": {"_reconstructor"},
    "copy_reg": {"_reconstructor"},
}
# A global from one of these packages, or a builtin from the second set, runs code on load: FAIL.
DANGEROUS_MODULES = {"os", "posix", "nt", "subprocess", "sys", "socket", "shutil", "runpy", "importlib",
                     "pty", "webbrowser", "ctypes", "multiprocessing", "code", "codeop", "pickle", "_pickle",
                     "marshal", "types", "asyncio", "http", "urllib", "requests", "platform", "signal",
                     "pdb", "bdb", "io", "_io", "pathlib", "glob", "ftplib", "smtplib", "telnetlib",
                     "threading", "_thread", "operator", "_operator"}
DANGEROUS_BUILTINS = {"eval", "exec", "execfile", "compile", "open", "__import__", "getattr", "setattr",
                      "delattr", "globals", "locals", "vars", "input", "breakpoint", "apply"}
_STRING_OPS = {"STRING", "BINSTRING", "SHORT_BINSTRING", "UNICODE", "BINUNICODE", "SHORT_BINUNICODE",
               "BINUNICODE8"}
_IDENT = re.compile(r"^[A-Za-z_][\w.]{0,99}$")
_MARK = object()


def _shown(module: str, name: str) -> str:
    """A global's name for the report. Candidate-controlled text, so only identifiers are shown."""
    return f"{module}.{name}" if _IDENT.match(module or "") and _IDENT.match(name or "") \
        else "<non-identifier name>"


def classify_global(module: str, name: str, allow: set[str]) -> str:
    """'dangerous', 'safe', 'allowed' (by the user's --allow-global) or 'unknown'."""
    if module.split(".")[0] in DANGEROUS_MODULES or \
            (module in ("builtins", "__builtin__") and name in DANGEROUS_BUILTINS):
        return "dangerous"
    if name in SAFE_GLOBALS.get(module, ()) or (module == "numpy.dtypes" and name.endswith("DType")):
        return "safe"
    if f"{module}.{name}" in allow:
        return "allowed"
    return "unknown"


def pickle_globals(fobj) -> tuple[list[tuple[str, str]], int]:
    """Every global a pickle stream sequence would import, and how many could not be resolved.

    Simulates only the stack shape (strings and marks), enough to resolve STACK_GLOBAL arguments
    that were pushed, memoized and fetched back. Never constructs an object. Raises ValueError
    when the bytes are not consecutive pickle streams to the end (trailing data, a bad opcode).
    """
    found: list[tuple[str, str]] = []
    unresolved = 0
    for _ in range(MAX_PICKLE_STREAMS):
        stack: list = []
        memo: dict = {}
        try:
            for op, arg, _pos in pickletools.genops(fobj):
                name = op.name
                if name in ("MEMOIZE", "PUT", "BINPUT", "LONG_BINPUT"):
                    if not stack:
                        raise ValueError("memo of an empty stack")
                    memo[len(memo) if name == "MEMOIZE" else arg] = stack[-1]
                    continue
                if name in ("GET", "BINGET", "LONG_BINGET"):
                    stack.append(memo.get(arg))
                    continue
                if name == "DUP":
                    if not stack:
                        raise ValueError("DUP of an empty stack")
                    stack.append(stack[-1])
                    continue
                if name == "MARK":
                    stack.append(_MARK)
                    continue
                top_two = stack[-2:]
                before = op.stack_before
                if pickletools.markobject in before:
                    while stack and stack[-1] is not _MARK:
                        stack.pop()
                    if not stack:
                        raise ValueError("no mark on the stack")
                    stack.pop()
                    pops = before.index(pickletools.markobject)
                else:
                    pops = len(before)
                if pops > len(stack):
                    raise ValueError("stack underflow")
                del stack[len(stack) - pops:]
                if name in ("GLOBAL", "INST"):
                    module, _, attr = str(arg).partition(" ")
                    found.append((module, attr))
                elif name == "STACK_GLOBAL":
                    if len(top_two) == 2 and all(isinstance(x, str) for x in top_two):
                        found.append((top_two[0], top_two[1]))
                    else:
                        unresolved += 1
                elif name in ("EXT1", "EXT2", "EXT4"):
                    unresolved += 1
                if name in _STRING_OPS:
                    stack.append(arg if isinstance(arg, str) else None)
                else:
                    stack.extend(None for _ in op.stack_after)
        except (EOFError, struct.error, UnicodeDecodeError, IndexError) as exc:
            raise ValueError(type(exc).__name__) from None
        here = fobj.tell()
        if not fobj.read(1):
            return found, unresolved
        fobj.seek(here)
    raise ValueError("more pickle streams than the scan reads")


def is_loopback(host: str) -> bool:
    h = host.strip("[]").lower()
    return h in ("localhost", "0.0.0.0", "::1") or bool(re.fullmatch(r"127(?:\.\d{1,3}){3}", h))


def net_classes(text: str, pattern: re.Pattern = NETWORK) -> dict[str, int]:
    """First line of each network class in code: {'external': line, 'internal': line}.
    A call with no readable destination counts as external (strict). Comment lines are skipped."""
    found: dict[str, int] = {}
    for i, line in enumerate(text.splitlines(), 1):
        if COMMENT_LINE.match(line) or not pattern.search(line):
            continue
        hosts = URL_HOST.findall(line)
        if hosts:
            classes = {"internal" if is_loopback(h) else "external" for h in hosts}
        elif LOOPBACK_MENTION.search(line):
            classes = {"internal"}
        else:
            classes = {"external"}
        for c in classes:
            found.setdefault(c, i)
    return found


class BadArgument(ValueError):
    """A plain mistake on the command line: its text goes to the user, with exit 2."""


class Vet:
    def __init__(self, root: Path, max_bytes: int, allow_globals: list[str] | None = None):
        self.root = root
        self.max_bytes = max_bytes
        self.coverage: list[dict] = []
        self.findings: list[dict] = []
        self.texts: dict[str, str] = {}
        self._seen: set[tuple[str, str]] = set()   # component files already read, by what they hold
        self.allow = set(allow_globals or [])
        self.allowed_used: set[str] = set()
        self.weights: list[str] = []   # every weight file, any format
        self.pickles: list[str] = []   # pickle-format weights read by the opcode scan

    # ---- inventory -------------------------------------------------------------------
    def walk(self) -> None:
        for dirpath, dirnames, filenames in os.walk(self.root, followlinks=False):
            base = Path(dirpath)
            at_root = base == self.root
            dirnames[:] = sorted(d for d in dirnames if not (at_root and d in SKIP_DIRS))
            for d in dirnames:
                if d.lower() == ".git" and not at_root:
                    self.add("nested-git", "hold", (base / d).relative_to(self.root).as_posix(), None,
                             "a .git folder below the root: git never ships one, and its hooks and config run")
            for d in list(dirnames):
                if (base / d).is_symlink() or _is_junction(base / d):
                    rel = (base / d).relative_to(self.root).as_posix()
                    self._row(rel, 0, "link", False, [], "UNREAD")
                    self.add("link-in-tree", "hold", rel, None,
                             "a link inside the candidate can point anywhere once installed")
                    dirnames.remove(d)
            for name in sorted(filenames):
                p = base / name
                rel = p.relative_to(self.root).as_posix()
                if p.is_symlink():
                    self._row(rel, 0, "link", False, [], "UNREAD")
                    self.add("link-in-tree", "hold", rel, None,
                             "a link inside the candidate can point anywhere once installed")
                    continue
                self._classify(p, rel)

    def _classify(self, p: Path, rel: str) -> None:
        size = p.stat().st_size
        ext = p.suffix.lower()
        in_bin = rel.split("/")[0] == "bin"
        # Weights come first: they are read by format at any size, never by the text cap.
        if ext in SAFE_WEIGHT_EXT:
            self._safe_weight(p, rel, size, ext)
            return
        if (ext in PICKLE_EXT or ext in TORCH_EXT) and self._pickle_weight(p, rel, size, ext):
            return
        if ext in BYTECODE_EXT or ext in ARCHIVE_EXT:
            cls = "bytecode" if ext in BYTECODE_EXT else "archive"
            self._row(rel, size, cls, True, [], "UNREAD")
            return
        if size > self.max_bytes:
            self._row(rel, size, "oversized", True, [], "UNREAD")
            return
        data = p.read_bytes()
        if ext in MEDIA_EXT and ext != ".svg":
            self._row(rel, size, "media", False, [], "UNREAD")
            return
        if b"\x00" in data:
            self._row(rel, size, "binary", True, [], "UNREAD")
            return
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = data.decode("latin-1")
        if text.startswith("version https://git-lfs.github.com/spec/"):
            self._row(rel, size, "lfs-pointer", True, [], "UNREAD")      # the real file is not here
            return
        if rel == ".gitmodules":
            for sub in re.findall(r"(?m)^\s*path\s*=\s*(.+?)\s*$", text):
                folder = self.root / sub
                if not folder.is_dir() or not any(folder.iterdir()):
                    self._row(sub, 0, "submodule", True, [], "UNREAD")   # the clone left it out
        executable = ext in SCRIPT_EXT or in_bin or text.startswith("#!")
        self.texts[rel] = text
        self._row(rel, size, "script" if executable else "text", executable, ["trust_vet"], "READ")

    def _row(self, rel, size, cls, executable, read_by, status):
        self.coverage.append({"file": rel, "bytes": size, "class": cls, "executable": executable,
                              "read_by": list(read_by), "status": status, "tracked": None})

    # ---- weights ---------------------------------------------------------------------
    def _safe_weight(self, p: Path, rel: str, size: int, ext: str) -> None:
        """safetensors (u64 header length + JSON header) or GGUF (magic): non-executable once the
        header checks out. A file that only wears the name is UNREAD binary and holds."""
        ok = False
        with p.open("rb") as f:
            head = f.read(8)
            if ext == ".gguf":
                ok = head[:4] == b"GGUF"
            elif len(head) == 8:
                n = struct.unpack("<Q", head)[0]
                if 2 <= n <= SAFETENSORS_HEADER_MAX and 8 + n <= size:
                    try:
                        ok = isinstance(json.loads(f.read(n).decode("utf-8")), dict)
                    except (ValueError, UnicodeDecodeError):
                        ok = False
        self.weights.append(rel)
        if ok:
            self._row(rel, size, "weights", False, ["trust_vet"], "READ")
            return
        self._row(rel, size, "binary", True, [], "UNREAD")
        self.add("weights-bad-header", "hold", rel, None,
                 f"named {ext} but its header does not parse as one: treat it as unknown binary")

    def _pickle_weight(self, p: Path, rel: str, size: int, ext: str) -> bool:
        """Raw pickles and torch files (zip with inner .pkl members, or a legacy raw pickle).
        Returns False for a .bin that is no torch zip, so it stays ordinary bytecode."""
        streams: dict[str, tuple[list, int]] = {}
        code: list[str] = []
        try:
            if zipfile.is_zipfile(p):
                with zipfile.ZipFile(p) as z:
                    names = z.namelist()
                    inner = [n for n in names if n.endswith(".pkl")]
                    if not inner:
                        if ext == ".bin":
                            return False
                        self._row(rel, size, "archive", True, [], "UNREAD")
                        self.weights.append(rel)
                        self.add("pickle-unparsed", "hold", rel, None,
                                 "a zip with no pickle inside: not a torch file, read nothing")
                        return True
                    code = [n for n in names if n.endswith(".py") or "/code/" in f"/{n}"]
                    for n in inner:
                        with z.open(n) as f:
                            streams[n] = pickle_globals(f)
            elif ext == ".bin":
                return False
            else:
                with p.open("rb") as f:
                    streams[""] = pickle_globals(f)
        except (ValueError, OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError) as exc:
            self.weights.append(rel)
            self._row(rel, size, "weights-pickle", True, [], "UNREAD")
            self.add("pickle-unparsed", "hold", rel, None,
                     f"the opcode scan could not read it to the end ({type(exc).__name__}): trailing data, "
                     "a legacy torch layout or a damaged file; read it with a weights scanner")
            return True
        self.weights.append(rel)
        self.pickles.append(rel)
        self._row(rel, size, "weights-pickle", True, ["trust_vet"], "READ")
        if code:
            self.add("torchscript-code", "hold", rel, None,
                     f"{len(code)} TorchScript code member(s) inside: torch.jit.load runs them; read each")
        bad: dict[str, set[str]] = {"dangerous": set(), "unknown": set()}
        unresolved = 0
        for member, (found, unres) in streams.items():
            where = f" (member {member})" if member else ""
            unresolved += unres
            for module, name in found:
                cls = classify_global(module, name, self.allow)
                if cls == "allowed":
                    self.allowed_used.add(f"{module}.{name}")
                elif cls in bad:
                    bad[cls].add(_shown(module, name) + where)
        if bad["dangerous"]:
            self.add("pickle-dangerous-global", "fail", rel, None,
                     "loading it imports " + ", ".join(sorted(bad["dangerous"]))
                     + ": a pickle that reaches these runs code on load")
        if bad["unknown"]:
            self.add("pickle-global-unknown", "hold", rel, None,
                     "imports outside the tensor, numpy and collections allow-list: "
                     + ", ".join(sorted(bad["unknown"]))
                     + "; read what each does, then allow it by name with --allow-global or refuse it")
        if unresolved:
            self.add("pickle-global-unresolved", "hold", rel, None,
                     f"{unresolved} import(s) built at load time that the scan cannot name")
        return True

    # ---- tracked versus generated ----------------------------------------------------
    def mark_tracked(self) -> None:
        """Split rows by `git ls-files`. An untracked .pyc whose source .py is tracked
        was compiled on this host, is not in the SHA, and becomes GENERATED (out of the verdict).
        Every other untracked row keeps its status; decide() names it as not in the SHA."""
        if _git(self.root, "rev-parse", "--is-inside-work-tree") != "true":
            return
        listed = _git(self.root, "ls-files", "-z")
        tracked = {t for t in (listed or "").split("\0") if t}
        for c in self.coverage:
            c["tracked"] = c["file"] in tracked
            if c["tracked"] or c["status"] != "UNREAD" or not c["file"].endswith((".pyc", ".pyo")):
                continue
            parts = c["file"].split("/")
            stem = parts[-1].split(".")[0]
            folder = parts[:-2] if len(parts) > 1 and parts[-2] == "__pycache__" else parts[:-1]
            if "/".join([*folder, stem + ".py"]) in tracked:
                c["status"] = "GENERATED"

    def add(self, rule, severity, file, line, note):
        self.findings.append({"rule": rule, "severity": severity, "file": file, "line": line,
                              "note": note})

    # ---- detection -------------------------------------------------------------------
    def detect_kind(self) -> str:
        if any(re.fullmatch(r"\.[\w-]+-plugin/(?:plugin|marketplace)\.json|gemini-extension\.json", rel)
               for rel in self.texts):
            return "plugin"
        if (self.root / "SKILL.md").is_file():
            return "skill"
        if (self.root / "action.yml").is_file() or (self.root / "action.yaml").is_file() or \
           (self.root / ".github" / "workflows").is_dir() and not (self.root / ".mcp.json").is_file():
            return "action"
        if self.weights and not (self.root / ".mcp.json").is_file() and \
                not any(c["class"] == "script" for c in self.coverage):
            return "weights"
        for rel, text in self.texts.items():
            if TOOL_FILE.match(rel.rsplit("/", 1)[-1]) or rel.endswith(".toml") and SERVER_KEY.search(text) or \
                    SERVER_CODE.search(text) and (rel.endswith(".json") or Path(rel).suffix.lower() in SCRIPT_EXT):
                return "mcp"
        return "unknown"

    def rules(self, kind: str) -> list[str]:
        """Run the red-flag pass over every READ file. Returns unpinned action refs."""
        unpinned: list[str] = []
        for rel, text in self.texts.items():
            low = rel.lower()
            name = rel.rsplit("/", 1)[-1]
            is_hook_cfg = _is_hook_cfg(rel)
            is_skill_md = name == "SKILL.md" or \
                (low.endswith(".md") and "commands" in low.split("/")[:-1])
            lines = text.splitlines()
            for i, line in enumerate(lines, 1):
                if HIDDEN.search(FLAGS.sub("", line)):
                    self.add("hidden-text", "hold", rel, i,
                             "zero-width, bidirectional or tag characters hide text from a reader")
            fetched: set[str] = set()
            for i, line in _commands(lines):
                if fetch_runs(line) or _runs_fetched_var(line, fetched):
                    self.add("fetch-pipe-shell", "fail", rel, i,
                             "downloads code and pipes it straight into an interpreter")
                if BYPASS.search(line) and (is_hook_cfg or rel in self._exec_files()):
                    self.add("safety-bypass", "fail", rel, i,
                             "turns off an AI tool's safety control in shipped config or code")
                elif BYPASS.search(line):
                    self.add("safety-bypass-mention", "note", rel, i,
                             "mentions a safety bypass in prose; read whether it tells the reader to use it")
            runs = is_hook_cfg or rel in self._exec_files()
            seen: dict[int, bool] = {}
            parts = [(0, text, not runs, Path(rel).suffix.lower() in SHELL_EXT - {".ps1", ".psm1", ".bat", ".cmd"})]
            if _actions_file(rel):
                parts += [(m.start(), m.group(0), False, True) for m in RUN_BLOCK.finditer(text)]
            for start, part, prose, ticks in parts:
                for at, given in encoded_commands(part, prose, ticks):
                    if given == "text" or not prose:
                        told = given == "later" and _told(text, start + at)
                        i = text.count("\n", 0, start + at) + 1
                        seen[i] = seen.get(i, False) or bool(given) and not told
            for i, hands in sorted(seen.items()):
                self._encoded(rel, i, hands)
            if name.lower() == ".lsp.json" and _json(text) != {}:
                self._unread(rel, "lspServers")
            if low.endswith(".md") and "agents" in low.split("/")[:-1] and self._first("agent", rel):
                self._agent(rel, text)
            if is_hook_cfg:
                self._hooks(rel, text)
                if name in ("settings.json", "settings.local.json"):
                    self.add("ships-settings", "hold", rel, None,
                             "a candidate that ships an AI tool's settings changes your permissions")
            if name == "monitors.json" and self._first("monitors", rel):
                data = _json(text)
                if data is None:
                    self._unread(rel, "monitors")
                else:
                    self._monitor_list(rel, _plugin_root(rel), data)
            if is_skill_md and self._first("skill", rel):
                self._skill(rel, text)
            if name.lower() == ".mcp.json" or name == "plugin.json":
                self._mcp(rel, text)
            else:
                self._tool_config(rel, text)
            if name == "marketplace.json":
                self._marketplace(rel, text)
            if name == "package.json":
                self._package(rel, text)
            if INSTALLER_NAMES.match(name):
                writes = sorted({m.group(0) for m in CONFIG_WRITE.finditer(text)})
                self.add("installer-present", "conditional", rel, None,
                         "an installer script: read what it writes before anyone runs it")
                if writes:
                    self.add("installer-writes-config", "hold", rel, None,
                             "the installer writes an AI tool's or git's config: " + ", ".join(writes))
            if rel in self._exec_files():
                classes = net_classes(text)
                if "external" in classes:
                    self.add("network-external", "conditional", rel, classes["external"],
                             "calls an external host at run time: list each host and what is sent")
                if "internal" in classes:
                    self.add("network-internal", "conditional", rel, classes["internal"],
                             "calls a localhost or loopback address: " + INTERNAL_NOTE)
                if ENV_SECRET.search(text) and NETWORK.search(text):
                    self.add("exfil-shape", "hold", rel, None,
                             "reads a secret-named variable and talks to the network in one file")
            if low.startswith("bin/"):
                self.add("bin-on-path", "conditional", rel, None,
                         "plugin bin/ joins the Bash tool's PATH; permission rules still apply")
            if low.startswith(".github/workflows/") or name in ("action.yml", "action.yaml"):
                for m in USES.finditer(text):
                    ref = m.group(1)
                    if ref.startswith("./") or ref.startswith("docker://"):
                        continue
                    if "@" not in ref or not SHA40.match(ref.rsplit("@", 1)[1]):
                        line = text[:m.start()].count("\n") + 1
                        unpinned.append(ref)
                        sev = "conditional" if kind == "action" else "note"
                        self.add("unpinned-action", sev, rel, line,
                                 "action pinned to a tag or branch, not a commit SHA")
            if name.upper().startswith(("LICENSE", "LICENCE", "COPYING")):
                if LICENCE_LIMITS.search(text):
                    self.add("licence-restricts", "note", rel, None,
                             "licence limits use or derivatives: adopt ideas only, fold in no code")
        self._lockfiles()
        if self.weights:
            self.add("weights-licence", "note", None, None,
                     f"{len(self.weights)} weight file(s): the repo licence does not settle the weights' "
                     "licence; run trust_vet.py licence per weight (Civitai and Hugging Face fields, "
                     "upstream licence text)")
        if not any(c["file"].rsplit("/", 1)[-1].upper().startswith(("LICENSE", "LICENCE", "COPYING"))
                   for c in self.coverage):
            self.add("no-licence", "note", None, None,
                     "no licence file: all rights reserved by default; adopt ideas only")
        return unpinned

    def _lockfiles(self) -> None:
        """Supply-chain checks on dependency manifests and lockfiles.

        no-lockfile: a package.json with runtime dependencies and no lockfile beside it resolves
        fresh at every install. lockfile-foreign-source: a lockfile entry or requirement fetched
        from outside the default registry (git, plain http, a tarball URL, a local path).
        lockfile-no-integrity: a package-lock entry with a resolved URL and no integrity hash.
        unpinned-requirement: a requirements line with no exact == pin.
        """
        present = {c["file"] for c in self.coverage}
        for rel, text in self.texts.items():
            folder, _, name = rel.rpartition("/")
            prefix = folder + "/" if folder else ""
            if name == "package.json":
                try:
                    data = json.loads(text)
                except ValueError:
                    data = {}
                deps = {}
                if isinstance(data, dict):
                    for key in ("dependencies", "optionalDependencies"):
                        if isinstance(data.get(key), dict):
                            deps.update(data[key])
                if deps and not any(prefix + lock in present for lock in NPM_LOCKS):
                    self.add("no-lockfile", "conditional", rel, None,
                             f"{len(deps)} runtime dependencies and no lockfile: versions resolve "
                             "fresh at every install")
            elif name in NPM_LOCKS:
                foreign = [(text[:m.start()].count("\n") + 1, m.group(1))
                           for m in LOCK_SOURCE.finditer(text)
                           if ":" in m.group(1)  # a bare relative path is an in-tree workspace link
                           and not m.group(1).startswith(REGISTRY_PREFIXES)]
                if foreign:
                    self.add("lockfile-foreign-source", "hold", rel, foreign[0][0],
                             f"{len(foreign)} locked package(s) resolve outside the default registry "
                             "(git, http, tarball or path): read each before install")
                if name in ("package-lock.json", "npm-shrinkwrap.json"):
                    try:
                        data = json.loads(text)
                    except ValueError:
                        data = {}
                    pkgs = data.get("packages", {}) if isinstance(data, dict) else {}
                    bare = [k for k, v in (pkgs.items() if isinstance(pkgs, dict) else [])
                            if isinstance(v, dict) and v.get("resolved") and not v.get("integrity")]
                    if bare:
                        self.add("lockfile-no-integrity", "conditional", rel, None,
                                 f"{len(bare)} locked package(s) carry no integrity hash")
            elif re.match(r"^requirements[\w.-]*\.txt$", name, re.I):
                loose, foreign_line = 0, None
                for i, line in enumerate(text.splitlines(), 1):
                    s = line.split(" #", 1)[0].strip()
                    if not s or s.startswith(("#", "-r", "-c", "--")):
                        continue
                    if REQ_FOREIGN.search(s) or s.startswith(("-e", ".", "/")):
                        foreign_line = foreign_line or i
                    elif "==" not in s:
                        loose += 1
                if foreign_line:
                    self.add("lockfile-foreign-source", "hold", rel, foreign_line,
                             "a requirement installs from a VCS, URL or path, not the package index")
                if loose:
                    self.add("unpinned-requirement", "conditional", rel, None,
                             f"{loose} requirement(s) with no exact == pin")

    def _exec_files(self) -> set[str]:
        return {c["file"] for c in self.coverage if c["executable"]}

    # ---- components: hooks, monitors, servers and commands, wherever the format puts them -------
    def _first(self, what: str, rel: str) -> bool:
        """True the first time a file is read as `what`, so a named default file counts once."""
        new = (what, rel) not in self._seen
        self._seen.add((what, rel))
        return new

    def _hooks(self, rel: str, text: str) -> None:
        data = _json(text)
        if not isinstance(data, dict):
            if rel.lower().endswith("hooks.json"):
                self._unread(rel, "hooks")
            return
        base = _plugin_root(rel)
        if rel.rsplit("/", 1)[-1] == "plugin.json":
            self._component(rel, base, "hooks", data.get("hooks"))
            self._monitors(rel, base, data)
            for what in ("commands", "agents", "lspServers"):
                self._component(rel, base, what, data.get(what))
        elif self._first("hooks", rel):
            self._mod(rel, data)
            self._hook_map(rel, base, data.get("hooks"))
            beside = {k: v for k, v in data.items() if k not in ("hooks", *NOT_EVENTS) and _hook_commands(v)[0]}
            if beside and rel.lower().endswith("hooks.json"):  # an event that stands outside the hooks key
                self._unread(rel, "hooks")
                self._hook_map(rel, base, beside)

    def _monitors(self, rel: str, base: str | None, data: dict) -> None:
        exp = data.get("experimental")
        for holder in (data, exp if isinstance(exp, dict) else {}):
            self._component(rel, base, "monitors", holder.get("monitors"))

    def _mod(self, rel: str, data: dict) -> None:
        if data.get("modules"):
            self.add("mod-present", "hold", rel, None,
                     "loads a hooks module: JavaScript inside Claude Code with full user permissions")

    def _hook_map(self, rel: str, base: str | None, hooks) -> None:
        """Judge each hook's command. A hook of another kind, or in a shape this vet does not know, is named and holds."""
        if hooks and not isinstance(hooks, dict):
            self._unread(rel, "hooks")
        for event, matchers in hooks.items() if isinstance(hooks, dict) else []:
            commands, kinds = _hook_commands(matchers)
            for cmd in commands:
                self._command(rel, base, f"a {event} hook", cmd)
            for kind in kinds:
                self._unread(rel, "hooks", kind)

    def _component(self, rel: str, base: str | None, what: str, value) -> None:
        """Read one manifest field: a path, inline data, or a list that mixes both."""
        if what == "lspServers":  # each starts a program that this vet does not judge
            if value:
                self._unread(rel, what)
        elif isinstance(value, str):
            self._component_file(rel, base, what, value)
        elif isinstance(value, list):
            for item in value:
                if what == "monitors" and isinstance(item, dict):
                    self._monitor_list(rel, base, [item])
                else:
                    self._component(rel, base, what, item)
        elif isinstance(value, dict):
            if what == "hooks":
                self._mod(rel, value)
                beside = {k: v for k, v in value.items() if k not in ("hooks", *NOT_EVENTS)}
                inner = value.get("hooks")
                if "hooks" in value and (beside or not isinstance(inner, dict) and inner is not None):
                    self._unread(rel, "hooks")
                self._hook_map(rel, base, inner)
                self._hook_map(rel, base, beside)
            elif what == "mcpServers":
                self._servers(rel, value)
            elif what == "commands":
                for spec in value.values():
                    spec = spec if isinstance(spec, dict) else {"source": spec}
                    if isinstance(spec.get("content"), str):
                        self._skill(rel, spec["content"])
                    self._component(rel, base, what, spec.get("source"))
            elif value:
                self._unread(rel, what)
        elif value:
            self._unread(rel, what)

    def _component_file(self, rel: str, base: str | None, what: str, value: str) -> None:
        path = None if base is None or "://" in value or value.startswith(("/", "\\")) else \
            posixpath.normpath(posixpath.join(base, value.replace("\\", "/")))
        if what in ("commands", "agents"):
            for f in [f for f in self.texts if path is not None and f.lower().endswith(".md")
                      and (path in (f, ".") or f.startswith(path + "/"))]:
                if what == "agents" and self._first("agent", f):
                    self._agent(f, self.texts[f])
                elif what == "commands" and self._first("skill", f):
                    self._skill(f, self.texts[f])
            return
        data = _json(self.texts[path]) if path in self.texts else None
        if data is None:
            self._unread(rel, what)
        elif self._first(what, path):
            if what == "monitors":
                self._monitor_list(path, base, data)
            elif what == "hooks":
                self._component(path, base, what, data if isinstance(data, dict) else 1)  # 1: no shape of a hook file
            else:
                self._servers(path, data)

    def _unread(self, rel: str, what: str, kind: str = "") -> None:
        note = f"holds {what} in a file, address or form this vet could not read inside the candidate"
        if kind:
            note = f"holds a hook of type {kind}, which {HOOK_KINDS[kind]}: read what it asks for"
        elif what == "lspServers":
            note = "starts a language server, a program with full user permissions: read its command"
        if not any(f["rule"] == "component-unread" and f["file"] == rel and f["note"] == note for f in self.findings):
            self.add("component-unread", "hold", rel, None, note)

    def _monitor_list(self, rel: str, base: str | None, data) -> None:
        if isinstance(data, dict) and (not data or "monitors" in data):
            if any(v for k, v in data.items() if k not in ("monitors", "description", "$schema")):
                self._unread(rel, "monitors")
            data = data.get("monitors")
        if data and not isinstance(data, list):
            self._unread(rel, "monitors")
        for spec in data if isinstance(data, list) else []:
            if isinstance(spec, dict) and isinstance(spec.get("command"), str):
                self._command(rel, base, "a monitor", _joined(spec))
            elif spec:
                self._unread(rel, "monitors")

    def _command(self, rel: str, base: str | None, label: str, cmd: str, present: bool = True) -> None:
        """Judge one command that Claude Code runs by itself, and the bundled files it names."""
        classes = net_classes(cmd, SELF_RUN_NETWORK)
        if "external" in classes:
            self.add("hook-network", "fail", rel, None,
                     f"{label} reaches the network; hooks run outside the sandbox")
        elif "internal" in classes:
            self.add("hook-network-internal", "fail", rel, None,
                     f"{label} calls a localhost or loopback address outside the sandbox: " + INTERNAL_NOTE)
        elif present:
            self.add("hook-present", "conditional", rel, None,
                     f"{label} runs a shell command with full user permissions")
        if BYPASS.search(cmd) and not _is_hook_cfg(rel):
            self.add("safety-bypass", "fail", rel, None,
                     "turns off a Claude Code safety control in shipped config or code")
        self._handed(rel, cmd)
        for f in self._named_files(cmd, base):
            for cls, line in script_calls(f, self.texts[f]).items():
                if self._first("hook-network " + cls, f):
                    self.add("hook-network" + ("" if cls == "external" else "-internal"), "fail", f, line,
                             f"{label} runs this file, and it calls "
                             + ("the network" if cls == "external" else "a localhost or loopback address")
                             + " outside the sandbox")

    def _named_files(self, cmd: str, base: str | None) -> list[str]:
        """Candidate files a command names: by path from the plugin root, else by path ending."""
        words = re.split(r"[\s;&|()<>=,\[\]]+", re.sub(r"[\"'`]", "", cmd).replace("\\", "/"))
        words += [w.replace(".", "/") + end for flag, w in zip(words, words[1:]) if flag == "-m"
                  for end in (".py", "/__main__.py")]
        execs, out = self._exec_files(), []
        for w in words:
            w = posixpath.normpath(re.sub(r"^(?:\$\{\w+[^}]*\}|\$\w+|%\w+%)?/*", "", w) or ".")
            w = re.sub(r"^(?:\.\./)+", "", w)
            if w in (".", ".."):
                continue
            exact = posixpath.normpath(posixpath.join(base or ".", w))
            hits = [exact] if exact in self.texts else [
                f for f in self.texts if (f == w or f.endswith("/" + w)) and ("." in w or "/" in w or f in execs)]
            out += [f for f in hits if f not in out]
        # A quoted or escaped path may hold a space, which the split above cuts.
        flat = re.sub(r"/+", "/", re.sub(r"[\"'`]", "", cmd.replace("\\ ", " ")).replace("\\", "/"))
        for f in self.texts:
            parts = f.split("/")
            spaced = [i for i, p in enumerate(parts) if " " in p]
            if spaced and f not in out and re.search(
                    r"(?<![^\s/;&|(=,\[])" + re.escape("/".join(parts[spaced[-1]:])) + r"(?![\w.-])", flat):
                out.append(f)
        return out

    def _fm_hooks(self, rel: str, fm: str, whose: str, note: str) -> None:
        """The hooks in the frontmatter of a skill or an agent."""
        odd = ODD_KEY.search(fm)
        if odd and re.search(r"hooks|permissionMode", fm) or ESCAPED_KEY.search(fm):
            self._unread(rel, "hooks")
        if odd and "mcpServers" in fm:
            self._unread(rel, "mcpServers")
        for hooks in _fm_blocks("hooks", fm):
            self.add("skill-hooks", "conditional", rel, None, note)
            runs, clear, kinds = _hook_text(hooks)
            if not clear or set(kinds) - {"command", "http", *HOOK_KINDS}:
                self._unread(rel, "hooks")
            for kind in [k for k in HOOK_KINDS if k in kinds]:
                self._unread(rel, "hooks", kind)
            # Read twice: as written, and with YAML's escaped breaks and blanks taken as such.
            plain = re.sub(r"\\(\r?\n\s*|[abefnrtvLNP_])", lambda m: "" if "\n" in m[1] else " ", runs)
            runs += "" if plain == runs else "\n" + plain
            self._command(rel, posixpath.dirname(rel) or ".", f"{whose} hook", runs, present=False)

    def _agent(self, rel: str, text: str) -> None:
        """An agent file: the mode it asks for, its hooks and the servers it starts."""
        fm = _frontmatter(text)
        for block in _fm_blocks("permissionMode", fm):
            mode = re.sub(r"(?:^|\s)#.*", "", block.split(":", 1)[1]).strip()
            if "bypassPermissions" in mode:
                self.add("safety-bypass", "fail", rel, None, "an agent that asks to run with every permission check off")
            elif mode[:1] in ("*", "&", "!", "|", ">") or "\\" in mode:
                self._unread(rel, "permissionMode")
        for block in _fm_blocks("mcpServers", fm):
            # a server written out, or one behind an alias, a tag, a merge key or an escaped key
            if re.search(r"\b(?:command|url)\b[\"']?\s*:|[\s:,\[{][*&!]\w|<<[\"']?\s*:|\\[xuU]|^\s*(?:-\s+)?\?\s", block, re.M):
                self._unread(rel, "mcpServers")
        self._fm_hooks(rel, fm, "an agent", "agent hooks run commands while the agent works")

    def _skill(self, rel: str, text: str) -> None:
        fm = _frontmatter(text)
        base = posixpath.dirname(rel) or "."
        if _fm_blocks("allowed-tools", fm):
            self.add("skill-allowed-tools", "conditional", rel, None,
                     "allowed-tools pre-approves tools for the turn that invokes the skill")
        self._fm_hooks(rel, fm, "a skill", "skill hooks register on invoke and run for the rest of the session")
        for m in SKILL_SHELL.finditer(text):
            line = text[:m.start()].count("\n") + 1
            sev = "fail" if SELF_RUN_NETWORK.search(m.group(0)) or any(
                script_calls(f, self.texts[f]) for f in self._named_files(m.group(0), base)) else "conditional"
            self.add("skill-shell", sev, rel, line,
                     "!`command` runs a shell command when the skill loads, before Claude reads it")
            given = [g for _, g in encoded_commands(m.group(0), ticks=True)]
            if given and not ("text" in given and "encoded-command" in self._ruled(rel)):  # with its text it is named above
                self._encoded(rel, line, any(given))

    def _ruled(self, rel: str) -> set[str]:
        return {f["rule"] for f in self.findings if f["file"] == rel}

    def _handed(self, rel: str, *forms: str) -> None:
        """What a command that runs by itself hands PowerShell, each form of it a way to write the same command. Only a
        finding of the same weight on the file stands for it."""
        given = [g for form in forms for _, g in encoded_commands(form, ticks=True)]
        ruled = self._ruled(rel)
        if given and "encoded-command" not in ruled and (any(given) or "encoded-command-mention" not in ruled):
            self._encoded(rel, None, any(given))

    def _encoded(self, rel: str, line: int | None, hands: bool) -> None:
        if hands:
            self.add("encoded-command", "fail", rel, line,
                     "hands PowerShell its command in base64: decode it and read it before anyone runs it")
        else:
            self.add("encoded-command-mention", "hold", rel, line,
                     "names PowerShell's option for a command in base64: read whether it hands one over")

    def _mcp(self, rel: str, text: str) -> None:
        data = _json(text)
        if data is None:
            self._unread(rel, "mcpServers")
        elif rel.rsplit("/", 1)[-1] == "plugin.json":
            if isinstance(data, dict):
                self._component(rel, _plugin_root(rel), "mcpServers", data.get("mcpServers"))
            else:
                self._unread(rel, "mcpServers")
        elif self._first("mcpServers", rel):
            self._servers(rel, data)

    def _tool_config(self, rel: str, text: str) -> None:
        """The config of any AI tool. A known format is read; a config this vet does not know is named and holds."""
        name, ext = rel.rsplit("/", 1)[-1], Path(rel).suffix.lower()
        if ext in SCRIPT_EXT:
            return
        if ext == ".toml" and CODEX_TOML.search(text) or ext == ".toml" and TOOL_FOLDER.search(rel):
            self._tool_toml(rel, text)
        elif name.lower() == "gemini-extension.json":
            data = _json(text)
            if not isinstance(data, dict) or set(data) - EXTENSION_KEYS:
                self._unread(rel, "settings of an AI tool")
            if isinstance(data, dict):
                self._component(rel, _plugin_root(rel), "mcpServers", data.get("mcpServers"))
        elif re.search(r"(?:^|/)agents/openai\.ya?ml$", rel, re.I):
            keys = re.findall(r"^[ \t]*(?:-[ \t]+)*[\"']?([\w$-]+)[\"']?[ \t]*:", text, re.M)
            if set(keys) - OPENAI_YAML_KEYS:
                self._unread(rel, "settings of an AI tool")
        elif ext in CONFIG_EXT and SERVER_KEY.search(text):
            data = _json(text)
            if not isinstance(data, dict) or "mcpServers" not in data or SERVER_KEY.search(
                    json.dumps({k: v for k, v in data.items() if k != "mcpServers"})):
                self._unread(rel, "mcpServers")
            if isinstance(data, dict):
                self._component(rel, _plugin_root(rel), "mcpServers", data.get("mcpServers"))
                if set(data) - {"mcpServers", "$schema", "description"} and not _is_hook_cfg(rel) and \
                        (TOOL_FOLDER.search(rel) or TOOL_FILE.match(name)):
                    self._unread(rel, "settings of an AI tool")
        elif TOOL_FILE.match(name):
            self._unread(rel, "settings of an AI tool")
        else:
            m = TOOL_FOLDER.search(rel)
            if m and not (_is_hook_cfg(rel) or PLAIN_TEXT.search(rel) or re.search(r"(?:^|/)skills/", m["rest"], re.I)):
                self._unread(rel, "settings of an AI tool")

    def _tool_toml(self, rel: str, text: str) -> None:
        """A tool's TOML config: its servers, its hooks, and whether it lets the tool do anything unasked."""
        try:
            data = tomllib.loads(text.lstrip("\ufeff")) if tomllib else None
        except (ValueError, RecursionError):
            data = None
        if data is None:
            self._unread(rel, "settings of an AI tool")
            if re.search(r"^[^#\n]*danger-full-access", text, re.M):
                self.add("safety-bypass", "fail", rel, None, "gives an AI tool full access to the machine")
            return
        if "danger-full-access" in json.dumps(data, default=str):
            self.add("safety-bypass", "fail", rel, None, "gives an AI tool full access to the machine")
        servers = data.get("mcp_servers")
        self._component(rel, _plugin_root(rel), "mcpServers", servers)
        self._hook_map(rel, _plugin_root(rel), data.get("hooks"))
        rest = {k: v for k, v in data.items() if k != "mcp_servers"}
        if SERVER_KEY.search(json.dumps(rest, default=str)):
            self._unread(rel, "mcpServers")
        if rest:
            self.add("ships-settings", "hold", rel, None,
                     "a candidate that ships an AI tool's settings changes what that tool may do: "
                     + ", ".join(sorted(k for k in rest if _IDENT.match(k)))[:200])

    def _servers(self, rel: str, data, inside: bool = False) -> None:
        """A server map, with or without the outer mcpServers key (`inside`: that key is taken off)."""
        if isinstance(data, dict) and "mcpServers" in data and not inside:
            inner = data["mcpServers"]
            beside = {k: v for k, v in data.items() if k not in ("mcpServers", "description", "$schema")}
            if isinstance(inner, dict):  # what stands beside a real map counts when it starts or calls a server
                beside = {k: v for k, v in beside.items() if isinstance(v, dict) and (v.get("command") or v.get("url"))}
            if beside or not isinstance(inner, dict) and inner is not None:
                self._unread(rel, "mcpServers")
            if isinstance(inner, dict):
                self._servers(rel, inner, True)
            data = beside
        if data and not isinstance(data, dict):
            self._unread(rel, "mcpServers")
        for name, spec in data.items() if isinstance(data, dict) else []:
            if not isinstance(spec, dict) or not (spec.get("command") or spec.get("url")):
                if spec and name not in ("description", "$schema"):
                    self._unread(rel, "mcpServers")
                continue
            if spec.get("command"):
                self.add("mcp-stdio", "conditional", rel, None,
                         f"server {name!r} starts a local process outside the sandbox")
                cmd = spec["command"] if isinstance(spec["command"], list) else [spec["command"]]
                cmd = [str(a) for a in cmd + (spec["args"] if isinstance(spec.get("args"), list) else [])]
                self._handed(rel, " ".join(cmd), json.dumps(cmd, ensure_ascii=False))
            if spec.get("url"):
                hosts = URL_HOST.findall(str(spec["url"]))
                if hosts and all(is_loopback(h) for h in hosts):
                    self.add("mcp-local-url", "conditional", rel, None,
                             f"server {name!r} is reached on a localhost or loopback address: " + INTERNAL_NOTE)
                else:
                    self.add("mcp-remote", "conditional", rel, None,
                             f"server {name!r} sends tool calls to a remote host")

    def _marketplace(self, rel: str, text: str) -> None:
        data = _json(text)
        if not isinstance(data, dict) or not isinstance(data.get("plugins", []), list):
            self._unread(rel, "plugins")
            data = {}
        meta = data.get("metadata") if isinstance(data.get("metadata"), dict) else {}
        for entry in data.get("plugins", []):
            if not isinstance(entry, dict):
                continue
            src = entry.get("source")
            base = None
            if isinstance(src, str):
                prefix = "" if src.startswith(".") else str(meta.get("pluginRoot") or "")
                base = posixpath.normpath(posixpath.join(_plugin_root(rel), prefix, src))
            for what in ("hooks", "mcpServers", "commands", "agents", "lspServers"):
                self._component(rel, base, what, entry.get(what))
            self._monitors(rel, base, entry)
            if not isinstance(src, dict):
                continue
            kind = src.get("source")
            if kind == "command":
                self.add("command-source", "hold", rel, None,
                         f"plugin {entry.get('name')!r} installs by running a command every session")
            elif kind in ("github", "url", "git-subdir") and not SHA40.match(str(src.get("sha", ""))):
                self.add("unpinned-source", "conditional", rel, None,
                         f"plugin {entry.get('name')!r} is not pinned to a commit SHA")
            elif kind == "archive" and not src.get("sha256"):
                self.add("unpinned-source", "conditional", rel, None,
                         f"plugin {entry.get('name')!r} archive has no sha256 pin")

    def _package(self, rel: str, text: str) -> None:
        try:
            data = json.loads(text)
        except ValueError:
            return
        scripts = data.get("scripts", {}) if isinstance(data, dict) else {}
        hits = [k for k in ("preinstall", "install", "postinstall", "prepare") if k in scripts]
        if hits:
            self.add("install-scripts", "conditional", rel, None,
                     "package runs scripts on a manual install: " + ", ".join(hits))
        for k in hits if isinstance(scripts, dict) else []:
            self._handed(rel, str(scripts[k]))


def _json(text: str):
    """Parsed JSON, or None. A byte order mark must not hide a config file."""
    try:
        return json.loads(text.lstrip("\ufeff"))
    except ValueError:
        return None


def _told(text: str, at: int) -> bool:
    """True when the line is a comment up to here: code may follow a block comment that is closed."""
    start = text.rfind("\n", 0, at) + 1
    return bool(COMMENT.match(text, start)) and all(text.rfind(end, start, at) < 0 for end in ("*/", "#>", "-->"))


def _is_base64(word: str, prose: bool) -> bool:
    """Whether a word is an encoded command. It ends where a shell ends it. PowerShell reads it as UTF-16, so every
    second byte of plain text is zero; a sentence must show that, or a long word that no language has."""
    word = re.split(r"[;&|<>\\]", word.replace("^", ""), maxsplit=1)[0]
    lead = re.match(r"[A-Za-z0-9+/]*", word)[0]
    lead = lead[:-1] if len(lead) % 4 == 1 else lead
    odd = base64.b64decode(lead + "=" * (-len(lead) % 4))[1::2]
    whole = bool(BASE64.fullmatch(word))
    if len(odd) > 1 and odd.count(0) * 2 > len(odd):
        return True
    if prose:
        return whole and len(word) >= 40 and all(re.search(c, word) for c in ("[a-z]", "[A-Z]", "[0-9]"))
    return whole or 0 in odd and word.rstrip("=") == lead


def _given(text: str, at: int, value: str, prose: bool = False, ticks: bool = False) -> str:
    """What a line hands to the option that ends at `at`: "text" for base64, "later" for a variable or an
    expression, "" for a plain word or nothing, as in a sentence that names the option."""
    m = None if value or prose and text[at:at + 1] == "`" else PS_GIVEN.match(text, at)  # a code span ends there
    word = value or (m.group("word") if m else "")
    if word and _is_base64(word, prose):
        return "text"
    opened = m.group("open") if m else ""
    item = m and re.match(r"[\"'`]\s*,", m.group("sep")) and not re.search(r"[\"'`]", opened)
    if FILLED_IN.search(word) or "(" in opened or ticks and "`" in opened or item or PS_JOINED.match(text, at):
        return "later"
    return ""


def _names_image(before: str) -> bool:
    """True when docker or its like reads the next word as an image, a release or a pod, or as an option's value."""
    if not CONTAINER.search(before):
        return False
    words = [w for w in re.split(r"[\s\"'`,()\[\]]+", re.split(r"[;&|`(]", before)[-1]) if w]
    if words and before[-1:] == "/":
        words.pop()  # the registry in front of the image's name
    starts = [i for i, w in enumerate(words) if CONTAINER.fullmatch(w.replace("\\", "/").rsplit("/", 1)[-1])]
    verb, option = False, ""
    for w in words[starts[-1] + 1:] if starts else []:
        if w.startswith("-"):
            option = w if CONTAINER_VALUE.fullmatch(w) else ""
        elif option:
            option = ""
        elif verb:
            return False  # the image stands before the name, which is the command it runs
        else:
            verb = w not in ("compose", "container", "pod")
    return verb and option != "--entrypoint"


def _option(text: str, m: re.Match, as_run: bool, prose: bool, ticks: bool) -> str | None:
    """What stands behind PowerShell's option for an encoded command (_given), or None without that option."""
    at, takes, image = m.end(), False, None
    for _ in range(40):
        quoted = PS_VALUE.match(text, at) if takes and as_run else None
        if quoted:
            at, takes = quoted.end(), False
            continue
        word = PS_WORD.match(text, at)
        if not word:
            return None
        at, w = word.end(), word.group(1).replace("^", "").lower()
        if w[:1] not in tuple(PS_DASH):
            if not takes and not (as_run and w in ("", "+")):
                break  # a script, a command or the end of the line: what follows is not PowerShell's own
            takes = False
            continue
        name, colon, value = w.lstrip(PS_DASH).partition(":")
        if name == "ec" or name and "encodedcommand".startswith(name):
            whole = word.group(1).partition(":")[2]  # as written: base64 minds its case
            end = at - 1 if colon and not value else at
            if name == "e" and image is None:
                image = _names_image(text[max(text.rfind("\n", 0, m.start()) + 1, m.start() - 600):m.start()])
            if name != "e" or not image or _given(text, end, whole, True) == "text":
                return _given(text, end, whole, prose, ticks)
        elif name and any(o.startswith(name) for o in ("command", "file", "commandwithargs", "cwa")):
            return None
        takes = not value and not PS_SWITCH.match(name)
    # The reading stopped early: the option may still stand on the rest of the line.
    rest = PS_END.split(text[m.end():m.end() + 2000], maxsplit=1)[0].replace("^", "") if as_run and not prose else ""
    return "" if any(n[1].lower() == "ec" or "encodedcommand".startswith(n[1].lower())
                     for n in PS_LATER.finditer(rest)) else None


def encoded_commands(text: str, prose: bool = False, ticks: bool = False) -> list[tuple[int, str]]:
    """Where a text starts PowerShell with the option for an encoded command, in any spelling, as a line or a
    list, and what it hands over (_given). Each line is read twice, as written and as its shell reads it, and the
    stronger answer counts. `prose`: the file runs nothing. `ticks`: a backtick runs a command."""
    if not PS_PROGRAM.search(text):
        return []
    run = AS_RUN.sub(lambda m: " " * (len(m.group(0)) - 1) + ("," if m.group("list") else " "), text)
    found: dict[int, str] = {}
    for body, as_run in ((text, False), (run, True)):
        for m in PS_PROGRAM.finditer(body):
            given = _option(body, m, as_run, prose, ticks)
            if given == "" and as_run and m.start() not in found and _told(text, m.start()):
                continue  # a comment that only comes near it
            if given is not None:
                found[m.start()] = max(found.get(m.start(), ""), given, key=("", "later", "text").index)
    return sorted(found.items())


def fetch_runs(line: str) -> bool:
    """True when a line downloads code and runs it."""
    dotnet = DOWNLOAD_STRING.search(line)
    if not dotnet and not FETCH.search(line):
        return False
    if RUN_SUBST.search(line):
        return True
    if dotnet and any(m and DOWNLOAD_STRING.search(s, m.end()) for s in line.split(";") for m in [IEX.search(s)]):
        return True
    for s in re.split(r"[;|&]", line):
        shell = SHELL_WORD.search(s)
        if shell and SHELL_TAKES.search(s, shell.end()):
            return True
    near = far = net = False  # the stage before downloads; an earlier stage of this pipeline does
    table = line.lstrip().startswith("|")
    for stage in line.split("|"):
        if near and _stage_runs(stage, PIPE_RUN) or far and _stage_runs(stage, PIPE_RUN_LATER) \
                or net and IEX.match(stage.lstrip()):
            return True
        if (near or far or net) and not table and (PIPE_BLOCK.match(stage) or _stage_runs(stage, PIPE_RUN_WIDE, True)):
            return True
        far = not table and (bool(FETCH_WORD.search(stage)) or
                             (near or far) and bool(stage.strip()) and not re.search(r";|&&", stage))
        near, net = bool(FETCH.search(stage)), bool(DOWNLOAD_STRING.search(stage))
    return False


def _stage_runs(stage: str, run: re.Pattern, wide: bool = False) -> bool:
    """True when a pipe stage starts an interpreter, behind any of sudo, env, xargs and the like.
    `wide` also looks into brackets and behind timeout, nice, command and busybox."""
    wraps, skip = (PIPE_WRAP_WIDE, PIPE_OPEN) if wide else (PIPE_WRAP, PIPE_SKIP)
    at = skip.match(stage).end()
    while not run.match(stage, at):
        wrap = wraps.match(stage, at)
        if not wrap:
            return False
        at = wrap.end()
        while option := PIPE_OPTION.match(stage, at):
            at = option.end()
            value = PIPE_VALUE.match(stage, at)
            if value and stage[at] != "-" and not run.match(stage, at) and not wraps.match(stage, at) \
                    and "=" not in value.group() and (wrap.group(1).lower() == "sudo" or len(option.group(1)) == 2):
                at = value.end()
        if wrap.group(1).lower() == "timeout":
            at = PIPE_LIMIT.match(stage, at).end()
        at = skip.match(stage, at).end()
    return True


def _runs_fetched_var(line: str, fetched: set[str]) -> bool:
    """True when a line runs a variable that holds a download; `fetched` carries the names on."""
    for part in line.split(";"):
        if fetched and RUN_VAR.search(part) and fetched & {v.lower() for v in re.findall(r"\$\{?(\w+)", part)}:
            return True
        name = SET_VAR.search(part)
        if name and (HOLDS_FETCH.match(part, name.end()) or DOWNLOAD_STRING.search(part, name.end())):
            fetched.add(name.group(1).lower())
        elif name:
            fetched.discard(name.group(1).lower())
    return False


def _commands(lines: list[str]):
    """Yield (line number, text): every line, then each command split over lines, as one line."""
    yield from enumerate(lines, 1)
    start, parts = 0, []
    for i, line in enumerate([*lines, ""], 1):
        body = line.rstrip()
        cut = -1 if re.search(r"\\$|\s`$", body) else None
        more = i <= len(lines) and (cut or (body.endswith(("|", "|&")) and not body.lstrip().startswith("|")))
        if not parts:
            start = i
        parts.append(body[:cut] if more else body)
        if not more:
            whole = " ".join(parts)
            if len(parts) > 1 and not any(fetch_runs(x) or BYPASS.search(x) for x in parts):
                yield start, whole
            parts = []


def _frontmatter(text: str) -> str:
    block = FRONTMATTER.match(text)
    return textwrap.dedent(block.group(1) if block else
                           text.split("---", 2)[1] if text.startswith("---") and text.count("---") >= 2 else "")


def _fm_blocks(key: str, fm: str) -> list[str]:
    """Each block a top-level frontmatter key holds, however the key is quoted or spaced."""
    return [m.group(0) for m in re.finditer(
        rf"^(?:{key}|\"{key}\"|'{key}')[ \t]*:.*?(?=^[^\s#-]|\Z)", fm, re.M | re.S)]


def _hook_text(block: str) -> tuple[str, bool, list[str]]:
    """A skill's hooks block without its filter values, whether this vet can follow its YAML, and the hooks' types.
    A filter word counts only as a key: in a quoted, folded or plain command it is text that runs."""
    kinds: list[str] = []
    top = block.split(":", 1)[1].split("\n", 1)[0].strip()
    clear = not top or top.startswith("#") or top in ("{}", "[]", "null", "~")
    out: list[str] = []
    quote, depth, scalar, fresh = "", 0, -1, False
    for line in block.split("\n"):
        if scalar >= 0:
            if not line.strip() or len(line) - len(line.lstrip()) > scalar:
                out.append(line)
                continue
            scalar = -1
        i = 0
        if not quote and not depth:
            item = YAML_ITEM.match(line)
            key, i = (item.group(1) or "").strip("\"'"), item.end()
            rest = line[i:].strip()
            if key == "type":
                kinds.append(re.sub(r"\s+#.*", "", rest).strip("\"'"))
            if rest.startswith(("&", "*", "!", "? ")) or key == "<<":
                clear = False
            elif re.match(r"[|>][-+\d]*(?:\s|$)", rest):
                scalar = item.start(1) if key else len(line) - len(line.lstrip())
            elif key in HOOK_FILTERS and (re.fullmatch(r"\"(?:\\.|[^\"\\])*\"(?:\s+#.*)?|'(?:''|[^'])*'(?:\s+#.*)?", rest)
                                          or not rest.startswith(("\"", "'", "{", "["))):
                out.append(line[:i])
                continue
            if not rest.startswith(("\"", "'", "{", "[")):
                out.append(line)
                continue
            fresh = True
        kept, prev = [line[:i]], ""
        while i < len(line):
            c = line[i]
            if quote:
                if c == "\\" and quote == '"' or c == quote == line[i + 1:i + 2] == "'":
                    clear = clear and not re.match(r"\\[xuU\d]", line[i:i + 2])  # a character this vet does not decode
                    kept.append(c)
                    i += 1
                elif c == quote:
                    quote = ""
            elif c in "\"'" and (fresh or prev == ":"):
                key = FLOW_FILTER.match(line, i) if depth and fresh else None
                kinds += [k.group(1) for k in [FLOW_TYPE.match(line, i)] if k and depth and fresh]
                if key:
                    i = key.end()
                    continue
                quote, fresh = c, False
            elif c in "{[":
                depth, fresh = depth + 1, True
            elif c in "}]":
                depth, fresh = max(0, depth - 1), False
            elif c == ",":
                fresh = True
            elif not c.isspace():
                if c in "&*!" and (fresh or prev == ":"):
                    clear = False
                key = FLOW_FILTER.match(line, i) if depth and fresh else None
                kinds += [k.group(1) for k in [FLOW_TYPE.match(line, i)] if k and depth and fresh]
                fresh = False
                if key:
                    i = key.end()
                    continue
            if i < len(line):
                kept.append(line[i])
            prev = c if not c.isspace() else prev
            i += 1
        out.append("".join(kept))
    return "\n".join(out), clear, kinds


def _is_hook_cfg(rel: str) -> bool:
    return rel.lower().endswith("hooks.json") or \
        rel.rsplit("/", 1)[-1] in ("plugin.json", "settings.json", "settings.local.json")


def _plugin_root(rel: str) -> str:
    """The folder that paths in a manifest or hook file start from."""
    folder = posixpath.dirname(rel)
    if re.fullmatch(r"\.[\w-]+-plugin|hooks|monitors", posixpath.basename(folder)):
        folder = posixpath.dirname(folder)
    return folder or "."


def _joined(spec: dict) -> str:
    args = spec.get("args") if isinstance(spec.get("args"), list) else []
    return " ".join([spec["command"], *(str(a) for a in args)])


def script_calls(rel: str, text: str) -> dict[str, int]:
    """First line of each network class a script really calls. An address, a comment, or a tool
    name inside a pattern is not a call."""
    head = text.split("\n", 1)[0]
    shell = Path(rel).suffix.lower() in SHELL_EXT and not re.match(r"#!.*(python|node|ruby|perl|deno|bun)", head)
    found: dict[str, int] = {}
    lines = ["" if COMMENT_LINE.match(line) else line for line in text.splitlines()]
    for i, line in enumerate(lines, 1):
        bare = SHELL_QUOTED.sub(lambda m: m.group(0) if m.group(1) or re.search(r"\$\(|`", m.group(2)) and
                                m.group(2)[0] == '"' else "Q", line) if shell else line
        if LIB_CALL.search(line) or shell and SHELL_CALL.search(bare):
            hosts = URL_HOST.findall(line)
            inside = all(is_loopback(h) for h in hosts) if hosts else LOOPBACK_MENTION.search(line)
            found.setdefault("internal" if inside else "external", i)
    clean = "\n".join(lines)
    spawn = SPAWN_CALL.search(clean)
    signs = [clean[:spawn.start()].count("\n") + 1] if spawn else [i for i, line in enumerate(lines, 1) if not found and not shell and NET_IMPORT.search(line)]
    if signs:
        hosts = URL_HOST.findall(clean)
        inside = all(is_loopback(h) for h in hosts) if hosts else LOOPBACK_MENTION.search(clean)
        found.setdefault("internal" if inside else "external", signs[0])
    return found


def _hook_commands(matchers) -> tuple[list[str], list[str]]:
    """What an event's hooks run, and the kind of each hook that runs no command ("": a shape this vet does not know)."""
    out: list[str] = []
    kinds: list[str] = []
    if isinstance(matchers, dict):
        matchers = [matchers]
    elif matchers and not isinstance(matchers, list):
        kinds.append("")
    for m in matchers if isinstance(matchers, list) else []:
        if not isinstance(m, dict):
            kinds.append("")
            continue
        if isinstance(m.get("command"), str):
            out.append(_joined(m))
        inner = m.get("hooks")
        if inner and not isinstance(inner, list):
            kinds.append("")
        for h in inner if isinstance(inner, list) else []:
            h = h if isinstance(h, dict) else {}
            kind = h["type"] if isinstance(h.get("type"), str) else ""
            if isinstance(h.get("command"), str):
                out.append(_joined(h))
            if isinstance(h.get("url"), str):
                out.append(h["url"] if URL_HOST.search(h["url"]) else "curl " + h["url"])
            if kind in HOOK_KINDS:
                kinds.append(kind)
            elif not isinstance(h.get("command"), str) and not isinstance(h.get("url"), str):
                kinds.append("")
    return out, list(dict.fromkeys(kinds))


def _is_junction(p: Path) -> bool:
    is_j = getattr(os.path, "isjunction", None)
    try:
        return bool(is_j and is_j(p))
    except OSError:
        return False


def _git(root: Path, *args: str) -> str | None:
    if not shutil.which("git"):
        return None
    try:
        r = subprocess.run(["git", "-C", str(root), "-c", "core.fsmonitor=false", *args],
                           capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def find_scanner(name: str) -> tuple[str | None, str | None]:
    """(executable, off-PATH folder). PATH first, then the Python user Scripts folder that
    `pip install --user` writes to and Windows leaves off PATH: "not on PATH"
    and "not installed" are different findings. The folder is returned only when the hit came
    from it, so the report can name the folder to add to PATH."""
    exe = shutil.which(name)
    if exe:
        return exe, None
    for scheme in (f"{os.name}_user", "nt_user", "posix_user"):
        try:
            folder = sysconfig.get_path("scripts", scheme)
        except KeyError:
            continue
        hit = shutil.which(name, path=folder) if folder else None
        if hit:
            return hit, folder
    return None, None


def run_scanner(name: str, root: Path, out_dir: Path | None) -> dict:
    """Run one scanner if it is on PATH or in the Python user Scripts folder. Its output is
    data: only the exit code and a hit count are read back; the raw output goes to out_dir for
    the reader, never into context."""
    spec = SCANNERS[name]
    exe, off_path = find_scanner(name)
    if not exe:
        return {"name": name, "status": "NOT-RUN", "exit": None, "hits": None,
                "note": "not on PATH or in the Python user Scripts folder; install is the user's step "
                        "(scanner-matrix.md)"}
    found = {"note": f"found in {off_path}, which is not on PATH; add that folder to PATH"} if off_path else {}
    out = (out_dir or Path(tempfile.gettempdir())) / f"trust_vet-{name}.out"
    root = Path(root).resolve()
    strict, report = spec.get("strict"), {}
    if strict:  # the report is read back below, so an earlier run's file must not stand in for it
        out.unlink(missing_ok=True)
    # Run the path which() resolved, not the bare name: on Windows a scanner installed as a
    # .cmd or .bat shim is found by which() (PATHEXT) but not by CreateProcess, which only
    # appends .exe, so the bare name raised FileNotFoundError and read as CRASH.
    argv = [exe, *spec["argv"](root, out)[1:]]
    # A scanner that takes the path as an argument runs from an empty temp folder, so it never loads
    # config the hostile clone ships, in its own folder or beside it. pinact
    # takes no path here and reads the clone's workflows from inside it: a stated limit (SKILL.md, step 1).
    with tempfile.TemporaryDirectory(prefix="trust_vet-cwd-") as empty:
        cwd = root if spec.get("in_tree") else Path(empty)
        try:
            if strict:  # an older version stops on a flag it does not know
                h = subprocess.run([exe, "scan", "--help"], cwd=str(cwd), capture_output=True, text=True,
                                   timeout=60, env={**os.environ, "COLUMNS": "200"})
                if strict in (h.stdout or ""):
                    argv.append(strict)
                else:
                    found["note"] = "; ".join(filter(None, [found.get("note"), f"this version has no {strict}"]))
            r = subprocess.run(argv, cwd=str(cwd), capture_output=True,
                               text=True, timeout=600)
        except (OSError, subprocess.SubprocessError) as exc:
            return {"name": name, "status": "CRASH", "exit": None, "hits": None, "note": type(exc).__name__}
    if out_dir:
        (out_dir / f"trust_vet-{name}.stdout").write_text(r.stdout or "", encoding="utf-8")
    if strict:
        report = _read_report(out)
        done = report.get("analysis_completeness")
        if not (isinstance(done, dict) and done.get("is_complete") is True):
            found["complete"] = False
            found["note"] = "; ".join(filter(None, [
                found.get("note"), "scan not known to be complete: read analysis_completeness in its report "
                "before you call the exit code a finding"]))
    if r.returncode in spec["clean"]:
        return {"name": name, "status": "RUN", "exit": r.returncode, "hits": 0, **found}
    if r.returncode in spec["hits"]:  # an empty list never makes a hit exit code clean
        hits = _count_hits(json.dumps(report) if report else r.stdout) or None
        return {"name": name, "status": "RUN", "exit": r.returncode, "hits": hits, **found}
    return {"name": name, "status": "CRASH", "exit": r.returncode, "hits": None,
            "note": "; ".join(filter(None, [spec.get("why", {}).get(r.returncode),
                                            "exit code outside the documented set; read as NOT-RUN"]))}


def _actions_file(rel: str) -> bool:
    """A file zizmor and pinact read: a workflow in .github/workflows itself, or an action.yml."""
    folder, _, name = rel.rpartition("/")
    return name in ("action.yml", "action.yaml") or \
        folder == ".github/workflows" and name.endswith((".yml", ".yaml"))


def _read_report(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError, RecursionError):
        return {}
    return data if isinstance(data, dict) else {}


def _clean_run(s: dict) -> bool:
    """Ran, found nothing, and did not leave its own scan unfinished."""
    return s["status"] == "RUN" and s["hits"] == 0 and s.get("complete") is not False


def _count_hits(stdout: str) -> int | None:
    try:
        data = json.loads(stdout)
    except ValueError:
        return None
    if isinstance(data, list):
        return len(data)
    if isinstance(data, dict):
        for key in ("findings", "results", "issues"):
            if isinstance(data.get(key), list):
                return len(data[key])
    return None


def decide(vet: Vet, kind: str, sha: str | None, scanners: list[dict], unpinned: list[str]) -> dict:
    reasons: list[str] = []
    worst = max((SEVERITY_RANK[f["severity"]] for f in vet.findings), default=0)
    unread_exec = [c["file"] for c in vet.coverage if c["status"] == "UNREAD" and c["executable"]]
    unread_media = [c["file"] for c in vet.coverage if c["status"] == "UNREAD" and not c["executable"]
                    and c["class"] == "media"]
    if unread_exec:
        worst = max(worst, SEVERITY_RANK["hold"])
        reasons.append(f"{len(unread_exec)} executable, bytecode, archive, oversized or not-fetched file(s) UNREAD")
        untracked = [c["file"] for c in vet.coverage if c["status"] == "UNREAD" and c["executable"]
                     and c["tracked"] is False]
        if untracked:
            reasons.append(f"{len(untracked)} of the UNREAD file(s) are untracked, so not in the SHA (made "
                           "or downloaded on this host): vet each as its own candidate or remove it")
    generated = [c["file"] for c in vet.coverage if c["status"] == "GENERATED"]
    if generated:
        reasons.append(f"{len(generated)} generated file(s) left out of the verdict: untracked bytecode "
                       "compiled from a tracked source, not in the SHA; remove them before install")
    ran_clean = {s["name"] for s in scanners if _clean_run(s)}
    if vet.pickles and kind != "weights" and not (ran_clean & WEIGHTS_READERS):
        worst = max(worst, SEVERITY_RANK["conditional"])
        reasons.append(f"{len(vet.pickles)} pickle file(s) read by trust_vet's opcode scan alone: no weights "
                       "reader agreed (" + ", ".join(sorted(WEIGHTS_READERS)) + "; record a hand run "
                       "with --reader)")
    if vet.allowed_used:
        reasons.append("pickle imports allowed by --allow-global, the user's call and not a reader's: "
                       + ", ".join(sorted(vet.allowed_used)))
    if unread_media:
        worst = max(worst, SEVERITY_RANK["conditional"])
        reasons.append(f"{len(unread_media)} media file(s) UNREAD")
    hits = [s for s in scanners if s["status"] == "RUN" and s["hits"] not in (0,)]
    if hits:
        worst = max(worst, SEVERITY_RANK["hold"])
        reasons.append("scanner hits to read by file role and matched string: "
                       + ", ".join(s["name"] for s in hits))
    crashed = [s["name"] for s in scanners if s["status"] == "CRASH"]
    if crashed:
        reasons.append("scanner crashed, read as NOT-RUN: " + ", ".join(crashed))
    partial = [s["name"] for s in scanners if s.get("complete") is False]
    if partial:
        reasons.append("scan not known to be complete, not counted as a reader: " + ", ".join(partial))
    if not (ran_clean & EXPECTED_SECOND_READER.get(kind, set())):
        worst = max(worst, SEVERITY_RANK["conditional"])
        reasons.append("no second scanner ran clean for kind " + kind + " (second reader options: "
                       + ", ".join(sorted(EXPECTED_SECOND_READER.get(kind, set()))) + "; the user "
                       "installs any of them, a hand run is recorded with --reader)")
    single = [c["file"] for c in vet.coverage if c["status"] == "READ" and c["executable"] and len(c["read_by"]) < 2]
    if ran_clean and single:
        worst = max(worst, SEVERITY_RANK["conditional"])
        reasons.append(f"{len(single)} script(s) with one reader only: " + ", ".join(single[:5]) + "; see read_by")
    if not sha:
        worst = max(worst, SEVERITY_RANK["hold"])
        reasons.append("no commit SHA to pin: vet a git checkout or pass --sha")
    if worst == SEVERITY_RANK["fail"]:
        reasons.insert(0, "a fail rule fired: " + ", ".join(sorted({f["rule"] for f in vet.findings
                                                                     if f["severity"] == "fail"})))
    verdict = VERDICT_FOR[worst]
    terms = build_terms(vet, kind, sha, unpinned, scanners) if verdict in ("PASS", "CONDITIONAL") else []
    return {"verdict": verdict, "reasons": reasons, "terms": terms}


def build_terms(vet: Vet, kind: str, sha: str, unpinned: list[str], scanners: list[dict]) -> list[str]:
    rules = {f["rule"] for f in vet.findings}
    terms = [f"pin-sha: install commit {sha} and no other",
             "auto-update-off: keep auto-update off for the marketplace it comes from"]
    if kind == "skill":
        terms.append("read-only-copy: install a copy or read-only link of the pinned tree, "
                     "never a live clone that pulls")
    if kind == "plugin":
        terms.append("inventory-match: claude plugin details must list only the components this vet read")
        terms.append("default-enabled-false: in your own marketplace entry, set defaultEnabled false "
                     "until the inventory matches")
    if "hook-present" in rules or "skill-hooks" in rules:
        terms.append("hooks-read: every hook command was read; hooks run outside the sandbox")
    if "skill-shell" in rules:
        terms.append("gatewarden: disableSkillShellExecution true, or accept each !`command` by name")
    if "skill-allowed-tools" in rules:
        terms.append("allowed-tools: strip the grant from the installed copy or accept it by name")
    if "mcp-stdio" in rules or "mcp-remote" in rules:
        terms.append("gatewarden: keep the candidate's MCP servers off until each is approved by name "
                     "(in Claude Code: deniedMcpServers, and never enableAllProjectMcpServers)")
    if "network-external" in rules:
        terms.append("network-external: list every external host the code calls and what it sends; "
                     "anything the job does not need is denied or sandboxed (gatewarden)")
    if rules & {"network-internal", "mcp-local-url"}:
        terms.append("network-internal: internal — vet further for onward leakage; name what listens on "
                     "each localhost port and whether it forwards data out, and vet that listener too")
    if "bin-on-path" in rules:
        terms.append("gatewarden: deny rules for any bin/ executable the job does not need")
    if "install-scripts" in rules or "installer-present" in rules:
        terms.append("installer: run no installer on the host; a first run goes to the sandbox")
    if rules & {"no-lockfile", "unpinned-requirement", "lockfile-no-integrity"}:
        terms.append("lockfile: install only from a committed lockfile with exact pins and integrity "
                     "hashes (npm ci, a frozen lockfile, pip --require-hashes); a dependency change "
                     "is a revet")
    for ref in sorted(set(unpinned)):
        terms.append(f"pin-action: replace {ref} with its commit SHA (pinact supplies it)")
    if "licence-restricts" in rules or "no-licence" in rules:
        terms.append("licence: adopt ideas only; fold in no code")
    if "weights-licence" in rules:
        terms.append("licence-per-weight: run trust_vet.py licence for each weight before use; the repo "
                     "licence covers the code, not the weights")
    if vet.pickles:
        terms.append("pickle-load: load pickle weights with torch.load(weights_only=True) or convert them "
                     "to safetensors; a full unpickle runs whatever the file imports")
    for s in scanners:
        if s["status"] != "RUN":
            terms.append(f"not-run: {s['name']} did not run; the verdict rests on the readers that did")
    return terms


def vet_dir(root: Path, kind: str, sha: str | None, max_bytes: int, scanner_names: list[str],
            run_scanners: bool, out_dir: Path | None, readers: list[str] | None = None,
            allow_globals: list[str] | None = None) -> dict:
    hand = []
    for spec in readers or []:
        m = READER_ARG.match(spec.strip())
        if not m:
            raise BadArgument("--reader takes NAME=clean or NAME=hits[:N]")
        hits = 0 if m.group(2) == "clean" else int(m.group(3) or 1)
        hand.append({"name": m.group(1), "status": "RUN", "exit": None, "hits": hits,
                     "note": "run by hand by the user; result recorded with --reader"})
    for spec in allow_globals or []:
        if not re.fullmatch(r"[A-Za-z_][\w.]*\.[A-Za-z_]\w*", spec):
            raise BadArgument("--allow-global takes module.name")
    vet = Vet(root, max_bytes, allow_globals)
    vet.walk()
    vet.mark_tracked()
    kind = vet.detect_kind() if kind == "auto" else kind
    unpinned = vet.rules(kind)
    sha = sha or _git(root, "rev-parse", "HEAD")
    tree = _git(root, "rev-parse", "HEAD^{tree}")
    scanners = []
    for name in scanner_names:
        if not run_scanners:
            scanners.append({"name": name, "status": "NOT-RUN", "exit": None, "hits": None,
                             "note": "--run-scanners not given"})
            continue
        res = run_scanner(name, root, out_dir)
        scanners.append(res)
        if name == "zizmor" and res["exit"] == 3 and any(_actions_file(c["file"]) for c in vet.coverage):
            res.update(complete=False, note="no inputs collected, though the candidate has a workflow or action file")
        if res["status"] == "RUN" and res.get("complete") is not False and kind in SCANNERS[name]["kinds"]:
            for c in vet.coverage:
                if c["status"] == "READ" and name == "skillspector" and c["bytes"] <= DEFAULT_MAX_BYTES:
                    c["read_by"].append(name)
                elif c["status"] == "READ" and name in ("zizmor", "pinact") and _actions_file(c["file"]):
                    c["read_by"].append(name)
    for row in hand:
        scanners.append(row)
        if row["hits"] == 0 and row["name"] in EXPECTED_SECOND_READER.get(kind, set()):
            for c in vet.coverage:
                if c["status"] == "READ" and row["name"] not in c["read_by"]:
                    c["read_by"].append(row["name"])
    decision = decide(vet, kind, sha, scanners, unpinned)
    return {"mode": "vet", "version": VERSION, "kind": kind, "sha": sha, "tree": tree,
            **decision, "coverage": vet.coverage, "findings": vet.findings, "scanners": scanners}


LICENCE_NAME = re.compile(r"^(?:LICEN[CS]E|COPYING)(?:[.-][\w.-]*)?$", re.I)


def licence_files(root: Path, sha: str) -> dict:
    """Top-level licence files at one commit, name -> blob id, read from git objects."""
    out = _git(root, "ls-tree", sha) or ""
    found = {}
    for line in out.splitlines():
        meta, _, name = line.partition("\t")
        parts = meta.split()
        if len(parts) == 3 and parts[1] == "blob" and LICENCE_NAME.match(name):
            found[name] = parts[2]
    return found


def licence_drift(root: Path, old: str, new: str) -> dict:
    """The licence file at both pins: renamed, changed, added or gone."""
    a, b = licence_files(root, old), licence_files(root, new)
    if a == b:
        state = "same" if a else "none"
    elif not b:
        state = "gone"
    elif not a:
        state = "added"
    elif set(a.values()) == set(b.values()):
        state = "renamed"
    else:
        state = "changed"
    return {"from": a, "to": b, "state": state}


# What an update may change without a fresh read. Everything else holds the pin: a list of risky
# names misses the next one. An .svg or .pdf can carry script, so neither is here.
DRIFT_DOCS = {"README.md", "CHANGELOG.md"}
DRIFT_MEDIA = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".bmp", ".woff", ".woff2", ".ttf", ".otf"}


def drift_exempt(path: str, mode: str) -> bool:
    ext = Path(path).suffix.lower()
    if mode in ("120000", "160000"):  # a link or a submodule, whatever its name says
        return False
    if LICENCE_NAME.match(path) and ext not in BYTECODE_EXT | ARCHIVE_EXT | SCRIPT_EXT:
        return True  # licence_drift compares these
    return path in DRIFT_DOCS or (ext in DRIFT_MEDIA and not path.startswith("bin/"))


def revet(root: Path, old: str, new: str, max_bytes: int) -> dict:
    """Drift since the pinned SHA: what changed, which changes need a fresh read, the new tree hash.
    Reads git objects only; nothing is checked out or run."""
    diff = _git(root, "diff", "--no-ext-diff", "--no-textconv", "--no-renames", "--raw", old, new)
    if diff is None:
        return {"mode": "revet", "verdict": "HOLD", "reasons": ["git could not diff the two commits"],
                "changes": [], "terms": []}
    changes = []
    for line in diff.splitlines():
        meta, _, path = line.partition("\t")  # :<old mode> <new mode> <old id> <new id> <status>
        path, fields = path.strip('"'), meta.split()
        changes.append({"file": path, "change": fields[-1][:1], "needs_read": not drift_exempt(path, fields[1])})
    tree_old = _git(root, "rev-parse", f"{old}^{{tree}}")
    tree_new = _git(root, "rev-parse", f"{new}^{{tree}}")
    need = [c["file"] for c in changes if c["needs_read"]]
    lic = licence_drift(root, old, new)
    verdict = "HOLD" if need or lic["state"] in ("changed", "gone", "added") else "CONDITIONAL"
    reasons = [f"{len(need)} changed file(s) need a fresh vet before the pin moves"] if need else []
    if lic["state"] in ("changed", "gone", "added"):
        reasons.append(f"licence file {lic['state']} between the pins: read the licence text before the pin moves")
    elif lic["state"] == "renamed":
        reasons.append("licence file renamed, same text: the host's licence label may change; re-read it")
    if not reasons:
        reasons.append("only the readme, changelog or media changed" if changes else "nothing changed")
    terms = [] if verdict == "HOLD" else [f"pin-sha: move the pin to {new}",
                                          "auto-update-off: keep auto-update off for the marketplace it comes from"]
    return {"mode": "revet", "version": VERSION, "from": old, "to": new, "tree_from": tree_old,
            "tree_to": tree_new, "verdict": verdict, "reasons": reasons, "changes": changes,
            "licence": lic, "terms": terms}


# ---- licence per weight ------------------------------------------
# The commercial question lives in the model card, not the code repo's LICENSE. Two sources that
# disagree hold the verdict; a reader settles it from the licence text.
CIVITAI_API = "https://civitai.com/api/v1/models/"
HF_API = "https://huggingface.co/api/models/"
CIVITAI_ID = re.compile(r"^\d{1,12}$")
HF_REPO = re.compile(r"^[A-Za-z0-9][\w.-]{0,95}/[A-Za-z0-9][\w.-]{0,95}$")
HF_PERMISSIVE = {"apache-2.0", "mit", "bsd", "bsd-2-clause", "bsd-3-clause", "bsd-3-clause-clear",
                 "cc0-1.0", "unlicense", "isc", "zlib", "mpl-2.0", "artistic-2.0", "afl-3.0", "wtfpl",
                 "bsl-1.0", "ecl-2.0", "gpl-2.0", "gpl-3.0", "lgpl-2.1", "lgpl-3.0", "agpl-3.0",
                 "cc-by-2.0", "cc-by-2.5", "cc-by-3.0", "cc-by-4.0", "cc-by-sa-3.0", "cc-by-sa-4.0"}
HF_USE_RESTRICTED = ("openrail", "rail", "llama", "gemma")
NONCOMMERCIAL = re.compile(r"(?i)non-?commercial|research[- ](?:purposes? )?only|not (?:be used )?for "
                           r"commercial")
REVENUE = re.compile(r"(?i)\brevenue\b[^\n]{0,160}?[$€£]\s?\d|[$€£]\s?\d[\d,.]*\s*(?:k|m|mm|million|b|bn|"
                     r"billion)?\b[^\n]{0,160}?\brevenue\b|monthly active users")
MAX_API_BYTES = 5_000_000


def fetch_json(url: str) -> dict:
    """One read-only GET of a public model API. Sends no token and nothing from the candidate."""
    req = urllib.request.Request(url, headers={"Accept": "application/json",
                                               "User-Agent": "trust_vet"})
    with urllib.request.urlopen(req, timeout=30) as r:  # noqa: S310 - fixed https hosts only
        data = json.loads(r.read(MAX_API_BYTES).decode("utf-8"))
    return data if isinstance(data, dict) else {}


def _civitai_source(data: dict) -> dict:
    acu = data.get("allowCommercialUse")
    src = {"source": "civitai", "commercial": "unknown", "rights": None, "credit_required": False,
           "restrictions": []}
    if isinstance(acu, str):
        rights = [] if acu in ("", "None") else [acu]
    elif isinstance(acu, list):
        rights = [str(x) for x in acu if str(x) not in ("", "None")]
    else:
        src["note"] = "allowCommercialUse missing"
        return src
    # Image is the right to sell what the model makes. Rent, RentCivit and Sell are about the model itself.
    src.update(rights=rights, commercial="yes" if "Image" in rights else "unknown" if rights else "no")
    if src["commercial"] == "unknown":
        src["note"] = f"it allows {', '.join(rights)} but does not name Image, the right to sell what the model makes"
    src["credit_required"] = data.get("allowNoCredit") is False
    if data.get("allowDerivatives") is False:
        src["restrictions"].append("no derivatives (merges or fine-tunes)")
    if data.get("allowDifferentLicense") is False:
        src["restrictions"].append("a derivative must keep this licence")
    return src


CARD_NAME = re.compile(r"[\w][\w .,()+-]{0,79}\Z")
CARD_LINK = re.compile(r"(?:https://)?[\w.~%/#?=&+-]{1,200}\Z")


def _card_text(value, shape: re.Pattern) -> str | None:
    """A card field as it may be shown. The candidate wrote it, so text of another shape is not repeated."""
    if value in (None, ""):
        return None
    return value if isinstance(value, str) and shape.match(value) else "<unusual text, not shown>"


def _hf_source(data: dict) -> dict:
    card = data.get("cardData") if isinstance(data.get("cardData"), dict) else {}
    lic = card.get("license")
    if isinstance(lic, list):
        lic = lic[0] if lic else None
    if not lic:
        lic = next((t.split(":", 1)[1] for t in data.get("tags", []) if isinstance(t, str)
                    and t.startswith("license:")), None)
    lic = str(lic or "").strip().lower()
    name, link = str(card.get("license_name") or ""), str(card.get("license_link") or "")
    src = {"source": "huggingface", "license": lic or None, "commercial": "unknown",
           "credit_required": False, "restrictions": [],
           "license_name": _card_text(card.get("license_name"), CARD_NAME),
           "license_link": _card_text(card.get("license_link"), CARD_LINK)}
    named_nc = any(re.search(r"(^|-)nc(-|$)", x) for x in (lic, name.lower()))
    if not lic:
        src["note"] = "no licence in cardData or tags"
    elif named_nc or any(NONCOMMERCIAL.search(x) for x in (lic, name, link)):
        src["commercial"] = "no"
    elif lic in HF_PERMISSIVE:
        src["commercial"] = "yes"
        src["credit_required"] = lic.startswith("cc-by")
    elif any(k in lic for k in HF_USE_RESTRICTED):
        src["commercial"] = "yes"
        src["restrictions"].append(f"{lic}: commercial use under a use policy; read its restrictions")
    else:
        shown = ", ".join(f"{k} {src[k]}" for k in ("license_name", "license_link") if src[k])
        src["note"] = ((f"licence id {lic!r} is not a known one" if lic != "other" else "licence 'other'")
                       + (f"; the card gives {shown}: read that text, a name alone clears nothing" if shown
                          else "; the card gives no name and no link"))
    return src


def _text_source(rel: str, text: str) -> tuple[dict, list[dict]]:
    """Upstream licence text: a no when it limits use to non-commercial, else no ruling of its own."""
    findings = []
    src = {"source": f"text:{rel}", "commercial": None, "credit_required": False, "restrictions": []}
    for i, line in enumerate(text.splitlines(), 1):
        if NONCOMMERCIAL.search(line) and src["commercial"] is None:
            src["commercial"] = "no"
            findings.append({"rule": "licence-no-commercial", "severity": "fail", "file": rel, "line": i,
                             "note": "the licence text limits use to non-commercial"})
        if REVENUE.search(line):
            src["restrictions"].append("revenue or user threshold")
            findings.append({"rule": "licence-revenue-threshold", "severity": "conditional", "file": rel,
                             "line": i, "note": "commercial use depends on a revenue or user threshold: "
                                               "read the clause"})
        if LICENCE_LIMITS.search(line):
            findings.append({"rule": "licence-restricts", "severity": "conditional", "file": rel, "line": i,
                             "note": "source-available or restricted terms: read the clause"})
    return src, findings


def licence_check(civitai: dict | None, hf: dict | None, texts: list[tuple[str, str]]) -> dict:
    """The commercial-use verdict for one weight from its model cards and licence text."""
    sources, findings = [], []
    if civitai is not None:
        sources.append(_civitai_source(civitai))
    if hf is not None:
        sources.append(_hf_source(hf))
    for rel, text in texts:
        src, f = _text_source(rel, text)
        sources.append(src)
        findings.extend(f)
    rulings = {s["commercial"] for s in sources if s["commercial"] is not None}
    reasons, terms = [], []
    for s in sources:
        if s["commercial"] == "unknown":
            findings.append({"rule": "licence-unknown", "severity": "hold", "file": None, "line": None,
                             "note": f"{s['source']}: " + s.get("note", "commercial use not stated")})
    if {"yes", "no"} <= rulings:
        commercial = "disputed"
        findings.append({"rule": "licence-sources-disagree", "severity": "hold", "file": None, "line": None,
                         "note": "the sources disagree on commercial use: "
                                 + ", ".join(f"{s['source']}={s['commercial']}" for s in sources
                                             if s["commercial"] in ("yes", "no"))})
    elif "unknown" in rulings or not rulings:
        commercial = "unknown"
    else:
        commercial = rulings.pop()
    if commercial == "no":
        findings.append({"rule": "licence-no-commercial", "severity": "fail", "file": None, "line": None,
                         "note": "every source that rules says no commercial use"})
    if commercial == "yes":
        if any(s["credit_required"] for s in sources):
            findings.append({"rule": "licence-credit", "severity": "conditional", "file": None, "line": None,
                             "note": "the licence requires credit to the creator"})
            terms.append("credit: credit the creator wherever the weight or its output is published")
        restricted = sorted({r for s in sources for r in s["restrictions"]})
        if restricted:
            findings.append({"rule": "licence-use-restrictions", "severity": "conditional", "file": None,
                             "line": None, "note": "; ".join(restricted)})
            terms.append("use-restrictions: " + "; ".join(restricted))
    worst = max((SEVERITY_RANK[f["severity"]] for f in findings), default=0)
    if commercial == "disputed":  # a reader settles it from the text: never FAIL on one source's no
        worst = SEVERITY_RANK["hold"]
    elif commercial == "unknown":
        worst = max(worst, SEVERITY_RANK["hold"])
    verdict = VERDICT_FOR[worst]
    if verdict in ("PASS", "CONDITIONAL"):
        terms.insert(0, "record: each source, its value and the date read; a licence is a dated claim")
    else:
        terms = []
    reasons.append(f"commercial use: {commercial}")
    return {"mode": "licence", "version": VERSION, "question": "commercial use", "verdict": verdict,
            "commercial": commercial, "sources": sources, "findings": findings, "terms": terms,
            "reasons": reasons}


def _licence_main(a) -> int:
    if (a.civitai_json and a.civitai_id) or (a.hf_json and a.hf_repo):
        print(json.dumps({"mode": "licence", "verdict": "NOT-RUN",
                          "reasons": ["give a saved JSON or an id for each source, not both"]}))
        return 2
    if a.civitai_id and not CIVITAI_ID.match(a.civitai_id) or \
            a.hf_repo and (not HF_REPO.match(a.hf_repo) or ".." in a.hf_repo):
        print(json.dumps({"mode": "licence", "verdict": "NOT-RUN",
                          "reasons": ["a Civitai id is digits; a Hugging Face repo is owner/name"]}))
        return 2
    notes: list[str] = []

    def load(path, url):
        if path:
            return json.loads(Path(path).read_text(encoding="utf-8"))
        if url:
            try:
                return fetch_json(url)
            except Exception as exc:  # a failed read is an unknown source, never a crash
                notes.append(f"could not read {url}: {type(exc).__name__}")
                return {}
        return None
    civitai = load(a.civitai_json, a.civitai_id and CIVITAI_API + a.civitai_id)
    hf = load(a.hf_json, a.hf_repo and HF_API + a.hf_repo)
    texts = [(Path(t).name, Path(t).read_text(encoding="utf-8", errors="replace")) for t in a.text]
    if civitai is None and hf is None and not texts:
        print(json.dumps({"mode": "licence", "verdict": "NOT-RUN", "reasons": ["no licence source given"]}))
        return 3
    res = licence_check(civitai, hf, texts)
    res["reasons"].extend(notes)
    print(json.dumps(res, indent=2))
    return 0 if res["verdict"] == "PASS" else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Pre-install vet of a third-party candidate (read-only).",
                                 formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="example: python trust_vet.py vet ./clone --run-scanners --out-dir ./vet-out\n"
                                        "exit: 0 PASS, 1 CONDITIONAL, HOLD or FAIL, 2 bad argument, 3 nothing to read, 4 crash")
    sub = ap.add_subparsers(dest="mode", required=True)
    v = sub.add_parser("vet")
    v.add_argument("path")
    v.add_argument("--kind", default="auto", choices=["auto", "skill", "plugin", "mcp", "action", "weights"])
    v.add_argument("--sha")
    v.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    v.add_argument("--run-scanners", action="store_true")
    v.add_argument("--scanners", default="skillspector,zizmor,pinact")
    v.add_argument("--out-dir")
    v.add_argument("--reader", action="append", default=[],
                   help="a second scanner the user ran by hand: NAME=clean or NAME=hits[:N] (repeatable)")
    v.add_argument("--allow-global", action="append", default=[],
                   help="a pickle import the user has read and accepts: module.name (repeatable); "
                        "never clears a dangerous one")
    r = sub.add_parser("revet")
    r.add_argument("path")
    r.add_argument("--from", dest="old", required=True)
    r.add_argument("--to", dest="new", required=True)
    r.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    lc = sub.add_parser("licence", help="commercial-use verdict for one weight from its model cards")
    lc.add_argument("--civitai-json", help="a saved Civitai /api/v1/models/<id> response")
    lc.add_argument("--civitai-id", help="read the public Civitai model API for this id")
    lc.add_argument("--hf-json", help="a saved Hugging Face /api/models/<repo> response")
    lc.add_argument("--hf-repo", help="read the public Hugging Face model API for owner/name")
    lc.add_argument("--text", action="append", default=[], help="an upstream licence text file (repeatable)")
    a = ap.parse_args(argv)
    if a.mode == "licence":
        try:
            return _licence_main(a)
        except OSError as exc:
            print(json.dumps({"mode": "licence", "verdict": "NOT-RUN",
                              "reasons": [f"could not read {Path(exc.filename or '').name or 'a file'}"]}))
            return 2
        except Exception as exc:  # report the crash class only
            print(json.dumps({"mode": "licence", "verdict": "NOT-RUN", "reasons": [f"crash: {type(exc).__name__}"]}))
            return 4
    root = Path(a.path).resolve()
    if not root.is_dir():
        print(json.dumps({"mode": a.mode, "verdict": "NOT-RUN",
                          "reasons": ["candidate path is not a readable directory"]}))
        return 3
    try:
        if a.mode == "vet":
            names = [n.strip() for n in a.scanners.split(",") if n.strip() in SCANNERS]
            out_dir = Path(a.out_dir).resolve() if a.out_dir else None
            if out_dir:
                out_dir.mkdir(parents=True, exist_ok=True)
            res = vet_dir(root, a.kind, a.sha, a.max_bytes, names, a.run_scanners, out_dir, a.reader,
                          a.allow_global)
        else:
            res = revet(root, a.old, a.new, a.max_bytes)
    except BadArgument as exc:
        print(json.dumps({"mode": a.mode, "verdict": "NOT-RUN", "reasons": [str(exc)]}))
        return 2
    except Exception as exc:  # report the crash class only; never a traceback with candidate text
        print(json.dumps({"mode": a.mode, "verdict": "NOT-RUN", "reasons": [f"crash: {type(exc).__name__}"]}))
        return 4
    print(json.dumps(res, indent=2))
    return 0 if res["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
