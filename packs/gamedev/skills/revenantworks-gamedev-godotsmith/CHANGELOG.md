# Changelog — revenantworks-gamedev-godotsmith

## [1.1.19] — 2026-12-24

- A frame cut from a VRAM-compressed sheet comes back blank at the size of its region, not uncut (observation 1019)

## [1.1.18] — 2026-12-24

- counting drawn frames: an empty frame of a VRAM-compressed sheet reads as drawn, so a copy of the sheet is unpacked before the frame is cut (run on Godot 4.8; 1019)

## [1.1.17] — 2026-12-24

- a check that compares an asset with its own generator proves the copy, not the product; the drawn frames of an animated sprite are counted against the promised number, and an empty frame passes only when declared (1019)

## [1.1.16] — 2026-12-24

- Evals: the runs of the native suite stand in `evals/RESULTS.md`, one line a run, with the version, the CLI and the full model id. No text of the skill changes.

## [1.1.15] — 2026-12-24

- a stand-in for a repair shows where a loss passes, not that the repair cures it

## [1.1.14] — 2026-12-24

- the rework mode's limits stand here again, not only in another pack

## [1.1.13] — 2026-12-24

- evals: case G16 is judged by its judge alone; its word check passed wrong answers and missed right ones

## [1.1.12] — 2026-12-24

- design-and-balance.md: a run that proves a step reachable goes on past it and reports the end state against the same seeds without the step; eval case G16

## [1.1.11] — 2026-12-24

- evals: the shard-proof and nightly-set checks accept a right answer in other words (unproven, never finished, the full all set)

## [1.1.10] — 2026-12-24

- godot_check.py --one <file> runs one GUT test file with the project's hooks and fails when more than that file ran

## [1.1.9] — 2026-12-24

- SOURCES.md: the parity register read again; the largest Godot set now covers tests, and moved to a new name

## [1.1.8] — 2026-12-23

- description: writing or fixing game code is slicesmith's; suite rows for the upgrade rule, threads and a milestone exit

## [1.1.7] — 2026-12-23

- gut-traps.md: the count of inner test classes on disk now sees the two-line form (`class TestX:` with an indented `extends`), which GUT counts as a script
- mods.md: the mods refuse two things, not one

## [1.1.6] — 2026-12-23

- project-hygiene.md: read a WAV's loop mode back after the import (Forward is 2 in the file, 1 when loaded); one eval prompt header is quoted so YAML can read it

## [1.1.5] — 2026-12-23

- lifecycle-and-safety.md: `super()` is for a parent script that defines the callback; on an engine
  class it is a parse error. Which lambdas and C# signals stay connected is now exact.
- test-tiers.md section 10: a self-hosted runner is for a private repository only. H9 says so too.
- ci-guards.md section 1: `set -e` no longer ends the step before the "no Tests line" message.
- The import is no longer called the only tool that reports a parse error; `--parse-all` is the
  full check. godot-mcp is no longer named as a test runner.
- Added, one rule each: a default that lives only in the source repo, a failure on one engine
  version, inner names that hide engine types, a resize loop, a new export platform, keys sent to a
  device. Repeated rules and stories were cut to pay for them.
- Two shard graders passed on words from the prompt; they now ask for the ruling. The one-file case
  has a skill-fired grader.
- SOURCES.md: three rivals read again; the margin no longer claims a failed load.

## [1.1.4] — 2026-12-23

- `godot_check.py`: the suite run fails on a file Godot could not open, find or load, and on a
  test script GUT ignored. It used to pass with these in the log. The import step and
  `--parse-all` keep the three old markers. `--benign FILE` drops known harmless lines, matched
  whole, and prints how many went.
- `godot_check.py --script` can pass: it is judged on exit 0, no marker and an optional
  `--expect-line`. It used to demand a GUT summary no plain harness prints. Totals given with it
  are still checked.
- GUT's `Scripts` counts inner test classes too. The reconciliation, trap D1 and the one-file rule
  now say so; a correct one-file run was called the wrong command.
- `mods.md`: names the one thing `shroud` refuses.

## [1.1.3] — 2026-12-14

- references/gate-doctrine.md section 5: a green bar held up by a defect. When a fix turns a green bar red, find why it was green first and report the bar as unmasked with that cause, not as a regression. Observation 0829.

## [1.1.2] — 2026-12-08

- references/ci-guards.md: new section 7, "What a green guard proves", from the 2026-12-06 weekly review: each new guard is seen to fail once, guard values come from the real source, timing figures carry their baseline, and input checks start from the player's own input. Observations 0777, 0778, 0783, 0784.

## [1.1.1] — 2026-12-02

2026-12-02 (observation review; observations 0759, 0762, 0768):

- `scripts/godot_check.py --parse-all`: a parse in which Godot itself crashed (a signal or a Windows 0x8… / 0xC… status, with no error marker) runs once more and prints a note; a second crash, an error marker, a plain nonzero exit, a timeout and a run someone stopped still fail the file. `ci-guards.md` says the same, and that a note on the same file twice is a finding. A crash under machine load had turned an unrelated land red. Three new tests.
- `gut-traps.md` section 3: a teardown restores a switch from the registry's default, never a literal.
- `test-tiers.md` section 10: a fixture kept per platform is retaken for every platform CI runs, in the same commit.

## [1.1.0] — 2026-11-29

2026-11-29 (owner ruling, rework mode): `test-tiers.md` section 10 gains the Godot form of
landwright's C19: during a major rework new rules sit behind a default-off project setting, safety
checks always run, old pins are re-measured once per playtest checkpoint, and the full suite runs
at each land.

2026-11-29 (a two-game CI review; owner ruling 2026-11-29 that no nightly is assumed): new
`test-tiers.md` section 10, sharded CI. A heavy GUT suite runs on the self-hosted runner, which
is also the Linux gate a Windows stamp does not replace; balance is measured before it is tuned
and slots equal real cores; a sharded green proves every shard ran (scripts each once, test totals
equal to the guard's count, no shard with 0 tests, a missing summary line or a parse error); each
shard has a deadline from the duration table and names itself when killed; the table is
refreshed from green runs; import runs once, cached on content. T3 no longer leans on an overnight
run: a sim or core land runs the full fixed-seed set, a view-only or docs-only land the gate set, a
playtest build the full set. The description names the shard proof and hands CI time to
landwright (seam row updated in the registry). Cases H8-H11 and trigger rows 33-34. Version
unchanged: the bump waits for the pack release.

## [1.0.2] — 2026-11-24

- 2026-11-20 observer review (observations 0465, 0467, 0479, 0485, 0509, 0527, 0707, 0723):
  `gut-traps.md` §4: the per-worktree user folder, keyed uniquely, and `--headless` does not
  stop `OS.alert`; `ci-guards.md`: a sha-skip guard needs a fast-forward, and a font-width
  constant states its platform; `structure-and-wiring.md` §8: pin enum kinds by name, grep both
  `size()` pin shapes after an append, commit a new script's `.uid`.
2026-11-20 (weekly observation review, slice b; observations 0639, 0668, 0696, 0697, 0700): `ci-guards.md` section 2 takes an exact check's expected total from the base tree, never a floored doc line; section 4 adds a retry on toolchain fetches and the per-platform fixture pair. `determinism-and-state.md` covers every native float builtin and diffs the hashed state before estimating. `probes.md` makes a bit-equality probe prove its inputs can fail. SKILL.md unchanged.

- test-tiers §1: process spawns per test as a cost class on Windows (#0568); ci-guards §3: a new skip gate finds old silent skips, a skip guarded on a tracked file skips everywhere (#0490)

## [1.0.1] — 2026-11-13

- reference updates from the 2026-11-09 review

## [1.0.0] — 2026-10-01

2026-11-09 (weekly observation review, slice b; observations 0478, 0484, 0486, 0493, 0494, 0501, 0502, 0506, 0516, 0520, 0524, 0548, 0549, 0554, 0565, 0599, 0608, 0617, 0621): `gut-traps.md` section 4 says `-gselect` is a substring match (keep the `.gd` suffix) and a one-script run with no summary is no run (the `ClassName.call` parse drop, reproduced on Godot 4.7.2); section 3 excuses a known-red base by test name, never by script, and checks a union-merged `.gd` file for duplicate functions. `gdscript-invariants.md` section 3 pairs an absence check over transformed output with a survivor line (the `\u0000` RegEx trap, reproduced), section 5 holds every clock a harness reads and makes a live-run fixture assert its premise, section 6 counts line endings as bytes, never with a shell grep. `determinism-and-state.md` rounds in the engine before formatting, runs a round trip's load in a fresh process, and gives every control a witness that the feature fired. `systems-and-export.md` keys a view's memory on the game, `lifecycle-and-safety.md` keeps helpers off virtual names, `project-hygiene.md` has editor code read `override.cfg` itself, `ci-guards.md` section 5 makes a local stand-in for a CI step run that step's other commands, `test-tiers.md` names the one-process proof a shard removes, and `probes.md` gains a bot-as-instrument check and sections 6 (a headless editor-side probe) and 7 (a real render on a hidden Windows desktop). SKILL.md unchanged.

2026-11-04 (a fresh review of `--parse-all`, reproduced on Godot 4.7.2): `--check-only` runs static initialisers, so `ci-guards.md` section 6 no longer says it runs none of the script and warns about a pull request's code; the import writes `.gd.uid` and `.import` files too, so run it on a clean checkout. A timeout now kills the whole process tree, since a killed `.cmd` shim left Godot holding the pipe and the check hung. A linked folder holding scripts fails the run. The controls go under `.godot/` by `res://`, the route real files take.

2026-11-03: `godot_check.py --parse-all` has Godot parse every `.gd` file in a repo with `--check-only`, not only the folders CI lints, because a broken helper outside them hid for several commits and a plugin that failed to parse loaded silently disabled. A positive control runs first: a broken script must be rejected and a valid one accepted, or the run is NOT-RUN. An unreadable folder, a file in no project, a stale `--exclude` and finding nothing to parse all fail it; each exclusion prints its reason. `ci-guards.md` section 6 holds the contract and a workflow shape. Fixed on the way: the script now starts Godot by the path it resolved, since Windows cannot start a `.cmd` shim by its bare name, which left the whole Check path failing with a traceback there. SKILL.md stays at its 3200-token row.

2026-10-23 (a game's test-speed fix round: an 11-hour serial suite, a 5-hour per-merge check; observations 0483, 0533, 0551, 0552, 0553, 0555, 0557, 0559): new `references/test-tiers.md` — measure first, three tiers (build, join on the merged head, gate), a short-run horizon with checkpoint pins, selection by changed symbol, a whole-plan budget that never drops edited work and prints what it left, one run per tree, a short-run mode refused by every gate tool, duplicate rows after a stack rewire, and a switch-retirement checklist. `ci-guards.md` §4 gains the source-scan and inherited short-run smells; `determinism-and-state.md` §3a the per-control pin copy, the rewire dedupe and retirement; `gate-doctrine.md` §3 says tier before cutting; `gut-traps.md` §3 never stashes in a shared checkout. Group H (H1-H7) added. SKILL.md gains one Load budget line and drops the stash sentence from Check step 5 (now in `gut-traps.md`): ≈3199 of 3200.

2026-10-22 (weekly observation review, observation 0447): `ci-guards.md` says code that talks to the operating system (process and pid calls, file locks, paths, line endings, cleanup on quit) needs each CI platform's proof before the land.

2026-10-21 (a recorded game playtest, seam with obsrunner's new `playtest` mode): `systems-and-export.md` section 6, a play log and engine errors: one autoload writing JSON Lines per launch (wall ms, `Time.get_ticks_msec()`, session, seg, tick, day, kind, detail), views and IO only with the state hash unchanged, the mark key, engine errors through a `Logger` registered with `OS.add_logger()` (threads and a Mutex, `push_error` routing, no `print`, backtraces need Always Track Call Stacks in a release export), dedupe on (file, line, code), and `godot.log` rotation (pick by span). `gdscript-invariants.md` section 8: draw polygons near the origin, since float32 triangulation fails at world coordinates in the thousands (1,236 of 92,241 pieces failed near 9,000, none made local). The Load budget line names the play log; SKILL.md stays at its 3200-token row (≈3200).

2026-10-20 (review RV-SKILLS-WF F15): SKILL.md is back under its 3200-token row (≈3198): Entry — Gate keeps the CI-time rule in one line and its detail moved to `gate-doctrine.md` §3 with L1's worked +9 example; no rule dropped.

2026-10-20 (observation 0472): the Gate entry fits CI wall time to the step's real cost driver from the CI API's step times, never by test count when one class dominates, and raises a timeout inside the land's own commit past 80% of the projection.

2026-10-17 (eval rerun, U41): the description names a one-file run that ran the whole suite, and the load list gives the single-script form (`-gconfig= -gtest=`, then `Scripts` must read 1); case `behaviour-single-script-gconfig` had loaded nothing.

2026-10-16 (dash triage S1): ships one declared stdlib script, `scripts/godot_check.py`: the headless import, gdtoolkit's lint when installed (NOT-RUN otherwise, never a pass), then GUT or one `--script` headless with no window; engine error markers are read before the summary; scripts, tests and failures print as three numbers against `--expect-scripts` and `--expect-tests` with the slack, `--repeat K` prints each run, exit 0 only when all match. Check steps 1 and 3, the Load budget, `gut-traps.md` section 3 and the README name it; eval case G15; tests in `scripts/test_godot_check.py`.

2026-10-16 (full observation review, U21): `gut-traps.md` section 4, a shared `user://` across worktrees voids a parallel run (observation 0438); `ci-guards.md` section 5, the local CI counts only on the pushed head and through the stamp (observation 0433).

2026-10-15 (lessons from a long Godot build): `determinism-and-state.md` gains section 3a (a control that restores the base pins makes a deferred re-pin sound; the join needs a per-control table; an incomplete control stops the re-pin) and the migration re-read; `gut-traps.md` gains the line-anchored summary parser and the `-gconfig=` single-script form; `perf-figures.md` section 9 (the timed window must contain the changed path); `project-hygiene.md` the `.import` churn rule (observations 0432, 0422, 0373, 0379, 0409, 0423). Evals G9-G14, `behaviour-single-script-gconfig`, `behaviour-deferred-repin`.

First public release. Godot 4.x project conventions, and the proof that a build is actually green.

Description cut to about 600 characters, main use case first (2026-10-08).

K8c fix round (2026-10-08): the two evalwright mentions in evals/RESULTS.md are marked as
retired (K7-3-22).

### What it does

- Rules on what a test run's numbers may mean: a green GUT or GDScript run is a claim about the
  instrument, so a script that failed to parse, a dropped test file or a drifted count is found,
  not trusted. A brief's stated test delta is counted against its numbered test list before the
  build (observation 0339; 2026-10-08, test phase).
- Ten laws in the body: five about proof (green is an instrument claim, the coverage population is
  everything that runs the code, exact assertions over floors, red stays red, a machine closes only
  a machine gate) and five about how the code is written (parse is not run, signals up and calls
  down with one owner, compose over deep inheritance, deterministic code owns its randomness and
  serialisation, a structural claim is enforced or it is decoration).
- Proves simulation and balance rules: units, claims, fallbacks, unlock arms, tuning sweeps and
  converters.
- Writes finished assets into a project: the audio import keys soundsmith names and the texture and
  project settings pixelsmith's render precondition needs (integer zoom, nearest filtering), then
  reads them back, imports and guards them.

### Entry points

- `check` — an audit of whether a run's result can be believed: population, instruments, drift
  against the repo's own guards and docs.
- `guard` — CI assertions written or fixed, with the reason each one fails.
- `gate` — a ruling on whether a milestone gate may close, and which half a machine may close at all.
- `review` — code read against the convention files, findings ranked by blast radius; a design or
  balance rule read against the design reference.
- `intake` — asset import settings and the pixel-art render precondition written, read back,
  imported and guarded.

### References

- GUT traps, CI guard shapes with worked bash, gate doctrine (two kinds of gate, four verdicts,
  populations, attribution), performance figures (cold and warm calls, interleaved A/B, headroom,
  frame figures) and headless probe conventions.
- Convention files: GDScript invariants, structure and wiring, lifecycle and safety (freeing, await
  validity, threads), determinism and state (randomness, save formats, state hashing), project
  hygiene (imports, `.uid` files, naming, the engine-upgrade rule, CI, asset intake), design and
  balance; systems and export (save files written safely and migrated, state machine transitions,
  when an event bus fits, C# signals, the export pipeline and its credentials) (K4 C6, 2026-10-08).
- `SOURCES.md`: the parity register of the public Godot skill sets, with attribution and licences.

### Safety rules

- Never writes gameplay code, and never makes a red build green by deleting or softening a check.
- Whether a game is fun stays a judgment gate a person closes.
- With no shell, every check degrades to a read of committed logs and config, and says so.

### Integrations

- Ships no code. Runs the project's own import, test and lint commands where a shell exists, or an
  adopted runner (godot-skill `run_tests.py`, godot-mcp) whose JSON it still checks.
- pixelsmith and soundsmith decide; godotsmith writes their settings into the project. A hook that
  enforces one of its rules is placed by gatewarden. Engine API reference stays with the Godot docs.

### Evals

- 32 trigger queries (16 should / 16 should-not), 42 assertion cases and native `claude plugin eval`
  cases.
