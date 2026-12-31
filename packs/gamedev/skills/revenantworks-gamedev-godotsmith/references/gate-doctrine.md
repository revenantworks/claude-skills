# Gates: when a milestone may close, and who closes it

Read this for `gate`, and in `review` when a change takes effect later than the test runs reach.

## Contents

1. Two kinds of gate
2. Four verdicts
3. Work the figure out again
4. The sheet for the player
5. Ways a gate goes wrong
6. Which worlds the figure covers
7. Which change caused the figure

## 1. Two kinds of gate

**A machine gate** rests on measurements: tests pass, counts match, the linter is clean. A machine may close it.

**A judgment gate** rests on a person: is it fun, does it read well, is the pace right. **No number of green checks closes
it.** Most gates are both. The machine half closes first and gives the person the sheet for the other half.

**Parked is not passed.** A gate set aside is still open and still blocks what it blocked. Starting the next milestone
without it needs its own written decision. Never read one out of "set it aside for now".

## 2. Four verdicts

| Verdict | Means |
|---|---|
| **PASS** | measured, and it meets the bar as written |
| **FAIL** | measured, and it does not; say by how much |
| **UNMEASURED** | nobody measured it, or the run never happened |
| **PARKED** | put off on purpose; say what opens it again |

UNMEASURED is an answer of its own. Written as FAIL it invents a defect. Written as PASS it invents a measurement.

## 3. Work the figure out again

A summary line is what the last step says about itself. Before you rule:

1. **Name the raw numbers.** Not "frame rate" but frames counted, seconds passed, and the scene, load and build.
2. **Calculate from them.** Not available means UNMEASURED.
3. **Write the conditions beside the figure.** `4.24 ms/frame` says nothing. `4.24 ms/frame with 300 people, headless, debug
   build` can be checked.
4. **Compare with the bar as the plan wrote it**, not as someone remembers it.

- **A narrow pass is suspect.** When the margin is smaller than the noise, look at the mean, the median and the middle of the
  runs. Fix the rule before you add runs, never after you saw them.
- **An expected total is a figure too.** Count the tests a brief lists before you believe its "+9".
- **Set a CI time limit from measured step times**, not from the number of tests. When a step reaches 80% of its limit, raise
  the limit in the same change.

## 4. The sheet for the player

Write it for someone who has read nothing: how to start and what to press, a numbered list of things to look at, **what is
already known to be wrong**, the raw figures with their conditions, and an empty space for the verdict. Review the sheet
too, last, after everything it describes is final.

## 5. Ways a gate goes wrong

- **The one who built it also passes it.**
- **The bar moves until the result fits.** If the bar was wrong, say so and get a decision.
- **The failing check is deleted.** Keep it visible instead (`ci-guards.md` section 3).
- **A report is taken as proof.** Look at the commit, run the count again, open the file.
- **An asset is compared with the program that made it.** Both can be wrong in the same way. Compare it with what the README
  or the store page promises.
- **A green bar rested on a defect.** When a fix turns it red, find out why it was green before you blame the fix.
- **Silence is read as progress.** A stopped run says nothing. Read its log before you assume it still works.
- **A time limit nobody measured.** Your tool may cut off a long command. Run it in the background, write a log, and split
  the suite by a table of measured times.

## 6. Which worlds the figure covers

A handful of fixed seeds is a smoke test. It says what those worlds did.

- **Test the worlds a player can get.** If the start can be rolled again, take a sample of everything the roll can give.
- **A rule that needs a river or a drought** is tested on seeds that were searched for one. Say how they were found.
- **Measure the spread first**, before you tune anything on it.
- **A change that acts later than the tests run is invisible to them.** They stay green because they never reach it. Run it
  past that point, over many worlds, before the merge.
- **Run the cheap behaviour tests before the long measurement.** They catch real faults in minutes.

For a balance rule read `design-and-balance.md` as well.

## 7. Which change caused the figure

- **Run the comparison before you predict it.** A prediction is not a result.
- **Prove the cause by undoing it.** In the new code, turn back exactly the thing you name. If the old value returns, that is
  the cause on that platform. If it does not, there is a second cause.
- **Holding a value by hand shows the place, not the cure.** Name a repair as the cure only after the repair itself ran, on
  the same seeds and on a new one.
- **Judge a rule with the rule switched off.** A thing has a cost to build and an effect once built. Compare never built,
  built with its rules off, and built with its rules on. Never blame a rule that was not switched off.
- **Renewed expected values** need the table in `determinism-and-state.md` section 3a.
