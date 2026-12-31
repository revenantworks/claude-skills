# Spec and plan

Read this for `spec` and `plan`. Leave out every section that has nothing in it.

## Contents

- Size
- The spec
- Trials
- The plan
- Slices that need more care
- Where the files live

## Size

| Size | Signs | What you write |
|---|---|---|
| **Small** | one behaviour, the change fits in a sentence | one slice, no spec, no plan |
| **Medium** | one system, a few files | a short spec, a plan of 2 to 6 slices |
| **Large** | a new border between systems, a save or network format, a milestone others build on | a full spec, trials first, a plan with stops, `exit` at the end |

An answer may make it larger, never smaller.

## The spec

Read the code first. Turn each vague wish into something that can be measured.

```markdown
# Spec: <title>

Size: <medium|large> · Status: draft, waits for approval

## Outcome
<what a player can do or see afterwards>

## Proof
<the one thing that becomes true, and how someone else checks it>
Example: "A save from build 41 loads in build 42 with every unit in place. `SaveCompatTest` loads `saves/b41.json` and
compares the state hash."

## Contract
<inputs, outputs, file formats, what happens when it fails>

## Limits
- Always: <rules the code must keep>
- Ask first: <changes that need a yes, such as a new save format>
- Never: <such as global randomness in the simulation>

## Where tests attach
<agreed before any test is written>

## Not included
## Assumptions
<each marked: said, read, or assumed>
```

A record of settled decisions (`GRILL-<slug>.md`) is the source when there is one. What is settled there fills the contract and
the limits. What is open stays a question.

Save the spec, then **end your turn**. Approval is a clear yes to the file.

## Trials

A trial answers one risky unknown before the plan depends on it. It uses the real thing: a real export, a real device. Mark the
answer as **seen** or **read about**. Only "seen" may carry the plan. Write down how the trial used the thing. If the real code later
uses it in another way, run the trial again.

## The plan

Change no code. Order: trials, then slices by dependency, then the riskiest first. The drawing comes last.

```markdown
# Plan: <title>

Spec: <path> · Slices: <n> · Stops after: <ids>

| # | What the player notices | Failing test first | Command | Line it must print | Files | Size |
|---|---|---|---|---|---|---|
| 0 | Trial: the exported game starts and moves a unit | none | `godot --headless --export-release "Linux" build/game.x86_64`, then run it | `[S0] MOVE OK` | none | S |
| 1 | One unit moves one tile on command | `Unit_moves_one_tile_on_move_command` | `dotnet test --filter Unit_moves` | `Passed! - Failed: 0, Passed: 1` | `src/Sim/Unit.cs` | S |

## What slices hand to each other
- Slice 1 makes `Unit.MoveTo(Vector2I)`. Slice 2 uses it.

## Rules for every slice
## What no planned test covers
```

An export command names the **output file**, not a folder, and its folder must exist.

Sizes: S is one file and its test, M is a few files. Anything larger is split. After two or three slices comes a stop: all checks,
then the person. Never overwrite an unfinished plan. Add a dated section.

## Slices that need more care

- **The slice changes behaviour that older tests expect.** Search all tests for the texts, names, states and values it changes, and
  for "not yet" and "planned". Those tests change in the same commit and count in its size. List each one with what happens to it.
  Delete none silently. A test that fails for another reason is never edited to pass.
- **It changes a design constant.** Its reach is every reader and every test that copied its value. Search for the number too.
- **It makes a step reachable** (an unlock, an import). Its proof is the state at the end of a run that goes on past that step.
- **It scales or regroups values a save depends on.** It gets a test that loads a save from before the change and checks a relation
  that must still hold.
- **Its test needs a screen or a page.** Check first that the test runner can do that. If not, move the logic to a plain function
  and test that.
- **It moves stored results of a simulation** (state hashes). Several such slices can share one renewal at the end: godotsmith
  `determinism-and-state.md` section 3a.

## Where the files live

Where the project keeps such files. If it has no place: `SPEC-<slug>.md`, `PLAN-<slug>.md` and `RUN-LOG.md` at the top.
