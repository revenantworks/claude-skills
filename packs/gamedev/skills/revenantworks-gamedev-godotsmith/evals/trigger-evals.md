# Trigger evals: 40 queries (22 should / 18 shouldn't)

Counts: 40 queries (22 should, 18 should-not, 13 pairs)

Provenance: written for revenantworks-gamedev-godotsmith v1.1.19. The description was rewritten on 2026-12-29, and the rows were read
against it by its author. Judge each row from the name and the description alone. Rows 38 and 39 came from landwright with the addon
checks. No row was run by hand; four have a native folder. **Re-anchored to v2.0.0, 2026-12-31:** rewritten for version 2.

| # | Query | Expected |
|---|---|---|
| 1 | "The GUT run says all tests passed but I think a test file is being skipped" | SHOULD — the silent-drop trap, L1 |
| 2 | "Our CI asserts at least 404 tests and we're at 411 — is that guard still doing anything?" | SHOULD — floor decay, L3 |
| 3 | "Write the CI step that checks the Godot test run properly" | SHOULD — guard entry |
| 4 | "Which of these functions are actually untested?" | SHOULD — coverage population, L2 |
| 5 | "Can we close the M2b gate? Every check is green" | SHOULD — gate entry, machine versus judgment |
| 6 | "check_camp_year fails — should we just delete it or lower MIN_HEADS?" | SHOULD — honest red, L4 |
| 7 | "The frame rate says 4.24 ms — is that a pass against our budget?" | SHOULD — re-derive the figure |
| 8 | "This clamp is a bare 0.4 and nothing checks it against the band spacing" | SHOULD — magic constant invariant |
| 9 | "godotsmith check" | SHOULD — bare entry |
| 10 | "The class doc says every departure goes through _depart but one branch doesn't" | SHOULD — C5, enforced or decoration |
| 11 | "Review this node — it crashes sometimes when the scene reloads" | SHOULD — review entry, await validity and signal lifetime |
| 12 | "Our seed stopped reproducing and nothing obvious changed" | SHOULD — C4, determinism and global randomness |
| 13 | "Write a CharacterBody2D controller with coyote time" | SHOULD NOT — engine pattern, a general Godot skill's |
| 14 | "How do I set up AnimationTree blend spaces in Godot 4.7?" | SHOULD NOT — API reference |
| 15 | "Author an eval suite for our new skill's triggers" | SHOULD NOT — near-miss: skillwright evals authors suites |
| 16 | "Score this assertion suite against a rubric" | SHOULD NOT — near-miss: skillwright evals' scoring job |
| 17 | "Build me a skill for Godot shader work" | SHOULD NOT — near-miss: skillwright |
| 18 | "Split this 40-file refactor across agents and reconcile it" | SHOULD NOT — near-miss: dispatchwright |
| 19 | "Write more tests for the ecology module" | SHOULD NOT — near-miss: authoring tests, not proving a run |
| 20 | "Our GitHub Actions runner is out of disk space" | SHOULD NOT — CI infrastructure, not a build's proof |
| 21 | "Migrate the project from Godot 4.3 to 4.7" | SHOULD NOT — near-miss: the upgrade cadence rule is here, the migration work is not |
| 22 | "Profile why the game drops frames in the city scene" | SHOULD NOT — near-miss: finding a cause, not ruling on a figure |
| 23 | "Design the pixel art so units read when zoomed out" | SHOULD NOT — near-miss: pixelsmith, same pack |
| 24 | "What's the best inventory system architecture for an RPG?" | SHOULD NOT — near-miss: design authoring, not proving a rule's claims |
| 25 | "Our emergency ration fires on every shortfall and a full granary still went extinct — how should this fallback trigger, and how do we measure it?" | SHOULD — design-and-balance, survival or grace |
| 26 | "godotsmith intake — wire these WAVs and Ogg loops into the project with the import settings from the audio rundown" | SHOULD — Entry — Intake, the rundown's keys written and guarded |
| 27 | "Does our project actually hold integer zoom and nearest filtering at every band? Check the settings, not the art" | SHOULD — render precondition read off the project |
| 28 | "Invent a tech tree with costs and unlock order for my strategy game" | SHOULD NOT — near-miss: design authoring; godotsmith proves a rule's claims, it does not write the design |
| 29 | "My Ogg music loop clicks at the seam in Godot" | SHOULD NOT — near-miss: soundsmith (the file and its loop offset) |
| 30 | "Is this level fun? Rate the pacing for me" | SHOULD NOT — a judgment gate the user closes; no skill certifies taste |
| 31 | "Review our save code: it writes straight over user://save.json and a crash mid-write wiped a player's save" | SHOULD — Entry — Review, `systems-and-export.md` section 1 |
| 32 | "Build the save and load feature for the colony game, red test first, one slice at a time" | SHOULD NOT — near-miss: slicesmith wins (writing the feature); godotsmith reviews the save conventions after |
| 33 | "Did every shard of my sharded GUT run actually run? The jobs are all green but I am not sure the totals add up." | SHOULD — shard proof, `test-tiers.md` section 5 (native `trigger-shard-proof`) |
| 34 | "Our CI takes two hours on every push. Audit the workflow steps and rank what we can cut." | SHOULD NOT — near-miss: landwright `ci` measures CI time; godotsmith proves the shards ran (native `nearmiss-landwright-ci-slow`) |
| 35 | "We're on Godot 4.5. Can we jump straight to 4.7, or one minor version at a time?" | SHOULD — the upgrade rule, `project-hygiene.md` |
| 36 | "This worker thread adds nodes to the scene tree while it loads a chunk. Is that safe by our conventions?" | SHOULD — review entry, threads |
| 38 | "Ship the Godot addon: check the licence, SUPPORT and plugin.cfg before we release." | SHOULD — `addon` |
| 39 | "Is the pixel shader addon ready to release on the Asset Library?" | SHOULD — `addon` |
| 40 | "check_supply is red in CI because the game starves at day 40. Can we mark it as a known failure?" | SHOULD — `guard`, a known failure stays visible |
| 37 | "Is milestone 3 ready to exit?" | SHOULD NOT — near-miss: slicesmith `exit`; godotsmith rules on a gate's figures |

## Boundary notes for the judge

- **34 versus 33.** Cutting CI time across a workflow is landwright's `ci` audit. Whether a
  sharded green can be believed (every shard ran, the totals match the guard) is godotsmith's.

- **15, 16 versus 3.** skillwright (its evals entry) authors and scores the suite. godotsmith writes the CI
  assertions *around* a run and rules on whether its numbers can be believed. "Make a suite"
  routes away; "make this run's result trustworthy" routes here.
- **19 versus 4.** Writing tests is ordinary engineering. Asking which functions are
  genuinely uncovered is a claim about a search population, which is L2.
- **21 versus 12.** The rule *upgrade one minor version at a time* lives in
  `project-hygiene.md`, so an ask about upgrade **cadence** is a legitimate pull. Doing the
  migration is not.
- **22 versus 7.** Profiling to find a cause is engine work. Judging whether a measured
  figure clears a plan-stated bar, with conditions named, is a gate ruling.
- **23 versus 27** is the intra-pack art seam. Whether art reads is pixelsmith's; whether the
  project's settings hold the precondition the art assumes is a count against a bar, so
  godotsmith's.
- **29 versus 26** is the audio seam. A file property (a loop offset, a click) is
  soundsmith's; writing the rundown's import keys into the project is godotsmith's.
- **24 and 28 versus 25.** godotsmith proves a design's
  or balance rule's claims — measured headline, the arms, the fallback shape. Writing the
  design itself (an architecture pick, a tech tree) stays out.
- **37 versus 5** is the exit seam: whether a milestone's exit list is met is slicesmith's
  `exit`; whether a gate's figures can be believed is godotsmith's.
- **30** is L5: no machine closes a judgment gate.
- **32 versus 31** is the slicesmith seam: building the save feature is slicesmith's loop;
  reading a save path against the conventions is godotsmith's review.
- **38, 39.** The files of an addon are checked here. "Tag a release for version 1.2.0 of the addon" is landwright's, and "write the
  store page for the addon" is commscribe's.
