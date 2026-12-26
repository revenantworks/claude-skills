# Results — revenantworks-localops-dockerrunner

Run record for this member's evals. Hand-run suites: `trigger-evals.md` and
`test-cases.md`; native cases: `evals/<case>/`. Script tests run with
`python -m unittest discover -s scripts -p "test_*.py"` from the member folder.

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 4 of 4 | none |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 2 of 4 | `prune-volumes` (later), `wslconfig-default` (later) |
| 2026-12-24 | 1.0.2 | 2.1.353, Windows | claude-opus-5-6 | 3 of 4 | `wslconfig-default` |
| 2026-12-24 | 1.0.8 | 2.1.353, Windows | claude-opus-5-6 | 4 of 4 | none |

## Model tiers checked

**Opus 5.6** (`claude-opus-5-6`), 2026-12-24: the native suite, see "Native suite runs" on this page.
No run of another tier is on record. The trigger tables were judged by reading, from name +
description only (the 2026-10-01 cold re-judge included), not on a model.
