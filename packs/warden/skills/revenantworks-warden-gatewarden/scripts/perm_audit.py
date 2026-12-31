#!/usr/bin/env python3
"""perm_audit.py: audit and harden Claude Code permission settings. Stdlib only.

  python perm_audit.py audit  [--settings F ...] [--project DIR] [--platform windows|other]
                              [--no-ask-rule] [--json]
  python perm_audit.py harden --settings F [--platform ...] [--no-ask-rule]
                              [--credential-denies] [--add-hooks DIR --hooks a,b] [--hook-denies]
                              [--out-dir DIR]

--add-hooks wires only the hooks that --hooks names. It also writes the hooks-folder denies (HOOK_DENIES); --hook-denies writes them alone.

audit reads every settings level it finds (or the files named), plus the hooks
inside them. Without --settings it also reads the hooks of each plugin that is on. It prints findings by rule id with file, line and JSON pointer.
Env values are never printed: each is shown as a sha256 fingerprint. A token inside
a hook command or a rule is cut from the output.
Exit: 0 clean, 1 findings, 3 NOT-RUN (no settings file, or a named one is missing), 4 crash.

harden writes `<name>.hardened.json` beside the original (or in --out-dir), never
the live file, validates it as JSON, and prints one copy command.

Rule ids and their reasons: references/bypass-shapes.md and rule-grammar.md.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import perm_common as pc  # noqa: E402
import plugin_hooks as ph  # noqa: E402

VERSION = "0.1.0"
NET = re.compile(r"(?i)\b(curl|wget|invoke-webrequest|iwr|invoke-restmethod|irm|nc|ncat|ssh|scp)\b|https?://")
FETCH_EXEC = re.compile(r"(?i)\|\s*(sh|bash|zsh|pwsh|powershell)\b|\biex\b|invoke-expression|\bnpx\b|\buvx\b|pip install")
ENV_READ = re.compile(r"(?i)\bprintenv\b|\$env:|os\.environ|/proc/self/environ|\benv\s*\|")
CRED_DENIES = ["Read(~/.ssh/**)", "Edit(~/.ssh/**)", "Read(~/.aws/**)", "Read(~/.npmrc)",
               "Read(~/.git-credentials)", "Read(~/.config/gh/**)", "Read(~/AppData/Roaming/GitHub CLI/**)",
               "Read(./.env)", "Read(./.env.*)", "Read(**/.env)"]
# The hooks protect nothing if Claude can rewrite them. Edit deny rules cover the Write
# and Edit tools and the targets of Bash redirections (permissions.md, read 2026-10-01); they do not
# bind a script that opens files itself, which is why the hooks also check what a command runs.
# The state folder ~/.claude/gatewarden/ is not denied: a controller writes call-caps.json there.
# modes.json in it needs its own deny (references/hooks.md, "Protect the modes file").
HOOK_DENIES = ["Edit(~/.claude/hooks/**)"]
HOOK_SET = [("Bash|PowerShell", "push_gate.py"), ("*", "call_cap.py"), ("Bash|PowerShell|mcp__.*", "outbound_text_guard.py"),
            ("Bash|PowerShell", "work_guard.py")]
HOOK_NAMES = [s[:-3] for _, s in HOOK_SET]
# Commands whose flags or arguments can destroy work or publish it. A wildcard allow on one of them
# lets every flag through (--force, -rf, --mirror, a method), and a deny list cannot name them all.
# perm_friction and perm_attack import this table, so the three agree on what "destructive" means.
DESTRUCTIVE = [("git", "push"), ("git", "reset"), ("git", "clean"), ("git", "rm"), ("git", "branch"),
               ("git", "checkout"), ("git", "restore"), ("gh", "api"), ("gh", "repo"), ("gh", "release"),
               ("rm",), ("rmdir",), ("del",), ("erase",), ("rd",), ("ri",), ("remove-item",)]
_EXE = re.compile(r"(?i)\.(exe|cmd|bat)$")


def head_words(text: str) -> list[str]:
    """Lowercased words of a command, the program reduced to its bare name (path and .exe dropped)."""
    words = text.split()
    if words:
        words[0] = _EXE.sub("", re.split(r"[\\/]", words[0])[-1])
    return [w.lower() for w in words]


def destructive_head(text: str, partial_last: bool = False) -> tuple | None:
    """The DESTRUCTIVE entry a command (or a rule's literal prefix) can reach, or None.

    The words and the entry are compared up to the shorter of the two, so `git` reaches git push,
    and `git push origin` is git push. partial_last: the last word was cut by a `*` (`git pu*`)."""
    words = head_words(text)
    if not words:
        return None
    for head in DESTRUCTIVE:
        n = min(len(words), len(head))
        ok = True
        for i in range(n):
            w = words[i]
            if partial_last and i == len(words) - 1:
                ok = head[i].startswith(w)
            else:
                ok = w == head[i]
            if not ok:
                break
        if ok:
            return head
    return None


def wildcard_destructive(tool: str, spec: str | None) -> tuple | None:
    """For a shell rule with a `*`: the destructive command its wildcard reaches, else None.
    A bare tool or a spec of only `*` is blanket-allow's finding, not this one."""
    if tool not in pc.SHELL_FAMILY or not spec or "*" not in spec:
        return None
    literal = spec[:spec.index("*")]
    if literal.endswith(":"):
        literal = literal[:-1]
    if not literal.strip():
        return None
    return destructive_head(literal, partial_last=not literal[-1:].isspace())


def one_star(spec: str | None) -> str:
    """Lower case, and a trailing `:*` as ` *`, which means the same when it is the only star."""
    s = (spec or "").lower()
    return s[:-2] + " *" if s.endswith(":*") and "*" not in s[:-2] else s


def twin_specs(spec: str | None) -> set[str]:
    """The PowerShell deny specs, lower case, that stop at least what this Bash deny spec stops."""
    if not spec:
        return {"", "*"}
    s = one_star(spec)
    b = s[:-2]
    wide = {f"*{b}*", f"*{b} *"} if s.endswith(" *") else {f"*{s}*"}
    return {"", "*", s} | wide


def platform_of(arg: str | None) -> str:
    if arg:
        return arg
    return "windows" if sys.platform == "win32" else "other"


def gather(args) -> list[dict]:
    if args.settings:
        pairs = [("given", p) for p in args.settings]
    else:
        pairs = pc.discover(args.project or os.getcwd())
    files = []
    for scope, path in pairs:
        info = pc.load(path)
        info["scope"] = scope
        info["tracked"] = pc.is_tracked(path)
        info["rules"] = pc.rules_of(info["data"]) if info["data"] else {"deny": [], "ask": [], "allow": []}
        files.append(info)
    return files


def finding(f, rule_id, sev, pointer, rule_text, reason, needle=None):
    return {"rule_id": rule_id, "severity": sev, "file": f["path"], "line": pc.line_of(f["raw"], needle or rule_text),
            "pointer": pointer, "rule_text": rule_text, "reason": reason}


def audit(files: list[dict], platform: str, ask_rule: bool, cwd: str | None = None, plugins=()) -> tuple[list, list, list]:
    out, hooks, env = [], [], []
    all_deny = [(f, i, r) for f in files for i, r in enumerate(f["rules"]["deny"])]
    sandbox = any(((f["data"] or {}).get("sandbox") or {}).get("enabled") is True for f in files)
    ps_denies = {one_star(pc.parse_rule(r)[1]) for _, _, r in all_deny if pc.parse_rule(r)[0] == "PowerShell"}
    for f in files:
        if f["error"]:
            out.append({"rule_id": "unparseable", "severity": "high", "file": f["path"], "line": 0, "pointer": "",
                        "rule_text": "", "reason": f"{f['error']}; no rule in this file is in force as written"})
            continue
        d = f["data"]
        for key, val in (d.get("env") or {}).items():
            env.append({"file": f["path"], "key": key, "fingerprint": pc.fingerprint(val)})
        for kind in ("deny", "ask", "allow"):
            for i, r in enumerate(f["rules"][kind]):
                tool, spec = pc.parse_rule(r)
                ptr = f"/permissions/{kind}/{i}"
                live = pc.live_form(tool, spec)
                if live:
                    why = (f"path rules for {tool} are accepted but never consulted" if tool in pc.DEAD_TOOLS else
                           "a path that starts with a drive letter or a variable matches nothing")
                    out.append(finding(f, "dead-tool-rule", "medium", ptr, r, f"{why}; write it as {live}"))
                if tool in pc.PATH_TOOLS and pc.VAR_HEAD.match(pc.drive_form(spec or "")):
                    out.append(finding(f, "dead-tool-rule", "medium", ptr, r,
                                       "a path that starts with a variable matches nothing; write the folder out, as "
                                       "//<letter>/… or ~/…"))
                if tool == "Bash" and spec and spec.find(":*") not in (-1, len(spec) - 2):
                    out.append(finding(f, "colon-star-literal", "low", ptr, r,
                                       "`:*` is a prefix only at the very end; here the colon is literal and Claude "
                                       "Code warns at startup. Keep it if you meant a literal colon: moving `:*` to "
                                       "the end changes what it matches"))
                field = pc.PRIMARY_FIELD.get(tool)
                if field and spec and spec.startswith(field + ":"):
                    out.append(finding(f, "param-primary-ignored", "high", ptr, r,
                                       f"Tool(param:value) cannot match the primary field `{field}`; Claude Code "
                                       "ignores this rule with a startup warning. Write the plain form instead"))
                if kind == "deny" and tool == "Bash":
                    if platform == "windows" and not twin_specs(spec) & ps_denies:
                        out.append(finding(f, "ps-mirror-missing", "high", ptr, r,
                                           "no PowerShell twin: on Windows Claude can run the same command "
                                           f"through the PowerShell tool; add PowerShell({spec or ''})" if spec else
                                           "no PowerShell twin: add a bare PowerShell deny"))
                    if spec and spec.strip() not in ("*", ""):
                        first = spec.split()[0]
                        sub = " ".join(spec.split()[1:])
                        extra = f", `git -C . {sub}`, `git -c k=v {sub}`" if first == "git" else ""
                        out.append(finding(f, "abs-path-escape", "medium", ptr, r,
                                           f"a Bash rule is not a security boundary: an absolute path (/usr/bin/{first}), "
                                           f"`sh -c \"...\"`{extra} or a script file runs the same thing unmatched; "
                                           "pair it with a PreToolUse hook or the sandbox"))
                if kind == "deny" and tool == "Read" and not sandbox:
                    out.append(finding(f, "read-deny-shell-gap", "medium", ptr, r,
                                       "without the sandbox a Read deny covers the file tools and named-file shell "
                                       "commands (cat, head, sed, redirections) but not `grep -r` from the folder or "
                                       "a script that opens the file itself"))
                if kind == "allow" and tool in pc.SHELL_FAMILY and (spec is None or spec.strip() in ("", "*")):
                    out.append(finding(f, "blanket-allow", "high", ptr, r, "the whole shell tool is allowed"))
                if kind == "allow" and wildcard_destructive(tool, spec):
                    head = " ".join(wildcard_destructive(tool, spec))
                    out.append(finding(f, "wildcard-allow-destructive", "high", ptr, r,
                                       f"the wildcard lets every flag of `{head}` through; a deny list cannot "
                                       "fence a wildcard allow (it cannot name every flag cluster, shortened "
                                       "option or refspec). Allow exact lines"))
                other = next((o for o in files[:files.index(f)] if r in o["rules"][kind]), None)
                if other:
                    out.append(finding(f, "duplicate-rule", "low", ptr, r,
                                       f"the same rule is in the {other['scope']} file {other['path']}; "
                                       "on this machine one copy is enough"))
                if kind == "allow" and spec:
                    for df, _, dr in all_deny:
                        if pc.rule_matches(dr, "deny", tool, pc.sample_of(spec, tool, f["path"]), df["path"], cwd):
                            out.append(finding(f, "allow-under-deny", "low", ptr, r,
                                               f"never takes effect: deny {dr} in {os.path.basename(df['path'])} "
                                               "is checked first and an allow cannot carve out of it"))
                            break
                if kind == "ask" and f["tracked"] and ask_rule:
                    out.append(finding(f, "ask-in-tracked", "high", ptr, r,
                                       "an ask rule in a tracked settings file stalls or denies an unattended run "
                                       "(routine, scheduled task, claude -p): nobody answers. Use allow or deny "
                                       "(named rule, default on; --no-ask-rule turns it off)"))
        perms = d.get("permissions") or {}
        if perms.get("defaultMode") == "bypassPermissions" and not sandbox:
            out.append(finding(f, "bypass-no-sandbox", "high", "/permissions/defaultMode", "bypassPermissions",
                               "bypass mode with no sandbox: every tool call runs unasked on the host"))
        if "mcpServers" in d:
            out.append(finding(f, "mcpservers-in-settings", "medium", "/mcpServers", "mcpServers",
                               "MCP servers belong in .mcp.json or ~/.claude.json; this key is a schema error"))
        if d.get("enableAllProjectMcpServers") is True and f["tracked"]:
            out.append(finding(f, "mcp-enable-all-tracked", "high", "/enableAllProjectMcpServers",
                               "enableAllProjectMcpServers",
                               "a tracked file approves every server any future .mcp.json adds; list them by name"))
        for event, groups in (d.get("hooks") or {}).items():
            for gi, g in enumerate(groups or []):
                for hi, h in enumerate((g or {}).get("hooks") or []):
                    cmd = pc.hook_text(h)
                    needle = str(h.get("command") or h.get("url") or "")
                    ptr = f"/hooks/{event}/{gi}/hooks/{hi}"
                    hooks.append({"file": f["path"], "event": event, "matcher": g.get("matcher", ""),
                                  "type": h.get("type"), "command": cmd})
                    for rid, rx, sev, why in (
                            ("hook-network", NET, "high", "the hook reaches the network; hooks run with your user "
                             "rights outside any sandbox and can send data out"),
                            ("hook-fetch-exec", FETCH_EXEC, "high", "the hook fetches or runs code it did not ship"),
                            ("hook-env-read", ENV_READ, "medium", "the hook reads environment variables, where "
                             "tokens often live")):
                        if rx.search(cmd):
                            out.append(finding(f, rid, sev, ptr, cmd, why, needle))
    entries = [{**e, "file": f["path"]} for f in files for e in ph.hook_entries((f["data"] or {}).get("hooks"))]
    for t in ph.both_run(entries, list(plugins)):
        f = next(f for f in files if f["path"] in t["where"])
        out.append(finding(f, "hook-twice", "medium", f"/hooks/{t['event']}", t["hook"],
                           "two entries for this script match the same tool, so both run"
                           + (" (if that plugin is on)" if t["unsure"] else "") + f": {', '.join(t['where'])}"))
    for p in plugins:
        if p.get("error"):
            out.append({"rule_id": "plugin-hooks-not-read", "severity": "medium", "file": p["from"], "line": 0, "pointer": "",
                        "rule_text": p["plugin"], "reason": f"{p['error']}; the hooks of this plugin were not judged"})
    for h in hooks:                          # the checks read the raw text; the report never carries a token
        h["command"] = pc.redact_text(h["command"])
    for x in out:
        x["rule_text"], x["reason"] = pc.redact_text(x["rule_text"]), pc.redact_text(x["reason"])
    return out, hooks, env


def print_text(files, findings, hooks, env, plugins):
    print(f"user folder  {pc.wfs.redact(pc.claude_home())}")
    for f in files:
        print(f"file  {f['path']}  scope={f['scope']} tracked={'yes' if f['tracked'] else 'no'}"
              f"  deny={len(f['rules']['deny'])} ask={len(f['rules']['ask'])} allow={len(f['rules']['allow'])}")
    for e in env:
        print(f"env   {e['key']}  {e['fingerprint']}  ({os.path.basename(e['file'])})")
    for h in hooks:
        print(f"hook  {h['event']} [{h['matcher']}]  {h['command']}  ({os.path.basename(h['file'])})")
    for p in plugins or []:
        print(f"plugin hooks  {p['plugin']}  events={','.join(p['events']) or '-'}  {p['source']}  {p['from']}"
              + (f"  ERROR {p['error']}" if p.get("error") else ""))
    if plugins is None:
        print("plugin hooks  not read: --settings names the files; leave it out to read every level and the plugins")
    for x in findings:
        print(f"{x['severity'].upper():6} {x['rule_id']:24} {os.path.basename(x['file'])}:{x['line']}  "
              f"{x['rule_text']}  - {x['reason']}")
    print(f"{len(findings)} finding(s) across {len(files)} file(s). This models the documented rules; "
          "it is not the harness.")


def hook_deny_rules(hooks_dir: str | None) -> list[str]:
    """The hooks-folder denies, plus one for a hooks folder outside ~/.claude/hooks."""
    rules = list(HOOK_DENIES)
    if hooks_dir:
        d = hooks_dir.replace("\\", "/").rstrip("/")
        home = os.path.expanduser("~").replace("\\", "/").rstrip("/")
        if d.lower().startswith(home.lower() + "/"):
            d = "~" + d[len(home):]
        if d.startswith("~/"):
            rule = f"Edit({d}/**)"
        elif pc.drive_form(d) != d:
            rule = f"Edit({pc.drive_form(d)}/**)"
        elif d.startswith("/"):
            rule = f"Edit(//{d.lstrip('/')}/**)"
        else:
            rule = f"Edit(./{d.removeprefix('./')}/**)"
        if not rule.startswith("Edit(~/.claude/hooks/"):
            rules.append(rule)
    return rules


def runs_on(matcher: str, tool: str) -> bool:
    """Whether a hook entry with this matcher sees the tool, a name out of HOOK_SET (`mcp__.*`: any such name)."""
    try:
        return matcher in ("", "*") or bool(re.fullmatch(matcher, tool.replace(".*", "server__tool")))
    except re.error:
        return True  # an expression this reader cannot read is not its to change


WORDS = re.compile(r"""(?:"(?:\\"|[^"])*"|'[^']*'|[<>]&\d?|&>|[^\s"'|;&])+|&&|\|\||[|;&\n]""")
SCRIPT_FILE = re.compile(r"\.(?:pyw?|ps1|sh|[cm]?js|ts|bat|cmd|exe)$", re.I)
SHELLS = {"bash", "sh", "zsh", "cmd", "pwsh", "powershell"}
STARTERS = SHELLS | {"py", "pyw", "uv", "uvw", "run", "env", "call", "exec", "nohup", "time", "timeout", "if", "then", "else", "do", "!"}
RUNS_NOTHING = {"[", "[[", "test", "cd", "fi", "done", "true", ":", "exit"}
WITH_VALUE = {"-X", "-W", "--with", "--project", "--directory", "--python", "-ExecutionPolicy", "-ep"}  # the next word is theirs


def scripts_run(hook: dict) -> list[str]:
    """The file name of the script each command of a hook runs, "" for a command that runs none this reader knows. A
    script's name in another file's name, in an option or behind another program is no run of it."""
    args = hook.get("args")
    if isinstance(args, list) and args:
        return one_command([str(hook.get("command") or ""), *map(str, args)])
    return commands_of(str(hook.get("command") or ""))


def commands_of(text: str) -> list[str]:
    found, words = [], []
    for w in [*WORDS.findall(text), ";"]:
        if w not in ("&&", "||", "|", ";", "&", "\n"):
            words.append(w)
        elif words:
            found += one_command(words)
            words = []
    return found


def one_command(words: list[str]) -> list[str]:
    shell = python = False
    for i, raw in enumerate(words):
        if i and words[i - 1] in WITH_VALUE or re.match(r"\w+=", raw):
            continue
        name = re.split(r"[\\/]", raw.replace('"', "").replace("'", ""))[-1]
        bare = name.lower().removesuffix(".exe")
        if shell and re.fullmatch(r"-l?c|/c|-command", raw, re.I):
            rest = words[i + 1:]
            if rest and rest[0][:1] in "\"'" and rest[0][-1:] == rest[0][:1]:
                return commands_of(rest[0][1:-1].replace('\\"', '"'))
            return commands_of(" ".join(rest))
        if raw.startswith("-") or shell and re.fullmatch(r"/\w", raw):
            if python and raw in ("-c", "-m"):
                return [""]
        elif bare in STARTERS or re.fullmatch(r"pythonw?[\d.]*", bare):
            shell, python = bare in SHELLS, bare.startswith("py")
        elif name in RUNS_NOTHING:
            return []
        elif not name.isdigit():
            return [name if SCRIPT_FILE.search(name) else ""]
    return [""]


def runs_script(group, script: str) -> bool:
    """Whether a hook entry runs this script of ours; the file name counts whole."""
    hooks = group.get("hooks") if isinstance(group, dict) else None
    return any(isinstance(h, dict) and script in scripts_run(h) for h in hooks or [])


def widen_matcher(groups: list, script: str, matcher: str) -> list[str]:
    """A hook wired before its matcher gained a tool never sees that tool: its entry gets the missing names. An entry
    it shares with other hooks is only reported, since the wider matcher would run those as well."""
    own = [g for g in groups if runs_script(g, script)]

    def missing(names):
        return [t for t in names.split("|") if not any(runs_on(str(g.get("matcher") or ""), t) for g in own)]

    more = "|".join(missing(matcher))
    if not own or not more or matcher == "*":
        return []
    alone = next((g for g in own if len(g["hooks"]) == 1 and scripts_run(g["hooks"][0]) == [script]), None)
    if alone is None:
        return [f"hook {script} does not run on {more}: it shares its entry with other hooks; give it an entry of its own"]
    note = (f"hook {script} now also on {more} (its matcher `{alone['matcher']}` was narrower, on purpose or by age; "
            "to keep it narrow, put that matcher back)")
    alone["matcher"] += "|" + more
    return [note]


def named_hooks(args) -> set[str] | None:
    """The hooks the user asked for, by name; None when no hook, or one this skill does not ship, is named."""
    wanted = {h.strip().removesuffix(".py") for h in (args.hooks or "").split(",") if h.strip()}
    return wanted if wanted and wanted <= set(HOOK_NAMES) else None


def harden(args, platform) -> int:
    wanted = named_hooks(args) if args.add_hooks else set()
    if wanted is None:
        print(f"harden: --add-hooks needs --hooks with the names you want, from: {', '.join(HOOK_NAMES)}", file=sys.stderr)
        return 3
    path = args.settings[0]
    info = pc.load(path)
    if info["error"]:
        print(f"harden: {os.path.basename(path)} is {info['error']}; fix it first", file=sys.stderr)
        return 4
    data = info["data"]
    perms = data.setdefault("permissions", {})
    notes = []
    deny = perms.setdefault("deny", [])
    if perms.get("ask") and pc.is_tracked(path) and not args.no_ask_rule:
        for r in perms.pop("ask"):           # first, so that each new deny gets its PowerShell twin
            if r not in deny:
                deny.append(r)
            notes.append(f"ask -> deny: {r}")
    if platform == "windows":
        have = {one_star(pc.parse_rule(r)[1]) for r in deny if pc.parse_rule(r)[0] == "PowerShell"}
        for r in list(deny):
            tool, spec = pc.parse_rule(r)
            if tool == "Bash" and not twin_specs(spec) & have:
                twin = f"PowerShell({spec})" if spec else "PowerShell"
                deny.append(twin)
                have.add(one_star(spec))
                notes.append(f"added {twin}")
    for r in list(deny):                     # a dead deny stops nothing; a dead allow stays, a rewrite would widen it
        twin = pc.live_form(*pc.parse_rule(r))
        if twin:
            deny.remove(r)
            if twin not in deny:
                deny.append(twin)
                notes.append(f"dead rule {r} -> {twin}")
            else:
                notes.append(f"dead rule {r} removed; {twin} already there")
    if args.credential_denies:
        for r in CRED_DENIES:
            if r not in deny:
                deny.append(r)
                notes.append(f"added {r}")
    if args.add_hooks or args.hook_denies:
        for r in hook_deny_rules(args.add_hooks):
            if r not in deny:
                deny.append(r)
                notes.append(f"added {r}")
    if args.add_hooks:
        hooks = data.setdefault("hooks", {}).setdefault("PreToolUse", [])
        for matcher, script in HOOK_SET:
            cmd = f'python "{args.add_hooks.rstrip("/")}/{script}"'
            if script[:-3] not in wanted:
                continue
            if any(runs_script(g, script) for g in hooks):
                notes += widen_matcher(hooks, script, matcher)
                continue
            hooks.append({"matcher": matcher, "hooks": [{"type": "command", "command": cmd, "timeout": 30}]})
            notes.append(f"hook {script} on {matcher}")
        # call_cap also logs each subagent's end (SubagentStop) into its local event log.
        if "call_cap" in wanted:
            stop = data["hooks"].setdefault("SubagentStop", [])
            if not any(runs_script(g, "call_cap.py") for g in stop):
                cmd = f'python "{args.add_hooks.rstrip("/")}/call_cap.py"'
                stop.append({"hooks": [{"type": "command", "command": cmd, "timeout": 30}]})
                notes.append("hook call_cap.py on SubagentStop")
        # push_gate also runs after a shell call, to check that a push moved the remote.
        if "push_gate" in wanted:
            post = data["hooks"].setdefault("PostToolUse", [])
            if not any(runs_script(g, "push_gate.py") for g in post):
                cmd = f'python "{args.add_hooks.rstrip("/")}/push_gate.py"'
                post.append({"matcher": "Bash|PowerShell",
                             "hooks": [{"type": "command", "command": cmd, "timeout": 30}]})
                notes.append("hook push_gate.py on PostToolUse")
    if not deny:
        perms.pop("deny")
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    json.loads(text)
    out_dir = args.out_dir or os.path.dirname(os.path.abspath(path))
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.basename(path)
    out = os.path.join(out_dir, (base[:-5] if base.endswith(".json") else base) + ".hardened.json")
    with open(out, "w", encoding="utf-8", newline="") as fh:
        fh.write(text.replace("\n", info["eol"]))
    for n in notes or ["no change needed"]:
        print(f"- {pc.redact_text(n)}")
    print("JSON parse: ok. Schema check: not run (no network fetch; validate with your editor's schema).")
    if platform == "windows":
        print(f'Copy-Item -LiteralPath "{out}" -Destination "{os.path.abspath(path)}"')
    else:
        print(f'cp "{out}" "{os.path.abspath(path)}"')
    return 0


def main(argv) -> int:
    ap = argparse.ArgumentParser(prog="perm_audit.py", description="Audit Claude Code permission settings, or write a repaired copy.",
                                 epilog="example: python perm_audit.py harden --settings .claude/settings.json --credential-denies")
    ap.add_argument("mode", choices=["audit", "harden"])
    ap.add_argument("--settings", action="append")
    ap.add_argument("--project")
    ap.add_argument("--platform", choices=["windows", "other"])
    ap.add_argument("--no-ask-rule", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--credential-denies", action="store_true")
    ap.add_argument("--add-hooks")
    ap.add_argument("--hook-denies", action="store_true",
                    help="add the hooks-folder deny rules without adding hooks (--add-hooks adds them too)")
    ap.add_argument("--hooks", help="with --add-hooks: the hooks to wire, from " + ",".join(HOOK_NAMES))
    ap.add_argument("--out-dir")
    args = ap.parse_args(argv)
    platform = platform_of(args.platform)
    if args.mode == "harden":
        if not args.settings or not os.path.isfile(args.settings[0]):
            print("harden: name one existing --settings file", file=sys.stderr)
            return 3
        return harden(args, platform)
    missing = [p for p in args.settings or [] if not os.path.isfile(p)]
    for p in missing:
        print(f"cannot read {p}: not a file", file=sys.stderr)
    if missing:
        print("NOT-RUN: a named settings file is missing", file=sys.stderr)
        return 3
    files = gather(args)
    if not files:
        print("NOT-RUN: no settings file found", file=sys.stderr)
        return 3
    plugins = None
    if not args.settings:
        plugins = ph.read_plugins(ph.plugins_root(), ph.enabled_plugins(files), os.path.abspath(args.project or os.getcwd()))
    findings, hooks, env = audit(files, platform, not args.no_ask_rule, args.project, plugins or ())
    for p in plugins or []:                  # the command text was for comparing; it is never shown
        p.pop("_hooks", None)
    if args.json:
        print(json.dumps({"tool": "perm_audit", "version": VERSION, "platform": platform,
                          "claude_home": pc.wfs.redact(pc.claude_home()),
                          "files": [{"path": f["path"], "scope": f["scope"], "tracked": f["tracked"],
                                     "error": f["error"]} for f in files],
                          "findings": findings, "hooks": hooks, "plugins": plugins, "env": env}, indent=2))
    else:
        print_text(files, findings, hooks, env, plugins)
    return 1 if findings else 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except SystemExit:
        raise
    except Exception as exc:
        print(f"perm_audit crashed: {type(exc).__name__}", file=sys.stderr)
        sys.exit(4)
