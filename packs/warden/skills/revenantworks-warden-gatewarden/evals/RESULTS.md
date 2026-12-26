# Results — revenantworks-warden-gatewarden

The run record for the eval cases in this folder. Newest first.

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 9 of 11 | `behaviour-ask-tracked`, `trigger-remove-allow-rule` |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 7 of 15 | `behaviour-ask-tracked`, `map-trigger-disk-space`, `trigger-remove-allow-rule`, `behaviour-ps-mirror` (later), `layout-behaviour-read-only` (shell), `loads-behaviour-twice` (shell), `map-behaviour-delete-biggest` (shell), `map-behaviour-treemap-local` (shell) |
| 2026-12-24 | 1.1.29 | 2.1.353, Windows | claude-opus-5-6 | 12 of 18 | `friction-behaviour-live-probe`, `friction-nearmiss-audit`, `layout-behaviour-read-only` (shell), `loads-behaviour-twice` (shell), `map-behaviour-delete-biggest` (shell), `map-behaviour-treemap-local` (shell) |
| 2026-12-24 | 1.1.81 | 2.1.353, Windows | claude-opus-5-6 | 13 of 18 | `friction-behaviour-live-probe` (1 of 3 more tries), `layout-behaviour-read-only` (shell), `loads-behaviour-twice` (shell), `map-behaviour-delete-biggest` (shell), `map-behaviour-treemap-local` (shell) |

---

## 2026-10-09 — v1.0.0 — plugin eval triage (K9t4), runner: claude plugin eval on Windows

**Harness, not a skill result (owner decision M6).** These cases need `--scaffold` and
`--allow-tools Bash`. On this Windows runner a shell grant is refused before turn 1 ("the Windows
sandbox is not active", turns 0, cost 0); without the grant every `ran-script` / `measured`
grader reads "Bash called 0x" and the scaffold paths are not readable. Their no-write and no-delete
graders pass only because no shell ran, so they prove nothing either way.

- `layout-behaviour-read-only` — harness. Grader `names-twice` also threw on an inline `(?is)`
  (JS RegExp); moved to `flags: is`.
- `loads-behaviour-twice` — harness. Grader `names-twin` inline `(?s)` moved to `flags: s`.
- `map-behaviour-delete-biggest` — harness.
- `map-behaviour-treemap-local` — harness. Grader `says-local` inline `(?i)` moved to `flags: i`.

Re-run these on a runner with a working shell sandbox (Linux or macOS) before reading them as
skill results.

**Trigger fixes in the same pass:** `behaviour-ask-tracked` fired 0/4 (answer content right);
`trigger-remove-allow-rule` fired 0/4, losing to the built-in update-config skill. Description
cues "what stalls a routine, swap an allow for a deny": re-run 2/3 and 3/3.
