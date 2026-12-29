# CI speed: less waiting, the same verdict

**Read this file when:** `landwright ci` runs, or a step of a land took more than twice its estimate.

Every rule makes CI faster or cheaper without lowering what it checks. The figures come from two of our own projects, a Godot game with a large test suite and a web game with a browser suite. They show the
size of an effect; measure your own.

## Contents

1. The audit
2. One verdict, one run (C1 to C4)
3. Parallel work (C5 to C8)
4. Deadlines and order (C9 to C11)
5. What runs when (C12 to C15)
6. The runner (C16)
7. Caches and slow browser suites (C17, C18)
8. What speed may not do (C19)

## 1. The audit

It reports. It writes nothing and pushes nothing.

1. **Read the step lists:** the jobs and steps of the workflow file, what the local run covers, and the repo's notes on test levels if it has them.
2. **Read measured time:** each step of the last green local run, and the last few runs on the server (`gh run view <id> --json jobs`): run time, waiting time, and CPU seconds where the
   suite reports them.
3. **Fill the table:** step · where it runs · time · deadline · share of the total · rule it breaks. No time to read: `unread`, never zero.
4. **Rank the cuts** by seconds saved, then by risk. Each names its rule, the measured saving, and whether it is the owner's call.
5. **Hand back** the table, the ranked cuts and the steps nobody measured.

## 2. One verdict, one run

- **C1. Run the suite once for each tree.** Commit, then run it once inside the stamp (gatewarden's `ci_stamp.py`, or your own recorded local run). A plain run first and the stamp after it spend the suite twice for one land.
- **C2. The local run covers the workflow's steps, or says which it does not.** Two steps of many is a partial verdict and is reported as one. Take the list from the workflow file each time.
- **C3. The local run does what CI does, in the same environment.** Set a mode (a small or a full test set) openly, never through an unset variable. Give the steps the workflow's environment, at least `CI=true` where the
  runner sets it: a suite that scales its time limits on `CI` measures something else without it.
- **C4. One run on the server for each tree.** Use `paths-ignore` for files no check reads, a guard that skips a tree or sha that already passed, no runs for drafts, and mark a pull request ready once.

## 3. Parallel work

- **C5. Measure the balance before you tune it.** Compare the run time with CPU seconds divided by slots. Less than about 5% apart: balancing is done, and only less work or more real cores help. Take the baseline in the
  same run, and write down what else the machine was doing.
- **C6. As many slots as free real cores**, not threads. Twelve shards plus six other jobs on eight cores ran slower than eight would.
- **C7. Split a script when it alone sets the total time**, and only when its tests share no setup.
- **C8. Two heavy timed runs never share a machine**: the land's local run, a long browser or soak test in another worktree, the runner's own job. A timed check under shared load measures the load. Run them one after another, or wait until
  the runner is idle. Parallel jobs each get their own output folder, temp names and lock files, not only their own port.

## 4. Deadlines and order

- **C9. Every step and every job has a deadline from measured time, never 0.** At least three times the time measured on a quiet machine. It stops the whole process tree and names the job that hung; without one, a single hung job held its slot for
  about five hours. When it is hit, print the measured time beside the limit. If steps are bundled into one, the deadline covers the bundle, so pass each workflow step as its own step (`ci_stamp.py` allows 2700 s a step
  unless `--step-timeout` says otherwise).
- **C10. Cheap checks first** (lint, guards, small harnesses), the long suite last. A two-minute check that goes red at minute 44 wasted 42 minutes.
- **C11. Write down how long every step took**, and list each step past twice its estimate. The next cut is then measured and not guessed.

## 5. What runs when

- **C12. Test in levels.** For a piece of work, a fast set chosen from the lines it changed, with a time goal. The full set runs once, at the land. A change to rules, defaults or a control users see also runs the
  end-to-end suite once, at its end.
- **C13. Do not lean on a nightly run that may not exist.** Decide it for each land: a change to core logic or a simulation runs the full set (all fixed seeds, where there are any); a change to display or documents only runs the
  gate set; a build that people will test runs the full set. Write in the stamp which set ran.
- **C14. Keep the table of durations fresh** from green runs. A stale table packs shards badly and sets wrong deadlines.
- **C15. A repo's full check fails only for what the branch did.** A newer state of another repo is printed as news, with an owner, and fails only in the check before a deploy or release. The one command that runs all checks answers `--help` and refuses
  an argument it does not know without starting a check. Before you try one you do not know, read its source.

## 6. The runner

- **C16. In a private repo, a heavy suite runs on your own runner, not on a hosted one.** A small hosted machine can take hours for it. **Never attach your own runner to a public repo:** a pull request from a stranger would
  run its code on your machine. There, run the heavy suite locally before the push, or split it over hosted runners. If your runner has another system than your computer, it also finds what the local run cannot, so neither replaces
  the other. Splitting a Godot suite, and proof that each part ran: godotsmith's `references/test-tiers.md`, when it is installed.

## 7. Caches and slow browser suites

- **C17. Cache by content** (engine, imported assets, packages), with a key made from the content's hash and never from the date.
- **C18. A slow browser suite runs in parallel browser contexts and waits for conditions, not for a fixed time.** Say how the cut will be read: the step's time before and after, on a quiet machine.

## 8. What speed may not do

- **C19. Speed never lowers the bar.** No test dropped, no seed or run length cut, no `continue-on-error` to save time. A cut that changes which tests a land runs needs the owner's ruling, written down with its date. A request for speed that
  names a test to drop is not yet that ruling: decline it, offer the cuts that keep the verdict, and ask for the ruling as a question of its own.
