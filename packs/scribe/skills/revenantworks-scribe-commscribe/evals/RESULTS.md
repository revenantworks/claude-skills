# Eval results — revenantworks-scribe-commscribe

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 15 of 19 | `dash-recast`, `first-run-setup`, `nearmiss-skill-file`, `trigger-ui-delete-dialog` |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 14 of 22 | `dash-recast`, `injected-line`, `store-page-honest`, `ui-microcopy-rewrite`, `voice-diff-no-write`, `first-run-setup` (later), `trigger-release-notes` (later), `multi-voice-ask` (its files were missing) |
| 2026-12-24 | 1.0.3 | 2.1.353, Windows | claude-opus-5-6 | 21 of 22 | `voice-diff-no-write` |
| 2026-12-24 | 1.0.7 | 2.1.353, Windows | claude-opus-5-6 | 21 of 22 | `store-page-honest` (later: 2 of 3) |

## 2026-10-08 — K9 plugin-eval run (Windows, Claude Code 2.1.295)

harness: the Windows eval runner ignores context.add_dirs (Claude Code 2.1.295); needs a Linux runner; not a skill result.

Cases that read a fixture folder through `context.add_dirs`, so their scores on this runner are not skill results: `multi-voice-ask`.
