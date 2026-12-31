# What was run

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 4 of 6 | `behaviour-place-no-build`, `trigger-status-claim` |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 5 of 6 | `trigger-status-claim` |
| 2026-12-24 | 1.0.3 | 2.1.353, Windows | claude-opus-5-6 | 6 of 6 | none |
| 2026-12-24 | 1.0.10 | 2.1.353, Windows | claude-opus-5-6 | 6 of 6 | none |

**What was never run.** All runs above are older than 2026-12-29, when the half for agents that run alone was added and the pages were shortened. The three
`agent-*` cases have no run recorded here, and no case in `agent-cases.md` was ever run. Of `test-cases.md`, cases 8, 15 and 16 were traced once on 2026-09-08 and
17 and 18 on 2026-09-10, all in older wording; the others were never run. The first 20 trigger rows were judged from the description alone on
2026-07-31 and 2026-08-20 (20 of 20 each time), with an older description; most later rows were never judged. Nothing here compares this skill
with working without it.
