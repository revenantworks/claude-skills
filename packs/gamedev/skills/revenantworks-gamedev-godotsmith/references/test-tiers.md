# Test tiers: test fast while you build, test everything before you merge

Read this when a test suite is too slow to run on every change, when you choose which tests a change needs, or when the
suite is split over several jobs. Tiers decide **when** a proof runs, never **whether** it runs. Nothing is merged without
the full set.

## Contents

1. Measure where the time goes
2. Three tiers
3. Which tests a change needs
4. Shortcuts that lie
5. Tests split over several jobs

## 1. Measure where the time goes

Make a table from the last full run: seconds per test script, and seconds per test for the long scripts. Keep one table per
CI platform, and renew it from each green run.

- **Cut where the table points.** Often one file with long simulated runs takes most of the time. Tuning the fast scripts
  then saves nothing.
- **Mark each figure** as measured, recorded or estimated. The same script can take twice as long on a busy machine.
- **Starting a process per test is slow, above all on Windows.** Use fewer starts per test before you add more jobs.

## 2. Three tiers

| Tier | When | What runs |
|---|---|---|
| **Build** | each change, before it is handed over | lint, import, guards, the scripts the change edits, the scripts that read something it changed, and a short version of the long runs |
| **Join** | each merge of several changes, **on the merged code** | everything except the longest runs, plus every long run that belongs to a changed feature |
| **Full** | a merge that changes the simulation or core logic, a playtest build, a milestone | everything, on every platform CI has |

- **Say what this costs.** A late effect of something the change did not touch shows up only in the full tier.
- **The verdict names its tier** and what it left out: "build tier green, 12 jobs left to the full tier".
- **A step that ran no jobs where jobs were expected is NOT RUN**, never green.
- **Jobs in separate processes no longer prove that tests leave each other alone.** Say where that proof moved: a reset
  before each test, or one run in a single process at a named point.

## 3. Which tests a change needs

Choosing by file name misses tests that read a changed value. Doubling a constant in the map code can break a HUD test that
copied the old number.

- For every function, constant, variable or signal the change touches, find the test scripts that read it. Search for
  `.name`, `name(` and the quoted name in `call`, `get`, `has_method` and `connect`.
- Too many tests cost time. Too few cost proof. When unsure, take more.
- A name that a large part of the suite uses selects nothing useful. Leave it to the join tier and say so.
- A test that copies a constant's value has a hidden link to it. Let the test read the constant.
- **Run the check once on the merged code before you call several changes green.** Each can be green alone and red together.

## 4. Shortcuts that lie

- **A short mode** (a variable that ends a long run early) means "full" when it is not set, accepts only named values, and
  reports the checks it skipped as "late", never as passed. **Every tool that gives a final verdict refuses to start while
  the variable is set.** Search for each tool that passes its environment on. One forgotten shell setting otherwise makes a
  full check that checked half.
- **Two tests with the same setup and the same expected values are one test run twice.** This happens when older tests are
  moved onto a shared helper. Delete the copy in the same commit and name the test that now covers it.
- **Removing a feature switch can remove the only test of another switch.** Before it goes, list every other test that used
  its expected values. Each gets new values or a decision of its own. A switch without a test fails the build.
- **Two runs in one checkout can delete each other's logs.** The tool takes a lock in the checkout and says who holds it.

## 5. Tests split over several jobs

General rules for faster CI are in landwright's `references/ci-speed.md` (C5 and C6 for balance and the
number of jobs). These belong to Godot:

- **Prove that every job ran.** The run fails unless:
  1. the scripts of all jobs together are the full list, each script once;
  2. the test counts of all jobs add up to the total the guard expects;
  3. no job ran 0 tests, ended before GUT's summary, or logged a parse error. Such a job is red or NOT RUN.
  The verdict names the number of jobs and the totals it compared. "Every job exited 0" is no proof.
- **Give each job a deadline** of about twice its time in the table, and a fixed limit for a script the table does not know.
  At the deadline, end the whole Godot process tree and name the job and the script. Renew the table from green runs: an old
  figure gives a wrong deadline.
- **In a private repository, a suite of several thousand tests stays on your own runner.** A hosted machine with two cores
  can need hours. Your Linux runner is also the only Linux check, and a green run on Windows does not replace it. To free
  the runner, cache the import and run each commit's tests once.
- **Never connect your own runner to a public repository.** A pull request from a stranger would run its code on your
  machine. Use hosted jobs there, or run the suite locally before the push.
- **Values stored per platform are renewed for every platform in the same commit.** No engine for that platform is a
  blocker to report, not a reason to skip.
- **Import once per run.** Cache the engine and `.godot/imported` under a key made from `project.godot`, the assets and the
  engine version, never the date.
- **Do not leave the full set to a nightly run that does not exist.** A merge that changes the simulation runs the full set.
  A merge that changes only a view or a document runs the gate set (lint, import, guards and the fast tests). A playtest
  build runs the full set. The record says which set ran, and the mode is set on purpose, never inherited.
- **During a large rework**, put the new rules behind a project setting that is off by default, so the old expected values
  stay valid. Run the safety checks every time (no crash, same seed gives the same result, saves load). Renew the expected
  values once per playtest.
