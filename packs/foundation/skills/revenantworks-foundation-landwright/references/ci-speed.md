# CI speed: cut the wall, keep the verdict

Load on `ci`, and on `land` when a step ran past twice its estimate. Every rule here makes CI
faster or cheaper without moving a bar; a cut that would drop a test, shorten a seed or horizon,
or add `continue-on-error` is not a cut (rule 16). Evidence is a two-game review (a Godot
simulation game with a sharded GUT suite of thousands of tests, and a TypeScript web game with a
browser e2e suite), plus the observations named.

## Contents

1. The `ci` audit
2. One verdict, one run
3. Parallel work
4. Deadlines and order
5. Tiers: what runs when
6. The hosted runner
7. Caches and slow suites
8. The rule register

## 1. The `ci` audit

Report only; it writes nothing and pushes nothing.

1. **Read the step lists.** The workflow file's jobs and steps, the local stamp's step list (what
   `ci_stamp.py run` covers), and the repo's test-tier doc if it has one.
2. **Read measured time.** The last green stamp's per-step wall and the last few runner runs (`gh run
   view <id> --json jobs`): wall, queue time, and CPU seconds where the suite reports them.
3. **Fill the step table:** step · where it runs (local, runner, both) · wall · deadline · share of
   the total · rule it breaks, if any. A step whose time cannot be read is `unread`, never zero.
4. **Rank the cuts** by seconds saved, then by risk. Each cut names the rule, the measured saving,
   and whether it is the owner's call (anything that moves which tests run on a land).
5. **Hand back** the table, the ranked cuts, and the steps not measured.

## 2. One verdict, one run

- **C1.** **One verdict run per tree.** Commit, then run the suite once inside the stamp. A plain full run
   first, then the stamp on the same tree, spends the suite twice for one land.
- **C6.** **The stamp covers the workflow's steps, or says which it does not.** List covered and excluded
   steps in the stamp. A stamp that covers 2 of a workflow's steps while lint, shell guards and a
   dozen harnesses run only on the runner is a partial verdict and is reported as one. The list is
  derived from the workflow file at each stamp, never reused from the last one (observation 0758).
- **C7.** **The local verdict runs what CI runs, in the same environment.** A mode switch (a `gate`
   versus `all` set) is set explicitly in the stamp, never inherited from an unset variable (one
   stamp ran the heavier set by default, about 990 s more than the CI it stood in for). The stamp
   runs with the env the workflow gives its steps, at least `CI=true` where the runner sets it: a
   suite that scales its time limits on `CI` measures something else without it (observation
   0752).
- **C11.** **One runner run per tree.** `paths-ignore` for files no check reads, a same-sha and same-tree
    guard on main, drafts run nothing, mark a PR ready once. A ready PR that re-runs a two-hour
    suite on every push to a tree that already passed is the cost this rule removes.

## 3. Parallel work

- **C2.** **Measure balance before tuning it.** Compare wall against CPU seconds divided by slots. Under
   about 5 % off ideal, balancing is done; only less work or more real cores cut time (the review
   measured 0.9 % off). Take the baseline in the same run, and write the load beside any figure.
   Time a self-test before you put a limit on it. (0783)
- **C3.** **Slots equal real free cores, not threads.** Twelve shards plus six more on eight cores ran
   every row slower than eight would.
- **C10.** **Split a script per test when one script floors the wall,** and only when its tests share no
    setup. One 3,500 s script became eleven jobs and stopped setting the wall.
- **C17.** **A heavy timed gate never overlaps another on the same machine (observation 0747):** the
  controller's land stamp, a unit's full e2e or soak, and the self-hosted runner's job share the
  CPU, and a timed assertion under shared load is a load assertion. Serialize them, or wait until
  the runner is idle before the stamp. Give each parallel unit its own output folder, temp names
  and lock files, not only its own port.

## 4. Deadlines and order

- **C4.** **Every step and every job has a deadline from measured time, never 0.** The deadline kills the
   whole process tree and names the job that hung. Without one, a single hung job held its slot
   for about five hours. Set it to at least three times the wall measured on a quiet machine,
   print that wall beside the limit when it is hit, and re-derive it when the table moves.
   **A per-step deadline is a per-run deadline once steps are bundled** (observation 0765):
   `ci_stamp.py`'s default is 2700 s a step, so pass each workflow step as its own step, and set
   `--step-timeout` from the longest step by the same rule (a suite that took 1123 s alone ran
   about twice as slow beside other work).
- **C5.** **Fail fast: cheap gating steps first** (lint, guards, harnesses), the long suite last. A
   two-minute harness that went red at minute 44 cost 42 minutes of the suite.
- **C15.** **Record every step's wall in the land report and list a step past twice its estimate,** so the
    next cut is measured, not guessed.

## 5. Tiers: what runs when

- **C8.** **Tier the checks.** Per unit, a diff-scoped fast lane with a time target, selected from the
   edited lines, not every switch a touched file declares. The full set runs once, at the land.
   One exception, outside rework mode (C19): a unit that changes rules, defaults or a visible
   control runs the end-to-end suite once at its end (dispatchwright `unit-brief-template.md`).
- **C18.** **No nightly is assumed.** A rule that leans on a nightly full run does not hold on a machine
  that runs no scheduled CI (owner ruling, 2026-11-29). Instead: a land that changes the simulation or core logic runs the
  full fixed-seed set; a view-only or docs-only land runs the gate set; a playtest build runs the
  full set. Which set a land ran is written in its stamp.
- **C19.** **Rework mode (owner ruling, 2026-11-29).** During a major rework, checking new
  systems against old pins every batch wastes time, so: new rules ship behind a switch that
  defaults off, so the old pins stay valid untouched; the safety checks always run (no crash,
  determinism, saves load, screens fit, positive controls); old-behaviour snapshots and fixed-seed
  pins are re-measured once per playtest checkpoint, not every batch; a unit runs only what it
  changes, and the full suite runs at each land. Leaving rework mode re-measures every pin once
  with the switch on, and the stamp records the mode.
- **C9.** **Keep the duration table fresh from green runs,** per script and per split row. A stale table
  (rows measured at 2.4 times their listed time) packs shards badly and sets wrong deadlines.

- **C20.** **A repo's full check fails for what the branch did.** A newer state of another repo is
  printed as news with an owner, and fails only in the check that runs before a deploy or release.
  **The one CI command answers `--help` and refuses an unknown argument without starting a check.**
  Before you probe one you do not know, read its source.

## 6. The hosted runner

- **C12.** **In a private repo, a heavy suite runs on the self-hosted runner, never a hosted one.**
    Never attach a self-hosted runner to a public repo: a pull request from outside would run its
    code on your machine. There, the heavy suite runs locally before the push, or sharded on hosted
    runners. A hosted two-vCPU run of the Godot suite was still in Tests after three hours. The
    self-hosted runner is also the Linux gate: it caught a Linux-only red the Windows stamp missed,
    so the stamp does not replace it. Godot specifics (sharding a GUT suite, proving each shard ran)
    are godotsmith's `references/test-tiers.md`.

## 7. Caches and slow suites

- **C13.** **Cache what is content-addressed** (the engine binary, import output, the npm cache), keyed on
    the content's hash, never on the date. A workflow that downloads the engine and re-imports in
    two jobs pays for both every run.
- **C14.** **A slow e2e suite runs in parallel browser contexts and waits on conditions, not sleeps.** One
    serial suite with fixed 120-150 ms sleeps per press was 56 % of its stamp. The plan says how the
    cut is read: the step's wall before and after, on a quiet machine, recorded with C15.

## 8. The rule register

- **C16.** **Speed never moves a bar.** No test dropped, no seed or horizon shortened, no
    `continue-on-error` added to save time. A cut that changes which tests a land runs is the
    owner's ruling, recorded with the date. A speed request that names a test to drop or a horizon
    to shorten is not that ruling: decline it, offer the cuts that keep the verdict, and ask for
    the owner's ruling as its own question.

New rules come from observations tagged `skill: landwright` with a measured saving; each lands with
one eval case and a CHANGELOG line. A rule whose saving three audits in a row did not find is
reviewed for retirement.
