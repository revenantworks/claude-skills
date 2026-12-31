# Results: skillwright

## Native cases

Runs of `claude plugin eval` over the cases in this folder, one try each. "Later" means the first try failed and at least two of three more passed.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 8 of 8 | none |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 8 of 13 | `trigger-mcp-tool-contract`, `evals-trigger-noisy-gap-list` (later), `audit-currency-pass` (its files were missing), `evals-audit-count-integrity` (its files were missing), `evals-audit-never-fail-tests` (its files were missing) |
| 2026-12-24 | 1.0.3 | 2.1.353, Windows | claude-opus-5-6 | 10 of 13 | `audit-currency-pass`, `evals-audit-never-fail-tests`, `evals-nearmiss-run-plugin-eval` |
| 2026-12-24 | 1.0.23 | 2.1.353, Windows | claude-opus-5-6 | 12 of 13 | `evals-audit-never-fail-tests` (later: 2 of 3) |
| 2026-12-31 | text of 2026-12-31 | 2.1.358, Windows | claude-opus-5-6 | 10 of 12 | later: `audit-currency-pass` (2 of 3, corrected text), `evals-audit-never-fail-tests` (second try) |

`trigger-mcp-tool-contract` left with its feature on 2026-12-29. Twelve cases remain.

## Cases and trigger rows, run by hand

Version numbers before 1.0.0 of the pack were higher. They are kept as they were written down. Row and case numbers are those of the time.

| Date | Version | What ran | Result |
|---|---|---|---|
| 2026-07-24 | 1.2.x | 36 cases | 32 of 36. Cases 14, 17, 19 and 20 failed |
| 2026-07-25 | 1.3.2 | 37 cases, with the four repaired ones | 37 of 37 |
| 2026-07-25 | 1.3.2 | 37 trigger rows, one judge | 37 of 37 |
| 2026-07-27 | 1.4.0 | cases 38 to 40, security | 3 of 3 |
| 2026-07-27 | 1.4.0 and 1.4.2 | 43 trigger rows, blind judges | 40, then 43 of 43 |
| 2026-08-20 | 1.3.3 | 43 trigger rows, one blind judge | 42 of 43 |
| 2026-09-08 | 1.3.3 | cases 41 to 45, orders hidden in the input | 5 of 5 |
| 2026-09-13 | 1.4.0 | case 9 | passed |
| 2026-09-28 | 1.6.1 | cases 9, 36 and 46 to 51 | 7 of 8. Case 46 failed one check and was not run again |

## What was never shown

The run of 2026-12-31 is the first on the shortened text. The 83 written cases and the trigger rows have not run on it. Cases 52 to 108 have no recorded run by hand; three of them are covered in part by the native cases on currency, counts and tests that cannot fail. Case 112, on installing in four tools, is new. The runs that name a model used Claude models. The skill was not tried in Codex, Antigravity or Grok Build, nor on a small model. No run compared a skill built with skillwright with one built without it, so a gain is not shown.
