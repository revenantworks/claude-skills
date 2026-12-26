# Changelog — revenantworks-foundation-agentwright

## [1.0.20] — 2026-12-24

- design checklist: a new stop condition is run once on today's real input before it goes live, with the count of what it stops and why (1025)

## [1.0.19] — 2026-12-24

- design checklist: the leftover-branch test fetches first, counts only exit code 0 (a missing ref printed nothing and read as landed), never trusts patch ids on a detached HEAD and never allows a branch delete (1014)

## [1.0.18] — 2026-12-24

- a leftover branch counts as landed by ancestry, or by patch only when it holds no merge commit (git cherry skips those)

## [1.0.17] — 2026-12-24

- Evals: the runs of the native suite stand in `evals/RESULTS.md`, one line a run, with the version, the CLI and the full model id. No text of the skill changes.

## [1.0.16] — 2026-12-24

- the design checklist sends a new or changed runbook to the walk

## [1.0.15] — 2026-12-24

- an approval gate names its carrier; a new or changed procedure is walked, command by command, before it runs unattended

## [1.0.14] — 2026-12-24

- an audit compares each source's repo id with the last one seen and counts stale routine branches

## [1.0.13] — 2026-12-24

- Platform notes: network secrets come with Pro, Max, Ultra, Team and Enterprise.

## [1.0.12] — 2026-12-24

- SOURCES.md re-read: the governance toolkit rates its own OWASP coverage 7 full and 3 partial, and the loop and goal sources carry their real mechanics and licences

## [1.0.11] — 2026-12-23

- description: a leaked key is keywarden's; the suite routes a pasted key there

## [1.0.10] — 2026-12-23

- the kill-switch row uses the setting's new name, the scheduled tasks toggle; the mods page names both things the mods refuse: a placeholder over a real secret, and a write of their own switch file

## [1.0.9] — 2026-12-23

- SOURCES.md: the loop-ops and /schedule rows re-read; the restraint margin narrows to the surface-is-wrong verdict at emit. references/mods.md: shroud refuses one thing, a placeholder written over a real secret.

## [1.0.8] — 2026-12-23

- Refresh of references/platform-notes.md (2026-12-23). The Bash sandbox is not a security boundary: it counts as a hard limit only with unsandboxed retries off, and hostile input needs a container or VM (also in the checklist, area 2). Cloud routines, now called cloud scheduled tasks, start in auto mode, default to Limited network access, keep keys in network secrets and are held to a branch only by GitHub rules. An in-session recurring task ends after 30 days (7 before v2.1.330). SKILL.md: inventory mode reads the live task list before the folder, and hooks and skills go to gatewarden. Seen, not applied: none.

## [1.0.7] — 2026-12-23

- references/audit-questions.md and references/live-edits.md are new files split from the checklist: an audit reads the first, a change to a live task's stored prompt or config reads the second, and a design reads neither. The checklist drops its date and observation notes; those no earlier entry named are 0084, 0121, 0122, 0185, 0186, 0213, 0315, 0363, 0469, 0487, 0489, 0541, 0580, 0585, 0586, 0595, 0598, 0625 and 0628. SOURCES.md and Case 34 point at the right audit question numbers.

## [1.0.6] — 2026-12-23

- references/design-checklist.md: the rules for named and dated inputs, guards before the session, and a routine that reads its own CI moved from the audit-only section, which a design skips, into areas 2 and 6. New short rules: UTC times, a step hosted in another repo, a moved job folder, a commit-trailer read-back, result classes by damage, a first stage that only reports (also in Emit step 4), and the /goal done check. Observations 0835, 0860, 0865, 0907, 0935.

## [1.0.5] — 2026-12-14

- references/design-checklist.md area 6: a published board has one source file; its sync reads the live page and refuses to overwrite a page newer than its own last publish that differs from the source, printing the rows; a session without repo access writes a proposal line, never a page edit. Observation 0822.

## [1.0.4] — 2026-12-08

- references/design-checklist.md: a routine that sends commits upstream reads the CI run it started (or runs the suite first) and writes a red result to the morning surface; a routine that changes an output format runs the consumer's parser on its fresh output. Observation 0813.

## [1.0.3] — 2026-12-08

- references/design-checklist.md: new "Field rules" paragraph from the 2026-12-06 weekly review. Inputs are named and dated (a routine names its input, fails when it is missing, prints the file it read; every read of recorded data has an age limit; a second source's failure never discards the first one's finds), and emit and audit guards (guards set before the session starts, readers wake on a completion marker, log the work done, count sessions per week). Observations 0791, 0794.

## [1.0.2] — 2026-11-24

- Description neighbour list cut to the nearest siblings for the listing budget (SK1a trim list, run 2026-11-23-weekly-loop); no behaviour change.

- 2026-11-20 observer review (observation 0466): `design-checklist.md`: a scheduled-task
  definition ships with an import line proven in the owner's shell (the UTF-8/UTF-16 swap).

- design-checklist: a new schedule is the last resort, an existing routine's step first (#0653);
  an unattended task gets its own worktree or a precondition that tells leftover state from live
  work (#0722); a Code routine update replaces `job_config` whole, so send the full object and
  compare the prompt after (#0710).

## [1.0.1] — 2026-11-13

- design-checklist reference gains new checks

## [1.0.0] — 2026-10-01

2026-10-16 (full observation review, U21): `design-checklist.md` area 9, audit the grants of an untrusted-input job from its raw config (0374) and read back connector grants after a form save (0386); area 6, dated keys name their time zone (0386) and every external write names the runtime's own tool (0431); area 8, coverage on long walks, null for an uncounted count, one retry rule, fallbacks checked against the schema (0440), and input verified before an unattended prompt edit (0391).

2026-10-16 (weekly observation review): `design-checklist.md` gains run-to-run state stores and state-versus-policy in prompts (area 5), a specified follow-up surface for replies in a fired session (area 6), proof of a config write by field read-back and the outcome-branch check (area 8), a narrow push checked against the ref distance (area 4), and schedule retirement that removes every re-create instruction (area 3) (observations 0404, 0405, 0406, 0412, 0413).

2026-10-08 (K8 fix round): the description says it never schedules or runs what it designs (trigger row #18's exclusion); Emit states why it stays model-invocable (audit K7-1-19, -21).

2026-10-08: description cut to about 600 characters, main use case first; trigger phrases and seams kept (routing proof: K9 evals).

First public release. Designs and audits the system around an autonomous or scheduled agent,
everything but the prompt text, and renders it into the surface that runs it.

### What it does

- A ten-area control checklist: cadence, soft and hard guardrail tiers, kill-switch layers,
  protected resources, handoff schemas, output contracts, the zero-signal rule, failure and retry,
  injection hygiene, and trust tiers.
- Design: a new agent from intent, sized to its blast radius, as a complete ops spec behind one gate.
- Emit: renders a spec into the target's native form (a Cowork task, a Claude Code routine, a desktop
  scheduled task, a CI job), states the enforcement gap for every control that surface cannot hold,
  and carries the three invariants no scheduler's form asks for: the zero-signal line, the first
  actionable fire and missed-run behaviour. A request with no spec runs design first.
- Audit: a 1–10 score per area and a P0/P1/P2 finding catalog for an existing agent, prompt or spec;
  naming one area gives a spot-check of that area alone.
- Trust tiers: the untrusted-content rule for agents that read email, web pages or documents.
- Every routine spec lists the repo paths its prompt reads (`reads:`); an audit flags a branch
  that deletes or renames one, and the consumer moves before the merge.
- Loop pacing (fixed cron, dynamic wake or in-session `/loop`, with interval floor, ceiling and
  pass cap) and a drafted objective for long goal-driven runs (outcome, done check, non-goals,
  budget, stop-and-ask, progress file), both in checklist area 1; a scheduled platform sweep runs
  scoutwright `since` then `fit`, proposing trials for the owner's yes.
- Refresh: re-verifies the dated platform notes (enforcement layers, schedulers, kill-switch and
  injection state, the emit targets), with per-row stamps so only rows actually reached are
  restamped.

### Entry points

- `design` (default), `emit`, `audit`, `refresh`. "apply all" or "just spec it" skips the gate.

### Safety rules

- Never schedules, enables, runs or commits what it emits; hands it back paste-ready.
- Never emits something that only looks safe: every unenforceable control is named.
- Writes only on emit and refresh. Ships no code; behaves the same on claude.ai, Claude Code and the
  API.

### Integrations

- Prompt text is promptwright's; standing config a person reads in session, rigwright's; skill
  packages, skillwright's; what a built agent may do at runtime, gatewarden's scan.
- Optional mods: `shroud` (received and untrusted markers) and `vigil` (task pane); they never
  block.
