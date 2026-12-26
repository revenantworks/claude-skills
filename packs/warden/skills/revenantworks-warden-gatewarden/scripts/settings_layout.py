#!/usr/bin/env python3
"""settings_layout.py: one read-only map of every settings level, permission rule and hook. Stdlib only.

gatewarden's `layout` entry. Run, never read into context. It reads and never writes: no
settings file, no hook folder, no modes file, no state folder is created or changed.

    python settings_layout.py [--project DIR] [--home DIR] [--settings F ...]
                              [--events FILE] [--since DAYS] [--json OUT]

What it reads (references/layout.md):
  settings   managed, local, project and user files (or the --settings list): permission rules,
             additionalDirectories, defaultMode, enabledPlugins and every hook entry
  plugins    hooks/hooks.json of each plugin that is on, from its install record, and what the
             `hooks` key of its plugin.json holds or names, one row per source; with no record,
             every one under the plugins folder, marked "cached, may be inactive". One with a
             "modules" list is a Revenantworks mod (mods/ in the skills repo), shown by name
             with the switch file
  events     gatewarden's event log (GATEWARDEN_EVENTS, else <state>/events.jsonl and its .1
             rotation; <state> is GATEWARDEN_STATE, else <home>/.claude/gatewarden) and the
             modes file beside it, for which rules interrupt most

What it prints: the levels; every rule and hook with where it lives; overlaps (a rule in two
files, a rule allowed and denied, an allow a deny shadows, two entries of one hook that both
run); the rules the event log shows interrupting most; and one proposed home per rule and hook.
The user folder is CLAUDE_CONFIG_DIR, else ~/.claude; --home reads <home>/.claude instead.
Hooks are named by their script file only, never by the full command line, and no `env` value
is read. Exit codes: 0 map written, 2 input error, 3 NOT-RUN (no settings file and no event
log), 4 crashed (exception type only).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "hooks"))
import loads  # noqa: E402
import perm_common as pc  # noqa: E402
from warden_fs import redact, write_json  # noqa: E402

DAY = 86400.0
GATEWARDEN_HOOKS = {"push_gate", "ci_stamp", "hyperv_lock", "call_cap", "launch_throttle", "heredoc_guard",
                    "golive_block", "outbound_text_guard", "work_guard", "compact_gate", "warden_digest",
                    "warden_review"}
DISPATCH_HOOKS = {"dispatch_gate", "dispatch_ledger_guard"}
HARD = {"push_gate.irreversible", "push_gate.unreadable", "golive_block", "hyperv_lock", "outbound_text_guard",
        "work_guard"}
CRED = re.compile(r"(?i)(\.ssh|\.aws|\.gnupg|\.npmrc|\.netrc|\.env\b|credentials|\.docker/config|secrets?)")
SCRIPT = re.compile(r"""([^\s"'\\/]+\.(?:py|sh|ps1|js|mjs|ts|cmd|bat))\b""", re.I)
SCOPE_ORDER = ("managed", "local", "project", "user", "given")
INACTIVE = "cached, may be inactive"
_HOME: list[str] = []  # the --home folder, shown as ~ like the real one


def show(path: str) -> str:
    """A path for output: the read home (real or --home) reads ~, then warden_fs redaction."""
    p = os.path.abspath(path) if os.path.isabs(path) else path
    for h in _HOME:
        if p == h or p.startswith(h + os.sep):
            p = "~" + p[len(h):]
            break
    return redact(p)


def discover(project: str, conf: str) -> list[tuple[str, str]]:
    """(scope, path) for every settings file that exists, managed first; conf is the user folder."""
    pf = os.environ.get("ProgramFiles")
    cands = [
        ("managed", os.path.join(pf, "ClaudeCode", "managed-settings.json") if pf else ""),
        ("managed", "/Library/Application Support/ClaudeCode/managed-settings.json"),
        ("managed", "/etc/claude-code/managed-settings.json"),
        ("local", os.path.join(project, ".claude", "settings.local.json")),
        ("project", os.path.join(project, ".claude", "settings.json")),
        ("user", os.path.join(conf, "settings.json")),
    ]
    return [(s, p) for s, p in cands if p and os.path.isfile(p)]


def hook_label(command: str) -> str:
    """The hook's script file name, or its first word; never the whole command line."""
    m = SCRIPT.findall(command or "")
    if m:
        return m[-1]
    first = (command or "").strip().split()
    return os.path.basename(first[0]) if first else "?"


def family(label: str) -> str:
    stem = os.path.splitext(label)[0]
    if stem in GATEWARDEN_HOOKS:
        return "gatewarden"
    if stem in DISPATCH_HOOKS:
        return "dispatchwright"
    return "other"


def hook_entries(block) -> list[dict]:
    """One row per handler of a `hooks` block. `_text` is for comparing only and is never shown."""
    out = []
    for event, groups in block.items() if isinstance(block, dict) else []:
        for g in groups if isinstance(groups, list) else []:
            handlers = g.get("hooks") if isinstance(g, dict) else None
            for h in handlers if isinstance(handlers, list) else []:
                if isinstance(h, dict):
                    text = pc.hook_text(h)
                    out.append({"event": event, "matcher": str(g.get("matcher") or ""), "hook": hook_label(text),
                                "_text": text})
    return out


def read_settings(pairs: list[tuple[str, str]]) -> tuple[list[dict], list[dict], list[dict]]:
    """files, rules, hooks. Rule and hook rows carry their file's scope and redacted path."""
    files, rules, hooks = [], [], []
    for scope, path in pairs:
        info = pc.load(path)
        data = info["data"] or {}
        where = show(path)
        tracked = pc.is_tracked(path)
        files.append({"scope": scope, "path": where, "tracked": tracked, "error": info["error"],
                      "defaultMode": (data.get("permissions") or {}).get("defaultMode"),
                      "enabledPlugins": sorted(k for k, v in (data.get("enabledPlugins") or {}).items() if v)})
        if not info["data"]:
            continue
        perms = data.get("permissions") or {}
        for kind, items in pc.rules_of(data).items():
            for r in items:
                rules.append({"kind": kind, "rule": r, "scope": scope, "file": where, "tracked": tracked})
        for d in perms.get("additionalDirectories") or []:
            if isinstance(d, str):
                rules.append({"kind": "directory", "rule": show(d), "scope": scope, "file": where,
                              "tracked": tracked})
        hooks += [{**h, "family": family(h["hook"]), "scope": scope, "file": where, "tracked": tracked}
                  for h in hook_entries(data.get("hooks"))]
    return files, rules, hooks


def enabled_plugins(pairs: list[tuple[str, str]]) -> list[str]:
    """Plugin ids that are on once every level is merged; the nearer file wins."""
    merged = {}
    for _, path in reversed(pairs):
        block = (pc.load(path)["data"] or {}).get("enabledPlugins")
        merged.update(block if isinstance(block, dict) else {})
    return sorted(k for k, v in merged.items() if v)


def manifest_path(plugin_dir: str, named: str) -> tuple[str, str, str | None]:
    """(real path, name to show, why it is not read) for a hooks file that a manifest names. The name is
    cut at the first space: a command put there by mistake is not shown."""
    words = named.split()
    label = pc.redact_text(words[0] + (" ..." if len(words) > 1 else "")) if words else "plugin.json"
    try:
        real, root = os.path.realpath(os.path.join(plugin_dir, named)), os.path.realpath(plugin_dir)
    except (OSError, ValueError):
        return "", label, "unreadable path"
    if not os.path.normcase(real).startswith(os.path.normcase(root).rstrip(os.sep) + os.sep):
        return real, label, "leaves the plugin's folder: not read"
    return real, label, None if named.startswith("./") else "does not start with ./: not read"


def plugin_rows(plugin_dir: str, source: str) -> list[dict]:
    """One row per place this plugin's hooks come from: hooks/hooks.json, then what the `hooks` key of its
    manifest holds or names. A "modules" list marks a Revenantworks-style mod."""
    manifest = Path(plugin_dir) / ".claude-plugin" / "plugin.json"
    meta = loads.read_json(manifest)
    name = meta.get("name") if isinstance(meta, dict) else None
    if not isinstance(name, str) or not name.strip():
        name = os.path.basename(plugin_dir)
    out, seen = [], set()

    def add(origin: str, block=None, mod: bool = False, error: str | None = None) -> None:
        row = {"plugin": name, "mod": mod, "events": sorted(block or {}), "source": source, "from": origin}
        out.append({**row, "error": error} if error else
                   {**row, "path": show(plugin_dir), "_hooks": hook_entries(block)})

    default = os.path.join(plugin_dir, "hooks", "hooks.json")
    if os.path.isfile(default):
        seen.add(os.path.normcase(os.path.realpath(default)))
        hj = loads.read_json(Path(default))
        if isinstance(hj, dict):
            add("hooks/hooks.json", hj.get("hooks") if isinstance(hj.get("hooks"), dict) else {}, bool(hj.get("modules")))
        else:
            add("hooks/hooks.json", error="unreadable hooks.json")
    if not isinstance(meta, dict):
        if manifest.is_file():
            add("plugin.json", error="unreadable plugin.json")
        return out
    declared = meta.get("hooks")
    for item in declared if isinstance(declared, list) else [] if declared is None else [declared]:
        if isinstance(item, dict):
            add("plugin.json, inline", item)
        elif not isinstance(item, str):
            add("plugin.json", error="a hooks entry that is no path and no object")
        else:
            real, label, error = manifest_path(plugin_dir, item)
            if not error and os.path.normcase(real) in seen:
                continue
            hj = None if error else loads.read_json(Path(real))
            if not error:
                seen.add(os.path.normcase(real))
            if isinstance(hj, dict) and isinstance(hj.get("hooks"), dict):
                add(label, hj["hooks"], bool(hj.get("modules")))
            else:
                add(label, error=error or ("no hooks key" if isinstance(hj, dict) else "missing or unreadable"))
    return out


def read_plugins(root: str, enabled: list[str], project: str) -> list[dict]:
    """The hooks of each plugin that is on. With no install record: every plugin found, marked."""
    data = loads.read_json(Path(root) / "installed_plugins.json")
    records = data.get("plugins") if isinstance(data, dict) and isinstance(data.get("plugins"), dict) else None
    out, resolved = [], records is not None
    for pid in enabled:
        pname, _, market = pid.partition("@")
        here = loads.in_place_path(Path(root), market, pname)
        dirs = {str(here): "in place"} if here else {}
        for inst in (records or {}).get(pid) or [] if not here else []:
            if not isinstance(inst, dict) or (inst.get("scope") in ("project", "local") and os.path.normcase(
                    os.path.abspath(str(inst.get("projectPath") or ""))) != os.path.normcase(project)):
                continue
            path = str(inst.get("installPath") or "")
            if not os.path.isdir(path):
                path = os.path.join(root, "cache", market, pname, str(inst.get("version", "")))
            dirs[path] = "installed"
        resolved = resolved or bool(dirs)
        out += [row for d, source in dirs.items() for row in plugin_rows(d, source)]
    if resolved or not os.path.isdir(root):
        return sorted(out, key=lambda p: p["plugin"])
    base_depth, found = root.rstrip(os.sep).count(os.sep), set()
    for dp, dns, fns in os.walk(root):
        if dp.count(os.sep) - base_depth > 7:
            dns[:] = []
            continue
        dns[:] = [d for d in dns if d not in ("node_modules", ".git")]
        if {"hooks": "hooks.json", ".claude-plugin": "plugin.json"}.get(os.path.basename(dp)) in fns:
            found.add(os.path.dirname(dp))
    out += [row for d in sorted(found) for row in plugin_rows(d, INACTIVE)]
    return sorted(out, key=lambda p: p["plugin"])


def state_dir(home: str) -> str:
    return os.environ.get("GATEWARDEN_STATE") or os.path.join(home, ".claude", "gatewarden")


def read_events(path: str, since_days: float) -> tuple[list[dict], bool]:
    since = time.time() - since_days * DAY
    rows, found = [], False
    for p in (path + ".1", path):
        try:
            with open(p, encoding="utf-8") as fh:
                found = True
                for line in fh:
                    try:
                        r = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(r, dict) and float(r.get("at", 0) or 0) >= since:
                        rows.append(r)
        except OSError:
            pass
    return rows, found


def mode_of(rule: str, cfg: dict) -> str:
    """The modes file's entry for the rule or its hook, else guard for a hard rule, else the default."""
    rules = cfg.get("rules") if isinstance(cfg.get("rules"), dict) else {}
    for key in (rule, rule.split(".", 1)[0]):
        if rules.get(key) in ("watch", "nudge", "guard"):
            return rules[key]
    if rule in HARD:
        return "guard"
    return cfg.get("default") if cfg.get("default") in ("watch", "nudge", "guard") else "watch"


def interruptions(rows: list[dict], cfg: dict) -> list[dict]:
    by = defaultdict(list)
    for r in rows:
        by[str(r.get("rule") or "?")].append(r)
    out = []
    for rule, rs in by.items():
        c = Counter(str(r.get("outcome") or "") for r in rs)
        out.append({"rule": rule, "events": len(rs), "blocked": c["blocked"], "nudged": c["nudged"],
                    "logged": c["logged"], "sessions": len({r.get("session") for r in rs}),
                    "mode": mode_of(rule, cfg)})
    # Interrupting first: a refusal stops the owner, a nudge stops Claude; a watch line stops nobody.
    return sorted(out, key=lambda x: (-(x["blocked"] * 2 + x["nudged"]), -x["events"], x["rule"]))


NAMES_ONLY = re.compile(r"[A-Za-z0-9_\-\s,|]*")
TOOL_NAMES = sorted({*pc.PRIMARY_FIELD, *pc.DEAD_TOOLS, "Agent", "Task", "WebSearch", "Skill", "TodoWrite"})


def matchers_meet(a: str, b: str) -> bool:
    """Can one tool call match both? Empty and `*` match every tool; names split by `|` or `,` match whole
    names; any other text is a regular expression that is searched for, so `Edit.*` also hits NotebookEdit."""
    if {a.strip(), b.strip()} & {"", "*", ".*"} or a == b:
        return True

    def hit(matcher: str, name: str) -> bool:
        if NAMES_ONLY.fullmatch(matcher):
            return name in names(matcher)
        try:
            return re.search(matcher, name) is not None
        except re.error:
            return False

    def names(matcher: str) -> list[str]:
        return [n.strip() for n in re.split(r"[|,]", matcher) if n.strip()]
    tried = {n for m in (a, b) for n in (names(m) if NAMES_ONLY.fullmatch(m) else [re.sub(r"\.[*+]|[\^$()]", "", m)])}
    return any(hit(a, n) and hit(b, n) for n in tried | set(TOOL_NAMES))


def both_run(hooks: list[dict], plugins: list[dict]) -> list[dict]:
    """Entries of one script that one call sets off together. The same entry in two settings files
    runs once; a plugin's copy always runs beside the settings one."""
    out = []
    wired = defaultdict(list)
    for h in hooks:
        if SCRIPT.search(h["hook"]):
            wired[(h["event"], h["hook"])].append((h, f"{h['scope']}:{h['file']}", None))
    for p in plugins:
        for h in p.get("_hooks") or []:
            if (h["event"], h["hook"]) in wired:
                wired[(h["event"], h["hook"])].append((h, f"plugin:{p['plugin']}", p["source"]))
    for (event, hook), hs in sorted(wired.items()):
        where, unsure = set(), False
        for i, (x, wx, _) in enumerate(hs):
            for y, wy, src in hs[i + 1:]:
                # settings rows come first, so x is a plugin row only when y is one too
                if wx.startswith("plugin:") or not matchers_meet(x["matcher"], y["matcher"]):
                    continue
                if src or x["_text"] != y["_text"]:
                    where |= {wx, wy}
                    unsure = unsure or src == INACTIVE
        if where:
            out.append({"kind": "hook-twice", "rule": hook, "rule_kind": event, "where": sorted(where),
                        "note": "two entries for this script match the same tool, so both run"
                                + (" (if that plugin is on)" if unsure else "")})
    return out


def overlaps(rules: list[dict], hooks: list[dict], plugins: list[dict]) -> list[dict]:
    out = []
    seen = defaultdict(list)
    for r in rules:
        seen[(r["kind"], r["rule"])].append(r)
    for (kind, rule), rs in sorted(seen.items()):
        if len({x["file"] for x in rs}) > 1:
            out.append({"kind": "duplicate", "rule": rule, "rule_kind": kind,
                        "where": sorted({f"{x['scope']}:{x['file']}" for x in rs}),
                        "note": "the same rule in more than one file; one copy is enough"})
    dead = {r["rule"] for r in rules if pc.dead_path_rule(*pc.parse_rule(r["rule"]))}  # audit names these
    denies = [r for r in rules if r["kind"] == "deny" and r["rule"] not in dead]
    for r in rules:
        if r["kind"] not in ("allow", "ask") or r["rule"] in dead:
            continue
        tool, spec = pc.parse_rule(r["rule"])
        sample = pc.sample_of(spec) if spec else ""
        for d in denies:
            dt, dspec = pc.parse_rule(d["rule"])
            if not pc.tool_family_match(dt, tool):
                continue
            same = d["rule"] == r["rule"]
            if same or (spec is not None and pc.spec_matches(tool, dspec, sample)) or dspec is None:
                out.append({"kind": "conflict" if same else "shadowed", "rule": r["rule"], "rule_kind": r["kind"],
                            "where": [f"{r['scope']}:{r['file']}", f"{d['scope']}:{d['file']}"],
                            "note": f"deny {d['rule']} is checked first, so this {r['kind']} rule never decides"})
                break
    out += both_run(hooks, plugins)
    mods = sorted({p["plugin"] for p in plugins if p.get("mod")})
    for h in hooks:
        if h["family"] == "gatewarden" and mods:
            out.append({"kind": "mod-beside-hook", "rule": h["hook"], "rule_kind": h["event"],
                        "where": [f"{h['scope']}:{h['file']}"] + mods,
                        "note": "a mod sits beside this hook and may answer the same call; no mod stands in "
                                "for it (references/hooks.md)"})
            break
    return out


def propose(rules: list[dict], hooks: list[dict]) -> list[dict]:
    """One proposed home per rule and per hook, with the reason. A proposal only; nothing moves."""
    out = []
    grouped = defaultdict(list)
    for r in rules:
        grouped[(r["kind"], r["rule"])].append(r)
    for (kind, rule), rs in sorted(grouped.items()):
        now = sorted({x["scope"] for x in rs}, key=SCOPE_ORDER.index)
        tracked = any(x["tracked"] for x in rs)
        home, why = now[0], "where it is: nothing here suggests a better level"
        if "managed" in now:
            home, why = "managed", "an administrator's rule; it stays managed and wins over every other level"
        elif kind == "ask" and (tracked or "project" in now):
            home, why = "local", ("an ask rule in a tracked or shared file stalls an unattended run; keep it in the "
                                  "untracked settings.local.json, or make it a deny (rule ask-in-tracked)")
        elif kind == "directory":
            home, why = ("local", "an added directory is a machine path; keep it out of the shared project file") \
                if "project" in now else (now[0], "a machine path, kept where it is")
        elif re.search(r"\(\./|\(\*\*/|\([^)~/]*\.\w+\)", rule):
            home, why = "project", "the rule names a repo-relative path, so it travels with the repo"
        elif kind == "deny" and CRED.search(rule):
            home, why = "user", "a credential-path deny guards every project, so it belongs in user settings"
        elif re.search(r"\((?:~|/|[A-Za-z]:)", rule):
            home, why = "user", "the rule names a home or absolute path, so it belongs to this machine's user settings"
        if len(now) > 1 and home in now and "managed" not in now:
            why += f"; drop the copies in {', '.join(s for s in now if s != home)}"
        out.append({"what": f"{kind} {rule}", "now": now, "home": home, "why": why})
    wired = defaultdict(list)
    for h in hooks:
        wired[(h["event"], h["hook"])].append(h)
    for (event, hook), hs in sorted(wired.items()):
        now = sorted({x["scope"] for x in hs}, key=SCOPE_ORDER.index)
        fam = hs[0]["family"]
        if "managed" in now:
            home, why = "managed", "an administrator's hook; it stays managed"
        elif fam in ("gatewarden", "dispatchwright"):
            home, why = "user", (f"a {fam} hook is installed once in ~/.claude/hooks/ and wired in user settings; "
                                 "a second, different entry in a project runs too")
        else:
            home, why = now[0], "a repo's own hook stays with the repo; a personal one belongs in user settings"
        if len(now) > 1:
            why += f"; drop the copies in {', '.join(s for s in now if s != home)}"
        out.append({"what": f"hook {event} {hook}", "now": now, "home": home, "why": why})
    return out


def print_text(m: dict) -> None:
    print(f"user folder: {m['claude_home']}")
    print(f"settings levels ({len(m['files'])}):")
    for f in m["files"]:
        extra = f"  ERROR {f['error']}" if f["error"] else ""
        print(f"  {f['scope']:8} {f['path']}  tracked={'yes' if f['tracked'] else 'no'}"
              f"  defaultMode={f['defaultMode'] or '-'}  plugins={len(f['enabledPlugins'])}{extra}")
    print(f"rules ({len(m['rules'])}):")
    for r in m["rules"]:
        print(f"  {r['kind']:9} {r['rule']}  [{r['scope']}]")
    print(f"hooks ({len(m['hooks'])}):")
    for h in m["hooks"]:
        print(f"  {h['event']:16} [{h['matcher'] or '*'}] {h['hook']}  {h['family']}  [{h['scope']}]")
    if m["plugins"]:
        print(f"plugin hooks ({len(m['plugins'])}):")
        for p in m["plugins"]:
            print(f"  {p['plugin']}  {'mod' if p.get('mod') else 'plugin'}  events={','.join(p.get('events') or []) or '-'}"
                  f"  {p['source']}  {p['from']}" + (f"  ERROR {p['error']}" if p.get("error") else ""))
    print(f"overlaps ({len(m['overlaps'])}):")
    for o in m["overlaps"]:
        print(f"  {o['kind']:15} {o['rule_kind']} {o['rule']}  in {' + '.join(o['where'])}  - {o['note']}")
    ev = m["events"]
    print(f"interruptions, last {ev['since_days']:g} days ({ev['log'] or 'no event log'}):")
    for i in ev["rules"][:15]:
        print(f"  {i['rule']:26} mode={i['mode']:5} blocked={i['blocked']} nudged={i['nudged']} "
              f"logged={i['logged']} sessions={i['sessions']}")
    print(f"proposed homes ({len(m['homes'])}):")
    for h in m["homes"]:
        print(f"  {h['what']}  now={'+'.join(h['now'])} -> {h['home']}  - {h['why']}")
    print("A map and proposals only: nothing was written. Moving a rule is the owner's edit "
          "(or gatewarden harden's finished file); where a non-permission rule lives is rigwright's.")


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="settings_layout.py", description="gatewarden layout: read-only settings map")
    ap.add_argument("--project", default=None)
    ap.add_argument("--home", default=None, help="home folder to read (default: the real one)")
    ap.add_argument("--settings", nargs="*", default=None, help="read these files instead of discovering")
    ap.add_argument("--events", default=None, help="event log path (default: gatewarden's)")
    ap.add_argument("--since", type=float, default=28.0, help="days of events to read (default 28)")
    ap.add_argument("--json", dest="out", default=None, help="write JSON here ('-' for stdout)")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 2
    home = os.path.abspath(a.home or os.path.expanduser("~"))
    conf = os.path.join(home, ".claude") if a.home else pc.claude_home()
    plugins_root = os.environ.get("CLAUDE_CODE_PLUGIN_CACHE_DIR") if not a.home else None
    plugins_root = os.path.abspath(os.path.expanduser(plugins_root or os.path.join(conf, "plugins")))
    project = os.path.abspath(a.project or os.getcwd())
    _HOME[:] = [home]
    if a.settings is not None:
        missing = [p for p in a.settings if not os.path.isfile(p)]
        if missing:
            print(f"error: {len(missing)} settings file(s) not found", file=sys.stderr)
            return 2
        pairs = [("given", p) for p in a.settings]
    else:
        pairs = discover(project, conf)
    files, rules, hooks = read_settings(pairs)
    plugins = read_plugins(plugins_root, enabled_plugins(pairs), project)
    found_overlaps = overlaps(rules, hooks, plugins)
    for row in hooks + plugins:  # the command text was for comparing; it is never shown
        row.pop("_text", None)
        row.pop("_hooks", None)
    sdir = state_dir(home)
    log = a.events or os.environ.get("GATEWARDEN_EVENTS") or os.path.join(sdir, "events.jsonl")
    rows, found = read_events(log, a.since)
    try:
        with open(os.environ.get("GATEWARDEN_MODES") or os.path.join(sdir, "modes.json"), encoding="utf-8") as fh:
            cfg = json.load(fh)
        cfg = cfg if isinstance(cfg, dict) else {}
    except (OSError, ValueError):
        cfg = {}
    if not files and not found:
        print("layout: NOT-RUN: no settings file at any level and no gatewarden event log", file=sys.stderr)
        return 3
    switch = os.path.join(home, ".claude", "revenantworks", "switches.json")
    m = {"tool": "gatewarden.settings_layout", "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
         "claude_home": show(conf), "files": files, "rules": rules, "hooks": hooks, "plugins": plugins,
         "mods_switch_file": show(switch) if os.path.isfile(switch) else None,
         "overlaps": found_overlaps,
         "events": {"log": show(log) if found else None, "since_days": a.since,
                    "rules": interruptions(rows, cfg)},
         "homes": propose(rules, hooks)}
    if a.out:
        write_json(m, a.out)
    if a.out != "-":
        print_text(m)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as exc:  # never echo file content in a crash
        print(f"layout: crashed ({type(exc).__name__})", file=sys.stderr)
        sys.exit(4)
