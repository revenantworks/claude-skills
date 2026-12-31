# Slices and fixes: the cycle, the checks, the bug loop

Read this for every `slice` and every `fix`.

## Contents

- The cycle
- Red for the right reason
- The checks, step by step
- Plain mode: TypeScript, Python and anything else
- Test where the game really breaks
- Repeatable before red
- Rules for every input, and broken on purpose
- What tests cannot see
- Splits, moves and renames
- When the plan does not fit
- Fix: prove it first

## The cycle

1. **Find the commands** (SKILL.md gives the order), and the test total before this slice (`verify-and-exit.md`). Never assume one.
2. **Red.** Write one test for what the player will notice. Name it as a sentence. Run it. It must fail with the message you
   expected. If it passes, or fails for another reason, repair the test before you write code.
3. **Green.** Write the least code that passes. Until then run only the tests that matter: the new one, those of the files you
   changed, and every test that reads a constant, function or signal you changed. Search the tests for its name. Check from the
   count that only those ran (godotsmith's `godot_check.py --one <file>` does; in GUT itself `-gtest` needs an empty
   `-gconfig=` beside it).
4. **Connect.** Reach the new code from an input, a scene or a menu.
5. **Tidy up** only while green, then run again.
6. **Check** with the table below. Its step 3, the **whole** suite, runs once, at the done gate in `verify-and-exit.md`.
7. **Commit.**

**Code written before its test:** say so and ask. After a yes, delete what this loop wrote in this slice and start with the test.
Never delete code the user wrote or code from before this slice. It goes on "noticed, not touching".

## Red for the right reason

The test must fail on the check that the new code will satisfy. These look red and prove nothing:

- **The function does not exist yet.** GDScript drops the whole file. Write an empty version with a wrong return value first.
  Several checks in one test: each must be seen to fail.
- **The switch or test hook is new too.** The old code fails because the hook is missing. Add the hook first with the old
  behaviour. Then flip it and see the result change.
- **It only checks that something is gone.** An empty answer passes as well. Name what must stay.
- **The game can never produce that input.** Build the input the way the real caller does, or go through the real entry.
- **It stops at the first step.** For "this can never happen", drive the game to the end the bug report names, on every branch
  the way there passes.

## The checks, step by step

Each step prints a line that the plan names. A step that cannot run is NOT-RUN with its reason, never left out silently.

| Step | GDScript with GUT | C# with xUnit | Passes when |
|---|---|---|---|
| 1 Import | `godot --headless --import` | the same, when scenes or assets changed | no `ERROR` line |
| 2 Build | godotsmith's `godot_check.py --parse-all`, or else the import | `dotnet build -warnaserror` | no errors, no warnings |
| 3 Tests | `godot --headless -s addons/gut/gut_cmdln.gd -gexit` | `dotnet test --no-build` | script and test counts equal the expected totals, no failure |
| 4 Scene | a headless script loads each changed `.tscn` and checks its nodes and signals | the same | its line is printed |
| 5 Export | at `exit`, or when export settings changed | the same | see `verify-and-exit.md` |

Start Godot only in a folder that holds `project.godot`. Elsewhere it opens a message box and waits. The project's own scripts
win over this table. For gdUnit4 take the test command from the CI file or the add-on's own README.

When a slice changes something visible, take a screenshot, open it, and name its path. If you cannot, write NOT-RUN.

## Plain mode: TypeScript, Python and anything else

**Read the test command from the project**, in this order: the CI workflow, the rules file (AGENTS.md or CLAUDE.md), the README,
the task file (`package.json`, `pyproject.toml`, `Makefile`). When two disagree, CI wins, and you say so. If none names a test
command, ask. Do not pick `pytest` or `jest` because such projects often use it. Run every check the CI file runs (build, lint, tests), never a step that deploys or publishes. Ask before an install.

| Step | TypeScript | Python | Passes when |
|---|---|---|---|
| 1 Install | the install CI runs | the same | no error |
| 2 Build | type check and lint as in CI | the same, if CI has them | no errors |
| 3 Tests | CI's test step, all of it | the same | counts equal the expected totals |
| 4 Start | run the command, script or endpoint you changed, once, and look | the same | its line is printed |

Step 4 does not replace step 3. Run the tests at least once with the settings a new user gets, without a variable that makes the
program stricter.

## Test where the game really breaks

- Agree in the spec where tests attach.
- A stand-in (a fake connection, file system or clock) cannot show the faults of the real thing. Once per slice that touches
  such a border, test the real one. A fake with an expiry or a limit must have that expiry or limit.
- A new input gets one test that uses the finished screen through that input alone.
- Each ending (win, loss, draw) gets one test that reaches it by playing. A shortcut that builds the ending does not count.
- Every test fails when the code it covers is removed. Its name says what it checks.
- Before you change a field, a list or a text, find everything that reads it and run those tests too.

## Repeatable before red

Give every random generator a seed. Step the frames yourself instead of waiting for the clock. Use a fixed physics step. Sort the
keys of anything you hash or save. Otherwise nobody can tell a failure from chance.

## Rules for every input, and broken on purpose

- **A rule for every input** ("nothing is created or lost", "no stock below zero", "save and load changes nothing"): test it with a
  few hundred generated cases. Print the seed. Turn each failure into the smallest example and keep that as a normal test. A new
  library for this needs a yes.
- **Broken on purpose:** in a scratch copy, change one rule in the code (turn a comparison round, move a limit by one) and run the
  tests. If they still pass, nobody tested that rule. Write the test, or name the rule as a candidate to delete. About ten such
  changes per milestone are enough. The count is evidence, not a score to improve.

## What tests cannot see

- Scenes, resources, node paths and signal connections: step 4.
- Feel, timing, readability: a person who plays.
- Faults only the exported game has: step 5.

## Splits, moves and renames

Moving code changes no behaviour, so the tests stay green, also the ones that read a file by name and now read an empty shell.

1. **Before the move, search the whole repository** for the old path, the class name, its `uid://`, every `load` of the file, and
   code that reads its source or lists its members. Include CI files and tools.
2. **Correct each hit in the same slice.** A scan of one file becomes a scan of the folder that checks how many files it read.
3. **Plant one violation** in a moved part, see the scan fail, and take it out.
4. **Compare by name** what the old file had with what the new ones have. `_ready`, `_process` and `_notification` exist once.

## When the plan does not fit

| Kind | Example | Do |
|---|---|---|
| A bug in code from this slice | a wrong sign | fix it |
| Something the slice cannot work without | an input check, the connection to a scene | add it, and say so in the commit |
| A blocker inside the slice's files | a missing import | fix it and log it |
| **Structure** | a new system or autoload, another save format, a new dependency, a public function, a file outside the slice | **stop and ask**, with the choice and its cost |

When unsure, it is structure. Write each case in the run log with its kind.

## Fix: prove it first

This is for a bug a user or player sees. A red check that nobody can explain belongs to landwright's `cause`, when installed.

**Keep a note** beside the run log (`debug/<bug>.md`): the symptom, how to reproduce it, the failing test, the possible causes, and
what was ruled out with its proof. Update it before and after each try. A later session reads it first and repeats nothing. It
stays out of the commit unless the project keeps such notes.

1. **Reproduce it** with the fewest steps. Write what you expected and what happened. Not reproducible: stop and say what you
   tried. A saved game or a row from a recorded playtest is a good start.
2. **Write the failing test** through the path the player took. If it passes on the broken code, the test is wrong, not the bug
   report. For a timing bug take the waiting times from the code, and try several.
3. **List the possible causes** with the evidence for each and the one check that would rule it out. Most likely first.
4. **Test one cause at a time** with one small check: a log line, a smaller input, one command. Say what the check is before you run
   it. Undo it afterwards.
5. **Fix the proven cause** with the least change. Setting a value by hand shows where the fault passes through, not that your
   repair cures it. Run the repair itself on the reproduction and on one new input. Until then report "cause shown, repair not
   proven".
6. **Take the fix out once**, see the test fail, and put it back. Then the done gate.
7. **Commit** with the reproduction and the cause in the message.

**After three fixes that did not hold, stop.** Three misses usually mean the design is wrong and not the line. Write down the
reproduction, the failing test, each fix with what it showed, what is ruled out, and the next idea with what it needs. Then ask.
This also holds when the person has already said "keep going": first the write-up, then a new yes.
