# Ledger schema

The run ledger is the one artifact Reconcile (SKILL.md §8) trusts over any agent's word. One row
per dispatched unit, written at three points in its life — dispatch, commit, push — never
reconstructed from memory after the fact. A row may also be written earlier, at plan time, with
status `planned` and its tracker `items`; it turns `dispatched` at launch, the first write the
guard counts.

## Contents

- Where it lives — committed in a private repo, off git in a public one, `git check-ignore` at
  plan time, the lookup order
- Fields — every column, including `files_allowed`, `blocked_by`, `call_cap`, `actual`, `rework`,
  `meters` and the ledger v2 close fields; row validation
- Timestamps — one clock call, never a `~` time
- Header blocks — plan status, milestone health, rulings with their home, meters, recovery state,
  actuals
- Closing a row — every end state, including `landed locally` and `unverified`
- Worked example row
- Writing the ledger — the row write before the launch; how a brief names its unit
- Resuming a run, a workflow wave included

## Where it lives

A run directory inside the repo being worked, not this skill's own folder and not a path outside
the repo (one exception: `brief-variants.md`, Preflight, a run folder that refuses the trial write):
`<repo>/.dispatch/runs/<run-id>/ledger.md` (or `.csv` — either is fine, a run picks one
and states it in the plan). `<run-id>` is a short date-plus-slug the plan names once, e.g.
`2026-08-18-estate-sweep`.

**Hook-written run records stay out of a repo whose local CI needs a still tree** (observation
0380). A file a hook appends to every turn (`actuals.jsonl`) changed mid-run and voided a green
local CI twice. Gitignore it and commit a rollup at wave ends, or have the repo's local CI exclude
that path by name; never run the stamped CI in the background while such a hook is live. Run
the repo's whole-tree content checks on the run folder before committing it.

**Committed in a private repo, off git in a public one** (observations #0032, #0203; owner ruling
2026-10-01). The plan states which case the run is in, as one ledger header line:
`records: private (committed)` or `records: public (off git)`.

- **Private repo:** the ledger, any `RESUME.md`, and any `OWNER-STEPS.md` beside it are committed
  to the run's own repo at every one of the three write points below — SKILL.md §5's durability
  contract applies to the run's own record, not only to the units it dispatches. Untracked state
  is one `git stash` (a session handover, a teleport, a worktree switch) away from vanishing, and a
  session that finds a clean tree reads that as "nothing to recover" rather than "something got
  stashed" — see Resuming a run, below.
- **On a run branch, never local `main`** (observation 0736): the controller commits its records
  (ledger rows, observations, surface checks) on a run branch cut from `origin/main` and lands
  that same branch, so there is one history; records committed to local `main` and landed as
  copies left `main` hundreds of commits diverged, twice.
- **Public repo:** run records stay untracked — the run directory is git-ignored, and the records
  live on disk or in a private companion repo that is committed at each write point instead. A run
  record carries owner decisions, account names and internal paths that a public history keeps
  forever. If any run file is ever staged in the public repo, leak-check the staged files first
  (names, paths, emails, credentials) and stop on a hit. Because untracked records can be stashed
  away, the `git stash list` check in Resuming a run applies with more force here.
- **Both:** records use repo-relative paths only, never a user-profile or drive path. If the run
  directory lives in a repo with no remote, say so in the header so a reader knows a local commit
  there is the only copy that exists anywhere.

**At plan time, run `git check-ignore -v <ledger path>`** (observation 0191). In a private repo,
a match is a stop: name the ignore rule it prints, because an ignored ledger is committed by
nothing but `git add -f`, so every write point below would record nothing. Narrow the rule
(ignore `.dispatch/**/cache/`, never the run directory) before the first row is written. In a
public repo, a match is the expected state; no match means the run directory would be committed,
so add the ignore rule before the first row.

**Lookup order** (observation 0172) — the ledger a session, a resume and the guard all read is the
first of:

1. `CLAUDE_DISPATCH_LEDGER` — names one file and wins outright; set it when a run's units span
   more than one repo and write to a shared location.
2. A pointer file, `.dispatch/ledger-path`, one line naming the ledger, in a searched directory.
3. In a linked worktree with no pointer of its own, the main checkout's pointer, folder for folder
   (observation 0980): a checkout gives an old run's tracked ledger a new date, so it looks live.
   A worktree ledger goes first only when the main checkout has no file of that path and it names
   this session, or is the newest live one, holds the brief's unit as `dispatched`, and the
   pointer's ledger has no row for that unit. **A unit in both runs is refused:** the pointer's
   ledger has a row for it, and a live ledger that only the worktree has holds it in a row that is
   not closed (`planned` counts). Go back to the run's folder; or, when the worktree's run is
   meant, write its ledger's path into `.dispatch/ledger-path` there or name its run folder in the
   brief. With no row or a closed one in the worktree's ledger, the pointer's row still opens the
   launch.
4. `.dispatch/runs/*/ledger.{md,csv}` in the session's working directory, then in each parent up
   to the repo root — so a session started in a subfolder still finds the run. For a linked
   worktree whose main checkout has no pointer, the main checkout's run ledgers come next. Of a
   ledger that both have, the newer file is read (a tie: the main checkout's); equal text is
   skipped. A worktree made after the run's last write has the newer date, so a run with
   worktrees needs the pointer.
5. Pinned roots named in `CLAUDE_DISPATCH_ROOTS` — for a session whose working directory sits
   outside the run's repo.
6. The launch-root pointer `~/.dispatch/ledger-path` (same one-line format;
   `CLAUDE_DISPATCH_HOME_POINTER` names another file), read when steps 2-5 find no current
   ledger (observation 0735). A unit in a worktree (`.git` is a file) or in a clone that is not
   the launch root then reaches the live run; a stale ledger nearer the cwd no longer hides it.
   Write the pointer at plan time when units run outside the launch root.

A launch prompt that names its run folder by path (`<repo>/.dispatch/runs/<run-id>/brief.md`)
is checked against that run's ledger before this order (observation 0675); only
`CLAUDE_DISPATCH_LEDGER` outranks it. **A ledger kept anywhere the order would not find it** (a
notes worktree, another repo) **is registered at plan time, not at the first refusal**
(observation 0702): set `CLAUDE_DISPATCH_LEDGER` or write the pointer then, read any existing
pointer first, and record its old value in the ledger header.

`dispatch_ledger_guard.py` (the PreToolUse hook, an optional rig install kept in the `claude-skills`
repo under `.claude/hooks/`) follows the same order. In a session the gate has put in dispatch mode
it refuses a launch with no ledger row; elsewhere it refuses only one that may run the top tier, any
Workflow included. A refusal for a missing ledger or row prints the folder the search began in, and
every one it searched when it found no ledger. When that folder lies in a linked worktree, go back
to the run's folder before you write a row; the refusal also names a live ledger that only the
worktree has. The guard warns (never blocks) when the ledger is git-ignored or a closed row carries
anything but the bare word `done`.

## Fields

| Field | What it holds |
|---|---|
| `unit_id` | Short, stable — `U1`, `U2`, `LAND31`, `FIX-SW`, … The id a unit's own brief and its ledger row share, written the same way in both (Writing the ledger, How a brief names its unit). |
| `task` | One line: what the unit does. |
| `items` *(tracked runs)* | The tracker item ids this unit carries, comma-separated (`B1, B2`), or `—`. `scripts/tracker_sync.py` reads it for `next` and the missing-item check (`references/tracker.md`). |
| `class` | `mechanical` \| `structured` \| `judgment` — the three work classes one large rebuild's lesson names, and the input to Tier (§4). |
| `model` | Read from this skill's own `references/tier-routing.md` — never invented, never rounded up "to be safe" (self-contained since 1.2.9, observation #0073). |
| `effort` | From the same file, **written as it will bind** (observation 0179): the value in the agent definition the unit launches by, or `inherited (<session effort>)` where the surface has no definitions, with the effort word filled in: `inherited (session low)` passes the ledger guard, `inherited (session)` fails it (observation 0727). Never the intended value alone. |
| `surface` | `inline` \| `subagent (background)` \| `subagent (foreground)` \| `teammate` \| `remote worktree`, plus `· def: <agent definition>` when the unit launches by `subagent_type` (tier-routing.md, How effort actually binds). **`subagent (foreground)` is a CLI-only surface** (observation 0534): the desktop app (Claude Code 2.1.302 and later) runs every main-conversation subagent in the background, so a planner that needs a blocking wait on a unit uses its completion notice, not a foreground launch. **`teammate`** (an agent-teams teammate) is for read-only research and review waves only: an in-process teammate cannot be resumed, takes the lead's effort when it runs the lead's model, cannot nest, and the feature is experimental. **A row for a Workflow or Task call that itself fans out to more than one agent states the count as an `x<N>` token, plain letter x, last in this cell (after any `· def:`)** — `subagent (workflow) x245`, not three rows for 245 agents (observation #0022). `dispatch_ledger_guard.py`'s `open_unit_count()` parses the token and counts the row as N units against the 6-unit wave cap; a missing or malformed token (no digits, `x0`, `xN`) defaults to 1. Two tokens in one cell: the last one wins. **Where a step in this unit's route needs a credential the unit may not switch to, the split is recorded here too** — `subagent (background) · PR and release: controller` (observation #0088). |
| `repo` | The repo this unit writes, or `—` for a read-only unit. `—` (or the bare word `none`) is the read-only marker: free text such as `none (read-only)` reads to a guard as a repo name (observation 0387). |
| `worktree` / `branch` | The path and branch a writer unit runs in (§6). `—` for a unit that shares the main tree. Name the unit's own folder, never the parent of several: the guard refuses a writer whose path another writing row at `dispatched` names (observation 0847). It compares the path only, up to the first space; a branch behind it does not set two rows apart. |
| `files_allowed` | The paths or globs this writer may change (observation 0183). The brief states the same list; Reconcile runs `git diff --name-status <base>..<sha>`, and a path outside the list makes the row `unverified`. Two writers in one repo need disjoint lists (SKILL.md §6). `—` for a read-only unit. |
| `blocked_by` | The unit ids this row waits on, or `—`. A row launches only when every row it names is closed; the wave table orders by these edges. A row whose brief names another row's report carries that row here; an interim copy is never read as the result (observation 1011). A step sheet for the owner waits on every unit that changes what the sheet describes (observation 1018; `brief-variants.md`, Owner step sheet). A plan row marked optional has both arms written before the go: what follows when it is taken, and what follows when it is not. |
| `call_cap` | The tool-call ceiling the brief gives the unit (observation 0165), **counted by the harness**, never by the unit (observation 0280): the unit stops near 0.85 of it to leave room to commit and report, and §7's 2x-budget stop reads the harness's count as the only evidence. Part of the cap is reserved for verification (unit-brief-template.md, Budget). There is no per-unit token stop; a size gate names the tool that measures it. A controller session cannot write gatewarden's caps file (the auto-mode classifier refuses the edit as self-modification, observation 0371), so until the call-cap hook reads the cap from the launch itself, the barrier is a cap per agent definition in that file, placed by the owner; the hook is gatewarden's, the cap is this row's. |
| `expected_artifacts` | What the unit should produce — a file, a commit, a report — stated before dispatch, not inferred after. A report names a distinct path per unit (`waves/<unit_id>.md`): two rows with the same report cell read to the guard as a shared write target, even when both are read-only (observation 0416). |
| `estimated_tokens` | The plan's own estimate, with its basis beside it — `60000 (median of 4 rows)` or `400000 (owner)`. **A row for a Workflow or Task call that fans out to N agents holds N × the per-agent figure** — the N being the `x<N>` token on its `surface` cell — so the guard can take the column as written. The guard sums this column over the open rows exactly as written; a cell it cannot read as a number counts as 0 and is named in its warning. |
| `actual` | `<tokens> / <calls> / <min>`, copied from the harness's completion notice (observation 0144). A figure the unit reports about itself is written with `(self-reported, unverified)` and never feeds a calibration. |
| `rework` | `0` or the number of fix rounds the row needed, with the finding ids — the input to the actuals block and to measured-cost tiering (tier-routing.md). |
| `meters` | What this unit spent per meter besides Claude tokens, from readings taken at dispatch and at close (`references/meters.md`): `ci_min=4 api=120`, or `—` when it spent none. Free local tools write `local`. |
| `harness_tokens` | The harness's token figure for the unit, the number only. **Mandatory at close** for every row that ran an agent (observation 0271). |
| `done_ts` | Timestamp the row closed (Timestamps, below). **Mandatory at close.** |
| `ci_green` *(writer rows)* | `yes` \| `no` \| `n/a` — the remote CI result on `remote_sha`, read by full sha. |
| `bar_met` *(rows with a gate)* | `yes` \| `no` \| `advisory` — the gate's bar as re-derived at Reconcile; `advisory` when the bar is below measured rig noise. |
| `round_reason` *(fix rounds)* | `finding` \| `gate` \| `ci` \| `owner` \| `brief-defect` — why this row exists, when it is a fix round. |
| `trial_arm` *(trial rows)* | The arm a model or rule trial assigned this row (`on`, `off`, `later`, or a model alias), else `—`. |
| `est_wall` *(optional)* | The plan's wall-time estimate, or `—` when no sample exists. |
| `window` *(optional)* | Where the fit placed the unit: `this 5-hour window`, `this week`, `next 5-hour window at HH:MM`, `next week`, `too large`, `unfitted`, or `unfitted (owner go)` (SKILL.md §6). Written from the budget decision file where a pacing skill wrote one; otherwise from dispatchwright's own simple fit. |
| `pct_at_dispatch` / `pct_at_reconcile` *(optional)* | The windows' used-percentages at launch and at Reconcile, `5h=23.5 7d=41.2`, taken from the same clock call as the row's timestamp. Never back-filled from memory. A pacing skill reads the pair as one calibration point. |
| `shared_artifacts` *(optional, parallel-writer waves)* | Content this unit's file shares with another writer's — a table, a string set, a constant — and how it was settled: `central` (fixed before dispatch; quote it verbatim), `owner: <unit_id>`, or `—`. Enumerated by grepping the whole document set before the split (observation #0082). The re-check diffs exactly these cells. |
| `script_archive` *(optional, workflow rows)* | Path of the wave script as archived beside the ledger — the record, never a launch handle. |
| `script_launch_handle` *(optional, workflow rows)* | The path the harness returned when it persisted its own copy of the script, with the session it was issued in. Valid for that session only (observation #0081). |
| `dispatch_ts` | Timestamp the row was written, before the unit launched (Timestamps, below). |
| `commit_sha` | The commit the unit made, once it reports one. |
| `commit_ts` | Timestamp the commit line was added to the row. |
| `push_ts` | Timestamp the row was updated after a confirmed push. |
| `remote_sha` | What `git rev-parse origin/main` (or the unit's branch) actually shows — the field Reconcile checks, not `commit_sha`. |
| `reversal` | How this unit's change is undone: the exact command, or the path of the file holding the prior state — named in the report of the unit that made the change and written here by the controller with `commit_sha` (observation #0045). A row whose only surface is a git commit may read `—`; every other surface carries its own. Reconcile treats an empty `reversal` on a landed non-git row as unverified. |
| `status` | `planned` \| `dispatched` \| `committed` \| `checking` \| `landed locally` \| `pushed` \| `verified` \| `done` \| `unverified` \| `stalled` \| `failed` \| `resumed`. Only `verified` means `commit_sha == remote_sha` was checked and matched; `done` is the closing state for a unit that produces no commit; `checking` is a unit that exited with its final check queued, until the verdict exists. `planned` is a row written at plan time, before launch; it is not open, so the guard never counts it against the wave cap. The open states are `dispatched`, `committed` and `checking`: the guard counts them against the wave cap, binds a launch to its own open row, and logs each launch in `~/.claude/dispatch-launches.json`, so a second launch of a unit whose row was not rewritten since is refused (observation 0425). |

The optional columns are optional: `dispatch_ledger_guard.py` tolerates a ledger without them —
every ledger written before they existed — and a plan that omits them loses only their record.

**Row validation (ledger v2, observation 0271).** Every cell with a value list above (`class`,
`status`, `ci_green`, `bar_met`, `round_reason`) holds exactly one listed value; `actual`,
`harness_tokens` and `estimated_tokens` lead with a number; every timestamp matches the
Timestamps format; a closed row has `harness_tokens` and `done_ts`. A row that fails any check is
malformed: the controller fixes it before the next launch and never reads it as calibration.
A v2 ledger says so in one header line, `ledger: v2`. In dispatch mode `dispatch_ledger_guard.py`
checks every row of a v2 ledger at every launch, so one malformed row stops all launches.
Without that line, or without the hook, the check runs by hand.

## Timestamps

`dispatch_ts`, `commit_ts`, `push_ts`, `done_ts` and every calibration reading come from **one clock
call** per write — `date -u +"%Y-%m-%d %H:%MZ"` or its equivalent — and the readings written beside
it are taken in the same step (observation 0174). A time written with `~`, or recalled rather than
read, is refused: it is exactly the guess the ledger exists to replace. **The controller never types
a time** (observation 0343): not a planned launch time ("dispatched 15:40Z" written at 15:29Z), not
a placeholder ("pushed 17:2xZ"). The stamp comes from the same command that launches, commits or
pushes — `git push origin main && date -u +"%Y-%m-%d %H:%MZ"` — or from a writer that reads the
clock itself, such as the rig's `dispatch_budget_write.py` for the budget file. The Edit tool cannot
read a clock, so it never writes a row, a `done_ts` cell, a log line or a state line: a command that
stamps them does, `scripts/ledger_row.py` with `add`, `close` or `log` (observation 1008). When a
return's notice says how long ago it ended, that number goes in as `log --ended-min-ago N`, never as
a time worked out by hand; `log` refuses words that begin with a time, a date in figures or such a
placeholder in their common forms (`as of 18:52Z`, `HH:MMZ` and `1/2/26` still pass), and no check
reads a time further on in them. What only looks like a time (`10h15 of work`, `1:10 scale`) is
refused too: begin with another word. Since a rule sentence did not hold
(observation 0709, the second instance of 0343), the guard refuses a launch whose own row's
`dispatch_ts` runs more than 2 minutes ahead of its clock, or is empty in a v2 ledger.

## Header blocks

A ledger opens with short blocks above the rows. Each is optional until the run needs it. The
blocks may be tables: the guard reads the first pipe table whose header holds `model`, `effort`
and `surface` as the unit rows, and a refusal names the table it read (observation 0361). So no
header block carries all three of those words in its header.

- **Controller** (observation 0408) — one line, `controller session: <session id>`, written when
  the run is claimed and rewritten when a resumed session takes it over. The run's actuals belong
  to that session only: a cost record or hook that writes "for the active run" checks this line
  (or the dispatch flag's session id, or `CLAUDE_DISPATCH_LEDGER`), never the newest ledger by
  modification time (`references/mods.md`, D7).
- **Rules file** (observation 0962) — `rules: <path> @ <commit or hash>`, written at the start and
  compared before each wave (`git log -1 --format=%h -- <path>`; an untracked file takes a hash). On
  a change, read the difference and log in Rulings what it means for the running and the next units.
  Whoever changes a shared rules file sends one line to each session under it.
- `parallel: N`, alone on its line (`# parallel: N` too) — this run's own lower limit on open units;
  it never raises the shared cap. A `parallel:` line the guard cannot read sets no limit; it warns
  (observation 0890).

- **Plan status** (observations 0101, 0113, 0117, 0147, 0158) — one table, `item | built | next |
  blocked-by`, for the plan the run serves. Confirm each dependency exists at HEAD by symbol (a grep
  for the function or constant), never by a sentence in a plan file. A landing out of order records
  which items it subsumes. **Drift alarm:** after N off-plan units (the plan names N; 3 by default)
  the controller stops and asks whether the plan or the run is wrong.
- **Milestone health** — one line per milestone the run serves: `milestone | red/green | the
  machine-verifiable check that decides it` (a test target, a CI job, a grep with an expected
  count). A phase closes only when its line reads green from that check, never from a summary.
- **Rulings** — one row per owner ruling: the ruling verbatim, the sections of the plan it inverts,
  its **home** — the brief and section that will carry it — and its state. A ruling with no named
  home is an open item (observation 0276). A ruling row stays open until the landing that carries it
  out is verified; it is never closed by the ruling itself. A trial ruling carries a tally line
  under it — `arm | unit | result`, one entry per closed trial row — updated at each close, so the
  arm the next row is due is read, not reconstructed (observation 0280). **An answer is a ruling
  too** (observation 0337): when a fix unit closes with open owner questions, each becomes a ruling
  row naming the brief lines it changes. The user's answer opens an apply step (edit those lines,
  commit the brief), and the row closes only when the brief says it; a line in a decision log is not
  the apply. **A wave boundary or trigger a decision names** ("after T05n", "end of wave 2") is
  derived from the brief order and checked: the named row must be in the wave the trigger expects,
  or the trigger never fires. **A ruling rests on a checked fact** (observation 0979): a reader's
  claim marked inferred, likely or not tried stays an open question in the plan until somebody has
  opened the code or the tool it speaks about. A note that a later unit will prove it does not make
  it a ruling.
- **Meters** — the reading per meter at plan time and at each land, with the wave's spend and the
  room left (`references/meters.md`).
- **Recovery state** — when entered, why, which fixer runs, when exited (SKILL.md §6).
- **Actuals** — one line per closed writer row: `unit | class | est | actual | ratio | rework |
  meters`.
  It is the run's own measured cost per class; a pacing skill may read it, and tier-routing's
  measured-cost rule reads it.

## Closing a row

Every way a unit can end needs a defined end state, **including the ways that produce no commit**
(observation #0023). A lifecycle whose only exit is a matched sha leaves read-only units and
failures parked at `dispatched` forever: twenty-five open rows once blocked a launch against a
six-unit cap, sixteen of them units that had finished hours earlier.

| How the unit ended | Closing status | Written when |
|---|---|---|
| Writer unit, sha matched on origin | `verified` | Reconcile confirms `remote_sha` |
| Writer unit, committed locally, push batched by the controller | `landed locally` | the controller confirms the local sha; becomes `verified` after the batch push |
| Read-only unit (no repo, no commit) | `done` | its report is received |
| Unit that found nothing to change | `done`, with "no change needed" and the reason in a note | its report is received |
| Unit whose work was absorbed by another | `done`, naming the absorbing unit in a note | the merge decision is made |
| Row whose claim could not be confirmed | `unverified`, with what failed | Reconcile, or a resume (below) |
| Unit that failed | `failed`, with the reason in the cell | the failure is known |

**The `status` cell of a closed row holds the bare word** (`done`, `verified`, …); the reason goes
in a note column or after the table. The guard warns on a cell such as `done (no change)`. **Open
means `dispatched`, `committed` or `checking`, nothing else**: `running` is not a status, and a row
written with it is not counted (observation 0437). **Every row has exactly the header's cell
count**: one extra empty cell shifts `status` into the next column, and a day of such rows once read
as 13 open units and refused every launch (observation 0437).

**A state names where it can be read**: a pull request, a branch, a staged path, in the note column or
beside the claim in a report. A run record says that a change to a repo is "done" only beside a merge (or
squash) commit that is an ancestor of main; before that it names the place, not the outcome (observation
1000). A row that closes with no commit (the table above) keeps its `done`.

**The line that closes a run names every branch the run leaves** (observation 1016): its head, read
with `git rev-parse` in the same command that writes the line, and whether it equals
`origin/<branch>` after a fetch. A commit on the branch that no row names is reported as unclaimed.
A commit made after the close line, other than the one that records it, means the line is written
again.

**A run that builds from notes reads them again before it closes them** (observation 1022): another
session can edit a note while the work goes on. Compare each note's file time with the commit that
answers it and read every note that is newer. A unit that builds from a note copies the note's text
into its report, so a later change shows. A session that adds to a note under work writes a dated
paragraph and leaves the old text.

**A list of known limits is tested last** (observation 1024). Each row keeps the one real input that
proves it (the refused line, the file, the size) or says `read, not run`. Before the list is handed
over, one pass runs every row's own input against the final head and rewrites or drops the row by the
result. Invented inputs that pass do not clear a row.

**The dispatcher closes the row on the unit's hand-back message, not at Reconcile** and never on an
interim notification ("waiting on its background work") or a progress file: a second writer sent
into that worktree meets the first one still working (observation 0847). Reconcile still verifies
every writer row independently.

**The wave cap counts only rows in `dispatched`, `committed` or `checking`.** That is the rule that
makes "what must I close before the next wave" answerable off the ledger instead of by memory. A
unit that queued its check and exited stays `checking` until its verdict file exists; writing `done`
at queue time frees a slot while the check still waits. **Writer rows** (a row that writes a repo)
count again on their own against 6, in every mode. **In turbo every row carries a numeric
`estimated_tokens`** (a base sha is not one), and an optional `lane` cell (`heavy` or `light`) says
whether the launch meets the rig gate; without it a writer row is heavy and a read-only row light. A
top-tier row carries `owner-called` in its notes, or `designated: <prompt id>` when the user's start
message opened a slot for it (tier-routing.md, Designated slots). A Workflow whose script names a
fable model or agent as a string needs the same word. The guard does not see a model the script
computes or inherits, an agent type whose definition names the model, a saved workflow launched by
name, or a script it cannot read: check those by hand. The writer count bounds writer launches only:
under a wave cap above 6 a read-only launch runs beside six writers, even while a refused writer's row
still reads `dispatched`. Two notes tokens reach the rig gate (review RV-SKILLS-WF F6, F7), read only from the
row a launch binds (How a brief names its unit, below): `kind: join` or `kind: land` marks a launch
that brings unlanded WIP down, so the WIP bound passes it at the limit (a row without one is a
build), and `fixer-of: <land>` marks the fixer of a red land or red main, which the red-verdict
bound passes (a land walk in flight still holds it).

## Worked example row

```
| unit_id | task                            | class      | model     | effort | surface                                | repo     | worktree/branch     | files_allowed | call_cap | expected_artifacts       | estimated_tokens | actual            | harness_tokens | rework | dispatch_ts       | done_ts           | commit_sha | remote_sha | status   |
|---------|---------------------------------|------------|-----------|--------|----------------------------------------|----------|---------------------|---------------|----------|--------------------------|------------------|-------------------|----------------|--------|-------------------|-------------------|------------|------------|----------|
| U3      | rewrite README paths after move | mechanical | claude-haiku-5-5 | low  | subagent (background) · def: haiku-low | workshop | wt-u3 / dispatch-u3 | README.md     | 30       | README.md diff, 1 commit | 4000 (owner)     | 5200 / 11 / 3     | 5200           | 0      | 2026-08-18 14:02Z | 2026-08-18 14:06Z | a1b2c3d    | a1b2c3d    | verified |
| R1      | survey the hook docs            | judgment   | claude-opus-5-6  | medium | subagent (background)           | —        | —                   | —             | 60       | waves/R1.md              | 50000 (owner)    |                   |                |        | 2026-08-18 14:05Z |                   |            |            | dispatched |
```

R1 is a read-only research row (observation 0416): `—` in `repo`, `worktree/branch` and
`files_allowed`, and a report path of its own, so two research rows never read as two writers.

The example omits `reversal`, `commit_ts` and `push_ts` for width; this unit's surface is a git
commit, so `reversal` would read `—`. The `model` cell holds a full model id or name with its
version (observation 0361): the guard refuses a bare family word such as `opus` or `haiku`.

## Writing the ledger

The controller (or the next resumed session) is the only writer: it writes the `dispatched` row
before launch, then the shas each unit reports at commit and at push. No unit is launched without a
row. In a private repo each of those writes is followed by a commit of the ledger file itself — staged by
path, `git add -- <ledger> RESUME.md OWNER-STEPS.md` — per "Where it lives" above; a row updated
in the working tree but never committed is exactly as recoverable as a row never written. In a
public repo the same commit goes to the private companion repo where one exists; otherwise the
record is disk-only and the header says so. Run-record commits carry `[skip ci]` where the
workflow's `paths-ignore` does not already cover them (`references/meters.md`).

**The row write is the launch's precondition, never its batch-mate** (observation 0425). Write
and verify the unit's `dispatched` row in one call — a read or grep of the new row — and launch
the unit in a later call. In one batch, a write that fails (a parse error, a denied command) does
not stop the launch, and the guard, which checks that *an* open row exists, passes it on an older
row.

**A new row goes inside the unit-row table, never at the file's end** (observation 0766). A
Markdown table ends at its first non-`|` line: a row below the notes block is not checked, and a
launch that names it is refused. `scripts/ledger_row.py add` puts it after the table's last row,
`close` rewrites a row's cells and `log` adds a line under `## Log`, all with times from the clock
(observation 0955; `--help` has the options). Without the script, a shell command that stamps the time
itself inserts the row after the last one; read it back with the line above it.

**How a brief names its unit** (review RV-SKILLS2-WF F1). The guard binds a launch to its row only
when the brief names the unit. `Ledger row <id>` (parentheses or not), `You are unit <id>` and `You are
dispatched unit <id>` bind first, row or no row; two that name two ids are refused. Without one of
them `Unit <id> of run <run>` (or `of the run`) binds. The id after the phrase is
any unit token (letters, digits, `.`, `_`, `-`: `LAND31`, `JOIN-31`, `HUT-F`, `RV-SKILLS-WF`), and
the guard looks it up as a literal `unit_id` in the ledger, case aside, never as a prefix: `LAND31`
does not bind a `LAND31-F` row. A short id that is the hyphenated tail of exactly one row binds that
row (`U2.1` binds `FIX1-U2.1`, observation 0536); a tail two rows share binds neither, and the
refusal names both. An id with no row of its own is refused when it is id-shaped (a digit after at
most three letters, or no lowercase letter); a lowercase word after the phrase that is no row's id
names no unit. A column headed `id` reads as `unit_id` (observation 0463). An id names one row: a
launch whose id has two rows is refused, and the guard warns with their line numbers, so a re-run
takes a suffix (`-R2`, observation 0529). Only a bound launch has its row's cells read: `kind:`,
`fixer-of:`, `lane`, `owner-called`, `designated:` and the read-only test reach the rig gate and the
writer cap through that row, and a launch that binds no row is gated as a heavy writer build. So a
brief names its own unit, and only its own, with `Ledger row <id>` in its prompt. `Unit <id>` at the
start of a line binds too when punctuation (colon, comma, semicolon, slash, dash, bracket, full
stop) or the line end follows the id. There a heading mark (`#` to `######`) or a bold mark (`**` or
`__`) around `Unit <id>` is read too; any phrase above wins over a line start. Two more lines
count only alone on their line: `resume: <id>` (window-fit's resume) and `owner-override`. A launch
that binds no row is refused with that miss named before any rig-gate reason. The model cell names a
model with its version, as the tier table does (`Opus 5.6`, not `opus`). A launch whose own model
text the guard does not know (`best`, a typo) is refused in an Agent call and in a Workflow script
(observation 0961). Every `model:` literal in a script counts as a launch model, data objects too. A
model from `args`, a variable, a function, a joined string or a template's `${...}` is not seen. A
script past the reader's step budget is refused. A refused tier check names each failing cell; a v2
refusal lists every malformed cell and missing column, with the header to copy (observations 0642,
0675). An open `status` cell is the bare word too (`dispatched`);
a qualifier such as `unfitted, owner go` goes in the `window` or notes cell (observation 0702).

**Never edit tracked run records while that repo's local CI runs** (observation 0364). A local
CI script that ends by resetting the tree (`git checkout -- .`) silently discards every tracked
edit made during the run. Commit the records first, buffer ledger writes until it ends, or keep the
run directory in a repo whose CI is not running.

## Resuming a run

Before reading the ledger as ground truth, confirm it is still there in the shape it was left.
When the ledger path is missing, or the tree reads unexpectedly clean where the plan says a run
was mid-flight, run `git stash list` and `git reflog -5` on the run's own repo before concluding
the run has no state — a handover, a teleport, or a worktree switch can stash the whole run
directory silently (observation #0032). One `git stash pop` on the right stash restores it.

**On resume, re-check every closed writer row** (observation 0183): a row reading `done`,
`pushed` or `verified` whose sha is not on origin (or, for `landed locally`, not in the local
branch) is rewritten to `unverified` before anything new launches. A row is only as true as the
last check of it.

**A controller or starter prompt is handed over as a file pointer** (observation 0731). When a
run resumes or continues in a new terminal session, write the prompt to the run directory and
hand over one command that passes a pointer as the first message:
`claude "Read <absolute prompt path> and follow it exactly."`. Tell the owner to press Enter once
the session opens if it does not submit on its own (on one Windows build the positional prompt
waited for a keypress). A clipboard round trip put the launch command, not the prompt, into the
new session; clipboard handover is only for a paste into a web surface.

**Check every cited base by ancestry, never by existence** (observation 0338). On resume and at
every join check, each base a brief cites passes `git merge-base --is-ancestor <id> origin/main`.
`git cat-file -e` is the wrong test: after a history rewrite the old objects stay in the local
clone (reflog, packs), so a stale base still "exists". After a recorded rewrite, re-point every
run brief from the commit map, parked briefs included, or mark each parked brief stale in one line.

**In the session that started a workflow wave, resume the run first** (`/workflows`, then `p`, or ask
for a relaunch with the same script): agents that finished return their saved results, so nothing is
paid for twice (`https://code.claude.com/docs/en/workflows`).

**From a new session a workflow wave is relaunched from the archive, inline** (observation #0081). A
harness that accepts a script path only for a script it persisted in the current session refuses the
run directory's copy. So a handoff line reading *"re-dispatch via `Workflow({scriptPath: <run
dir>/…})`"* is exact only for the session that wrote it. Paste `script_archive` inline, then write
the new `script_launch_handle` onto the row. The quieter danger: a session that edits the run-dir
copy and relaunches by a still-valid harness path runs the stale script.

Optional mods write beside the ledger (an `actuals.jsonl` sidecar, never the ledger itself) and
never stand in for the forcing hooks: `references/mods.md`, only when their data is present.


