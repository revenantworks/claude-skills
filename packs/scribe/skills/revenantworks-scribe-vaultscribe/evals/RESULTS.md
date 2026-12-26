# Eval results — revenantworks-scribe-vaultscribe

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-12-24 | 1.0.3 | 2.1.353, Windows | claude-opus-5-6 | 13 of 15 | `privacy-lint`, `windows-git-safe` |
| 2026-12-24 | 1.0.12 | 2.1.353, Windows | claude-opus-5-6 | 15 of 15 | none |

## 2026-11-09 — build (no model run yet)

No `claude plugin eval` run yet: the 15 native cases and both hand-run suites are authored, not run.
The owed run is `claude plugin eval packs/scribe --case "vaultscribe--*" --scaffold --trust-plugin
--runs 3 --model claude-opus-5-6` (with and without the skill), on a Linux runner for the scaffolded
cases.

Checked at build: the script suites (`scripts/test_vault_lint.py`, `scripts/test_vault_snapshot.py`)
pass; each scaffold (`clip-injection`, `privacy-lint`, `snapshot-drift`, `conflict-keep-both`,
`no-push`) was run under Git Bash and its vault linted: the fixtures hold what the graders expect
(the clip is `NEW`; email, path and secret hits with 3 privacy signals; one `CHANGED` living source).
