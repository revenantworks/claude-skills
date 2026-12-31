# Eval results: vaultscribe

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-12-24 | 1.0.3 | 2.1.353, Windows | claude-opus-5-6 | 13 of 15 | `privacy-lint`, `windows-git-safe` |
| 2026-12-24 | 1.0.12 | 2.1.353, Windows | claude-opus-5-6 | 15 of 15 | none |
| 2026-12-31 | text of 2026-12-31 | 2.1.358, Windows | claude-opus-5-6 | 15 of 15 | none |

## What is not proven

The run of 2026-12-31 is the first on the shortened text. No run compares the answers with and without the skill. The hand cases C2, C3, C10, C11 and C12 in `test-cases.md` were never run. A case cannot write files, so setup, ingest and refresh are judged on the plan, never on a finished vault. Only Claude Code was used. Codex, Antigravity and Grok Build are not tried, and no deny rule for them is proven. The two scripts have their own tests in `scripts/`.
