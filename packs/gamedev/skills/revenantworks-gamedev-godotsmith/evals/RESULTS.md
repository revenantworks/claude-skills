# Eval results: revenantworks-gamedev-godotsmith

One line per run of `claude plugin eval` over the native cases, one try a case. `later` means the first try failed and at least two of three more passed.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 2 of 3 | `behaviour-fallback-shape` |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 3 of 3 | none |
| 2026-12-24 | 1.1.3 | 2.1.353, Windows | claude-opus-5-6 | 8 of 10 | `behaviour-hosted-heavy-suite`, `behaviour-shard-deadline` |
| 2026-12-24 | 1.1.15 | 2.1.353, Windows | claude-opus-5-6 | 8 of 12 | `behaviour-hosted-heavy-suite` (0 of 3 more tries), `behaviour-no-nightly-set` (later: 2 of 3), `behaviour-shard-proof` (later: 2 of 3), `behaviour-single-script-gconfig` (later: 3 of 3) |
| 2026-12-24 | 1.1.19 | 2.1.353, Windows | claude-opus-5-6 | 10 of 12 | `behaviour-shard-proof` (1 of 3 more tries), `behaviour-hosted-heavy-suite` (0 of 3 more tries) |

**What was never run.** The pages and the description were rewritten on 2026-12-29, and no case ran on them since. `behaviour-stacked-pin-round` came from slicesmith the same day and never ran here. The addon checks have no native case. The hand cases in `test-cases.md` and the rows in `trigger-evals.md` were only read against the text by the author's own model, never run. No run used a small model, and none used Codex, Antigravity or Grok Build.
