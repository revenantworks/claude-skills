# GUT traps: what it means when two numbers disagree

Read this in `check` when a run's numbers differ from each other, from the files on disk or from a document, or when you
want to run one test file.

## Contents

1. Read the summary
2. When numbers disagree
3. A baseline before the change
4. What GUT does not tell you

## 1. Read the summary

```
Scripts              43
Tests               411
Passing Tests       411
Asserts           324558

---- All tests passed! ----
```

| Line | It proves | It does not prove |
|---|---|---|
| `Scripts` | how many test files, plus inner test classes, GUT read **and ran** | that these are all files in the folder |
| `Tests` | how many `test_` functions ran | that they checked anything |
| `Asserts` | how many checks ran | that they were the right ones |
| `All tests passed!` | nothing without the counts | that no file was dropped |

**Compare three numbers:** the test files on disk plus their inner test classes, the `Scripts` line, and the number in the CI
guard. All three are equal, or you have a finding. Disk above `Scripts` means a dropped file. `Scripts` above the guard means
the guard is old.

| Runner | Summary | Look for these first | Exit codes |
|---|---|---|---|
| GUT with `-gexit` | `Scripts`, `Tests`, `Passing Tests` | `SCRIPT ERROR`, `Parse Error`, `Failed to load`, `Cannot open file`, `Resource file not found`, `Failed loading resource`, `Ignoring script` | 0 passed, 1 a failure |
| GdUnit4 | cases, errors, failures, orphans | the same engine lines | 0 passed, 100 failures or errors, 101 warnings only |
| A wrapper with JSON | tests, passed, failed, skipped | whatever it passes on | its own, read its source |

Check the exit codes against the version you have. A wrapper's JSON is still a summary: compare it with the disk too.

**Read `Tests` with a pattern anchored to the line start.** `Tests\s+(\d+)` also matches `Passing Tests`, and the two differ
when a test is pending. When two platforms differ by exactly the number of pending tests, suspect the reader first.

## 2. When numbers disagree

- **`Scripts` is lower than the disk.** A file did not parse and GUT dropped it. This prints the test files and the inner test
  classes on disk, in any shell. Add the name of your own test base class to both halves of the pattern:

  ```
  python -c "import pathlib,re; t=[p.read_text('utf-8') for p in pathlib.Path('tests').rglob('test_*.gd')]; print(len(t), sum(len(re.findall(r'(?m)^class .* extends .*Test|^[ \t]+extends .*Test', x)) for x in t))"
  ```

- **`Scripts` is right, `Tests` is lower than before.** A function lost its `test_` prefix, was commented out, or sits
  behind a flag.
- **The guard's floor is below the real count.** That many tests can vanish unseen. Raise the floor and limit the gap
  (`ci-guards.md` section 2). Do not make it exact.
- **A document has another total.** The document is old. Find out since when.
- **`SCRIPT ERROR` is in the log and the summary says passed.** Not a pass. The summary covers part of the run.
- **A function seems to have no test.** Search every path that runs it, also tool scripts that CI calls. Then read each hit:
  names such as `to_dict` or `_process` exist in many classes.
- **GdUnit4 exits 101.** Warnings only, most often nodes nobody freed. Decide on purpose whether that fails the step.

## 3. A baseline before the change

Run the unchanged code first and write the numbers down. Use a separate worktree, not a stash. A stash can take files that
another process is writing, and it leaves new files behind. Ask before you add the worktree. With no git, or on a no, the
baseline is NOT-RUN and the work goes on. Stay in the original folder for all three commands:

```
git worktree add --detach ../base HEAD
python <skill-dir>/scripts/godot_check.py --project ../base --expect-scripts N --expect-tests M
git worktree remove ../base
```

When git refuses the last command, the import left new files there. Look at them, then add `--force`: this worktree is yours.

On Windows, check that the worktree has the same line endings, or byte comparisons differ for no reason in the code.

- **Several changes in one branch: prove each commit alone.** A later one can hide a fault in an earlier one.
- **A base that is already red excuses failing tests by name**, never by file. A test that is green at the base and red now
  belongs to your change.
- **After a merge that kept both sides of a `.gd` file, look for the same function twice.** GDScript rejects it, GUT drops
  the file, and the linter may accept it. `godot_check.py --parse-all` names the file.
- **`after_each` restores a switch from the project's own default, never from a value typed into the test.** When the
  default changes, a typed value makes every later test run with the old rule. Run a touched file alone and in the full
  order. A difference is the finding.

## 4. What GUT does not tell you

- **That `-gtest` ran the whole suite.** The folders in `.gutconfig.json` are loaded as well. Run one file with
  `godot_check.py --project . --one <file>`. It keeps the project's hooks and fails when more ran. Without the script, pass
  an empty config, which also drops the hooks: `-gconfig= -gtest=res://tests/unit/test_camp.gd`. Then read `Scripts`: it
  must be 1, or 1 plus the file's inner test classes. A larger number is the whole suite.
- **That the one file did not parse.** GUT can exit 0 with "Could not find script". A run without a `Scripts` line is no run.
- **That another run used the same `user://` folder.** Godot names that folder after the project, not after the checkout. Two
  checkouts tested at once write the same files. Give each its own folder in an ignored `override.cfg`
  (`config/use_custom_user_dir`), with a different name for each checkout.
- **That Godot cannot start here.** In a folder without `project.godot` it shows a native message box, even with
  `--headless`, and waits. Check for the file first. The script does.
- **That a test file lies outside the test folder** or has another name pattern. GUT never saw it. Only a count on disk finds it.
- **That the game takes another path with a window.** Code behind `DisplayServer.get_name() != "headless"` did not run.
- **What a texture holds.** Without a window, `ImageTexture.get_image()` returns the picture from before `update()`. Test the
  `Image` that the code itself keeps.
- **That calling `ClassName.call("name")` on a class does not parse.** Call it on the script from `load()`.
