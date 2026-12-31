# Sources

Last verified: 2026-12-23 (the pages below that carry no other date; next check after 90 days).

Practices are written in this skill's own words. No text or code was copied from any of these.

## Documentation

| Source | Read | Used for |
|---|---|---|
| [Agent Skills format](https://agentskills.io) and [best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices) | 2026-12-23 | how the skill is built |
| [Claude models](https://platform.claude.com/docs/en/models/overview), [model configuration](https://code.claude.com/docs/en/model-config), [sub-agents](https://code.claude.com/docs/en/sub-agents) | 2026-12-23 | Claude names and how effort applies (`tier-routing.md`), the compaction setting (`context.md`) |
| The model and plan pages of OpenAI, Google and xAI | 2026-12-28 | names, plans and limits (`tier-routing.md`, `plan-profiles.md`). Taken from one comparison of the four companies, not opened again for this page |
| [Claude plans](https://claude.com/pricing) and [the Ultra plan](https://support.claude.com/en/articles/17728952-what-is-the-ultra-plan) | 2026-12-23 | `plan-profiles.md` |
| [Claude Code status line](https://code.claude.com/docs/en/statusline.md) and [costs](https://code.claude.com/docs/en/costs.md) | 2026-12-24 | reading usage (`pace.md`, `accounting.md`) |
| [Claude Code workflows](https://code.claude.com/docs/en/workflows) | 2026-12-23 | resuming a workflow (`ledger-schema.md`) |
| GitHub: [billing usage](https://docs.github.com/en/rest/billing/usage), [rate limit](https://docs.github.com/en/rest/rate-limit/rate-limit), [Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions) | 2026-12-23 | the commands, pools and rates for CI minutes |

## Ideas taken from others

| Source | Licence | Idea |
|---|---|---|
| orchestrate-skill by Casey-Stewart (the page answered 404 on 2026-12-23) | MIT when read on 2026-10-01 | the scope check with `git diff --name-status`; a reviewer that ties every changed block to an item |
| [superpowers, subagent-driven development](https://github.com/obra/superpowers/blob/main/skills/subagent-driven-development/SKILL.md) | MIT | review in two stages, first against the brief and then for quality |
| [deliver, by josteinhanssen](https://github.com/josteinhanssen/skills) | MIT | read for comparison; it matched what was here |
| [claude-cost-control](https://github.com/pmcbride/claude-cost-control) | none shown | read for comparison; nothing taken into this version |
| [cc-budget](https://github.com/boyand/cc-budget) | MIT | comparing use with an even spend over the week |
| [session-report](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/session-report) | official plugin | named as a source for `spend` |

## Other tools that do part of this

Read 2026-12-23 and 2026-12-24. None was run next to this skill, so nothing here says which is better.

- [Claude Code agent teams](https://code.claude.com/docs/en/agent-teams): agents with a shared task list.
- [Claude Code workflows](https://code.claude.com/docs/en/workflows): a script that runs many agents and keeps finished
  results.
- [Claude Code Projects](https://code.claude.com/docs/en/claude-projects): one conversation that splits work into cloud
  threads.
- [cc-pacekeeper](https://github.com/leaflessbranch/cc-pacekeeper) (MIT) and
  [claude-statusline-burnrate](https://github.com/Gui-Gou/claude-statusline-burnrate) (MIT): usage meters.

## With no outside source

The limit of 6 open units, the 12-unit line for a wave, the 15% margin of the fit, the 85% line of a call cap and the
rules for commits and ledgers come from the author's own long runs. They are practice, not a published standard.
