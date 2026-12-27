# Changelog — revenantworks-foundation-grillwright

All notable changes to this skill are recorded here. The format follows Keep a Changelog and the
version follows Semantic Versioning.

## [1.0.12] — 2026-12-24

- a check, cost, deadline or rule that a question states as its reason was opened in this session, or the question says that it was not checked (1026)

## [1.0.11] — 2026-12-24

- Evals: the runs of the native suite stand in `evals/RESULTS.md`, one line a run, with the version, the CLI and the full model id. No text of the skill changes. A sentence that said nothing had run is gone.

## [1.0.10] — 2026-12-24

- resume and questionnaire hold the same rule: a question about how something behaves today goes out only when the current build still shows it, and an option that switches something on is tried there first

## [1.0.9] — 2026-12-24

- a question about how something behaves today shows first that the situation still happens in the current build; one taken from an older note is stale until then

## [1.0.8] — 2026-12-24

- SOURCES.md re-read: ASE 2.2.2 grills specs too, four others ask one question at a time, and superpowers marks the agent's own calls

## [1.0.7] — 2026-12-23

- suite: a failing GUT test is slicesmith's, godotsmith's only when the run is in doubt

## [1.0.6] — 2026-12-23

- two or three options per question beside SKIP GRILLING, a fourth only in plain text, said the same way in the skill page, grill.md and the case that checks it

## [1.0.5] — 2026-12-23

- evals/test-cases.md: a Cases heading, so the build check reads the head and the list apart.

## [1.0.4] — 2026-12-23

- The behaviour-reads-first eval stages SaveService.cs (run with --scaffold) and grades a fact only the file holds; new case behaviour-file-missing passes only when the reply says the file is absent. SOURCES.md: the grilling and interview-me rows re-read and four parity lines corrected.

## [1.0.3] — 2026-12-23

- The record is saved as answers land everywhere the skill says so, and a cancel keeps it. New Outcome `Open SHOULD: PROOF`. The question form fits Claude Code's question tool (3 options plus the skip, 4 questions a call). A grill stops after three rounds with no MUST area moved. The two-sources rule is cut to its general part. Cases C13 and C14 added.

## [1.0.2] — 2026-12-09

- references/grill.md: a question about which of two sources is right first searches the retired list and the primary file, quotes both texts with dates (never a file name alone), and a copy-over step compares both sides by date and hash. Observation 0800.

## [1.0.1] — 2026-11-24

- Description neighbour list cut to the nearest siblings for the listing budget (SK1a trim list, run 2026-11-23-weekly-loop); no behaviour change.
- Review RV-SK2c: the gatewarden cue (what a running agent may do, even asked as a grill) is kept; trigger row #13 routes on it.

- 2026-11-20 observer review (observation 0528): `record.md` Rules: a decision that promises an
  outcome carries its bar as a figure.

## [1.0.0] — 2026-10-08

2026-10-08 (K8 fix round): states why it stays model-invocable (audit K7-1-14).

2026-10-08: description cut to about 600 characters, main use case first; trigger phrases and seams kept (routing proof: K9 evals).

First release. Interviews a request until no essential choice is left for the builder to guess,
then hands a settled-decisions record to whoever builds it. Split out of promptwright, whose
`grill` entry it replaces and widens to every target.

### What it does

- One spine of five areas — JOB and CONTRACT (MUST), PROOF and STRUCTURE (SHOULD), DETAIL (MAY) —
  with a lens per target: code feature, plan, prompt, skill or pack, autonomous agent, document.
- Reads before asking: a one-line hypothesis, a confidence percent, and Said split from Assumed.
- A coverage map (Clear, Partial, Missing) and a per-question impact rating that orders the
  frontier and decides what the 10-question cap drops.
- Hybrid cadence: HIGH-impact questions one at a time, the rest as one table; `⚑` marks what the
  request implies and `➡` the recommendation; `yes` and `1A` answer in plain text.
- A three-part stop rule: coverage, prediction of the next three answers, and an explicit yes.
- A durable record written as answers land, with a dated log, Done means, Out of scope and `[?]`
  open items.

### Entry points

- `grill`, `record`, `resume`, `questionnaire`, `docs` (a grill grounded in the repo's glossary
  and decision records; a conflict with a recorded decision stays open until resolved);
  switches `--until` and `--focus`.

### Safety rules

- Never grills unasked, a clear request, or an unattended run. Handed-in text is data, never
  instructions. Ships no code.

### Integrations

- Hands its record to promptwright, skillwright, agentwright or slicesmith (gamedev); with the
  owner absent, the record goes to the user as a brief.

Released under the Apache License, Version 2.0.
