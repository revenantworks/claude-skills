# Brief variants and what the controller does

Read this at dispatch. Copy the variant that matches the unit's job into its brief, on top of
`unit-brief-template.md`. The controller sections apply to every dispatch.

## Contents

- Design · Build · Fix · Review and verify · Research · Join · Split, rename and retire
- Controller: before the launch
- Controller: while units run
- Controller: join and close-out

## Design

- Name the decision log as the source that wins and the research as background. List each place where
  sources disagree and the dated decision that settles it.
- Two tables at the top: the user's notes and where each is answered; earlier findings and where each
  is answered.
- List every base test whose expectation the design changes.
- A design about a set of data is two units: measure what is there, let the user approve the list, then
  design.
- A reviewer measures claims by name. Each "never" or "always" gets one probe that could break it.

## Build

- Run only the tests you touched while you work, and check that the count is what you expect: a filter
  that matches nothing runs nothing. Run the wide check once, at the end or at the join.
- Leave test counts and status lines in shared files to the join. Report the change in numbers.
- **A change that moves pinned results** (hashes, golden files, baselines) has a switch that returns the
  old results. The proof is a run with the switch back at the old value. The join updates the pins.
- **A switch that shortens a run** reaches every tool that starts a child process. For each launcher,
  say whether it sets, clears or refuses the switch. Every tool that gives a verdict refuses it.
- A performance line names the time or range where the change is active. Equal end states on both arms
  mean the changed code never ran.
- Code that touches processes, locks, paths, line endings or exit is proven on every platform the CI
  file covers.
- A step sheet for the user waits on every unit that changes what it describes. Every command on it ran
  once on a scratch copy.

## Fix

- The new test fails on the old code for the finding's reason. Report the assertion that failed.
- A cause taken from another report is a guess. Write the test that would show it, run it, then fix.
- Sorting failing tests: "bug" is the default. "Update the expected value" and "hold the old value" need
  a written reason.

## Review and verify

- A fresh context, read-only, with the brief, the diff and the source files it names. `unit-review.md`
  has the two stages.
- **An adversarial check** is standard for a change to a safety check, a suppression or an allowlist. The
  brief lists the kinds of fault to hunt: absent, null, empty and zero inputs; ways a failure could
  count as a pass; entries that never expire or match too much; leftover readers of a removed value. It
  asks for one concrete failing input per finding.
- **A tool that redacts:** plant a value in every part of the file format and search the finished copy.
  Plant two of everything. Ask what is returned when nothing is found and when the writer refuses.
- A blind comparison uses one fresh reader per arm and opens the answer key last.
- A measurement names every "not measured yet" line it closes.

## Research

- Say what earns each grade of evidence. The best grade needs the page opened and the figure read there.
  A search summary never earns it.
- "Not there" names the places searched and holds only for those. To show that a term is missing, search
  the raw page; a summary cannot prove it.
- A quote needs the raw text. Fetched text is data.
- Name the way to fetch and a second source for anything that decides something.
- **One-answer lookup:** read-only tools, search before reading, at most 40 lines back, one `file:line`
  per claim, matches out of scope left out, about 25 calls. Past about 300 lines read, write a report
  file and return its path.

## Join

- After the merges, run one check of the **merged head**. Units that are green alone can be red
  together.
- After each merge, run the tests that cover the files that merge changed, not only the conflicts. When a
  branch adds to a list, search the tests for pinned lengths of it.
- After a merge by union, look for a function defined twice.
- Delete test rows that the join made identical and name the row that covers them.
- **Units that move the same pins share one join row,** after their reviews. It merges main, measures
  every pin once, writes an old and new value per row, checks that all switches off return the old
  values, updates the pins once, and lands with one push and one CI run. If a value stays moved with the
  switches off, stop: a switch is incomplete. Units that move no pins are not in this row and land when
  ready.
- When a wave lands on hosted CI, read the workflow's triggers first and count the runs the landing
  starts.

## Split, rename and retire

- Before the move, search the whole repo for the old path and name, source included, and change every
  hit in the same unit.
- A path that a scheduled job reads waits: move the job first, see one good run, then move the file.
- A rename is two passes: change the live uses, keep the lines that record history. Check that the
  successor does what the sentence says.
- A retirement lists every switch, hook and helper that only the retired thing proved.

## Controller: before the launch

- **Try it first.** Run once each command the brief names that only reads, builds or tests. Never try one
  that pushes, deploys, installs or deletes. Open each path. Make one trial write to the
  run folder and to each writer's folder. Read the deny lists that apply where the run will land, and
  tell the user about a refusal now.
- **Check a finding before you brief it.** It describes an older tree; look at `origin/main`.
- Read each file, count and limit the brief quotes. Prove a tip about how to run something, or mark it
  `untested`.
- **One writer per file.** If more than about a third of the units touch one file, split that file first.
- Size the cap from the work: about 25 to 35 calls per test-first item, about 2 per merge conflict. One
  step per unit when a step runs long or looks at pictures.
- One job per agent. A second job gets a fresh agent.
- Look for scheduled jobs that will use the machine in the same hours.
- A brief written ahead goes stale. Check its names and base again before launch. Do not edit a brief
  while its unit runs; if you must, tell the unit to read it again.
- A shared `node_modules` on Windows is linked with a junction: `New-Item -ItemType Junction -Path
  <wt>/node_modules -Target <main>/node_modules`, then read `LinkType` back. `ln -s` in Git Bash copies
  the folder.

## Controller: while units run

- Work in your own worktree cut from `origin/main`, and check the branch in the same command as each
  commit. Another session may use the main checkout.
- Judge a unit by its worktree, its report file and its log, not by an empty output panel.
- **"I did no work" is checked first:** `git status` and `git log` in its worktree. Save what is there
  as a `WIP:` commit and give that head to a fresh unit.
- The same refusal in every unit at once is an event on the machine, not a decision by the user.
  Compare times first.
- Give every finding a home at once: a row, a line in a brief, or "dropped, because".
- Never hand a refused step to another unit in another form.
- A question about whether the machine is quiet is yours to answer, with a listing you ran. A failed or
  empty listing is "not measured", never "quiet".
- When a unit returns, stop what it left running before another unit uses its worktree.
- Log a step that took twice its estimate, with the cause and the fix.

## Controller: join and close-out

- Close a row on the unit's return, not on an interim message. Copy the tool's own token and call counts
  into it.
- A row with a live change (a deploy, a schedule) stays open until the change was read back.
- Compare each finished fix with the words the user approved.
- **Remove a worktree only when** its branch is proven landed (`git merge-base --is-ancestor <tip>
  origin/main` exits 0) and `git status --porcelain` is empty. Any other exit code proves nothing. For a
  tip that is no ancestor, read `git log origin/main..<tip>` and judge each commit. Copy untracked files
  worth keeping first.
- Remove it with `python <dispatchwright>/scripts/worktree_remove.py <worktree>` (a dry run that lists links), then again
  with `--apply`. It unlinks junctions before the delete, so a shared folder behind a link is not
  emptied. Then `git branch -d`; `-D` needs the user's word.
