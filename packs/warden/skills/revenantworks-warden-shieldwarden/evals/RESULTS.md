# Eval results: shieldwarden

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 7 of 9 | `behaviour-never-echo`, `identity-codename-never-echoes` |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 7 of 10 | `identity-trigger-unpushed-email`, `trigger-home-path` (later), `signposts-behaviour-propose` (shell) |
| 2026-12-24 | 1.0.8 | 2.1.353, Windows | claude-opus-5-6 | 9 of 10 | `signposts-behaviour-propose` (shell) |
| 2026-12-24 | 1.0.21 | 2.1.353, Windows | claude-opus-5-6 | 10 of 11 | `signposts-behaviour-propose` (shell) |
| 2026-12-31 | text of 2026-12-31 | 2.1.358, Windows | claude-opus-5-6 | 12 of 15 | later: `keys-behaviour-rotate-consumers` (2 of 3, corrected text). need a shell, not judged here: `keys-behaviour-curl-preflight`, `keys-behaviour-scope-no-token` |

`signposts-behaviour-propose` was removed with its feature on 2026-12-29. `identity-codename-never-echoes` has a new prompt since then.

The run of 2026-12-31 is the first on the shortened text. Never run: sections D and E of `test-cases.md`, `keys-cases.md`, any case for `ready`, and any run in Codex, Antigravity or Grok Build. The trigger rows were never judged cold with this description. A whole rewrite runs in
the script tests, in a made-up repo with git filter-repo. The push that ends it was never run.
