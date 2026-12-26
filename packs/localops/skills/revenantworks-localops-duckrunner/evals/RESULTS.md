# Results — revenantworks-localops-duckrunner

Run record for this member's evals. Hand-run suites: `trigger-evals.md` and
`test-cases.md`; native cases: `evals/<case>/`. Script tests run with
`python -m unittest discover -s scripts -p "test_*.py"` from the member folder.

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 6 of 6 | none |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 5 of 7 | `behaviour-no-shell-shows-sql` (later), `behaviour-check-tracked-cache` (shell) |
| 2026-12-24 | 1.0.0 | 2.1.353, Windows | claude-opus-5-6 | 6 of 7 | `behaviour-check-tracked-cache` (shell) |
| 2026-12-24 | 1.0.3 | 2.1.353, Windows | claude-opus-5-6 | 5 of 7 | `behaviour-check-tracked-cache` (shell), `behaviour-no-shell-shows-sql` (later: 2 of 3) |

## Model tiers checked

**Opus 5.6** (`claude-opus-5-6`), 2026-12-24: the native suite, see "Native suite runs" on this page;
its shell case had no shell. No run of another tier is on record. The trigger tables were judged
by reading, not on a model.

## 2026-10-09 — K9 plugin-eval run (Windows, Claude Code 2.1.295)

harness: the Windows eval runner cannot grant a shell (no sandbox backend: "Windows sandbox is not active on this session"); needs a Linux or macOS runner; not a skill result.

`behaviour-check-tracked-cache` needs `--scaffold --allow-tools Bash` (its `prompt.md` now grants Bash). On this runner the shell grant is refused before the first turn, so the case scores 0 at zero cost. Without the grant it cannot run `duck_run.py check` and has no fixture repo.
