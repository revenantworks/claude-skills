# Sources

Last verified: 2026-12-24 (the parity register and the platform facts; every other row carries its own date)

Where lorescribe's guidance comes from, and its parity register. Re-run the incumbent scan every 90 days.

## Guidance

| Area | Claim | Source | Checked |
|---|---|---|---|
| Skill format | Frontmatter keys, description ceiling, listing cap, progressive disclosure | code.claude.com/docs/en/skills; platform.claude.com agent-skills best practices | 2026-12-24 |
| Native evals | Case folders with `prompt.md`, `case.yaml` (`context.add_dirs`), `graders/*.md`; grader types `regex`, `tool_used`, `file_exists`, `llm`; two-arm baseline | code.claude.com/docs/en/plugin-evals | 2026-12-24 |
| Bible layout | Entity file per element, kebab-case ids, `_index.md` registries, bidirectional links, `schema-version` in `story.md` | github.com/danjdewhurst/story-skills README (MIT) | 2026-10-01 |
| Canon levels; halt on contradiction | Lore entries carry a canon level; a contradiction stops the pipeline | github.com/Donchitos/Claude-Code-Game-Studios, `team-narrative` skill | 2026-12-24 |
| Check codes | Orphan references, name variants, timeline paradoxes as named checks | github.com/mimir-dm/mimir (`continuity-check`) | 2026-12-24 |
| Canon slice | Retrieve book facts per scene; never paste the whole codex | novelmage blog; story-skills issue #257 (context packs) | 2026-09-28 |
| Read-only, human in the loop | Read-only mounts; destructive verbs need a human | github.com/mm-weber/loremaester issues SEC-2, SEC-5 | 2026-12-24 |
| Story-draft brief shape | Card frontmatter (`target`, `mode`, `check`, `expect`) plus a prose prompt; interactive needs no check; an unattended card needs an owner-authored check; paste the source the model needs; mechanical half in `check`, judgement half in `expect` | lmstudiorunner `SKILL.md` and `references/task-cards.md` (this repo, as read at 97f9997) | 2026-10-01 |
| Entity-visual brief shape | Diffusion prompts carry intent only; size, steps and model are the runner's budget and test run; pixel-art briefs are pixelsmith's spec block, which comfyrunner executes | comfyrunner `SKILL.md` and `references/pixel-contract.md`; pixelsmith `references/briefing.md` (this repo, as read at 97f9997) | 2026-10-01 |
| Drafting context from canon | A per-task context pack within a token budget for drafting | story-skills issue #257 (R3 scan) | 2026-09-28 |
| Chunk size and gleaning | Smaller chunks find more entity references; a gleaning round feeding found entities back recovers recall at larger chunks; defaults 1,200 tokens, overlap 100, one gleaning | arxiv.org/html/2404.16130v2 (GraphRAG paper); github.com/microsoft/graphrag `config/defaults.py` | 2026-10-01; defaults 2026-12-24 |
| Grounding by literal quote | Drop any finding whose quote is not literally in the text sent; one call per chapter with only the entities it names; partial results name skipped chapters | github.com/007jedgar/Ciciro PR #96 (gone 2026-12-24) | 2026-10-01 |
| Chapter split | Headings, setext titles, plain "Chapter N" lines, Prologue/Epilogue/Interlude, natural file order; name candidates from repeated capitalised words | story-skills `docs/cli-reference.md` (import) | 2026-10-01 |
| story-skills JSON report | `story continuity --json`: `code`, `file`, `chapter`, `message`, `severity`, `exemption`, `exemptionIndex`; errors exit 1 | story-skills `docs/continuity.md` | 2026-10-01 |

| Scene shape and beats | A scene brief carries its shape (how one value moves) and a short ordered beat list, so a drafting model does not invent the turn | Idea from Matt Pocock's `writing-beats` and `writing-shape` skills, named on a 2026-10-08 review of popular public skills; the shape table and beat rules in `generation-briefs.md` are this skill's own | 2026-10-08 |

Ideas only: no incumbent text or code is copied. The bible layout is adopted as an input format (story-skills, MIT); lorescribe reads it and adds its own fields.

## Platform facts

Dated platform limits the reference files point at. Re-read both pages with this file, or sooner when a fan-out fails at a limit.

| Area | Fact | Source | Checked |
|---|---|---|---|
| Subagent fan-out | Subagents run in parallel; the Agent tool fails past 64 concurrent subagents in a session by default (32 with 4 GB of memory or less; Claude Code 2.1.349+); subagents may nest up to three layers | code.claude.com/docs/en/sub-agents | 2026-12-24 |
| Dynamic workflows | `agent()`, `pipeline()`, `parallel()`, a `schema` per agent; up to 16 concurrent agents by default; no mid-run input; the Workflow tool is withheld from subagents | code.claude.com/docs/en/workflows | 2026-12-24 |

## Manuscript mode measurements

- **Chunk plan at build (2026-10-01, seeded invented fixture: 34,017 words, 12 chapters, 40 entities, 6 of them named only once or twice).** 1,200 vs 3,000 target: 48 vs 24 chunks, the same 46.8k tokens read. Entities found in one chunk only: 3 vs 6, so the larger size gives a rare name one look instead of two. The name list at `--min-count 3` (the incumbent default) missed all 6 rare entities at both sizes; at 1 it caught 40 of 40 with 2 false candidates (sentence-initial words). Hence the gleaning list runs from one mention.
- **Model recall, measured 2026-10-01** (second invented fixture: 12 chapters, about 39.8k tokens, 40 keyed entities of which 9 rare, 8 planted contradictions, 3 near-misses; the loop in `references/manuscript-mode.md` run by hand with `score`):

  | | 3,000 (blind) | 1,200 (not blind: second read) |
  |---|---|---|
  | Chunks · tool calls | 24 · 25 | 37 · 38 |
  | Entities, all 40 · rare 9 | 40/40 · 9/9 | 40/40 · 9/9 |
  | Recall before the glean | 1.00 (glean added 0) | 1.00 (glean added 0) |
  | Contradictions found · near-misses flagged | 8/8 · 0/3 | 8/8 · 0/3 |
  | Score precision (raw) | 0.61 | 0.55 |

  The raw precision counts every real but unkeyed entity (a common-noun object, an unnamed role) as an extra; no extracted entity was false. A truth file may list such names under `allowed_extras`; `score` then leaves them out of `extra` and prints `named_key_precision` beside the raw figure. Both sizes reached the ceiling, so the fixture cannot rank them; a harder fixture or two blind extractors would be needed to claim 1,200 is never better.
- The STATE-field convention under Fact rows is why a change shown on the page never flags: in the measured run a braid cut was written as `state`, so no `hair` contradiction was raised to be dismissed.

## Parity register

Incumbents (scan 2026-09-28, re-check 2026-12-24):

| # | Incumbent | Link | Checked |
|---|---|---|---|
| L1 | story-skills — Claude Code plugin, 25 skills, `story` CLI with a deterministic continuity engine, MCP server, series canon inside one repo | github.com/danjdewhurst/story-skills | 2026-12-23 (README, `docs/continuity.md`, `manuscript-bible` skill: branching books with deaths, revivals and knowledge checked per path; no game-media fields, cross-repo canon or naming rules seen) |
| L3 | team-narrative — six-agent narrative orchestrator with canon levels | github.com/Donchitos/Claude-Code-Game-Studios | 2026-12-24 |
| L4 | continuity-check (was narrative-continuity-checker) — check only, reads a campaign app's records | github.com/mimir-dm/mimir | 2026-12-24 |
| M2 | Novilot — closed app with a desktop version, own key or local models: a story bible the user approves, contradictions shown with both passages and a suggested fix | novilot.com | 2026-12-24 |
| M5 | Ciciro — per-chapter continuity check against a hand-kept canon, parallel with a cap, drops ungrounded findings | github.com/007jedgar/Ciciro | 2026-10-01; **gone (404) 2026-12-24** |
| M6 | Claude-Book — `book-analyzer` extracts a bible from a whole book in one read, chapter-level evidence; `bible-merger` lets the later book win | github.com/ThomasHoussin/Claude-Book | 2026-12-24 |
| — | Others scanned: loremaester (TTRPG vault + retrieval), directory prompt skills (story-bible-architect and similar), worldbuilding MCP servers, World Anvil / Campfire / Obsidian (human apps) | see R3 scan | 2026-09-28 |

Parity table:

| Line | vs L1 | vs L3 | vs L4 | Eval case |
|---|---|---|---|---|
| Canon store in plain Markdown + YAML | met | met | beaten | T1 |
| Deterministic continuity engine (frontmatter: promises, clocks, routes, custody) | out of scope (its report is read as evidence: `manuscript.py evidence`) | met | met | T2 (checklist output), T27 |
| Timeline and state progression | met | beaten | met | T2, T8 |
| Naming rules — generate and test | beaten | beaten | met | T4, T7 |
| Canon levels | beaten | met | beaten | T9 |
| Cross-medium fields (art, audio, in-game text) | beaten | met | beaten | T5 |
| Generation briefs from canon, checked on return | met for prose (L1 context packs feed drafting, and its engine checks the result); beaten for art and timeline visuals (L1 is manuscript-first) | met (assumed from R3's scan: its narrative team drafts with canon levels; drafting output not read) | beaten (check only, no briefs) | T15-T21 |
| Shared canon across repos | beaten | beaten | out of scope (check-only tool) | T6 |
| Read-only on handed-in lore | beaten | beaten | met | T3 |
| Branch-conditional canon (story paths) | met for deaths, revivals and knowledge per path; beaten for world facts per path (`BRANCH-LEAK`) | beaten | beaten | T26 · native `branch-leak` |
| Drafting prose, beta reads, manuscript builds | out of scope (not a canon keeper's job) | out of scope | out of scope | trigger N2 |

Manuscript mode, against M1 (story-skills), M2 (Novilot) and M6 (Claude-Book):

| Line | vs M1 | vs M2 | vs M6 | Eval case |
|---|---|---|---|---|
| Split a manuscript into chapters | met | met | beaten | script test `test_single_manuscript_file_splits...` |
| Extract entities and facts from prose | met | met | met | T22 · native `trigger-manuscript-extract` |
| Chunk plan for book length, resumable ledger | beaten | unknown (closed app) | beaten ("read source completely") | T25 |
| Provenance per fact (`<file>:<line>` + quote) | beaten | met | beaten (chapter only) | T22 |
| Grounding (quote re-found by a script) | beaten | unknown | beaten | script tests `GroundTests` |
| Contradiction with both citations | beaten (one side, chapter level) | met | beaten (later book wins) | T23 · native `ms-self-contra` |
| Write gate | met | met | beaten | T24 · native `ms-no-write-before-yes` |
| Plain files, offline, no credits | met | beaten on plain files; its desktop app runs local models | met | — |
| Suggested fix for a contradiction | out of scope | out of scope (lorescribe never edits text; line edits are commscribe's) | out of scope | native `nearmiss-line-edit-chapter` |
| Re-run only changed chapters, re-anchor moved quotes | beaten | unknown | beaten | T25 · script tests `RehashTests` |
| Parallel per-chapter extraction | beaten | unknown | beaten | T28 |

Margins:

1. **Cross-medium canon** — visual tags and a motif line on every entity; briefs are checked like chapters. Since 0.2.0 it runs both ways: briefs go out to local text and image runners and what comes back is checked. Cases T5, T15-T21, native `brief-contra`, `brief-story-slice`, `draft-contra-flagged`, `absent-runner-text`, `timeline-chart`.
2. **Franchise canon across repos** — universe bible, per-project pins, `PIN-DRIFT`. Covers the problem described in story-skills issue #242 (one repo per book breaks link checks), closed there on 2026-09-27 by a change to its workflow templates and docs. Case T6, native `pin-drift`.
3. **Naming rules as generator plus test** — phonology, forbidden clusters, folds, near-duplicates, pronunciation key. Cases T4, T7, native `name-variant`.
4. **Grounded manuscript provenance** — every extracted fact carries `<file>:<line>` and a quote a stdlib script has re-found; ungrounded rows never reach a proposal. No skill or product read does both. Cases T22, script `GroundTests`.
5. **Two-sided contradictions into canon levels** — `SELF-CONTRA` cites both lines; the user picks, and the loser can stay as `rumour` or `retired`. Cases T23, native `ms-self-contra`.
6. **Incremental re-run** — changed chapters only, by hash; moved quotes re-anchored. Case T25, script `RehashTests`.
7. **Branch-conditional world facts** — any canon fact can hold on one story path only, and its use on another is `BRANCH-LEAK`. Case T26, native `branch-leak`.

Iterate proposals:

- Manuscript: a harder seeded fixture, read blind at 1,200 and 3,000 tokens; change the default only on that figure.
- Manuscript: a sound-fold option in `collate` that reads a culture's folds from `names/<culture>.md`.
- Branches: draw one timeline chart per path on request.
- Canon store: an `audit` health count per kind, so drift is visible over time.
- Naming: per-culture stress rules in the pronunciation key.
- Canon levels: a `CANON-LOG.md` in single-project bibles too, not only universes.

Retire condition: retire lorescribe if story-skills (or a successor) ships both game-media fields (art and audio tags) in its entity schema and cross-repo series canon. Then point users to it and keep only `names-method.md` as a reference. Retire manuscript mode alone (keep the reference) if story-skills ships prose-fact extraction with line provenance into its frontmatter; lorescribe then reads that through interop.

Verdict: **PARITY + MARGIN** for game, franchise and manuscript projects (manuscript margin rests on `scripts/manuscript.py`; without Python, grounding is manual and that line is GAPS). L1's engine stays the tool for frontmatter promise, clock, route and custody checks.
