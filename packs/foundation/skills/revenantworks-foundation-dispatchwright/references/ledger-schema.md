# The run ledger

Read this when you write a ledger, close a row or resume a run. The ledger is one table with a row per
unit. Each row is written before the unit starts and updated when it commits, pushes and closes.

## Contents

- Where it lives
- Header
- Columns
- Status
- Writing a row
- Closing a row
- Example
- Resuming

## Where it lives

`<repo>/.dispatch/runs/<run-id>/ledger.md`, in the repo the run works on. The run id is a date and a few
words, such as `2026-01-12-docs-sweep`. Briefs go in `briefs/`, unit reports in `waves/`. A run over
several repos keeps one ledger and names its place in every brief.

- **Private repo:** from the user's go on, commit the ledger at every write, on a run branch cut from `origin/main`. Uncommitted
  records vanish with one stash.
- **Public repo:** keep the run folder out of git. It holds decisions, account names and internal paths.
  If a run file is ever staged there, check it for names, paths and keys first.
- Before the first row, run `git check-ignore -v <ledger path>`. In a private repo a match is a stop:
  narrow the ignore rule. In a public repo no match is a stop: add one.
- Use paths relative to the repo.
- Do not edit tracked run records while that repo's local CI runs, if the CI resets the tree.

## Header

Short lines above the table, each only when it is needed:

- `records: private (committed)` or `records: public (off git)`;
- `controller session: <id>`, rewritten when another session takes over;
- `rules: <path> @ <commit>`, checked before each wave; a change is read and passed on;
- `parallel: N`, a lower limit on open units than 6;
- `Meters at plan (<date and time>): weekly <N>%, top model <N>%, resets <date>`, again at each landing;
- `Recovery state entered <time>: <what is red>; fixer <unit>; nothing else lands`, and `Exit <time>` on
  the same line when it is over;
- **Plan status:** `item | built | next | blocked by`, each checked in the code and not in a plan file;
- **Rulings:** each decision by the user, in their words, and the brief that will carry it out. It stays
  open until that work has landed;
- **Actuals:** `unit | class | estimate | actual | ratio | rework`, one line per closed row.

## Columns

| Column | What it holds |
|---|---|
| `unit_id` | A short name such as `U1`, the same in the brief. A second run of a unit gets a suffix, `U1-R2`. |
| `task` | One line. |
| `items` | Tracker items this unit carries, when the run has a tracker. |
| `class` | `mechanical`, `structured` or `judgment`. |
| `model` | From `tier-routing.md`, with its version. |
| `effort` | What will really apply: the value in the agent definition or the launch call, else `inherited (session medium)`. |
| `surface` | `inline`, `subagent (background)`, `subagent (foreground)` or `remote worktree`. Add `· def: <agent definition>` when one is used. A step the controller does is named here. A call that starts N agents ends with `xN`, and counts as N. |
| `repo` | The repo it writes, or `—` for a read-only unit. |
| `worktree/branch` | The unit's own folder and branch. |
| `files_allowed` | Paths it may change, the same as in the brief. |
| `blocked_by` | Rows that must close first, or `—`. |
| `call_cap` | Tool calls allowed, as the tool counts them. |
| `expected_artifacts` | What it will produce. A report has its own path per unit. |
| `estimated_tokens` | A number and what it rests on: `60000 (median of 4 rows)`, `400000 (user)` or `unestimated`. For `xN`, the total. |
| `actual` | `<tokens> / <calls> / <minutes>` from the tool's own notice. A figure the unit gives about itself is marked `self-reported`. |
| `harness_tokens` | The token number alone, or `n/a` when the tool shows none. Needed to close a row. |
| `rework` | Fix rounds, with the finding ids. |
| `meters` | Other meters used: `ci_min=4`. |
| `window` | `this 5-hour window`, `this week`, `next 5-hour window at HH:MM`, `next week`, `too large`, `unfitted` or `unfitted (user go)`. |
| `shared_artifacts` | Content shared with another writer, and who owns it. |
| `dispatch_ts`, `commit_ts`, `push_ts`, `done_ts` | Times from the clock, in the same command as the step. Never typed, never `about`. |
| `commit_sha`, `remote_sha` | What the unit reported, and what `git rev-parse origin/<branch>` shows. |
| `ci_green` | `yes`, `no` or `n/a`, read for that exact commit. |
| `reversal` | How to undo a change outside git: the command or the old value. |
| `notes` | Reasons and anything else. |
| `status` | One bare word: `planned`, `dispatched`, `committed` and the others in the next section. |

`unit_id`, `model`, `effort`, `surface` and `status` are the least a table needs. Drop columns the run does
not use.

## Status

| Status | Means |
|---|---|
| `planned` | Written at plan time, not started. Does not count as open. |
| `dispatched`, `committed`, `checking` | Open. These count against the limit of 6. `checking` waits for a queued check. |
| `landed locally` | Committed in the local clone, push still to come. |
| `pushed` | On origin, not yet checked. |
| `verified` | The commit on origin was compared and CI is green on it. |
| `done` | Closed with no commit: a read-only unit, nothing to change, or work taken over by another unit. Say which in `notes`. |
| `unverified` | A claim that could not be proven. Say what failed. |
| `stalled`, `failed`, `resumed` | Stopped, failed with a reason, or taken up again. |

The cell holds the bare word. Reasons go in `notes`.

## Writing a row

Only the controller writes. Write the row and read it back in one call, and launch in a later one: in one
parallel batch the launch goes out even when the write fails.

`ledger_row.py` does it with times from the clock. `<dispatchwright>` is this skill's own folder:

```bash
python <dispatchwright>/scripts/ledger_row.py add   --ledger LEDGER.md --unit U2 --task "rename the key" --class mechanical ...
python <dispatchwright>/scripts/ledger_row.py close --ledger LEDGER.md --unit U2 --status dispatched   # a planned row starts
python <dispatchwright>/scripts/ledger_row.py close --ledger LEDGER.md --unit U2 --status verified --harness-tokens 52000
python <dispatchwright>/scripts/ledger_row.py log   --ledger LEDGER.md U2 landed, review found nothing
```

`--help` lists the options. Without Python, insert the row by a command that prints the clock's time. Put
it directly under the last row; a Markdown table ends at the first other line. Every row has as many cells
as the header.

## Closing a row

- Close on the unit's return, not on an interim message, and not only at the final check.
- "Done" for a repo change stands beside a commit that is on main. Before that, name the branch.
- The line that ends the run lists every branch left, its commit, and whether origin has the same one.
- A run built from notes reads them again before it closes them. Someone may have changed one.
- A list of known limits is tested last: run each row's own input against the final head.

## Example

```
| unit_id | task | class | model | effort | surface | repo | files_allowed | blocked_by | call_cap | estimated_tokens | harness_tokens | dispatch_ts | commit_sha | remote_sha | status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| U1 | fix README paths | mechanical | <small model> | low | subagent (background) | shop | README.md | — | 30 | 40000 (user) | 38200 | 2026-01-12 14:02Z | a1b2c3d | a1b2c3d | verified |
| R1 | survey the docs | judgment | <everyday model> | medium | subagent (background) | — | — | — | 60 | 90000 (median of 3 rows) | | 2026-01-12 14:05Z | | | dispatched |
```

## Resuming

1. `git fetch origin`, then `git log --oneline origin/main -5`, then the ledger, then `decisions.md` if there is one. No ledger where
   one should be: `git stash list` and `git reflog -5`.
2. Turn every closed writer row whose commit is not on origin (for `landed locally`, not on the local branch)
   into `unverified`.
3. Check each base with `git merge-base --is-ancestor <base> origin/main`. An old commit can still exist after
   a history rewrite, so existence proves nothing.
4. For each open row, read its worktree and report file before you decide that it died.
5. Resume a workflow in the session that started it, where the tool allows that; finished agents return their
   saved results. From a new session, start it from the script saved beside the ledger.
6. To go on in a new session, write the prompt to a file in the run folder and start the tool with "Read
   `<path>` and follow it".
