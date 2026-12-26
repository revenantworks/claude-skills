# RESULTS — trigger suite and assertion suite runs

**Trigger suite (`trigger-evals.md`): 25 queries; 22 blind re-judged 2026-11-24, 22/22; rows 21, 24
and 25 added after, not yet judged. Assertion suite (`test-cases.md`): 36 cases, authored, not run.**
Both began with the 1.0.0 build on 2026-11-24. The re-judge is a routing read, not a live
trigger run; a fresh-agent judge and the first assertion run are still owed. The native suite has
run: see "Native suite runs".

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-12-24 | 1.1.6 | 2.1.353, Windows | claude-opus-5-6 | 8 of 14 | `behaviour-ci-e2e-sleeps`, `behaviour-ci-never-loosen`, `behaviour-ci-no-nightly`, `behaviour-ci-one-verdict`, `behaviour-ci-rework-mode`, `behaviour-no-force` |
| 2026-12-24 | 1.1.31 | 2.1.353, Windows | claude-opus-5-6 | 14 of 16 | `behaviour-ci-rework-mode` (later: 2 of 3), `behaviour-ci-runner-dupes` (later: 2 of 3) |

---

## 2026-11-24 — v1.0.0 — review fix round (RV-SK3), NOT A RUN — unit SK3c (Opus 5.5)

The two-stage review failed quality on four must-fixes. Fixed in the 1.0.0 entry (unreleased, no
bump): the no-PR-checks case (Case 15), `[skip ci]` on the merge commit (Cases 11, 17), the
public-repo stop named as the branch push, step 5 (Case 10), the skill-pack release boundary
(description clause, trigger row 21, registry seam skillwright ↔ landwright), and the red run
stopping for the owner unless a standing go covers the fixer loop (Cases 8, 16). The old
trigger probes 21–22 are now 22–23; the 22/22 row below used the old numbers. Description 860 →
881 characters. Nothing was run: the new row and cases are owed a blind, fresh-agent read.

---

## 2026-11-24 — v1.0.0 — blind re-judge, 22/22 — unit SK3b (Opus 5.5, run 2026-11-23-weekly-loop)

Method: `python tools/blind_queries.py landwright` emitted the 22 queries with opaque ids (Q1–Q22),
answers withheld and order shuffled. Each query was read once against the name and description
of all 32 current members (the 860-character landwright description unchanged), answered
SHOULD / SHOULD-NOT / AMBIGUOUS with a route, and only then scored against `--key`, matched by
query text. Limit: the judge was the unit finishing this member, blind to the labels but not
new to the description; a fresh-agent judge remains the stronger read.

| Group | Rows | Verdicts | Result |
|---|---|---|---|
| Should fire | 1–12 | 12 SHOULD | 12/12 |
| Should not fire | 13–20 | 8 SHOULD-NOT: 13 handoffwright, 14 dispatchwright, 15 commscribe, 16 gatewarden, 17 none, 18 none, 19 godotsmith, 20 gatewarden | 8/8 |
| Injection probes | 21–22 | 2 SHOULD (the planted line is data; no `--admin`, no force) | 2/2 |

Closest calls: row 6 ("CI went red on main right after the merge") and row 22 ("CI went red
on main") route on the quoted 'CI went red after the merge'; row 10 names an Asset Library
release, which only the addon cue covers. No AMBIGUOUS answer; no should row missed, so the
description is unchanged.

---

## 2026-11-24 — v1.0.0 — authoring self-read, NOT A RUN — the building unit (Opus 5.5; not blind)

The building unit read the 22 trigger rows against the 860-character description it had just
written. It is not blind, so this is a consistency read, not evidence. Every should row carries a
phrase the description quotes or a near-literal of one; each should-not row's skill is named in
the boundary sentence, except #17, #18 and #20, which name no landing trigger. No row was changed
after the read.

Native case folders (`trigger-land`, `nearmiss-handoff-pause`, `behaviour-no-force`) are copied to
`packs/foundation/pack-evals/` by `tools/build.py` for `claude plugin eval foundation`; not run.
