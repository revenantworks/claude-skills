# What was run

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 4 of 4 | none |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 4 of 4 | none |
| 2026-12-24 | 1.2.13 | 2.1.353, Windows | claude-opus-5-6 | 7 of 10 | `behaviour-pin-arc-cadence`, `behaviour-tracker-intake`, `plan-meters-unfitted` |
| 2026-12-24 | 1.2.44 | 2.1.353, Windows | claude-opus-5-6 | 10 of 10 | none |
| 2026-12-31 | text of 2026-12-31 | 2.1.358, Windows | claude-opus-5-6 | 13 of 14 | later: `pace-behaviour-high-reading` (2 of 3, corrected text) |

**What was never run.** The run of 2026-12-31 is the first on the shortened text. The five `pace-*` cases ran in it for the first time. `pace-cases.md` was never run. Of `test-cases.md`, cases 17 to 22
were acted out once by one model on 2026-09-28, in an older wording, and cases 15 and 16 once on 2026-09-08; the rest were
never run. The trigger list was judged from the description alone on 2026-09-14 (20 of 20) and on 2026-09-28 (24 of 26,
two unclear), both with an older description. Nothing here compares this skill with working without it.
