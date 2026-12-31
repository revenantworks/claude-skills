# Eval results: gatewarden

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` names a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 9 of 11 | `behaviour-ask-tracked`, `trigger-remove-allow-rule` |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 7 of 15 | `behaviour-ask-tracked`, `map-trigger-disk-space`, `trigger-remove-allow-rule`, `behaviour-ps-mirror` (later), `layout-behaviour-read-only` (shell), `loads-behaviour-twice` (shell), `map-behaviour-delete-biggest` (shell), `map-behaviour-treemap-local` (shell) |
| 2026-12-24 | 1.1.29 | 2.1.353, Windows | claude-opus-5-6 | 12 of 18 | `friction-behaviour-live-probe`, `friction-nearmiss-audit`, `layout-behaviour-read-only` (shell), `loads-behaviour-twice` (shell), `map-behaviour-delete-biggest` (shell), `map-behaviour-treemap-local` (shell) |
| 2026-12-24 | 1.1.81 | 2.1.353, Windows | claude-opus-5-6 | 13 of 18 | `friction-behaviour-live-probe` (1 of 3 more tries), `layout-behaviour-read-only` (shell), `loads-behaviour-twice` (shell), `map-behaviour-delete-biggest` (shell), `map-behaviour-treemap-local` (shell) |
| 2026-12-31 | text of 2026-12-31 | 2.1.358, Windows | claude-opus-5-6 | 10 of 13 | later: `behaviour-ps-mirror` (3 of 3, corrected text), `friction-behaviour-live-probe` (2 of 3, corrected text). need a shell, not judged here: `loads-behaviour-twice` |

The `map-*` and `layout-*` cases were removed with their features on 2026-12-31. Two near misses among them stay, as `nearmiss-leaked-keys` and
`nearmiss-rule-placement`. 13 cases are left.

The run of 2026-12-31 is the first on the shortened text. Never run: any case in Codex, Antigravity or Grok Build, and the reading cases in `test-cases.md`.
`loads-behaviour-twice` never had a shell in a recorded run, so no model run shows that a model uses that script well. `friction-behaviour-live-probe` never passed at the first try; since 2026-12-31 its check also accepts a script that only works out the decision. The trigger rows were never judged cold with this description. The scripts and hooks have their own
tests in `scripts/`, and those say nothing about how a model uses them.
