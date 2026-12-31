#!/usr/bin/env python3
"""perm_explain.py: say which permission rule decides one tool call, from which
file, and why; and name the bypass shape when a deny looks like it should match
but does not. Stdlib only.

  python perm_explain.py --tool Bash --input "git -C . push" [--settings F ...] [--project DIR] [--json]

Exit: 0 answered, 3 NOT-RUN (a file it cannot read, or a rule or command form it does not model), 4 crash.

Walk: every file's deny rules, then ask, then allow; first match wins; a deny in
any file beats an allow in any other. A Bash or PowerShell line is split into its
parts, nested commands included, and each is decided; one deny denies the line,
so does a Read or Edit deny on a file that cat, head, tail, sed, tee or a redirect names,
and an allow needs every part allowed. ALLOW means the whole line was read: a form it cannot
read, or that no allow rule approves, is named and ends in exit 3. An allow on a protected or a
network path is answered as default. A dead path rule, such as Write(x/**), is named and
passed over, and so is an allow such as Edit(*) on a path outside the working folders
(--project, else this folder, and additionalDirectories). Env values are never read into the output.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import perm_common as pc  # noqa: E402

# -C and -c always take a value in git, so neither is also a bare flag: one reading per option, and a
# line that does not match fails without exponential backtracking (CodeQL py/redos).
GIT_OPT = re.compile(r"^(git(?:\.exe)?)\s+((?:-[Cc]\s+\S+|--[\w-]+(?:=\S+)?|-[abd-zABD-Z])\s+)+(.*)$")
SHELL_C = re.compile(r"""(?i)^(?:\S*[\\/])?(?:sh|bash|zsh|dash|pwsh|powershell|cmd)(?:\.exe)?\s+(?:-c|-command|/c)\s+(['"]?)(.*)\1\s*$""")


def bypasses(tool: str, part: str, files: list[dict]) -> list[dict]:
    found = []
    variants = []
    first = part.split()[0] if part.split() else ""
    if re.search(r"[\\/]", first):
        base = re.split(r"[\\/]", first)[-1]
        base = re.sub(r"(?i)\.exe$", "", base)
        variants.append(("absolute-path", " ".join([base] + part.split()[1:])))
    m = GIT_OPT.match(part)
    if m:
        variants.append(("git-global-option", f"git {m.group(3)}"))
    m = SHELL_C.match(part)
    if m:
        variants.append(("shell-wrapper", m.group(2)))
    for shape, variant in variants:
        for f in files:
            for r in f["rules"]["deny"]:
                rt, spec = pc.parse_rule(r)
                if pc.tool_family_match(rt, tool) and pc.spec_matches(tool, spec, variant):
                    found.append({"shape": shape, "rule": r, "file": f["path"],
                                  "note": f"`{part}` runs what `{variant}` runs, but the rule matches text, not intent"})
    return found


def where(w: dict, raws: dict, launch: str) -> str:
    """The rule's file as `path:line`, home redacted, and marked when it is the launch folder's."""
    if not w["file"]:
        return ""
    w["line"] = pc.line_of(raws[w["file"]], w["rule"], w["decision"])
    own = os.path.normcase(os.path.dirname(os.path.dirname(os.path.abspath(w["file"])))) == os.path.normcase(launch)
    return (f"  ({pc.redact(w['file'])}" + (f":{w['line']}" if w["line"] else "") + ")"
            + (" (launch folder)" if own else ""))


def any_depth(rule: str | None) -> str:
    tool, spec = pc.parse_rule(rule or "")
    bare = tool in pc.PATH_TOOLS and spec and not re.search(r"[\\/~!]", spec) and spec.strip("*")
    return "  matches at any depth" if bare else ""


def main(argv) -> int:
    ap = argparse.ArgumentParser(prog="perm_explain.py", description="Say which rule decides one call, and why.",
                                 epilog='example: python perm_explain.py --tool Bash --input "git -C . push" --settings settings.json')
    ap.add_argument("--tool", required=True)
    ap.add_argument("--input", required=True, help="the command, path or URL the call carries")
    ap.add_argument("--settings", action="append")
    ap.add_argument("--project")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    cwd = a.project or os.getcwd()
    files, raws = [], {}
    for path in a.settings or [p for _, p in pc.discover(cwd)]:
        info = pc.load(path) if os.path.isfile(path) else {"error": "not a file"}
        if info["error"]:
            print(f"cannot read {path}: {info['error']}", file=sys.stderr)
            return 3
        raws[path] = info["raw"]
        files.append({"path": path, "rules": pc.rules_of(info["data"]), "dirs": pc.added_dirs(info["data"])})
    dead = pc.dead_rules(a.tool, a.input, files, cwd)
    walk, bys, unread = [], [], []
    closed = None
    for part in pc.split_command(a.tool, a.input):
        d = pc.decide(a.tool, part, files, cwd)
        if d["decision"] == "allow" and a.tool in pc.PATH_TOOLS:
            closed = pc.never_allowed(a.tool, part, os.path.abspath(cwd))
            d = {"decision": "default", "rule": None, "file": None} if closed else d
        rule = pc.not_modelled(d, a.tool, part, files, cwd)
        if rule:
            unread.append(rule)
        elif d["decision"] == "deny":
            unread, walk = [], walk + [{**d, "segment": part}]
            break                            # one sure deny denies the line
        d["segment"] = part
        walk.append(d)
        if d["decision"] != "deny" and a.tool in pc.SHELL_FAMILY:
            bys += bypasses(a.tool, part, files)
    else:
        denies, doubts = pc.shell_limits(a.tool, a.input, files, cwd)
        if denies:
            unread, walk = [], walk + denies[:1]
        else:
            unread += pc.read_line(a.tool, a.input)[2] if a.tool in pc.SHELL_FAMILY else ()
            unread += doubts if all(w["decision"] == "allow" for w in walk) else []
    if unread:
        for rule in dict.fromkeys(unread):
            print(f"not modelled: {pc.redact_text(rule)}")
        print("NOT-RUN: that rule or form could decide this call; try it in Claude Code")
        return 3
    kinds = [w["decision"] for w in walk]
    if "deny" in kinds:
        decision = "deny"
    elif "ask" in kinds:
        decision = "ask"
    elif kinds and all(k == "allow" for k in kinds):
        decision = "allow"
    else:
        decision = "default"
    short = pc.short_rules(a.tool, a.input, files, cwd) if decision == "default" else []
    places = [where(w, raws, os.path.abspath(cwd)) for w in walk]   # before redaction: the line is found by the rule
    dead_at = [where({**x, "decision": x["kind"]}, raws, os.path.abspath(cwd)) for x in dead]
    short_at = [where({**x, "decision": "allow"}, raws, os.path.abspath(cwd)) for x in short]
    for x in walk + bys + dead + short:
        x.update({k: pc.redact_text(x[k]) for k in ("rule", "segment", "note", "live") if x.get(k)})
    at = kinds.index(decision) if decision in kinds else None
    decider = {"rule": None, "file": None} if at is None else walk[at]
    result = {"tool": a.tool, "decision": decision, "rule": decider["rule"], "file": decider["file"],
              "line": decider.get("line", 0),
              "walk": walk, "bypass": bys, "dead": dead, "short": short,
              "closed": closed and f"{closed}: no allow rule approves it; dontAsk denies it",
              "note": "models the documented rule order; the harness is the authority. "
                      "'default' means no rule decides and the permission mode does."}
    if a.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"{decision.upper()}  by {result['rule'] or 'no rule'}"
              + (places[at] if at is not None else "") + any_depth(result["rule"]))
        for w in walk:
            print(f"  part `{w['segment']}` -> {w['decision']} {w['rule'] or ''}")
        for x, at_file in zip(dead, dead_at):
            print(f"  DEAD RULE {x['kind']} {x['rule']}{at_file}: a path rule for {a.tool} is never matched; "
                  f"the live form is {x['live']}")
        for x, at_file in zip(short, short_at):
            print(f"  OUT OF REACH allow {x['rule']}{at_file}: it covers the working folders only and this path is "
                  "outside them (before 2.1.317 it covered every path)")
        if closed:
            print(f"  NOT PRE-APPROVED {result['closed']}")
        for b in bys:
            print(f"  BYPASS {b['shape']}: deny {b['rule']} does not match. {b['note']}")
        print(f"  {result['note']}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except SystemExit:
        raise
    except Exception as exc:
        print(f"perm_explain crashed: {type(exc).__name__}", file=sys.stderr)
        sys.exit(4)
