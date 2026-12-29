# Same input, same result: randomness, saves and expected values

Read this in `review` for code that must repeat exactly, for saves and state hashes, and when expected values have to be
renewed.

## Contents

1. Randomness
2. What a save holds
3. State hashes
3a. Renewing expected values
4. Fixed step and frame step
5. Typed state

## 1. Randomness

Never use the global random functions on a path that must repeat. Any other call to them changes every result after it, and
the fault shows up days later as "the seed stopped working". Use a generator with a seed that belongs to the game state, and
save it with the state. Add a CI check that searches for the global calls: this rule breaks without a sound.

A draw that must *feel* fair may use a shuffled bag instead of independent draws. It still takes its numbers from that
generator.

## 2. What a save holds

The same state must give the same bytes.

- **Sort the keys.** Write lists in a fixed order.
- **Round before you store or format a float.** `"%.1f" % 61.25` can print 61.3 on Windows and 61.2 on Linux. Use
  `snappedf(x, 0.1)` first, or store a whole number.
- **A field that is not saved** needs a reason. Name who writes it and who reads it. Written during the day and read at the
  end of the day means it is state, so save it. A counter that is not saved reads -1 (unknown) after a load, and every reader
  knows that value.
- **A migration assumes how the world changed.** One that doubled every position is wrong once a later change scales only
  part of the world. Read all migrations again when a change splits a shared factor. Test with a save from before the
  change, and check a relation that must still hold, such as closed wall joints, not only that the file loads.
- **A cache key holds everything the cache reads.** With only the seed as key, one world gets another world's answer. Test
  two worlds built on one base.

The file side (where to write, versions, half-written files) is `systems-and-export.md` section 1.

## 3. State hashes

Run to a tick, hash, save, load, hash, compare. Then run both far on and compare again. The second comparison finds state that
loaded wrongly.

- **Say which fields the hash covers.** A field nobody listed can be missing for months.
- **Save in the middle of a day**, when the daily counters are not at their defaults.
- **Load in a new process.** Values kept in memory by the process that saved can hide a fault.
- **Name the fields in the test.** A loop over the whole catalogue changes every expected hash when someone adds one item.
- **A hash after many ticks of float maths belongs to one platform.** Store it per platform (`OS.get_name()`) and fail, never
  skip, on a platform without a value. Or test the property instead: the same over two runs, and over save and load.
- **The engine's own maths functions differ between builds too**, `wrapf` and `snappedf` as well as `sin`. Send them through
  one module of your own, or prove them equal.
- **When a hash differs, write the state out as text on both sides and compare.** The hash says "different". The text names
  the field.

## 3a. Renewing expected values

A change to the simulation moves expected values such as hashes. An **off switch**, used only in tests, turns the change off.
Its job: with the switch on, every old value comes back.

- **All of them come back, not most.** If 5 of 9 return, the switch does not cover something the change touches. Nobody can
  say which change moved the other 4. Stop and find the leak first. Never copy the new values out of the failure lines.
- **The switch must do something.** Show that the feature acted in at least one test. Otherwise on and off read the same.
- **Renew with a table**, one row per value: old value, new value, which switch moves this row alone, all switches on. Name
  the commit the old values came from.
- **Let the suite check it.** Keep the old values as a second table that the test uses while the switch is on.
- **Measure again after each merge that renewed values itself.** Take each platform's values from that platform.

**Several changes at once.** When each has such a switch, build them on one branch and renew once:

1. Each change shows that all old values return with its switch on. It gets its own review before the next one builds on it.
2. The last step renews all values once, with the table. That is one measurement per platform and one CI run.

Do not stack when a switch cannot bring back all old values, when there are more than about four changes, when a design is
still open, or when one change must go out first.

## 4. Fixed step and frame step

Simulation runs in the fixed step. Animation, menus and camera smoothing run in the frame step. Mixed up, the game plays
differently on another machine. Never write a physics body's position during normal movement. Teleporting is the exception,
and the code should say so.

Work added inside a loop over all entities is measured with a realistic number of them (`perf-figures.md`). A test scene is
too small to show it.

## 5. Typed state

Give a type to every dictionary that is saved or shared between modules. Otherwise a typing error in a key shows up only
while the game runs.
