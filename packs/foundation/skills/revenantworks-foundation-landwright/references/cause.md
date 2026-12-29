# Cause — why is it red

**Read this file when:** `landwright cause` runs, a check is red and nobody can say why, a fix did not
hold, or the red-run loop is about to try a second fix.

A fix for a cause nobody proved is a guess. It can turn the check green and leave the fault in place.

## The order

1. **See it fail.** Run the smallest command that shows the fault, and keep its exact output. It fails
   only sometimes? Run it ten times and write down how many. It fails only on another machine? List what
   differs: system, versions, environment, the order of the tests, the clock. No failure seen, no fix:
   report what was tried.
2. **Read the first error, whole.** Later errors often follow from it. Read the lines it names.
3. **Ask what changed.** `git log` and `git diff` since the last green run, new versions of tools and
   packages included. Many commits in between: `git bisect run <the command from step 1>`.
4. **Follow the wrong value back** to the place that made it. The line that breaks is seldom that place.
   Compare with a case that works, and list every difference before dropping one as harmless.
5. **Say one cause in one sentence**, with what must be true if it is right: "the test reads the clock
   twice, so it fails when a second passes between them; with a fixed clock it never fails".
6. **Test that one idea**, changing one thing. Wrong: undo the change before the next idea, and write down
   what it ruled out. Two changes at once prove neither.
7. **Write the test that fails for this cause** and see it red. Then fix, and see it green. A test that
   was never red proves nothing.
8. **Look for the same fault elsewhere**: search for the pattern, not for the file.

## Stops

- **Three fixes that did not hold:** stop fixing. Three misses in a row usually mean the design is wrong
  and not the line. Hand over the causes tried, what each one ruled out, and the design question.
- **Never** make it green by a longer wait, a looser check, a skipped test or a retry, unless the proved
  cause is that the check itself is wrong. Then say so, and show the proof.
- Print secrets and personal data to nobody: a debug line leaves with the fix.

## Report

The command that shows the fault · the cause, one sentence · the proof (red before, green after) · the test
that now guards it · where else the pattern was found · ideas ruled out, one line each.
