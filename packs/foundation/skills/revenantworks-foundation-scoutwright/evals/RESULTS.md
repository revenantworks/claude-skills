# Eval results — revenantworks-foundation-scoutwright

Runs of `trigger-evals.md` and `test-cases.md`, newest last. Started 2026-11-24.

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 8 of 8 | none |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 8 of 15 | `trigger-fit-new-model`, `bench-verdict-rows` (later), `adopt-names-file` (its files were missing), `changelog-new-versions` (its files were missing), `docs-page-diff` (its files were missing), `fit-card-no-tier-edit` (its files were missing), `stale-model-table` (its files were missing) |
| 2026-12-24 | 1.0.3 | 2.1.353, Windows | claude-opus-5-6 | 15 of 15 | none |
| 2026-12-24 | 1.0.8 | 2.1.353, Windows | claude-opus-5-6 | 15 of 15 | none |

## Cold re-judge after the neighbour trim (2026-11-24, run 2026-11-23-weekly-loop SK2d)

Method: one fresh judge with no repo access read `tools/blind_queries.py` output (answers withheld,
order decorrelated) against the current name + description of every member in the repo, plus
task-observer's description. Scored by the source row. Scope: the rows whose expected owner is a
sibling the 2026-11-24 trim dropped from this description, or whose cue review RV-SK2c restored.

Dropped: rigwright, promptwright; bench words restored. **6 / 6**.

- #15 CLAUDE.md: SHOULD NOT, rigwright. Pass.
- #17 tier pick: SHOULD NOT, promptwright. Pass.
- #29 which model for a prompt: SHOULD NOT, promptwright. Pass.
- #22 gate my pushes: SHOULD NOT, gatewarden (rigwright contender, as the row allows). Pass.
- #32 bench, popular repos: SHOULD. Pass.
- #33 little-known plugins: SHOULD, keyed on "little-known". Pass.

Rows outside that scope were judged too; disagreements there are listed as seen, not re-scored.

Seen outside scope: #27 AMBIGUOUS (scoutwright / promptwright).
