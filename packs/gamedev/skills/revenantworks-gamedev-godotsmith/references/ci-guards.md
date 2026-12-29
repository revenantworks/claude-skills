# CI guards: checks that can fail

Read this for `guard`, and in `check` when you look for the pinned counts. The shapes fit any test runner. The commands
are for GUT under GitHub Actions.

## Contents

1. The full guard
2. Why the test count is a floor, and the script count is exact
3. A known failure stays visible
4. Guards that look fine and are not
5. What "green" means
6. Every script parses

## 1. The full guard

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
          ERR="$ERR|Failed loading resource"
          if grep -E "$ERR" gut.log | grep -v -F -x -f ci/benign-errors.txt; then
            echo "engine errors (above)"; exit 1
          fi

          # (b) Exact, because this number moves rarely. It is the witness that does
          # not depend on the engine printing a marker: (a) catches most dropped
          # files, this catches the drop that printed nothing.
          grep -E '^\s*Scripts\s+43\s*$' gut.log || { echo "expected 43 scripts"; exit 1; }

          # (c) Floored, because a test total moves on nearly every commit.
          tests_line=$(grep -E '^\s*Tests\s+[0-9]+\s*$' gut.log || true)
          tests_count=$(echo "$tests_line" | grep -oE '[0-9]+' || true)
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

Easy to get wrong:

- **Keep `set -o pipefail`.** Without it the step returns the status of `tee`, and a crashed runner passes.
- **Look for error lines before you read the summary.** Godot can log an error and still exit 0. The list of harmless
  lines holds exact lines, never a pattern. The file must exist even when it is empty, or `grep -f` fails the step.
- **Fail when the `Tests` line is missing.** Otherwise a changed summary format turns the guard off without a word.
- **Anchor the patterns**, so they match the summary row and not a line that mentions the word.

## 2. Why the test count is a floor, and the script count is exact

The script count changes rarely, so an exact check costs little and cannot go stale. The test count changes with almost
every commit. An exact check there teaches people to edit the number without reading it. A bare floor is worse: every new
test widens the gap, and that many tests can vanish while CI stays green. So use a floor, print the gap on every run, and
fail when the gap grows too large. Ten is a fair limit for a suite that gains a few tests a week.

**An exact check never takes its expected total from the floor or from a document.** Both may lag. Count the test functions
at the base (`git grep -c '^func test_' <base> -- tests/`) or run the base once. Do it before the long run, and stop at
once when the numbers differ.

## 3. A known failure stays visible

A check that fails because the game really fails is information. Keep it running, and check **how** it fails. A bare
`continue-on-error` accepts any failure, also the day the script crashes before it measures anything.

```yaml
      # Known red, pending a decision on <id>: the harness fails
      # its own survival bar. Remove this wrapper when that is decided.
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

This step fails when the expected message is missing, and also when the check starts to pass. The comment says which
decision it waits for and when the wrapper goes. The same rule holds for a skipped test, a quarantined test and a line in
a list of known issues. Never lower the bar until the check passes.

## 4. Guards that look fine and are not

- **Nobody saw it fail.** Take each new guard out once, on a copy, and name the test that goes red. Match the guard's own
  message, not any error. Prove it is wired by running the real caller without it.
- **It can fail in three ways with one message.** One guard, one reason.
- **Its number has no source.** Say in a comment which run or command produced it. Keep the number in one place and let the
  documents quote it.
- **It checks less than its name says.** "No one starves" that tests only the first day. The message names what was
  checked, over which cases, up to which tick.
- **It compares dead states.** Pinned values taken when every colonist is already dead never move again. Check that the
  checkpoints differ and that the thing you count exists.
- **It reads source files by name.** When code moves to another file, the scan stays green over code it no longer reads.
  Scan the folder, check how many files were read, and plant one violation in a moved file to see it fail.
  `get_script_constant_map()` lists only a script's own constants, not inherited ones.
- **It covers a hand-kept list of folders.** A helper outside the list can stay broken for weeks. See section 6.
- **It covers one platform.** When a fixture exists once per platform, a change to one side also renews the other side or
  names it as owed, and a guard fails when only one side moved.
- **A download has no retry.** Use a bounded retry (`curl -fL --retry 4 --retry-delay 5 --connect-timeout 20`) before the
  checksum, never in place of it.
- **A gate accepts a cheaper mode.** See `test-tiers.md` section 4.

## 5. What "green" means

**Green means every step the workflow file runs.** Read the list from that file now. A brief, a README, an AGENTS.md or a
CLAUDE.md is a copy, and copies fall behind.

- **A push is proven by the run on that commit.** That the commit arrived says nothing about its tests.
- **A marker file that says "verified" proves that something ran, not what it found.** Without recorded script, test and
  failure counts for that commit the check is UNMEASURED.
- **A red step hides every step after it.** Those are unverified, not passing.
- **A local replacement for a CI step runs every command of that step.** A local test run that leaves out the tool tests on
  the next line of the step reads green too early.
- **Prove each platform that CI runs** when the change touches processes, file locks, paths, line endings or measured font
  sizes. These differ between Linux and Windows.
- **Pinned values that only a CI machine can produce come through a branch.** Let the branch fail on exactly those tests,
  take the values from its log, commit them there, and merge when it is green. The main branch never goes red.

## 6. Every script parses

A linter covers the folders it is given. A test runner drops a file it cannot read. So a helper outside both can stay
broken while everything is green. Parse every `.gd` file:

```
python scripts/godot_check.py --project <repo root> --parse-all [--exclude "<path>=<reason>"]...
```

- **Use it on code you trust.** Parsing runs no `_init` and no `_ready`, but static initialisers do run. In CI, give a job
  that parses a stranger's pull request no secrets.
- **It writes.** The import creates `.godot/`, `.uid` and `.import` files. Start from a clean checkout.
- **It tests itself first.** Godot must reject a broken script and accept a valid one. Otherwise the result is NOT-RUN
  (exit 3).
- **It also fails on** a folder it cannot read, a linked folder with scripts in it, a script in no project, an exclusion
  that matches nothing, a failed import, and nothing found to parse.
- **It looks everywhere** except in hidden folders, so `addons/` counts too. A file that is broken on purpose needs
  `--exclude` with a reason.
- **A crash of the engine itself** is tried once more and printed as a note. The same file in two notes is a finding.
- **Time:** about a quarter of a second a file, less with `--jobs`. If that is too much for every push, run it at each
  merge. Do not leave folders out.

Without the script, the same check as a workflow step:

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
