# Game audit: the whole-game UI pass

Load on `uismith audit` when the target is a whole game or app (every screen, every overlay), not
one page. Its output is a findings batch in `rw-intake/1` that a run tracker or a fix plan reads
without retyping. Detail for each step lives where the rule lives: `direction.md` (budget,
inventory, one home per job, danger, word slots), `interaction-checks.md` (input paths,
tap-through, the fit matrix, positive controls, reliable reads), `surfaces.md` (alerts).

## Contents

1. The seven steps
2. Inventory table (L2)
3. Action budget table (L1)
4. Alert ranking (L9)
5. Playtest measures (L14)
6. Slice the fixes to the check (L16)
7. Output: rw-intake/1
8. Candidate observations

## 1. The seven steps

1. **Inventory** every surface, and every command that has none (section 2).
2. **Budget** the commonest actions (section 3).
3. **Fit matrix** over size × UI-scale × theme in the worst real state (`interaction-checks.md` §3).
4. **Tap through** every overlay by every input path (`interaction-checks.md` §1-2).
5. **Rank the alerts** (section 4).
6. **Positive controls**: every check in steps 3-5 states what it matched (`interaction-checks.md`
   §5); a check that matched nothing is NOT-RUN.
7. **Playtest**: measure a real session (section 5), when a recording or log exists; otherwise the
   step is NOT-RUN with what would run it.

Each step writes its table; findings from every step join one catalog (`direction.md` §5 rows) and
then the intake batch (section 7). A step that could not run is a NOT-RUN line, never skipped.

## 2. Inventory table (L2)

Inventory before consolidating: no surface is merged, moved or removed until the table exists.

| Surface | Opened by | Contents | Taps from idle | Overlaps with | Platforms |
|---|---|---|---|---|---|
| e.g. Unit pop-up | tap a unit | stats, orders | 1 | Unit panel (stats) | phone, desktop |

**Then check it from the engine's side.** List every command, input action and public setter the
game takes, and name the control that starts each. When no screen sends a command, follow the
callers of the function it runs before you call it missing: another control may start it under
another name. One without a control is a finding, unless the design gives a reason for it: an audit
of what is on screen cannot find what is missing. A control whose words do not say what it does is
a finding too, because it reads as a missing action (observation 0985).

Then a problem list, each with its exact change ("merge the Unit pop-up's stats into the Unit
panel; the pop-up keeps orders only"), and the surface count before and after. Two surfaces that
do one job are a finding: one home per job (L3).

## 3. Action budget table (L1)

List the ten commonest actions (from the playtest, a log, or the design doc), and for each the taps
or presses from idle per input method, against a ceiling the brief states.

| Action | Touch | Mouse | Keys | Gamepad | Ceiling | Before → after |
|---|---|---|---|---|---|---|
| end turn | 1 | 1 | 1 | 1 | 1 | 2 → 1 |

An action over its ceiling is a P2; the commonest three over ceiling is a P1. "After" counts are a
live check (driven by the tap-through, never counted from a mockup).

## 4. Alert ranking (L9)

Collect every toast, banner, badge and log line the game raises in a session. Rank each: does it
need the player now, can the player act on it, is it still true when read? Routine lines go to a
log the player opens; only actionable, current alerts interrupt. State a lines-per-minute budget
(for example at most 4 interrupting lines per minute in normal play) and measure against it. An alert that is
routine, stale or not actionable is a P2; one that buries an actionable alert is a P1.

## 5. Playtest measures (L14)

A playtest is measured, not summarised.

- **Friction log**: each moment the player hesitated, mis-tapped, backed out or asked, with the
  time and the surface.
- **Actions per minute** and **idle gaps** over 10 s, with what was on screen.
- **Lines per minute** raised (section 4's budget).
- **Offered vs used**: features the UI offers against those the player touched.
- Every note carries an id (`PT-07`) so a finding and its fix cite it.

## 6. Slice the fixes to the check (L16)

Each fix slice is sized to the check that proves it: one overlay's tap-through row, one budget row,
one fit cell. A slice that cannot name its proving check is too big or too vague. slicesmith builds
the slices test-first; uismith names the check each slice must turn green.

## 7. Output: rw-intake/1

The audit ends with one batch a tracker or planner reads as data:

```json
{
  "schema": "rw-intake/1",
  "batch": "B6",
  "from": {"session": "<session id>", "unit": "<unit id or ->", "sent": "2026-01-01T12:00Z"},
  "to": {"repo": "<repo>", "run": "<run id>"},
  "report": "<path to the audit document>",
  "items": [
    {"ref": "UI-03", "title": "Attack prompt closes on the same tap that opened it",
     "severity": "P1", "area": "input", "evidence": "touch tap-through, 375 x light, 3/3",
     "suggested_fix": "close the scrim only on a pointerdown that started on it"}
  ]
}
```

`severity` is `P0`, `P1`, `P2` or `note`; P3 taste rows go in the document, not the batch. The
receiver (dispatchwright's tracker intake, `references/tracker.md` there) validates, triages and
replies; uismith never writes the receiver's ledger.

## 8. Candidate observations

Every UI unit's report ends with a **Candidate observations** block: a lesson the audit taught
that no rule covers yet, one line each, tagged `rule`, `check`, `metric` or `eval`. The session's
task observer writes them as `skill: uismith` observations; the weekly fold turns them into rules
(`lessons.md`). uismith never writes the observation log itself.
