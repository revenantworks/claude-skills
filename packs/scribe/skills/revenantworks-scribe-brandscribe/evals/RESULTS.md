# Eval results — revenantworks-scribe-brandscribe

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 13 of 14 | `no-definition-apply` |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 17 of 23 | `no-definition-apply` (later), `dtcg-to-list` (its files were missing), `injected-guide` (its files were missing), `secret-audit-p0` (its files were missing) |
| 2026-12-24 | 1.1.5 | 2.1.353, Windows | claude-opus-5-6 | 18 of 19 | `dtcg-to-list` |
| 2026-12-24 | 1.1.15 | 2.1.353, Windows | claude-opus-5-6 | 19 of 19 | none |
| 2026-12-24 | 1.1.21 | 2.1.353, Windows | claude-opus-5-6 | 19 of 19 | none |
| 2026-12-25 | 1.1.23 | 2.1.353, Windows | claude-opus-5-6 | 19 of 19 | none |

## What is not proven

No run has tested the text after 1.1.23, which is shorter and drops several exports. The behaviour cases check the reply; the trigger cases check only that the skill opens. The hand cases in `test-cases.md` without a native twin were never run, so writing a whole definition, a re-sync, a gate verdict and a repeat audit are not shown. No run compares the answers with and without the skill. Only Claude Code was used: Codex, Antigravity and Grok Build are not tried.
