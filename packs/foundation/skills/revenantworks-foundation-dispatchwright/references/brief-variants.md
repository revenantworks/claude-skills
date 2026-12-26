# Brief variants and controller duties

`unit-brief-template.md` holds what binds every unit. This file holds the rest, by section. On a
dispatch, read the three controller sections and copy into each brief the variant that matches the
unit's job; leave the others out.

## Contents

- Variant: design and prep — a unit that writes a design, or a brief ahead of a ruling
- Variant: build — a unit that writes code, a switch or the run's own tools
- Variant: fix — a fix round, or a unit that sorts failing tests
- Variant: review, verify and measure — a reviewer, a verifier, an eval run or a measurement
- Variant: research — a unit that reads sources, gathers state or takes pictures
- Variant: join — the rows that check, merge and re-pin a wave
- Variant: split, rename and retire — a unit that moves, renames or removes something others read
- Controller: before the launch — every dispatch
- Controller: while units run — every dispatch
- Controller: join and close-out — every join, land and cleanup

## Variant: design and prep

- **Design brief** (observation 0094): two tables in the head — **notes absorbed** (each owner
  note and where the design answers it) and **findings absorbed** (each prior finding id and its
  answer). Say whether an addendum may add a task, and who owns that task's budget.
- **Sources in order** (observation 0460), for design and brief-writing units: name the decision
  log as the governing input and the research or design docs as background. The output carries a
  **sources disagree** section listing each conflict and the dated ruling that wins it; an owner
  ruling replaces a research proposal from the day it is made.
- **Prep brief ahead of a ruling** (observation 0260): ask the open owner questions this brief
  depends on before writing it, one at a time. With the user away, the dependent sections are
  marked conditional and each non-recommended option carries its count delta (tests, files,
  rows), so the chain re-joins at once whichever option the user picks.
- **Design amendment** (observation 0262): a **breaks** list — each base test whose expectation
  the amendment changes, and whether its re-pin is pre-authorised — plus every new save key.
- **Design review** (observations 0098, 0119): re-measure by name, never by reading the design's
  prose — conservation claims, worst-case strings built from the stated bounds, lattice and
  ordering invariants. Every "never" or "always" claim carries its horizon and one named probe.
  Ask for measured invariants, a naive-versus-chosen trace for the central change, and a control
  run before anyone predicts that a figure "won't move". **At design close** (observation 0103),
  re-read every always / never / only sentence and every tool assertion about generated content
  against the loop's landing order, not the base, and say what each asserts under each order: a
  pin inside a tool ("seed N has no outcrop") dies when a later row replaces the generator.

## Variant: build

- **Narrow while building, wide once** (observation 0422 and a long game build's unit reports): a
  build brief tells the unit to run only the test scripts it touched while it works, and to confirm
  each narrowed run by its own script count. For GUT the brief names a command, not flags
  (godotsmith's `godot_check.py --one <file>`, observation 0972): with a config file that names
  directories, `-gtest=` without `-gconfig=` runs the whole suite at 26-45 minutes, and at least
  fifteen unit reports re-learned this. The full suite runs once, at the end of the unit, or once at the
  join of a stack. **Where the repo has test tiers** (godotsmith `test-tiers.md`), the unit ends on
  the build tier (its tool and command named here), the join runs the join tier on the merged head,
  and the full gate belongs to the checkpoint or the land, never to a build unit (one exception: the
  end-to-end run in the template's Verification list). The brief names what the build tier leaves to
  the later tiers. The unit never edits the files that hold suite counts or status (the CI script's
  count literals, a status doc, a suite history): it reports count deltas and the controller sets
  them at the land. Two units that both edit those lines conflict at every join.
- **Sim build brief** (observation 0268): phase bounds and windows are computed from the calendar
  constants read at the base this brief lands on, never written as literals from a design that
  assumes a later flip. Every new save key passes a re-derivable check first — a value that
  re-derives from (seed, id, day) is not saved. A gate added to a shared function names the one
  helper that earlier tick-pinned tests route through, so the next gate is a one-place edit; where
  no helper exists yet, the brief creates it.
- **Default flip or state-shape change brief** (observations 0755, 0762). Two lines. (1) *Pins:* a
  hash or golden file that covers the changed state moves from shape alone, so "pins may move"
  proves nothing. The unit normalises the base state to the new shape (strips the removed field,
  adds the new default), hashes it, and shows it equals the new pins; a move that compare does not
  explain is a play change and needs its own ruling. (2) *Teardowns:* before the flip, grep every
  `after_each` and teardown for a literal write of the flipped switch and restore it from the
  registry's default instead (godotsmith `gut-traps.md` section 3). Run each touched file alone and
  in suite order: about 20 files reset a switch to its old default, so every test after the first
  ran with the new rule off.
- **A perf line names its window** (observation 0379): a brief that says a cost runs "only at
  night" or "only after day N" names the tick window the perf run must cover, and asks for the
  base and tree end-of-window state hashes. Equal hashes mean the changed path never ran in that
  window and the A/B measured nothing.
- **A pin-moving unit in a stack** (observation 0432): the brief requires an `*_OFF` control
  that returns the base pins on every row, a table of the rows the unit moves (old -> new,
  marked "not re-pinned" when the join does the re-pin), and the control-on run as its proof.
  The pin round itself belongs to the join row (below).
- **A brief that adds an environment switch or a short-run mode** (observation 0553) lists every
  launcher in the tree that builds a child's environment (grep for the inherited environment near
  the engine launch) and gives each one a line: sets it, clears it, or refuses it. Every tool
  that gives a gate verdict refuses a switch that makes a check cheaper by checking less. A fresh
  review found a re-pin, a nightly, a bisect and a CI walk that would have run short and printed
  green.
- **Run-tool unit** (a unit that changes the run's own tools: slot runner, re-pin, gate;
  observations 0481, 0503, 0582). List each tool's live rig probes (land flag, long-check flag,
  slot registry, running engines) in one place, and have the test base stub all of them by
  default; a test opts in to a real one only on a scratch copy. A tool test must not read the
  rig it runs on. For a test of a wait, stub the poll sleep to raise, so the old code fails at
  once instead of hanging. A tool that cannot make progress fails fast: it reads the land flag
  before it starts and exits with a distinct code naming the holder and its expected end. A
  resumable runner keys every cached job on the content of every input the job loads, refuses
  reuse when the worktree head or dirty set differs from the recorded one, and treats "nothing
  to write" after a source change as a signal to re-verify, never a success; until it does, the
  controller passes a fresh state directory each round.
- **Owner step sheet** (observation 1018): a page of steps for the owner is the last writer unit of
  its wave, and its `blocked_by` names every unit that changes what the sheet describes. Its brief
  asks three proofs: every command on it ran once on a scratch copy (what is only read instead:
  `unit-review.md`, stage 2); every step is one only the owner can do; every number was checked
  against the check that enforces it.

## Variant: fix

- **Fix round** (observation 0108): when the fix must also avoid X, print the naive fix's trace
  showing X and the chosen fix's trace without it. A fix claim carried over from another unit's
  report is a hypothesis: write the test that would show it, run it, then fix. One such note had
  the failure direction backwards, and one hook test settled it.
- **Failure-sort brief** (observation 0763; a unit that sorts failing tests into re-pin, hold at
  the old value, re-measure, or bug). Bug is the default; each cheaper bucket needs a written
  reason. A hold names why the test's subject exists only under the old rule, and is never used for
  an assert labelled control or a shipped output that reads empty. The return lists every hold with
  its reason. Units took the cheap bucket for two possible bugs, and only the join review saw it.

## Variant: review, verify and measure

- **Verifier** (observations 0199, 0200). Step 1: diff the gate definitions, base figures and
  start conditions against HEAD; any change means the bars are re-derived before the build is
  judged. Owner fidelity: a "superseded" on an owner ruling cites the user entry that superseded
  it; a reversal says it is one; quote only what the record quotes.
- **Adversarial verifier** (observation 0333): standard for any change that touches a safety
  check, a suppression or an allowlist, run read-only in a fresh context after the author's own
  tests pass. Its brief lists the defect classes to hunt — edge inputs (absent, null, empty,
  zero), ways a fail could grade as pass, contradictions between prompt and code, entries that
  never expire or match too loosely, and leftover readers of a removed value — and asks for a
  concrete failing input per finding. A removed value gets a test per reachable consumer, found
  by grepping its name, not only its producer.
- **Review of a tool that redacts or cleans.** The review brief carries these seven cases (0799):
  1. Plant a value in every part of the file format and search the finished copy, not only the
     visible text.
  2. Name the programs that open a forbidden file by default, and the setting that stops them.
  3. A script that renames gets a resume table (state after each step, what a second run does)
     before review.
  4. Time tests use many ordinary findings, not only long hostile lines.
  5. A "nothing found" branch asks for the number of findings, and the review asks what is
     returned when the writer refuses.
  6. A repair that adds a separator before matching is tested with every pattern that allows that
     separator inside a value.
  7. A probe plants two of everything, and covers the case where the only occurrence is the hard
     one.

  Plant test data through a path the guard does not watch; going past a hook to plant it switches
  the guard off for the rehearsal.
- **Eval run in a unit** (observation 0216): run only the cases the suite marks `Surface:
  headless` (an unmarked case counts as headless). Interactive and cloud cases are listed by id
  in the return, and the controller records them in the ledger as one controller-session batch
  with an owner; a unit never reports them NOT RUN as owed with no owner.
- **Measurement row:** the brief names every "not measured yet" line its result closes (in a
  skill, a registry row or a report), and the unit replaces each one with the figure and its
  conditions. Otherwise the line goes stale the day the measurement lands.
- **Blind comparison (two arms):** one fresh extractor per arm, each in its own context, and the
  answer key opened only after both arms are written. Two arms run in one context are not blind:
  the second has already seen the material.

## Variant: research

- **Research brief** (observation 0265): grep the spec for every proposed name and quote the spec
  event behind any rule. A rule with no spec event is an owner question, not a finding.
  **Evidence grades are defined by the act that earns them, in the brief's first version**
  (observation 0698): the top grade needs a fetched page with the figure read there, or a
  repository or registry API read; a search summary alone never earns it, and a fetch summary is
  itself a second reader (researchscribe `verification.md` section 4, `research-mode.md` section
  5). Name the downgrade path
  for a primary the fetch tool refuses, and one topic per search query. A grade defined by
  outcome ("verified") was applied differently by each unit of one run until the controller
  corrected it after the first wave.
- **Gather brief** (observation 1011): it asks "does the workflow run this step at all" before "what
  was its last result".
- **Capture brief** (observation 1011): a unit that returns pictures writes one caption line per
  picture in its report.

## Variant: join

- **Join-check row** (observation 0263): after a wave of parallel briefs, one row greps the shared
  literals and symbols, the writers and readers of each saved field, the pin chains, any ruling
  made after the briefs, and the counts — before the first build launches. Registry or routing
  rows that fix rounds propose are re-derived by script against the live files before they land
  (each seam's cold-listing cell against both descriptions). The join check also counts each
  brief's stated test delta against its numbered test list, every row from the first (observation
  0339), and checks every cited base by ancestry (observation 0338).
- **Wave join** (observations 0533, 0552): after the merges, one check of the **merged head**
  before the wave is called green; units green alone hid three merge-only reds in three waves (a
  copied constant, a queued notice, a changed tick length), each a test reading a symbol another
  unit changed. A join that re-points older control rows at a new stack helper deletes, in the
  same commit, every row whose setup and pin table now equal a stack row's, naming the covering
  row (godotsmith `test-tiers.md` section 8: 56 of 95 rows, 45% of one suite, were such copies).
  **Per merge** (observations 0480, 0527, 0479, 0507): run the scripts that cover the files the
  merge changed (the repo's test selector over that merge's diff), not only the conflicted ones.
  When a merged branch appends to an enum or table, grep the test tree for size-relative and
  absolute pins on it (`size() - N` and `size() == N`) and run those scripts too: such a pin
  sat red through two joins on no script list. Attribute a red from its printed lines, one
  switch at a time; a test name that failed in a sibling check is a lead, not a cause. Where the
  repo selects test rows by tracing helpers, run the selector read-only for each new switch
  before the gate file, and stop when one switch selects more than about a third of the rows:
  a one-switch helper called from a stack helper once selected 72 rows instead of 8.
  **A union resolution in a source file lists duplicate function names before the run**
  (observation 0486; godotsmith `gut-traps.md` section 3): two sides that each added an
  `after_each` left two, the script failed to parse, and GUT dropped it with lint green. A
  duplicate fails the chain; it is never a printed note. **A row that changes UI text length, a
  font size or a fold width puts the fit checks (the HUD check, the fit test at every size) on
  the join's list at the merged head** (observation 0504): one row lengthened words and another
  tightened fold widths, each passed on its own base, and the union overflowed by 9 px.
- **Pin-arc join row** (observation 0432): the last row of an arc of pin-moving units, run after
  the units are reviewed. It merges the current main, measures every pin row with all controls
  off, writes the old -> new table per row and the "moved alone by" column from one run per
  control, checks that all controls on returns the base on every row, then re-pins once,
  measures the second platform once in the CI image, and lands once (one push, one CI run). It
  stops without re-pinning when any row stays moved with all controls on: the controls are
  incomplete, and that is a finding for the unit that owns the control, not a table to fill by
  hand. Its brief cites godotsmith `determinism-and-state.md` section 3a. Rows that move no pins
  (view lanes, tooling) are not in the arc and land when ready.

## Variant: split, rename and retire

- **Split or rename brief** (observation 0555): the unit greps the whole repo, source included,
  for the old path, class, uid and reflection on it before the move, repoints every hit in the
  same unit, and plants a violation in a moved part to prove each source scan still fails
  (slicesmith `slice-and-test.md`, Splits, moves and renames). A grep of `tests/` and `tools/`
  alone missed a runtime lookup in `src/`.
- **Path-moving row** (observation 0363): a row that deletes, moves or renames a path a live
  scheduled job reads (a routine prompt, a CI job, a cron script) is `blocked_by` the row that moves
  the schedule off that path. Its brief says "hold the branch: do not merge until <schedule row> is
  verified". A green CI on the move proves nothing about the next scheduled fire.
- **Rename or retirement sweep** (observation 0397): two passes. First, a filter that keeps
  record lines (`retired`, `folded`, `renamed`, `from the`, `was`), which must carry the old name.
  Second, one line per successor on whether its mechanism matches the retired tool's; where it
  does not, the unit rewrites the sentence, never swaps the word. Renaming a tool is not renaming
  what it does: a word swap once nearly said a successor kept its definitions where it does not.
- **Retirement brief** (observation 0557): the proof list names, beside the rows that remain,
  every other switch whose only rows the retirement drops and every hook, helper and arm keyed
  on the retired switch (manual controls no CI runs included), each with a new row, a
  re-measure or its own ruling (godotsmith `test-tiers.md` section 9). A retirement whose proof
  was all green left three switches unproven.

## Controller: before the launch

- **Sizing.** One step per unit when the step runs over 90 seconds or looks at pictures. A new
  screen part is one commit in its own unit; review findings get their own row. Every correction
  goes into the spec before dispatch. A mid-run addition gets a new cap computed from its work. A
  unit that must deliver a data file names "first file by call 45". A visual pass adds its picture
  calls to the cap. (0774)
- **Call cap.** Size a UI unit with three or more parts plus docs at about 150 calls, or split it
  into one unit per part. (0809)
- **Preflight.** Before dispatch the controller runs once each command the brief names (the test
  command, the stamp, any docker or network call) and resolves once each path (the worktree, the
  folder to write). The brief says which are known to pass. It gives a release or CI script as the
  tool (PowerShell or Bash) and the exact line that was proven, and says who runs a block the unit
  may only parse. A review whose job is to break guards gets a clone with its packages installed and
  permitted. (0775, 0895) Also by command, never from a report:
  - each file, count and limit the brief quotes, and the asserts that pin the behaviour being changed;
  - one trial write to the run folder and to each `files_allowed` path, from the session and surface
    the units will use, and each target file's own edit rule. If the run folder refuses it, start the
    ledger in a scratch folder, register its path (`ledger-schema.md`, Lookup order), and have
    the close-out name who carries it home. A folder behind a junction has two paths: the run's
    rules file and every brief name one, the path the write resolved to (1001);
  - the `permissions.deny` lists (user, project, project-local) that apply in the folder of the session
    that will land the run, read for a rule that matches the land's own `git push`, `git merge` or
    `gh pr merge`: the plan names a refusal before the first unit starts, and only the user lifts it;
  - one read as a read-only unit will make it: its brief names the Read tool on the working tree,
    never `git show <ref>:<path>`;
  - the repo's gates for a hook or skill change: the build step a new eval needs, size budgets, shared
    copies;
  - no item parked for the owner is in the brief, and a skipped item is struck from every brief
    written earlier;
  - when a schedule changes, every clone searched for what watches it;
  - for a delete that widens, an inventory of what is there, a dry run, and a refusal of any root
    inside a kept name;
  - for a whole-file swap, the checks that walk the old file, each counted in the unit's size;
  - what the unit's tools cannot read, see or hear.
- **One writer per file.** Each file has one writer, or the plan names the merge order. Say who may
  write in a "read-only" tree. Name the files that may close under a parallel review. Parallel
  designs share one contract page written first. The run folder is committed before a unit cites it.
  Before a worktree is removed, ask what its branch would lose. (0786)
- **One job per agent.** A second job gets a fresh agent, or the caps of both jobs added. After any
  reset, read the call count from the transcript, not from memory. A unit ending a first job writes
  a handover file for the second. (0788)
- **Briefs written ahead**: write the next unit's brief while the current unit runs (a
  read-only prep unit or the controller), so a finishing unit is followed at once by its
  successor. A brief written ahead goes stale: before launch, run a join check against the
  head the finished unit left (every named symbol by name, `file:line` cites as hints,
  test counts as deltas, bases by ancestry). A brief is not edited while its unit runs; a
  correction is written into the brief file and the unit is told to re-read it; the file wins over
  any prompt. **A run tip the controller
  adds to a live template or brief** (how to run, narrow or time something) is proven by one run
  on the rig first, with its output cited, or marked `untested` (observation 0484).
- **Tune on the tree that lands.** Before a tuning or scoring unit launches, the controller joins every
  rule branch it depends on into the unit's base, so its figure describes the tree that will land, not a
  scratch merge. A brief never asks a unit to merge; joins stay the controller's. (0828)
- **Nobody to answer.** A "waiting for permission" note from a unit while nobody is there means that
  unit is dead: stop it and dispatch it again now, not at the next tick. The plan checks setup steps
  (a dependency install, a toolchain) against the permission layer as well as the commands, and puts
  the owner's install step on the plan before launch. (0803)
- **Pushing self-tests.** A self-test of a script that also pushes is shaped in the plan (#0705):
  the guards go in a push-free module the self-test imports and the push stays a literal line in its
  own file, or the self-test goes to the owner up front. A split made after the push gate refuses
  reads as evasion.
- **Load probe.** The controller runs it, never the unit: a brief that assumes an idle machine
  carries the verdict of the quiet-machine check with its time (`meters.md`, Liveness: a refused or
  empty answer is a failed check). If the user reports other work, ask before any heavy local launch
  (#0193, #1017).
- **Link a shared dependency folder on Windows with a junction, and read it back** (observation
  0748): `New-Item -ItemType Junction -Path <wt>/node_modules -Target <main>/node_modules`, then
  `(Get-Item <wt>/node_modules -Force).LinkType` reads `Junction`. Git Bash `ln -s` exits 0 and
  copies the whole folder.

## Controller: while units run

- **Status is not a stop.** Read a unit's liveness from its worktree first (files touched, logs, a
  running stamp's log), never from an empty background output file. A status question to a unit says
  "status only, keep working". Before the controller stamps a unit's tree, it confirms the unit's
  own stamp is not running: two stamps in one tree share one log. The answer is the stamp lock,
  `<git dir>/gatewarden/stamp.lock`: while its pid lives the unit's stamp runs, and gatewarden's
  ci_stamp refuses a second run there anyway. (0804, 0816)
- **A denial binds the controller too.** Never hand a refused check to the next unit in another
  shape. A report that names a ruled-out route makes its row `unverified`. (0852, 0877)
- **Believe no "I did no work" hand-back before `git status` and `git log` in its worktree**
  (observations 0757, 0767). Save what is there as a WIP commit, then launch the finishing unit on
  that head.
- **A unit that handed back has nothing running** (observation 0747): stop what it left before
  another unit uses that worktree.

## Controller: join and close-out

- **Join.** The join copies each unit's CALL lines into the ledger, so the next plan sizes from
  measured counts. (0786)
- **Live steps.** A row whose output includes a live change (a scheduled task, a deploy, a setting
  outside the repo) lists `live_steps` in its notes, each with its read-back. The row never closes
  done or verified before every read-back is in, and the regular status pass lists such rows. No
  new status value is needed. (0807)
- **No live OS state from tests.** Before the land, the controller searches the unit's diff for
  `Register-ScheduledTask`, `Set-ScheduledTask` and `schtasks` `/create`, `/change` or `/delete`,
  and holds the land on a hit outside a fake. Where gatewarden's hooks are installed,
  `work_guard.live_task` refuses those calls from a worktree, and a register script refuses while
  `GATEWARDEN_TEST_RUN` is set (ci_stamp sets it for every step). (0808)
- **Removing worktrees at close-out** (observations 0742, 1014). List first, remove second. Per
  worktree: its branch is proven landed and `git status --porcelain` is empty, else keep it and say
  why. After a fetch the proof is `git merge-base --is-ancestor <tip> origin/main` (or the run's
  integration branch) with exit code 0. For a tip that is no ancestor (exit code 1), list
  `git log origin/main..<tip>` and judge each commit: one whose change is not on main keeps the branch.
  Any other exit code, of either command, measured nothing and keeps it too. Never `git cherry` alone:
  it skips merge commits, so an empty answer for a merge tip proves nothing. Untracked files worth
  keeping are copied out and their hashes compared; the brief names who deletes the originals, with that exact list. Without that name
  the unit leaves the worktree and says so: `git worktree remove` refuses while they stand there. Then
  find every junction inside it with `Get-ChildItem <wt> -Recurse -Force
  -Attributes ReparsePoint` (PowerShell 7, which does not walk into links), unlink each with a call
  that cannot recurse (`(Get-Item <link> -Force).Delete()`), and run the search again until it
  prints nothing. Then `git worktree remove`, then `git branch -d`; a branch that it
  refuses (landed under other shas) stays and is named, and `-D` needs the user's word. Ignored
  content does not make a tree dirty, so a remove that followed a `node_modules` junction would
  empty the shared folder for every tree. End by checking that the shared folder still resolves.
- **Worktree removal.** Remove a worktree with `python scripts/worktree_remove.py <worktree>` (dry
  run: lists each link and its target), then `--apply`: it unlinks every junction with a call that
  cannot recurse, searches again, refuses while a link is left, then runs `git worktree remove` and
  checks each target still resolves. It refuses the main worktree and a dirty tree. A link that points
  at a checkout is named: that shape can delete another tree's `.git` file. Touch only the worktrees
  the cleanup list names. (0802)
