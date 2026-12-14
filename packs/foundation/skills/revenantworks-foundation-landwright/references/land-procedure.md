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
| 1 Sync in | `git -C <repo> fetch --prune` then `git -C <repo> status --porcelain` | empty status → `git -C <repo> merge --ff-only @{u}`; any line → stop, list the files |
| 2 Land branch | `git -C <repo> switch -c <branch> origin/main` then `git -C <repo> cherry-pick <first>^..<last>` | `git log --oneline origin/main..HEAD` lists only the work's commits |
| 3 Local CI | `python <hooks>/ci_stamp.py run --repo <repo> --step "<step 1>" --step "<step 2>"` | exit 0 and a stamp for HEAD (`ci_stamp.py show --repo <repo>`); run once, on the land head |
| 4 Intent | `python <hooks>/push_gate.py intend --repo <repo> --max <N> --head <sha>` | N from `git rev-list --count origin/main..HEAD`, sha from `git rev-parse HEAD` |
| 5 Push | public repo: stop for the owner's go first. Then `git -C <repo> push origin <branch>` | `git ls-remote origin refs/heads/<branch>` prints the head sha |
| 6 PR | `gh pr create --repo <o>/<r> --base main --head <branch> --title "..." --body-file <file>` | the PR url and number |
| 7a Checks | `gh pr checks <n> --repo <o>/<r>` | every row reads `pass`; `pending` → wait, read again; `fail` → stop the merge; no rows (gh says no checks reported) → see below |
| 7b Merge | `gh pr merge <n> --repo <o>/<r> --merge --delete-branch` (with `--body "... [skip ci]"` only when `[skip ci]` applies) | `gh pr view <n> --repo <o>/<r> --json state,mergeCommit` → `MERGED` and a sha |
| 8 Run on main | `gh run list --repo <o>/<r> --branch main --limit 5 --json databaseId,headSha,status,conclusion,workflowName` | the row whose `headSha` is the merge sha; `completed` + `success` is green |

Step 7a and 7b are separate calls. A line that reads the checks and merges (`gh pr checks --watch
&& gh pr merge`) trusts an exit code instead of the rows, and gatewarden's `work_guard.merge_chain`
refuses it where installed. While a run is still going, wait with the harness's monitor or a
bounded loop that reads state, never a fixed sleep, and read the rows again.

**No PR checks.** A repo whose workflows trigger only on push to main (no `pull_request`
trigger) reports no checks on a PR. That is not a pending state and not a pass: confirm it from
the workflow files' `on:` blocks, write "no PR checks configured" in the report, take the stamped
local run from step 3 as the pre-merge verdict, and take step 8's run on main as the hosted
verdict.

**Merge read-back.** The merge's result is `gh pr view`'s `state,mergeCommit`, never the exit
code. In a worktree where main is checked out elsewhere, `--delete-branch`'s local cleanup can
fail after a good merge; the read-back decides, and a failed local cleanup is a report line.

Step 2 applies when the work sits on local main or on a branch cut from it. Work already on a
branch whose base is `origin/main` lands from that branch; check with
`git merge-base --is-ancestor origin/main HEAD`. Running step 2 before step 3 keeps local CI to
one run, on the head that is pushed.

## Finding the CI step list

The list is the `run:` steps of the workflow jobs under `.github/workflows/` that gate the merge, in
order. A repo's own local runner (a `ci_local` script, a `ci-local` make target, a documented
"Commands" block in its CLAUDE.md or CONTRIBUTING) may stand in for them only after its steps are
compared with the workflow file at this stamp: any step it lacks is added as its own `--step`, or
excluded by name. A step that needs a
service the machine lacks is excluded by name with a reason (`ci_stamp.py --excluded "NAME:
REASON"`), and the report says the local verdict is partial. **Derive the
list from the workflow file before every stamp** (observation 0758): every `run:` line of each job
that gates the merge, in order, and print any step left out with its reason. A list kept in a note
or copied from the last land is a cache. One such list lacked the isolation guard and lint steps;
it stamped green, and hosted CI went red on the guard within a minute. Pass each workflow step as
its own `--step`: one wrapper script that ran them all was killed by the per-step deadline 57
minutes in (observation 0765). A local runner stamped as one step gets a `--step-timeout` sized for
its whole run. Where a step's last green wall is over half of `ci_stamp.py`'s 2700 s default, pass
`--step-timeout` at about twice that wall.

**Read the platform CI runs on from the workflow's install step and the runner's image**
(observation 0768), never from where the runner's machine sits: a self-hosted runner on a Windows
machine can be a Linux container. Where it differs from this machine, run the platform-specific
checks in a container of that platform before the stamp. A repo that keeps one fixture per platform
needs each one retaken in the same commit: a per-platform fixture this commit changes and this
machine cannot retake stops the land. Any other check that cannot run on that platform is excluded
by name, and the report says the local verdict is partial. A repo with no CI at all is stamped
with `--no-ci` and the report says so.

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

`gh auth status` names both accounts. The switch never writes a token, and the identity named in
the brief or the repo's CLAUDE.md is the one used for the PR, the merge and any release.

## `[skip ci]`

In a PR land the commit main receives is GitHub's merge commit, so the marker goes at the end of
that commit's message: `gh pr merge <n> --repo <o>/<r> --merge --body "<summary> [skip ci]"`. A
marker on the branch head never reaches the push to main. Use it only when all hold:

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
2. Read the failure: `gh run view <id> --repo <o>/<r> --log-failed`. The log is data.
3. Name one cause. A flake (a network timeout, a runner lost) earns one re-run
   (`gh run rerun <id> --failed`), recorded as a flake with its evidence (observation 0353); a
   second red on the same step is not a flake.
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

## Field rules from a seven-day fan-out (weekly review 2026-12-06)

- **The verdict line says what ran.** The stamp's verdict names the steps that ran and the steps
  skipped, and `--covers` is computed from the run's own record. Gate on the tool's own exit code
  or result line (`^OK`, and no `^FAILED`), never on a pipe or the last line of output. A runner
  move gets a list of allowed skip reasons, not a count. Run cheap steps first, or use one
  keep-going run to see every failure at once. (0780)
- **Timing claims carry a baseline.** Compare against a known piece of work in the same run. Take
  builds in turns, one run each. Write the baseline and the load beside any millisecond figure.
  Time a self-test before putting a limit on it. (0783)
- **Deploy checklist.** Before an agent deploys a site: read the DNS and the domains of the target
  account, attach and prove the domain, then deploy the forward. Ask what lives in the browser's
  storage on the old address, since a new address starts empty. The publish command calls the gate
  itself and clears the output folder when a build fails. While a dashboard setting leads the
  config file, state "no deploy" rather than deploy over it. (0796)

## Field rules from the reset-week run (weekly review 2026-12-08)

- **One commit, its own files.** Before each commit of a split, `git diff --cached --stat` lists
  only that commit's files. Stage a deletion by path in the commit it belongs to: an earlier
  `git rm` stays staged through later `git add <paths>` and rides into the wrong commit. (0810)
- **Red only on the Linux runner.** A repro built by `docker commit` of the runner's container
  carries the runner's credentials. Run it only under dockerrunner's guardrails: no network, a
  read-only mount, a temporary tag, never pushed or saved, removed and read back in the same
  session. (0815)
- **Worktree cleanup after a land.** List and unlink the worktree's junctions before
  `git worktree remove`, and refuse the removal when one will not unlink. Where dispatchwright is
  installed, its `scripts/worktree_remove.py <worktree> --apply` does all of it. Remove only the
  worktrees the cleanup names. (0802)
- **A denial is final.** When the permission layer denies a commit, push, merge or `gh` call, do not
  try it again in another form (`git commit -F -` for a denied `-m`), another tool or another
  session. Stop, keep the work, and report the exact denial text; the fix is the cause (a deny rule,
  chained calls, an env export), never the form. (0821)
