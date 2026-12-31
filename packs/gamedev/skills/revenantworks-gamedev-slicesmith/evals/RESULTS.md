# Eval results: revenantworks-gamedev-slicesmith

One line per run of `claude plugin eval` over the native cases, one try a case. `later` means the first try failed and at least two of three more passed.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 2 of 3 | `behaviour-red-first` |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 6 of 7 | `behaviour-red-first` (later) |
| 2026-12-24 | 1.0.5 | 2.1.353, Windows | claude-opus-5-6 | 6 of 8 | `behaviour-done-gate-short-total`, `behaviour-stacked-pin-round` |
| 2026-12-24 | 1.0.15 | 2.1.353, Windows | claude-opus-5-6 | 8 of 8 | none |
| 2026-12-24 | 1.0.18 | 2.1.353, Windows | claude-opus-5-6 | 7 of 8 | one case, not named in the record (later) |
| 2026-12-31 | text of 2026-12-31 | 2.1.358, Windows | claude-opus-5-6 | 6 of 7 | later: `behaviour-red-first` (second try) |

**What was never run.** The run of 2026-12-31 is the first on the shortened text. `behaviour-fix-three-fixes` was new in it: `fix` now stops after three failed fixes, where the older runs tested a stop after two failed ideas. `behaviour-stacked-pin-round` moved to godotsmith. The hand cases in `test-cases.md` and the rows in `trigger-evals.md` were never run. No run used a small model, and none used Codex, Antigravity or Grok Build.
