# Cause: why is it red

**Read this file when:** `landwright cause` runs, a check is red and nobody can say why, or a first fix did not hold.

It is for a check, a test or a run that is red without a known cause, in any repo. A bug that a user or player sees is slicesmith's `fix`, when it is installed. Both stop after three failed fixes.

A fix for a cause nobody proved is a guess. It can turn the check green and leave the fault in place.

## The order

1. **See it fail.** Run the smallest command that shows the fault, and keep its exact output. It fails only sometimes: run it until you have seen it fail a few times, and write down how
   many failures in how many runs. It fails only on another machine: list what differs (system, versions, environment, order of the tests, clock). Never saw it fail: propose no fix, and report
   what you tried.
2. **Read the first error, whole**, and the lines it names. Later errors often follow from it.
3. **Ask what changed** since the last green run: `git log`, `git diff`, new versions of tools and packages. Many commits in between: let git search, in a clean tree or a worktree of its own.

   ```
   git bisect start <bad sha> <good sha>
   git bisect run <command>
   git bisect reset
   ```

   The command must exit 0 when the commit is good and 1 when it is bad; 125 means "cannot tell, skip". The test must exist in the old commits too: if it is new, keep a copy outside the repo and run that. A fault
   that shows only sometimes needs a command that runs it often enough to be sure.
4. **Follow the wrong value back** to the place that made it. The line that breaks is seldom that place. Compare with a case that works, and list every difference before you drop one as harmless.
5. **Say one cause in one sentence**, and what must be true if it is right: "the test reads the clock twice, so it fails when a second passes in between; with a fixed clock it never fails".
6. **Test that one idea**, and change one thing. Wrong: undo the change first, and write down what it ruled out. Two changes at once prove neither.
7. **The cause is proved. Did the user ask for a fix?** If they only asked why, undo your test change, report and stop here. Else go on.
8. **Write the test that fails for this cause** and see it red. Then fix, and see it green. For a fault that shows only sometimes, one green run proves nothing: run it several times more often than it took to see the fault,
   and report both counts. Commit the fix with its test on the branch. Landing it is a separate request.
9. **Look for the same fault elsewhere.** Search for the pattern, not for the file.

## Stops

- **Three fixes did not hold: stop fixing.** Then the design is usually wrong, and not the line. Hand over the causes you tried, what each one ruled out, and the question about the design.
- **Never** make it green with a longer wait, a looser check, a skipped test or a retry, unless the check itself is proved wrong. Then say so and show the proof.
- **Never print secrets or personal data.** Remove your debug lines before the fix is committed.

## Report

The command that shows the fault · the cause, in one sentence · the proof (red before, green after, with counts) · the test that now guards it · where else the pattern was found · the ideas ruled out, one line each.
