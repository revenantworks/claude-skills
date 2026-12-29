#!/usr/bin/env python3
"""Score fetch-probe results for block rate and source quality (standard library only).

A maker's tool: a user of the skill never needs it. A probe file is JSON:
{"probed": "YYYY-MM-DD", "rows": [{"id", "round", "set", "family", "url", "outcome", "tier"}, ...]}.
One row is one page fetch. `outcome` is OK or a code from OUTCOMES; `tier` is 1 to 5, as in
references/source-routes.md section 1. Nothing here fetches anything.

    python source_eval.py score probe-2026-11-09.json
    python source_eval.py compare probe-2026-11-09.json \\
        --before r1:primary-html,r1:naive-api --after validation:routed --gate

`compare --gate` exits 1 when the after side reads fewer pages or fewer tier 1-2 sources.
"""
import argparse
import json
import sys

OUTCOMES = {
    "OK",
    "HTTP_403", "HTTP_404", "HTTP_429", "HTTP_5XX",
    "ROBOTS_REFUSED", "SITE_BLOCKED", "BOT_CHALLENGE", "LOGIN_PAYWALL",
    "JS_EMPTY", "TOO_LARGE", "REDIRECT_CROSS_HOST", "TIMEOUT", "OTHER",
}
# A refusal: the site or the tool said no. Retrying or rerouting is barred.
REFUSALS = {"HTTP_403", "HTTP_429", "ROBOTS_REFUSED", "SITE_BLOCKED",
            "BOT_CHALLENGE", "LOGIN_PAYWALL"}


def load(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    rows = data.get("rows", [])
    if not rows:
        raise ValueError("no rows")
    for r in rows:
        if r.get("outcome") not in OUTCOMES:
            raise ValueError(f"row {r.get('id')}: unknown outcome {r.get('outcome')!r}")
        if r.get("tier") not in (1, 2, 3, 4, 5):
            raise ValueError(f"row {r.get('id')}: tier must be 1-5")
    return rows


def stats(rows):
    n = len(rows)
    read = [r for r in rows if r["outcome"] == "OK"]
    refused = [r for r in rows if r["outcome"] in REFUSALS]
    top = [r for r in read if r["tier"] <= 2]
    junk = [r for r in read if r["tier"] == 5]
    pct = lambda a, b: round(100.0 * a / b, 1) if b else 0.0
    return {
        "fetches": n,
        "not_read": n - len(read),
        "refused": len(refused),
        "block_rate": pct(n - len(read), n),
        "refusal_rate": pct(len(refused), n),
        "reads_tier_1_2": pct(len(top), len(read)),
        "reads_tier_5": pct(len(junk), len(read)),
    }


def select(rows, keys):
    want = set()
    for k in keys:
        rnd, _, st = k.partition(":")
        want.add((rnd, st))
    return [r for r in rows if (r["round"], r["set"]) in want]


def line(label, s):
    return (f"{label}: {s['fetches']} fetches, {s['not_read']} not read "
            f"({s['block_rate']}%; refusals {s['refusal_rate']}%), "
            f"tier 1-2 {s['reads_tier_1_2']}% of reads, tier 5 {s['reads_tier_5']}%")


def cmd_score(path):
    rows = load(path)
    groups = []
    for r in rows:
        k = f"{r['round']}:{r['set']}"
        if k not in groups:
            groups.append(k)
    for k in groups:
        print(line(k, stats(select(rows, [k]))))
    return 0


def cmd_compare(path, before, after, gate):
    rows = load(path)
    b = stats(select(rows, before.split(",")))
    a = stats(select(rows, after.split(",")))
    if not b["fetches"] or not a["fetches"]:
        print("compare: a side selected no rows", file=sys.stderr)
        return 2
    print(line("before", b))
    print(line("after ", a))
    if gate and (a["block_rate"] > b["block_rate"] or a["reads_tier_1_2"] < b["reads_tier_1_2"]):
        print("gate: FAIL (after blocks more or reads fewer tier 1-2 sources)")
        return 1
    if gate:
        print("gate: PASS")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Score a file of page fetches: how many were not read, and how good the sources were.",
        epilog="example: python source_eval.py score probe-2026-11-09.json",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="{score,compare}")
    p = sub.add_parser("score", help="one line per round:set")
    p.add_argument("file")
    p = sub.add_parser("compare", help="two sides of one file", epilog=(
        "example: python source_eval.py compare probe-2026-11-09.json "
        "--before r1:primary-html,r1:naive-api --after validation:routed --gate"))
    p.add_argument("file")
    p.add_argument("--before", required=True, help="round:set, comma-separated")
    p.add_argument("--after", required=True, help="round:set, comma-separated")
    p.add_argument("--gate", action="store_true", help="exit 1 when the after side is worse")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "score":
            return cmd_score(a.file)
        return cmd_compare(a.file, a.before, a.after, a.gate)
    except (OSError, ValueError, KeyError, AttributeError, TypeError) as e:
        print(f"source_eval: cannot use {a.file}: {type(e).__name__}: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
