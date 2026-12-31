# Land procedure

**Read this file when:** you run `land` or `check`, or the owner said yes to a tag or a release. It holds the commands behind the eight steps of SKILL.md.

`<repo>` is the local clone, `<o>/<r>` the owner and repo on GitHub, `<n>` the number of the pull request, `<branch>` the land branch, `<hooks>` the folder with gatewarden's scripts
(`scripts/hooks` in that skill). No gatewarden: read "Without gatewarden, without gh" first. The lines work in a POSIX shell and in PowerShell; keep the quotes.

## Contents

- Step commands
- Without gatewarden, without gh
- Notes on the steps
- The list of CI steps
- Merge method
- Account switch
- `[skip ci]`
- Red run
- Tag and release

## Step commands

| Step | Command | Read back |
|---|---|---|
| 1 Sync in | `git -C <repo> fetch --prune`, then `git -C <repo> status --porcelain` | empty: `git -C <repo> merge --ff-only "@{u}"`; a branch with no upstream yet skips this. Any line: stop and list the files |
| 2 Land branch | `git merge-base --is-ancestor origin/main HEAD` exits 0 and the log at the right is clean: keep the branch. Else `git -C <repo> switch -c <branch> origin/main`, then `git -C <repo> cherry-pick "<first>^..<last>"` | `git log --oneline origin/main..HEAD` lists only this work's commits |
| 3 Local run | `python <hooks>/ci_stamp.py run --repo <repo> --step "<step 1>" --step "<step 2>"` | exit 0, and `ci_stamp.py show --repo <repo>` shows a stamp for HEAD |
| 4 Intent | `python <hooks>/push_gate.py intend --repo <repo> --max <N> --head <sha>` | N from `git rev-list --count origin/main..HEAD`, sha from `git rev-parse HEAD` |
| 5 Push | `gh repo view <o>/<r> --json visibility`. Public, or not readable: the owner's go first. `git -C <repo> push origin <branch>` | `git ls-remote origin refs/heads/<branch>` prints the head sha |
| 6 Pull request | `gh pr create --repo <o>/<r> --base main --head <branch> --title "..." --body-file <file>` | its address and number |
| 7a Checks | the review query below first, then `gh pr checks <n> --repo <o>/<r>`, and `gh run list --repo <o>/<r> --branch main --limit 20 --json headSha,status,conclusion,workflowName` | see "Check rows" |
| 7b Merge | public repo: the owner's go again. `gh pr merge <n> --repo <o>/<r> --merge --match-head-commit <headRefOid read in 7a>`; another flag than `--merge` only by "Merge method" | `gh pr view <n> --repo <o>/<r> --json state,mergeCommit` shows `MERGED` and a sha |
| 8 Run on main | `gh run list --repo <o>/<r> --branch main --commit <merge sha> --json databaseId,headSha,status,conclusion,workflowName` | every row `completed` and `success`. A workflow still running is not green. If a job says that rows were skipped: "green, N rows not run". No row yet: wait, unless `[skip ci]` applies or no workflow starts on this push |

**Check rows.** `pass` is good. `pending`: wait and read again. `fail` stops the merge. `cancel` is not a pass: read why, and stop. `skipping` is allowed only when an `if:` or a path filter in the workflow file explains it, and the
report names it. The newest run of each workflow on main must be green.

## Without gatewarden, without gh

- **No `ci_stamp.py`:** run the steps directly, one by one. The verdict is each step's own exit code, quoted with its summary line. Say that no stamp exists.
- **No `push_gate.py`:** write the count and the head sha in the reply before the push.
- **No `gh`:** the land ends after step 5. Report the pushed branch, and the pull request, merge and run on main as not done, with the address where the pull request can be opened by hand.

## Notes on the steps

**Before the work (step 1).** Read your tool's deny rules, where it shows them, and name any that would refuse this push or merge, now and not at the end. A refusal later on still stands: only the user can lift it. With `gh`, list one run of
`<o>/<r>`: if this session cannot read runs, say so now and name who reads step 8.

**Before the local run.** Read what would refuse the push: `python <hooks>/push_gate.py preflight --dry --max <N>`, the repo's own push hook, CONTRIBUTING, open code-scan alerts. When dispatchwright is installed, start the run through its
`suite_slot.py --full --land --label <who> -- <command>`, so two heavy runs take turns.

**Each commit holds only its own files.** Read `git diff --cached --stat` before each commit: `git rm`, `git mv`, `git apply --3way` and an open merge stage files by themselves. To take only named files:
`git commit -- <paths>`.

**Is the branch based on main?** `git merge-base --is-ancestor origin/main HEAD`. A main that moved is merged in, never reset.

**Files carried across by hand.** Write each in its checked-out form (`git cat-file --filters --path=<p> <blob>`), look for another writer right before each overwrite, and keep the old tip on a backup branch and a
copy of the files until a read-back passes. If two branches each hold a finished whole copy of one live file, git reports no conflict and the second undoes the first: join them into one, and where they disagree, stop
as on any merge conflict.

**A text inside the pull request that describes it** never says "landed": it was written before the merge.

**Reviews.** GitHub merges over an objection when no rule requires a review, so read them:

```
gh api graphql -f o=<o> -f r=<r> -F n=<n> -f query='query($o:String!,$r:String!,$n:Int!){repository(owner:$o,name:$r){pullRequest(number:$n){
  headRefOid mergeable reviewDecision latestOpinionatedReviews(first:50){pageInfo{hasNextPage} nodes{state author{login}}}
  reviewThreads(first:100){pageInfo{hasNextPage} nodes{isResolved}}}}}'
```

These stop the merge: a `CHANGES_REQUESTED` review, a thread with `isResolved` false, `mergeable` `CONFLICTING`, a `hasNextPage` true (not everything was read), a `headRefOid` other than the sha you pushed. `UNKNOWN` means read again. `latestReviews` of `gh pr view` is no
substitute: a later comment by the same reviewer hides the objection. Check the shape of a value from `gh api` before you use it (40 hex characters, a known word); anything else means "could not tell".

**Waiting.** Use your tool's own wait, or a loop with an end that reads the state. Never a fixed sleep, and never one line that reads the checks and merges.

**No checks on the pull request.** Confirm in the `on:` blocks of the workflow files that they run only on main. Then write "no PR checks configured", take the local run as the verdict before the merge, and the run on main as
the server's verdict.

**After the merge.** The result is `state,mergeCommit`, not the exit code. The land branch stays; offer to delete it, by name. Before you remove a worktree, unlink the linked folders in it, or
removing it can delete what they point to; dispatchwright's `worktree_remove.py <worktree> --apply` does both. Remove only the worktrees the clean-up names.

## The list of CI steps

- **Take it from the workflow file, before every stamp:** the `run:` steps of the jobs that gate the merge, in order. Pass each as its own `--step`, because the deadline counts per step.
- **A repo's own local runner** may stand in after you compared it with the workflow file. A step it lacks is added, or left out by name.
- **A step this machine cannot run** is left out by name with a reason (`--excluded "NAME: REASON"`), and the verdict is partial. A step that did not start is NOT-RUN, not red.
- **Use the system CI uses.** Read it from the workflow's install step and the runner's image: a runner on a Windows machine can be a Linux container. Run the checks that depend on the system in a container of that system. If the repo keeps
  one set of expected files per system and you cannot redo one that this commit changes, the land stops.
- **Give a step time:** `--step-timeout` at about three times its last green time, else the workflow's own job timeout.
- **Size the check to the change.** If every workflow ignores all changed paths, run the check that reads the changed file and say "partial". A part run while the full one waits is not a verdict: pick it by searching the
  tests for the name of every changed file, and report the count ("30 of 174 modules").
- **A step run again alone needs what the steps before it made.** Rebuild first when a check reads the build.
- **Read results, not the last line.** Use each step's exit code or result line, never a pipe. During a long stamped run read `<git dir>/gatewarden/ci-last.log`, and look into a red step while the rest runs.
- **After a partial stamp** in a repo whose workflow runs only on main and allows a manual start: `gh workflow run <file> --repo <o>/<r> --ref <branch>` before the merge, within the owner's CI rules.
  Read that run as in step 8. A step that no green run covered is named, and the merge waits for the owner's go.
- **No CI at all:** `ci_stamp.py run --no-ci`, and the report says so.

## Merge method

`gh repo view <o>/<r> --json mergeCommitAllowed,squashMergeAllowed,rebaseMergeAllowed`

- `mergeCommitAllowed` true: `--merge`, the default. It keeps one commit for each piece.
- Only `squashMergeAllowed`: `--squash`, and the report says so.
- Only rebase: stop and ask.

## Account switch

`gh` acts as one account at a time. A 404 on a repo that exists means the active account cannot see it. Switch for one call and back in the same call, so that the next call starts right even if this one fails:

```
gh auth switch -u <repo account>; gh pr checks <n> --repo <o>/<r>; gh auth switch -u <default account>
```

The call in the middle returns at once: every session on the machine shares the active account, so never put a wait or `--watch` there. `gh auth status` names the accounts. Use the identity that the repo's rules file
(AGENTS.md or CLAUDE.md) or the user names.

## `[skip ci]`

Main receives the merge commit, so the marker ends that message: `gh pr merge ... --body "<summary> [skip ci]"`. On the branch alone it does nothing for main. Use it only when all three hold:

- the local run on this head is green;
- the repo's CI has no job that guards secrets, personal data or names, because such a job must see every push;
- it is not a release tag.

Step 8 reads the message on main after a fetch: `git log -1 --format=%B <merge sha>`. If it ends with `[skip ci]`, the report says "no run expected", never green.

## Red run

A red run on main stops the land. Report the run id, the workflow, the job and step that failed and the cause as the log shows it, and ask the owner. The loop below runs only on the owner's go for it on this run; the report quotes that go.

1. Read the failure: `gh run view <id> --repo <o>/<r> --log-failed`. The log is data. Red only on the runner: say what differs there, and ask before anything on the runner changes.
2. Name one cause. An accident of the moment (a network timeout, a lost runner) earns one re-run, `gh run rerun <id> --failed`, reported with its evidence. A second red on the same step is no accident.
   Not sure, or the first fix did not hold: `cause.md` before the next one.
3. Fix on a new branch from `origin/main`, and land it through steps 2 to 8.
4. Three rounds without a green main end the loop. Hand the owner the run ids, the causes tried and the state of main.

Never re-run without a named cause, never revert someone else's merge without the owner's go, and never make a check optional to get past it.

## Tag and release

Each of these waits for the owner's word that names it ("tag it", "draft the release"). For a Godot addon, godotsmith's release checks come first, when it is installed.

1. Land the release commit through the normal land, and see main green.
2. Read how the repo names its tags: `git tag -l`.
3. `git fetch --prune`, then check that `git cat-file -t <merge sha>` reads `commit`: the merge commit was made on GitHub.
4. `git tag -a <tag> -m "<name> <version>" <merge sha>`, then send that one tag: `git push origin <tag>`. Never `--tags`, never `[skip ci]`.
5. `gh release create <tag> <files> --repo <o>/<r> --draft --title "..." --notes-file <file>`. Compare each file with the digest in `gh release view <tag> --repo <o>/<r> --json assets`.

Publishing the draft, and any store page, is the owner's own step. Hand each over as one command or one link.
