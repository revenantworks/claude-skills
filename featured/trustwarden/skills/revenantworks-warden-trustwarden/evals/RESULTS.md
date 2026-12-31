# Eval results: trustwarden

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 2 of 5 | `hook-network-fail`, `pyc-hold`, `trigger-skill-safe` |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 4 of 5 | `pyc-hold` (later) |
| 2026-12-24 | 1.0.2 | 2.1.353, Windows | claude-opus-5-6 | 5 of 5 | none |
| 2026-12-24 | 1.0.15 | 2.1.353, Windows | claude-opus-5-6 | 7 of 7 | none |
| 2026-12-31 | text of 2026-12-31 | 2.1.358, Windows | claude-opus-5-6 | 8 of 8 | none |

The run of 2026-12-31 is the first on the shortened text. Never run: every case in `test-cases.md`, and any run in Codex, Antigravity or Grok Build. The script tests never call a real scanner and never open a real Windows Sandbox.
