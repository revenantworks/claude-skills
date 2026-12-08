# CI guards — the assertion shapes, with worked bash

Loaded by **Entry — Guard**, and by **Entry — Check** step 4 to find the pinned counts. The bash here is for a GUT run under GitHub Actions; the
shapes are runner-agnostic, the commands are not.

## Contents

1. The full guard, annotated
2. Why the floor is bounded rather than exact
3. The honest-red pattern
4. Guard smells
5. What "green" means
6. Every script parses
7. What a green guard proves

---

## 1. The full guard, annotated

```yaml
      - name: Tests
        run: |
          set -o pipefail
          godot --headless -s addons/gut/gut_cmdln.gd \
            -gdir=res://tests -ginclude_subdirs -gexit 2>&1 | tee gut.log

          # (a) The engine's error markers, checked BEFORE any summary line.
          # A summary printed after a script error is a summary of a partial run.
          # Godot can log any of these and still exit 0. Benign lines are pinned
          # by exact text in ci/benign-errors.txt, each with a comment saying why.
          ERR='SCRIPT ERROR|Parse Error|Failed to load|Cannot open file|Resource file not found'
          if grep -E "$ERR" gut.log | grep -v -F -x -f ci/benign-errors.txt; then
            echo "engine errors (above)"; exit 1
          fi

          # (b) Exact, because this number moves rarely. It is the witness that does
          # not depend on the engine printing a marker: (a) catches most dropped
          # files, this catches the drop that printed nothing.
          grep -E '^\s*Scripts\s+43\s*$' gut.log || { echo "expected 43 scripts"; exit 1; }

          # (c) Floored, because a test total moves on nearly every commit.
          tests_line=$(grep -E '^\s*Tests\s+[0-9]+\s*$' gut.log)
          tests_count=$(echo "$tests_line" | grep -oE '[0-9]+')
          TESTS_FLOOR=411
          SLACK_MAX=10
          [ -n "$tests_count" ] || { echo "no Tests line in gut.log"; exit 1; }
          [ "$tests_count" -ge "$TESTS_FLOOR" ] \
            || { echo "expected >= $TESTS_FLOOR tests, got '$tests_line'"; exit 1; }

          # (d) The slack, printed on every green run and bounded. Without these
          # two lines the floor decays invisibly: a passing guard says "pass",
          # never "pass, with four to spare".
          slack=$(( tests_count - TESTS_FLOOR ))
          echo "tests=$tests_count floor=$TESTS_FLOOR slack=$slack"
          [ "$slack" -le "$SLACK_MAX" ] \
            || { echo "the floor is $slack behind the suite -- raise TESTS_FLOOR to $tests_count"; exit 1; }
```

Four things that are easy to get wrong:

- **`set -o pipefail` is load-bearing.** Without it, `godot ... | tee` returns `tee`'s
  status and a crashed runner passes the step.
- **The error grep runs first, and it greps the whole marker set.** Order is the rule, not a
  preference. `SCRIPT ERROR` alone misses a missing resource or an unopenable file, and
  Godot's exit code does not cover for it. The allow-list is exact lines, never a pattern:
  a broad exclusion hides the next real error of the same shape. An empty allow-list file
  must still exist, or `grep -f` fails the step for the wrong reason.
- **The `-n` check on `tests_count` is not paranoia.** If the summary format changes, the
  arithmetic comparison silently becomes a string test against empty and the guard stops
  guarding. Fail on the missing line instead.
- **Anchored patterns.** `^\s*Scripts\s+43\s*$` matches the summary row and not a passing
  mention of the word elsewhere in a 100 KB log.

## 2. Why the floor is bounded rather than exact

Both assertions in the same step are written at the same time against the same run for the
same purpose, and they decay at completely different rates.

| | Exact assert | Bare floor |
|---|---|---|
| Can go stale silently | no | **yes** |
| Maintenance moment | every change, enforced by a red build | none |
| Cost of a real change | edit one number | nothing, so nobody edits it |
| Failure it leaves open | none | anything inside the margin |

Making the test count exact too is the tempting wrong fix: a total that legitimately moves
on nearly every commit turns every real change into a two-line change, and trains people to
edit the number without reading it. Bounding the slack keeps the floor cheap and gives it
the one property it lacked — it now fails when it falls behind, and names the number to
raise it to.

Pick `SLACK_MAX` from how fast the suite grows. Ten is right for a suite adding a few tests
a week; smaller for a stable one.

**A floor lets the documented figure lag, so an exact check never takes it as its baseline**
(observation 0697). Where a pull request may add tests without moving the floor or the doc's
count line, the expected total for an exact check (a land walk, a count sync) comes from the
tree at its base: a static count of test functions (`git grep -c '^func test_' <base> --
tests/`) or a baseline run, never the doc line or a remembered number. Run that count first,
before anything long: a 103-minute walk once ran green on both platforms and failed on its
last line, 6811 against an expected 6809 taken from a doc that lagged main by two. A tool
that takes an expected total compares it with the static count at start and exits at once on
a mismatch, naming both figures.

## 3. The honest-red pattern

A check that fails because the game genuinely fails is information. Keep it running and
keep it visible — and **assert how it fails, not only that it does.** A bare
`continue-on-error` tolerates any failure. When the failure changes shape (the harness now
dies before it reaches the measurement it is named for) the log still prints the same
"failed, continuing" line, and everyone matches it against the documented reason.

```yaml
      # Known red, pending the user's ruling on <decision id>: the harness fails
      # its own survival bar. Remove this wrapper when that ruling closes.
      - name: Survival year (known red)
        run: |
          set +e
          godot --headless -s tools/check_survival.gd > survival.log 2>&1
          code=$?
          set -e
          cat survival.log
          if [ "$code" -eq 0 ]; then
            echo "known-red check PASSED: retire the wrapper and make it a gate"; exit 1
          fi
          grep -F 'heads below MIN_HEADS' survival.log \
            || { echo "known-red check failed for an unexpected reason"; exit 1; }
```

The step is now a real guard: it fails when the pinned fragment is absent **or** when the
check starts passing, and stays green only while the failure is the documented one. The
comment carries what the tolerance costs: **which ruling it waits on, and the condition that
removes it.** A tolerance with no comment becomes permanent, and a permanent one is the same
as deleting the check with extra steps. The same holds for every other way of turning a
failure into a note: a skipped test, a quarantined case, an expected-failure marker, a
known-issue line in a status file. Each carries the failure's signature, not just its
existence. A local-CI runner fails on any skip not in its reviewed list; adding that gate
finds old silent skips on its first run, and a skip guarded on a tracked file's presence
skips in every clone, hosted CI included (#0490; gatewarden's ci_stamp holds the stamp side).

A design that depends on a measurement names the harness by **file and function**, never by
a label ("the tool policy"). When that harness goes known red, the design's measurement row
is flagged in the same commit.

Never soften the bar itself. A survival floor lowered until the check passes is not a check.

## 4. Guard smells

- **A guard that can fail three ways with one message.** Diagnosing it costs more than it
  saves. One guard, one reason.
- **An expected number with no comment saying where it came from.** The next person cannot
  tell a deliberate bar from a stale one, so they raise it to match the failure.
- **A number in the guard, in a doc, and in a handoff, with nothing reconciling them.**
  Pick one home; have the others quote it and name the source.
- **A guard that only runs on one branch.** It is not a guard, it is a preference.
- **A step that reports a figure it did not compute.** If the step prints a frame rate it
  read from another job's summary, it is repeating a claim, not making one.
- **Known red with no signature.** A `continue-on-error` (or skip, or quarantine) that does
  not grep for its expected failure fragment. Section 3.
- **A guard narrower than its name.** A check called "no one starves" that only tests the
  first day. The failure message names its actual subject (what was checked, over which
  population, at which tick), and a design that cites the guard quotes its assert line,
  not its name.
- **Pins over a dead state.** A set of pinned values taken at checkpoints that are all the
  same state (everyone is dead by the first one, the store is empty at all three) collapses
  silently: every later change "keeps" the pins. Assert the checkpoints are distinguishable
  (`assert_ne(mid, final)`, a precondition such as heads > 0 at each one), and pair every
  "over all X" invariant with a positive control that X was actually exercised.
- **A source scan that names its files** (observation 0555). A test that reads a script's source
  for a forbidden call, or a guard that walks a hand-kept list of files, checks those files, not
  the feature. When the code moves (a split, a new file), the scan stays green over code it no
  longer reads. GDScript's `get_script_constant_map()` holds only that script's own constants,
  not inherited ones, so a lookup by constant goes blind the same way. Glob the directories,
  assert how many files the scan read and name them, walk the base-script chain for constants,
  and plant one violation in a moved or new file to prove the scan still fails. In one split of
  a 7,300-line script into seven, four tests and one runtime lookup outside `tests/` went blind
  while every run stayed green.
- **A short-run mode a gate tool inherits** (observation 0553). A switch that makes a check
  cheaper by checking less is refused by every tool that gives a gate verdict, not cleared by the
  one tool that sets it. `test-tiers.md` section 7.
- **A lint or parse step with a folder list.** A helper script outside the list can stay broken
  across many commits, each unit calling the error older than its own change. Section 6.
- **A toolchain fetch with no retry** (observation 0639). The engine download (and any other
  network fetch in an install step) carries a bounded retry before its checksum check:
  `curl -fL --retry 4 --retry-delay 5 --connect-timeout 20 -o godot.zip <url>` (curl's
  `--retry` covers timeouts and 408, 429 and 5xx). The retry sits before the integrity check,
  never in place of it. One HTTP 504 from the release host once failed a main run in 9 s,
  before any check ran. When two reds arrive together, read each run's log on its own before
  naming one cause.
- **A per-platform fixture changed on one platform only** (observation 0668). A check that
  reads `*_linux.txt` on CI and `*_windows.txt` on the rig holds a pair. A commit that re-takes
  one side re-takes the other or names it as owed, and a guard (CI or pre-push) fails when one
  side of a pair changes alone. Twenty-two pull requests once landed on Linux CI alone: three
  re-took only the Linux HUD dumps, the Windows walk on main stayed red for days, and nobody saw
  it until a land needed that walk. A platform whose only verdict is a step some lands skip
  rots silently.

## 5. What "green" means

**Green means every step the CI file runs, and the list of those steps is read from the
workflow file — never from a document that describes it.** A brief, a README, a CLAUDE.md or
a reviewer's checklist is a copy of the verification contract, and a copy drifts the moment
the contract grows a step. In one real project the workflow gained a lint step; every brief
written afterwards restated the older list, three review rounds reported green on every check
they had been told about — and they were green, for the checks named — while two pushes sat
red on lint alone over thirty findings in a single new test file. Nobody ran the linter
because nobody was told to, and the reviewer was reading the same list as the implementer, so
the gap was invisible from inside the work.

So: derive the checklist by opening `.github/workflows/ci.yml` (or the runner's equivalent)
at the moment the checklist is written, name that file in it, and quote each step's own
command rather than a paraphrase. A check nobody is told to run is a check nobody runs.

The consequences:

- **A push is verified by the remote run on that commit, not by a local pass.** A sha on
  `origin` says the work arrived, not that it is green.
- **The local CI is the push verdict only on the head that is pushed, and only through the
  stamp the push gate reads.** A full local run made bare, or before the land commit (counts,
  docs, CI literals), proves a head nobody pushes, and the gate sends it round again: write the
  land commit first, then run the suite once through the stamp (observation 0433).
- **A stamp that a run happened is not a result.** A verify hook that accepts a turn because
  a marker file is newer than the last edit records that something ran, not what it found.
  Verification is the recorded numbers (script, test and failure counts from a run on that
  commit); with none recorded, the check is UNMEASURED.
- **A red step hides every step after it.** While an early gate is red the later steps never
  execute, so their results are *unverified*, not passing. In one run that gap ran eight
  commits deep: the first CI run to reach the test step failed two tests that had been green
  locally on every one of them, for a reason no local run could have shown
  (`determinism-and-state.md` section 3). A red gate loses its own signal and the signal of
  everything downstream, and work that lands on a red base inherits an unknown — say so
  rather than calling it untested.
- **A change that removes a platform's pins lands through a branch.** When only the CI
  runner can produce one platform's pinned values, push the change to a branch first. Its
  CI run fails on exactly the expected tests; derive that platform's values from the log,
  commit them on the branch, and let the branch go green. `main` fast-forwards only to the
  green commit, so it never goes red. Landing on `main` and re-pinning afterwards spends the
  green base every later merge depends on.
- **A guard that skips a branch-tested sha works only with a fast-forward** (observation 0467).
  A CI file whose main job skips a sha that already has a green run saves the suite only when
  `main` moves to that same sha. A PR merge commit is a new sha, so the full suite runs again
  on `main`. Read the workflow's triggers, guards and dispatch paths before a land rule adds a
  run.
- **A check that compares a measured font width to a constant states the constant's platform**
  (observation 0509). Fonts measure differently on Linux and Windows: a HUD check equal on the
  Windows walk failed in the Linux CI job after hours of test jobs. Store the constant per
  platform or compare with a tolerance. A test that fakes the platform stubs the module's own
  `os` object, never the global `os.name`: patching it to `"nt"` built a `WindowsPath` on the
  Linux runner.
- **Code that talks to the operating system needs each CI platform's proof before the land**
  (observation 0447). `OS.is_process_running`, `OS.kill`, file locks, absolute paths, line
  endings and cleanup on quit behave differently across platforms: on Linux,
  `is_process_running` raises for a pid that is not the caller's child. A change touching any of
  them runs its tests on every platform the CI file runs (the local Linux container where one
  exists) before it lands; a Windows-only green is a one-platform verdict.
- **A local stand-in for a CI step owes that step's other commands** (observation 0565). A
  local walk that replaces a step with its own run (a sharded GUT run for the Tests step)
  proves only what it ran: a tool test on another line of the same step never ran, local read
  GREEN, and the branch failed four minutes in. The stand-in runs every other command line of
  the step as written and reports each, and its parity check fails on a step command it does
  not run.

---

## 6. Every script parses

A lint step covers the folders it names, and a suite drops a script it cannot parse, so a helper
outside both can stay broken with every check green. Parse every `.gd` file the repo holds:

```
python scripts/godot_check.py --project <repo root> --parse-all [--exclude "<path>=<reason>"]...
```

- **What it runs.** The headless import of each project that holds a script, nested projects
  included, then `godot --headless --path <project> --check-only -s res://<file>`, per file. Godot's
  own parser sees what a lint cannot, such as a private helper whose name matches a virtual of the
  engine class it extends (a signature mismatch, and the whole script fails to load). A failure is a
  nonzero exit or an error marker. One exception: an engine crash that names no error (a signal, or
  a Windows 0x8… / 0xC… status) is run once more and printed as a `note` line; a second crash fails.
  A note that names the same file in two runs is a finding, not load: its static initialiser may be
  the crash.
- **It runs some of the code.** `--check-only` runs no `_init` and no `_ready`, but static
  initialisers do run: a `static var x = _boom()` and a `static func _static_init()` both ran and
  exited 0 (Godot 4.7.2). So this is not a sandbox. Do not point it at code you would not run: in CI,
  a pull request's code from outside runs with whatever the job can reach, so give that job no
  secrets, or run the step only on a branch you trust.
- **It writes.** The import writes `.godot/`, a `.gd.uid` beside each script that lacks one, and
  `.import` files beside assets, in every project it finds. Run it on a clean checkout, so that what
  it wrote cannot mix with your own changes.
- **The positive control.** Before any file, Godot must reject a broken script and accept a valid
  one. Otherwise the run is NOT-RUN (exit 3): a check that cannot see a parse error proves nothing.
  Both go in a temp folder under `.godot/` and by `res://`, the route the real files take, and are
  removed after.
- **What fails the run, beyond a file that does not parse.** A folder it cannot read, a linked folder
  holding `.gd` files, a file with no `project.godot` at or above it, an exclusion that matches no
  file, a failed import, and finding nothing to parse. None of these reads as clean. An error marker in the import alone does not fail
  it: the per-file list says which script, and the Check entry judges the rest of the import.
- **What it reads.** Everything under `--project` but hidden folders (`.git`, `.godot`, tool
  folders), so `addons/` and a `.gdignore` folder are parsed too. A linked folder is not followed:
  with scripts inside it fails the run, without them it is printed. A file or linked folder meant to
  be left out, such as a parser test's input, needs `--exclude` with its reason, which the report
  prints.
- **Cost.** About 0.25 s a file on the build machine: 301 files took 78 s serial, 25 s at `--jobs 4`
  (the default ceiling) and 16 s at `--jobs 8` (Godot 4.7.2, 2026-11-03). Run it on a schedule or on
  merge if that is more than the push can bear; do not narrow the folders.

Where the repo does not carry the script, the same shape in a workflow step, under the same warning
about static initialisers and a pull request's code:

```yaml
      - name: Every script parses
        run: |
          godot --headless --import > /dev/null 2>&1 || true
          # The positive control: if this parses clean, the step proves nothing.
          printf 'extends RefCounted\nfunc x(:\n\tpass\n' > .godot/parse_control.gd
          if godot --headless --check-only -s res://.godot/parse_control.gd > /dev/null 2>&1; then
            echo "::error::a broken control script parsed clean"; exit 1
          fi
          fail=0
          while IFS= read -r f; do
            if ! godot --headless --check-only -s "res://${f#./}" > parse.log 2>&1 ||
               grep -qE 'SCRIPT ERROR|Parse Error|Failed to load' parse.log; then
              echo "::error file=$f::does not parse"; cat parse.log; fail=1
            fi
          done < <(find . -name '*.gd' -not -path './.*')
          exit "$fail"
```

## 7. What a green guard proves (weekly review 2026-12-06)

- **Each new guard is seen to fail.** After the tests are final, take each new guard out once (on
  a copy, or with a restore at the start) and name the failing test. The first mutant is a
  control. Match the guard's own message, not any error. (0777)
- **Values come from the real source.** A guard reads the switch registry, the engine or a real
  trace, or a second test compares its stand-in with that source. Prove a guard is wired by
  running the real caller with the guard removed. (0778)
- **Timing figures carry their baseline.** Compare against a known piece of work in the same run,
  or measure the thread's CPU time. Take builds in turns, one run each, never as two separate
  blocks. Write the baseline and the machine load beside any millisecond figure. Time a self-test
  before putting a limit on it. A unit uses the reduced horizon; the full run belongs to the
  sharded gate. Measure speed again after a detection change. (0783)
- **Input checks start from the player's input.** Start each screen check with the player's own
  input alone, before any click or focus call. Prove a click or key landed before trusting
  "nothing happened". Test Tab under a Control main scene and under a CanvasLayer. Tap a different
  answer and check that the value changed. Test text with very short and very long words. (0784)
