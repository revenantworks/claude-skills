#!/usr/bin/env python3
"""golive_block.py: PreToolUse hook (matcher Bash|PowerShell|Read|Write|Edit|MultiEdit|mcp__.*)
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
  - reading an OBS profile's service.json (it holds the stream key) through a shell command or
    the Read tool;
  - writing any of the above into a script file outside obsrunner's scripts folder (in gatewarden,
    only this hook by exact name, and the hook-test batteries: any `test_hooks*.py` in its scripts
    folder, hooklib.hook_test_file, observation 0375);
  - the unwrapped forms (hooklib.expand): spliced or concatenated names, -EncodedCommand, and a
    script file run or piped into an interpreter that holds a name.

Allowed: `obs_ws.py classify <Name>` (prints a tier, sends nothing); read-only searches (grep, rg,
findstr, Select-String, git grep) that only name a request; listing the profile folder; everything
else, GetStats included.

Fail mode: closed for anything that names a blocked request or service.json; open otherwise.
Limit, stated plainly: it binds the calls Claude makes, not the owner's. Going live is the owner's
button in OBS; obsrunner's own allow-list refuses the same requests inside its script, and this
hook is the second lock for every other route (an ad-hoc one-liner, an installed OBS MCP server).
"""
from __future__ import annotations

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
CLI = re.compile(r"(?i)(?<![\w-])--start(?:streaming|virtualcam)(?![\w-])"
                 r"|(?<![\w-])obs-c(?:md|li)(?:\.exe)?['\"]?\s+(?:-\S+\s+)*"
                 r"(?:stream(?:ing)?|virtual-?cam(?:era)?)\s+(?:start|stop|toggle)(?![\w-])")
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
    view = hl.data_view(cmd, hl.is_powershell(), ("message",))
    return hint_word(hl.despliced(INERT_LITERAL.sub("''", view))) or text_hits(cmd)


# Every refusal names its rule (`rule golive_block.<name>`) and one form that passes (observation 0789,
# 2026-12-14): a unit that hits the block learns which check fired and how to go on without guessing.
PASSES = ("What passes: `obs_ws.py classify <Name>`, a search that only names a request, GetStats and the other "
          "read-only requests.")
OWNER_FIX = "Tell the owner what to press in OBS instead."
REASON = ("go-live block: go-live and stream-key requests are the owner's button (rule golive_block.request); "
          f"obsrunner never sends them. {PASSES} {OWNER_FIX}")
SERVICE_REASON = ("go-live block: go-live and stream-key requests are the owner's button (rule golive_block.service-json): "
                  "an OBS profile's service.json holds the stream key. What passes: listing the profile folder (ls, "
                  "Get-ChildItem) and reading the profile's other files. Tell the owner to open the file if it is "
                  "needed.")
WRITE_REASON = ("go-live block: go-live and stream-key requests are the owner's button (rule golive_block.write): "
                "writing one into a script file is the same request. What passes: a Markdown (.md) note that names "
                f"the request, or obsrunner's own scripts. {OWNER_FIX}")
MCP_REASON = ("go-live block: go-live and stream-key requests are the owner's button (rule golive_block.mcp): this "
              "MCP tool starts, stops or keys a stream. What passes: an OBS MCP tool that only reads, such as stats "
              f"or scenes. {OWNER_FIX}")
UNREAD_REASON = ("go-live block: {why} (rule golive_block.{rule}): the block cannot read it, so it cannot check "
                 "that no go-live request is sent. What passes: a script file on disk the block can read, run by "
                 "name. {fix}")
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
    """The refusal text for what command_blocked found. kind: request, service-json, unread, unparseable,
    runtime or size (observation 0789: the rule and a form that passes, every time)."""
    if not why:
        return REASON
    if why.startswith("a script this line writes from content the hook cannot see") and not (
            text_hits(cmd) or hint_outside_literals(cmd) or CLIENT.search(cmd)):
        return HIDDEN_RUN.format(why=why.replace("a script this line writes", "this line writes a script", 1))
    if kind == "service-json":
        return SERVICE_REASON.replace("(rule ", f"(read: `{hl.clip(why, 60)}`, rule ", 1)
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


def text_hits(text: str) -> bool:
    return any(NAMES.search(t) or CLI.search(t) or SERVICE_JSON.search(t) for t in (text, hl.despliced(text)))


def command_blocked(cmd: str, cwd: str = "") -> tuple[str, str]:
    """Check every shell text and code body the command runs (hooklib.expand). Returns what it matched
    or why it could not read the line (observation 0410), with the kind of finding (request,
    service-json, unread, unparseable, runtime, size; observation 0789), or ("", "") when the line passes."""
    if len(cmd) > hl.BIG:  # V-K8w F8: a regex scan, never a word-by-word parse
        return ("a command over the size limit", "size") if text_hits(cmd) or PROFILE_GLOB.search(cmd) else ("", "")
    try:
        ex = hl.expand(cmd, cwd, exact=True)
    except hl.Unparseable as exc:
        if exc.hard or hint_outside_literals(cmd) or CLIENT_RUN.search(cmd):
            return f"this line has {exc}", "unparseable"
        return "", ""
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
        for s in hl.segments(text):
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
    for body, path in ex.code:
        # Despliced too (unit GOLIVEHOOK): `send('Start' + 'Stream')` in a script on disk or a derived text
        # is the same request, as it already was on the line itself.
        m = next((x for t in (body, hl.despliced(body))
                  for x in (NAMES.search(t), CLI.search(t), SERVICE_JSON.search(t)) if x), None)
        if m and not (path and own_file(path)):
            return m.group(0), kind_of(m.group(0))
    if ex.opaque and (hint_outside_literals(cmd) or CLIENT_RUN.search(cmd)):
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
    if hl.stood_down("L2"):
        sys.exit(0)
    cmd = hl.command_of(ev) if ev else ""
    hl.start_budget("golive_block", "go-live block: go-live and stream-key requests are the owner's button "
                    "(rule golive_block.budget).", lambda: text_hits(cmd or raw) or hint_word(cmd or raw)
                    or any(text_hits(t) for t in hl.FILES_READ))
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
