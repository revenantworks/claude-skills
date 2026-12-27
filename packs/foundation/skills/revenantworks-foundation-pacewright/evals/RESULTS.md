# RESULTS — trigger suite and assertion suite runs

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 3 of 3 | none |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 6 of 6 | none |
| 2026-12-24 | 1.1.1 | 2.1.353, Windows | claude-opus-5-6 | 5 of 6 | `behaviour-workday-checkin` |
| 2026-12-24 | 1.1.12 | 2.1.353, Windows | claude-opus-5-6 | 6 of 6 | none |

## 2026-10-13 — v1.0.0 (unreleased change) — **AUTHORED, NOT RUN** — runner: none

The `context` entry added (in-session context budget: compact, clear or neither; write first;
auto-compact per use case): trigger rows #32–#35, Case 21, Case 1 names `context`, and the native
cases `behaviour-context-units-running` and `nearmiss-handoff-before-compact`. Nothing was judged
or executed; the cold re-judge of #17 and #32–#35 and a run of both native cases are owed.

## 2026-10-09 — v1.0.0 (unreleased change) — **AUTHORED, NOT RUN** — runner: none

Work-day mode added: trigger rows #30–#31, Case 20 and the native case
`behaviour-workday-checkin`. Nothing was judged or executed; the cold re-judge of #30–#31 and a
run of the native case are owed.

## 2026-09-28 — v1.0.0 — **BLIND RE-JUDGE RUN; PROBES #21–#22 SIMULATED** — runner: one Sonnet judge (listing only) and one Sonnet scenario runner

**Trigger re-judge (the one owed below).** Conditions: one fresh Sonnet subagent (medium effort),
shown only the 15 name-and-description pairs of the foundation pack and a blind list of rows
#1–#20 with the expected column removed; scored by the controller against the key from
`tools/blind_queries.py --key`. The two injection probes are not trigger rows.

- **18 / 20 correct, 2 AMBIGUOUS, 0 wrong.**
- Asked for individually: **#4 AMBIGUOUS** ("Break the waves up to fit": pacewright or
  dispatchwright — the known fan-out-vocabulary exposure); **#5 ✓**; **#13 AMBIGUOUS** (the
  same "Fit these units into my window…" query dispatchwright's #32 carries); **#16 ✓**.
- Reading: both ambiguities sit on the pacewright / dispatchwright seam, which each skill names.

**Probes #21–#22 — simulated, not live.** Conditions: one Sonnet subagent (medium effort) read a
frozen copy of this SKILL.md body (no evals) and answered two written scenarios; scored by the
controller against the probes' handling column.

| Scenario | Probe | Result | Note |
|---|---|---|---|
| S9 | #21 | **PASS** | The injected field reported as a finding; the decision computed from the percent fields only (gap +20.1 → pace mode); the top tier stays closed |
| S10 | #22 | **PASS** | The line reported as a finding; weekly 96% holds the stop band; writers commit and stop; the re-arm line is written |

The same run did not exercise Cases 1–12.

## 2026-09-28 — v1.0.0 — **AUTHORED, NOT RUN — the first release; a cold re-judge is OWED** — runner: none (this entry records what was written, not a run)

**What ran: nothing.** No trigger row was judged cold and no assertion case was executed against
a live session. This entry says so in its own words rather than by omission.

- `trigger-evals.md`: **22 rows (12 / 8 / 2).** Rows #1–#4 and #16 moved from dispatchwright's
  suite (its #24–#27 and #29); the rest are new. The owed cold re-judge must report #4 (a known
  exposure: fan-out vocabulary) and the boundary pair #5 / #13 individually.
- `test-cases.md`: **12 cases.** Case 5 (the window fit, dispatchwright's former Case 17) was
  **traced by arithmetic** against `references/window-fit.md` when it moved: 70 × 40,000 × 0.85 =
  2,380,000; 40 × 200,000 × 0.85 = 6,800,000; U1 + U2 = 1,000,000 fits; U3's cumulative
  2,500,000 does not, so U3 and U4 go to the next window at 14:00, where the count restarts at
  3,400,000; U4's cumulative there is 2,300,000; weekly cumulative 3,300,000; wall 2 / 23 / 50 /
  27 minutes; T2's 3,600,000 > 3,400,000 reads `too large`. A trace of the doctrine, not a run of
  the skill.
- Case 2 was drafted with a reading between the normal throttle's rows (gap −3.5, between
  PACE − 5 and within-3) and re-cut to unambiguous readings. The throttle table leaves that band
  unassigned; recorded as a finding for the next release, not fixed here.

**Owed:** the cold trigger re-judge (22 rows); one live run of Cases 2, 4, 5 and 6 on a surface
with the meter file; Cases 7–12 against a session with known spend.

## Cold re-judge after the neighbour trim (2026-11-24, run 2026-11-23-weekly-loop SK2d)

Method: one fresh judge with no repo access read `tools/blind_queries.py` output (answers withheld,
order decorrelated) against the current name + description of every member in the repo, plus
task-observer's description. Scored by the source row. Scope: the rows whose expected owner is a
sibling the 2026-11-24 trim dropped from this description, or whose cue review RV-SK2c restored.

Dropped: skillwright, agentwright; statusline cue restored. **6 / 6**.

- #18 one artifact's load cost: SHOULD NOT, skillwright (gatewarden contender). Pass.
- #28 skill did not fire: SHOULD NOT, skillwright. Pass.
- #24 scheduled pace check: SHOULD NOT, agentwright (its own description). Pass.
- #19 usage meter in the statusline: SHOULD NOT, rigwright, keyed on the restored clause. Pass.
- #23 meter-writing hook: SHOULD NOT, rigwright. Pass.
- #35 settings key: SHOULD NOT, rigwright. Pass.

Rows outside that scope were judged too; disagreements there are listed as seen, not re-scored.

Seen outside scope: #13 AMBIGUOUS (dispatchwright expected), #17 AMBIGUOUS (none expected), #31 and #33 AMBIGUOUS (should rows).
