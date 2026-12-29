# Sources

Last verified: 2026-12-24

Checked again every 90 days. Each row carries its own date.

## Guidance

| Area | Claim | Source | Checked |
|---|---|---|---|
| Claude Docs | Living docs written only through the Claude Docs connector: outline as one batch of placeholders, then one update per section; comments answered in the doc | The connector's own tool text | 2026-10-01 |
| Six tell categories | A staging instead of stating, B rhythm by rule, C inflation and borrowed authority, D formatting by rule, E leftovers from the chat and the draft, F writing for the wrong reader (26 patterns) | raw.githubusercontent.com/blader/humanizer/main/README.md | 2026-12-24 |
| Voice from samples keeps quirks | A rewrite follows the writing sample, lower case and loose punctuation included; only style comes from it, facts from the draft | same README | 2026-12-24 |
| Edit-diff voice loop | Per-folder voice file with samples, habits, channels, edit examples; diff the draft against the final edit; propose rules; never write the file without approval | github.com/TravinDSO/myvoice-skill (MIT) | 2026-10-01 |
| Before/after pairs | Two or three before-and-after pairs from the writer's own text teach a voice better than adjectives | practice articles (composio.dev, mediabistro), search 2026-10-01 | 2026-10-01 |
| Unmet needs | Dash removal creating comma splices (stop-slop #60); voice preservation and an audit mode requested (#66); examples breaking the skill's own rules (#47, #67), all four open; invented facts in rewrite examples (humanizer #306, #299, since closed) | github.com/hardikpandya/stop-slop and blader/humanizer issue trackers | 2026-12-24 |
| UI microcopy profile | Verb plus object labels; destructive confirms name the action; errors say what failed and the recovery; empty states by kind with a next action; honest loading; placeholders are not labels; whole translatable strings | Ideas from the impeccable skill (Apache-2.0, v4.3.1), in our own words; no text copied. Field labels and visible focus also follow W3C WCAG 2.2 (3.3.2 Labels or Instructions) | 2026-10-01 |
| Retell mode | When an explanation did not land, find the sticking point and say it again from a new angle instead of louder | Idea from Matt Pocock's `wait-what` skill; the cause table and rules are this skill's own | 2026-10-08 |
| Store pages | itch.io's fields: title, short description, cover, description, genre, tags, uploads, pricing | itch.io/docs/creators/getting-started. The form itself was not opened | 2026-12-29 |
| Honest selling | No fake urgency, scarcity, hidden costs or confirmshaming | US FTC staff report "Bringing Dark Patterns to Light" (2022), named from memory and not read again | not checked |
| Slack bold | `*bold*`, one asterisk | docs.slack.dev/messaging/formatting-message-text | 2026-12-29 |

Ideas only: no incumbent text or code is copied, nothing is installed.

## Others that do this job

This is what they offer, not a measured comparison: no run has put them side by side with commscribe.

| Tool | What it does | Checked |
|---|---|---|
| github.com/blader/humanizer (MIT) | 26 patterns in six categories, follows a writing sample; more patterns than the list here | 2026-12-23 |
| github.com/hardikpandya/stop-slop (MIT) | Banned phrases and structures with a score in five parts | 2026-12-24 |
| github.com/TravinDSO/myvoice-skill (MIT) | Learns a voice from edits, with approval; several voices in one folder | 2026-12-23 |
| github.com/aihxp/humanizer (MIT, 2.0.0) | 32 patterns, voice matching, a last check for facts the source lacked | 2026-12-23 |
| Output styles in Claude Code (code.claude.com/docs/en/output-styles) | One voice for a whole session | 2026-12-24 |

What commscribe adds: a check of every claim against seven named ways a fact moves, limits per channel with a stated order of what wins, and several voices saved only on a yes.

**When to retire it:** when a humanizer skill ships limits per channel and a check of every claim, and the AI tools themselves keep several named voices.
