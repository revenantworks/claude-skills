# Eval results — revenantworks-foundation-grillwright

No hand-run result is on record: every trigger row and case was authored, not run (2026-10-08).

Carried context: promptwright's Case 43 ran 9/9 traced on 2026-09-09 and filed one gap — the
`⚑` mark had nothing to point at when the request implied nothing. grillwright closes it: `⚑`
is omitted in that case and `➡` always carries the recommendation (C3).

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 1 of 3 | `behaviour-reads-first`, `nearmiss-agent-blast-radius` |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 3 of 3 | none |
| 2026-12-24 | 1.0.2 | 2.1.353, Windows | claude-opus-5-6 | 3 of 3 | none |
| 2026-12-24 | 1.0.10 | 2.1.353, Windows | claude-opus-5-6 | 4 of 4 | none |

## Cold re-judge after the neighbour trim (2026-11-24, run 2026-11-23-weekly-loop SK2d)

Method: one fresh judge with no repo access read `tools/blind_queries.py` output (answers withheld,
order decorrelated) against the current name + description of every member in the repo, plus
task-observer's description. Scored by the source row. Scope: the rows whose expected owner is a
sibling the 2026-11-24 trim dropped from this description, or whose cue review RV-SK2c restored.

Dropped: agentwright, slicesmith; gatewarden cue restored. **3 / 3**.

- #13 grill a running agent's delete rights: SHOULD NOT, gatewarden, keyed on the restored clause. Pass.
- #15 settled record to slices: SHOULD NOT, slicesmith (its own description). Pass.
- #20 agent system design: SHOULD NOT, agentwright (its own description). Pass.

Rows outside that scope were judged too; disagreements there are listed as seen, not re-scored.

Seen outside scope: none; #19 routed to none (expected code review, no listed owner).
