# Changelog — revenantworks-foundation-handoffwright

## [1.1.10] — 2026-12-24

- Evals: the runs of the native suite stand in `evals/RESULTS.md`, one line a run, with the version, the CLI and the full model id. No text of the skill changes.

## [1.1.9] — 2026-12-24

- the starter-prompt case's judge takes every true reason why nothing was committed

## [1.1.8] — 2026-12-24

- The starter prompt ends the reply, with notes and questions above it. Without git each State now claim is marked unverified. The starter-prompt judge takes the save path when the session has no file tool.

## [1.1.7] — 2026-12-24

- SOURCES.md re-read: one rival repo is gone, another now commits at its close step, so the commit margin is narrower; session-handoff joins the register

## [1.1.6] — 2026-12-23

- description: landing on main is landwright's; one suite row for it

## [1.1.5] — 2026-12-23

- the mods page names both things the mods refuse: a placeholder over a real secret, and a write of their own switch file

## [1.1.4] — 2026-12-23

- two eval notes: the count reads 17, and row 17 cites step 3 only

## [1.1.3] — 2026-12-23

- Write and Resume run `git fetch origin` before they read origin, and say so when the fetch fails;
  the compatibility field names that one network use.
- The starter prompt says whether the handoff commit is local only or on origin, and may name the
  one skill the first task needs.
- Resume takes the handoff sha from the starter prompt (ancestry reads "not checked" without one),
  says when the old session may still be live (observation 0863), and treats an old green test
  result as not re-checked once the repo has moved.
- Cases 2, 8, 9, 11 and 16 follow; none run.

## [1.1.2] — 2026-12-23

- SKILL.md: a handoff in a repo that is or may be public carries no person's name, email, home path
  or client name, and quotes only the words the next session needs. Rules that Write step 3 already
  holds are no longer repeated in the Never list.
- `SOURCES.md`: the parity register's date and two rows corrected (Matt Pocock's `handoff` added).
- `evals/test-cases.md` counts Case 17; `references/mods.md` names shroud's one refusal.

## [1.1.1] — 2026-12-04

- SKILL.md names `references/pack.md` and when it opens; the load-budget sentence is shorter to pay
  for it. No behaviour change.
- `handoff-template.md` Starter prompt: a prompt that sits in a file, for a terminal session, is handed over as one command, `claude "Read <absolute prompt path> and follow it exactly."`, with "press Enter if the session opens without submitting it"; clipboard handover only for web pastes (observation 0731). Reference only; body unchanged.

## [1.1.0] — 2026-11-24

- Description neighbour list cut to the nearest siblings for the listing budget (SK1a trim list, run 2026-11-23-weekly-loop); no behaviour change.
- Body back under its 3200-token budget (3263 to 3187 by `build.py --footprint`): the starter
  prompt's locator detail (sha, branch and worktree read from git in the commit call, #0684)
  moved from Write step 4 to `handoff-template.md` → Starter prompt, which step 4 already reads.
  No behaviour change.
- Review RV-SK2c: the no-filesystem cue (task-observer's handoff-doc mode) is kept; trigger row #14 routes on it.

- Never pushes (owner pick 2026-11-24): the Write step commits locally and names the push as the
  landing step's job, at a compaction or usage-limit warning too; compatibility, the report line,
  the rules list and `handoff-template.md` say so. Test Case 6 now asserts commit only, no push.
  The landing step is named: `revenantworks-foundation-landwright` when installed (compatibility,
  Write step 3 and the rules list), else the repo's own landing step (run 2026-11-23-weekly-loop
  SK3).

- 2026-11-20 observer review (observation 0620): `handoff-template.md` Next: a step is listed as
  owed only after its log or output was read.

- Write step 4: the starter prompt's sha, branch and worktree path are read from git in the
  repo the file lives in, in the same call as the commit, never copied from the brief's subject
  (#0684).

## [1.0.0] — 2026-10-01

2026-10-16 (full observation review, U21): the Excuses table gains the branch-from-local-main row: a hand-over command that creates a branch for a push fetches, checks shared history and branches from `origin/main` (observation 0442, carrier for 0441).

2026-10-08 (K8 fix round): compatibility declares the optional background-agent tool `now` uses; the bare reply names `now`; "no launch before the commit lands"; the trigger-eval prose count reads 10 / 9; SOURCES cite private runs neutrally (audit K7-2-13, -18, -19, -20, -21).

2026-10-08: description cut to about 600 characters, main use case first; trigger phrases and seams kept (routing proof: K9 evals).

First public release. Owns every handoff and ends each with a paste-ready starter prompt for the
next chat.

### What it does

- Two shapes: a resume (this session's state, verified against git) and a forward task brief (what a
  later session or agent should do next: dependencies landed or not, each step with a "done when"
  check and an undo for risky ones, portable commands, and a `Model:` line from promptwright).
  A starter prompt for a local session names the machine's existing clone, checked with
  `rev-parse --show-toplevel`, never a fresh clone (observation 0358; 2026-10-08, test phase).
- Write and commit are one step: it stages the handoff and the paths it names, never `git add -A`,
  and pushes to origin only where a remote exists and the repo's policy allows; otherwise it reports
  the push deferred or commit-only.
- Every claim traces to git: landed shas are listed only once `git log origin/main` shows them.
- Resume checks the tree first: `git stash list`, `git reflog -5` and an ancestry check, then a
  four-line staleness report, and waits for a go before any write.
- An excuses and red-flags table in the handoff template, read before the commit.

### Entry points

- Bare invocation (states the job and both shapes), Write (default), Now (the committed handoff
  goes straight to a fresh background agent; this session then stops writing that repo), Resume.

### Safety rules

- Never duplicates a dispatchwright ledger; inside an active fan-out, unit state is read from it.
- Never forces with `-f`; a gitignored location stays local and the report quotes the ignore rule.
- Without git the handoff still writes, unverified claims are marked, and the commit is reported
  skipped. Ships no code.

### Integrations

- A forward brief's tier line comes from promptwright (absent: "unassigned — tier with
  promptwright"). An automatic handoff trigger is rigwright's placement question; task-observer's
  handoff-doc mode covers a chat with no filesystem.
