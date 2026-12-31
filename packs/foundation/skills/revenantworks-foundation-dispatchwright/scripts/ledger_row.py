#!/usr/bin/env python3
"""Write a unit's row or a log line in a run ledger (references/ledger-schema.md), none typed by hand.

    python scripts/ledger_row.py add   --ledger FILE --unit U2 --task "..." --class structured \\
        --model MODEL --effort medium --surface "subagent (background)" [--<column> VALUE ...]
    python scripts/ledger_row.py close --ledger FILE --unit U2 --status done --harness-tokens 52000 \\
        [--<column> VALUE ...]
    python scripts/ledger_row.py log   --ledger FILE [--ended-min-ago N] WORDS ...
    python scripts/ledger_row.py stamp [WORDS ...]

`add` puts a row after the last one of the unit table (status `dispatched`, or `planned` when
given). `close` rewrites the cells it is given in the row that is there: any later status, from
`dispatched` for a planned row to `verified`. `stamp` prints a heading with the time, for a
handover block.

`log` puts one line, `- <time> <words>`, at the end of the section `## Log`, and adds that section
at the end of a file that has none. A return whose notice says it ended N minutes ago takes
`--ended-min-ago N` (1 to 1440): the time is the clock minus N, and the line says so. Options come
before the words. Words that begin with a time or a date in figures are refused; a time further on
in the words is not looked at.

The columns and their order come from the header in the file. A column is named as an option with
`-` for `_` and `/`: `--files-allowed`, `--worktree-branch`; `--unit` is the id column. A column the
header lacks, an unknown class or status, an id that is taken, and an empty cell that a launch or a
close needs are refused, and the file is left as it was. Every time comes from the clock: a time
column cannot be given. A pipe in a value is written as `&#124;`, which a Markdown page shows as a
pipe and no reader takes for a cell border; a line break becomes a space. Two calls at the same
time take turns, so no row is lost.

Markdown ledgers only. Stdlib only. Exit code: 0, or 2 when nothing was written.

Example:

    python scripts/ledger_row.py log --ledger .dispatch/runs/2026-01-12-docs-sweep/ledger.md U2 landed
"""
from __future__ import annotations

import contextlib
import datetime as dt
import os
import re
import sys
import time
from pathlib import Path

LOCK_WAIT = 30  # seconds to wait for another call that writes the same ledger
CLASSES = ("mechanical", "structured", "judgment")
CLOSED = ("done", "verified", "landed locally", "pushed", "unverified", "failed")
STATUSES = ("planned", "dispatched", "committed", "checking", "stalled", "resumed") + CLOSED
# What a launch needs, where the table has the column. Everything else may stay empty at `add`.
NEEDED = ("unit_id", "task", "class", "model", "effort", "surface", "repo", "files_allowed", "blocked_by",
          "call_cap", "expected_artifacts", "estimated_tokens", "status")
NUMBERS = ("estimated_tokens", "actual", "harness_tokens")
NO_NUMBER = {"harness_tokens": "n/a", "estimated_tokens": "unestimated"}  # the one word each may hold instead
STAMPED = {"dispatched": ("dispatch_ts",), "committed": ("commit_ts",), "pushed": ("push_ts",)}
UNIT = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
LOG = re.compile(r" {0,3}##\s+log\s*#*\s*", re.I)
SECTION = re.compile(r" {0,3}#{1,2}\s")
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})([^`]*)")
# A time or a date at the start of a log line's words, a placeholder such as `17:2xZ` with them.
# `2026-01-02-sweep` is a name, `1.1.19` a version, `1:100` a scale and `2h30` a duration: they pass.
# What has the shape of a time or a date is refused, whatever it means: `10h15` of work, `1:10`, `4.8.2037`.
TYPED_TIME = re.compile(
    r"[\W_]*(?:(?:at|about|around|since|from|until|till|by|before|after)\b[\W_]*)*"
    r"(?:\d{4}-\d\d-\d\d(?:T\d|(?![\w-]))|\d{4}/\d\d?/\d\d?\b|\d\d?([/.])\d\d?\1\d{4}\b|\d{8}T\d{4}"
    r"|(?:\d\d?[-/.]\d\d?[ ,]+)?(?:\d[\dx]?|xx):(?:\d[\dx]|xx)(?!\d)|[012]\dh\d\d\b"
    r"|(?:\d{3,4}|\d\d?\.\d\d)(?:Z| ?(?:UTC|GMT))\b|\d\d? ?[ap]\.?m\b)", re.I)


class Refused(Exception):
    """The call is wrong or the file cannot take it; nothing was written."""


def clock() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def now(minutes_ago: int = 0) -> str:
    return (clock() - dt.timedelta(minutes=minutes_ago)).strftime("%Y-%m-%d %H:%MZ")


def column(cell: str) -> str:
    """A header cell or an option as one column name; an `id` column is the unit's id."""
    m = re.match(r"[a-z0-9_/ -]+", re.sub(r"[`*]", "", cell).strip().lower())
    name = re.sub(r"[/ -]+", "_", m.group(0).strip()) if m else ""
    return "unit_id" if name in ("id", "unit") else name


def one_line(value: str) -> str:
    return " ".join("".join(c if c.isprintable() else " " for c in value).split())


def cell(value: str) -> str:
    return one_line(value.replace("\\|", "|")).replace("|", "&#124;")


def split_row(line: str) -> list[str]:
    body = line.strip()[1:]
    body = body[:-1] if body.endswith("|") else body
    return [c.strip() for c in re.split(r"(?<!\\)\|", body)]


def unit_key(value: str) -> str:
    return re.sub(r"[`*_\s]", "", value).lower()


class Table:
    """One pipe table of the ledger that holds unit rows."""

    def __init__(self, lines: list[str], start: int, end: int):
        self.columns = [column(c) for c in split_row(lines[start])]
        self.rows = range(start + 2, end)
        self.end = end

    def unit(self, line: str) -> str:
        cells, at = split_row(line), self.columns.index("unit_id")
        return unit_key(cells[at]) if at < len(cells) else ""


def unit_tables(lines: list[str]) -> list[Table]:
    out, start = [], None
    for n, line in enumerate([*lines, ""]):
        if line.strip().startswith("|"):
            start = n if start is None else start
        elif start is not None:
            t = Table(lines, start, n)
            if n - start >= 2 and {"unit_id", "model", "effort", "surface"} <= set(t.columns):
                out.append(t)
            start = None
    if not out:
        raise Refused("the ledger has no table whose header names unit_id, model, effort and surface")
    return out


def read_options(argv: list[str]) -> dict[str, str]:
    """`--name value` and `--name=value` pairs by column name."""
    given, rest = {}, list(argv)
    while rest:
        word = rest.pop(0)
        if not word.startswith("--") or len(word) < 3:
            raise Refused(f"{word!r} is not an option; quote a value that has spaces")
        name, eq, value = word[2:].partition("=")
        if not eq:
            if not rest:
                raise Refused(f"--{name} has no value")
            value = rest.pop(0)
        if column(name) in given:
            raise Refused(f"--{name} is given twice")
        given[column(name)] = value
    return given


def check(given: dict[str, str], columns: list[str]) -> None:
    for name, value in given.items():
        if name.endswith("_ts"):
            raise Refused(f"{name} comes from the clock and cannot be given")
        if name not in columns:
            raise Refused(f"the ledger has no column {name}; it has {', '.join(columns)}")
        if name in NUMBERS and value and not value[0].isdigit() and value != NO_NUMBER.get(name):
            other = f" or be {NO_NUMBER[name]}" if name in NO_NUMBER else ""
            raise Refused(f"{name} must start with a number{other}, not {value!r}")
    for name, allowed in (("class", CLASSES), ("status", STATUSES)):
        if name in given and given[name] not in allowed:
            raise Refused(f"{name} {given[name]!r} is not one of: {', '.join(allowed)}")


def stamp_times(row: dict[str, str]) -> None:
    for name in STAMPED.get(row["status"], ()):
        if name in row:
            row[name] = now()
    if row["status"] in CLOSED and row.get("done_ts") in ("", "-", "\u2014", "\u2013"):
        row["done_ts"] = now()


def render(row: dict[str, str], columns: list[str]) -> str:
    line = "| " + " | ".join(row[c] for c in columns) + " |"
    found = len(line.strip("|").split("|"))
    if found != len(columns):
        raise Refused(f"the row would have {found} cells, the header has {len(columns)}")
    return line


def add(lines: list[str], given: dict[str, str]) -> str:
    tables = unit_tables(lines)
    table = tables[0]  # new rows go into the first unit table
    given.setdefault("status", "dispatched")
    check(given, table.columns)
    missing = [c for c in NEEDED if c in table.columns and not given.get(c)]
    if missing:
        raise Refused(f"no value for {', '.join(missing)}")
    if given["status"] not in ("planned", "dispatched"):
        raise Refused(f"a new row has the status planned or dispatched, not {given['status']}; "
                      "`close` writes a later one")
    unit = given["unit_id"]
    if not UNIT.fullmatch(unit):
        raise Refused(f"{unit!r} is no unit id: letters, digits, `.`, `_` and `-` only")
    if any(t.unit(lines[n]) == unit_key(unit) for t in tables for n in t.rows):
        raise Refused(f"{unit.upper()} has a row already; `close --status dispatched` starts a planned one, and a "
                      f"second run takes a suffix ({unit}-R2)")
    row = {c: given.get(c, "") for c in table.columns}
    stamp_times(row)
    lines.insert(table.end, render(row, table.columns))
    empty = [c for c in table.columns if not row[c]]
    return f"added {unit} at line {table.end + 1}" + (f"; still empty: {', '.join(empty)}" if empty else "")


def close(lines: list[str], given: dict[str, str]) -> str:
    unit = given.pop("unit_id", "")
    if not unit or not given.get("status"):
        raise Refused("close needs --unit and --status")
    found = [(t, n) for t in unit_tables(lines) for n in t.rows if t.unit(lines[n]) == unit_key(unit)]
    if len(found) != 1:
        raise Refused(f"{unit} has {len(found) or 'no'} row{'s' if found else ''} in the ledger")
    table, at = found[0]
    check(given, table.columns)
    cells = split_row(lines[at])
    if len(cells) != len(table.columns):
        raise Refused(f"the {unit} row has {len(cells)} cells, the header has {len(table.columns)}; repair it first")
    row = {**dict(zip(table.columns, map(cell, cells))), **given}
    tokens = row.get("harness_tokens", "0")
    if given["status"] in CLOSED and not tokens[:1].isdigit() and tokens != NO_NUMBER["harness_tokens"]:
        raise Refused(f"a row closed as {given['status']} needs harness_tokens, the number the harness gave, "
                      "or n/a when it gave none")
    stamp_times(row)
    lines[at] = render(row, table.columns)
    return f"{unit} is {given['status']} at line {at + 1}"


def log_section(lines: list[str]) -> tuple[int, int] | None:
    """The first and the last line of the last `## Log` section; its end is its last line with text."""
    found, fence = None, ""
    for n, line in enumerate(lines):
        mark = FENCE.fullmatch(line)
        if mark and not fence:
            fence = mark[1]
        elif mark and mark[1].startswith(fence) and not mark[2].strip():
            fence = ""
        elif not fence and SECTION.match(line):
            if LOG.fullmatch(line):
                found = [n, n, True]
            elif found:
                found[2] = False
        if found and found[2] and line.strip():
            found[1] = n
    return (found[0], found[1]) if found else None


def log(lines: list[str], given: dict[str, str]) -> str:
    unit_tables(lines)  # refuses a file that is no ledger
    ago = given["ended_min_ago"]
    new = f"- {now(int(ago))} (the clock minus {ago} min) " if ago else f"- {now()} "
    new = [new + given["words"]]
    section = log_section(lines)
    if section is None:
        last = max(n for n, line in enumerate(lines) if line.strip())
        new = ["", "## Log", "", *new]
    else:
        first, last = section
        if last == first or lines[last].strip().startswith("|"):
            new.insert(0, "")
    lines[last + 1:last + 1] = new
    return f"logged at line {last + 1 + len(new)}"


def log_options(argv: list[str]) -> tuple[str, dict[str, str]]:
    """The ledger, and the words with the minutes; every option stands before the words."""
    at = 0
    while at < len(argv) and argv[at].startswith("--"):
        at += 1 if "=" in argv[at] else 2
    given = read_options(argv[:at])
    path, ago = given.pop("ledger", ""), given.pop("ended_min_ago", None)
    if given:
        raise Refused(f"log has no option --{next(iter(given)).replace('_', '-')}")
    if any(re.match(r"--(ledger|ended-min-ago)\b", word) for word in argv[at:]):
        raise Refused("the options of log come before the words")
    if ago is not None and not (re.fullmatch(r"[0-9]{1,4}", ago) and 1 <= int(ago) <= 1440):
        raise Refused(f"--ended-min-ago takes whole minutes from 1 to 1440, not {ago!r}")
    words = one_line(" ".join(argv[at:]))
    if not words:
        raise Refused("log needs words")
    if TYPED_TIME.match(words):
        raise Refused("the time comes from the clock; leave it out of the start of the words")
    return path, {"words": words, "ended_min_ago": str(int(ago)) if ago else ""}


@contextlib.contextmanager
def locked(path: Path):
    """The ledger, open for one call at a time. The lock is on the file itself, so it leaves no
    second file in the run folder, and the system frees it when a holder dies."""
    with path.open("r+b") as fh:
        if os.name == "nt":
            import msvcrt

            def hold(on: bool) -> None:
                fh.seek(1 << 30)  # past the text: a locked byte cannot be read by others
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK if on else msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            def hold(on: bool) -> None:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB if on else fcntl.LOCK_UN)
        end = time.monotonic() + LOCK_WAIT
        while True:
            try:
                hold(True)
                break
            except OSError:
                if time.monotonic() >= end:
                    raise Refused(f"another call held the ledger for {LOCK_WAIT} s") from None
                time.sleep(0.05)
        try:
            yield fh
        finally:
            fh.flush()
            hold(False)


def row_options(argv: list[str]) -> tuple[str, dict[str, str]]:
    given = read_options(argv)
    path = given.pop("ledger", "")
    return path, {k: cell(v) for k, v in given.items()}


def write(change, ledger: str, given: dict[str, str]) -> str:
    path = Path(ledger)
    if path.suffix.lower() != ".md":
        raise Refused("name the run's Markdown ledger with --ledger")
    with locked(path) as fh:
        fh.seek(0)
        text = fh.read().decode("utf-8")
        parts = re.split(r"(\r?\n)", text)   # one ledger may hold both line ends: each line keeps its own
        lines, ends = parts[::2], [*parts[1::2], ""]
        before = list(lines)
        said = change(lines, given)
        more = len(lines) - len(before)
        if more:
            at = next((n for n, old in enumerate(before) if lines[n] != old), len(before))
            # A new line ends as the line above it does; that one may be the last line, with no end.
            ends[at - 1:at] = [ends[at - 1] or ends[at - 2]] * more + [ends[at - 1]]
        new = "".join(line + end for line, end in zip(lines, ends)).encode("utf-8")
        fh.seek(0)
        fh.write(new)
        fh.truncate()
    return said


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    changes = {"add": (add, row_options), "close": (close, row_options), "log": (log, log_options)}
    try:
        if argv[:1] == ["stamp"]:
            print(f"## {' '.join(argv[1:]) or 'Handover'}, {now()}")
        elif argv[:1] in (["-h"], ["--help"]):
            print(__doc__)
        elif argv and argv[0] in changes:
            change, options = changes[argv[0]]
            print("ledger_row: " + write(change, *options(argv[1:])))
        else:
            raise Refused("say add, close, log or stamp; --help shows the options")
    except (Refused, OSError, UnicodeDecodeError) as e:
        print(f"ledger_row: {e}; nothing was written", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
