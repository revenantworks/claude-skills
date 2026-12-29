# Slice and test — the cycle, the verify ladders, seams, the fix method

Read on every slice and every `fix`.

## Contents

- The cycle
- Red for the right reason
- The verify ladder
- Plain lens — TypeScript, Python and any other repo
- Seams — test where the game really breaks
- Determinism before red
- Properties and mutants
- What tests cannot see
- Splits, moves and renames
- Deviations — fix without asking, or stop and ask
- Fix — prove it first
- Guards, readers and random checks

## The cycle

1. **Discover the commands.** Read the repo's own build and test commands, CI workflow first
   (runner discovery, under Plain lens). Never assume a default.
2. **Red.** Write one test for the slice's player-visible change. Name it as a sentence
   (`A_peer_that_never_shook_hands_cannot_command`). Run it. It must fail, and fail with the
   message you predicted. A test that passes first time, or fails for another reason, is fixed
   before any production code is written.
3. **Green.** Write the least code that passes. While iterating, run the **touched scripts**
   (the new test's file, every file whose subject the slice changed, and every test script that
   reads a constant, field, function or signal the slice changed, or builds a scene or node it
   changed: grep the tests for its name), confirmed narrowed by their own script count. Selection by file name alone misses a test that reads a changed constant or
   behaviour from another feature (godotsmith `test-tiers.md` section 4); the **whole** suite runs once at the done gate in
   `verify-and-exit.md`, never skipped (where the repo has a check queue, as the queued final
   check, its counts checked against the stated total). A suite that takes tens of minutes makes every red/green
   loop on the full run a wait, and a narrowing flag that silently runs everything costs the
   same. godotsmith's `godot_check.py --one <file>` runs one file and fails if more ran; by hand,
   GUT's `-gtest` needs `-gconfig=` too (`gut-traps.md`, section 4).
4. **Wire.** Reach the new code from a path the player uses — an input, a scene, a menu. A
   class created only by its own test is not implemented (S3).
5. **Refactor** only while green, then run the suite again.
6. **Verify** with the ladder below.
7. **Commit** per `verify-and-exit.md`.

Code written before step 2 is deleted, not adapted. More than about 100 lines without a test
run is a red flag: stop and run.

## Red for the right reason

Step 2's red counts only when it fails on the assertion the green will satisfy, for the reason
the slice or fix addresses. Shapes that look red and prove nothing:

- **A new function** (observation 0511). A test that calls a function that does not exist yet
  fails at parse time or with a call error, and GDScript drops a script that does not parse, so a
  one-file run can even exit 0. Write the stub first (the signature and a wrong return, such as
  `return []`), run the test red on its assertion, then implement. The stub is gone by the done
  gate's stub check (`verify-and-exit.md`).
- **Several new assertions in one test.** Tick each one in the failure output; one that did not
  fail is rewritten or removed. A size or position read from a hidden control proves nothing:
  assert `is_visible_in_tree()` beside it.
- **A new seam** (observation 0498). When a fix adds a test seam (a dry-run switch, an injectable
  fake) in the same change, the new tests fail on the old code because the seam is missing. Land
  the seam first with the old behaviour, show the test red on the finding's own assert, then fix;
  or name, for each red, the assert line it came from. A reviewer asks "red for the finding's
  reason?", not "red?".
- **A new switch** (observation 0494). Its red-first proof includes a run where flipping the
  switch changes the result. A switch whose on and off runs read the same has no recipe that
  fires it yet (godotsmith `determinism-and-state.md` section 3a, a control needs teeth).
- **A filter or sanitiser** (observation 0548). The failing test names what must go and what
  must stay, on the same output: an absence check alone passes when the code returns nothing.
- **An input the real caller cannot produce** (observation 0517). A test that calls an inner
  function directly writes down which caller's state it stands for, and builds the fixture from
  that caller's own precondition (a gate that sheds a member only at three short days never hands
  over zero), or drives the behaviour through the real entry point. Otherwise it proves a branch
  the game cannot reach and misses the one it always takes.
- **A reachability fix tested to its first step** (observation 0513). For "this can never
  happen", the test drives the state to the end the finding names, not the first link of the
  chain; runs once per branch the chain passes (lean and not lean; the actor falls, and lives);
  and checks every pool the chain consumes refills. When a fix adds a floor, grep every writer
  that can empty the pool; a test that pins the empty state is a question to re-ask, not a wall.
- **Data that a job picks from** (observation 0951). The test runs the job's own pick on the live
  files, with the clock pinned, and asserts the outcome the user asked for: files that are valid
  one by one can still be wrong together. It names the data it needs and never assumes an open
  item exists. Two causes get one red each. When one date in a chain moves, check the later ones.

## The verify ladder

Each rung prints a line the slice's plan row names. A rung that cannot run is reported
NOT-RUN with the reason; it is never skipped silently.

| Rung | GDScript + GUT | C# + xUnit | Passes when |
|---|---|---|---|
| 1 Import | `godot --headless --import` | same, when scenes or assets changed | no `ERROR` or `SCRIPT ERROR` line |
| 2 Build | `godot_check.py --parse-all` where godotsmith is installed, else the import | `dotnet build -warnaserror` | zero errors, zero warnings |
| 3 Suite | `godot --headless -s addons/gut/gut_cmdln.gd -gexit` | `dotnet test --no-build` | script and test counts equal the expected totals, failures 0 |
| 4 Scene smoke | a headless script that loads each changed `.tscn` and checks its nodes and signals resolve | the same, run from `Main` with a proof flag | the proof line prints, e.g. `[M4] OK` |
| 5 Export | at `exit`, or when the slice touches export settings | same | see `verify-and-exit.md` |

State rung 3 as three numbers beside the expected totals, never as "green". A total merely lower
than expected reads exactly like one nobody predicted; godotsmith's L1 is the full rule, and
the done gate in `verify-and-exit.md` applies it to every slice.

Rung 4, when the slice changes something visible: keep one screenshot of the changed scene, open
it, and name its path in the evidence line. No way to capture it is NOT-RUN. Feel stays the user's.

Commands are Godot 4.x and version-bound; the repo's own scripts win where they exist.

## Plain lens — TypeScript, Python and any other repo

No `project.godot`: the same cycle and the same laws, with the repo's own commands in the
ladder. TypeScript and Python are the first-class cases; any other stack follows the same rule.

**Runner discovery — never guess a runner.** Before the first red, read the test command from
the repo, in this order: the CI workflow file (for example `.github/workflows/*.yml`), then the
repo's `CLAUDE.md`, then its README and task runner (`package.json` scripts, `pyproject.toml`,
`Makefile`, `tox.ini`, `noxfile.py`). The command CI runs is the command; when two sources
disagree, CI wins and the reply says so. Local verification runs **every step the CI file
runs**, read from that file now, never a remembered subset; a step that cannot run here is
listed NOT-RUN with its reason. When no source names a test command, ask; do not pick
`pytest`, `jest` or `vitest` because the stack usually uses it.

| Rung | TypeScript | Python | Passes when |
|---|---|---|---|
| 1 Install | the lockfile install CI runs | the environment sync CI runs | no error |
| 2 Build | the type check (`tsc --noEmit` or the repo's script) and the lint step CI runs | the type check and lint CI runs, if any | zero errors; warnings as errors where CI sets it |
| 3 Suite | the CI test step, whole suite | the CI test step, whole suite | counts equal the expected totals, failures 0 (`verify-and-exit.md`, the done gate) |
| 4 Entry smoke | one run of the entry point the slice changed: a CLI command, a script, an endpoint, a hook | same | the proof line prints |
| 5 Export | dropped; the package build only when the slice touches packaging | same | the built artifact holds the changed module |

Rung 4 may be run with the built-in `/verify`, or its recorded recipe where the repo has one. It
runs the app and not the tests, so it never replaces rung 3.

Run the suite at least once in the configuration the code ships with: no environment variable
or flag that forces a stricter mode than a fresh install gets. A suite pinned to one mode never
tests the default a user actually runs.

## Seams — test where the game really breaks

- Agree the seams with the user in the spec before writing tests.
- A stand-in (in-process transport, mocked file system, fake clock) cannot produce the failures
  of the real thing. Once per slice that touches a boundary, test across the real one: raw bytes
  on a real socket, a real file held open, a real scene loaded.
- A call order shown in a README or doc comment is tested in that order, with no extra frame
  between, on the oldest engine version supported.
- A new input or page feature has one test that drives the built screen through that input alone,
  start to finish.
- Assert on intermediate states, not only end states both paths reach anyway.
- Each end state (a win, a loss, a draw, a game's end screen) has at least one test that reaches
  it by the real route, the way play does. A debug shortcut that builds the end state directly
  may speed other tests; it never stands in for that one. A `forceEnd` helper let 31 play-tests
  pass without one of them reaching the real end screen. (0831)
- Every test must fail when the fix or guard is deleted, and its name must match what it
  asserts. A test asserting `0 == 0`, or named for a check it never makes, is a defect.

## Determinism before red

A test on a deterministic path is only meaningful when the path is deterministic:

- Seed every random generator the state carries; no global RNG on that path.
- Step frames or ticks directly; never wait on wall-clock timers in a test.
- Fixed physics step; sorted keys in anything hashed or saved.
- A replay or golden-state test pins the hash of a known run.

Otherwise a red cannot be told from noise.

## Properties and mutants

An example test checks the case someone thought of. A simulation needs two more kinds.

**Property tests** state a rule that must hold for every input, then feed it many generated
inputs from a seeded generator. Good properties for a sim: conservation (what goes in equals
what is used, stored and lost), bounds (no stock below zero, no population over capacity),
determinism (same seed and inputs give the same state hash), round trip (save then load
changes nothing), and any ordering the design states. On a failure, shrink to the smallest
input that still fails and pin it as an ordinary example test; print the seed so the failure
replays. With no property library (GDScript), a seeded loop of a few hundred generated cases
with the seed in the failure message is the property test. Use a library only if the repo
already depends on one; adding one is Ask-first.

**Mutation tests** check the tests. Change one rule in the code (flip a comparison, move a
boundary by one, drop a line, swap a constant) and run the suite. If it still passes, the
mutant survived: nothing tested that rule. Each survivor is a missing test (write it, red
first) or a rule nothing depends on (a named deletion candidate). Where no tool exists, mutate
by hand, about ten mutants across the rules the milestone added; where the repo's language has
a mutation tool, it may run on the touched files only. Mutate in a scratch worktree, never in
the slice's commit, and record killed / survived beside the exit evidence. The score is
evidence, never a bar to tune.

## What tests cannot see

- `.tscn`, `.tres` and `.import` changes, node paths, exported variables and signal
  connections: covered by rung 4, never by a unit test alone. Do not hand-edit a `.tscn`
  without loading it afterwards.
- Feel, timing and readability: the user's playtest. slicesmith may script an input replay and
  capture the log or a screenshot as evidence for the user; it never claims the feel itself.
- Export-only failures — excluded resources, missing assemblies, a solution format the
  exporter ignores: rung 5.

## Splits, moves and renames

A pure move (one file split into several, a class renamed, code moved up an inheritance chain)
changes no behaviour, so the suite stays green. That is the danger: any test that found its
subject by **file name** now reads a file the code has left, and passes while checking less. In
one split of a 7,300-line UI script into seven, four tests and one runtime lookup went blind
(observation 0555).

A split, move or rename slice adds these to its done-when:

1. **Grep the whole repo before the move**, source included, not only `tests/` and `tools/`:
   the old path and file name, the class name and its `uid://`, `preload`/`load` of the file,
   `FileAccess` reads of its source, and reflection on it. In GDScript
   `get_script_constant_map()` returns only the script's own constants, so a lookup of a
   constant that moved up or down the chain comes back empty; `get_script_method_list()` does walk
   base scripts. CI lines and tool scripts that name the path count too. List every hit in the
   slice's notes with its count.
2. **Repoint every hit in the same slice.** A scan over one file becomes a glob over the
   directory that asserts how many files it read and names them.
3. **Prove each source-scanning test can still fail**: plant one violation in a moved part, see
   the test go red, remove the plant. The plant never reaches the commit.
4. **Prove the move lost and doubled nothing**: list the functions, constants, signals and
   variables across the new files against the old file by name; each engine callback
   (`_ready`, `_process`, `_notification`) exists exactly once, and no moved method shadows a
   base one.

## Deviations — fix without asking, or stop and ask

A slice rarely goes exactly as planned. Sort each deviation before acting, and log it in the run
log as a ruling with its class.

| Class | Examples | Action |
|---|---|---|
| **Bug** in code this slice wrote | an off-by-one, a wrong sign, a null the test caught | Fix it in the slice. No question. |
| **Missing critical piece** the slice cannot work without | the input check, the error path, the wiring to a scene or route | Add it in the slice and say so in the commit body. |
| **Blocker** inside the write scope | a missing import, a stale generated file, a typo in a config the slice owns | Fix it and log it. |
| **Architecture** | a new system or autoload, a save-format or protocol change, a public API change, a new dependency, a file outside the write scope | **Stop and ask.** Write the choice and its cost; build nothing until the user answers. |

When unsure which class applies, treat it as architecture. A fix outside the slice's subject that
is none of these goes on noticed, not touching.

## Fix — prove it first

The same method in either lens, in any repo. A fix built on a guess is not a fix.

**The debug file.** Before the first probe, open `debug/<bug-slug>.md` beside the run log (or the
repo's own place for notes): symptom, reproduction, the failing test, the hypothesis list, and an
append-only **Eliminated** list of each refuted hypothesis with its probe, result and date. Update
it **before** each probe and after each result, so the hunt survives a cleared or compacted
context. A resumed fix reads this file first and never re-runs an eliminated probe. It is a note,
not a commit: it stays out of the fix commit unless the repo keeps such notes.

1. **Reproduce.** Find the smallest steps that show the bug and run them. Record what was
   expected and what happened. If it will not reproduce, stop and report what was tried; never
   fix a bug nobody has seen. An evidence row from a recorded playtest (whisperrunner `playtest`:
   video time, frames, play-log lines, seg/tick and the save) is the starting reproduction: load
   its save, step to its tick, and confirm the symptom before step 2.
2. **Failing test.** Write a test that reproduces it through the path the player or user hit.
   Run it and watch it fail with the bug's own symptom. **A reproduction that passes on the
   unfixed code is a broken test, not a missing bug** (observation 0674). For a timing or
   concurrency bug, take the input pacing from the code's own windows (debounce, write latency,
   echo delay) so the inputs straddle them, and run several seeds of a seeded random delay.
   Eight clicks 250 ms apart once fell inside a 600 ms save debounce, merged into one write and
   passed on the buggy page; clicks 650-1000 ms apart failed on 4 of 5 seeds.
3. **List hypotheses.** Before touching code, write each candidate cause with the evidence for
   it and the one probe that would refute it. Most likely first.
4. **One at a time, bounded probe.** Test one hypothesis per probe: a log line, an assert, a
   breakpoint, one bisect step, a smaller input. State the probe's bound before running it (one
   command, or one edit and one run). Change one thing at a time. Probes live in a scratch copy
   or come out before the commit. A hypothesis fails when its probe refutes it, or when a fix
   built on it leaves the test red.
5. **Stop after the second failed hypothesis.** Do not probe further. Write up the evidence:
   the reproduction, the failing test, each hypothesis with its probe and result, what is now
   ruled out, and the next hypothesis with what testing it would need. Ask the user before a
   third. This holds when the user has already said keep going: write the evidence up first,
   then take the third probe only on a fresh yes given after the write-up.
6. **Fix** the confirmed cause with the least change. A probe that holds a value by hand shows that
   the symptom passes through that point, not that the planned repair cures it. Run the repair
   itself on the reproduction and on one input the probe did not use, then look for what is still
   wrong with it in place. On one seed a camp had 37 hungry days, 24 with the stand-in, 31 with the
   real repair, and none once a second cause was gone too (observation 0984). Without that run the
   report says "cause shown, repair unproven", and the fix's first slice is to run it. Run the whole
   suite through the done gate
   (where the repo has a check queue, queue it; the verdict's counts are checked against the stated
   total, and the row stays `checking` until then).
7. **Revert** the fix once and watch the test fail again; restore the fix.
8. **Commit** with the reproduction and the cause named in the body.

## Guards, readers and random checks

- **Each new guard is seen to fail.** After the tests are final, take it out once on a copy and
  name the test that fails. Match the check's own message, not any error. (0777)
- **Values come from the real source** (the registry, the engine, a trace), or a second test
  compares the stand-in with it. A fake takes its rules from a real trace. A fake of a store with
  expiry, a clock or a quota models that expiry, and a rate limit gets a spread-out case as well
  as a burst. (0778)
- **Run every reader.** Before changing a field, list, wording, seed or helper, grep every reader
  of it and run their checks in the slice. (0779)
- **Random checks** run at full size on the final code, with the seed printed, until every step
  has been taken at least once, with unreadable input, every actor and failures between passes in the mix. (0782)
- **Isolate the product under test.** Clear the environment (keep PATH, SYSTEMROOT and a temporary
  home), and assert that every write lands in the probe's own temporary folder. (0787)
- **Each commit holds one slice's files.** `git diff --cached --stat` lists only those; a deletion
  is staged by path. A new test file's name is never one letter away from an existing one. (0810)
