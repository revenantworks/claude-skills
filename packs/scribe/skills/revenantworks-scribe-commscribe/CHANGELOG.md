# Changelog — revenantworks-scribe-commscribe

## [1.0.8] — 2026-12-24

- Evals: the runs of the native suite stand in `evals/RESULTS.md`, one line a run, with the version, the CLI and the full model id. No text of the skill changes.

## [1.0.7] — 2026-12-24

- eval check of the voice diff: the approval question is known by its three choices, not by the words before them

## [1.0.6] — 2026-12-24

- SOURCES.md: the parity register read again; two issue citations and one quote no longer matched their source

## [1.0.5] — 2026-12-23

- humanize.md: the emoji pattern finds the clock, hourglass, watch, info and play signs; the shortcode pattern no longer flags a time such as 1:02:33
- retell.md: no dash in the title; test T19 leaves out CHANGELOG.md
- references/mods.md removed: no mod serves this skill
- SOURCES.md: humanizer and myvoice re-read on 2026-12-23, three parity marks corrected, aihxp/humanizer added

## [1.0.4] — 2026-12-23

- Cadence mode starts from the accounts held, names what each item waits for, and re-dates or withdraws items when the release moves
- Store pages: the AI disclosure field is named, and every sentence about media, licence or AI use is re-read when an asset changes
- Fact move 6 also covers a claim that changes strength ("avoid" becomes "must not")
- SKILL.md: the local helpers section is one line; `references/handoffs.md` holds the rest

## [1.0.3] — 2026-12-10

- references/pack.md: filmscribe joins the roster with its commscribe seam

## [1.0.2] — 2026-12-09

- references/fact-integrity.md: new 'A public claim needs a proof' section: a sentence-to-proof table both ways, a fresh reader samples the proofs, a word ban reads linked pages too, no 'reviewed by' before the checklist closes. Observation 0792.

## [1.0.1] — 2026-11-24

- Description: layout no longer routes to brandscribe (the UI floor moved to uismith on 2026-11-24); brand voice stays brandscribe's

## [1.0.0] — 2026-10-01

2026-10-16 (owner eval run, U38): humanize's closing line names a removed emoji or dash and never reprints it (case `humanize-facts-frozen`); the description's skillwright seam names a skill's own files (near-miss `nearmiss-skill-file` loaded commscribe); trigger row Y1 carries its text instead of `[paste]`.

First public release. Writes and cleans up messages and docs for their channel and reader, in a
plain human voice with no AI tells, and never moves a fact while doing it. It never sends.

Description cut to about 600 characters, main use case first (2026-10-08).

K8c fix round (2026-10-08): rule 6 states that model invocation stays on (K7-3-11); the
description lists `retell` (K7-3-16); SOURCES.md source ids renumbered C<n> to S<n> (K7-3-17).

### What it does

- Channels: email, texts, Slack or Teams, release notes, social, Discord, YouTube titles, status
  updates, READMEs, memos, long docs in Claude Docs, and UI microcopy (buttons, errors, empty and
  loading states, confirms).
- Store and launch copy (`references/store-launch.md`): a store page skeleton (hook, what it is,
  what you get, licence and terms, compatibility, support), itch.io first and other storefronts
  generically, launch or update posts, and listing copy (title, short description, tags). Field
  limits are checked against the storefront, never assumed; no fake urgency or unsourced claims;
  voice comes from brandscribe when a brand exists.
- Humanized default (rules H1–H9): drafts without AI tells; dash removal is a recast, never a comma
  splice.
- Facts never move: every repair is checked claim by claim against seven named fact moves (an
  invented actor, a dropped manner word, a reattached modifier, a promoted noun, merged events, an
  act turned into a state, a deleted agent); any hit rejects the repair.
- Channel contracts with precedence: each channel has a ceiling and required structure; frozen facts
  outrank the ceiling, and the ceiling outranks style rules.
- Named voices side by side, picked per request and never assumed. A voice learns from 3 to 5
  samples or from the diff between a draft and the writer's final edit.
- A score-only audit with a ship-or-revise gate, and pre-publish hygiene.
- A first-run question so the writer knows the no-dash, no-emoji defaults and can switch them.

### Modes

- `draft`, `reshape`, `humanize`, `audit`, `retell`, `formats`, `cadence`, `voice` (`learn`, `diff`), `docs`.
  `retell` gives an explanation that did not land a shorter second try from a new angle.
  A bare `commscribe` answers in three sentences and asks what to write.

### Safety rules

- Never sends. Writes a voice or defaults file only after the writer approves it.
- Claude Docs is a channel: outline first, one update per section, through the connector only.
- A brand's own voice guide is read, never edited. Ships no voice.
- No scripts, no packages, no network of its own; with no file tools everything comes back in chat.

### Integrations

- lmstudiorunner runs offline drafts or bulk rewrites from a commscribe brief, and every item that
  comes back is fact-checked; whisperrunner turns a voice note into a transcript that becomes the
  frozen source. Neither is required.
- Boundaries: a skill package's own files are skillwright's; a brand and its voice guide,
  brandscribe's; a researched write-up with graded sources, researchscribe's; fiction canon,
  lorescribe's.
