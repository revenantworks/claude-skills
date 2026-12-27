# Changelog — revenantworks-scribe-researchscribe

## [1.0.20] — 2026-12-24

- a claim about a version records two values, the version it is about and the version of the source read; when they differ, the right tag is read or the claim is marked unverified
- the project's own advisory is read beside the global record before "no fixed version is named" is written

## [1.0.19] — 2026-12-24

- Evals: the runs of the native suite stand in `evals/RESULTS.md`, one line a run, with the version, the CLI and the full model id. No text of the skill changes.

## [1.0.18] — 2026-12-24

- "nobody answered" and "still open" count as absence claims and need the list that was searched

## [1.0.17] — 2026-12-24

- a searcher lane gets the house facts: what the user has set up or on hold

## [1.0.16] — 2026-12-24

- the unverified check takes the other right wordings

## [1.0.15] — 2026-12-24

- a blocked source always gets the filled capture request block; a bare ask for a paste is no answer

## [1.0.14] — 2026-12-24

- Two eval checks take more right wordings: a page that tries to steer assistants, and a version that is unverified. Case C29 names the fetch grant it needs.

## [1.0.13] — 2026-12-24

- description: names a literature review and a sourced market or trend report; tested beside Anthropic's deep-research skill

## [1.0.12] — 2026-12-24

- source pages and register read again: PyPI JSON and OpenAlex each read once, the arXiv PDF route is flaky, itch.io docs can be read; a new probe file; two test cases that shared a number are now C31 and C32

## [1.0.11] — 2026-12-23

- one same-host page that carries the deciding fact may be opened, in all three fetch rules and the workflow, with two native cases; an absence claim lists the places searched and the refuting reader takes it first; a search page with no result list is an attempt

## [1.0.10] — 2026-12-23

- description: Claude updates are scoutwright's and vaults vaultscribe's; suite rows for YouTube and X

## [1.0.9] — 2026-12-23

- the mods page names both things the mods refuse: a placeholder over a real secret, and a write of their own switch file

## [1.0.8] — 2026-12-23

- Every run loads less: the fetch rules, the local helpers and one anti-pattern are said once.
- `references/verification.md`: the login rule names its one exception, a page the user asks for in
  their own browser session; a sentence points at the two evidence tags again.
- `references/research-mode.md` §7: a claim passed on keeps its tag and its strength.
- `evals/test-cases.md`: the provenance line is whole again and says the description moved in 1.0.4.

## [1.0.7] — 2026-12-23

- `references/platform-facts.md` re-read 2026-12-23: the `fable` alias, the Ultra plan, the web search
  price, workflows off by default on Pro; the issues it lists are closed without a fix seen.
- The native `deep-research` skill is in the register (R5) and in the route table, with the same
  stated size and yes as any fan-out.
- `SOURCES.md`: R3's licence note and its claim cross-check mark corrected.
- `references/hard-sources.md`: a row for venue rules pages that refuse the fetch tool.

## [1.0.6] — 2026-12-23

- `references/research-mode.md` §5: save the whole workflow result for the block log; the part it
  named logged nothing. `scripts/block_log.py ingest` now takes either shape.

## [1.0.5] — 2026-12-10

- references/pack.md: filmscribe joins the roster with its commscribe seam

## [1.0.4] — 2026-12-09

- description: the verdict trigger adds "what's the best X" (a bare superlative is a selection ask); trigger row 32 added, cold re-judge owed. references/verification.md anti-pattern 'A check by the writer': a fresh reader samples claims against the primary source, a README is secondary, a uniqueness claim reads paid rivals first, `file:line at commit` citations resolve. Observations 0771, 0792.

## [1.0.3] — 2026-12-08

- references/source-routes.md section 3: two route rows from the 2026-12-06 weekly review, app store search (the iTunes search API with a small limit) and domain registry (the registry's own RDAP, with rdap.org and the .org servers listed as refused), plus the rule that a refused bulk fetch goes one page at a time and is never routed around. The rows join route-health.json at the next refresh. Observation 0801.

## [1.0.2] — 2026-12-04

- `evals/test-cases.md` and `evals/trigger-evals.md` name only the eval runs this file records
  (2026-10-16 and 2026-10-17, below). An earlier "A6" pass they cited has no record here. No behaviour
  change.

## [1.0.1] — 2026-11-24

2026-11-20 (weekly observation review, slice b; observation 0698): `research-mode.md` section 5 (kept out of the every-run `verification.md`, which sits at its budget): workers grade by the act, told in the first brief; one topic per search query; an API read prints the name it resolved to.

## [1.0.0] — 2026-10-01

2026-11-09 (source routes): the skill was refused or read the wrong page too often. New `references/source-routes.md` (source tiers 1-5, a six-rung fetch ladder, a route table per source family measured with the fetch tool, a stop rule with a host breaker) and `route-health.json`; `scripts/block_log.py` keeps a counts-only log of refusals (date, host, code, count) outside the repo; `scripts/source_eval.py` scores probe files for block rate and tier share and lints the route table. The workflow returns `block_stats` and outcome codes per attempt; archives, caches, mirrors and reader services are never a route. On the 2026-11-09 probe, fetches not read fell from 37.5% (primary pages and well-known APIs first) to 5% (refusals 22.5% to 0%); against search-then-read on the same new questions, tier 1-2 reads rose from 32% to 79% and tier 5 reads fell from 16% to 0%. Cases `stop-on-refusal` and `source-tier-pick` (C26, C27), C28 scripted.

2026-10-17 (eval rerun, U41): `verdict-mode.md`: table cells carry the bracket tag itself and the two labels print word for word in a plain-language reply (case `blocked-source-visible` lost the tags in one run and the label in the next).

2026-10-16 (owner eval run, U38): `verdict-mode.md` labels the flip condition and confidence line (`Flip condition:`, `Confidence:`); a reply to `blocked-source-visible` renamed the flip condition.

First public release. Research that ends in something usable, from any route, with every claim
graded by kind of fact.

Description cut to about 600 characters, main use case first (2026-10-08).

K8c fix round (2026-10-08): the description names rigwright as the owner of config-file checks
(K7-3-15).

### What it does

- Tags every claim [documented], [vendor-reported], [estimate] or [unverified], and keeps every
  unchecked claim visible (blocked pages, budget cuts, rate-limited checks); nothing is dropped
  silently.
- Ends in one of three products: a verdict (one recommendation with a flip condition), a versioned
  playbook, or a graded research report.
- Verdicts on measured systems follow their own measurement rules.
- Routes deep research three ways: (a) a claude.ai Research hand-off, (b) a Claude Code workflow or
  subagent fan-out, (c) a single pass. It states the size and cost of any fan-out and waits for a yes
  before spending.
- Report intake: a handed-in report is re-graded live into a verdict, playbook or graded report.
- Verify: a fact and form drift catalog for an existing doc or report. `verify official` checks
  each claim against the vendor's own docs for the version in use.
- In a repo, a research report lands as a cited file (on the owner's yes) that later runs extend.
- Walled sources (Reddit, YouTube, X and other sites that block bots or need a login): a route table,
  a capture request to the owner, and a documented owner-run API route.
- Repo maps (`references/map-mode.md`): a map of an unfamiliar repository for someone about to
  contribute — entry points, main flows, where to change X for the reader's goal, build and test
  commands, conventions and open questions — every claim tagged and cited at `path:line`,
  inferred hops tagged [estimate], a bounded grep-first read, written to a file. A Godot game
  project's conventions point to godotsmith; code review stays engineering tooling's.

### Entries

- `verdict` (with a "quick" switch for deciding cells only), `playbook`, `research`, `verify`,
  `sources`, `map`, `refresh` (re-verifies the dated platform and hard-source files). A bare
  `researchscribe` states its capability and asks what to decide, document or check.

### Workflow and scripts

- `workflows/research.js`: an optional saved workflow for Claude Code (owner opt-in); shipped by the
  pack, it runs as `/scribe:research`. Before each launch the skill checks the workflow format stamp
  and re-reads the workflow docs when it is stale.
- `scripts/workflow_lint.py` (optional, stdlib only): lints the workflow file;
  `scripts/test_workflow_lint.py` tests it.

### Safety rules

- Never spends on a fan-out without a yes; "just write it" skips the criteria or template gate,
  never that yes.
- Without web search and fetch, every product ships provisional and [unverified].
- No package to install, no MCP server, no key.

### Integrations

- Writes in a named voice or brand when asked; tags and figures do not change.
- Optional pointers, never required: lorescribe, commscribe, a brand's `VOICE.md`, whisperrunner,
  duckrunner, lmstudiorunner.
- Dated references: platform facts and hard sources (30 days), parity register (90 days).
