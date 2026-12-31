#!/usr/bin/env python3
"""warden_review.py: read gatewarden's event log and set each rule's mode. Stdlib only.

Every hook starts in watch: it logs what it would have stopped and lets the work run. Rules
marked hard (a force or delete push, a push the gate cannot read, a private name in a public
push) are guard in every mode: no entry moves them, and `set` refuses them.
This script is the only thing that moves a rule, and it moves one only on your command.

  python warden_review.py                      # the report: each rule, its mode and its hits, last 7 days
  python warden_review.py report --days 28
  python warden_review.py set <rule> watch|nudge|guard [--days N]
  python warden_review.py reset <rule>         # back to the shipped default

Example: python warden_review.py set push_gate guard

A rule is `<hook>` or `<hook>.<rule>` (push_gate.no_ci); a hook entry covers its soft rules.
A watch or nudge entry expires after --days (default 30, at most 90), then the rule returns to
its shipped default; a guard entry does not expire.
"""
from __future__ import annotations

import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hooklib as hl  # noqa: E402

DAY = 86400.0
KNOWN = {
    "push_gate.irreversible": True, "push_gate.unreadable": True, "push_gate.shape": True, "push_gate.public_leak": True,
    "push_gate.no_intent": False, "push_gate.range": False, "push_gate.head": False,
    "push_gate.public_branch": False, "push_gate.public_main": False, "push_gate.no_ci": False,
    "call_cap": False,
}
HOOKS = {r.split(".", 1)[0] for r in KNOWN}
SET_DAYS, MAX_DAYS = 30.0, 90.0


def hard_rules_of(name: str) -> list[str]:
    """The hard rules a rule or hook name covers: itself when hard, or a hook's hard rules."""
    return sorted(r for r, h in KNOWN.items() if h and (r == name or r.split(".", 1)[0] == name))


def check_settable(name: str) -> str:
    """'' when `set` may write an entry for `name`; else the refusal."""
    if name not in KNOWN and name not in HOOKS:
        return f"{name} is not a gatewarden rule. Known: {', '.join(sorted(KNOWN))}."
    if KNOWN.get(name):
        return (f"{name} is a hard rule: guard in every mode, and no modes entry changes it. "
                "If you want the act, run it in your own terminal. Nothing was changed.")
    return ""


def read_events(days: float) -> list[dict]:
    since = time.time() - days * DAY
    rows = []
    for path in (hl.events_path() + ".1", hl.events_path()):
        try:
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    try:
                        r = json.loads(line)
                    except ValueError:
                        continue
                    if float(r.get("at", 0)) >= since:
                        rows.append(r)
        except OSError:
            pass
    return rows


def save_modes(cfg: dict) -> None:
    os.makedirs(os.path.dirname(hl.modes_path()) or ".", exist_ok=True)
    cfg.setdefault("default", "watch")
    cfg["updated"] = time.strftime("%Y-%m-%d")
    hl.write_json_atomic(hl.modes_path(), cfg)


def report(days: float) -> str:
    rows = read_events(days)
    rules = dict(KNOWN)
    for r in rows:
        rules.setdefault(str(r.get("rule") or "?"), bool(r.get("hard")))
    out = [f"gatewarden: last {days:g} days, modes file {hl.modes_path()}", f"{'rule':26} {'mode':6} {'hits':>4} {'sessions':>8}"]
    for rule in sorted(rules):
        mine = [r for r in rows if r.get("rule") == rule]
        out.append(f"{rule:26} {hl.mode_for(rule, rules[rule]):6} {len(mine):>4} {len({r.get('session') for r in mine}):>8}"
                   + ("  hard: always guard" if rules[rule] else ""))
    out.append("Change one with: python warden_review.py set <rule> watch|nudge|guard")
    return "\n".join(out)


def main(argv: list[str]) -> int:
    verb = argv[0] if argv else "report"
    cfg = hl.load_modes()
    if verb == "report":
        try:
            days = float(argv[argv.index("--days") + 1]) if "--days" in argv else 7.0
        except (IndexError, ValueError):
            days = -1.0
        if not 0 < days <= 3650:
            print("warden_review: report --days must be a number of days above 0.", file=sys.stderr)
            return 2
        print(report(days))
        return 0
    if verb == "set" and len(argv) in (3, 5) and argv[2] in hl.MODES and (len(argv) == 3 or argv[3] == "--days"):
        rule, mode = argv[1], argv[2]
        why = check_settable(rule)
        if why:
            print(f"warden_review: {why}", file=sys.stderr)
            return 2
        try:
            days = float(argv[4]) if len(argv) == 5 else SET_DAYS
        except ValueError:
            days = 0.0
        if not 0 < days <= MAX_DAYS:
            print(f"warden_review: --days must be above 0 and at most {MAX_DAYS:g}.", file=sys.stderr)
            return 2
        until = time.time() + days * DAY
        cfg.setdefault("rules", {})[rule] = "guard" if mode == "guard" else {"mode": mode, "until": until}
        save_modes(cfg)
        print(f"{rule} is now {mode}" + ("." if mode == "guard" else
              f" until {time.strftime('%Y-%m-%d %H:%M', time.localtime(until))}; then its shipped default."))
        held = hard_rules_of(rule)
        if held:
            print(f"Hard rules stay guard whatever this entry says: {', '.join(held)}.")
        return 0
    if verb == "reset" and len(argv) == 2:
        (cfg.get("rules") or {}).pop(argv[1], None)
        save_modes(cfg)
        print(f"{argv[1]} is back to its shipped default.")
        return 0
    if verb in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    print(__doc__.strip(), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
