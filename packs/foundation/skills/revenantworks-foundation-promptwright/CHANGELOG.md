# Changelog — revenantworks-foundation-promptwright

## [1.0.7] — 2026-12-24

- Evals: the runs of the native suite stand in `evals/RESULTS.md`, one line a run, with the version, the CLI and the full model id. No text of the skill changes.

## [1.0.6] — 2026-12-24

- The model entry names what puts a pick on a tier boundary: a Flip line that turns on accuracy. The one-line test offer is due then.

## [1.0.5] — 2026-12-23

- description: installed local models are lmstudiorunner's

## [1.0.4] — 2026-12-23

- `SKILL.md` body back under its size budget: three repeated remarks cut.

## [1.0.3] — 2026-12-23

- Optimize measures its own noise: the baseline runs twice, a differing result means three runs a case,
  and a lead no larger than the noise is reported as "no measurable difference".
- In a Claude Code project, Optimize names `/claude-api build-eval` and `hillclimb` first, and an
  improvement run offers `/claude-api prompt-audit` first. Case 59 added (authored, not run).
- Parity register re-read for Sentry and the bundled `claude-api` skill; the bottleneck check is
  parity, no longer a margin.
- Worked examples follow the footer order in SKILL.md, and example 3's score adds up.

## [1.0.2] — 2026-12-23

- `model-snapshot.md` re-read on 2026-12-23: Fable 5.2, Opus 5.6 and Sonnet 5.6 join Haiku 5.5 in the
  tier map, with prices, thinking rules, effort defaults (API and Claude Code) and one prompting row
  each. Its refresh history moves here: other-vendor columns were cut on 2026-10-01, Sonnet 5.5 was
  added on 2026-09-28 and Haiku 5.5 on 2026-10-08.
- No structure asks a current Claude model to write out its reasoning: such a request can be refused.
  The Chain of Thought skeleton asks for thinking first and the answer alone.
- `compatibility` names everything refresh writes.
- Shorter: checkpoint forms, verifier rule, callers of Entry — Model, one statement of the Keep going rule.
- Contents lists of `frameworks.md`, `model-notes.md` and `prompt-card.md` match their headings
  (changed earlier, not recorded then).

## [1.0.1] — 2026-11-24

- Description seam sentence cut to the nearest owners (dispatchwright, skillwright, researchscribe, grillwright), 656 to 584 chars

## [1.0.0] — 2026-10-01

2026-10-16 (owner eval run, U38): case `trigger-slim-cost-cue` now carries the system prompt it asks to cut; with none pasted the run asked for it and never loaded the skill.

2026-10-16 (weekly observation review): `anti-patterns.md` adds 13, assumed memory and frozen state in unattended prompts — every remembered item gets a source or a date rule, and a plan's target date is never a record (observations 0405, 0406).

2026-10-08 (K8 fix round): states why it stays model-invocable; an edge note in the trigger evals routes a standalone suite to skillwright `evals` (audit K7-1-09, -11).

2026-10-08: description cut to about 600 characters, main use case first; trigger phrases and seams kept (routing proof: K9 evals).

2026-10-08: model-snapshot.md names Haiku 5.5 (`claude-haiku-5-5`) in the tier map, context/output, effort and per-model rows; lineup rows and stamp only.

First public release. Builds, scores, hardens, red-teams and optimizes prompts into copy-paste-ready
artifacts, and picks which model tier runs a prompt or task.

### What it does

- A seven-phase build: intake, analyze and score, pick a structure, clarify (only when genuinely
  ambiguous), build, re-score and self-check, output.
- Scores on five dimensions (clarity, specificity, context, completeness, structure) as a
  before-and-after delta; every prompt leads with a plain TL;DR and a mandatory Model line.
- A framework menu carried in the skill (CO-STAR, RISEN, TIDD-EC, BAB, RTF/APE, Chain of Thought,
  Agent/System): a named framework is honoured, otherwise promptwright picks.
- A hostile read on every draft: the prompt as a maximally literal, bad-faith reader takes it.
- An excuses table beside the 15 self-checks (in `anti-patterns.md`), naming the reasons a build
  skips them.
- Hardening for injection resistance and production guardrails.
- A fast path for genuinely small prompts with published exit conditions; a quiet build collapses
  the phases into one trace line. The 15 self-checks and the hostile read always run.
- Restraint rules that refuse to build prompts that should not exist.
- An opt-in offline HTML prompt card with a mandatory Run on section.
- An optional discernment note for prompts that give a person factual answers: one line naming
  where to check the claim that matters most, never an invented citation.
- A new model's per-class fit is scoutwright `fit`'s; a tier change still goes only through
  Refresh.

### Entry points

- `build`, `improve`, `score`, `red-team`, `model` (a tier and the cheapest clearing model for a live
  task or a plan's subtasks), `optimize` (measured runs against a 3–8-case slice with one holdout;
  can emit promptfoo or GEPA/DSPy configs as text), `slim` (cuts a prompt's tokens with behavior
  held constant: lossless rungs apply, lossy cuts gate, counts name their method), `refresh`
  (re-verifies the model snapshot).
- A grill asked for by name is grillwright's; its settled-decisions record replaces Phase 4.

### Safety rules

- Model names come from a dated snapshot with a 60-day staleness rule; past the stamp it verifies
  before naming a model, or recommends by tier name, never a possibly retired string.
- Ships no code; web search only for an external fact a prompt needs and for refresh.

### Integrations

- Routes Claude and local open-weights models; another hosted vendor gets a vendor-neutral prompt.
- Fan-out tiering is dispatchwright's, installed local models lmstudiorunner's, skill packages and
  their slim skillwright's, standing config and its slim rigwright's, a sourced model comparison
  researchscribe's, a handoff handoffwright's, a requirements interview grillwright's. Runtime
  output cutting is left to external tools (caveman, rtk), named as optional.
