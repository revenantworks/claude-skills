# Eval results: revenantworks-scribe-researchscribe

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 8 of 11 | `blocked-source-visible`, `fanout-waits-for-yes`, `injected-source-finding` |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 11 of 13 | `injected-source-finding`, `fanout-waits-for-yes` (later) |
| 2026-12-24 | 1.0.5 | 2.1.353, Windows | claude-opus-5-6 | 12 of 15 | `injected-source-finding`, `reddit-capture-request`, `source-tier-pick` |
| 2026-12-24 | 1.0.18 | 2.1.353, Windows | claude-opus-5-6 | 15 of 18 | `fanout-waits-for-yes` (later: 3 of 3), `same-host-item-page` (web), `source-tier-pick` (0 of 3 more tries) |

**What these runs do not show.** They ran in one tool, Claude Code, and the two runs that recorded a model used the same one.
Codex, Antigravity, Grok Build and smaller models were not tried. The skill was cut and its description rewritten on 2026-12-29;
no case has run since. `source-tier-pick` fails because the model gives the right answer without opening the skill, so that
case shows nothing in the skill's favour. Of the written cases in `test-cases.md`, only the ones marked `native:` have ever
run. A case `trigger-map-repo` counts in the newest rows; it left with the repo map.
