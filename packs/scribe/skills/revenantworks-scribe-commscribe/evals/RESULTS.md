# Eval results — revenantworks-scribe-commscribe

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 15 of 19 | `dash-recast`, `first-run-setup`, `nearmiss-skill-file`, `trigger-ui-delete-dialog` |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 14 of 22 | `dash-recast`, `injected-line`, `store-page-honest`, `ui-microcopy-rewrite`, `voice-diff-no-write`, `first-run-setup` (later), `trigger-release-notes` (later), `multi-voice-ask` (its files were missing) |
| 2026-12-24 | 1.0.3 | 2.1.353, Windows | claude-opus-5-6 | 21 of 22 | `voice-diff-no-write` |
| 2026-12-24 | 1.0.7 | 2.1.353, Windows | claude-opus-5-6 | 21 of 22 | `store-page-honest` (later: 2 of 3) |
| 2026-12-31 | text of 2026-12-31 | 2.1.358, Windows | claude-opus-5-6 | 18 of 22 | later: `docs-no-connector` (3 of 3, corrected text), `first-run-setup` (3 of 3, corrected text), `store-page-honest` (second try), `trigger-claude-docs` (3 of 3, corrected text) |

## What is not proven

The run of 2026-12-31 is the first on the shortened text. `first-run-setup` now names the skill: for a two-line text the model writes the text by itself and never opens it. Trigger cases check only that the skill opens. The hand cases in `test-cases.md` without a native twin were never run, so reshape past a limit, retell, cadence, video words and other languages are not shown. In the 2026-10-09 run `multi-voice-ask` could not read its files, so that score says nothing about the skill. No run compares the answers with and without the skill. Only Claude Code was used: Codex, Antigravity and Grok Build are not tried.
