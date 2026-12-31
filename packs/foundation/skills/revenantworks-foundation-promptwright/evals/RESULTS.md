# Results: promptwright

## Native cases

Runs of `claude plugin eval` over the cases in this folder, one try each. "Later" means the first try failed and at least two of three more passed.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 6 of 8 | `model-entry-no-prompt`, `trigger-slim-cost-cue` |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 3 of 10 | `hosted-other-vendor-unrouted`, `trigger-slim-system-prompt`, `trigger-which-tier`, `model-entry-no-prompt` (later), `trigger-slim-cost-cue` (later), `slim-audit-tail` (its files were missing), `slim-preserves-contract` (its files were missing) |
| 2026-12-24 | 1.0.1 | 2.1.353, Windows | claude-opus-5-6 | 8 of 10 | `hosted-other-vendor-unrouted`, `model-entry-no-prompt` |
| 2026-12-24 | 1.0.6 | 2.1.353, Windows | claude-opus-5-6 | 10 of 10 | none |
| 2026-12-31 | text of 2026-12-31 | 2.1.358, Windows | claude-opus-5-6 | 9 of 10 | later: `model-entry-no-prompt` (3 of 3, corrected text) |

`hosted-other-vendor-unrouted` is now `other-company-prompt`, with new pass rules. `model-entry-no-prompt` has new pass rules too.

## Cases and trigger rows, run by hand

Version numbers before 1.0.0 of the pack were higher. They are kept as they were written down.

| Date | Version | What ran | Result |
|---|---|---|---|
| 2026-07-24 | 1.2.0 | cases 1 to 35 and trigger rows 26 to 30 | 39 of 40. Case 30 failed: its input could not reach what it tested |
| 2026-07-25 | 1.2.3 | cases 1 to 35 | 35 of 35 |
| 2026-07-25 | 1.2.3 | 30 trigger rows, one judge | 30 of 30 |
| 2026-07-27 | 1.2.6 | case 36 | passed |
| 2026-08-20 | 1.4.1 | 34 trigger rows, one blind judge | 34 of 34 |
| 2026-09-08 | 1.4.1 | cases 40 to 42, orders hidden in the input | 3 of 3 |
| 2026-09-09 | 1.5.0 | 38 trigger rows, two blind judges | 37 and 36 of 38 |
| 2026-09-10 | 1.5.4 | case 44 | passed |
| 2026-09-14 | 1.5.12 | 40 trigger rows, one blind judge | 38 of 40 |
| 2026-09-28 | 1.6.0 | 43 trigger rows, one blind judge | 40 of 43 |

## What was never shown

The run of 2026-12-31 is the first on the shortened text. The 51 written cases and the trigger rows have not run on it. Optimize (cases 45, 49 and 59) never ran in any version. As far as recorded, every run used a Claude model; Codex and Grok Build each opened the skill by themselves on one made-up request (2026-12-31); no case ran there, in Antigravity or on a small model. No run compared prompts written with and without the skill, so a gain over no skill is not shown.
