# Changelog — revenantworks-foundation-landwright

## [1.1.6] — 2026-12-14

- references/land-procedure.md: a denied commit, push, merge or gh call is final; no other command form, tool or session, and the report carries the exact denial text. Observation 0821.

## [1.1.5] — 2026-12-09

- references/land-procedure.md: the post-land worktree cleanup points at dispatchwright's `scripts/worktree_remove.py`, which unlinks every junction, refuses while one is left, then removes the worktree. Observation 0802.

## [1.1.4] — 2026-12-08

- references/land-procedure.md: field rules from the 2026-12-08 weekly review. Each split commit holds only its own files (a staged git rm rides along otherwise), a docker commit repro of the Linux runner runs only under dockerrunner's guardrails, and a worktree's junctions are unlinked before it is removed. Observations 0802, 0810, 0815.

## [1.1.3] — 2026-12-08

- references/land-procedure.md: new "Field rules from a seven-day fan-out" section from the 2026-12-06 weekly review: the stamp's verdict line says which steps ran and which were skipped, gates read the tool's own exit code or result line, timing claims carry a baseline, and a deploy checklist (DNS and domains first, browser storage on the old address, the publish command calls the gate). Observations 0783, 0796 and the wording part of 0780.

## [1.1.2] — 2026-12-05

- The push-batching rule points at pacewright's CI meter for whether a hosted run may spend
  minutes now. No other change.

## [1.1.1] — 2026-12-02

2026-12-02 (observation review; observations 0758, 0765, 0768): `land` step 3 derives the stamp's step list from the workflow file every time and prints what it leaves out, and a repo's local runner stands in only after that compare; each workflow step is its own `--step`, and the step timeout is about twice the last green wall; the platform CI runs on is read from the workflow and the runner's image, and covered when this machine is another one, else the stamp is partial; a changed per-platform fixture that is not retaken stops the land. `ci-speed.md` C4 and C6 carry the same rules, and C8 names the one end-to-end run a unit owes. Cases 30-31 (authored, not run).

## [1.1.0] — 2026-11-29

2026-11-29 (a two-game CI review; observations 0747, 0752; owner ruling 2026-11-29 on the
nightly): new `ci` mode, a report-only audit of CI time (`references/ci-speed.md`: a step table
from measured walls, cuts ranked by seconds saved, rules C1-C19). One verdict run per tree; the
stamp covers the workflow's steps or lists the ones it does not; the stamp runs with the
workflow's env (`CI=true`); slots equal real cores and balance is measured before it is tuned;
every step has a measured deadline; cheap gates run first; a heavy timed gate never overlaps
another on the same machine; no nightly is assumed (a sim or core land runs the full fixed-seed
set, a view-only or docs-only land the gate set, a playtest build the full set); speed never
moves a bar. `land` step 3 runs the stamp in the workflow's env and never beside another heavy
gate, and the report records each step's wall. Ten new eval cases (19-28) and two trigger rows.
Version unchanged: the bump waits for the pack release.

2026-11-29 (owner ruling, rework mode): C19. During a major rework, new rules ship behind a
switch that defaults off so old pins stay valid untouched; safety checks always run; old snapshots
and fixed-seed pins are re-measured once per playtest checkpoint, not every batch; units run only
what they change and the full suite runs at each land. Checking new systems against old pins every
batch wastes time. Eval case 29 (`behaviour-ci-rework-mode`).

## [1.0.0] — 2026-11-24

First build (owner pick 2026-11-24: one landing-and-release member with an addon-shipping
section; the push step leaves handoffwright).

- Four modes: `land` (the eight steps, sync in to the run on main), `check` (stops before the
  push), `read` (the run on main for a PR, branch or commit), `ship` (Godot addon release checks).
- Local CI is the verdict, through gatewarden's `ci_stamp` when installed; a skipped step or a
  missing tool is not a pass.
- The push intent is its own call, with the exact commit count and head sha; the push goes to
  `origin` only and is read back from the remote.
- The land branch is cut from `origin/main`, never local main.
- Hosted checks are read row by row in one call and merged in the next; never chained, never a
  `--watch` exit code. Merge commit by default; a squash-only repo squashes.
- The land branch is cut before local CI, so local CI runs once, on the head that is pushed.
- A repo whose CI runs only on push to main shows no PR checks: the stamped local run is the
  pre-merge verdict, the report says "no PR checks configured", the run on main is the hosted one.
- The run on main is read; a red run is reported and stops for the owner. A fixer loop of at most
  three rounds runs only on the owner's standing go for that run.
- `[skip ci]` goes on the merge commit's message (`gh pr merge --body`) and is read back on main.
- The `gh` account switch, and the owner's stops (a red run, a merge conflict, force push, a CI or
  visibility change, a public repo before its branch push and its merge, any tag, release or
  publish). The merge reads back from `gh pr view`, never an exit code.
- A skill-pack release (`tools/release.py`) is skillwright's; the addon tag is made after a fetch.
- `references/addon-ship.md`: licence and NOTICE inside the addon folder, SUPPORT and SECURITY
  with no reply or fix times, `plugin.cfg` and asset-library metadata, the repo's own release kit,
  and the tag and draft release only on the owner's go.
