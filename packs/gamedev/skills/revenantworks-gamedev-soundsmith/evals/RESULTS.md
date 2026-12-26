# Results — revenantworks-gamedev-soundsmith

Run records for every suite in `evals/`: the trigger table (`trigger-evals.md`), the assertion
cases (`test-cases.md`) and the five native `claude plugin eval` cases under `evals/<case>/`.
Newest block last; its counts (20 rows, 13 cases) are those of the 2026-10-01 run. No pass rate below is a tier result until a block says which models ran.

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 5 of 5 | none |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 5 of 5 | none |
| 2026-12-24 | 1.1.0 | 2.1.353, Windows | claude-opus-5-6 | 5 of 5 | none |
| 2026-12-24 | 1.1.4 | 2.1.353, Windows | claude-opus-5-6 | 5 of 5 | none |

---

## 2026-10-01 — v0.1.0 (unchanged) — **FIX ROUND FX5: 20 / 20 TRIGGERS RE-JUDGED BY HAND; NATIVE AND TIER RUNS BLOCKED ON A6** — runner: the fix unit (FX5), one model (Opus)

**Why this block exists.** Audit A5 (SS-P1-2) found no run record for any suite. This file starts that
record. It does not claim a live run.

**Description edit (J1 edit E5, misroute M7).** "Direction, not DSP — it never generates or processes
audio." gained "; a request to generate a game sound starts here with the brief." (894 → 957
characters). The paired comfyrunner edit (E6) is outside this pack and goes to the controller.

**Triggers, 20 / 20, hand re-judge.** Judged against the new description and the named siblings'
descriptions. The judge had seen the labels, so this is a re-judge, not a cold blind pass.

| row | query (short) | expected | verdict | note |
|---|---|---|---|---|
| 10 | Generate a jump sound for my platformer | fire | fire | **changed**: J1's cold judge sent it to comfyrunner; the new clause claims it |
| 11 | Run this ComfyUI audio workflow JSON | not fire | not fire | the description still names running a workflow as comfyrunner's |
| 1-9, 12-20 | unchanged | as table | as table | no row reads the edited clause |

**Assertion cases.** TC8 (asked to generate) already expects the brief first and the runner named; the
edit matches it. No case changed. Count check: 13 `## TC` headings = 13 in the header.

**Native suite and tier runs: BLOCKED to A6.** The five native cases and the Haiku and Sonnet tier runs
need A6's live `claude plugin eval` run. Until that block is appended here, the README quotes no pass
rate.
