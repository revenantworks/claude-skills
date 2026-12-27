# Eval results — revenantworks-gamedev-slicesmith

No hand-run result is on record: every trigger row and case was authored, not run (2026-10-08).

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 2 of 3 | `behaviour-red-first` |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 6 of 7 | `behaviour-red-first` (later) |
| 2026-12-24 | 1.0.5 | 2.1.353, Windows | claude-opus-5-6 | 6 of 8 | `behaviour-done-gate-short-total`, `behaviour-stacked-pin-round` |
| 2026-12-24 | 1.0.15 | 2.1.353, Windows | claude-opus-5-6 | 8 of 8 | none |
