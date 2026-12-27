#!/usr/bin/env python3
"""golive_block.py: PreToolUse hook (matcher Bash|PowerShell|Read|Grep|Write|Edit|MultiEdit|mcp__.*)
that blocks go-live and stream-key requests to OBS Studio from any Claude tool call.

Blocked:
  - obs-websocket request names, case-sensitive whole words, anywhere in a shell line:
    StartStream, StopStream, ToggleStream, Get/SetStreamServiceSettings, Start/Stop/ToggleVirtualCam,
    Start/Stop/ToggleOutput, Get/SetOutputSettings, TriggerHotkeyByName, TriggerHotkeyByKeySequence,
    CallVendorRequest, BroadcastCustomEvent, SendStreamCaption;
  - the same calls as obsws-python methods (start_stream, toggle_virtual_cam, ...);
  - OBS's command-line go-live flags (--startstreaming, --startvirtualcam) and the obs-cmd / obs-cli
    verbs that start, stop or toggle the stream or the virtual camera (V-K8w2 B6);
  - an MCP tool on any server whose name holds start_stream, stop_stream, toggle_stream,
    stream_service, virtual_cam or stream_key, and an MCP tool on an OBS server whose input
    names a blocked request;
  - ffmpeg or gst-launch sending to an rtmp, srt or whip address: a go-live without OBS (`-i` reads one);
  - reading an OBS profile's service.json (it holds the stream key) through a shell command or
    the Read or Grep tool; any read of OBS's own folder that is not plainly harmless; and a read that
    goes down into it from a folder above (roaming, AppData, home and their parents);
  - writing any of the above into a script file outside obsrunner's scripts folder (in gatewarden,
    only this hook by exact name, and the hook-test batteries: any `test_hooks*.py` in its scripts
    folder, hooklib.hook_test_file, observation 0375);
  - the unwrapped forms (hooklib.expand): spliced or concatenated names, -EncodedCommand, and a
    script file run or piped into an interpreter that holds a name.

Allowed: `obs_ws.py classify <Name>` (prints a tier, sends nothing); read-only searches (grep, rg,
findstr, Select-String, git grep) that only name a request; in OBS's own folder a listing nothing
reads on, a copy into it and one file named in full; from a folder above it a search that prints
names or counts only, shuts *.json* or AppData out or ends above the file; everything else, GetStats
included.

Fail mode: closed for anything that names a blocked request or service.json; open otherwise.
Limit, stated plainly: it binds the calls Claude makes, not the owner's. Going live is the owner's
button in OBS; obsrunner's own allow-list refuses the same requests inside its script, and this
hook is the second lock for every other route (an ad-hoc one-liner, an installed OBS MCP server).
"""
from __future__ import annotations

import fnmatch
import functools
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hooklib as hl  # noqa: E402

REQUESTS = ("StartStream", "StopStream", "ToggleStream", "GetStreamServiceSettings",
            "SetStreamServiceSettings", "StartVirtualCam", "StopVirtualCam", "ToggleVirtualCam",
            "StartOutput", "StopOutput", "ToggleOutput", "GetOutputSettings", "SetOutputSettings",
            "TriggerHotkeyByName", "TriggerHotkeyByKeySequence", "CallVendorRequest",
            "BroadcastCustomEvent", "SendStreamCaption")
METHODS = tuple(re.sub(r"(?<!^)(?=[A-Z])", "_", r).lower() for r in REQUESTS)
MCP_PARTS = ("start_stream", "stop_stream", "toggle_stream", "stream_service", "virtual_cam", "stream_key")

NAMES = re.compile(r"(?<![A-Za-z0-9_])(?:" + "|".join(REQUESTS + METHODS) + r")(?![A-Za-z0-9_])")
# OBS's own command-line go-live flags, and the obs-cmd / obs-cli verbs that start, stop or toggle the
# stream or the virtual camera (V-K8w2 B6). Recording, scenes and status stay allowed.
OPTION = r"(?:-\S+\s+(?:(?:'[^']*'|\"[^\"]*\"|[^-\s'\"]\S*)\s+)?)"  # with a value or without
CLI = re.compile(r"(?i)(?<![\w-])--start(?:streaming|virtualcam)(?![\w-])"
                 r"|(?<![\w-])obs-c(?:md|li)(?:\.exe)?['\"]?\s+" + OPTION + r"*(?:stream(?:ing)?|virtual-?cam(?:era)?)\s+"
                 + OPTION + r"{0,9}(?:start|stop|toggle)(?![\w-])")  # a bound: two open repeats take time squared
SERVICE_JSON = re.compile(r"(?i)obs-studio[\\/].*service\.json")
LISTING = re.compile(r"(?i)^\s*(?:ls|dir|get-childitem|gci|test-path)\b")
SEARCH = re.compile(r"(?i)^\s*(?:grep|egrep|rg|findstr|select-string|sls|git\s+grep|git\s+log)\b")
CLASSIFY = re.compile(r"(?i)^\s*(?:python3?|py)(?:\s+-\S+)*\s+\S*obs_ws\.py\s+classify\s+[A-Za-z]+\s*$")
# obsrunner's scripts folder, gatewarden's own hook by exact name, and gatewarden's hook-test batteries by
# one rule (hooklib.hook_test_file, observation 0375); nothing else under gatewarden (warden audit G-4: a
# new file there was a way around the write check).
OWN_FOLDER = re.compile(r"(?i)revenantworks-localops-obsrunner[\\/]scripts[\\/]"
                        r"|revenantworks-warden-gatewarden[\\/]scripts[\\/]hooks[\\/]golive_block\.py$")


def own_file(path: str) -> bool:
    return bool(OWN_FOLDER.search(path)) or hl.hook_test_file(path)
SCRIPT_EXT = re.compile(r"(?i)\.(ps1|psm1|psd1|bat|cmd|py|sh|vbs|js|ts|mjs)$")
# The words that make a line this hook cannot read a go-live risk: a stream, the virtual camera, a hotkey,
# or an OBS client that sends requests. Merely naming OBS is not one (observation 0384): `obs64` in a
# Get-Command inventory, an `obs-studio` install folder, `find_spec('obsws_python')` or an `observer`
# folder on a file-create line sends nothing. Every `stream` is a hint, glued or not (`livestream`,
# `--startstreaming`, `warmupstream`, `downStreamer`). Permission review 2026-12-17 (H1, 102 refusals) and
# the final review (F1, fix round YA): only git's exact spellings are blanked first (GIT_UPSTREAM, case-
# sensitive): `--set-upstream`, `--set-upstream-to`, `@{upstream}`, `upstream/<branch>` and a remote named
# `upstream` as a whole word. `downstream`, `setupstream.py` and `UPSTREAM.js` stay hints.
HINT = re.compile(r"(?i)stream|virtual_?cam|hotkey|reqclient|send_request|websocket|obs_ws\b"
                  r"|obs-c(?:md|li)(?![\w-])|(?<!\d)4455(?!\d)")
GIT_UPSTREAM = re.compile(r"(?<![\w-])--set-upstream(?:-to)?(?![\w-])|@\{upstream\}"
                          r"|(?<![^\s'\"=(])upstream(?=/[\w.-]|[\s;&|)'\"]|$)")


def hint_word(text: str) -> bool:
    """A go-live hint word in `text` once git's own upstream spellings are blanked (YA)."""
    return bool(HINT.search(GIT_UPSTREAM.sub(" ", text)))
CLIENT = re.compile(r"(?i)obsws|obs[-_]?websocket")
# On a line the hook cannot read, an OBS client script run or imported still fails closed (ADV1 HK-2); a
# client name only looked up (`find_spec('obsws_python')`) does not.
CLIENT_RUN = re.compile(r"(?i)(?:obsws|obs[-_]?websocket)[\w.-]*\.(?:py|js|mjs|ts|ps1|sh)\b"
                        r"|\b(?:import|from)\s+obsws")

# Review 2026-11-11 (observation 0392): on a line the hook cannot read, a go-live HINT word that sits only
# inside an inert quoted literal (a -Filter pattern, a file name, a message) runs nothing. A literal that
# can run code ($( ), backticks) stays in. Request names, the CLI and service.json are still read on the
# full text (text_hits), quotes and all, so `$r = "<request name>"; & $c $r` keeps failing closed.
INERT_LITERAL = re.compile(r"'[^'$`]*'|\"(?:[^\"$`\\]|\$(?![({]))*\"")


def hint_outside_literals(cmd: str) -> bool:
    # Dequote the raw text first: despliced() drops quote marks, so it must run after, never before.
    # A commit or tag message (a `git commit -F -` heredoc body, a gh body) is stored text too (observation
    # 0392); request names are still read on the full text (text_hits).
    views = [hl.data_view(t, hl.is_powershell(), ("message",)) for t in hl.readings(cmd)]
    return any(hint_word(hl.despliced(INERT_LITERAL.sub("''", view))) for view in views) or text_hits(cmd)


# Observation 0392: ffmpeg measurements run in background subshells. Bash's `& (` looks like PowerShell's
# call of a run-time name, and `stream` is ffprobe's own word. An allow list over the whole line: every
# command is one of these, every option is in the table, and every ffmpeg output is the null muxer or a
# local media file. A word the list does not know keeps the refusal.
_SP = r"(?=[ \t\n;&|()>]|$)"
MEASURE_TOKEN = re.compile(r"[ \t]+|(?P<op>&&|[;&|\n()])|(?P<dup>2>&1" + _SP + r")|(?P<to>[12]?>)|(?P<set>(?:[a-z_]\w*"
                           r"|[A-Z]\d?)=)?(?:(?P<var>\"\$(?:\w+|\{\w+\})\")|\"(?P<dq>[^\"$`\\\n]*)\"|'(?P<sq>[^'\n]*)'"
                           r"|(?P<bare>[\w./:=,%+@-]+))" + _SP)
LOCAL_PATH = re.compile(r"(?i)(?:[a-z]:/)?(?!/|dev/|proc/|-)[\w.,%+@= -]+(?:/[\w.,%+@= -]+)*|/dev/null|nul")
MEDIA_EXT = re.compile(r"(?i)\.(?:wav|flac|mp3|m4a|ogg|opus|mp4|mkv|mov|webm|gif|png|jpe?g|bmp|webp)$")
READS = {"cat", "head", "tail", "grep", "wc", "echo", "wait"}
FF_FLAGS = {"ffmpeg": set("-vn -an -sn -dn -hide_banner -nostats -nostdin -y -n".split()),
            "ffprobe": set("-hide_banner -show_streams -show_format -show_frames -show_packets -count_frames".split())}
FF_VALUES = {"ffmpeg": set("-v -loglevel -i -ss -t -to -map -af -vf -filter:a -filter:v -lavfi -filter_complex -f "
                           "-frames:v -r -threads -c -c:a -c:v -ar -ac -s -pix_fmt".split()),
             "ffprobe": set("-v -loglevel -i -show_entries -of -print_format -select_streams -read_intervals".split())}


def ff_reads_only(name: str, args: list) -> bool:
    """Whether an ffmpeg or ffprobe argument list only reads its input and writes nothing, or a local media
    file. An argument is None where the line holds a variable: that is allowed as an input only."""
    muxer, outputs, i = "", 0, 0
    while i < len(args):
        arg = args[i]
        if arg in FF_FLAGS[name]:
            i += 1
        elif arg in FF_VALUES[name]:
            if i + 1 == len(args):
                return False
            value = args[i + 1]
            if value is None and arg != "-i" or value is not None and (value.startswith("-") or "//" in value):
                return False
            if arg == "-f" and value != "null":
                return False
            muxer = "null" if arg == "-f" else "" if arg == "-i" else muxer
            i += 2
        elif name == "ffprobe":
            if arg is not None and (arg.startswith("-") or "//" in arg):
                return False
            i += 1
        else:
            if arg is None or not (muxer == "null" and arg in ("-", "/dev/null", "NUL")
                                   or LOCAL_PATH.fullmatch(arg) and MEDIA_EXT.search(arg)):
                return False
            muxer, outputs, i = "", outputs + 1, i + 1
    return name == "ffprobe" or outputs > 0


def measures_only(cmd: str) -> bool:
    """Whether a Bash line only runs ffmpeg and ffprobe measurements and reads their results."""
    if hl.is_powershell() or not re.fullmatch(r"[\x20-\x7e\t\n]{,8000}", cmd):
        return False
    commands, words, target, pos = [], [], False, 0
    while pos < len(cmd):
        m = MEASURE_TOKEN.match(cmd, pos)
        if not m:
            return False
        pos = m.end()
        text = next((m[k] for k in ("dq", "sq", "bare") if m[k] is not None), None)
        if m["op"]:
            if target or m["op"] == "(" and words:
                return False
            commands.append(words)
            words = []
        elif m["to"]:
            if target:
                return False
            target = True
        elif m["var"] or text is not None:
            if target:
                if m["set"] or text is None or not LOCAL_PATH.fullmatch(text):
                    return False
                target = False
            else:
                words.append((m["set"], text, m["bare"] is not None))
    for words in commands + [words]:
        if not words:
            continue
        name = words[0][1] if words[0][2] and not words[0][0] else ""
        if words[0][0]:
            if len(words) > 1 or "path" in words[0][0]:  # an assignment stands alone
                return False
        elif name in ("ffmpeg", "ffprobe"):
            if not ff_reads_only(name, [None if t is None else (s or "") + t for s, t, _ in words[1:]]):
                return False
        elif name not in READS:
            return False
    return not target


# Observation 0392: ffmpeg or GStreamer goes live without OBS when a stream address is its output. An address
# after `-i`, and one inside another word (`comment=rtmp://...`), is only read or named.
SENDER = re.compile(r"(?i)(?:^|[\\/({&])(ffmpeg|gst-launch)(?:-[\d.]+)?(?:\.exe)?(?=$|[)}])")
SEND_HINT = re.compile(r"(?i)(?:rtmp\w{0,2}|srt|whips?)://|\bwhip\b|(?:rtmp2?|srt\w*|whip\w*)sink\b")
STREAM_URL = re.compile(r"(?i)(?:^|[\]|])(rtmp|srt|whip)\w{0,2}://")
STREAM_SINK = re.compile(r"(?i)(rtmp|srt|whip)(?:2|client|server)?sink")
VAR_WORD = re.compile(r"[$@]\{?(?:env:)?(\w+)(?:\[[@*]\])?\}?", re.I)
QUOTED_START = re.compile(r"""(?<!\S)(['"])([^'"\s$`]*)\1(?=[\w:/.])""")  # 'rt'mp:// is one word
BEFORE_RUN = {"&", ".", "(", "{"} | hl.LAUNCHERS


def may_send(text: str) -> bool:
    flat = hl.despliced(text)
    return bool(re.search(r"(?i)ffmpeg|gst-launch", flat) and SEND_HINT.search(flat))


def assigned(name: str, text: str, ps: bool) -> list[str]:
    """What the text puts in a variable: each `name=value`, `$name = @(...)` and `for name in ...`."""
    found = []
    for m in re.finditer(r"(?<![\w$])\$?" + name + r"(?:\s*\+?=(?!=)|\s+in\s)\s*(@?\()?", text, re.I if ps else 0):
        end = re.compile(r"[;)]" if m.group(1) else r"[;)\n]|&&|\|\|").search(text, m.end())
        found.append(text[m.end():end.start() if end else len(text)])
    return found


def plain_words(text: str) -> list[str]:
    return [w for w in re.split(r"[\s,'\"()@]+", text) if w]


def sent_to(args: list[str], text: str, ps: bool, seen: set[str]) -> list[str]:
    """The words a program gets, with each variable the text sets replaced by its value, once (never one
    that follows `-i`: whatever it holds is read)."""
    out: list[str] = []
    for tok in args:
        word = hl.despliced(hl.unquote(tok))
        var = VAR_WORD.fullmatch(word)
        values = []
        if var and out[-1:] != ["-i"] and var.group(1) not in seen:
            seen.add(var.group(1))
            values = assigned(var.group(1), text, ps)
        out += sent_to([w for v in values for w in plain_words(v)], text, ps, seen) if values else [word]
    return out


def sends_stream(text: str, ps: bool, runs_new: bool = False) -> str:
    """The kind of address (rtmp, srt, whip) an ffmpeg or gst-launch command in the text sends to, or "".
    Never the address itself: it holds the stream key. `runs_new`: the line runs a file it writes, so the
    text it stores is read too."""
    if not may_send(text):
        return ""
    for seg in hl.segments(hl.data_view(text, ps, ("message",) if runs_new else ("message", "data")), ps):
        if SEARCH.search(seg):
            continue
        toks = hl.tokens(QUOTED_START.sub(r"\2", seg))
        reads = hl.plain_args(toks) or (0, 0)
        for k, tok in enumerate(toks):
            word = hl.despliced(hl.unquote(tok))
            names = [word, hl.unquote(tok)]
            var = VAR_WORD.fullmatch(word)
            if var and (k == 0 or toks[k - 1].lower() in BEFORE_RUN):
                names += [w for v in assigned(var.group(1), text, ps) for w in plain_words(v)]
                names += ["ffmpeg"] if "ffmpeg" in word.lower() else []
            sender = next((m.group(1).lower() for m in map(SENDER.search, names) if m), "")
            if not sender or reads[0] <= k < reads[1]:
                continue
            args = toks[k + 1:]
            if sender != "ffmpeg" or any(t.lower() in ("start-process", "saps", "start") for t in toks[:k]):
                args = [w for t in args for w in plain_words(t)]  # one quoted word may hold them all
            args = sent_to(args, text, ps, set())
            whip = any(a.lower() == "-f" and b.lower() == "whip" for a, b in zip(args, args[1:]))
            for prev, arg in zip([""] + args, args):
                m = STREAM_SINK.fullmatch(arg) if sender != "ffmpeg" else STREAM_URL.search(arg)
                if m and prev != "-i" and not prev.startswith("-rtmp_"):
                    return m.group(1).lower()
                if whip and prev != "-i" and re.match(r"(?i)https?://", arg):
                    return "whip"
            break
    return ""


# Observation 0392: the file filter of a foreach whose body runs the loop variable picks the script that runs,
# so its words are live, quoted or not. A loop that reads the files, or hands them to a program, runs none.
FOREACH = re.compile(r"(?i)\bforeach\s*\(\s*\$(\w+)\s+in\b")
LISTER = re.compile(r"(?i)\b(?:get-childitem|gci|ls|dir|get-item|gi|resolve-path|rvpa)\b")


def runs_filtered(text: str) -> bool:
    loops = list(FOREACH.finditer(text))
    for i, m in enumerate(loops):
        head = re.compile(r"\)\s*\{").search(text, m.end())
        if not head:
            continue
        name = m.group(1)
        stop = next((x.start() for x in loops[i + 1:] if x.group(1).lower() == name.lower()), len(text))
        picked = text[m.end():head.start()]
        picked = " ".join([picked] + [v for n in re.findall(r"\$(\w+)", picked) for v in assigned(n, text, True)])
        if LISTER.search(picked) and hint_word(hl.despliced(picked)) and re.search(
                r"(?i)(?:[;{(|&=\n]\s*(?:return\s+)?[&.]|\b(?:iex|invoke-expression)|\b(?:pwsh|powershell)(?:\.exe)?\b"
                r"[^;|\n]*\s-file)\s*[\"(]*\$(?:\(\s*\$)?\{?" + name + r"\b", text[head.end() - 1:stop]):
            return True
    return False


# Every refusal names its rule (`rule golive_block.<name>`) and one form that passes (observation 0789,
# 2026-12-14): a unit that hits the block learns which check fired and how to go on without guessing.
PASSES = ("What passes: `obs_ws.py classify <Name>`, a search that only names a request, GetStats and the other "
          "read-only requests.")
OWNER_FIX = "Tell the owner what to press in OBS instead."
REASON = ("go-live block: go-live and stream-key requests are the owner's button (rule golive_block.request); "
          f"obsrunner never sends them. {PASSES} {OWNER_FIX}")
SERVICE_REASON = ("go-live block: go-live and stream-key requests are the owner's button (rule golive_block.service-json): "
                  "this line can print an OBS profile's service.json, which holds the stream key. A read of OBS's own "
                  "folder is refused unless it is plainly harmless, and so is a search that goes down into it from a "
                  "folder above. What passes: a listing that nothing reads on (ls, Get-ChildItem, find), a copy into the "
                  "folder, one file named in full (a log, global.ini, a scene file), and a search that prints names or "
                  "counts only (-l, -c), shuts *.json* or AppData out, or stays above the file. Tell the owner to open the "
                  "file if it is needed.")
WRITE_REASON = ("go-live block: go-live and stream-key requests are the owner's button (rule golive_block.write): "
                "writing one into a script file is the same request. What passes: a Markdown (.md) note that names "
                f"the request, or obsrunner's own scripts. {OWNER_FIX}")
MCP_REASON = ("go-live block: go-live and stream-key requests are the owner's button (rule golive_block.mcp): this "
              "MCP tool starts, stops or keys a stream. What passes: an OBS MCP tool that only reads, such as stats "
              f"or scenes. {OWNER_FIX}")
UNREAD_REASON = ("go-live block: {why} (rule golive_block.{rule}): the block cannot read it, so it cannot check "
                 "that no go-live request is sent. What passes: a script file on disk the block can read, run by "
                 "name. {fix}")
SEND_REASON = ("go-live block: going live is the owner's button (rule golive_block.send-address): this command sends "
               "to a stream address ({why}). What passes: the address as an input (-i), and a local file as the "
               f"output. {OWNER_FIX}")
WRITE_FIRST = "Write the script with the Write tool first, then run the file in its own call."


def segment_blocked(seg: str) -> str:
    """The text the segment matched (observation 0410: a refusal names what it read), or ""."""
    for text in (seg, hl.despliced(seg)):
        m = SERVICE_JSON.search(text)
        if m and not LISTING.search(seg):
            return m.group(0)
        m = NAMES.search(text) or CLI.search(text)
        if m and not (SEARCH.search(seg) or CLASSIFY.search(seg)):
            return m.group(0)
    return ""


# A line that writes a script from text the hook cannot work out and runs it names no request: say so, and
# say how to go on, so the refusal does not read as a go-live attempt (B1B, SWBACK, unit GOLIVEHOOK).
HIDDEN_RUN = ("go-live block: {why}, then runs it (rule golive_block.hidden-run), so the hook cannot check that it "
              "sends no go-live request. Nothing on the line names a go-live request or an OBS client. Write the "
              "file with the Write tool (or in a command of its own), then run it in the next call.")


def reason(why: str, cmd: str = "", kind: str = "request") -> str:
    """The refusal text for what command_blocked found. kind: request, service-json, send-address,
    unread, unparseable, runtime or size (observation 0789: the rule and a form that passes, every time)."""
    if not why:
        return REASON
    if why.startswith("a script this line writes from content the hook cannot see") and not (
            text_hits(cmd) or hint_outside_literals(cmd) or CLIENT.search(cmd)):
        return HIDDEN_RUN.format(why=why.replace("a script this line writes", "this line writes a script", 1))
    if kind == "service-json":
        return SERVICE_REASON.replace("(rule ", f"(read: `{hl.clip(why, 60)}`, rule ", 1)
    if kind == "send-address":
        return SEND_REASON.replace("{why}", why, 1)
    if kind in ("unread", "unparseable", "runtime"):
        fix = WRITE_FIRST
        if why.startswith("a script over"):
            fix = "Split the script into files under 8 MB, then run them."
        elif why.startswith("a script the hook cannot open"):
            fix = "Close what holds the file open, then run it again."
        text = UNREAD_REASON.format(why=hl.clip(why, 120), rule=kind, fix=fix)
        if kind == "runtime":
            text = text.replace("a script file on disk the block can read, run by name.",
                                "the same command written out plainly.", 1)
        return text
    rule = "size" if kind == "size" else "request"
    return REASON.replace("(rule golive_block.request)", f"(read: `{hl.clip(why, 60)}`, rule golive_block.{rule})", 1)


# A wildcard under an OBS profiles folder can match service.json (`cat …/profiles/p/s*e.json`).
PROFILE_GLOB = re.compile(r"(?i)obs-studio[\\/](?:.*[\\/])?profiles[\\/].*[*?\[]")


def path_blocked(seg: str, cwd: str) -> bool:
    """A relative path read inside an OBS profile folder: the cwd the line tracked (`cd …/profiles/p &&
    cat service.json`) or the event's cwd, joined to each word that may name the key file (V-K8w F14)."""
    if not cwd or LISTING.search(seg):
        return False
    for tok in hl.tokens(seg):
        word = hl.unquote(tok)
        if re.search(r"(?i)service\.json|[*?\[]", word) and not word.startswith("-"):
            full = hl.resolve(word, cwd).replace("\\", "/")
            if SERVICE_JSON.search(full) or PROFILE_GLOB.search(full):
                return True
    return False


# --- The stream key on disk (REV32) -------------------------------------------------------------
# Two kinds of folder. OBS's own folder (`obs-studio` in its known places) and what is below it: a line that
# names it, or stands in it, is refused unless it is plainly harmless (a listing nothing reads on, a file named
# in full that is not the key file). The wide folders above it (roaming, AppData, home and their parents): only
# a read that goes down to the key file is refused, and one that cannot print it passes.

OBS = "obs-studio"
KEYS = ("service.json", "service.json.bak")
KEY = "<key>"  # the last target of a path below: any of KEYS
BELOW = ["basic", "profiles", "*", KEY]  # "*": any profile name
UNKNOWN = "\0"  # a value the hook cannot work out
NOWHERE = "\x01"  # a root folder it cannot work out
LONG = 100_000  # a longer value counts as unknown: `a=$a$a` doubles it with every step
HOME_NAMES = ("APPDATA", "LOCALAPPDATA", "USERPROFILE", "HOME", "HOMEPATH", "HOMEDRIVE", "XDG_CONFIG_HOME",
              "USERNAME", "USER", "LOGNAME")


class Found(Exception):
    """A line that can print the stream key; the text is the segment as it was written."""


def folder(name: str) -> str:
    """One of the machine's own folders by its variable name, or UNKNOWN."""
    name = name.upper()
    home = os.path.expanduser("~").replace("\\", "/")
    if name in ("USERPROFILE", "HOME"):
        return home
    if name in ("USERNAME", "USER", "LOGNAME"):
        return home.rpartition("/")[2]
    if name == "HOMEPATH":
        return re.sub(r"^[A-Za-z]:", "", home)
    if name == "HOMEDRIVE":
        return home[:2] if home[1:2] == ":" else ""
    if name == "XDG_CONFIG_HOME":
        return (os.environ.get(name) or home + "/.config").replace("\\", "/")
    roaming = (os.environ.get("APPDATA") or home + "/AppData/Roaming").replace("\\", "/")
    return {"APPDATA": roaming, "LOCALAPPDATA": roaming.rsplit("/", 1)[0] + "/Local"}.get(name, UNKNOWN)


@functools.lru_cache(maxsize=1)
def roots() -> list[tuple[list[str], bool]]:
    """The full path of the key file in each place OBS keeps it, and whether that OBS folder is there."""
    home, out = folder("HOME"), []
    for base in (folder("APPDATA"), home + "/AppData/Roaming", folder("XDG_CONFIG_HOME"), home + "/.config",
                 home + "/Library/Application Support", home + "/.var/app/com.obsproject.Studio/config"):
        parts = [p for p in hl.resolve(base, "").replace("\\", "/").split("/") if p]
        if not any(parts == whole[:-5] for whole, _ in out):
            out.append((parts + [OBS] + BELOW, os.path.isdir(base + "/" + OBS)))
    return out


def short(text: str) -> str:
    return text if len(text) <= LONG else UNKNOWN


def swapped(text: str, old: str, new: str) -> str:
    """str.replace, or UNKNOWN when the result would be too long."""
    return text.replace(old, new) if len(text) + text.count(old) * len(new) <= 2 * LONG else UNKNOWN


def as_glob(text: str) -> str:
    """Bash's `?(x)` patterns and `[^x]` in the spelling fnmatch reads."""
    return re.sub(r"[?*+@!]\([^()]*\)", "*", text).replace("[^", "[!")


def braces(text: str) -> list[str]:
    """`{a,b}` written out, as the shell and rg do; a range or a very long list stands for anything."""
    out, todo = [], [text]
    while todo:
        t = todo.pop()
        m = next((m for m in re.finditer(r"\{([^{}]*)\}", t) if "," in m.group(1) or ".." in m.group(1)), None)
        if not m:
            out.append(t)
        elif "," not in m.group(1) or len(out) + len(todo) > 64 or len(t) > 4000:
            todo.append(t[:m.start()] + "*" + t[m.end():])
        else:
            todo += [t[:m.start()] + x + t[m.end():] for x in reversed(m.group(1).split(","))]
    return out


def full(path: str, cur: str) -> list[str]:
    """The parts of a path, joined to the folder the line stands in. A part may be a wildcard."""
    path = re.sub(r"(?i)^(?:[\w.]+\\)?filesystem::|^file:/*(?=[a-z]:|/)", "", path.strip()).replace("\\", "/")
    path = re.sub(r"^//[?.]/(?:UNC/)?", "", path)
    path = re.sub(r"(?i)^(?://)?(?:localhost|127\.0\.0\.1|wsl[.$\w]*/\w+|[\w.-]+(?=/[a-z]\$))/([a-z])\$", r"\1:", path)
    path = re.sub(r"(?i)^/(?:mnt|cygdrive)/([a-z])(?=/|$)", r"\1:", path)
    path = re.sub(r"(?i)^([a-z]:)$", r"\1/", path)
    path = as_glob(path)
    if path[:1] == UNKNOWN or cur[:1] == NOWHERE and not re.match(r"[A-Za-z]:|/|~", path):
        path = (cur if path[:1] != UNKNOWN else NOWHERE) + "/" + path.lstrip(UNKNOWN)
        parts = os.path.normpath("/" + path).replace("\\", "/").split("/")
    else:
        parts = hl.resolve(path, cur).replace("\\", "/").split("/")
    parts = [re.sub(r"(?<=.):.*", "", p) if n else p for n, p in enumerate(p for p in parts if p)]
    parts = [re.sub(r"~\d(\.\w*)?$", lambda m: "*" + (m.group(1) or "") + "*", p.rstrip(". ") or p) for p in parts]
    if {p.lower() for p in parts} & {OBS, "appdata", ".config", "application support"}:  # it names the way there
        parts = [p.replace(UNKNOWN, "*") for p in parts]
    return parts


def part_matches(part: str, target: str, strict: bool) -> bool:
    if target == "*":
        return not strict or any(c in part for c in "*?[")
    names = KEYS if target == KEY else (target.lower(),)
    return any(fnmatch.fnmatchcase(n, part.lower()) for n in names)


def below(parts: list[str], target: list[str], strict: bool = False) -> list[str] | None:
    """What is left of `target` below the path `parts`, level by level, or None when it is not on the way."""
    if parts.count("**") > 1:  # each one tries every level: one stands for a row of them, and three for any number
        parts = [p for n, p in enumerate(parts) if p != "**" or parts[n - 1:n] != ["**"]]
        parts = parts if parts.count("**") < 4 else ["**"]
    if not parts:
        return target
    if parts[0] == "**":
        left = [r for r in (below(parts[1:], target[i:], strict) for i in range(len(target) + 1)) if r is not None]
        return min(left, key=len) if left else None
    if target and part_matches(parts[0], target[0], strict):
        return below(parts[1:], target[1:], strict)
    return None


def reach(path: str, cur: str) -> list[tuple[bool, list[str], list[str]]]:
    """For each key file the path leads to: whether the path is in OBS's own folder, what is left of the way,
    and the whole way. A wide folder counts only when an OBS folder is there."""
    if not path or len(path) > 4000:
        return []
    parts, out = full(path, cur), []
    low = [p.lower() for p in parts]
    for whole, present in roots():
        rest = below(parts, whole)
        if rest is not None and (present or OBS in low):
            out.append((len(rest) <= 4 and any("obs" in p for p in low), rest, whole))
    if OBS in low and not any(own for own, _, _ in out):  # another user's, another system's or a portable one
        at = len(low) - 1 - low[::-1].index(OBS)
        up, tail = low[:at], parts[at + 1:]
        for target in (BELOW, ["config", OBS] + BELOW):
            rest = below(tail, target)
            if rest is None or up[-1:] == ["obsproject"] or "://" in path:
                continue
            real = "/".join(parts[:at + 1])
            real = real if re.match(r"[A-Za-z]:|" + NOWHERE, real) else "/" + real
            if up[-1:] in (["roaming"], [".config"], ["application support"]) or up[-2:] == [OBS, "config"]:
                own = True
            elif os.path.isdir(real):
                own = any(os.path.isdir(real + "/" + d) for d in ("basic", "config"))
            elif os.path.isdir(os.path.dirname(real)):  # its parent is there and it is not
                own = False
            else:  # not there: a relative name is a folder of the project, a full path is not known to be one
                own = up == [NOWHERE] or not real.lower().startswith("/".join(full(".", cur)).lower().rstrip("/") + "/")
                own = own and not (os.name != "nt" and real.startswith("/".join(full(".", cur))))
            if own:
                out.append((True, rest, parts[:at + 1] + target))
    return out


# File types of rg, ag and the Grep tool that hold no .json file. Any other name may.
PLAIN_TYPES = set("py python rust js ts tsx jsx md markdown txt go java c cpp h hpp html css sass sh bash yaml yml toml lua "
                  "ruby php sql swift kotlin cs csharp xml make cmake docker log tex ps powershell vim svelte vue r "
                  "scala perl dart csv cfg ini gd".split())


class Filter:
    """The file filters of one search: patterns to take, to shut out, file types, and how deep it goes."""

    def __init__(self) -> None:
        self.globs: list[str] = []
        self.types: list[str] = []
        self.out: list[str] = []
        self.depth = 99

    def add(self, glob: str) -> None:
        if glob.startswith("!"):
            self.out.append(glob[1:])
        else:
            self.globs.append(glob)
            if not re.fullmatch(r"\*\.[\w{},]+", glob):
                self.out = []  # a later pattern can take a folder back in

    def admits(self, whole: list[str], own: bool) -> bool:
        if self.globs:
            return any(may_match(g, whole, own) for g in self.globs)
        return not self.types or any(t.lower() not in PLAIN_TYPES for t in self.types)

    def shuts(self, rest: list[str]) -> bool:
        """Whether a folder on the way is shut out by its exact name (`!AppData`, `--exclude-dir=AppData`), or the
        key file and its backup both by theirs (`!*.json*`)."""
        if any("/" not in g and all(fnmatch.fnmatchcase(k, as_glob(g.lower())) for k in KEYS) for g in self.out):
            return True
        names = (re.sub(r"^\*\*/|/(?:\*\*)?$", "", re.sub(r"/(?:\*\*)?$", "", g)) for g in self.out)
        return any(n in rest[:-1] for n in names if n and not any(c in n for c in "*?[/"))


def may_match(glob: str, whole: list[str], own: bool) -> bool:
    """Whether a file pattern can take the key file: by its name, or by its way from any folder above."""
    if UNKNOWN in glob:
        return True
    for form in {glob.replace("\\", ""), glob.replace("\\", "/")}:
        for g in braces(as_glob(form)):
            comps = [c for c in (g + "**" if g.endswith("/") else g).split("/") if c and c != "."]
            if len(comps) == 1 and (comps[0] == "**" or part_matches(comps[0], KEY, False)):
                return True
            if len(comps) > 1 and any(below(comps, whole[s:], strict=not own) == [] for s in range(len(whole))):
                return True
    return False


# One shell line, parted into commands. A word is a list of pieces: ("b", text) plain, ("q", text) quoted,
# ("v", name, quoted) a variable, ("s", opener, text) a group or substitution, (",",) PowerShell's list comma.
class Cmd:
    def __init__(self, op: str = "") -> None:
        self.op, self.words, self.reads, self.raw, self.call = op, [], [], "", False


PS_CONTROL = {"foreach", "for", "if", "elseif", "while", "until", "switch", "catch", "param", "function", "filter"}
VAR = {False: re.compile(r"\{([!#]?)(\w+|[@*#?!$-])([^{}]*)\}|([A-Za-z_]\w*|\d)|([@*#?!$-])"),
       True: re.compile(r"\{()([^{}]+)()\}|((?:\w+:)?\w+)|([$?^])")}
CMD_VAR = re.compile(r"(?i)%(" + "|".join(HOME_NAMES) + r")%")
CLOSER = {"(": ")", "{": "}", "`": "`"}
REDIRECT = re.compile(r"<<<|<<-?|<&\d?-?|<>|<|>&\d-?|>>|>\||>&|>")


def close_of(text: str, i: int, ps: bool, opener: str) -> int:
    """Where the bracket opened just before `i` closes; len(text) when it does not."""
    depth, n, shut = 1, len(text), CLOSER[opener]
    while i < n:
        c = text[i]
        if c == ("`" if ps else "\\"):
            i += 1
        elif opener == "`" and c != "`":
            pass
        elif c == "'":
            j = text.find("'", i + 1)
            i = n if j < 0 else j
        elif c == '"':
            i = close_quote(text, i + 1, ps)
        elif c == shut:
            depth -= 1
            if not depth:
                return i
        elif c == opener:
            depth += 1
        i += 1
    return n


def close_quote(text: str, i: int, ps: bool) -> int:
    n = len(text)
    while i < n and text[i] != '"':
        if text[i] == ("`" if ps else "\\"):
            i += 1
        elif text.startswith("$(", i):
            i = close_of(text, i + 2, ps, "(")
        i += 1
    return min(i, n)


def variable(text: str, i: int, ps: bool, quoted: bool) -> tuple[tuple, int] | None:
    """The piece a `$` or `%` at `i` starts, and where it ends."""
    if text[i] == "%":
        m = CMD_VAR.match(text, i)
        return (("v", "%" + m.group(1), quoted), m.end()) if m else None
    if text.startswith("$((", i) and not ps:
        j = text.find("))", i)
        return ("q", "0"), (len(text) if j < 0 else j + 2)
    if text.startswith("$(", i):
        j = close_of(text, i + 2, ps, "(")
        return ("s", "$(", text[i + 2:j]), j + 1
    m = VAR[ps].match(text, i + 1)
    if not m:
        return None
    name = m.group(2) or m.group(4) or m.group(5)
    return (("v", name, quoted, m.group(3) or "") if m.group(1) != "#" else ("q", "0")), m.end()


def in_quotes(text: str, ps: bool) -> list[tuple]:
    """The pieces of a double-quoted text."""
    out, buf, i = [], "", 0
    while i < len(text):
        c, got = text[i], None
        if c == ("`" if ps else "\\") and i + 1 < len(text) and (ps or text[i + 1] in '$`"\\\n'):
            buf, i = buf + text[i + 1], i + 2
            continue
        if c in "$%":
            got = variable(text, i, ps, True)
        elif c == "`" and not ps:
            j = close_of(text, i + 1, ps, "`")
            got = ("s", "$(", text[i + 1:j]), j + 1
        if got:
            out += [("q", buf), got[0]]
            buf, i = "", got[1]
        else:
            buf, i = buf + c, i + 1
    return out + [("q", buf)]


def parse(text: str, ps: bool) -> list[Cmd]:
    text = re.sub(r"(?i)\[(?:system\.)?environment\]::getfolderpath\(\s*['\"]applicationdata['\"]\s*\)", "$env:APPDATA",
                  text) if "getfolderpath" in text.lower() else text
    cmds: list[Cmd] = []
    cmd, word, into, i, n, start = Cmd(), None, "words", 0, len(text), 0

    def end_word() -> None:
        nonlocal word, into
        if word is not None:
            if into == "words":
                cmd.words.append(word)
            elif into != "out":
                cmd.reads.append((into, word))
            word, into = None, "words"

    def end_cmd(op: str, at: int) -> None:
        nonlocal cmd, start
        end_word()
        if cmd.words or cmd.reads:
            cmd.raw = text[start:at].strip()
            cmds.append(cmd)
            cmd = Cmd(op)
        elif cmd.op != "|":
            cmd = Cmd(op)
        start = at

    def add(piece: tuple) -> None:
        nonlocal word
        word = (word or []) + [piece]

    while i < n:
        c = text[i]
        two = text[i:i + 2]
        fresh = word is None
        if c in " \t\r" or c == "\n" and ps and word and word[-1][0] == ",":
            if not (ps and word and word[-1][0] == ","):
                end_word()
            i += 1
        elif c == ("`" if ps else "\\"):
            nxt = text[i + 1:i + 2]
            if nxt not in ("\n", "\r"):
                add(("b", (c if not ps and (nxt.isalnum() or nxt in "._-") else "") + nxt))
            i += 2 + (text[i + 1:i + 3] == "\r\n")
        elif two in ("&&", "||", "|&", ";;"):
            end_cmd("|" if two == "|&" else two, i)
            i, start = i + 2, i + 2
        elif two == "&>":
            end_word()
            into, i = "out", i + (3 if text.startswith(">", i + 2) else 2)
        elif c == "&" and ps and not cmd.words and fresh:
            cmd.call, i = True, i + 1
        elif c in ";\n&|":
            end_cmd("|" if c == "|" else ";", i)
            i, start = i + 1, i + 1
        elif c in "<>" and i + 1 < n and text[i + 1] == "(" and not ps:
            j = close_of(text, i + 2, ps, "(")
            add(("s", c + "(", text[i + 2:j]))
            i = j + 1
        elif c in "<>":
            if word and len(word) == 1 and re.fullmatch(r"\d|\*", str(word[0][1])):
                word = None
            end_word()
            m = REDIRECT.match(text, i)
            into = {"<<<": "text", "<": "file", "<>": "file"}.get(m.group(), "out")
            if re.search(r"&\d|<&", m.group()):
                into = "words"
            i = m.end()
        elif c == "'":
            if ps and word and word[-1] == ("b", "@"):
                j = text.find("\n'@", i)
                j = n if j < 0 else j
                word[-1] = ("q", text[i + 1:j])
                i = j + 3
                continue
            j = text.find("'", i + 1)
            while ps and 0 <= j < n - 1 and text[j + 1] == "'":
                j = text.find("'", j + 2)
            j = n if j < 0 else j
            if word and word[-1] == ("b", "$") and not ps:
                word.pop()
            add(("q", text[i + 1:j].replace("''", "'") if ps else text[i + 1:j]))
            i = j + 1
        elif c == '"':
            here = ps and word and word[-1] == ("b", "@")
            j = text.find('\n"@', i) if here else close_quote(text, i + 1, ps)
            j = n if j < 0 else j
            word = (word or [])[:-1] if here else word or []
            word += in_quotes(text[i + 1:j], ps)
            i = j + (3 if here else 1)
        elif c == "`":
            j = close_of(text, i + 1, ps, "`")
            add(("s", "$(", text[i + 1:j]))
            i = j + 1
        elif c in "$%" and (got := variable(text, i, ps, False)):
            add(got[0])
            i = got[1]
        elif c == "(":
            j = close_of(text, i + 1, ps, "(")
            inner = text[i + 1:j]
            plain = "".join(p[1] for p in word) if word and all(p[0] == "b" for p in word) else ""
            if ps and plain.lower() in PS_CONTROL:
                end_word()
                fresh = True
            if word and word[-1] == ("b", "@"):
                word.pop()
                fresh = True
            if fresh and (ps or not cmd.words):
                add(("s", "(", inner))
            elif not ps and plain.endswith("="):
                add(("s", "arr", inner))
            elif not ps and not inner.strip():  # `name ()`: a function, its body is read as it stands
                word = None
                cmd.words = []
            elif not ps and plain[-1:] in ("?", "*", "+", "@", "!"):
                add(("b", "(" + inner + ")"))
            else:
                add(("s", "call" if ps else "(", inner))
            i = j + 1
        elif c == "{" and ps and word and word[-1] == ("b", "@"):
            j = close_of(text, i + 1, ps, "{")
            word[-1] = ("s", "{", text[i + 1:j].replace("=", " ; "))
            i = j + 1
        elif c == "{" and (ps or fresh and text[i + 1:i + 2].isspace()):
            if word and word[-1][0] != ",":  # `%{ … }`, `else{ … }`
                end_word()
            j = close_of(text, i + 1, ps, "{")
            add(("s", "{", text[i + 1:j]))
            i = j + 1
        elif c == ")" or c == "}" and (ps or fresh):
            end_cmd(";", i)
            i, start = i + 1, i + 1
        elif c == "," and ps:
            if fresh and cmd.words:
                word = cmd.words.pop()
            add((",",))
            i += 1
        elif c == "=" and ps and word and word[0][0] in "vb" and not cmd.words and text[i + 1:i + 2] != "=" and \
                "".join(str(p[1]) for p in word if len(p) > 1)[:1] != "-":
            end_word()
            cmd.words.append([("b", "=")])
            i += 1
        else:
            m = re.compile(r"[^\s'\"`$%\\;&|<>(){},=@]+" if ps else r"[^\s'\"`$%\\;&|<>(){}]+").match(text, i)
            piece = m.group() if m else c
            if word and word[-1][0] == "b" and piece != "@":
                word[-1] = ("b", word[-1][1] + piece)
            else:
                add(("b", piece))
            i += len(piece)
    end_cmd("", n)
    return cmds


class Out:
    """What a command hands on: 2 when it is names that lead to the key file, 1 when it is the names in a wide
    folder; its text where that is known; and whether it comes through a pipe."""

    def __init__(self, level: int = 0, vals: list[str] | None = None, piped: bool = False) -> None:
        self.level, self.vals, self.piped = level, vals, piped
        self.blocks: list[str] = []  # script blocks a variable then holds


class W:
    """One word after the shell has worked it out: every value it may have."""

    def __init__(self, vals: list[str], taint: int = 0, blocks: list[str] | None = None, sub: int = 0) -> None:
        self.vals, self.taint, self.blocks, self.sub = [short(v) for v in vals[:4096]] or [""], taint, blocks or [], sub
        self.text, self.feed = self.vals[0], 0  # feed: the level of a `<( … )` in it

    def value(self, cut) -> W:
        return W([cut(v) for v in self.vals], self.taint, self.blocks)


GREPS = {"grep", "egrep", "fgrep", "zgrep", "rgrep", "ugrep", "ug"}
RGS = {"rg", "ag", "ack", "pt"}
SLS = {"select-string", "sls"}
GCI = {"get-childitem", "gci"}
CDS = {"cd", "chdir", "pushd", "set-location", "sl", "push-location"}
READERS = {"cat", "type", "gc", "get-content", "more", "less", "head", "tail", "bat", "tac", "nl", "strings", "sed", "awk",
           "gawk", "mawk", "jq", "yq", "cut", "sort", "uniq", "tr", "column", "fold", "paste", "rev", "fzf", "base64", "xxd",
           "od", "hexdump", "grep", "format-hex", "fhx", "import-csv", "convertfrom-json", "convertfrom-stringdata"}
# These read their standard input as text: a list of names piped to one is printed, not opened.
TEXT_SH = READERS - {"get-content", "gc", "type", "import-csv", "format-hex", "fhx"} | {"tee", "clip", "wc", "clip.exe"}
TEXT_PS = set("select select-object where where-object ? sort sort-object measure measure-object measure-command group "
              "group-object format-table ft format-list fl format-wide fw format-custom out-string out-host oh out-null out-file "
              "out-gridview ogv convertto-json convertto-csv convertto-html convertto-xml export-csv epcsv export-clixml tee "
              "tee-object set-content sc add-content ac set-clipboard scb clip compare-object diff get-unique gu get-member gm "
              "tail head wc fzf findstr rg grep sed awk jq cut tr uniq nl join-string foreach-object foreach %".split())
# Prints no file's text, whatever it is given.
HARMLESS = set("test [ [[ mkdir md new-item ni stat du echo printf write-output write write-host write-verbose write-error "
               "write-warning pwd get-location gl basename dirname realpath readlink cygpath file wc explorer explorer.exe "
               "invoke-item ii get-item gi resolve-path rvpa convert-path split-path join-path test-path rm rmdir rd del erase "
               "remove-item ri touch chmod chown icacls attrib get-acl df true false : exit sleep start-sleep date get-date "
               "get-filehash sha256sum sha1sum md5sum cksum cmp set-content sc add-content ac out-file out-null clear-host cls "
               "get-itemproperty gp tee tee-object unset shift break continue return wait trap type which where.exe command "
               "get-command gcm hash alias rename-item rni ren get-psdrive get-volume set-strictmode set-variable tput".split())
HANDS_ON = {"echo", "printf", "write-output", "write", "realpath", "readlink", "cygpath", "get-item", "gi", "resolve-path",
            "rvpa", "convert-path", "join-path", "get-itemproperty", "gp"}
LISTERS = GCI | {"ls", "dir", "ll", "tree", "du", "vdir", "exa", "eza", "lsd"}
COPIES = set("cp mv copy move copy-item cpi move-item mi robocopy xcopy rsync scp ln install expand-archive".split())
STARTS = (set(hl.LAUNCHERS) | {"busybox", "wsl", "doas", "unbuffer"}) - {"xargs", "strace"}
SHELLS = {"sh", "bash", "zsh", "dash", "ksh", "ash"}
CODERS = re.compile(r"^(?:python3?|py|node|deno|bun|perl|ruby|php)$")
SH_CONTROL = {"then", "do", "else", "elif", "if", "while", "until", "!", "time", "{", "}", "for", "select", "case", "function"}
SAFE_TYPE = re.compile(r"^(?:environment|string|math|datetime|timespan|regex|convert|guid|text\..*|int\d*|long|version|uri|"
                       r"char|array|console|security\..*)$")
SAFE_METHOD = re.compile(r"^(?:tostring|replace|split|trim\w*|substring|startswith|endswith|contains|tolower\w*|toupper\w*|"
                         r"get(?:type|files|directories|filesysteminfos|enumerator|hashcode|lastwritetime\w*)|enumerate\w+|join|"
                         r"foreach|where|add|addrange|remove\w*|insert|equals|compareto|indexof|lastindexof|padleft|padright|"
                         r"toarray|clone|refresh|exists|delete|clear|reverse|sort|format|matches?|ismatch)$")
GREP_LONGS = set("regexp file max-count after-context before-context context include exclude exclude-dir exclude-from "
                 "devices directories binary-files label group-separator".split())
GREP_FLAGS = ("recursive", "dereference-recursive", "files-with-matches", "files-without-match", "count", "quiet", "silent",
              "color", "colour", "line-number", "ignore-case", "help", "version")
RG_LONGS = set("after-context before-context context color colors context-separator dfa-size-limit encoding engine "
               "field-context-separator field-match-separator generate glob hostname-bin hyperlink-format iglob ignore-file "
               "max-columns max-count max-depth maxdepth max-filesize path-separator pre pre-glob regex-size-limit regexp file "
               "replace sort sortr threads type type-add type-clear type-not".split())
NAMES_ONLY = set("l L c q files-with-matches files-without-match count count-matches quiet silent".split())
FINDSTR = re.compile(r"(?i)^(?:/{1,2}|-)([a-z]*?)(?:([cgdfa]):(.*))?$")
PS_VALUES = re.compile(r"^-(?:er\w*a\w*|ea|wa|ev|ov|ob|pv|warninga\w*|informationa\w*|infa|outv\w*|outb\w*|pipelinev\w*|"
                       r"at[tr]\w*|enc\w*|co(?:n\w*)?|cu\w*|totalcount|to\w*|tail|la\w*|readc\w*|del\w*|str\w*|cred\w*|"
                       r"stackn\w*|property|first|skip|last|value|na(?:me)?)$")


def options(ws: list[W], shorts: str, longs: set[str], flags: tuple = ()) -> tuple[list[tuple[str, W]], list[W]]:
    """The options of a line, each with its value, attached or in the next word, and the other words."""
    opts, rest, i = [], [], 0
    while i < len(ws):
        w, t = ws[i], ws[i].text
        i += 1
        if t == "--":
            return opts, rest + ws[i:]
        if t.startswith("--"):
            name, eq, _ = t[2:].partition("=")
            if flags and name not in longs and name not in flags:
                name = next((x for x in sorted(longs | set(flags)) if x.startswith(name)), name)
            if eq:
                opts.append((name, w.value(lambda v: v.partition("=")[2])))
            elif name in longs and i < len(ws):
                opts.append((name, ws[i]))
                i += 1
            else:
                opts.append((name, W([""])))
        elif t[:1] == "-" and len(t) > 1:
            for j, c in enumerate(t[1:], 2):
                if c not in shorts:
                    opts.append((c, W([""])))
                    continue
                if t[j:]:
                    opts.append((c, w.value(lambda v, j=j: v[j:].removeprefix("="))))
                elif i < len(ws):
                    opts.append((c, ws[i]))
                    i += 1
                break
        else:
            rest.append(w)
    return opts, rest


def ps_args(ws: list[W], names: dict[str, str], order: tuple[str, ...]) -> tuple[dict[str, W], set[str]]:
    """PowerShell's parameters by name (`names`: a pattern of its short forms), then the words by position."""
    got: dict[str, W] = {}
    flags, free, i = set(), [], 0
    while i < len(ws):
        w, t = ws[i], ws[i].text.lower()
        i += 1
        if not re.match(r"[-\u2013\u2014][a-z?]", t):
            free.append(w)
            continue
        t, colon, _ = ("-" + t[1:]).partition(":")
        name = next((n for n, pattern in names.items() if re.fullmatch(pattern, t[1:])), "")
        if colon:
            got[name or t] = w.value(lambda v: v.partition(":")[2])
        elif (name or PS_VALUES.match(t)) and i < len(ws):
            got[name or t] = ws[i]
            i += 1
        else:
            flags.add(t[1:])
    for w in free:
        name = next((n for n in order if n not in got and not (n == "path" and "literal" in got)), "")
        if name:
            got[name] = w
        else:
            got["path"] = W(got["path"].vals + w.vals, max(got["path"].taint, w.taint)) if "path" in got else w
    return got, flags


SLS_ARGS = {"path": r"pat?h?|pspath", "literal": r"l|lit\w*|lp", "pattern": r"patt\w*", "include": r"i|in|inc\w*",
            "exclude": r"e|ex|exc\w*"}
GCI_ARGS = {"path": r"p|pat?h?|pspath", "literal": r"l|lit\w*|lp", "filter": r"fil?|filt\w*", "include": r"i|in|inc\w*",
            "exclude": r"e|ex|exc\w*", "depth": r"d|de\w*"}
COPIER = r"copy|\bcp(?:sync)?\b|\bmove\b|rename|link|archive"
READ_CODE = re.compile(r"open|read|load|system|subprocess|spawn|exec|get-content|\bgc\b|\bcat\b|" + COPIER, re.I)
COPY_CODE = re.compile(COPIER, re.I)


def code_reads(text: str) -> bool:
    """Whether a program's text opens files on the way to the key: it names OBS's folder in one of the places
    the program keeps it, and a word that reads."""
    low = text.lower()
    if OBS not in low or not READ_CODE.search(low) or not re.search(r"appdata|roaming|\.config|application support", low):
        return False
    low = low.replace("\\\\", "/")
    # `join('a', 'b')` makes one path of its words, `copytree('a', 'b')` takes two
    for link in ("+/,.", "+/.")[:2 if COPY_CODE.search(low) else 1]:
        paths = re.sub(r"['\"]\s*\)?\s*[" + link + r"]*\s*(?:joinpath\()?\s*[rbf]?['\"]", "/", low).replace("\\", "/")
        if any(below([p for p in m.group(1).split("/") if p], BELOW) is not None
               for m in re.finditer(OBS + r"([^'\"\s),;]*)", paths)):
            return True
    return False


def split_plus(word: list[tuple]) -> list[list[tuple]]:
    """`'a'+'b'` in an expression is three words, also without blanks."""
    out: list[list[tuple]] = [[]]
    for p in word:
        if p[0] == "b" and p[1][:1] == "+" and out[-1]:
            out += [[("b", "+")], [("b", p[1][1:])] if p[1][1:] else []]
        else:
            out[-1].append(p)
    return [w for w in out if w]


def joined(parts: list[list[str]], mark: str = "/") -> list[str]:
    out = [""]
    for n, vals in enumerate(parts):
        out = [short(a + (mark if n else "") + v) for a in out for v in vals][:32]
    return out


def guarded(text: str) -> str:
    return text.translate({123: 2, 44: 3, 125: 4})  # quoted braces and commas are no brace list


def bare_text(text: str) -> str:
    return text.translate({2: 123, 3: 44, 4: 125})


class Walk:
    """Works a shell text out command by command (variables, folders, pipes, loops, blocks) and raises Found at
    the first one that can print the key file."""

    def __init__(self, cwd: str, ps: bool) -> None:
        self.cur, self.ps, self.depth = cwd or "", ps, 0
        self.vars: dict[str, W] = {}
        self.dirs: list[str] = []
        self.item: W | None = None  # `$_`

    # ---- words
    def lookup(self, name: str) -> W:
        if name[:1] == "%":
            return W([folder(name[1:])])
        key = re.sub(r"(?i)^(?:script|global|local|private|variable):", "", name)
        key = key.lower() if self.ps else key
        if self.ps and key in ("_", "psitem", "input"):
            return self.item or W([UNKNOWN])
        if key in self.vars:
            return self.vars[key]
        env = key[4:].upper() if self.ps and key.startswith("env:") else key
        if env.upper() in HOME_NAMES and (not self.ps or key == "home" or key.startswith("env:")):
            return W([folder(env)])
        if key in ("PWD", "pwd"):
            return W([self.cur or os.getcwd()])
        return W([""]) if self.ps and key in ("null", "true", "false") else W([UNKNOWN])

    def variable(self, p: tuple) -> W:
        got, more = self.lookup(p[1]), p[3] if len(p) > 3 else ""
        if more[:1] in (":", "-") and got.vals == [UNKNOWN] and more.lstrip(":")[:1] in ("-", "="):
            return self.value([("q", "")] + in_quotes(more.lstrip(":")[1:], False))[0]
        swap = re.match(r"//?([^/]+)/(.*)$", more)
        return got.value(lambda v: swapped(v, swap.group(1), swap.group(2))) if swap else got

    def value(self, word: list[tuple]) -> list[W]:
        """The words one written word stands for, each with all the values it can have."""
        done, alts, taint, blocks, extra, feed = [], [""], 0, [], [], 0
        used = many = False
        for k, p in enumerate(word):
            kind, nxt = p[0], word[k + 1:k + 2]
            call = nxt[0][2] if nxt and nxt[0][:2] == ("s", "call") else None
            if kind == ",":
                done, alts = done + alts, [""]
                continue
            if self.ps and kind == "b":
                before = word[k - 1][0] if k else ""
                kinded = re.match(r"\[([\w.]+)(?:\[\])?\](?:::(\w+))?", p[1]) if alts == [""] else None
                if before in ("v", "s") or before == "q" and call is not None:
                    got = self.member(p[1], W(alts, taint), call)
                    alts, taint, used = got.vals, got.taint, True
                    continue
                if kinded and kinded.group(2):
                    got = self.static(kinded.group(1).lower(), kinded.group(2).lower(), self.args(call or ""))
                    alts, taint, used = got.vals, max(taint, got.taint), True
                    continue
                if kinded:
                    p = ("b", p[1][kinded.end():])
            if kind in ("b", "q"):
                got = W([p[1] if self.ps or kind == "b" else guarded(p[1])])
            elif kind == "v":
                got = self.variable(p)
                if got.sub and len(word) == 1:
                    many = True
                elif not self.ps and not p[2]:
                    many = many or len(word) == 1 and any(" " in v for v in got.vals)
                got = W([v if self.ps else guarded(v) for v in got.vals], got.taint, got.blocks)
            elif p[1] == "{":
                got, blocks = W(["{}"]), blocks + [p[2]]
            elif p[1] == "call":
                if not used:
                    extra += self.args(p[2])
                used = False
                continue
            elif p[1] == "arr":
                items = [w for c in parse(p[2], False) for word_ in c.words for w in self.value(word_)]
                got, many = W([v for w in items for v in w.vals], max([w.taint for w in items], default=0)), True
            elif p[1] in ("<(", ">("):
                out = self.nested(p[2])
                feed, got = max(feed, out.level), W(["/dev/fd/63"])
            else:
                out = self.nested(p[2])
                got = W(out.vals or [UNKNOWN], out.level)
                many = many or not self.ps and len(word) == 1 and len(got.vals) > 1
            taint, blocks = max(taint, got.taint), blocks + got.blocks
            alts = [short(a + v) for a in alts for v in got.vals][:64]
        vals = done + alts
        if self.ps:
            out = [W(vals, taint, blocks)]
        else:
            vals = [bare_text(x) for v in vals for x in (braces(v) if "{" in v else [v])]
            if many:
                vals = [x for v in vals for x in (v.split() if word[0][0] == "v" and not word[0][2] else [v])]
            split = many or len(vals) > 1 and any(p[0] == "b" and "{" in p[1] for p in word)
            out = [W([v], taint, blocks) for v in vals] if split else [W(vals, taint, blocks)]
        out[0].feed = feed
        return out + extra

    def nested(self, text: str) -> Out:
        cur, dirs = self.cur, list(self.dirs)
        out = self.run(text, Out())
        if not self.ps:  # a subshell: its `cd` ends with it
            self.cur, self.dirs = cur, dirs
        return out

    def args(self, inner: str) -> list[W]:
        out = []
        for c in parse(inner, True):
            words, part = [], []
            for word in c.words:
                part = []
                for p in word:
                    if p[0] == ",":
                        out.append(self.expr(words + [part]))
                        words, part = [], []
                    else:
                        part.append(p)
                words += [part] if part else []
            if words:
                out.append(self.expr(words))
        return out

    def expr(self, words: list[list[tuple]]) -> W:
        ws = [w for word in words for x in split_plus(word) for w in self.value(x)]
        acc, op = W([""]), "+"
        for w in ws:
            if w.text == "+" or re.fullmatch(r"-[a-z]+", w.text):
                op = w.text.lower()
                continue
            taint, blocks = max(acc.taint, w.taint), acc.blocks + w.blocks
            if op == "+":
                acc = W([short(a + v) for a in acc.vals for v in w.vals][:32])
            elif op == "-f":
                most = max(map(len, w.vals))
                acc = W([re.sub(r"\{(\d+)[^}]*\}", lambda m: (w.vals + [UNKNOWN] * 99)[int(m.group(1)) % 99], a)
                         if len(a) + a.count("{") * most <= 2 * LONG else UNKNOWN for a in acc.vals])
            elif op == "-join":
                acc = W([w.text.join(acc.vals)])
            acc.taint, acc.blocks = taint, blocks
        return acc

    def member(self, text: str, w: W, call: str | None) -> W:
        """`.Name`, `.Method(...)` and `[0]` behind a value."""
        vals, taint = w.vals, w.taint
        while m := re.match(r"\??(?:\.|::)(\w+)|\[[^\]]*\]", text):
            text, name = text[m.end():], (m.group(1) or "").lower()
            if name and not text and call is not None:
                args = self.args(call)
                blocks = [b for a in args for b in a.blocks]
                if blocks:
                    taint = max(taint if name == "where" else 0, self.each(blocks, W(vals, taint)).level)
                elif not SAFE_METHOD.match(name):
                    for a in [W(vals, taint)] + args:
                        self.reads(a)
                    vals, taint = [UNKNOWN], 0
                elif name == "replace" and len(args) == 2:
                    vals = [swapped(v, args[0].text, args[1].text) if args[0].text else v for v in vals]
                elif name.startswith(("getf", "enumeratef")):
                    vals, taint = [UNKNOWN], self.lists(W(vals, taint), True)
            elif name in ("count", "length", "exists", "lastwritetime", "creationtime"):
                vals, taint = ["0"], 0
            elif name in ("parent", "directory", "directoryname"):
                vals = [os.path.dirname(v.replace("\\", "/")) for v in vals]
        return W([v + text for v in vals], taint)

    def static(self, kind: str, name: str, args: list[W]) -> W:
        """`[Type]::Name(...)`."""
        kind, first = kind.removeprefix("system."), args[0] if args else W([""])
        level = max([a.taint for a in args], default=0)
        if kind == "io.path":
            return W(joined([a.vals for a in args]) if name in ("combine", "join") else first.vals, level)
        if kind == "environment":
            return W([folder({"userprofile": "HOME", "applicationdata": "APPDATA",
                              "localapplicationdata": "LOCALAPPDATA"}.get(v.lower(), v)) for v in first.vals])
        if kind == "io.directory":
            if name in ("exists", "createdirectory", "delete"):
                return W(["0"])
            f = Filter()
            f.globs = args[1].vals if len(args) > 1 else []
            deep = any("alldirectories" in v.lower() or v in ("1", UNKNOWN) for a in args[2:] for v in a.vals)
            return W([UNKNOWN], self.lists(first, deep, f))
        if kind == "io.file" and re.match(r"exists|get|set|delete|write|append|create", name):
            return W(["0"])
        if kind in ("io.directoryinfo", "io.fileinfo") or SAFE_TYPE.match(kind):
            return W(first.vals if kind.startswith("io.") else [UNKNOWN], level)
        for a in args:
            self.reads(a)
        return W([UNKNOWN])

    # ---- what a path leads to
    def here(self) -> bool:
        return any(own for own, _, _ in reach(".", self.cur))

    def reads(self, w: W, deep: bool = False, f: Filter | None = None, names: bool = False) -> int:
        """Raises Found when reading `w` (and below it, `deep`) can print the key; else the level of its names."""
        f, level = f or Filter(), 0
        if w.taint == 2 or w.taint and deep:
            if not names:
                raise Found
            level = 2
        for v in w.vals:
            for own, rest, whole in reach(v, self.cur):
                if not f.admits(whole, own):
                    continue
                if not rest or own:
                    raise Found
                if deep and f.depth >= len(rest) and not f.shuts(rest):
                    if not names:
                        raise Found
                    level = 2
        return level

    def lists(self, w: W, deep: bool, f: Filter | None = None) -> int:
        """The level of the names a listing of `w` gives."""
        f, level = f or Filter(), 2 if w.taint and deep else w.taint
        for v in w.vals:
            for own, rest, whole in reach(v, self.cur):
                if f.admits(whole, own) and (own or not rest or deep and f.depth >= len(rest) and not f.shuts(rest)):
                    level = 2
                level = max(level, 1)
        return level

    # ---- commands
    def run(self, text: str, stdin: Out | None = None, ps: bool | None = None) -> Out:
        if self.depth > 12:
            if OBS in text.lower():
                raise Found(text)
            return Out()
        was, self.ps = self.ps, self.ps if ps is None else ps
        self.depth += 1
        try:
            return self.commands(parse(text, self.ps), stdin or Out())
        finally:
            self.depth, self.ps = self.depth - 1, was

    def heads(self, cmd: Cmd) -> list[str]:
        """The control words a bash command starts with."""
        out = []
        for word in cmd.words:
            if len(word) != 1 or word[0][0] != "b" or word[0][1] not in SH_CONTROL | {"done", "fi", "esac"}:
                break
            out.append(word[0][1])
            if word[0][1] in ("for", "select", "case", "function"):
                break
        return out

    def commands(self, cmds: list[Cmd], outer: Out) -> Out:
        fed: dict[int, list] = {}  # what `done < file` feeds goes to the loop's first command
        if not self.ps:
            opened = []
            for n, cmd in enumerate(cmds):
                for h in self.heads(cmd):
                    if h in ("while", "until", "for", "select", "if", "case"):
                        opened.append(n)
                    elif h in ("done", "fi", "esac") and opened:
                        fed[opened.pop()], cmd.reads = cmd.reads, []
        frames: list[list] = []  # [what the block reads, the level of what it wrote]
        total, vals, last, pending = 0, None, outer, ""
        for n, cmd in enumerate(cmds):
            hl.check_budget()
            piped = cmd.op == "|"
            stdin = last if piped else frames[-1][0] if frames else outer
            stdin = Out(stdin.level, stdin.vals, stdin.piped or piped)
            onward = n + 1 < len(cmds) and cmds[n + 1].op == "|"
            try:
                name = self.assigns(cmd) if self.ps else ""
                pending = name or (pending if piped else "")
                out = self.command(cmd, stdin, frames, fed.get(n, []))
            except Found as e:
                raise Found(str(e) or cmd.raw) from None
            last = out
            if onward:
                continue
            if pending:
                self.vars[pending] = W(out.vals or [UNKNOWN], out.level, getattr(out, "blocks", []))
                pending = ""
                continue
            if frames:
                frames[-1][1] = max(frames[-1][1], out.level)
            total = max(total, out.level)
            vals = ((vals or []) + out.vals)[:64] if out.vals else vals
        return Out(total, vals)

    def assigns(self, cmd: Cmd) -> str:
        """The variable a PowerShell line sets; the line keeps what is right of the sign."""
        if len(cmd.words) > 1 and cmd.words[1] in ([("b", "=")], [("b", "+=")]):
            names = [p[1] for p in cmd.words[0] if p[0] == "v"]
            if names:
                cmd.words = cmd.words[2:]
                return re.sub(r"(?i)^(?:script|global|local|private):", "", names[-1]).lower()
        return ""

    def command(self, cmd: Cmd, stdin: Out, frames: list[list], fed: list) -> Out:
        words = list(cmd.words)
        for into, word in fed + cmd.reads:
            stdin = self.feed(into, word)
        if self.ps:
            return self.ps_command(cmd, words, stdin)
        for h in self.heads(cmd):
            words = words[1:]
            if h in ("done", "fi", "esac"):
                stdin = Out(frames.pop()[1] if frames else 0)
                if not words:
                    return stdin
            elif h in ("while", "until", "if", "for", "select", "case"):
                frames.append([stdin, 0])
            if h == "case" or h == "function":
                words = [w for w in words if w[0][:2] == ("s", "{")]
            elif h in ("for", "select"):
                name = str(words[0][0][1]) if words else ""
                ws = [w for word in words[2:] for w in self.value(word)] or [W([UNKNOWN])]
                self.vars[name] = W([v for w in ws for v in w.vals][:64], max(w.taint for w in ws))
                return Out()
        while words and words[0][0][0] == "b" and (m := re.match(r"(\w+)(?:\[\w*\])?\+?=", words[0][0][1])):
            head, word = m.group(0), words.pop(0)
            got = self.value([("b", word[0][1][len(head):])] + word[1:])
            self.vars[m.group(1)] = W([v for w in got for v in w.vals], max(w.taint for w in got), sub=len(got) > 1)
        if not words:
            return Out(stdin.level if cmd.reads else 0, stdin.vals if cmd.reads else None)
        if len(words[0]) == 1 and words[0][0][0] == "s" and words[0][0][1] in "({":
            cur, dirs = self.cur, list(self.dirs)
            out = self.run(words[0][0][2], stdin)
            if words[0][0][1] == "(":
                self.cur, self.dirs = cur, dirs
            return out
        return self.execute([w for word in words for w in self.value(word)], stdin)

    def feed(self, into: str, word: list[tuple]) -> Out:
        got = self.value(word)[0]
        if into == "text":
            return Out(got.taint, got.vals, True)
        if not got.feed:
            self.reads(got)
        return Out(got.feed, None, True)

    def ps_command(self, cmd: Cmd, words: list, stdin: Out) -> Out:
        while words and words[0] in ([("b", "return")], [("b", "throw")]):
            words = words[1:]
        if not words:
            return stdin if cmd.op == "|" else Out()
        first, name = words[0][0], str(words[0][0][1]).lower()
        inner = [p for word in words[1:] for p in word if p[0] == "s"]
        control = PS_CONTROL | {"else", "try", "finally", "do", "begin", "process", "end"}
        if first[0] == "b" and name in control and not (name == "foreach" and (not inner or inner[0][1] != "(")):
            level = 0
            for p in inner:
                m = re.match(r"(?s)\s*\$(\w+)\s+in\s+(.*)$", p[2]) if name == "foreach" and p[1] == "(" else None
                out = self.run(m.group(2) if m else p[2], stdin)
                if m:
                    self.vars[m.group(1).lower()] = W(out.vals or [UNKNOWN], out.level)
                elif p[1] == "{":
                    level = max(level, out.level)
            return Out(level)
        if first[:2] == ("s", "{") or (cmd.call or first == ("b", ".")) and any(p[0] == "s" and p[1] == "{" for p in
                                                                               words[0] + [q for w in words[1:2] for q in w]):
            level = max([self.run(p[2], stdin).level for w in words for p in w if p[:2] == ("s", "{")], default=0)
            blocks = [p[2] for w in words for p in w if p[:2] == ("s", "{")]
            out = Out(level)
            out.blocks = blocks
            return out
        if not cmd.call and (first[0] in ("v", "q", "s") or first[0] == "b" and re.match(r"\[\w|[-!\d]", first[1])):
            got = self.expr(words)
            out = Out(max(got.taint, 0), got.vals if got.vals != [""] else None)
            out.blocks = got.blocks
            return out
        ws = []
        for word in words:
            splat = self.vars.get(str(word[0][1])[1:].lower()) if word[0][0] == "b" and word[0][1][:1] == "@" else None
            ws += self.splat(splat) if splat else self.value(word)
        return self.execute(ws, stdin)

    def splat(self, w: W) -> list[W]:
        if not w.blocks:
            return [W([v], w.taint) for v in w.vals]
        flat = [self.expr(c.words) for b in w.blocks for c in parse(b, True)]
        return [x for n, v in enumerate(flat) for x in ([W(["-" + v.text])] if n % 2 == 0 else [v])]

    def execute(self, ws: list[W], stdin: Out) -> Out:
        if not ws:
            return Out()
        outs = []
        for v in ws[0].vals[:8]:
            name = hl.prog(v) if re.search(r"\w", v) else v
            outs.append(self.program(name.lower(), ws[1:], stdin, ws))
        return max(outs, key=lambda o: o.level)

    def each(self, blocks: list[str], item: W) -> Out:
        """The blocks of ForEach-Object and kin, with `$_` set."""
        was, self.item = self.item, item
        level = max([self.run(b, Out(), ps=True).level for b in blocks], default=0)
        self.item = was
        return Out(level)

    def program(self, name: str, args: list[W], stdin: Out, ws: list[W]) -> Out:
        """One program with its words: what it prints of them, or Found."""
        texts = [a.text for a in args]
        name = "get-content" if name == "type" and self.ps else name
        if name in CDS | {"popd", "pop-location"}:
            return self.moves(name, args, stdin)
        if name in SHELLS or name in ("pwsh", "powershell", "eval", "iex", "invoke-expression", "cmd"):
            return self.shell(name, args, stdin)
        if name in ("start-process", "saps", "start"):
            return self.starts(args, stdin)
        if name in STARTS:
            return self.launches(name, ws, stdin)
        if name in GREPS:
            return self.grep(args, stdin, name == "rgrep")
        if name in RGS:
            return self.rg(name, args, stdin)
        if name == "git":
            return self.git(args, stdin)
        if name == "findstr":
            return self.findstr(args, stdin)
        if name in SLS:
            return self.sls(args, stdin)
        if name in GCI or name in ("ls", "dir") and (self.ps or name == "dir" and any(t[:1] == "/" for t in texts)):
            return self.gci(args, stdin)
        if name in LISTERS:
            return self.ls(name, args)
        if name == "find" and not re.match(r"(?i)/{1,2}[a-z]$|\"", texts[0] if texts else ""):
            return self.find(args)
        if name in ("fd", "fdfind"):
            return self.fd(args)
        if name in ("xargs", "parallel"):
            return self.xargs(args, stdin)
        if name in ("%", "foreach-object", "foreach"):
            blocks = [b for a in args for b in a.blocks]
            return self.each(blocks, W(stdin.vals or [UNKNOWN], stdin.level)) if blocks else stdin
        if name in ("read", "mapfile", "readarray"):
            for t in [t for t in texts if re.fullmatch(r"[A-Za-z_]\w*", t)] or ["REPLY", "MAPFILE"]:
                self.vars[t] = W(stdin.vals or [UNKNOWN], stdin.level, sub=int(name != "read"))
            return Out()
        if name in ("export", "local", "declare", "typeset", "readonly", "set-variable", "sv", "set"):
            return self.sets(name, args)
        if name in COPIES:
            return self.copies(name, args, stdin)
        if self.ps and name in TEXT_PS and name not in READERS | {"fzf"} or self.ps and name in ("sort", "sort-object"):
            if any(a.blocks for a in args):
                self.each([b for a in args for b in a.blocks], W(stdin.vals or [UNKNOWN], stdin.level))
            keeps = not name.startswith(("measure", "out-null", "group", "gm", "get-member"))
            return Out(max([a.taint for a in args] + [stdin.level]) if keeps else 0, stdin.vals)
        if name in HANDS_ON or name in ("dirname", "basename", "split-path"):
            return self.hands_on(name, args, stdin)
        if name in HARMLESS:
            if name in ("new-item", "ni") and re.search(r"(?i)-(?:target|value)\b", " ".join(texts)):
                self.other(name, args, Out())
            return Out()
        if hl.INTERPRETERS & {name} or name in ("deno", "bun"):
            script = next((t for t in texts if t[:1] != "-"), "")
            if script and own_file(script) and texts[0] == script:
                return Out()
            for n, t in enumerate(texts):
                if re.match(r"-\w*[ceEpnr]\w*$|--(?:eval|print)", t) and n + 1 < len(texts) and code_reads(texts[n + 1]):
                    raise Found
        return self.other(name, args, stdin)

    def other(self, name: str, args: list[W], stdin: Out) -> Out:
        """Any other program may print what it is given: each word and each value behind `=`, `:` or `@`."""
        text = stdin.level == 2 and name in (TEXT_PS if self.ps else TEXT_SH)
        files = False
        for a in args:
            for b in a.blocks:
                self.run(b)
            for v in {a.text} | set(a.vals):
                self.reads(W([v], a.taint))
                files = files or v[:1] != "-"
                m = re.match(r"-{0,2}[\w.-]+[=:]@?(.+)$|@(.+)$|-\w(.{4,})$", v)
                if m and not re.match(r"[A-Za-z]:", v):
                    self.reads(W([next(g for g in m.groups() if g)]))
        if stdin.level == 2 and not text:
            raise Found
        if self.here() and not (name in READERS | TEXT_SH and (files or stdin.piped)):
            raise Found
        return Out(stdin.level if text else 0)

    def moves(self, name: str, args: list[W], stdin: Out) -> Out:
        words = [a for a in args if not re.match(r"(?i)-[a-z@]+$|/d$|--$", a.text)]
        texts = [a.text.lower() for a in args]
        if any(t.startswith("-stackn") for t in texts):
            words = words[:-1]
        if name.startswith("pop") or words and words[0].text == "-" or texts == ["-"]:
            self.cur = self.dirs.pop() if self.dirs else self.cur
            return Out()
        if not words and stdin.vals:
            words = [W(stdin.vals, stdin.level)]
        if not words and not self.ps:
            words = [W(["~"])]
        if not words:
            return Out()
        w, was = words[0], self.cur
        v = next((v for v in w.vals if any(own for own, _, _ in reach(v, self.cur))), w.text)
        if w.taint == 2:
            self.cur = "/".join(roots()[0][0][:-4])
        elif UNKNOWN in v and OBS not in v.lower():
            self.cur = NOWHERE
        else:
            self.cur = "/".join(full(v, self.cur)) or "/"
            self.cur = self.cur + "/" if len(self.cur) == 2 else self.cur
        if os.name != "nt" and self.cur[:1] not in ("/", NOWHERE) or not re.match(r"[A-Za-z]:|/|" + NOWHERE, self.cur):
            self.cur = "/" + self.cur
        self.dirs.append(was)
        return Out()

    def shell(self, name: str, args: list[W], stdin: Out) -> Out:
        texts = [a.text for a in args]
        if name in ("eval", "iex", "invoke-expression"):
            words = [a for a in args if not re.match(r"(?i)-c\w*$", a.text)]
            for t in ([" ".join(a.text for a in words)] if name == "eval" else [v for a in words for v in a.vals]) or \
                    stdin.vals or []:
                self.run(t, Out())
            return Out()
        if name == "cmd":
            k = next((n for n, t in enumerate(texts) if re.match(r"(?i)/{1,2}[ckr]$", t)), len(texts))
            return self.batch(" ".join(texts[k + 1:]), stdin)
        if name in ("pwsh", "powershell"):
            k = next((n for n, t in enumerate(texts) if re.match(r"(?i)[-/]c(?:o\w*)?$", t)), None)
            k = k if k is not None else -1 if texts and texts[0][:1] != "-" and " " in texts[0] else None
            if k is None:
                return self.other(name, args, stdin)
            blocks = [b for a in args for b in a.blocks]
            return max([self.run(t, stdin, ps=True) for t in blocks or [" ".join(texts[k + 1:])]], key=lambda o: o.level)
        k = next((n for n, t in enumerate(texts) if re.match(r"-[a-z]*c[a-z]*$", t)), None)
        if k is None or k + 1 >= len(args):
            return self.other(name, args, stdin)
        was, more = dict(self.vars), args[k + 3:]
        self.vars.update({str(n): a for n, a in enumerate(args[k + 2:])})
        every = W([v for a in more for v in a.vals], max([a.taint for a in more], default=0), sub=1)
        self.vars.update({"@": every, "*": every})
        cur = self.cur
        out = max([self.run(t, stdin, ps=False) for t in args[k + 1].vals], key=lambda o: o.level)
        self.vars, self.cur = was, cur
        return out

    def batch(self, text: str, stdin: Out) -> Out:
        """cmd.exe: its `for`, then the rest as a shell line."""
        text = re.sub(r"(?i)(^|[&|(]\s*|\bdo\s+)type\b", r"\1cat", text.replace("\\", "/").replace("^", ""))
        m = re.search(r"(?is)\bfor\s+(/[rfdl]\b)?(.*?)%+(\w)\s+in\s*\((.*?)\)\s*do\s+(.*)$", text)
        if not m:
            return self.run(text, stdin, ps=False)
        kind, first, letter, inner, body = (m.group(1) or "").lower(), m.group(2).strip(), *m.group(3, 4, 5)
        if kind == "/r":
            f = Filter()
            f.globs = inner.split()
            path = first.strip("\" ") or "."
            item = W([UNKNOWN], max(self.lists(W([p]), True, f) for p in braces(path)))
        elif kind == "/f" and re.match(r"\s*['`]", inner):
            item = W([UNKNOWN], self.run(inner.strip(" '`"), Out(), ps=False).level)
        else:
            item = W(inner.split(), max(self.lists(W([p]), False) for p in inner.split() or ["-"]))
            if kind == "/f":
                self.reads(W(inner.split(), item.taint))
        self.vars["FORITEM"] = item
        return self.run(re.sub(r"%+(?:~\w*?)?" + letter + r"\b", "$FORITEM", body).strip("() "), stdin, ps=False)

    def starts(self, args: list[W], stdin: Out) -> Out:
        got, _ = ps_args(args, {"file": r"f\w*", "args": r"arg\w*|a", "dir": r"wo\w*", "verb": r"v|ve\w*",
                                "path": r"redirect\w*|r\w+"}, ("file", "args"))
        if "file" not in got or not self.ps:
            words = [a for a in args if not re.match(r"\"|/\w+$", a.text)]
            if len(words) < 2:
                return Out()
            return self.execute(words, stdin)
        cur = self.cur
        if "dir" in got:
            self.moves("cd", [got["dir"]], Out())
        given = got.get("args", W([""]))
        words = [W([v], given.taint) for x in given.vals for v in (hl.tokens(x) if " " in x else [x]) if v]
        words = [W([hl.unquote(w.text)], w.taint) for w in words]
        out = self.execute([got["file"]] + words, Out()) if words else Out()
        self.cur = cur
        return out

    def launches(self, name: str, ws: list[W], stdin: Out) -> Out:
        was, cur = self.ps, self.cur
        if name in ("busybox", "wsl"):
            k = 1
            while k < len(ws) and ws[k].text[:1] == "-":
                k += 2 if ws[k].text in ("-d", "-u", "--cd", "--distribution", "--user") else 1
            self.ps = False
        else:
            k = hl.behind_launcher([w.text or "''" for w in ws], 0)
        while k < len(ws) and hl.ASSIGNS.match(ws[k].text):
            k += 1
        for n, w in enumerate(ws[1:k], 1):
            m = re.match(r"-C(.*)$|--(?:chdir|cd)(?:=(.*))?$", w.text)
            if m:
                self.moves("cd", [W([m.group(1) or m.group(2)])] if m.group(1) or m.group(2) else ws[n + 1:n + 2], Out())
        out = self.execute(ws[k:], stdin)
        self.ps, self.cur = was, cur
        return out

    def search(self, rest: list[W], stdin: Out, deep: bool, f: Filter, names: bool, here: bool) -> Out:
        """A search of `rest`; with no path, of the folder it stands in (`here`) or of what is piped in."""
        if not rest and not here:
            return Out(stdin.level, piped=True)
        return Out(max(self.reads(w, deep, f, names) for w in rest or [W(["."])]))

    def grep(self, args: list[W], stdin: Out, deep: bool = False) -> Out:
        opts, rest = options(args, "efmABCdD", GREP_LONGS, GREP_FLAGS)
        keys, f = {k for k, _ in opts}, Filter()
        for k, w in opts:
            if k == "include":
                f.globs += w.vals
            elif k in ("exclude-dir", "exclude"):
                f.out += w.vals
            elif k in ("f", "file"):
                self.reads(w)
            elif k in ("d", "directories") and w.text.startswith("rec"):
                deep = True
        deep = deep or bool(keys & {"r", "R", "recursive", "dereference-recursive"})
        if not keys & {"e", "f", "regexp", "file"}:
            rest = rest[1:]
        return self.search(rest, stdin, deep, f, bool(keys & NAMES_ONLY), deep)

    def rg(self, name: str, args: list[W], stdin: Out) -> Out:
        opts, rest = options(args, "ABCEMTdefgjmrt" if name == "rg" else "ABCGgm", RG_LONGS)
        keys, f = {k for k, _ in opts}, Filter()
        for k, w in opts:
            for v in w.vals:
                if k in ("g", "glob", "iglob"):
                    f.add(v)
                elif k in ("t", "type"):
                    f.types.append(v)
                elif k == "type-add":
                    f.types.append("?")
                elif k in ("d", "max-depth", "maxdepth", "depth") and v.isdigit():
                    f.depth = int(v)
                elif k in ("f", "file") and name == "rg":
                    self.reads(w)
        if keys & {"version", "V", "help", "h", "type-list"} and name == "rg":
            return Out()
        if "files" in keys or "g" in keys and name != "rg":
            return Out(max(self.lists(w, True, f) for w in rest or [W(["."])]))
        if not keys & {"e", "regexp"} and not (name == "rg" and keys & {"f", "file"}):
            rest = rest[1:]
        names = bool(keys & (NAMES_ONLY - {"L"})) and "json" not in keys
        return self.search(rest, stdin, True, f, names, not stdin.piped)

    def git(self, args: list[W], stdin: Out) -> Out:
        cur, k = self.cur, 0
        while k < len(args) and args[k].text[:1] == "-":
            if args[k].text == "-C" and k + 1 < len(args):
                self.moves("cd", [args[k + 1]], Out())
            k += 2 if args[k].text in ("-C", "-c", "--git-dir", "--work-tree") else 1
        rest = args[k + 1:]
        if args[k:] and args[k].text == "grep":
            deep = any(a.text == "--no-index" for a in rest)
            out = self.grep(rest, stdin, deep or not any(a.text[:1] != "-" for a in rest[1:]) and self.here())
        else:
            out = self.other("git", args[k:], stdin)
        self.cur = cur
        return out

    def findstr(self, args: list[W], stdin: Out) -> Out:
        flags, dirs, rest, pattern = "", [], [], False
        for w in args:
            m = FINDSTR.match(w.text)
            if not m:
                rest.append(w)
                continue
            flags, kind, value = flags + m.group(1).lower(), (m.group(2) or "").lower(), m.group(3) or ""
            pattern = pattern or kind in ("c", "g")
            if kind == "d":
                dirs = value.split(";")
            elif kind == "f" and value == "/" and stdin.level == 2:
                raise Found
            elif kind in ("f", "g"):
                self.reads(W([value]))
        rest, level, cur = rest if pattern else rest[1:], 0, self.cur
        if not rest:
            return Out(stdin.level)
        for d in dirs or [""]:
            if d:
                self.moves("cd", [W([d])], Out())
            for w in rest:
                level = max(level, self.reads(W(w.vals, w.taint), False, None, "m" in flags))
                for v in w.vals if "s" in flags else []:
                    head, _, last = v.replace("\\", "/").rpartition("/")
                    f = Filter()
                    f.globs = [last or "*"]
                    level = max(level, self.reads(W([head + "/" if head else "."]), True, f, "m" in flags))
            self.cur = cur
        return Out(level)

    def sls(self, args: list[W], stdin: Out) -> Out:
        got, flags = ps_args(args, SLS_ARGS, ("pattern", "path"))
        path, f = got.get("literal") or got.get("path"), Filter()
        f.globs = got["include"].vals if "include" in got else []
        if path is None:
            self.reads(W([""], stdin.level if stdin.level == 2 else 0))
            return Out()
        return Out(self.reads(path, False, f, any(x[0] == "q" for x in flags if x)))

    def gci(self, args: list[W], stdin: Out) -> Out:
        slashed = [a.text.lower() for a in args if re.match(r"/[a-z](?::.*)?$", a.text, re.I)]
        got, flags = ps_args([a for a in args if a.text.lower() not in slashed], GCI_ARGS, ("path", "filter"))
        path, f = got.get("literal") or got.get("path"), Filter()
        if path is None:
            path = W(stdin.vals or (["."] if not stdin.level else [UNKNOWN]), stdin.level)
        deep = "depth" in got or "/s" in slashed or any(re.fullmatch(r"r|re|rec\w*|s", x) for x in flags)
        if "depth" in got and got["depth"].text.isdigit():
            f.depth = int(got["depth"].text) + 1
        for name in ("filter", "include"):
            f.globs += got[name].vals if name in got else []
        level = self.lists(path, deep, f)
        for v in path.vals if deep else []:
            head, _, last = v.replace("\\", "/").rpartition("/")
            if re.search(r"[*?\[]", last) and last != "*":
                f2 = Filter()
                f2.globs, f2.depth = f.globs + [last], f.depth
                level = max(level, self.lists(W([head + "/" if head else "."]), True, f2))
        folders = any(x in ("ad", "directory") or x.startswith("di") for x in flags)
        own = any(o for v in path.vals for o, _, _ in reach(v, self.cur))
        return Out(min(level, 1) if folders and not own and not path.taint else level)

    def ls(self, name: str, args: list[W]) -> Out:
        opts, rest = options(args, {"tree": "LPIoT", "du": "dBtX"}.get(name, "IwT" if name == "ls" else "LIst"),
                             {"ignore", "width", "tabsize", "level", "max-depth", "filelimit", "threshold", "exclude"})
        deep = name in ("tree", "du") or bool({k for k, _ in opts} & {"R", "recursive", "T", "tree"})
        return Out(max(self.lists(w, deep) for w in rest or [W(["."])]))

    def find(self, args: list[W]) -> Out:
        k, paths = 0, []
        while k < len(args) and (args[k].text in ("-H", "-L", "-P") or not re.match(r"[-!()]", args[k].text)):
            paths += [args[k]] if args[k].text[:1] != "-" else []
            k += 1
        paths, shut, depth, level, stack = paths or [W(["."])], [], 99, 0, []
        alts: list[list[str]] = [[]]  # the name patterns of each `-o` part; none: any file
        toks, negated, listed = args[k:], False, True

        def names(globs: list[str]) -> int:
            f = Filter()
            f.globs, f.out, f.depth = globs, shut, depth
            return max(self.lists(w, True, f) for w in paths)

        n = 0
        while n < len(toks):
            t, value = toks[n].text.lower(), toks[n + 1].text if n + 1 < len(toks) else ""
            n += 1
            if t in ("!", "-not"):
                negated = True
                continue
            if t == "(":
                stack.append(alts)
                alts = [[]]
            elif t == ")" and stack:
                inner, alts = alts, stack.pop()
                alts[-1] = alts[-1] + ([] if any(not a for a in inner) else [g for a in inner for g in a])
            elif t in ("-o", "-or", ","):
                alts.append([])
            elif t == "-maxdepth" and value.isdigit():
                depth, n = int(value), n + 1
            elif t in ("-name", "-iname", "-path", "-ipath", "-wholename", "-iwholename"):
                n += 1
                bare = re.sub(r"^\*+/|^\./|/\*+$", "", value)
                pruned = n < len(toks) and any(x.text.lower() == "-prune" for x in toks[n:n + 3])
                if negated and "name" not in t[:6] or pruned:
                    shut.append(bare.rpartition("/")[2] if pruned else bare)
                elif not negated:
                    alts[-1] = alts[-1] + [value if t in ("-name", "-iname") else self.on_way(value)]
            elif t in ("-exec", "-execdir", "-ok", "-okdir"):
                end = next((m for m in range(n, len(toks)) if toks[m].text in (";", "+")), len(toks))
                got, listed = names(alts[-1]), False
                ws = [W([UNKNOWN], got, sub=0) if "{}" in w.text else w for w in toks[n:end]]
                hidden = [W([w.text], got) if "{}" in w.text and " " in w.text else x for w, x in zip(toks[n:end], ws)]
                level, n = max(level, self.execute(hidden, Out()).level), end + 1
            elif re.match(r"-(?:type|size|[acm]?newer|[acm]time|[acm]min|user|group|perm|printf|regex|mindepth|links|fstype)", t):
                n += 1
                listed = listed and not (t == "-type" and value == "d" and all(
                    not own for w in paths for v in w.vals for own, _, _ in reach(v, self.cur)))
            negated = False
        return Out(max([level] + [names(a) for a in alts]) if listed or level else level)

    def on_way(self, pattern: str) -> str:
        """`-path P` as a name pattern: any file when P can be the key's way, else none."""
        low = as_glob(pattern.lower())
        if low.startswith("./") or UNKNOWN in low or any(
                fnmatch.fnmatchcase("/".join(whole[:-2] + ["x", k]).lower(), low) for whole, _ in roots() for k in KEYS):
            return "*"
        return "\x05"

    def fd(self, args: list[W]) -> Out:
        k = next((n for n, a in enumerate(args) if a.text in ("-x", "-X", "--exec", "--exec-batch")), len(args))
        opts, rest = options(args[:k], "edtESjco", {"extension", "max-depth", "type", "exclude", "search-path", "threads"})
        f = Filter()
        for key, w in opts:
            if key in ("e", "extension"):
                f.globs += ["*." + v.lstrip(".") for v in w.vals]
            elif key in ("d", "max-depth") and w.text.isdigit():
                f.depth = int(w.text)
            elif key == "search-path":
                rest = [w, w] + rest
        level = max(self.lists(w, True, f) for w in rest[1:] or [W(["."])])
        if k < len(args):
            cmd = args[k + 1:]
            return self.execute([W(a.vals, level if "{}" in a.text else a.taint) for a in cmd] +
                                ([] if any("{" in a.text for a in cmd) else [W([UNKNOWN], level)]), Out())
        return Out(level)

    def xargs(self, args: list[W], stdin: Out) -> Out:
        k, token, item = 0, "", W(stdin.vals or [UNKNOWN], stdin.level)
        while k < len(args) and args[k].text[:1] == "-":
            t = args[k].text
            if t == "-a" and k + 1 < len(args):
                item = W([UNKNOWN], args[k + 1].feed)
            token = (t[2:] or (args[k + 1].text if k + 1 < len(args) else "")) if t[:2] == "-I" else "{}" if t == "-i" else token
            k += 2 if t in ("-I", "-n", "-P", "-L", "-d", "-a", "-E", "-s", "-j", "--max-args", "--max-procs",
                            "--delimiter", "--arg-file", "--jobs") else 1
        cmd = args[k:]
        at = next((n for n, a in enumerate(cmd) if a.text == ":::"), len(cmd))
        if at < len(cmd):
            item = W([v for a in cmd[at + 1:] for v in a.vals], max([a.taint for a in cmd[at + 1:]], default=0))
            cmd, token = cmd[:at], "{}"
        if not cmd:
            return Out(stdin.level)
        if token and any(token in a.text for a in cmd):
            cmd = [W([v.replace(token, x) for v in a.vals for x in item.vals][:64], max(a.taint, item.taint))
                   if token in a.text else a for a in cmd]
        else:
            cmd = cmd + [item]
        return self.execute(cmd, Out())

    def sets(self, name: str, args: list[W]) -> Out:
        if name == "set":
            rest = args[1:] if args and args[0].text == "--" else []
            self.vars.update({str(n): a for n, a in enumerate(rest, 1)})
            if rest:
                self.vars["@"] = W([v for a in rest for v in a.vals], max(a.taint for a in rest), sub=1)
        elif self.ps:
            got, _ = ps_args(args, {"name": r"n\w*", "value": r"v\w*"}, ("name", "value"))
            if "name" in got and "value" in got:
                self.vars[got["name"].text.lower()] = got["value"]
        for a in args if name != "set" else []:
            m = re.match(r"(\w+)=", a.text)
            if m:
                self.vars[m.group(1)] = a.value(lambda v: v.partition("=")[2])
        return Out()

    def copies(self, name: str, args: list[W], stdin: Out) -> Out:
        """A copy into the folder is harmless; a copy out of it is read elsewhere."""
        if name in ("copy-item", "cpi", "move-item", "mi", "expand-archive") or (
                self.ps and name not in ("robocopy", "xcopy", "rsync", "scp")):
            got, _ = ps_args(args, {"path": r"pa\w*|p", "literal": r"l|lit\w*|lp", "to": r"d\w*", "filter": r"fil\w*",
                                    "include": r"i\w*", "exclude": r"ex\w*"}, ("path", "to"))
            source = [got.get("literal") or got.get("path") or W(stdin.vals or [UNKNOWN], stdin.level)]
        else:
            to = next((n for n, a in enumerate(args) if a.text in ("-t", "--target-directory")), None)
            words = args if to is None else args[:to] + args[to + 2:]
            switch = r"-|/\w+(?::.*)?$" if name in ("robocopy", "xcopy", "copy", "move") else "-"  # `cp x /tmp`: a folder
            source = [a for a in words if not re.match(switch, a.text)]
            if name in ("robocopy", "xcopy"):
                source = source[:1]
            elif to is None:
                source = source[:-1] or source  # a lone word is copied to where the line stands
        for a in source:
            self.reads(a)
        return Out()

    def hands_on(self, name: str, args: list[W], stdin: Out) -> Out:
        """A program that prints its words, or the names they stand for."""
        words = [a for a in args if not re.match(
            r"(?i)-(?:path|childpath|literalpath|resolve|parent|leaf|noqualifier|e|n|ne|u|w|m)$",
                                                 a.text)]
        if not words:
            return Out(stdin.level, stdin.vals)
        vals = joined([w.vals for w in words]) if name == "join-path" else [v for w in words for v in w.vals]
        if name == "dirname" or name == "split-path" and "-leaf" not in [a.text.lower() for a in args]:
            vals = [os.path.dirname(v.replace("\\", "/").rstrip("/")) for v in vals]
        level = max(w.taint for w in words)
        if name not in ("basename", "dirname", "split-path", "join-path"):
            level = max(level, self.lists(W(vals), False))
        return Out(level, vals[:64])


def own_folder_read(shells: list[tuple[tuple[str, str], bool]], cwd: str) -> str:
    """The first segment that can print the key file out of OBS's own folder, or ""."""
    for (text, where), ps in shells:
        try:
            Walk(where or cwd, ps).run(hl.data_view(hl.strip_comments(text, ps), ps))
        except Found as e:
            return str(e) or text
        except (RecursionError, ValueError, IndexError, TypeError, AttributeError, re.error):
            if OBS in text.lower():
                return text
    return ""


def grep_blocked(ti, cwd: str) -> bool:
    """Whether a Grep call prints the key file: it names it, or its search can go down to it. Names and
    counts pass."""
    path, glob = str(ti.get("path") or ""), str(ti.get("glob") or "")
    path = re.sub(r"(?i)\$\{?(?:env:)?(\w+)\}?|%(\w+)%", lambda m: folder(m.group(1) or m.group(2)).replace(
        UNKNOWN, m.group(0)), path)
    if SERVICE_JSON.search(path) or SERVICE_JSON.search(glob):
        return True
    if ti.get("output_mode") != "content":
        return False
    f = Filter()
    for g in re.findall(r"(?:\{[^{}]*\}|[^\s,])+", glob):
        f.add(g)
    f.types = [str(ti["type"])] if ti.get("type") else []
    return any(f.admits(whole, own) and (own or not rest or not f.shuts(rest))
               for own, rest, whole in reach(path or ".", cwd))


def text_hits(text: str) -> bool:
    return any(NAMES.search(t) or CLI.search(t) or SERVICE_JSON.search(t) for t in (text, hl.despliced(text)))


def command_blocked(cmd: str, cwd: str = "") -> tuple[str, str]:
    """Check every shell text and code body the command runs (hooklib.expand). Returns what it matched
    or why it could not read the line (observation 0410), with the kind of finding (request, service-json,
    send-address, unread, unparseable, runtime, size; observation 0789), or ("", "") when the line passes."""
    if len(cmd) > hl.BIG:  # V-K8w F8: a regex scan, never a word-by-word parse
        return ("a command over the size limit", "size") if text_hits(cmd) or PROFILE_GLOB.search(cmd) else ("", "")
    try:
        ex = hl.expand(cmd, cwd, exact=True)
    except hl.Unparseable as exc:
        if exc.hard or hint_outside_literals(cmd) or CLIENT_RUN.search(cmd):
            return f"this line has {exc}", "unparseable"
        sent = sends_stream(cmd, hl.is_powershell())
        raw = "" if sent else own_folder_read([((cmd, cwd), hl.is_powershell())], cwd)
        return (sent, "send-address") if sent else (raw, "service-json") if raw else ("", "")
    # A scratch script rewritten in place and run (observation 0384) counts as read when neither its text
    # nor the line holds a request name, a go-live flag, service.json, a go-live word or an OBS client.
    hl.settle_rewrites(ex, cmd, cwd, lambda text: not (text_hits(cmd + "\n" + text) or hint_word(
        hl.despliced(cmd + "\n" + text)) or CLIENT.search(text)))
    if ex.unread or ex.unread_code:  # a script on disk the block could not read: fail closed (K7-4-03)
        return (ex.unread + ex.unread_code)[0], "unread"
    if any(text_hits(t) for t in ex.big):
        return "a script over the size limit", "size"
    for text, where in ex.shells:
        cur = where or cwd
        for s, _ in hl.split_ops(text):
            target = hl.cd_target(s)
            if target:
                cur = hl.resolve(target, cur)
                continue
            why = segment_blocked(s)
            if why:
                return why, kind_of(why)
            if path_blocked(s, cur) or (PROFILE_GLOB.search(s) and not LISTING.search(s)):
                return s, "service-json"
        # The bash reading of the same text (observation 0410): `grep a\" f; obs-cmd …` runs obs-cmd in
        # bash, though the plain split keeps it inside the grep segment. Extra segments only add checks.
        for s, _ in hl.split_ops(text, escapes=True):
            why = segment_blocked(s)
            if why:
                return why, kind_of(why)
    raw = own_folder_read(list(zip(ex.shells, ex.shell_ps)), cwd)
    if raw:
        return raw, "service-json"
    for (text, _), ps in zip(ex.shells, ex.shell_ps):
        sent = sends_stream(text, ps, bool(ex.pending))
        if sent:
            return sent, "send-address"
        if runs_filtered(hl.strip_comments(text, ps)):
            return "a script picked by a file filter that names a go-live word", "runtime"
    for body, path in ex.code:
        # Despliced too (unit GOLIVEHOOK): `send('Start' + 'Stream')` in a script on disk or a derived text
        # is the same request, as it already was on the line itself.
        m = next((x for t in (body, hl.despliced(body))
                  for x in (NAMES.search(t), CLI.search(t), SERVICE_JSON.search(t)) if x), None)
        if m and not (path and own_file(path)):
            return m.group(0), kind_of(m.group(0))
        if not path and code_reads(body):
            return hl.clip(body, 120), "service-json"
    if ex.opaque and (hint_outside_literals(cmd) or CLIENT_RUN.search(cmd)) \
            and (text_hits(cmd) or CLIENT_RUN.search(cmd) or not measures_only(cmd)):
        return f"{ex.opaque[0]} on a line that names a go-live word or an OBS client", "runtime"
    return "", ""


def kind_of(matched: str) -> str:
    return "service-json" if SERVICE_JSON.search(matched) else "request"


def mcp_blocked(tool: str, ti) -> bool:
    low = tool.lower()
    if any(p in low for p in MCP_PARTS):
        return True
    parts = low.split("__")
    server = parts[1] if len(parts) > 2 else ""
    return "obs" in server and bool(NAMES.search(json.dumps(ti)))


def main() -> None:
    ev, raw = hl.read_event()
    cmd = hl.command_of(ev) if ev else ""
    hl.start_budget("golive_block", "go-live block: go-live and stream-key requests are the owner's button "
                    "(rule golive_block.budget).", lambda: text_hits(cmd or raw) or hint_word(cmd or raw)
                    or OBS in (cmd or raw).lower() or may_send(cmd or raw) or any(text_hits(t) for t in hl.FILES_READ))
    try:
        if ev is None:
            raise ValueError("unreadable hook input")
        tool = str(ev.get("tool_name") or "")
        ti = ev.get("tool_input") or {}
        if tool in hl.SHELL_TOOLS:
            why, kind = command_blocked(hl.command_of(ev), str(ev.get("cwd") or ""))
            if why:
                hl.block(reason(why, hl.command_of(ev), kind), rule="golive_block", hard=True)
        elif tool.startswith("mcp__"):
            if mcp_blocked(tool, ti):
                hl.block(MCP_REASON, rule="golive_block", hard=True)
        elif tool == "Read":
            if SERVICE_JSON.search(str(ti.get("file_path") or "")):
                hl.block(SERVICE_REASON, rule="golive_block", hard=True)
        elif tool == "Grep":
            if grep_blocked(ti, str(ev.get("cwd") or "")):
                hl.block(SERVICE_REASON, rule="golive_block", hard=True)
        elif tool in ("Write", "Edit", "MultiEdit"):
            path = str(ti.get("file_path") or "")
            body = " ".join(str(ti.get(k) or "") for k in ("content", "new_string"))
            for e in ti.get("edits") or []:
                body += " " + str((e or {}).get("new_string") or "")
            flat = hl.despliced(body)
            if path and not own_file(path) and SCRIPT_EXT.search(path) \
                    and (NAMES.search(body) or CLI.search(body) or SERVICE_JSON.search(body) or NAMES.search(flat)):
                hl.block(WRITE_REASON, rule="golive_block", hard=True)
        hl.allow()
    except SystemExit:
        raise
    except Exception:
        if NAMES.search(raw or "") or SERVICE_JSON.search(raw or "") or hl.budget_hit():
            hl.block("go-live block: the hook input could not be read and it names a go-live request or "
                     "service.json (rule golive_block.input), so the call is refused to be safe; go-live and "
                     "stream-key requests are the owner's button. Run the command again as one plain tool call.",
                     rule="golive_block", hard=True)
        hl.allow()


if __name__ == "__main__":
    main()
