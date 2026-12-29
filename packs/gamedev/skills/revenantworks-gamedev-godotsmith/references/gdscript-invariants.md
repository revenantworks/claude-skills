# GDScript rules that the code states and does not keep

Read this when a comment, a constant or a class description promises something, or when you write the test that holds it.

## Contents

1. A constant nobody derived
2. One path for one job
3. The test that cannot fail
4. A same-seed check
5. Sentences that are measurements
6. Changing a function's parameters

## 1. A constant nobody derived

A limit was chosen once and never compared with the thing it limits. It works until someone reaches the end of its range.

Example: three views fade in and out around centres that lie `2.0` apart, and hide below an alpha of `0.01`. A key narrows
the bands, stopped at a bare `0.4`. After ten presses all three views are hidden and the screen is empty.

A better number is not the fix. Write down where the number comes from:

```gdscript
## The worst place is halfway between two centres. A view is CENTER_SPACING / 2.0 away there, and its alpha is
## 1.0 - (CENTER_SPACING / 2.0) / band_width. That must stay above ALPHA_VISIBLE_FLOOR, so band_width > 1.0101...
const CENTER_SPACING := 2.0
const ALPHA_VISIBLE_FLOOR := 0.01
const MIN_BAND_WIDTH := 1.1
```

Let the views read `ALPHA_VISIBLE_FLOOR` instead of their own `0.01`. Then test the calculation, not the value:

```gdscript
var derived: float = (CENTER_SPACING / 2.0) / (1.0 - ALPHA_VISIBLE_FLOOR)
assert_gt(MIN_BAND_WIDTH, derived, "must stay above the width at which the midpoints hide")
```

Drive every adjustable value to both of its limits in a test, and check that the game still works there. Before you build a
rule about distances, put the values that work together in one table and check the inequality.

## 2. One path for one job

A class says that every departure goes through `_depart`. One branch calls `people.remove_at(i)` itself, and the load that
person carried is gone. Search for the call the path wraps (`remove_at`, `erase`, `free`, a direct write) and check that each
hit is inside the path. Fix the branch, not the sentence.

## 3. The test that cannot fail

A test that always passes looks the same as one that cannot fail. Add a **positive control**: the value that used to break
it, which must be caught.

```gdscript
func test_the_sweep_catches_a_band_width_below_the_floor() -> void:
	var bc: BandController = autofree(BandController.new())
	bc.band_width = 0.9
	assert_lt(_max_band_alpha(bc, 0.0), BandController.ALPHA_VISIBLE_FLOOR, "nothing drawn")
```

- **"X is not used" also passes when X was never built.** Check that X exists first. Add the matching case in which it *is*
  used, made by the same helper.
- **"Nobody carries too much" passes on a day nobody carries anything.** Check that someone did.
- **"A lost input is recovered" must first show that the input was lost.**
- **"The text holds no control character" passes on an empty text.** Check a line that must survive.
- **A forbidden write must not be stopped by `assert`.** A failed `assert` prints `SCRIPT ERROR`, and a good CI fails on that.
  Use a plain check with `push_warning`, and test that the value did not change.
- **A size taken from the design is a claim.** Measure it in the engine before a test uses it.

**Values only the finished code can produce**, such as a state hash or an arrival tick: build the code first, measure the
value under named conditions, and write it down with them. Then change it once to see the test fail. Say in the commit which
tests went this way and why.

## 4. A same-seed check

Run it as its own headless script, as a required CI job: run to a tick, hash, save, load, hash, compare, run far, compare again
(`determinism-and-state.md` section 3).

- It counts as test coverage. A search in `tests/` alone will call its functions untested.
- Hold every clock it reads, also timers in the display code. Repeat it with a second frame length.
- A test that uses "the busy camp on day 60" first checks that the camp is alive and busy.

## 5. Sentences that are measurements

- "Nothing is lost on the way" is a test that adds up the goods before and after.
- "The longest label fits" is tested with the largest value each field can hold.
- "All positions lie on the grid" is tested over all positions, not three.
- "Never" needs a time and a set of seeds: "never within 60 days on these ten seeds".
- "This task fits in a day" is tested at the slowest speed the rules allow.

## 6. Changing a function's parameters

GDScript accepts an old call when the next parameter has the same type. Remove `seed: int` from
`camp(seed: int, heads: int = 300)`, and an old `camp(1337)` builds a camp of 1,337 people without an error. Rename the
function, so that every old call fails, or search for every call and fix all of them in the same commit.
