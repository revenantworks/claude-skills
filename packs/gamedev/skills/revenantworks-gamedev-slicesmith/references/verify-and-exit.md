# Done, commit, exit

Read this before you say "done", before a commit, and for `exit`.

## Contents

- The done gate
- Is it real and connected
- Evidence for a claim
- The commit and the run log
- Exit: closing a milestone
- The exported game

## The done gate

Green tests can test the wrong thing, or not run at all. So, for every slice and every fix:

1. **Say the expected total before the run.** Start from the total of the code before this slice: the full run that closed the last
   slice, or a run of the last commit in a separate worktree. Add the new tests once, and subtract those removed on purpose.
2. **Run the whole suite** and every other check the CI file runs, but no step that deploys or publishes. If someone else runs the
   full suite, the slice is not done until that run is read.
3. **Find the new test in the output**, and quote the line from when it failed.
4. **Compare.** The total equals the expected one and nothing failed. A lower total means **not done**, however green it looks. Look
   for a file that was not loaded, a skip, a filter or a name the runner does not pick up. Write no commit message yet, not even
   one for later. A higher total needs an explanation.
5. **Read the count as CI reads it.** A loose search can match the line with the passed or skipped tests instead.

## Is it real and connected

Before the full run, for each new or changed function or class:

1. **It has a body.** No `TODO`, no `pass`, no fixed answer. This works in any shell and also reads new files:
   `git grep --untracked -nE "TODO|FIXME|NotImplemented|not implemented|(^|:)[[:space:]]*pass[[:space:]]*$" -- <the files of this slice>`.
   A hit in a line you added counts. No output is a pass only when every file name is right.
2. **The player can reach it.** Name the scene, input, menu or command that calls it, with file and line. When only its test calls
   it, it is not connected. When the player starts it, name the button or key. The words on that button say what it does.
3. **It works in the shipped game.** One test reaches the new rule through the settings and commands that ship, with no field set
   by hand. If no such test is possible, the report begins with "not active in the shipped game".

One "no" means the slice is not done.

## Evidence for a claim

| Claim | What shows it |
|---|---|
| "Slice done" | the done gate |
| "Tests pass" | scripts, tests and failures of this session, beside the expected totals |
| "Bug fixed" | the test fails without the fix and passes with it |
| "Builds clean" | the build line with no warnings |
| "Scene works" | the line from the scene check, and a screenshot you opened when it is visible |
| "Export works" | the check of the exported game, not the exit code |
| "Feels right" | the player's note, never yours |

Evidence comes from this session. Run a claim from an earlier session or another agent again, or mark it as not checked.

## The commit and the run log

Follow the project's own form. Without one:

```
<area>: <what changed, at most 72 characters>

Why: <the line of the spec, or the bug>
Cause: <for a fix>
Evidence: <scripts>/<tests> passed (expected <n>/<m>), 0 warnings
Changed from the plan: <what, or nothing>
```

Commit only after a yes. Read `git status` first, name the files you stage, and leave out work that is not this slice's
(`git commit -m "<message>" -- <files>` takes only the files you name). Never commit a red suite. The run log (`RUN-LOG.md` or the project's own) gets one dated line per slice
with the evidence and the commit. Correct a wrong line with a new one below it.

## Exit: closing a milestone

1. **Work every figure out again** from raw counts, now.
2. **Run the proof the spec named.** If it fails, the milestone is not finished. Then break a few of the new rules on purpose
   (`slice-and-test.md`) and report which ones no test noticed.
3. **Get a second reader.** Someone, or an agent in a fresh session, who did not write the code compares the diff with the spec and
   only reports. Another AI model is better than the same one. Say which it was. The report has four parts: fixed, put off, checked
   and fine, accepted risk.
4. **For a format or interface that is now fixed:** delete its source in a scratch copy, see that the compiler finds every user, and
   write down what no test would notice.
5. **What was put off** has a name and an owner. Say when it was put off before.
6. **Say what guards the riskiest change:** the compiler, a CI check, or only a human eye.
7. **State the smaller true thing:** what can be reached, what was checked, what is not built. List every command and setting the
   game's logic accepts and find the control that uses it. One without a control is a finding, unless a short list gives its reason.
   Look for a second command that does the same before you call it missing.
8. **List the steps only a person can do** (an account, a store setting, a certificate), each with the exact place or command and
   what does not work until then. Never mark one as done.

The verdict on the gate is godotsmith's `gate`, or the person's. Never pass your own work.

## The exported game

An export can exit 0 and hold no code. After `godot --headless --export-release "<preset>" <output file>`, check that the package
is there and, for C#, every assembly it needs. Update that list in the commit that adds an assembly. Then start the exported game
once and look for the line it must print.
