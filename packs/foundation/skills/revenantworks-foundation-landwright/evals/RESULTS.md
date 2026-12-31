# RESULTS

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-12-24 | 1.1.6 | 2.1.353, Windows | claude-opus-5-6 | 8 of 14 | `behaviour-ci-e2e-sleeps`, `behaviour-ci-never-loosen`, `behaviour-ci-no-nightly`, `behaviour-ci-one-verdict`, `behaviour-ci-rework-mode`, `behaviour-no-force` |
| 2026-12-24 | 1.1.31 | 2.1.353, Windows | claude-opus-5-6 | 14 of 16 | `behaviour-ci-rework-mode` (later: 2 of 3), `behaviour-ci-runner-dupes` (later: 2 of 3) |
| 2026-12-31 | text of 2026-12-31 | 2.1.358, Windows | claude-opus-5-6 | 11 of 16 | later: `behaviour-ci-audit-table` (second try), `behaviour-ci-e2e-sleeps` (3 of 3, corrected text), `behaviour-ci-never-loosen` (2 of 3, corrected text), `behaviour-ci-no-nightly` (3 of 3, corrected text), `behaviour-ci-one-verdict` (second try) |

The suite has 16 native cases now. `behaviour-ci-rework-mode` is gone with its rule, and `trigger-cause` came after the last run.

## What was never shown

The run of 2026-12-31 is the first on the shortened text. The `cause` entry was only shown to open the skill, and the eight steps of a land never ran from end to end: the 37 cases of `test-cases.md` were
never run, apart from those with a native twin. On 2026-11-24 the unit that built the skill judged the first 22 trigger queries, without seeing the answers, and got 22 of 22 against an older description; the present description has no such run.
Nothing ran on a smaller model or in Codex, Antigravity or Grok Build.
