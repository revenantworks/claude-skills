#!/usr/bin/env python3
"""plugin_hooks.py: the hooks that plugins bring, and one hook that is wired twice. Stdlib only.

A module of perm_audit.py; it is not run by itself. It reads and never writes.

  read_plugins   for each Claude Code plugin that is on: hooks/hooks.json, and what the `hooks` key of
                 its plugin.json holds or names, one row per source. With no install record: every
                 plugin under the plugins folder, marked "cached, may be inactive".
  both_run       two entries of one script that the same tool call sets off together.

A hook is named by its script file only. The full command line is compared and never shown.
"""
from __future__ import annotations

import os
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "hooks"))
import loads  # noqa: E402
import perm_common as pc  # noqa: E402
from warden_fs import redact  # noqa: E402

SCRIPT = re.compile(r"""([^\s"'\\/]+\.(?:py|sh|ps1|js|mjs|ts|cmd|bat))\b""", re.I)
INACTIVE = "cached, may be inactive"


def hook_label(command: str) -> str:
    """The hook's script file name, or its first word; never the whole command line."""
    m = SCRIPT.findall(command or "")
    if m:
        return m[-1]
    first = (command or "").strip().split()
    return os.path.basename(first[0]) if first else "?"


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


def enabled_plugins(files: list[dict]) -> list[str]:
    """Plugin ids that are on once every level is merged; the nearer file wins."""
    merged = {}
    for f in reversed(files):
        block = (f["data"] or {}).get("enabledPlugins")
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
    manifest holds or names."""
    manifest = Path(plugin_dir) / ".claude-plugin" / "plugin.json"
    meta = loads.read_json(manifest)
    name = meta.get("name") if isinstance(meta, dict) else None
    if not isinstance(name, str) or not name.strip():
        name = os.path.basename(plugin_dir)
    out, seen = [], set()

    def add(origin: str, block=None, error: str | None = None) -> None:
        row = {"plugin": name, "events": sorted(block or {}), "source": source, "from": origin}
        out.append({**row, "error": error} if error else
                   {**row, "path": redact(os.path.abspath(plugin_dir)), "_hooks": hook_entries(block)})

    default = os.path.join(plugin_dir, "hooks", "hooks.json")
    if os.path.isfile(default):
        seen.add(os.path.normcase(os.path.realpath(default)))
        hj = loads.read_json(Path(default))
        if isinstance(hj, dict):
            add("hooks/hooks.json", hj.get("hooks") if isinstance(hj.get("hooks"), dict) else {})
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
                add(label, hj["hooks"])
            else:
                add(label, error=error or ("no hooks key" if isinstance(hj, dict) else "missing or unreadable"))
    return out


def plugins_root() -> str:
    moved = os.environ.get("CLAUDE_CODE_PLUGIN_CACHE_DIR")
    return os.path.abspath(os.path.expanduser(moved or os.path.join(pc.claude_home(), "plugins")))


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
            wired[(h["event"], h["hook"])].append((h, h["file"], None))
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
            out.append({"event": event, "hook": hook, "where": sorted(where), "unsure": unsure})
    return out
