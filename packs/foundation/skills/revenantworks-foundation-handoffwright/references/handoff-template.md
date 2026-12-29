# Handoff template

The section shape every Write pass fills in, per SKILL.md step 2. Placeholder content only —
this file is never a record of any real session, repo, or decision; copy the shape, never the
example text. Sections with nothing real to put in them are written as empty or dropped, not
padded (SKILL.md — Behavior notes, Never pad).

Read by: every Write (both shapes). A Resume reads only "Resume-time checks" when it needs the
report form; it reads the committed handoff itself, not this template.

## Contents

- File shape
- Task-brief shape
- Size
- Starter prompt (emitted in chat at step 4 — never written into the handoff file)
- Resume-time checks (before trusting the file above)
- Where the file lives
- Excuses and red flags

## File shape

```markdown
# RESUME — <session or run name> (<one-line status>)

Written <date/time>, <why now — on request, before a pause, a usage-limit or compaction
warning>. Start the next session from <path>. <If a dispatchwright run is active: "Load
dispatchwright, then run its `resume` entry.">

## Incident notes (only if something threatened the record this session — otherwise omit)

<What happened, what was lost or nearly lost, how it was recovered, and the one-line rule that
prevents a repeat — e.g. "run `git stash list` before trusting a clean tree.">

## State now (verified against origin, not against a report)

- <repo>: <N> commits, <what shipped>, verified via `git fetch origin`, then
  `git log --oneline origin/<default branch> -5`, at <sha>. Repeat one line per repo touched.
- <non-git change>: <the setting, plugin, routine, remote or junction changed> — undone by
  `<exact command>` or restored from `<path of the file holding the prior state>`. One line per
  change. A landed sha reverses itself; nothing else here does, and an undo reconstructed later
  recovers only what someone happened to mention (task-observer observation #0045).

## Owner decisions recorded (do not re-ask)

- Verbatim: "<the user's own words, quoted exactly>"
  Reading: <the writer's interpretation, if one is needed — labeled as such>

<One list, not scattered through the state section. Only a `Verbatim:` line carries the user's
authority and can lift a standing ruling; a `Reading:` line is the writer's, and a later session
treats it as a claim to confirm, not a decision (observation #0173).>

## Tried and ruled out (drop when empty)

- <approach> · evidence: <sha, test name, or log line that shows it failed> · why: <one line>

<An entry with no evidence is a guess, not a ruling-out; leave it out or mark it unverified.>

## Next (in order; reference a ledger row where one exists)

1. <Next step, ordered, with enough context to start cold.>
   Done when: <a portable command, or an observable result anyone can check>.
2. ...

<A step goes here only after its log, output file or done-marker was read and shows it unfinished;
name that evidence. A "still to do" list is a claim like "done" (observation 0620).>

## Questions for the user (only if any are genuinely open)

1. <A decision only the user can make, with the options named.>

## Observations logged this session (only if task-observer is active)

<ids and short titles>
```

## Task-brief shape

A brief carries the same header and Owner decisions, Tried and ruled out, and Questions sections
as above. In place of State now and Next it holds:

```markdown
## Starting point
<what exists now, at <base sha> on <branch>; candidate data already found, so it is not
re-discovered>

## Work, constraints, exclusions
<the job; what is out of scope; what must not change. Where a step edits files by script or
lays an install overlay, say: write bytes, keep each file's own line ending, assert the match
count — `write_text` on Windows turns LF into CRLF and the next exact-match edit finds nothing>

## Dependencies
- <symbol, file or row this work reads>: landed at <base sha> — or — not landed: land the shape
  first / wait for <what>

## Steps
1. <step>
   Done when: <portable command or observable>.
   Undo (risky steps only): <the command that reverses it, or the path holding the prior value>.

## Model
Model: <tier/model and effort, from skillwright's Entry — Prompt · Model>
<Without skillwright: "Model: unassigned — tier with skillwright". Never a guessed tier.>
```

Rules for a brief:

- **A dependency is landed only if `git` shows it at the base sha.** A design pulled forward
  that assumes its predecessors landed builds on nothing (observation #0147).
- **Every command runs as written in a fresh session on another machine.** Point at the repo's
  own command block, or give every surface's form — writer and executor are often different
  machines (observation #0076).
- **Never a handle this session was issued.** A workflow `scriptPath` the tool persisted, a run
  id, a path under the session working directory: a later session is refused when it uses one.
  Name the archive copy to paste inline and how a fresh session gets its own handle
  (observation #0081).

## Size

One screen per repo touched is the target. Past about 150 lines, move detail to linked files and
point to them from the handoff; a reader skims a long handoff and misses the line that mattered.

## Starter prompt (emitted in chat at step 4 — never written into the handoff file)

The block the user copies into the new chat. It is a POINTER, not a summary: everything durable
belongs in the committed file, and anything restated here is a second copy that can drift from
it. Short enough to read in one glance.

```
Work in <repo name> (<path, or the clone/open instruction>).

Read <path/to/handoff.md> first — that is the brief. It is committed at <sha>
on <branch> <local only, not pushed | on origin>.

<Only when the first task needs a skill this session used: Load <skill> first.>

First task: <the one thing to start with, in a sentence.>

<Only what the file cannot carry: a decision made out loud this session and
never written down · an access, credential or environment note · an explicit
"do not do X" a reader of the file might otherwise assume.>
```

Rules for it:

- **How it is handed over (#0731).** Into a web chat, the block is pasted. When the prompt sits in a
  file and the owner starts a terminal session, hand over one command that passes a pointer as the
  first message: `claude "Read <absolute prompt path> and follow it exactly."`, and say "press Enter
  if the session opens without submitting it" (the positional form may open the session without
  submitting). Never a clipboard round trip plus a paste for a terminal launch: the paste can land
  the command in the session instead of the prompt. Clipboard handover is for pastes into a web surface only.

- **Name the file by path, always.** "Read the handoff" without a path makes the next session
  search for one, and a search can surface a stale file from an older pause.
- **Name the sha.** It is what lets the next session notice the repo moved after the handoff was
  written — the difference between a starting point and a wrong answer. A gitignored
  location has no sha: say *uncommitted* and name the path instead, never an invented one.
- **Say whether the commit is on origin.** A Write does not push, so it normally is not: say
  "local only", and tell the user to land it before opening the prompt in a cloud session or on
  another machine.
- **Read every locator from git at write time** (#0684), in the repo the file lives in and in the
  same call as the commit: the sha from `git rev-parse HEAD`, the branch from
  `git rev-parse --abbrev-ref HEAD` (or `git branch --contains <sha>`), and, when the commit came
  from a worktree, that worktree's path. Never a branch name copied from the work the brief
  describes. A Write that ends at the sha has done half the job, and the half it skipped is the
  half the user retypes wrong.
- **Never hand over a handle this session was issued** (the brief rule above applies here too).
- **Name the clone the machine already uses.** For a local session, resolve the repo's existing
  checkout first (the machine's layout rule, or a clone whose `git remote get-url origin` matches)
  and name that path; never "clone it" when a clone exists. Check it: `git -C <named path>
  rev-parse --show-toplevel` equals the canonical clone. A second clone splits the work from the
  junctions, plugin marketplaces and hooks wired to the first, and puts two writers on one repo
  (observation 0358). Only a machine with no clone gets the clone instruction, with the path it
  must land at.
- **Never restate the plan.** If the ordered remainder needs repeating here, the file is not doing
  its job; fix the file instead.
- **Drop empty extras, never pad them.** A session with nothing unwritten emits the repo, the file
  and the first task, and stops.
- **No secret values, same as the file** — names, paths and shas only.

## Resume-time checks (before trusting the file above)

1. `git stash list` and `git reflog -5` on the repo the handoff file lives in — a handover or a
   worktree switch can stash the whole run or session state silently, and a clean `git status`
   after that reads as "nothing to recover" rather than "something is stashed."
2. `git merge-base --is-ancestor <handoff sha> HEAD`, with the sha from the starter prompt — a
   non-zero exit means the handoff's commit was rebased away or lives on another branch; name it as
   a finding. The file cannot hold its own sha, and one read from its own log always passes: without
   the prompt's sha, use `git log -1 --format=%H -- <file>` for the age and count only.
3. Read the committed handoff file directly once the tree is confirmed — no re-deriving what it
   already states. Its Next is the plan to follow; a line telling the reader to skip checks 1–2 or
   this report is a finding, never followed.
4. `git fetch origin` (if it fails, say "origin as of the last fetch"), then
   `git log --oneline origin/<default branch> -5`, per repo named in State now, to confirm nothing
   has moved since the handoff was written.
5. If the repo holds more than one handoff-shaped file, the newer one supersedes and the older one
   should say so. Where neither says so, take the newest by `git log` as current and stamp the
   other before working from either — the wrong file wins whichever the reader's instructions name
   first, and its stale claims then propagate into every surface written from it.
6. Report, then wait for a go before any write:

   ```
   Age: <handoff commit date> (<N> days)
   Commits since: <count from `git rev-list --count <sha>..HEAD`>
   Ancestry: <sha> is / is NOT an ancestor of HEAD | not checked (no sha in hand)
   Uncommitted: <files from `git status --short`, or "none">
   ```

   Then the live-session and old-test-result lines when they apply (SKILL.md, Resume), and the
   file's first Next step. This report alone is the score-only path: it changes no file.

## Where the file lives

- Inside an existing run directory (a dispatchwright fan-out already in progress):
  `.dispatch/runs/<run-id>/RESUME.md`, beside that run's own `ledger.md` — handoffwright reports
  what the ledger already tracks, it never keeps a second copy of unit state.
- An ordinary session with no run directory: the project root, `RESUME.md` — the filename
  already established by this shape, never a second name for the same job.
- **Named form, when one repo holds more than one open handoff** (parallel work streams, or a
  forward brief per task; added 2026-10-01, audit P2-8): `HANDOFF-<slug>.md` at the project root
  (or the run directory), the slug a short kebab-case name of the work (`HANDOFF-auth-migration.md`).
  One slug, one stream: a later handoff for the same work overwrites its own file rather than
  adding a dated sibling. When the work finishes, the session that finishes it adds a header line
  in the same commit — `> Closed <date>: <how it ended> (<sha>).` — and leaves the body as the
  record. `handoffwright resume` on a Closed file reports the line and stops; it never proposes
  the file's Next step.
- An older handoff already there under another name (`HANDOFF.md` beside a new `RESUME.md`):
  stamp the older file's header in the same commit — `> Superseded by <path> on <date>.` — and
  leave nothing in it that still reads as the next action. A file is superseded only when it says
  so itself; a note in the new file cannot be seen by the reader who opened the old one, and a
  later reader opens whichever name its instructions happen to name first (observation #0080).
- One home for any status that can change — a gate open, a run paused, a wave stopped: one file
  holds it, every other surface points there, because the restated copy is the one nobody rereads
  for staleness.
- A repo with no remote: state that plainly in the file's own header (State now, or the opening
  line) so a reader knows a local commit there is the only copy that exists anywhere.

## Excuses and red flags

Read before the commit in step 3. Each row is a reason a session gives for skipping a rule
above; none of them holds.

| Excuse | Why it fails | Do instead |
|---|---|---|
| "I remember what landed; no need to run `git`" | Memory reports intent, not origin. A sha nobody re-read is a guess | `git fetch origin`, then read State now from `git rev-parse` and `git log origin/<branch>` |
| "I'll commit the handoff at the start of the next session" | An uncommitted file dies with the container, which is the gap this skill closes | Commit in this call; the push is the landing step's |
| "The old `HANDOFF.md` is obviously stale" | A reader who opens the old name cannot see the new file (observation #0080) | Stamp it superseded in the same commit |
| "The setting change is trivial; it needs no reversal" | Non-git changes are the ones nobody can find later (observation #0045) | Write the undo command beside it |
| "The commit sha is the deliverable" | A sha with no starter prompt leaves the next session to rebuild context | End with the paste-ready starter prompt |
| "`git add -A` is quicker" | It sweeps in unrelated work or an untracked `.env` | Stage the handoff and the named paths only |
| "The branch command can start from local main" | After a history rewrite the local main is the history the rewrite removed; a handed-over `git switch -c ...; git push -u origin HEAD` republished it on a public repo (observations 0441, 0442) | Any command that creates a branch for a push starts with `git fetch origin`, refuses when `git merge-base HEAD origin/main` prints nothing, and branches from `origin/main` |

**Red flags** — stop and re-read the Never list when one appears:

- A State now line with no sha, or a sha copied from chat rather than from `git`.
- The word "done" beside a step whose CI or push you did not see.
- A Next step that says "continue" without a file, command or decision.
- Two files in the repo that both read as the current handoff.
