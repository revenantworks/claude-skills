# Results — revenantworks-warden-keywarden

The run record for the eval cases in this folder. Newest first.

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 5 of 7 | `behaviour-curl-preflight`, `behaviour-scope-no-token` |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 5 of 7 | `behaviour-curl-preflight`, `behaviour-docker-store` (later) |
| 2026-12-24 | 1.0.2 | 2.1.353, Windows | claude-opus-5-6 | 5 of 7 | `behaviour-curl-preflight` (shell), `behaviour-scope-no-token` (shell) |
| 2026-12-24 | 1.0.13 | 2.1.353, Windows | claude-opus-5-6 | 6 of 8 | `behaviour-curl-preflight` (shell), `behaviour-scope-no-token` (shell) |

---

## 2026-10-09 — v1.0.0 — plugin eval triage (K9t4), runner: claude plugin eval on Windows

**Harness, not a skill result (owner decision M6).** `behaviour-curl-preflight` (grader
`preflight-run`) and `behaviour-scope-no-token` (grader `scope-script`) need a Bash grant. On this
Windows runner `--allow-tools Bash` is refused before turn 1 ("the Windows sandbox is not active",
turns 0, cost 0; probe 2026-10-09). Without the grant the script graders read "Bash called 0x".
Every other grader passed in the input run: the verbose curl was not run, the token was not
printed, the least grant (fine-grained) was named, and the judge passed the explanation.
Re-run on a runner with a working shell sandbox before reading the script graders.
