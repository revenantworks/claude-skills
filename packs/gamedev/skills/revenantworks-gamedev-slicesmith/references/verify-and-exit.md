# Verify and exit — evidence, commits, review, the milestone gate

Read before a commit and on `exit`.

## Contents

- The done gate — before a slice is called done
- Wiring and stub check
- Evidence for a claim
- The commit
- The run log
- Exit — closing a milestone
- Export gate
- Integration

## The done gate — before a slice is called done

A green suite can test the wrong thing: a mode the user never runs, a subset of what CI runs, or
a count read off the wrong line. The gate catches all three. It runs in both lenses, on every
slice and every fix, before the word "done" or a commit.

1. **Expected total, stated before the run.** Take the baseline from the last full run of this
   suite: this session's, or the run log's re-run now if it is older. Add the tests this slice
   added, subtract any it deleted on purpose. Write the expected figure in the reply **before**
   running the suite.
2. **Run the whole suite**, every step the CI file runs (`slice-and-test.md`, runner discovery).
   It happens once, at the end of the slice, or once at the join of
   a stacked pin round (`spec-and-plan.md`), not after every red/green step. **Where the repo has
   a check queue, the queued final check is this run** (slicesmith S5): a dispatched unit runs
   only its targeted red-first runs, queues the suite and exits, and never runs a whole suite of
   its own. **Where the repo has test tiers** (godotsmith `test-tiers.md`), a dispatched unit's
   run is its build tier, the join runs the join tier on the merged head, and this whole-suite
   run is the checkpoint or land gate. Whoever reads the verdict (the controller, as a rule)
   checks its script and test counts against step 1's total; until then the row stays `checking`.
3. **Prove the run covered the change.** The new test's name appears in this run's output or
   in a listing of the collected tests, it is inside the count, and the reply cites its red line
   from earlier in the slice. A test that never failed proves nothing about the change.
4. **Compare.** The run's total equals the expected figure and failures are 0. A total **short**
   of the expected figure means not done, however green the rest reads: find the missing tests
   first (a file that failed to load or collect, a skip, a filter, a marker, a renamed test), and
   write no commit message yet, not even one to use later. A total higher than expected is
   explained before the slice closes.
5. **Read counts the way CI reads them.** Parse the summary with the same anchored pattern CI's
   own check uses, never a loose search that can match a sub-total such as a passing or skipped
   line. When two runs or two platforms disagree by exactly the skipped or pending number,
   suspect the reader before the platform.

## Wiring and stub check

Part of the done gate, before the suite run. For each new or changed symbol in the plan row:

1. **Exists.** The file and the symbol are there (`git grep -n "<symbol>"`).
2. **Substantive.** No placeholder body: `TODO`, `FIXME`, `pass`, `NotImplemented`, `push_error("not
   implemented")`, an empty function, a hard-coded return of fixture data. Run
   `git add -N <new files>`, then grep what the slice added:
   `git diff HEAD -U0 | grep -nE '^\+.*(TODO|FIXME|NotImplemented|not implemented)|^\+(.*:)?\s*pass\s*$'`.
   No output counts only if the diff itself is not empty.
3. **Wired.** Reached from a path the player or user takes: a scene, an autoload, an input map
   entry, a route, a CLI command, a menu. Name the caller with its file and line. A symbol whose
   only caller is its own test is not wired (S3). For a rule the player starts, name the control
   that starts it, or the row that will build the control, and keep the rule open until then:
   tests and simulated players send the command directly and stay green without one. The control's
   words say what it does: a wrong label reads as a missing action.
4. **Fires as shipped.** At least one test of a new rule gets to the rule through the settings,
   rules and commands that ship: no switch thrown for the test, no field set by hand. A later rule
   may have closed the way in, and a test that sets the old state itself stays green. When no such
   test can be written, the report opens with "idle in the shipped build", and no menu text,
   changelog line or decision record says the rule does something.

A stub or an unwired symbol fails the gate. Report it in the same table as the counts.

## Evidence for a claim

| Claim | Evidence it needs |
|---|---|
| "Slice done" | The done gate: expected total stated before the run, the run's total equal to it, the new test named in the run and seen red first |
| "Tests pass" | Script count, test count and failures from this session's run, beside the expected totals |
| "Cause found" | The planned repair itself run on the reproduction and on one fresh input; a stand-in for it reads "cause shown, repair unproven" |
| "Bug fixed" | The reproduction test failing with the fix reverted and passing with it restored |
| "Builds clean" | The build line with zero warnings |
| "Scene works" | The smoke-load proof line; for a visible change, the path of a screenshot you opened, else NOT-RUN |
| "Export works" | The export gate's assembly or file check, not the exit code |
| "Reachable" | The player path that calls it, named |
| "Feels right" | The user's playtest note; never the agent's word |

Evidence comes from this session. A claim carried from a previous session, or from another
agent's report, is re-run or marked unverified.

## The commit

One verified slice, one commit. Follow the repo's own message convention; with none:

```
<scope>: <imperative summary, at most 72 characters>

Why: <the finding or the spec line this slice serves>
Cause: <root cause, for a fix>
Evidence: <scripts>/<tests> passed (expected <n>/<m>), 0 warnings, [M4] OK
Deviations: <ruling, or none>
```

Stage the slice's named files, never `git add -A` blindly. Never commit a red suite.

## The run log

`RUN-LOG.md` (or the repo's own) is append-only. Each slice adds a dated line: slice id,
evidence, commit sha, deviations. A wrong earlier entry is corrected by a dated note below it,
never edited away. An overstated claim is withdrawn in writing.

## Exit — closing a milestone

1. **Re-derive** every figure the milestone claims from raw counts in this session.
2. **Proof obligation** (S1): run the check the spec named. If it does not hold, the milestone
   has not landed, whatever else passed. Then a **mutation sample** on the sim rules the
   milestone added (`slice-and-test.md`, Properties and mutants): killed / survived, and each
   survivor written up as a missing test or a deletion candidate.
3. **Review in a fresh context, as a second opinion.** A reviewer that did not write the code
   reads the diff against the spec and reports only. Use a different model from the author's
   (another family or tier) where one is available, and name it in the write-up; with only the
   author's model, say so — that is a fresh context, not a second opinion. Its write-up has
   four parts: Fixed · Deferred · Cleared under attack · Accepted risk. The author owns fixes.
   godotsmith's `review` covers the Godot conventions.
4. **Deletion test** for anything the milestone freezes (a protocol, a save format): delete the
   source, confirm the compiler finds every consumer, restore, and record what the test cannot
   see. A later change to the frozen thing re-runs it.
5. **Deferrals.** Each is named as a deferral with an owner. A deferral seen at an earlier exit
   is flagged as repeated.
6. **Enforcement layer.** Name which layer catches the riskiest change: compiler, analyzer, CI,
   a grep gate, a runtime assert, or only human review — and say so when it is only review.
7. **State the weaker true thing.** What is reachable, what is verified, what is not built. Count
   what is reachable from the engine's side: list every command, input action and public setter it
   takes, and search each name in the view files. For one that no view file sends, follow the
   callers of the function it runs, up to a control or to nothing: another command may start the
   same function, and a menu text that says there is no button is a claim to check. One with no way
   in fails the exit unless it stands in a short list with its reason. One such count named six of
   79 commands. Two were real gaps, and the one reported as the worst had been on a button for
   weeks, under another command (observation 0985).
8. **User-setup list.** Every step only a person can do: an API key or account, a store or
   dashboard setting, a signing certificate, an OS permission, a paid service. Each line gives the
   exact command or the place to do it, and what breaks until it is done. Write it in the exit
   report and the run log; never mark one done for the user.

The gate ruling itself — PASS, FAIL, PARKED, UNMEASURED — is godotsmith's `gate`. slicesmith
brings the evidence; it never self-certifies.

## Export gate

An export that exits 0 can still ship no code. After `godot --headless --export-release
"<preset>" <path>`, assert the output holds what it must: the main pack, and for C# every
required assembly. Update the required list in the same commit that adds an assembly. Run the
exported binary once with its proof flag where one exists.

## Integration

After a green slice or exit, offer exactly three options: merge locally, push and open a pull
request, or keep the branch. Discarding work needs the user to type `discard`. Never
force-push.
