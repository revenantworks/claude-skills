"""Keep a run's tracker page in step with its ledger (references/tracker.md).

    python tracker_sync.py render --ledger LEDGER.md --tracker tracker.json --out page.html
        [--template assets/tracker.html] [--tokens repo-theme.css] [--now 2026-11-29T10:00Z] [--force]
    python tracker_sync.py check --ledger LEDGER.md --tracker tracker.json

render fills the derived fields (waves, unit statuses, now, next, recovery, meters, stamp) from
the ledger, never from the tracker's own copy, and inlines the result into the template. check
exits 1 and names each drifted pair: an item whose unit is verified or done while the item is
open, a unit row naming an item the tracker lacks, an open item whose unit is not in the ledger,
an item done or dropped while its unit is still open, an intake batch whose counts do not add
up, and any state outside the eleven. render refuses while check is red unless --force. Both
print WARN lines (a row whose cell count differs from its header, an escaped pipe, a unit id in
two tables, a tokens file with no dark variant) that never fail the run. Stdlib only; reads
files, writes only --out.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

SCHEMA = "rw-tracker/1"
STATES = ("todo", "designing", "ruled", "building", "review", "landing", "needs-you",
          "blocked", "recovery", "done", "dropped")
CLOSED_ITEM = ("done", "dropped")
# Longest first, so "landed locally" wins over "landed".
LEDGER_STATUSES = ("landed locally", "unverified", "dispatched", "committed", "checking",
                   "verified", "resumed", "stalled", "planned", "pushed", "failed", "done")
LEDGER_TO_STATE = {"planned": "todo", "dispatched": "building", "committed": "review",
                   "checking": "review", "landed locally": "landing", "pushed": "landing",
                   "verified": "done", "done": "done", "stalled": "recovery",
                   "failed": "recovery", "resumed": "recovery", "unverified": "blocked"}
OPEN_UNIT = ("dispatched", "committed", "checking")
CLOSED_UNIT = ("verified", "done")
ITEM_ID = r"\b[A-Z]{1,4}\d{1,4}\b"
HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(os.path.dirname(HERE), "assets", "tracker.html")
DATA_RE = re.compile(r'(<script type="application/json" id="tracker">)(.*?)(</script>)', re.S)
TOKENS_SLOT = "/* tokens slot */"


def _cells(line):
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def _count(v):
    if isinstance(v, (list, tuple)):
        return len(v)
    try:
        return int(v or 0)
    except (TypeError, ValueError):
        return None


def _clean(text):
    return re.sub(r"[*`]", "", text).strip()


def norm_status(text):
    t = _clean(text).lower()
    for s in LEDGER_STATUSES:
        if t.startswith(s):
            return s
    return t.split(" ")[0] if t else ""


def parse_ledger(text, item_pattern=ITEM_ID):
    """Return {units: {id: {...}}, order: [...], recovery, meters} from a ledger's Markdown."""
    units, order, wave, warnings = {}, [], None, []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        h = re.match(r"#+\s+(.*)", line)
        if h:
            w = re.search(r"\bwave\s+(\w+)", h.group(1), re.I)
            wave = w.group(1) if w else wave
        if line.lstrip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            head = [_clean(c).lower() for c in _cells(line)]
            idcol = next((k for k, c in enumerate(head) if c in ("unit_id", "unit")), None)
            stcol = head.index("status") if "status" in head else None
            i += 2
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                if "\\|" in lines[i]:
                    warnings.append("line %d: an escaped pipe (\\|) in a cell; it is read as text" % (i + 1))
                row = _cells(lines[i])
                if idcol is not None and stcol is not None and len(row) != len(head):
                    warnings.append("line %d: %d cells under a %d-column header; row skipped"
                                    % (i + 1, len(row), len(head)))
                elif idcol is not None and stcol is not None:
                    uid = _clean(row[idcol])
                    get = lambda name: row[head.index(name)] if name in head else ""
                    if uid in units:
                        warnings.append("unit %s appears in more than one table; the last row wins" % uid)
                    elif uid:
                        order.append(uid)
                    blk = [b for b in re.split(r"[,\s]+", _clean(get("blocked_by"))) if b and b not in ("-", "—", "none")]
                    units[uid] = {"id": uid, "status": norm_status(row[stcol]), "raw_status": _clean(row[stcol]),
                                  "items": re.findall(item_pattern, get("items")), "blocked_by": blk,
                                  "model": _clean(get("model")), "effort": _clean(get("effort")),
                                  "wave": _clean(get("wave")) or wave}
                i += 1
            continue
        i += 1
    recovery = None
    for m in re.finditer(r"Recovery state entered ([^:]+?):\s*([^;]+);\s*fixer\s+([^;]+);([^\n]*)", text):
        exited = re.search(r"\bExit\b", m.group(4))
        recovery = None if exited else {"since": m.group(1).strip(), "what": m.group(2).strip(),
                                        "fixer": m.group(3).strip(), "rule": "nothing lands until green"}
    meters = None
    for m in re.finditer(r"Meters at [^(]*\(([^)]+)\):\s*weekly (?:all-models )?(\d+)%,\s*(?:weekly Fable|top model) (\d+)%"
                         r"(?:,\s*resets ([\d-]+))?", text):
        meters = {"at": m.group(1), "weekly_all": int(m.group(2)), "weekly_top": int(m.group(3)),
                  "resets": m.group(4)}
    return {"units": units, "order": order, "recovery": recovery, "meters": meters, "warnings": warnings}


def derive(ledger):
    units, order = ledger["units"], ledger["order"]
    now = [u for u in order if units[u]["status"] in OPEN_UNIT]
    nxt = [u for u in order if units[u]["status"] == "planned"
           and all(units.get(b, {}).get("status") in CLOSED_UNIT for b in units[u]["blocked_by"])]
    waves, seen = [], {}
    for u in order:
        w = units[u]["wave"] or "1"
        if w not in seen:
            seen[w] = {"wave": w, "units": []}
            waves.append(seen[w])
        seen[w]["units"].append({"id": u, "status": units[u]["raw_status"],
                                 "state": LEDGER_TO_STATE.get(units[u]["status"], "blocked")})
    return {"now": now, "next": nxt, "waves": waves, "recovery": ledger["recovery"],
            "meters": ledger["meters"]}


def check(ledger, tracker):
    """Return a list of drift lines; empty means in step."""
    out, units = [], ledger["units"]
    items = tracker.get("items", [])
    ids = {it.get("id") for it in items}
    if tracker.get("schema") != SCHEMA:
        out.append("schema: expected %s, got %r" % (SCHEMA, tracker.get("schema")))
    for it in items:
        iid, st, unit = it.get("id"), it.get("state"), it.get("unit")
        if st not in STATES:
            out.append("item %s: bad state %r" % (iid, st))
            continue
        if unit and unit in units:
            ust = units[unit]["status"]
            if ust in CLOSED_UNIT and st not in CLOSED_ITEM:
                out.append("item %s is %s but unit %s is %s" % (iid, st, unit, ust))
            elif ust in OPEN_UNIT and st in CLOSED_ITEM:
                out.append("item %s is %s but unit %s is still %s" % (iid, st, unit, ust))
        elif unit and st != "todo":
            out.append("item %s is %s but unit %s is not in the ledger" % (iid, st, unit))
        elif not unit and st in ("building", "review", "landing"):
            out.append("item %s is %s but names no unit" % (iid, st))
    for u in ledger["order"]:
        for iid in units[u]["items"]:
            if iid not in ids:
                out.append("unit %s names item %s, which the tracker lacks" % (u, iid))
    for b in tracker.get("intake", []):
        batch, keys = b.get("batch"), ("items", "accepted", "deferred", "rejected")
        counts = {k: _count(b.get(k, 0)) for k in keys}
        bad = [k for k in keys if counts[k] is None]
        if bad:
            out.extend("intake %s: %s is not a count" % (batch, k) for k in bad)
            continue
        n, acc, dfr, rej = (counts[k] for k in keys)
        held = sum(1 for it in items if (it.get("source") or {}).get("batch") == batch)
        if acc + dfr + rej != n:
            out.append("intake %s: %d items but %d accepted + %d deferred + %d rejected" % (batch, n, acc, dfr, rej))
        if acc + dfr != held:
            out.append("intake %s: %d accepted or deferred but %d tracker items carry the batch" % (batch, acc + dfr, held))
    return out


def safe_tokens(css):
    if re.search(r"</\s*style", css, re.I) or "<" in css:
        raise ValueError("tokens file holds markup; it must be CSS custom properties only")
    return css


def tokens_warnings(css):
    """A repo palette needs its own dark variants, or the neutral dark outranks it."""
    out = []
    if not re.search(r"prefers-color-scheme\s*:\s*dark", css):
        out.append("tokens: no prefers-color-scheme dark block; Auto on a dark device shows the neutral dark")
    if 'data-ck-mode="dark"' not in css:
        out.append('tokens: no [data-ck-mode="dark"] rule; the Dark switch shows the neutral dark')
    return out


def render(ledger, tracker, template, tokens=None, now=None, source=None):
    data = dict(tracker)
    data.update(derive(ledger))
    run = dict(data.get("run") or {})
    run["updated"] = now or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    run.setdefault("stale_after_h", 3)
    data["run"] = run
    data["theme"] = {"repo": bool(tokens)}
    data["stamp"] = {"built_by": "tracker_sync.py render", "from": source or "ledger"}
    blob = json.dumps(data, ensure_ascii=False, indent=1).replace("<", "\\u003c")
    if not DATA_RE.search(template):
        raise ValueError("template has no tracker data block")
    html = DATA_RE.sub(lambda m: m.group(1) + blob + m.group(3), template, count=1)
    if tokens:
        if TOKENS_SLOT not in html:
            raise ValueError("template has no tokens slot")
        html = html.replace(TOKENS_SLOT, safe_tokens(tokens), 1)
    return html


def _read(p):
    with open(p, encoding="utf8") as f:
        return f.read()


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="example:\n  python tracker_sync.py check --ledger LEDGER.md --tracker LEDGER.tracker.json\n"
               "  python tracker_sync.py render --ledger LEDGER.md --tracker LEDGER.tracker.json --out page.html\n"
               "exit codes: 0 in step, 1 check found drift, 2 refused or a file could not be read")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("render", "check"):
        s = sub.add_parser(name)
        s.add_argument("--ledger", required=True)
        s.add_argument("--tracker", required=True)
        if name == "render":
            s.add_argument("--out", required=True)
            s.add_argument("--template", default=TEMPLATE)
            s.add_argument("--tokens")
            s.add_argument("--now")
            s.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    try:
        return run(a)
    except json.JSONDecodeError as e:
        print("tracker_sync: %s is not valid JSON: %s" % (a.tracker, e), file=sys.stderr)
    except re.error as e:
        print("tracker_sync: run.item_pattern in %s is not a valid pattern: %s" % (a.tracker, e), file=sys.stderr)
    except (OSError, UnicodeDecodeError, ValueError) as e:
        print("tracker_sync: %s" % e, file=sys.stderr)
    return 2


def run(a):
    tracker = json.loads(_read(a.tracker))
    if not isinstance(tracker, dict):
        raise ValueError("%s does not hold one JSON object" % a.tracker)
    ledger = parse_ledger(_read(a.ledger), tracker.get("run", {}).get("item_pattern", ITEM_ID))
    for w in ledger["warnings"]:
        print("WARN " + w)
    drift = check(ledger, tracker)
    if a.cmd == "check":
        for line in drift:
            print("DRIFT " + line)
        print("tracker: %d items, %d units, %d drift" % (len(tracker.get("items", [])), len(ledger["order"]), len(drift)))
        return 1 if drift else 0
    if drift and not a.force:
        for line in drift:
            print("DRIFT " + line)
        print("REFUSED check is red (%d drift); fix the pairs it names, or pass --force" % len(drift))
        return 2
    tokens = _read(a.tokens) if a.tokens else None
    for w in tokens_warnings(tokens) if tokens else []:
        print("WARN " + w)
    try:
        html = render(ledger, tracker, _read(a.template), tokens, a.now, os.path.basename(a.ledger))
    except ValueError as e:
        print("REFUSED " + str(e))
        return 2
    with open(a.out, "w", encoding="utf8", newline="\n") as f:
        f.write(html)
    print("rendered %s (%d drift%s)" % (a.out, len(drift), ", forced" if drift else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
