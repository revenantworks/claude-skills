# GUT traps — what a disagreement between two numbers means

Loaded by **Entry — Check**, steps 3–5, when a run's numbers disagree with each other or
with a document. Every entry here is a real failure shape, not a hypothetical. Godot 4.x
with GUT is the worked runner; where a rule is runner-specific it says so.

## Contents

- 1. The summary block
- 2. The eight disagreements
- 3. Baseline before change
- 4. What GUT does not tell you at all

---

## 1. The summary block

A GUT run ends with a block of this shape:

```
Totals
------
Warnings              2
Scripts              43
Tests               411
Passing Tests       411
Asserts           324558
Time              117.556s

---- All tests passed! ----
```

What each line is actually worth:

| Line | What it proves | What it does not prove |
|---|---|---|
| `Scripts` | how many test files, plus inner test classes that extend `GutTest`, GUT **parsed and ran** | that this is every file in the test tree |
| `Tests` | how many `test_` methods ran | that any of them asserted anything |
| `Passing Tests` | how many did not fail | that the ones that did not run would have passed |
| `Asserts` | assertions executed | that they were about the right thing |
| `All tests passed!` | nothing on its own | anything at all, without the counts beside it |

**`Scripts` is the load-bearing number.** It is the only line that changes when a file is
dropped, and dropping a file is the failure mode that produces a confident green run over
code nobody tested.

**The three-number reconciliation.** One number alone proves nothing. Three must agree:

1. **on disk** — the test files the discovery pattern would find, plus the inner test classes
   in them (`find` and `grep`, below);
2. **reported** — the `Scripts` line the runner printed;
3. **pinned** — the exact assert in the CI guard (`ci-guards.md` section 1).

Disk = reported = pinned, stated as three figures. Disk ≠ reported is a dropped file (D1).
Reported ≠ pinned is a guard the suite has outgrown. Disk ≠ pinned with reported matching
disk is a pin nobody moved. An adopted runner's JSON (`SOURCES.md`) is a fourth copy of
"reported", not a replacement for disk: it is built from the same summary.

**The runner marker table.** The same three questions for each runner. Confirm the exit
codes against the installed runner version before wiring a guard to them.

| Runner | Summary line | Error marker (grep first) | Exit codes |
|---|---|---|---|
| GUT (`-gexit`) | the `Totals` block: `Scripts`, `Tests`, `Passing Tests` | engine `SCRIPT ERROR`, `Parse Error`, `Failed to load`, `Cannot open file`, `Resource file not found`, `Failed loading resource`; GUT `Ignoring script` | 0 all passed · 1 any failure |
| GdUnit4 (CLI tool) | the overall summary: test cases, errors, failures, orphans | the same engine markers | 0 passed · 100 failures or errors · 101 warnings only (orphans) |
| Any wrapper emitting JSON | a normalised object: tests, passed, failed, errors, skipped | whatever it forwards; check it forwards the engine markers | the wrapper's own; read its source |

**Parse the block the way CI parses it.** `Tests` and `Passing Tests` both end in "Tests": an
unanchored `Tests\s+(\d+)` that takes the last match reads the Passing line, and the two differ
whenever a `Pending` line appears. Use the line-anchored pattern CI's own check uses, and keep a fixture summary with
Pending above zero in the parser's tests. When two platforms disagree by exactly the pending
or skipped number, suspect the parser before the platform.

A wrapper's JSON is still a summary line. Check its own identity (the parts sum to the
total) and then reconcile the total with disk, exactly as for the raw runner.

## 2. The eight disagreements

Each row is a comparison to run in Entry — Check step 3, and what it means when the two
numbers differ.

**D1 — `Scripts` is lower than the test files and inner test classes on disk.**
A file failed to parse and GUT dropped it silently. The run is green over a suite that is
missing a whole file. This is the trap the exact script-count assert exists for. Find it by
counting the files yourself and diffing against the reported count:

```bash
find tests -name 'test_*.gd' | wc -l     # files on disk
# inner test classes, both forms (`extends` on the class line or indented under it);
# add the name of the project's own test base to both halves of the pattern
grep -rhE --include='test_*.gd' '^(class .* extends .*Test|[[:space:]]+extends .*Test)' tests | wc -l
grep -E '^\s*Scripts\s+[0-9]+\s*$' gut.log   # what GUT parsed
```

**D2 — `Scripts` matches, `Tests` is lower than last run.**
No file was dropped, so a method stopped being collected. Usually a `func test_x` renamed
out of the prefix, a block commented out, or a suite behind a flag that no longer flips.
A floor with slack will not catch this; that is L3's whole point.

**D3 — The guard's expected `Tests` floor is below the real count.**
The floor has decayed. Every test added since the floor was last written widened the gap
invisibly, and the margin is exactly how many tests could vanish with CI still green. Fix
by re-deriving the floor from a real run, then bound it so it cannot decay again
(`ci-guards.md`). Do **not** convert it to an exact assert: a test total moves on nearly
every commit, and an exact assert there trains everyone to edit the number without reading
it, which turns the guard into a formality.

**D4 — A document records a different total from the run.**
The docs are stale, the run is right, and the gap tells you how long nobody checked. Worth
tracing which commits moved the number, because a series of single-test commits that each
skipped the guard and the docs is a process finding, not a typo.

**D5 — `SCRIPT ERROR` appears in the log and the summary still says passed.**
The run is not a pass. Grep for the runner's own error marker **before** reading any
summary line, and fail the step on a hit. A summary printed after an error is a summary of
a partial run.

**D6 — A function looks untested but is driven from outside `tests/`.**
Not a gap. L2: the population was too narrow. Check every CI job's own scripts before
reporting a coverage gap.

**D7 — A name matches in the test tree but on a different class.**
Not coverage. Generic names — `_process`, `to_dict`, `size`, `_grow` — match everywhere.
One local-model pass produced 90 false coverage claims almost entirely this way. Read every
hit and confirm which class is being exercised before counting it.

**D8 — GdUnit4 exits 101 and the step reads it as a pass.**
101 means "warnings only", most often orphan nodes from a test that created a node without
`auto_free`. A step written as "fail on 100" or "pass unless 1" turns 101 green, and the
orphans it reports are leaks the suite is teaching everyone to ignore. Decide 101 on
purpose in the guard: fail on it, or allow it with a comment naming the orphan count it
tolerates. Never inherit the decision from a GUT-shaped `exit != 1` test.

## 3. Baseline before change

Before editing a suite, run it unchanged and record the numbers. Prefer a **detached
worktree** of the base commit over a stash: it leaves your tree untouched and cannot lose
untracked files.

```bash
git worktree add --detach ../base HEAD
cd ../base && python <godotsmith>/scripts/godot_check.py --project . \
    --expect-scripts N --expect-tests M      # import, then the suite: three numbers
cd - && git worktree remove ../base
```

The new worktree has never been imported, so run the headless import in it first
(`project-hygiene.md` section 1). On Windows, check the worktree's line endings match the
live tree (`core.autocrlf`): a checkout that converts to CRLF can change a hashed or
byte-compared fixture and give a baseline that differs for no code reason.

If you stash instead: run `git stash list` before and after, and include untracked files
explicitly (`git stash push -u`). A plain `git stash` leaves new test files in place, so the
"baseline" runs them. **Never stash in a checkout other processes are writing to** (a
controller's main checkout while units run, observation 0559): the stash takes their uncommitted
files too, and they vanish until someone pops it. Use the detached worktree there, always.

Without that baseline, the post-change numbers look like a clean pass and any pre-existing
drift stays invisible. With it, "411 tests pass" becomes "411 pass, the baseline was 408,
the guard's floor says 404, and it has been four short since four separate commits each
added a test without touching it." The second sentence is a finding. The first is a
formality.

Same rule for the stash itself: **`git stash list` before trusting a clean tree.** A
continued session or a worktree switch can stash state silently.

**A unit carrying several tasks proves each commit alone**, before the all-together run:
check that commit out in a detached worktree and run the suite there. A later task's code can
mask an earlier task's defect, and the combined run is green over both. In one real wave that
isolation caught a ramp that stepped at `dt = 0` on the same call that started it — undoing
its own repaint, so the effect would have frozen after the first flip — and a completed fade
that never painted at its final colour. The all-together run passed both. The review checks
that each commit's suite line was taken alone, not copied from the final run.

**A base that is already red excuses failing tests by name, never by script** (observation
0501). A known-red list reads `script :: test name`, with the count. A red in a script on that
list is A/B'd against the base by test name: a test green at the base and red at the head
belongs to the change, whatever list its script is on. In one wave a unit added two reds to a
script already listed, its sweep passed them, and only the join's base-versus-merge run caught
them.

**After a union merge in a `.gd` file, look for duplicate functions** (observation 0486). A
conflict resolved by keeping both sides' tails can leave two `func after_each` (or
`before_each`, `before_all`, a helper) in one script. GDScript rejects the duplicate, GUT drops
the whole script, and gdlint passed it in one join. After any union resolution, list the
function names per file and stop on a repeat
(`grep -oE '^(static )?func [A-Za-z0-9_]+' <file>.gd | sort | uniq -d` prints nothing on a
clean file), then run that script alone and read `Scripts 1`.

**A teardown restores a switch from the registry's default, never from a literal** (observation
0762). `after_each` that writes `SWITCH = true` encodes the default of the day it was written; when
the shipped default flips, every test after the first runs with the old rule, and pass or fail
depends on test order. After one flip of about 13 switches, about 20 files did this, four units
re-ran their files green, and one test run alone failed all 11 of its control asserts. Use one
helper that reads the switch registry's default column, and after any flip run each touched file
alone and in suite order: a difference between the two is the finding.

## 4. What GUT does not tell you at all

- **Whether another run shared the project's `user://` folder.** Godot keys `user://` by the
  project's name, not its folder, so every worktree of one project writes the same place. A
  suite is proof only if no other run of the same project ran at the same time, or the tests
  write under a per-process root; one docs-only branch failed a key-bindings test because a
  second worktree's suite wrote the same `user://` file at once (observation 0438). The fix is
  a per-worktree user folder (a gitignored `override.cfg` with `config/use_custom_user_dir`),
  written by the repo's worktree tool, and the suite runner refuses a worktree without one
  (observation 0465). Its key is unique per worktree: a tool that named the folder after the
  path's last part gave every `<lane>/evolution` worktree one shared folder (observation 0723).
  Check with `test -f override.cfg` in each worktree and read the folder it names.
- **Whether Godot may start in this folder at all.** `--headless` does not suppress `OS.alert`:
  Godot run in a folder with no `project.godot` raised a native "no main scene" box on the
  owner's screen and hung the call (observation 0485). A tool checks for `project.godot` before
  it starts the engine.
- **Whether an assert was meaningful.** 324,558 asserts and a suite that never exercises
  the branch you changed are perfectly compatible.
- **Whether a test file exists that nobody wired in.** A file outside the `-gdir` tree, or
  not matching the discovery pattern, is not dropped — it was never seen. `find` catches
  this; `Scripts` does not.
- **Whether `-gtest` narrowed anything.** When `.gutconfig.json` names directories, GUT
  still loads them and `-gtest` does not reduce the run to one file: the "single-file" run
  is the whole suite, at tens of minutes a run. Run one file with
  `godot_check.py --project . --one <file>`: it keeps the project's hooks and fails if more
  than the file ran. Without the script pass an empty config, which also drops the pre-run
  hook: `-gconfig= -gtest=res://tests/unit/test_camp.gd` (a comma list takes several scripts,
  in list order). Or name the directory, the file and the test together:
  `-gdir=res://tests/unit -gselect=test_camp.gd -gunit_test_name=test_winter` (check the
  flag names against the installed GUT version). `-gselect` is a substring match, so keep the
  `.gd` suffix: `-gselect=test_hud` took five scripts in one repo (observation 0484). A scratch
  config with a `"tests"` list and no `dirs`, passed as `-gconfig=<absolute path>`, makes a
  batch split. By hand, read `Scripts`: a one-file run must read 1, or 1 plus the file's inner
  test classes; a larger count is the wrong command: kill it by its own pid. A target that
  fails to parse is dropped with exit 0 and "Could not find script", so the Scripts count and
  a grep for `SCRIPT ERROR` are the witnesses, not the exit code. A one-script run that prints
  no `Scripts` and `Tests` summary at all is no run, whatever the exit code (observation 0493).
  One such drop: a `class_name` called as `ClassName.call("name", ...)` does not parse ("Cannot
  call non-static function "call()" on the class ... directly", Godot 4.7.2); call through a
  Script from `load()` instead.
- **Whether the thing it measured is the thing that ships.** A headless run proves headless
  behaviour. Anything gated on `DisplayServer.get_name() != "headless"` took the other
  branch.
- **What a texture actually holds.** Under `--headless` the dummy renderer does not carry an
  `update()` through: `ImageTexture.get_image()` returns the image from before the call. A
  test asserting on a baked or painted texture reads the live `Image` the system itself
  holds, never the texture. It is a limit of the harness, not a defect in the code, and it
  costs a round of false failures to anyone who trusts the texture first.
