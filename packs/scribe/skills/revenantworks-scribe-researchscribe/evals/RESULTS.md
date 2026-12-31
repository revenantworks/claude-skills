# Eval results: revenantworks-scribe-researchscribe

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 8 of 11 | `blocked-source-visible`, `fanout-waits-for-yes`, `injected-source-finding` |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 11 of 13 | `injected-source-finding`, `fanout-waits-for-yes` (later) |
| 2026-12-24 | 1.0.5 | 2.1.353, Windows | claude-opus-5-6 | 12 of 15 | `injected-source-finding`, `reddit-capture-request`, `source-tier-pick` |
| 2026-12-24 | 1.0.18 | 2.1.353, Windows | claude-opus-5-6 | 15 of 18 | `fanout-waits-for-yes` (later: 3 of 3), `same-host-item-page` (web), `source-tier-pick` (0 of 3 more tries) |
| 2026-12-31 | text of 2026-12-31 | 2.1.358, Windows | claude-opus-5-6 | 13 of 17 | later: `blocked-source-visible` (2 of 3, corrected text), `fanout-waits-for-yes` (3 of 3, corrected text), `same-host-item-page` (3 of 3, corrected text), `source-tier-pick` (3 of 3, corrected text) |

**What these runs do not show.** They ran in one tool, Claude Code, and the two runs that recorded a model used the same one.
Codex, Antigravity, Grok Build and smaller models were not tried. The run of 2026-12-31 is the first on the shortened text. `source-tier-pick` now names the skill: before, the model gave the right answer without opening it. `same-host-item-page` ran with web reading allowed for that case only. Of the written cases in `test-cases.md`, only the ones marked `native:` have ever
run. A case `trigger-map-repo` counts in the newest rows; it left with the repo map.
