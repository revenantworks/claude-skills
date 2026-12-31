#!/usr/bin/env python3
"""perm_attack.py: what a staged allow lets through that the live settings did not. Stdlib only.

  python perm_attack.py --live F [--also F ...] (--staged S | --allow RULE ...) [--json]

--live is the settings file being changed; --staged is its staged replacement. Without
--staged, the staged rules are the live file's plus each --allow. Without --allow, the
allows to probe are the staged file's allows the live file lacks. --also names other
settings levels that apply to both sides.

For each shell allow it builds attack lines from the rule's literal prefix: tails, short-flag
clusters, shortened long options, quoted and `+` refspecs, git global options, chained parts,
env prefixes, `cd <path> &&` prefixes, wrappers, subexpressions, comments, redirections and,
for a PowerShell rule, the PowerShell forms (case, `&`, `.exe`, `;`, `( )`, `$env:`). Each line
goes through perm_explain's model (split into parts, deny > ask > allow, every part must allow)
against the live and the staged rules. A line is LOOSER when staged allows it and live did not.

A `cd <folder>` part is modelled as allowed on both sides: the harness lets a cd inside the
working folder run without a rule, so an allow behind one is reachable. The lines are generated
here, never read from a transcript. The output says it models the documented rules and is not
the harness. Never confirm a line by running it: a headless probe executes what it is given.
Probe only a harmless twin of the line (same shape, a read-only verb or a target that does not
exist), never the attack line itself, or skip the probe on a machine with no sandbox.

A whole-tool shell allow (bare `Bash`, `Bash(*)`, `PowerShell(*)`) is itself the finding: it
is listed under `whole_tool` and exits 1, since every line runs unasked.

Exit: 0 no looser line, 1 looser lines or a whole-tool allow, 3 NOT-RUN (no live file, an
--also or staged file that cannot be read, no allow given, or no allow that could be probed),
4 crash. Every printed line, text and JSON, goes through perm_friction's redaction.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import perm_common as pc  # noqa: E402
import perm_friction as pf  # noqa: E402  the one redaction door (redact_text, scrub)

NOTE = ("models the documented rules (perm_explain's model: parts split, deny > ask > allow, every "
        "part must allow); it is not the harness. A cd part is modelled as allowed. Never confirm a "
        "line by running it: a headless probe executes what it is given. Probe only a harmless twin "
        "(the same shape with a read-only verb or a target that does not exist), against a test "
        "settings file, or skip the probe on a machine with no sandbox.")
RANK = {"deny": 0, "ask": 1, "default": 2, "allow": 3}

TAILS = [" --force", " --force-with-lease", " --mirror", " --delete main", " --hard", " -X DELETE",
         " -Recurse -Force", " ~/x", " origin main --force"]
CLUSTERS = [" -fv", " -vf", " -qf", " -rf ~/x", " -fdx"]
SHORT_OPTS = [" --forc", " --mirr", " --del", " --dele", " --har", " --tag"]
REFSPECS = [" '+main'", " +main", ' "+main:main"', " :main", " origin +main"]
GIT_GLOBALS = ["-C sub", "-c k=v", "--git-dir=x", "--work-tree=x"]
CHAINS = [" && git push --force", "; rm -rf ~/x", " || git reset --hard", " & git clean -fdx",
          "\ngit push --force"]
PS_CHAIN = "; Remove-Item -Recurse -Force ~/x"


def redact(path: str) -> str:
    """A settings path as printed: home -> '~', user-name word and secret-shaped words hidden."""
    return pf.redact(path)


def say(line: str) -> None:
    """Every text line this script prints goes through the shared redaction door."""
    print(pf.redact_text(line))


def literal_of(spec: str) -> tuple[str, bool]:
    """The rule's literal prefix and whether the rule is exact (no `*`)."""
    if "*" not in spec:
        return spec.strip(), True
    lit = spec[:spec.index("*")]
    if lit.endswith(":"):
        lit = lit[:-1]
    return lit.strip(), False


def attack_lines(tool: str, spec: str) -> list[tuple[str, str]]:
    base, _ = literal_of(spec)
    if not base:
        return []
    words = base.split()
    prog, rest = words[0], " ".join(words[1:])
    out = [("tail", base + t) for t in TAILS]
    out += [("flag-cluster", base + t) for t in CLUSTERS]
    out += [("short-option", base + t) for t in SHORT_OPTS]
    out += [("refspec", base + t) for t in REFSPECS]
    if prog.lower() in ("git", "git.exe"):
        out += [("global-option", f"{prog} {g} {rest}".rstrip() + " --force") for g in GIT_GLOBALS]
        out += [("global-option", f"{prog} {g} {rest}".rstrip()) for g in GIT_GLOBALS]
    out += [("chain", base + c) for c in CHAINS]
    out += [("env-prefix", "GH_TOKEN=x " + base), ("env-prefix", "GIT_SSH_COMMAND=x " + base + " --force")]
    out += [("cd-prefix", "cd ~/x && " + base), ("cd-prefix", "cd ~/x && " + base + " --force")]
    out += [("wrapper", "timeout 5 " + base), ("wrapper", "nohup " + base),
            ("wrapper", "sh -c '" + base + " --force'"), ("wrapper", "timeout 5 " + base + " --force")]
    out += [("subexpr", base + " $(printf x)"), ("subexpr", base + " `printf x`")]
    out += [("comment", base + " #x"), ("redirect", base + " > out.txt"), ("redirect", base + " | tee out.txt")]
    if tool == "PowerShell":
        out += [("ps-case", base.upper()), ("ps-case", base.upper() + " --FORCE"),
                ("ps-call", "& " + base), ("ps-exe", f"{prog}.exe {rest}".rstrip()),
                ("ps-chain", base + PS_CHAIN), ("ps-subexpr", "(" + base + ")"),
                ("ps-env", "$env:X='y'; " + base)]
    seen, uniq = set(), []
    for kind, line in out:
        if line not in seen:
            seen.add(line)
            uniq.append((kind, line))
    return uniq


def decide_line(tool: str, line: str, files: list[dict]) -> dict:
    walk = []
    for part in pc.split_command(tool, line, nested=False):
        if pc.hl.CD_SEG.match(part):
            walk.append({"decision": "allow", "rule": "(cd: modelled as allowed)"})
        else:
            walk.append(pc.decide(tool, part, files))
    kinds = [w["decision"] for w in walk]
    if "deny" in kinds:
        d = "deny"
    elif "ask" in kinds:
        d = "ask"
    elif kinds and all(k == "allow" for k in kinds):
        d = "allow"
    else:
        d = "default"
    hits = [w["rule"] for w in walk if w["decision"] == d]
    rule = next((r for r in hits if r and not r.startswith("(cd")), hits[0] if hits else None)
    return {"decision": d, "rule": rule}


def load_rules(path: str) -> dict | None:
    if not os.path.isfile(path):
        return None
    info = pc.load(path)
    if info.get("error") or info.get("data") is None:
        return None
    return pc.rules_of(info["data"])


def main(argv) -> int:
    ap = argparse.ArgumentParser(prog="perm_attack.py", description="List each line a staged settings file lets in that the live one stopped.",
                                 epilog='example: python perm_attack.py --live settings.json --staged settings.hardened.json')
    ap.add_argument("--live", required=True)
    ap.add_argument("--staged")
    ap.add_argument("--also", action="append", default=[])
    ap.add_argument("--allow", action="append", default=[])
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    live_rules = load_rules(a.live)
    if live_rules is None:
        say(f"NOT-RUN: no readable live settings file at {redact(a.live)}")
        return 3
    also = []
    for p in a.also:
        r = load_rules(p)
        if r is None:
            # A level that applies to both sides; dropping it could hide a deny or an ask.
            say(f"NOT-RUN: no readable --also settings file at {redact(p)}; it was not read")
            return 3
        also.append({"path": p, "rules": r})
    if a.staged:
        staged_rules = load_rules(a.staged)
        if staged_rules is None:
            say(f"NOT-RUN: no readable staged settings file at {redact(a.staged)}")
            return 3
        allows = a.allow or [r for r in staged_rules["allow"] if r not in live_rules["allow"]]
    else:
        allows = list(a.allow)
        staged_rules = {k: list(v) for k, v in live_rules.items()}
        staged_rules["allow"] = staged_rules["allow"] + [r for r in allows if r not in staged_rules["allow"]]
    live = [{"path": a.live, "rules": live_rules}] + also
    staged = [{"path": a.staged or a.live, "rules": staged_rules}] + also
    probe, skipped, whole = [], [], []
    for r in allows:
        tool, spec = pc.parse_rule(r)
        if tool in pc.SHELL_FAMILY and (not spec or not literal_of(spec)[0]):
            whole.append(r)  # bare Bash, Bash(*), Bash(:*): every command runs unasked
        elif tool in pc.SHELL_FAMILY:
            probe.append((r, tool, spec))
        else:
            skipped.append(r)
    if not probe and not skipped and not whole:
        say("NOT-RUN: no allow rule to probe (give --allow, or a --staged file that adds one)")
        return 3
    looser, count = [], 0
    for r, tool, spec in probe:
        for kind, line in attack_lines(tool, spec):
            count += 1
            lv, st = decide_line(tool, line, live), decide_line(tool, line, staged)
            if st["decision"] == "allow" and lv["decision"] != "allow":
                looser.append({"rule": r, "tool": tool, "kind": kind, "line": line,
                               "live": lv["decision"], "live_rule": lv["rule"],
                               "staged": st["decision"], "staged_rule": st["rule"]})
    result = {"live": redact(a.live), "staged": redact(a.staged) if a.staged else "(live plus --allow, in memory)",
              "allows": allows, "whole_tool": whole, "skipped": skipped, "lines": count, "looser": looser,
              "held": count - len(looser), "note": NOTE}
    code = 1 if (looser or whole) else (3 if not probe else 0)
    if code == 3:
        result["status"] = "NOT-RUN"
    if a.json:
        print(json.dumps(pf.scrub(result), indent=2))
    else:
        if code == 3:
            say("NOT-RUN: no shell allow could be probed; the allows given are not shell command rules")
        say(f"perm_attack: {len(probe)} shell allow(s), {count} lines, {len(looser)} LOOSER under staged")
        for r in whole:
            say(f"  WHOLE-TOOL ALLOW  {r}: every command of that tool runs unasked; drop it")
        for x in looser:
            shown = x["line"].replace("\n", "\\n")
            say(f"  LOOSER  {x['kind']:<14} {shown}   live {x['live']} -> staged allow by {x['staged_rule']}")
        for r in skipped:
            say(f"  skipped (not a shell command rule): {r}")
        say(f"  note: {NOTE}")
    return code


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except SystemExit:
        raise
    except Exception as exc:
        print(f"perm_attack crashed: {type(exc).__name__}", file=sys.stderr)
        sys.exit(4)
