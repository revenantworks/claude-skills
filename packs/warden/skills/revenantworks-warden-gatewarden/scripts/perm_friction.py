#!/usr/bin/env python3
"""Where do permission prompts, denials and hook refusals come from?

Reads Claude Code transcripts (`permissionDecision` records) and the gatewarden
event log over the last N days and counts:

- prompts (approved, rejected), denials, hook refusals, reuse of earlier grants;
- a top-N table by tool and command shape: the program's base name, plus its
  subcommand only when that word is on the program's known list; never a third
  word, an argument, a full command line or file contents (SKILL.md safety rule 9);
- prompts per `ask` rule, the cause the harness recorded for each prompt;
- the permission modes in use, with session counts; a session that recorded no mode
  counts as `unknown`;
- hook refusals by hook script and by gatewarden rule id.

`--remove-ask RULE` runs the mode check: what decides the call once that `ask`
rule is gone, in each mode seen in the sample. An `ask` on a destructive shape is
"keep" while any bypass or unknown-mode session exists. It never proposes an allow.

Writes nothing. Every printed rule, path and reason, in text and JSON, is redacted:
the home folder to `~`, the user name to `<user>`, a secret-shaped token to `<redacted>`, a word over 4,000 characters to `<long>`.

Exit: 0 data, 3 NOT-RUN (nothing to read in the window, a transcripts folder that
does not exist, a --settings file that is missing or not JSON, or event lines none of
which has a readable `at` time), 4 error (transcripts
were read but none had a known record shape; tool results were found but no
permissionDecision record at all; or a crash).

Usage: perm_friction.py [--since DAYS] [--transcripts DIR] [--events FILE]
       [--settings FILE ...] [--project DIR] [--remove-ask RULE ...] [--top N] [--json]
"""
from __future__ import annotations

import argparse
import bisect
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import perm_common as pc  # noqa: E402
import perm_audit as pa  # noqa: E402
import warden_fs as wfs  # noqa: E402

NOTE = ("counts come from the transcripts' permissionDecision records and the gatewarden event log; "
        "shapes are program and subcommand only. The mode check models the documented rules; "
        "it is not the harness.")
HOME = os.path.expanduser("~")
PROG = re.compile(r"^[a-z0-9][a-z0-9_.+\-]{0,40}$")
SCRIPT = re.compile(r"\.(py|ps1|sh|js|mjs|ts|rb|pl|cmd|bat)$", re.I)
WIN_DRIVE = re.compile(r"^[A-Za-z]:")
WIN_PROG = re.compile(r"\.(exe|cmd|bat|com|ps1)$", re.I)  # a Windows path's program part ends in one
LABEL = re.compile(r"[^A-Za-z0-9_.:\-]")
HOOK_ERR = re.compile(r"(PreToolUse|PostToolUse|UserPromptSubmit|Stop|SubagentStop)(?::([A-Za-z0-9_]+))? hook error: \[([^\]]*)\]")
HOOK_SCRIPT = re.compile(r"([A-Za-z0-9_\-.]+\.(?:py|ps1|sh|js|mjs|cmd))")
# The second word of a shape is printed only when it is on its program's list of known
# subcommands; anything else could be an argument (a password, a branch, a message).
_NPM = ("install i ci run test start publish init update uninstall ls list audit outdated exec pack version "
        "view link cache config login logout whoami prune dedupe rebuild root prefix help fund doctor owner "
        "access token unpublish deprecate dist-tag search set get ping add remove dlx why create")
_PIP = "install uninstall list show freeze download check config cache wheel index inspect hash debug"
_SUB = {
    "git": ("add am apply archive bisect blame branch bundle checkout cherry-pick clean clone commit config describe "
            "diff fetch format-patch gc grep init log ls-files ls-remote ls-tree merge merge-base mv notes prune "
            "pull push range-diff rebase reflog remote reset restore rev-list rev-parse revert rm shortlog show "
            "show-ref sparse-checkout stash status submodule switch tag update-index update-ref verify-commit "
            "worktree lfs cat-file count-objects fsck for-each-ref symbolic-ref check-ignore hash-object help "
            "version maintenance filter-branch repack"),
    "gh": ("pr issue repo run workflow api release auth gist label search secret variable browse cache codespace "
           "extension project ruleset status config alias attestation org ssh-key gpg-key"),
    "docker": ("run build ps images pull push exec compose login logout logs stop start rm rmi tag inspect network "
               "volume system container image buildx context version info kill restart cp"),
    "npm": _NPM, "pnpm": _NPM, "yarn": _NPM, "pip": _PIP, "pip3": _PIP,
    "uv": "pip run sync add remove venv lock tool python init build publish tree export cache self",
    "cargo": ("build run test check clippy fmt doc new init add remove install uninstall publish update bench "
              "clean tree metadata search fix vendor login package yank"),
    "go": "build run test get install mod vet fmt env version list clean generate work tool doc",
    "kubectl": ("get describe apply delete create edit logs exec port-forward rollout scale config top patch label "
                "annotate cp run expose set wait diff explain version auth cluster-info drain cordon uncordon taint"),
    "helm": ("install upgrade uninstall list repo template package push pull show status rollback history "
             "dependency lint create search get version"),
    "aws": ("s3 s3api ec2 iam sts lambda cloudformation ecr ecs eks logs dynamodb sqs sns ssm secretsmanager kms "
            "rds route53 cloudfront configure sso cloudwatch apigateway elbv2 autoscaling organizations events "
            "kinesis glue athena stepfunctions codebuild codepipeline sagemaker bedrock acm"),
    "az": ("login logout account group vm storage webapp functionapp aks acr keyvault network ad role deployment "
           "resource monitor sql cosmosdb devops pipelines repos extension config version upgrade bicep"),
    "gcloud": ("auth config compute container projects iam run functions storage sql app builds logging services "
               "secrets artifacts components kms pubsub dns beta alpha init info version"),
    "dotnet": ("build run test publish restore new add remove pack clean tool sln list nuget format watch workload "
               "ef sdk help"),
    "winget": ("install uninstall upgrade list search show source export import settings configure pin download "
               "repair validate hash features"),
    "scoop": ("install uninstall update list search bucket info status cleanup cache checkup config export import "
              "hold unhold reset which home prefix alias shim depends cat download create help"),
    "choco": "install uninstall upgrade list search info outdated pin source config feature",
    "brew": "install uninstall update upgrade list search info services tap cleanup doctor",
    "apt": "install remove purge update upgrade autoremove list search show",
    "apt-get": "install remove purge update upgrade autoremove",
    "terraform": ("init plan apply destroy validate fmt output state import workspace providers show refresh taint "
                  "untaint console graph login logout version get test force-unlock"),
    "wrangler": ("deploy dev publish login logout whoami init tail secret kv r2 d1 pages versions deployments "
                 "rollback types queues vectorize ai hyperdrive workflows containers"),
    "poetry": "install add remove run build publish lock update show init new shell env config version export check",
    "conda": "install create activate deactivate remove list env update info config search run",
    "systemctl": "start stop restart status enable disable reload daemon-reload is-active list-units",
    "claude": "mcp config plugin update doctor install migrate-installer setup-token",
}
SUBCOMMANDS = {prog: frozenset(words.split()) for prog, words in _SUB.items()}
FILE_TOOLS = {"Read", "Edit", "Write", "MultiEdit", "NotebookEdit", "Grep", "Glob"}
NAMED_TOOLS = {"WebFetch", "WebSearch", "Skill", "ToolSearch", "SendMessage", "AskUserQuestion",
               "TodoWrite", "ExitPlanMode", "Monitor", "TaskStop"}
AFTER = {"auto": "the classifier",
         "bypassPermissions": "nothing: it runs unasked",
         "default": "a prompt",
         "acceptEdits": "a prompt (file edits in the working folder are accepted unasked)",
         "plan": "a prompt (plan mode)",
         "dontAsk": "a refusal: dontAsk denies what no rule allows",
         "unknown": "not known: the session recorded no mode"}
UNKNOWN = "unknown"  # the mode of a session that recorded none
CAUSE = {"rule": "ask rule", "subcommandResults": "no rule for a part", "classifier": "auto-mode classifier",
         "mode": "permission mode", "safetyCheck": "safety check", "hook": "hook asked", "other": "other",
         "unknown": "not recorded (unknown)"}
# Accepted prompts carry only reasonCode; its prefix names the same cause as reasonType.
CODE_TYPE = {"rule": "rule", "subcommands": "subcommandResults", "classifier": "classifier", "mode": "mode",
             "safetyCheck": "safetyCheck", "hook": "hook", "other": "other", "unknown": "unknown"}
HOOK_INDEX = re.compile(r"^\s*([a-z]+) hook (\d+)\s*$")
HOOK_EVENT = re.compile(r"^[A-Za-z]+(?::[A-Za-z0-9_|*]+)?$")


def attach_name(name) -> str:
    """A hook attachment's name as printed: the script's file name, an event and matcher
    (`PreToolUse:Bash`), or `<inline>` for anything else, never the inline command text."""
    text = str(name or "")
    if not text.strip():
        return "<none>"
    script = HOOK_SCRIPT.search(text)
    if script:
        return script.group(1)
    return label(text, 40) if HOOK_EVENT.match(text.strip()) else "<inline>"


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


def label(text, limit: int = 60) -> str:
    s = LABEL.sub("", str(text or ""))[:limit]
    return s or "<none>"


# ---------------------------------------------------------------- shapes

def prog_name(tok: str) -> str:
    """The program's base name only, never a folder part; <prog> when it cannot be named safely.

    `tok` is one quote-aware word (see first_word): quotes are removed here, so a quoted path
    with a space gives its base name. A quote left open, or a base name that is not a plain
    program word (a space, an odd character), prints <prog>.

    A Windows path (a drive, or a backslash) names a program only by a part ending in exe, cmd,
    bat, com or ps1. An unquoted one with a space is cut at the space, so its last part is a
    folder word (a client or a user name); a Windows path with no such ending prints <prog>.
    """
    t = tok.lstrip("&")
    if t.count('"') % 2 or t.count("'") % 2:
        return "<prog>"
    t = t.replace('"', "").replace("'", "")
    windows = "\\" in t or bool(WIN_DRIVE.match(t))
    t = t.replace("\\", "/")
    base = t.rsplit("/", 1)[-1]
    if SCRIPT.search(base) and not base.lower().endswith((".cmd", ".bat")):
        return "<script>"
    if windows and not WIN_PROG.search(base):
        return "<prog>"
    base = re.sub(r"\.(exe|cmd|bat|com)$", "", base.lower())
    return base if PROG.match(base) else "<prog>"


def first_word(line: str) -> tuple[str, str, bool]:
    """Split off the first word with quotes in mind: (word, rest, closed).

    A space inside '...' or "..." does not end the word; backslash is not an escape (Windows
    paths). `closed` is False when a quote opens and does not close on the line.
    """
    line = line.lstrip()
    quote, i = "", 0
    while i < len(line):
        c = line[i]
        if quote:
            if c == quote:
                quote = ""
        elif c in "\"'":
            quote = c
        elif c.isspace():
            break
        i += 1
    return line[:i], line[i:], not quote


def part_shape(part: str) -> str:
    """Program, plus its subcommand only when that word is on the program's known list.

    Never a third word, never an argument: the first non-flag word after the program is kept
    only if it is a known subcommand; a flag is skipped and never printed; a multi-line part
    stops at its first line. The program word is read with quotes in mind, so a quoted path
    with a space prints its base name, never a folder word; a quote left open prints <prog>.
    An unquoted path with a space cannot be told from a program and its argument. A Windows
    path (drive or backslash) whose first word does not end in a program extension prints
    <prog> (see prog_name); a forward-slash path's first word is checked against the plain
    program-word pattern like any program name.
    """
    first = part.strip().split("\n", 1)[0] if part.strip() else ""
    word, rest, closed = first_word(first)
    while word in ("&", "."):
        word, rest, closed = first_word(rest)
    if not word:
        return "<empty>"
    if not closed:
        return "<prog>"
    toks = [word] + rest.split()
    prog = prog_name(toks[0])
    known = SUBCOMMANDS.get(prog)
    if prog in ("<prog>", "<script>") or not known:
        return prog
    for t in toks[1:]:
        if t.startswith("-"):
            continue
        word = t.lower()
        return f"{prog} {word}" if word in known else prog
    return prog


def shell_parts(tool: str, command: str) -> list[str]:
    try:
        parts = pc.split_command(tool, command)
    except Exception:
        parts = [command]
    return [p for p in parts if p.strip()]


def path_class(path: str) -> str:
    if not path:
        return "nopath"
    p = str(path).replace("\\", "/")
    home = HOME.replace("\\", "/").lower()
    if home and p.lower().startswith(home):
        p = "~" + p[len(home):]
    if p.startswith("~/.claude"):
        return "~/.claude"
    if p.startswith("~"):
        return "~(other)"
    m = re.match(r"^([A-Za-z]):", p)
    if m:
        return f"{m.group(1).upper()}:(other)"
    if p.startswith("/"):
        return "/(absolute)"
    return "relative"


def tool_shape(name: str, inp: dict) -> str:
    inp = inp if isinstance(inp, dict) else {}
    if name in pc.SHELL_FAMILY:
        parts = shell_parts(name, str(inp.get("command") or ""))
        prim = next((p for p in parts if not pc.hl.CD_SEG.match(p)), parts[0] if parts else "")
        return f"{name}: {part_shape(prim)}"
    if name.startswith("mcp__"):
        return label(name, 80)
    if name in ("Agent", "Task"):
        return f"Agent({label(inp.get('subagent_type') or 'general-purpose', 40)})"
    if name in FILE_TOOLS:
        field = pc.PRIMARY_FIELD.get(name, "file_path")
        return f"{name} {path_class(inp.get(field) or inp.get('file_path') or '')}"
    if name in NAMED_TOOLS:
        return name
    return label(name, 40)


# ---------------------------------------------------------------- settings

def settings_files(paths: list[str], project: str) -> tuple[list[dict], list[str]]:
    """(readable settings files, given --settings paths that could not be read).

    A file named with --settings was asked for, so one that is missing or not JSON is reported
    (build makes it NOT-RUN). A discovered file that cannot be read is skipped, as before.
    """
    chosen = paths if paths else [p for _s, p in pc.discover(project)]
    files, unread = [], []
    for p in chosen:
        info = pc.load(p)
        if info["data"] is not None:
            files.append({"path": redact(p), "rules": pc.rules_of(info["data"])})
        elif paths:
            unread.append(p)
    return files, unread


def ask_rule_for(name: str, inp: dict, files: list[dict]) -> str | None:
    if not files or not isinstance(inp, dict):
        return None
    if name in pc.SHELL_FAMILY:
        texts = shell_parts(name, str(inp.get("command") or ""))
    else:
        texts = [str(inp.get(pc.PRIMARY_FIELD.get(name, "")) or "")]
    for t in texts:
        d = pc.decide(name, t, files)
        if d["decision"] == "ask":
            return d["rule"]
    return None


# ---------------------------------------------------------------- reading

def ts_of(rec: dict) -> float | None:
    t = rec.get("timestamp")
    if not isinstance(t, str):
        return None
    try:
        return datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def result_blocks(rec: dict) -> list[dict]:
    msg = rec.get("message") or {}
    content = msg.get("content") if isinstance(msg, dict) else None
    if not isinstance(content, list):
        return []
    return [b for b in content if isinstance(b, dict) and b.get("type") == "tool_result"]


def block_text(block: dict) -> str:
    c = block.get("content")
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return " ".join(str(x.get("text") or "") for x in c if isinstance(x, dict))
    return ""


def transcript_files(root: str, cutoff: float) -> list[str]:
    out = []
    if not os.path.isdir(root):
        return out
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x != "tool-results"]
        for f in files:
            if f.endswith(".jsonl"):
                p = os.path.join(d, f)
                try:
                    if os.path.getmtime(p) >= cutoff:
                        out.append(p)
                except OSError:
                    pass
    return sorted(out)


class Tally:
    def __init__(self, files: list[dict]):
        self.files = files
        self.totals = Counter()
        self.shapes = defaultdict(Counter)       # shape -> approved/rejected
        self.shape_cause = defaultdict(Counter)  # shape -> cause
        self.causes = Counter()
        self.ask_rules = Counter()
        self.denials = Counter()
        self.categories = Counter()
        self.hooks = Counter()
        self.hook_attach = Counter()
        self.session_modes = defaultdict(set)
        self.sessions = set()
        self.records = 0
        self.tool_results = 0  # user records holding a tool_result block
        self.decisions = 0     # records holding a permissionDecision object

    def read(self, path: str, cutoff: float, sub: bool):
        uses = {}
        key_default = "sub:" + os.path.splitext(os.path.basename(path))[0] if sub else None
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(rec, dict):
                    continue
                t = ts_of(rec)
                if t is not None and t < cutoff:
                    continue
                key = key_default or label(rec.get("sessionId") or os.path.basename(path), 80)
                mode = rec.get("permissionMode")
                if isinstance(mode, str) and mode:
                    self.session_modes[key].add(label(mode, 30))
                    self.sessions.add(key)
                kind = rec.get("type")
                if kind == "attachment":
                    att = rec.get("attachment") or {}
                    if isinstance(att, dict) and att.get("type") == "hook_blocking_error":
                        self.hook_attach[attach_name(att.get("hookName"))] += 1
                    continue
                if kind not in ("user", "assistant") or not isinstance(rec.get("message"), dict):
                    continue
                self.records += 1
                self.sessions.add(key)
                if kind == "assistant":
                    for b in rec["message"].get("content") or []:
                        if isinstance(b, dict) and b.get("type") == "tool_use":
                            uses[b.get("id")] = (str(b.get("name") or ""), b.get("input") or {})
                    continue
                blocks = result_blocks(rec)
                if blocks:
                    self.tool_results += 1
                pd = rec.get("permissionDecision")
                if not isinstance(pd, dict):
                    continue
                self.decisions += 1
                for blk in blocks[:1]:
                    name, inp = uses.get(blk.get("tool_use_id"), ("", {}))
                    self.decision(pd, name, inp, blk)

    def decision(self, pd: dict, name: str, inp: dict, blk: dict):
        dec, src = pd.get("decision"), str(pd.get("source") or "")
        shape = tool_shape(name, inp) if name else "<unknown tool>"
        reason = str(pd.get("reasonType") or "")
        if not reason:
            reason = CODE_TYPE.get(str(pd.get("reasonCode") or "").split(":", 1)[0], "other")
        if dec == "reject" and src == "hook":
            self.totals["hook_refusals"] += 1
            m = HOOK_ERR.search(block_text(blk))
            if m:
                script = HOOK_SCRIPT.search(m.group(3))
                idx = HOOK_INDEX.match(m.group(3))
                what = script.group(1) if script else (f"{idx.group(1)} hook #{idx.group(2)}" if idx else "<inline>")
                who = f"{m.group(1)}:{m.group(2) or name or '?'} {what}"
            else:
                who = "<hook, name not in the result>"
            self.hooks[who] += 1
            return
        if src.startswith("user_") and ("grantScope" in pd or src in ("user_reject", "user_abort")):
            ok = dec == "accept"
            self.totals["prompts"] += 1
            self.totals["approved" if ok else "rejected"] += 1
            self.shapes[shape]["approved" if ok else "rejected"] += 1
            cause = CAUSE.get(reason, "other")
            if reason == "rule":
                cause += f" ({label(pd.get('ruleSource'), 30)})"
            elif reason == "subcommandResults":
                # One code per part, e.g. bashMiss:no-rule-match and rule:userSettings; name the misses.
                code = str(pd.get("reasonCode") or "")
                whys = sorted({label(w, 30) for w in re.findall(r"bashMiss:([A-Za-z\-]+)", code)})
                cause = f"no rule for a part ({', '.join(whys)})" if whys else \
                        ("ask rule on a part" if "rule:" in code else "a part's check (other)")
            self.causes[cause] += 1
            self.shape_cause[shape][cause] += 1
            rule = ask_rule_for(name, inp, self.files)
            if rule:
                self.ask_rules[rule] += 1
            elif reason == "rule":
                self.ask_rules["(session rule)" if pd.get("ruleSource") == "session"
                               else "(rule not in the given settings)"] += 1
            return
        if src in ("user_permanent", "user_temporary"):
            self.totals["grant_reuse"] += 1
            return
        if dec == "reject":
            self.totals["denials"] += 1
            self.denials[CAUSE.get(reason, "other")] += 1
            if pd.get("classifierCategory"):
                self.categories[label(pd.get("classifierCategory"), 40)] += 1
            return
        if dec == "cancelled":
            self.totals["cancelled"] += 1
            return
        self.totals["allowed_unasked"] += 1


def read_events(path: str, cutoff: float) -> tuple[int, list[dict], int, int]:
    """(rows in the window, grouped rows, non-empty lines, lines not read).

    A line is not read when it is not a JSON object or has no numeric `at` time; it is
    counted, never silently dropped. A row older than the window was read and is not counted.
    """
    groups = defaultdict(Counter)
    n = lines = bad = 0
    for p in (path + ".1", path):
        if not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if not line.strip():
                    continue
                lines += 1
                try:
                    row = json.loads(line)
                    at = float(row["at"]) if isinstance(row, dict) and "at" in row else None
                except (ValueError, TypeError):
                    at = None
                if at is None:
                    bad += 1
                    continue
                if at < cutoff:
                    continue
                n += 1
                key = (label(row.get("hook")), label(row.get("rule")))
                out = row.get("outcome")
                groups[key][out if out in ("blocked", "nudged", "logged") else "other"] += 1
    rows = [{"hook": h, "rule": r, "blocked": c["blocked"], "nudged": c["nudged"], "logged": c["logged"],
             "other": c["other"]} for (h, r), c in groups.items()]
    rows.sort(key=lambda x: (-(x["blocked"] + x["nudged"] + x["logged"] + x["other"]), x["hook"], x["rule"]))
    return n, rows, lines, bad


# ---------------------------------------------------------------- mode check

def literal_of(spec: str | None) -> str:
    s = spec or ""
    s = s.split("*", 1)[0]
    return s[:-1] if s.endswith(":") else s


def mode_check(rule: str, modes: dict, files: list[dict]) -> dict:
    tool, spec = pc.parse_rule(rule)
    lit = literal_of(spec)
    destructive = bool(tool in pc.SHELL_FAMILY and lit.strip() and pa.destructive_head(lit, partial_last=True))
    in_settings = any(rule in f["rules"]["ask"] for f in files)
    rest = [{"path": f["path"], "rules": {k: [r for r in v if not (k == "ask" and r == rule)]
                                         for k, v in f["rules"].items()}} for f in files]
    sample = pc.sample_of(spec or "")
    after_rule = pc.decide(tool, sample, rest) if spec else {"decision": "default", "rule": None}
    after = {}
    for m in sorted(modes):
        if after_rule["decision"] == "allow":
            after[m] = f"an allow rule: {after_rule['rule']}"
        elif after_rule["decision"] in ("deny", "ask"):
            after[m] = f"another {after_rule['decision']} rule: {after_rule['rule']}"
        else:
            after[m] = AFTER.get(m, "unknown mode: check by hand")
    bypass = modes.get("bypassPermissions", 0)
    unknown = modes.get(UNKNOWN, 0)
    if not any(m != UNKNOWN for m in modes):
        verdict, why = "keep", "no session mode in the sample, so nothing shows what would decide"
    elif after_rule["decision"] == "allow":
        verdict, why = "keep", "an allow rule would take over; removing the ask must not end in an allow"
    elif destructive and bypass:
        verdict, why = "keep", f"destructive shape and {bypass} bypass session(s): nothing would ask"
    elif destructive and unknown:
        verdict, why = "keep", (f"destructive shape and {unknown} session(s) with no recorded mode: "
                                "any of them may be a bypass session")
    else:
        verdict, why = "remove to no rule", "the modes in the sample still decide it"
    return {"rule": rule, "in_settings": in_settings, "destructive": destructive, "after": after,
            "verdict": verdict, "why": why}


# ---------------------------------------------------------------- output

def build(args) -> tuple[int, dict | str]:
    cutoff = time.time() - args.since * 86400
    files, unread = settings_files(args.settings or [], args.project)
    if unread:
        return 3, (f"NOT-RUN: no readable --settings file at {', '.join(redact(p) for p in unread)}; "
                   "it was not read")
    root = os.path.expanduser(args.transcripts)
    events = os.path.expanduser(args.events)
    tfiles = transcript_files(root, cutoff)
    tally = Tally(files)
    for p in tfiles:
        try:
            tally.read(p, cutoff, sub=f"{os.sep}subagents{os.sep}" in p or "/subagents/" in p)
        except OSError:
            continue
    n_ev, ev_rows, ev_lines, ev_bad = read_events(events, cutoff)
    if not os.path.isdir(root):
        return 3, (f"NOT-RUN: transcripts not read: the folder {redact(root)} was not found "
                   f"({n_ev} event row(s) were read). Point --transcripts at the projects folder.")
    if ev_lines and ev_bad == ev_lines:
        return 3, (f"NOT-RUN: {ev_lines} line(s) in {redact(events)} were not read: none is a JSON row with "
                   "a numeric `at` time; the field may have been renamed. This is not a zero.")
    if not tfiles and not n_ev:
        return 3, (f"NOT-RUN: no transcript in {redact(root)} and no event row in {redact(events)} "
                   f"within {args.since:g} days")
    if tfiles and not tally.records:
        return 4, (f"ERROR: read {len(tfiles)} transcript file(s) in the window but found no record of a "
                   "known shape (user or assistant messages); the transcript format may have changed. "
                   "This is not a zero.")
    if tally.tool_results and not tally.decisions:
        return 4, (f"ERROR: read {tally.tool_results} tool result(s) but no permissionDecision record: the record "
                   "shape was not found; the field may have been renamed or moved. This is not a zero.")
    modes = Counter()
    for s in tally.sessions:
        for m in tally.session_modes.get(s) or {UNKNOWN}:
            modes[m] += 1
    seen = dict(modes)  # a session with no recorded mode stays in the check, as unknown
    top = []
    for shape, c in tally.shapes.items():
        cause = tally.shape_cause[shape].most_common(1)[0][0] if tally.shape_cause[shape] else ""
        top.append({"shape": shape, "prompts": c["approved"] + c["rejected"], "approved": c["approved"],
                    "rejected": c["rejected"], "cause": cause})
    top.sort(key=lambda r: (-r["prompts"], r["shape"]))
    totals = {k: tally.totals.get(k, 0) for k in ("prompts", "approved", "rejected", "denials", "hook_refusals",
                                                    "grant_reuse", "cancelled", "allowed_unasked")}
    data = {
        "window_days": args.since,
        "transcripts": {"root": redact(root), "files": len(tfiles), "records": tally.records},
        "settings": [f["path"] for f in files],
        "sessions": len(tally.sessions),
        "totals": totals,
        "top": top[: args.top],
        "causes": [{"cause": k, "prompts": v} for k, v in tally.causes.most_common()],
        "ask_rules": [{"rule": k, "prompts": v} for k, v in tally.ask_rules.most_common()],
        "modes": [{"mode": k, "sessions": v} for k, v in sorted(modes.items(), key=lambda x: (-x[1], x[0]))],
        "denials": [{"cause": k, "count": v} for k, v in tally.denials.most_common()],
        "classifier_categories": dict(tally.categories),
        "hook_refusals": [{"hook": k, "count": v} for k, v in tally.hooks.most_common()],
        "hook_blocking_attachments": [{"hook": k, "count": v} for k, v in tally.hook_attach.most_common()],
        "events": {"path": redact(events), "rows_read": n_ev, "rows_unreadable": ev_bad, "rows": ev_rows},
        "mode_check": [mode_check(r, seen, files) for r in args.remove_ask or []],
        "note": NOTE,
    }
    return 0, data


def text_of(d: dict) -> str:
    t = d["totals"]
    out = [f"perm_friction: last {d['window_days']:g} days, {d['transcripts']['files']} transcript file(s), "
           f"{d['sessions']} session(s)",
           f"prompts {t['prompts']} (approved {t['approved']}, rejected {t['rejected']}); denials {t['denials']}; "
           f"hook refusals {t['hook_refusals']}; grant reuse {t['grant_reuse']}; cancelled {t['cancelled']}",
           "", "top friction (tool and shape; no arguments):"]
    out += [f"  {r['prompts']:>4}  {r['shape']}  [ok {r['approved']} / no {r['rejected']}]  {r['cause']}"
            for r in d["top"]] or ["  none"]
    out += ["", "prompt causes:"] + [f"  {r['prompts']:>4}  {r['cause']}" for r in d["causes"]]
    out += ["", "prompts per ask rule:"] + ([f"  {r['prompts']:>4}  {r['rule']}" for r in d["ask_rules"]] or ["  none"])
    out += ["", "modes (sessions):"] + [f"  {r['sessions']:>4}  {r['mode']}" for r in d["modes"]]
    out += ["", "denials:"] + ([f"  {r['count']:>4}  {r['cause']}" for r in d["denials"]] or ["  none"])
    out += [f"  classifier categories: {d['classifier_categories']}"] if d["classifier_categories"] else []
    out += ["", "hook refusals (transcripts):"] + ([f"  {r['count']:>4}  {r['hook']}" for r in d["hook_refusals"]]
                                                  or ["  none"])
    out += ["", f"gatewarden events ({d['events']['rows_read']} rows):"]
    if d["events"].get("rows_unreadable"):
        out += [f"  {d['events']['rows_unreadable']} row(s) not read (not JSON, or no numeric `at` time)"]
    out += [f"  {r['hook']} / {r['rule']}: blocked {r['blocked']}, nudged {r['nudged']}, logged {r['logged']}"
            for r in d["events"]["rows"]] or ["  none"]
    for m in d["mode_check"]:
        out += ["", f"mode check {m['rule']}: {m['verdict'].upper()} ({m['why']})"]
        out += [f"  {mode}: {who}" for mode, who in m["after"].items()]
    out += ["", "note: " + d["note"]]
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Count where permission prompts come from. Writes nothing.")
    ap.add_argument("--since", type=float, default=14, help="days to look back (default 14)")
    ap.add_argument("--transcripts", default=os.path.join("~", ".claude", "projects"))
    ap.add_argument("--events", default=os.path.join("~", ".claude", "gatewarden", "events.jsonl"))
    ap.add_argument("--settings", action="append", help="settings file to attribute ask rules (repeatable)")
    ap.add_argument("--project", default=os.getcwd(), help="project folder for settings discovery")
    ap.add_argument("--remove-ask", action="append", metavar="RULE", help="ask rule to mode-check (repeatable)")
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        code, data = build(args)
    except Exception as exc:  # never echo record content
        print(f"ERROR: perm_friction crashed ({type(exc).__name__})")
        return 4
    data = scrub(data)  # every rule, path and reason, in text and JSON
    if isinstance(data, str):
        print(json.dumps({"status": "NOT-RUN" if code == 3 else "ERROR", "message": data}) if args.json else data)
        return code
    print(json.dumps(data, indent=2) if args.json else text_of(data))
    return code


if __name__ == "__main__":
    sys.exit(main())
