# Design and balance: is the claim measured?

Read this in `review` for a new rule, a rescue rule or a tuning value, and in `gate` for a balance figure. It checks whether
the claims about a rule were measured. Whether the game is fun stays the player's judgment.

## Contents

1. Units
2. A claim is measured
3. Rescue rules: survival or grace
4. What a comparison must include
5. Switches and fixes

## 1. Units

When a game unit stands for a real one, write the conversion first, in one constant ("1 unit = 100 m"). Calculate every other
figure from it.

## 2. A claim is measured

- **"This cannot starve" is one small test run**, also in a pure review. The answer has a time in it: "not within 60 days".
- **"The yearly total stays the same" is calculated before the test is written.**
- **"Set X to this range so that Y" is tried across the whole range.** The value and its effect may never fit together.
- **Reaching a step is not surviving it.** A run that ends when the second village is founded shows only that it can be
  founded. Run on for at least one full cycle past it (a season, a harvest, a year) and report how things stand at the end.
  Compare with the same seeds without the step. Until then the step is neither ready nor harmful: nobody measured it.
- **A figure from a world that no longer exists is struck**, also where another page uses it as a target.
- **Strong words are checked.** Search the design for *always*, *never*, *every* and *only*, and compare each with what the
  rule does.

## 3. Rescue rules: survival or grace

| Shape | When it acts | What it is for |
|---|---|---|
| **Survival** | early and often, at any shortage | carries a healthy system through a dip |
| **Grace** | late and visibly, after a long failure | gives a dying system one last chance |

The same rule can do harm in one shape and nothing in the other. One ration rule that acted at every shortage emptied a full
store and killed the colony. The same rule after three days without food did nothing to a healthy colony.

A review of a rescue rule says four things, in these words:

1. the shape it has now, **survival** or **grace**;
2. the shape the design wants, and the trigger that follows from it;
3. what must be measured before any tuning: both shapes, over many worlds, not one run;
4. the way back: the harmful shape, by name.

A smaller amount is never the fix on its own. Until that is measured the rule is neither fine nor broken. The cause is a
guess, and the reply says what each result would mean.

## 4. What a comparison must include

- **The thing that unlocks, locked.** Two options that tie can split once the building is not available.
- **The rule on, the rule off, and the thing adopted later** (`gate-doctrine.md` section 7).
- **Many worlds**, not the fixed test seeds (`gate-doctrine.md` section 6).
- **Every end state of a conversion**: all raw, all converted, empty. Test each consumer at each one. A consumer that reads
  only one part gets nothing when the other part has everything, and it looks like a shortage.
- **Two fixes alone and together.** Each can do harm alone and help as a pair.
- **The noise.** When a trivial change moves the figure across the bar, report the spread and test more worlds.

## 5. Switches and fixes

- **Try the feature switched on before you merge it switched off.** Off by default is cheap only when it works once on.
- **Run the comparison before you promise its result.**
- **A fix is measured beside the simple fix it replaces**, with a trace of each.
- **Read day and season lengths from the code**, never copy them from an older design.
