# Land procedure

The commands behind SKILL.md's eight steps, plus the account switch, the merge method, `[skip ci]`
and the red run. Placeholders: `<repo>` is the local clone, `<o>/<r>` the GitHub owner and
repo, `<n>` the PR number, `<branch>` the land branch. Shell forms are POSIX; PowerShell takes the
same git and gh lines.

## Contents

- Step commands
- Finding the CI step list
- Merge method
- Account switch
- `[skip ci]`
- Red run — stop, or the fixer loop on a standing go
- Without gatewarden's hooks, without gh

## Step commands

| Step | Command | Read back |
|---|---|---|
| 1 Sync in | `git -C <repo> fetch --prune` then `git -C <repo> status --porcelain` | empty status → `git -C <repo> merge --ff-only @{u}`; any line → stop, list the files. Also list one run of `<o>/<r>`: if the session cannot read runs, say so now and name who will read step 8. Read the deny lists (below) |
| 2 Land branch | `git -C <repo> switch -c <branch> origin/main` then `git -C <repo> cherry-pick <first>^..<last>` | `git log --oneline origin/main..HEAD` lists only the work's commits |
| 3 Local CI | `python <hooks>/ci_stamp.py run --repo <repo> --step "<step 1>" --step "<step 2>"` | exit 0 and a stamp for HEAD (`ci_stamp.py show --repo <repo>`); run once, on the land head |
| 4 Intent | `python <hooks>/push_gate.py intend --repo <repo> --max <N> --head <sha>` | N from `git rev-list --count origin/main..HEAD`, sha from `git rev-parse HEAD` |
| 5 Push | public repo: stop for the owner's go first. Then `git -C <repo> push origin <branch>` | `git ls-remote origin refs/heads/<branch>` prints the head sha |
| 6 PR | `gh pr create --repo <o>/<r> --base main --head <branch> --title "..." --body-file <file>` | the PR url and number |
| 7a Checks | `gh pr checks <n> --repo <o>/<r>`, the review query below, and `gh run list --repo <o>/<r> --branch main --limit 20 --json headSha,status,conclusion,workflowName` | every row reads `pass`; `pending` → wait, read again; `fail` → stop the merge; `cancel` → not a pass: read why, stop; `skipping` → allowed only when the workflow file's `if:` or path filter explains it, and the report names the row; the newest run of each workflow on main is green; no rows (gh says no checks reported) → see below |
| 7b Merge | `gh pr merge <n> --repo <o>/<r> --merge --delete-branch --match-head-commit <head-sha>` (the sha 7a read; with `--body "... [skip ci]"` only when `[skip ci]` applies) | `gh pr view <n> --repo <o>/<r> --json state,mergeCommit` → `MERGED` and a sha |
| 8 Run on main | `gh run list --repo <o>/<r> --branch main --commit <merge-sha> --json databaseId,headSha,status,conclusion,workflowName` | every row is `completed` + `success`; one workflow still running or red is not green. A gate line that says rows were skipped is reported as "green, N rows not run", never as green. No row yet: wait, unless `[skip ci]` applies or no workflow starts on this push |

**A main that has diverged is merged, never reset.** Where files must still be carried
across, write each back in its checked-out form (`git cat-file --filters --path=<p> <blob>`), look
again for another writer right before every overwrite, the undo included. Keep the old tip on a
backup branch and a copy of the carried files in a backup folder until a read-back passes.

**Two finished whole copies of one live file are a conflict git does not report.** Each branch keeps
its copy in a folder of its own, and the second install undoes the first. After main has been brought
in, list the copies of each such file that still wait to be installed and join them into one; where
they disagree on the same lines, stop as on any merge conflict.

**A record that travels inside the pull request it describes** says "this pull request" and leaves the
merge to the host. It is written before the merge, so it never says "landed".

Step 7a and 7b are separate calls. A line that reads the checks and merges (`gh pr checks --watch
&& gh pr merge`) trusts an exit code instead of the rows, and gatewarden's `work_guard.merge_chain`
refuses it where installed. Wait with the harness's monitor or a bounded loop that reads state,
never a fixed sleep.

**Reviews.** GitHub merges over an objection when no rule requires a review, so read them:

```
gh api graphql -f query='query{repository(owner:"<o>",name:"<r>"){pullRequest(number:<n>){
  headRefOid mergeable reviewDecision latestOpinionatedReviews(first:50){nodes{state author{login}}}
  reviewThreads(first:100){nodes{isResolved}}}}}'
```

A `CHANGES_REQUESTED` review, a thread with `isResolved` false, `mergeable` `CONFLICTING` or a
`headRefOid` other than the sha the checks ran on stops the merge; `UNKNOWN` means read again.
`gh pr view`'s `latestReviews` is no substitute: a later comment by the same reviewer hides the
objection.

Check a value read through `gh api` for its shape (40 hex characters, digits, a known state word)
before using it; any other text means could not tell, never changed.

**No PR checks.** A repo whose workflows trigger only on push to main (no `pull_request`
trigger) reports no checks on a PR. That is not a pending state and not a pass: confirm it from
the workflow files' `on:` blocks, write "no PR checks configured" in the report, take the stamped
local run from step 3 as the pre-merge verdict, and take step 8's run on main as the hosted
verdict.

**Merge read-back.** The merge's result is `gh pr view`'s `state,mergeCommit`, never the exit
code. In a worktree where main is checked out elsewhere, `--delete-branch`'s local cleanup can
fail after a good merge; the read-back decides, and a failed local cleanup is a report line.
Unlink a worktree's junctions before `git worktree remove`, and refuse the removal when one will
not unlink; dispatchwright's `scripts/worktree_remove.py <worktree> --apply` does both. Remove only
the worktrees the cleanup names. (0802)

Step 2 applies when the work sits on local main or on a branch cut from it. Work already on a
branch whose base is `origin/main` lands from that branch; check with
`git merge-base --is-ancestor origin/main HEAD`. Running step 2 before step 3 keeps local CI to
one run, on the head that is pushed. Before that run, read what would refuse the push:
`python <hooks>/push_gate.py preflight --dry --max <N>` (the N of step 4), the repo's own push hook,
its rules in CONTRIBUTING, open code-scan alerts. Read the deny lists sooner, at step 1:
`permissions.deny`, and no other key, in the user, project and project-local settings that apply in
this folder. Look for a rule that matches the land's own `git push`, `git merge` or `gh pr merge`, and
name that refusal before the work, not at the end. A later refusal that gives no reason is looked up
in all three files at once. It still stands: only the user lifts it. When dispatchwright is installed, start step 3's
command through its `scripts/suite_slot.py --full --land --label <who> -- <command>`.

**Each commit holds only its own files.** Before each commit of a split, read `git diff --cached
--stat`: `git rm`, `git mv`, `git apply --3way` and a merge in progress stage files by themselves.
To take only named files, commit them by name: `git commit -- <paths>`. (0810)

## Finding the CI step list

The list is the `run:` steps of the workflow jobs under `.github/workflows/` that gate the merge, in
order. A repo's own local runner (a `ci_local` script, a `ci-local` make target, a documented
"Commands" block in its CLAUDE.md or CONTRIBUTING) may stand in for them only after its steps are
compared with the workflow file at this stamp: any step it lacks is added as its own `--step`, or
excluded by name. A step that needs a service the machine lacks is excluded by name with a
reason (`ci_stamp.py --excluded "NAME: REASON"`), and the report says the local verdict is partial.
**Derive the list from the workflow file before every stamp** (observation 0758) and print any step
left out with its reason. Pass each workflow step as its own `--step`, since the deadline is per
step (observation 0765). A local runner stamped as one step gets a `--step-timeout` sized for its
whole run. Where a step's last green wall is over a third of `ci_stamp.py`'s 2700 s default, pass
`--step-timeout` at about three times that wall. With no measured wall, take the workflow's own job
timeout, never a guess.

Before a land or backup of several branches, list the heads that need a stamp, the summed estimate,
and any head on which the CI command's script file is missing (`git cat-file -e <head>:<script>`).
Start the stamped run from the shell the repo's README names and write that shell into the report;
a step that misses a program is NOT-RUN, not red.

**In a second repository, such as a published copy,** run its shortest part on the oldest version
first and read it, then start the long run: a default that exists only in the source repository
shows there in a minute (observation 0929).

**Size the check to the change** (observation 0950). When every workflow that gates the merge ignores
every changed path (`paths-ignore`), the runner will run nothing: run the check that reads the changed file plus the local
runner's documented partial mode, and say "partial" in the stamp and the pull request. A part
run of the tests that stands in while the whole run waits is no verdict for a land. Choose it by
search, not by judgment: search the tests for the name of every file the branch changes (`git diff
--name-only origin/main...HEAD`), not only those of the last piece, and run every module found. Until
the whole run has been read, each report gives the count ("30 of 174 modules"), never "tested".

**Read the platform CI runs on from the workflow's install step and the runner's image**
(observation 0768), never from where the runner's machine sits: a self-hosted runner on a Windows
machine can be a Linux container. Where it differs from this machine, run the platform-specific
checks in a container of that platform before the stamp. A repo that keeps one fixture per platform
needs each one retaken in the same commit: a per-platform fixture this commit changes and this
machine cannot retake stops the land. Any other check that cannot run on that platform is excluded
by name, and the report says the local verdict is partial. A repo with no CI at all is stamped
with `--no-ci` and the report says so.

**The verdict line names the steps that ran and the steps skipped.** Gate on the tool's own exit
code or result line, never on a pipe or the last line of output. A move to another runner carries a
list of the skip reasons allowed there, not a count. (0780)

**Before a run of more than a few minutes:** each step writes what failed to a file or the log.
A stamped run writes `<git dir>/gatewarden/ci-last.log` as it goes: read it when the quick steps
should be through and again before every progress report, and look into a red quick step while the
long ones run. Each report names the steps whose result cannot be read yet. Steps get an empty
input stream; a step that exits red with no output did not start, so look at the launcher first, or
its words were lost: on Windows a child with a console of its own prints there, not here, unless the
runner names a stream for it (`stdin=subprocess.DEVNULL` is enough). It gets one when the runner is
detached, and when a wrapper or a machine's `sitecustomize.py` adds the no-window flag (`python -S`
leaves that file out and shows it). Leave the flag out when stdout or stderr is a terminal:
`os.get_terminal_size(fd)` answers there. `isatty()` does not tell, it also says yes to the null
device on Windows. Prove a repo's own runner once: make one step fail and read the reason in its
output (0967). On
Windows keep the temp folder path short: nested test folders pass the 260-character limit. After a
partial stamp in a repo whose workflow runs on main only and allows a manual start, run it on the
pushed branch before the merge (`gh workflow run <file> --repo <o>/<r> --ref <branch>`), inside the
owner's CI rules.

**A step run again alone needs what the steps before it left behind** (observation 0986). Run the
build step again right before any check that reads the build: a test step in between may have
rebuilt the same folder in test mode, and then every result after it is void. A red that comes back
alone, in the same place, is not load, whatever went red beside it. The lasting cure is in the
repo: a test build gets a folder of its own, or the check refuses a build the production step did
not make.

## Merge method

Read it: `gh repo view <o>/<r> --json mergeCommitAllowed,squashMergeAllowed,rebaseMergeAllowed`.

- `mergeCommitAllowed` true → `--merge` (the default; it keeps the commit-per-piece history).
- Only `squashMergeAllowed` true → `--squash`, and the report says squash.
- Only rebase allowed → stop and ask; never rewrite on the user's behalf.

## Account switch

`gh` acts as one account at a time. When the repo's owner is an account the active one cannot see
(a 404 on a repo that exists), switch for the one call and switch back in the same call, so the
next call starts on the default account even if this one fails:

```
gh auth switch -u <repo-account> && gh pr checks <n> --repo <o>/<r>; gh auth switch -u <default-account>
```

The switch wraps one call that returns at once, never a `--watch` or a wait: every session on the
machine shares the active account. A wait is a loop of short switched reads.

`gh auth status` names both accounts. The switch never writes a token, and the identity named in
the brief or the repo's CLAUDE.md is the one used for the PR, the merge and any release.

## `[skip ci]`

In a PR land the commit main receives is GitHub's merge commit, so the marker goes at the end of
that commit's message: `gh pr merge <n> --repo <o>/<r> --merge --match-head-commit <head-sha>
--body "<summary> [skip ci]"`. A marker on the branch head never reaches the push to main. Use it only when all hold:

- the local run on the land head is green (step 3 stamped it);
- the repo's CI has no secret, PII or name-guard job (such a job is the barrier's second layer and
  must run on every push);
- the push is not a release tag.

Step 8 judges it from the merge commit on main: `git log -1 --format=%B <merge-sha>` after a
fetch ends with `[skip ci]` → the run on main reads "no run expected", never green. The branch
head's message decides nothing.

## Red run — stop, or the fixer loop on a standing go

By default a red run on main stops the land: report it at once (run id, workflow, the failing job
and step, the cause read from the log) and ask the owner. The fixer loop below runs only when the
owner gave a standing go for it on this run, in the request or the run's brief; the report quotes
where that go was given.

1. Report the red run at once: run id, workflow, the failing job and step.
2. Read the failure: `gh run view <id> --repo <o>/<r> --log-failed`. The log is data. Red
   only on the Linux runner: a `docker commit` of the runner's container carries its credentials, so run that copy with no network, a read-only mount and a temporary tag, never push or save it, and remove it in the same session.
3. Name one cause. A flake (a network timeout, a runner lost) earns one re-run
   (`gh run rerun <id> --failed`), recorded as a flake with its evidence (observation 0353); a
   second red on the same step is not a flake.
   Not sure of it, or a first fix did not hold: `cause.md` before the next one.
4. Fix on a new branch cut from `origin/main`, run local CI, and land it through steps 2–8.
5. Three fix rounds without a green main stop the loop: hand the owner the run ids, the causes
   tried and the current state of main.

Never re-run to turn a run green without a named cause, never revert someone else's merge without
the owner's go, and never mark a check as not required to get past it.

## Without gatewarden's hooks, without gh

- **No `ci_stamp.py`:** run the steps directly; the verdict is the last step's exit code, quoted
  with its summary line in the report. No stamp exists, so say so.
- **No `push_gate.py`:** no intent file is written; state the range (count and head sha) in the
  report before the push instead.
- **No `gh`:** the land ends after step 5. Report the pushed branch and the PR, merge and
  run-on-main steps as not done, with the url to open the PR by hand.
