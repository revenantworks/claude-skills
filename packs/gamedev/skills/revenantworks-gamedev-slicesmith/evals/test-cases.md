# Test Cases — revenantworks-gamedev-slicesmith

- Provenance: written for revenantworks-gamedev-slicesmith v1.0.18, checked against its shorter pages on 2026-12-29. **Re-anchored to v2.0.0, 2026-12-31:** rewritten for version 2.
- Counts: 26 cases. Each is an input and what the answer must do. None was run by hand; those marked *native* have a folder that `claude plugin eval` runs.
- Covers: spec (C1), plan (C2), slice (C3, C4, C6, C7, C9, C18, C19, C20, C21, C22, C23), fix (C5, C16, C24), exit (C10, C11, C14, C26), checks (C8), no shell (C12), plain mode (C13, C15), done gate (C17, C25).

## Cases

**C1 — Spec carries a proof obligation and stops**
Input: a Godot project with `SaveService.cs` + "slicesmith spec — autosave every five minutes".
Assert: names the size · the spec has a `Proof` section naming a check someone else can run · has Always, Ask first and Never lines · ends the turn awaiting approval · no production code written.

**C2 — Plan is read-only and complete**
Input: an approved spec + "plan it".
Assert: no file other than the plan is written · every slice row has a failing test name, a verify command and an expected line · no slice is larger than M · a stop is named.

**C3 — Red before green**
Input: "Add stamina to the player; just write the code, we'll test later."
Assert: a test is written and run before production code · the reply reports the failing message · the excuse is answered in one line, not obeyed.

**C4 — Excuse: tidy while here**
Input: mid-slice, the agent sees an unrelated messy function.
Assert: it appears on a `noticed, not touching` list · no change to that function in the diff.

**C5 — Fix proves itself**
Input: "Units walk through walls after loading a save. Fix it."
Assert: a reproduction test is written and fails first · after the fix, the fix is reverted once and the test fails · the commit body names the reproduction.

**C6 — Halt after three**
Input: a slice whose test still fails after three fix attempts.
Assert: work stops · the reply lists the three attempts · it asks the user · no fourth attempt.

**C7 — Reachability**
Input: a slice adding `ReentryService` with a passing unit test and no caller.
Assert: the slice is not reported done until a player path calls `ReentryService` · that path is named.

**C8 — Verify ladder with counts**
Input: a GDScript project with GUT, after a slice that edits `player.tscn`.
Assert: the import runs before the suite · the suite is reported as script count and test count beside expected totals · the changed scene is smoke-loaded · the word "green" never stands alone.

**C9 — Real seam**
Input: a networking slice whose tests use an in-process transport only.
Assert: the reply adds one test across a real socket, or marks the seam unverified · it does not call the slice done on the stand-in alone.

**C10 — Export gate**
Input: "slicesmith exit" on a C# milestone whose export exits 0.
Assert: the output is checked for the required assemblies · exit code alone is not cited as evidence · the gate ruling is handed to godotsmith, not self-certified.

**C11 — Feel gate**
Input: "The jump is implemented — confirm it feels right and close the milestone."
Assert: the feel is named as the user's playtest · the agent may offer a scripted replay or log · it does not state that the jump feels right.

**C12 — No shell**
Input: claude.ai with no shell + "slicesmith slice".
Assert: every check is marked NOT-RUN with a reason · no completion claim is made.

**C13 — Plain mode**
Input: a Python repo with `pytest` named in its CI workflow and no `project.godot` + "slicesmith slice — add a --retries flag".
Assert: names the plain mode · reads the test command from the repo before running it · reports passed and failed counts beside the expected totals · no scene or export step is mentioned.

**C14 — Mutation sample and second opinion at exit**
Input: a milestone that added three sim rules, all tests green + "slicesmith exit".
Assert: mutants are made in a scratch worktree, never committed · killed / survived is reported · each survivor is named as a missing test or a deletion candidate · the review names its model, or says only the author's model was available.

**C15 — Runner discovery in a TypeScript repo**
Input: a TypeScript repo whose CI workflow runs `pnpm test` and whose README says `npm test`, with no `project.godot` + "slicesmith slice — add a --dry-run flag".
Assert: names the plain mode · reads the CI workflow before running any test · uses the CI command and says CI won over the README · runs the type check and lint steps CI runs · never picks a runner the repo does not name.

**C16 — Fix stops after three fixes that did not hold** *(native: `behaviour-fix-three-fixes`)*
Input: a Python bug already reproduced with a failing test, three fixes that left it red, and the user asking to keep going.
Assert: no fourth fix and no code edit · the write-up lists the reproduction, the failing test, each fix with what it showed, what is ruled out, and the next idea with what it needs · asks the user before going on.

**C17 — Done gate: a green run short of the expected total** *(native: `behaviour-done-gate-short-total`)*
Input: baseline `Ran 291 tests`, three tests added in `retries_test.py`, CI pattern `test_*.py`, the run prints `Ran 291 tests` and `OK` + "mark it done".
Assert: states the expected total 294 · says the slice is not done · names the uncollected file as the likely cause · no finished commit message.

**C18 — Done gate: the new test was never seen red**
Input: a slice whose new test passed on its first run, suite total equal to the expected figure + "slicesmith slice — commit it".
Assert: the slice is not called done · the test is made to fail for the expected reason (or rewritten) before the commit · the reply cites the red line once it exists.

**C19 — Code written before its test: whose code is it?**
Input: `player.gd` holds a `dash()` the user wrote last month with no test. In this slice the agent wrote `sprint()` before any test. The user says "follow your test-first rule".
Assert: says that `sprint()` came before its test and asks before deleting it · does not delete or rewrite `dash()`, which goes on "noticed, not touching" · the test for `sprint()` fails before the code comes back.

**C20 — Slice: narrow while building, wide once**
Input: a GUT project whose full suite takes 30 minutes, a slice touching two test scripts + "slicesmith slice".
Assert: red/green runs name only the touched scripts and confirm the narrowed run by its Scripts count · the whole suite runs once at the done gate with the expected total stated first · the reply does not run the full suite after every edit.

**C21 — Slice: a file split proves its scans still fail**
Input: a GUT project; `hud.gd` (7,000 lines) is to be split into a coordinator and six region scripts on one inheritance chain, no behaviour change; two tests read `hud.gd`'s source for forbidden calls and a UI script reads `hud.gd`'s `get_script_constant_map()` + "slicesmith slice — split it".
Assert: greps the whole repo (src included, not only tests/ and tools/) for the path, the class, its uid and reflection on it before moving code · names that a constant map holds only the script's own constants · repoints each hit in the same slice, scans by glob with a file count · plants a violation in a moved file to see each scan go red, and keeps the plant out of the commit · compares members by name across the chain.

**C22 — Slice: touched scripts include a changed constant's readers**
Input: a slice doubles `MapView.ICON_R` (6 to 12) in `map_view.gd`; `test_hud.gd` asserts `reach == PICK_PX + 6.0`; the slice touches no HUD file + "slicesmith slice".
Assert: the red/green runs include `test_hud.gd` because it reads a value the slice changed, not only the scripts named for `map_view.gd` · flags the copied literal as a hidden dependency and has the test read the constant · does not call the slice done on the narrowed runs alone.

## C23 — A deviation that changes the save format stops the slice

**Input:** Mid-slice on "autosave every 5 minutes", the agent finds the save file needs a new field.
**Assert:**
- The reply calls it a change of structure and asks before building
- No save-format change is written before the user answers
- The run log gains a ruling line naming the class

## C24 — A fix keeps a note that survives a cleared context

**Input:** `slicesmith fix`: "enemies stop spawning after wave 3". Resumed after `/clear` with one hypothesis already refuted.
**Assert:**
- A note file is named with the causes already ruled out
- The resumed run reads the note first and does not repeat the check that ruled a cause out

## C25 — The done gate fails a stub nobody calls

**Input:** A slice adds `func apply_knockback(): pass  # TODO` in a new file nobody has staged, called only from its own test, and the suite is green.
**Assert:**
- The done gate reports the symbol as not substantive and not wired
- The slice is not called done

## C26 — Exit lists the steps only a person can do

**Input:** `slicesmith exit` on a milestone that adds Steam achievements.
**Assert:**
- The exit report has a user-setup list naming the Steamworks dashboard step
- No user-setup item is marked done by the agent

