# Honest figures: speed measurements and test probes

Read this before you take or judge a speed figure, and when you write a small throwaway script (a probe) to answer one
question.

## Contents

1. Before you trust a figure
2. Is it slower than before?
3. The noise and the age of a baseline
4. Did the run reach the changed code?
5. Which renderer
6. Probes

## 1. Before you trust a figure

- **Give the first call and the later calls.** A cache can make the later ones thousands of times cheaper. The player feels
  the first one.
- **Measure the case the claim names**, with the same load, seed and build, before you call it wrong.
- **Check the reader with a known value.** A script that reads a figure out of a log may read the bar instead. **A figure
  exactly equal to the bar is suspect.**
- **Work per frame needs a frame figure.** A test of the simulation never runs the HUD. Several changes that each report
  "no change" per tick can add most of a millisecond per frame.
- **Room that is left comes from the newest figure**, with its commit. Small losses add up.

## 2. Is it slower than before?

A machine drifts during the day. A "before" from the morning and an "after" from the evening can show a loss that is not
there.

- Put the base in a separate worktree and run base, change, base, change. Change the order each round. At least three of each.
- Report the rounds, both ranges, and the lowest and middle value of each.
- Write the bar as "change minus base, measured together", not as a figure from last week.
- **Before a fixed limit blocks a merge, time the base again in the same session.** If the base breaks the limit too, the
  machine changed and not the build.

## 3. The noise and the age of a baseline

Run the base three times and write down the spread. A limit narrower than the spread stops good builds by chance, so it can
only advise. Say so. Do not quietly widen it.

A baseline from before a new engine, driver or machine is measured again. A comparison with it is UNMEASURED.

## 4. Did the run reach the changed code?

**A speed test proves nothing about code it never runs.** Before you read the difference, name the ticks in which the changed
code runs and check that the timed part covers them. A change that acts only at night, timed over the first 600 daylight
ticks, reads "no difference" and means nothing.

A quick test: when the state at the end is the same byte for byte with and without the change, the changed code did not run.
Give the harness a mode for that part (`--night`) instead of a note.

## 5. Which renderer

Answer with a table of frame times. Godot can start with another renderer for one run, without a change to the project:
`--rendering-method forward_plus`, `mobile` or `gl_compatibility`, with `--disable-vsync`. Write down resolution, graphics
card and engine version. On a desktop start with Compatibility, and move to Forward+ for a feature it lacks.

Two cameras that fade into each other take their zoom from one owner in the same frame.

## 6. Probes

A probe that answers the wrong question looks like one that answers the right one. So its output shows what it did:

- **A reason for each thing that did not happen:** `hut 3 idle: no builder in range`. "2 of 5 built" hides the reason.
- **Count where it happens.** Food at the end minus food at the start leaves out what was eaten. Count at the call that makes
  it.
- **Print the settings that were really active**, read from the class under test. A switch set on the wrong object runs the
  old game under a new name.
- **Name every input in the header:** seed, start, days, speed, switches.
- **Use the names of an enum, never the numbers.** The numbers move.
- **Work out one figure a second way** before you trust the table.
- **A bot that plays the game is the first suspect.** Compare one world's raw log with the table before you report a fault in
  the game.
- **"No difference in a million inputs" needs inputs that can differ.** Plant a wrong formula first and see it caught. Values
  from the engine's random functions are too round to show rounding errors.
