# RESULTS

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 3 of 3 | none |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 3 of 3 | none |
| 2026-12-24 | 1.1.1 | 2.1.353, Windows | claude-opus-5-6 | 2 of 3 | `behaviour-starter-prompt` |
| 2026-12-24 | 1.1.9 | 2.1.353, Windows | claude-opus-5-6 | 3 of 3 | none |
| 2026-12-31 | text of 2026-12-31 | 2.1.358, Windows | claude-opus-5-6 | 7 of 7 | none |

The skill has seven native cases now. The four `grill-*` cases passed 4 of 4 in grillwright 1.0.12, before that skill was folded in here. They ran here for the first time on 2026-12-31.

## What was never shown

The run of 2026-12-31 is the first on the shortened text. The 17 cases of `test-cases.md` were only traced by reading, by the
author of the text: 15 of 16 on 2026-09-28, then Case 1 after a fix; Case 17 never. The 14 cases of `grill-cases.md` were never run here. Fresh judges scored the trigger rows
14 of 14 (2026-09-11), 13 of 15 and, after a fix, 15 of 15 (2026-09-14), against older descriptions; the present description and rows 18 to 38 have no such run, apart from row 14
once more on 2026-11-24. Nothing ran on a smaller model or in Codex, Antigravity or Grok Build.
