# Desktop lanes — a fan-out of Claude desktop sessions

Read when a run spreads its units over desktop app sessions started with `start_session` (lanes),
not over subagents. Field-tested on a two-week run with about 60 lanes (2026-12-09; observations
0818, 0819). App rules below are what the app did on that date, not documented limits: re-test one
before a run leans on it.

## Contents

- Shape: flat by default
- App rules that shape the tree
- Reports: ledger lines, not messages
- Preflight before an unattended night
- Stamps, stops and takeovers
- Local or cloud
- Landing from a lane

## Shape: flat by default

Two levels: the controller (orchestrator) and project lanes. The user chose this over a three-level
tree (controller, project lane, one build lane per unit) after that tree cost more than it gave.

- **At most 4 live project lanes.** A lane is live while it builds or stamps; the others wait for a
  slot.
- **A project lane builds its own units, one after another.** Parallel pieces inside a unit go to
  subagents in that lane, never to new sessions. One writer per repo across all lanes.
- **No pre-started hold lanes.** A lane is started when its unit can start, with a full brief.
- **The controller is the only writer** of the ledger and the tracker.
- **One owner lane per unit**, named in the plan before any lane starts. Every unit has a ledger row
  and a wave or brief file before a lane gets it; a lane that has to rebuild its brief from a map
  guesses.
- **Fixed titles** (`Project · <name>`); a lane skips any hook step that renames its chat.

## App rules that shape the tree

- `start_session` works only in a session's first turn or in a turn the user typed. A turn started
  by another session's message or by a wake note is refused. Even a first turn can be refused when
  the session was started by another session and the user is on Remote Control. Plan for it: the
  project lane builds the unit itself, or the user types one line in that lane.
- Never pass `cwd` from a lane: every form was refused, the lane's own folder included. Lanes start
  in the launch folder and work their worktree by absolute path and `git -C <worktree>`. Keep
  worktrees under one trusted parent folder (each new folder asks for trust once).
- Grandchild sessions work, with `SendMessage` both ways, but each level adds a hand-off to lose.
- A turn a peer started can still switch a lane's model and effort (`set_session_model`,
  `set_session_effort`) without a prompt.
- `archive_session` refuses a session with a live background task; `stop_session` ends only the
  turn. Carry the work to another lane, or let the task end, before archiving.
- A message to a session in another permission mode can be held for the user's approval.
- A cheap-tier lane skipped reading the shared rules file: make the read a checked step (quote
  rule 1 in the reply).

## Reports: ledger lines, not messages

Lanes append one line per event to the run's `reports.log`:
`<UTC time> <LANDED|BLOCKED|LESSON|OWNER> <UNIT> <one line>`, for example
`LANDED <UNIT> <PR url> <sha> main:<green|red|skipped(paths-ignore)>`. They message the controller
only for a BLOCKED that stops all work in the lane, or an OWNER question that blocks it. Messages
start turns and cost both sides; a log line costs one append. How a message says when something ends:
`meters.md`, Wave conduct. The controller reads the log at each tick and files lessons and
observations itself.

## Preflight before an unattended night

Check each item before leaving lanes alone; each one stalled a lane on the field run.

- **Permission mode.** Every lane runs in bypass mode (read it with `get_session`). A lane started on
  a cheap tier may not inherit it, and on Remote Control some refusals reach no one.
- **Denies beat bypass.** A global `Bash(npx:*)` deny refused a browser probe in bypass. Browser
  checks run Python Playwright through the headless runner, never `npx`. Plan `curl`, live-site reads
  and deploys as one user-run command when the lane cannot run them.
- **Account tokens.** `gh auth switch` is global across all sessions: one lane's switch broke
  another lane's landing. Use a per-command token (`gh auth token -u <account>` inside the one
  command). A wait loop around it was refused; read results one-shot at the next turn.
- **Long suites.** Pass a step deadline no shorter than the workflow's job timeout (the default
  2700 s killed a suite that needed 5400 s). Set the headless runner's variable to its full path,
  not `1`.
- **Rig load.** One full check at a time on the machine; load made unrelated tests flaky. Start every
  full check through `scripts/suite_slot.py --full --label <lane> -- <command>`: it queues for its
  turn. `--land` goes ahead of waiting checks. `suite_slot.py who` shows the queue; `clear <n>` drops
  a ticket that hangs. The label never names a person. Never poll the process list by hand.
- **Scheduled tasks.** The task tools cannot set a task's folder, mode or model, and saving its
  settings in the app turns it on. Every new task carries a user UI step and a read-back.
- **A denial is final.** When an action is denied, do not try another form, tool or lane for it.
  Report the exact text. One lane passed a denied `git commit -m` by switching to `-F -`; that is
  the failure this rule names.

## Stamps, stops and takeovers

- A stamp is a child of its lane's shell: stopping the lane kills the stamp and leaves an exit code
  with no failing check. Never stop a lane mid-stamp. Read the stamp lock first; while its pid lives,
  the stamp runs.
- A takeover row says `stamp running`, `cut` or `red` from evidence (the lock, the log's last line,
  the named failing check), never from an exit code alone. A cut run is re-run, not diagnosed.
- A red on one unrelated test is re-run once before diagnosis. A known open race is recorded as a
  flake per seed with its log, and does not gate unrelated units.
- A replaced lane's unit is carried by the next lane: a takeover file names the worktree, the
  commits and the stamp state.

## Local or cloud

| Work | Surface | Why (field run, 2026-12-09) |
|---|---|---|
| Build, test, stamp, land | local lane | needs the rig's tools, the stamp and the push gate |
| Read-only research | cloud session | ran unattended: 26 calls, 0 interrupts beyond the start click, 0 blockers |

The cloud research half opened no source page: it answered from search summaries. A cloud
research brief names the sources to open and asks for each claim's page, and the controller checks
that before accepting it. A cloud session needs the user's click to start: count it as an interrupt.
Record per lane: brief-to-land minutes, units landed, rework, tokens per landed unit, user
interrupts and guard hits, so the next comparison has numbers.

## Landing from a lane

Each landing step is its own call: push intent, push, read checks, merge (guards refuse them
chained). Read `origin/main` before routing a fix (a clone behind origin once made a fixed bug look
open). A merge whose workflow paths-ignores every changed file reports `main:skipped(paths-ignore)`
with the local stamp as the verdict. A hook edited in place on the machine drifts from its repo:
land hook edits in the repo first, then install.
