# Sources

Last verified: 2026-12-23 (upkeep reads this stamp). Dated page, 90 days.

The deep-research features are in `references/platform-facts.md`, the routes in `references/source-routes.md` and
`references/hard-sources.md`, each with its own stamp.

## What the rules rest on

| Source | Read | Used for |
|---|---|---|
| Anthropic, Agent Skills best practices (platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices) | 2026-09-26 | Lean body, one page per mode, contents lists, feedback loops |
| Anthropic engineering, "How we built our multi-agent research system" (2025-06-13) | 2026-10-01 | Size the run by the question (one searcher for a fact, 2 to 4 for a comparison), start broad then narrow, a separate check of the citations |
| claude.ai Research help article (support.claude.com, article 11088861) | 2026-12-23 | The Anthropic row in `platform-facts.md` |
| The plan and product pages of OpenAI (chatgpt.com/pricing, learn.chatgpt.com/docs) and Google (gemini.google/subscriptions) | 2026-12-28 | That a deep-research feature exists there; nothing more |
| Terms and API pages of Reddit, YouTube, X, Hacker News, GitHub and Discord | 2026-10-01 | `hard-sources.md` route table. Reddit's own pages could not be read; its terms come from two secondary sources and are marked |
| Fetch tries, 2026-11-09 (140 over ten question families, then five new questions) and 2026-12-24 (34) | those days | `source-routes.md`: route table, avoid list, stop rule. Files: `evals/fixtures/probe-2026-11-09.json`, `probe-2026-12-24.json` |
| RFC 9309, Robots Exclusion Protocol (rfc-editor.org) | 2026-12-24 | A robots refusal is the site's answer: never retried or reached another way |
| API docs of arXiv, NCBI E-utilities, SEC EDGAR, OSV, NVD 2.0, Crossref, Federal Register, World Bank | 2026-11-09 | Tier 1 and 2 routes and each provider's own pace |

**What the tries of 2026-11-09 showed** (one tool, Claude Code's page fetch): going straight to official pages and well-known
APIs, 15 of 40 were not read (37.5%). With the route table, on new questions, 1 of 20 (5%). Search-then-read was rarely refused,
but only 21% to 32% of what it read was tier 1 or 2. Twenty tries are few: read this as a direction, not as a rate.

## Others that do this job

Read on 2026-12-23. Check again every 90 days.

| Id | Who | What it does | Compared by a run? |
|---|---|---|---|
| R1 | Claude Code's bundled deep-research command (code.claude.com/docs/en/workflows) | Fans out searches, cross-checks, votes per claim, returns a cited report | no |
| R2 | claude.ai Research (support article 11088861) | Many searches with citations, plus connected mail, calendar and docs | no |
| R3 | github.com/199-biotechnologies/claude-deep-research-skill | Report engine with depth modes and credibility scripts; README says MIT, no licence file found | no |
| R4 | github.com/mr-ubik/deeper-research (Apache-2.0) | Keeps the exact source text, plants a false figure to test its checker | no |
| R5 | Anthropic's `deep-research` skill (claude.ai account skill) | Compares options and writes a cited report through several agents | yes |

**The one comparison that was run** (R5, 2026-12-24, both skills listed, six requests, three tries each, two runs) measured which skill the model
picked, not whose answer was better. Ours was picked for choices and comparisons 18 of 18, for a literature review 5 of 6 and for "deep research"
4 of 6. Theirs was picked for a market report 6 of 6.

**What this skill aims to add**, by its design and not proven against R1 to R4: a tag by kind of fact, a list of what could not be read, one pick
with what would change it, and a yes before spending.

**What would make it pointless:** a ready-made deep research that does those four things. Then keep `verdict`, `playbook`, `verify` and `sources`,
and use its report as input.

## Ideas taken from others

Ideas only. No text or code was copied and nothing was installed.

| Idea | Credit | Where |
|---|---|---|
| Findings written into the repo as a cited file the next session reads | Matt Pocock's `research` skill | `research-mode.md` §7 |
| Check claims against the maker's official docs for the version in use, never a blog | Addy Osmani's source-driven development skill | `playbook-mode.md` §3 |
