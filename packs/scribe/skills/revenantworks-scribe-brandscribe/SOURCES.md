# Sources: brandscribe

Last verified: 2026-12-24

Checked again every 90 days, or sooner when the Design System type changes.

## Facts

| Claim | Source | Checked |
|---|---|---|
| Design System type: `project/` files, index written last, list-shaped `tokens.json`, values the page drops, upload records, limits, README as the entry point | Artifact tool, Design System type instructions (contract `0.2.47`) | 2026-12-24 |
| Slides and Design use the design system marked default without asking | Artifact tool, type listing text | 2026-12-24 |
| Design systems from codebases, Figma, uploads and connected apps; `/design-sync` is React-based and makes the system read-only on its page | support.claude.com article 14604397; claude-code issues #91063 (open), #71523, #75729, #87797 (closed) | 2026-12-24 |
| DESIGN.md: front matter keys, ten ordered sections, `{path}` references, its own tool with `lint`, status alpha, Apache-2.0 | github.com/google-labs-code/design.md, `docs/spec.md` and README | 2026-12-24 |
| WCAG 2.x relative luminance and contrast floors | W3C WCAG 2.2 Understanding 1.4.3 and 1.4.11 | 2026-12-24 |
| CIEDE2000 test data | Sharma, Wu and Dalal (2005) | as published |

## Ideas taken over, no text or code copied

- Banned tells and before/after pairs to teach a voice: the humanizer and stop-slop skill families.
- A registry file for several brands: cofoundy/brand-skills (MIT).
- A voice file that the user keeps: jaimeschwarz/brandvoice (MIT).

## Others that do this job

Read 2026-12-24. This is what they offer, not a measured comparison: no run has put them side by side with brandscribe.

| Tool | What it does that brandscribe does not |
|---|---|
| Claude Design and `/design-sync` | Builds a first design system in chat from files, Figma, decks, logos and fonts; syncs React components |
| Brandcode-Studio/brandsystem-mcp (MIT) | Extracts a brand from a live site with a headless browser |
| cofoundy/brand-skills (MIT) | Campaigns, strategy and drawn logos |
| Tribe AI's Brand Voice, in anthropics/knowledge-work-plugins | Gathers voice rules from Notion, Drive, Slack and call transcripts through connectors |

What brandscribe adds: a definition file with sources and history behind the design system, a four-list comparison with the live one, and an audit whose P0 cap an average cannot hide.

**When to retire the design system part:** when Claude Design itself builds from a written definition, keeps a voice section and re-syncs from a changed definition. The definition, audit and voice stay.
