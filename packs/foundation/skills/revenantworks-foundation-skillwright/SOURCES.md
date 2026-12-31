# Sources

> **Last verified: 2026-12-24** for the rivals below. The rubric's sources were read on 2026-12-29. A row with its own date was read then. Check again after 90 days.

What skillwright is built on, and who had the idea first. Ideas were taken in our own words. No text or code was copied.

## The rubric: four companies, the open format, three studies (read 2026-12-29)

*Applies to: `references/rubrics.md`.* Pages marked (s) were read partly through a summary; a limit from them is checked again before it decides a finding.

| Source | Taken from it |
|---|---|
| Agent Skills format and guides — https://agentskills.io/specification · /skill-creation/best-practices · /optimizing-descriptions · /evaluating-skills · /using-scripts | the limits, the six keys, trigger tests, rules for scripts |
| Anthropic — https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices · /overview · https://code.claude.com/docs/en/skills (s) · skill-creator in https://github.com/anthropics/skills | length, structure, feedback loops, tests with and without; Claude Code's limits |
| OpenAI — https://learn.chatgpt.com/docs/build-skills (s) · skill-creator in https://github.com/openai/skills (repo marked as replaced by openai/plugins) | folders, the shared budget, names-only listing, `agents/openai.yaml` |
| Google — https://antigravity.google/docs/skills | folders, the 20,000-token budget, reading limits, one purpose per skill |
| xAI — https://docs.grok.com/build/features/skills-plugins-marketplaces | folders, which keys are read, that extra keys are ignored |
| SkillsBench — https://arxiv.org/html/2602.12670v1 (s) | gain with and without skills, number and length of skills, skills a model wrote itself |
| SKILL.md anatomy and smells — https://arxiv.org/html/2607.01456 (s) | the common weaknesses in 238 popular skills |
| OpenSkillEval — https://arxiv.org/html/2605.23657v2 | how often agents open a skill they have; cost |

## More on writing skills

| Source | Licence | Taken from it | Read |
|---|---|---|---|
| Anthropic, "Equipping agents for the real world with Agent Skills": https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills | | pages opened only when needed; start with tests | 2026-07-12 |
| superpowers, writing-skills: https://github.com/obra/superpowers | MIT | a description says when and not how; run the tempting case without the skill first and use the excuses as checks | 2026-12-24 |
| superpowers, diagnosing-superpowers: same repo | MIT | no finding without a citation; first say exactly what went wrong | 2026-12-24 |
| getsentry skill-scanner: https://github.com/getsentry/skills | Apache-2.0 | named as a scanner that may go first | 2026-12-24 |
| Claude Code, plugin evals: https://code.claude.com/docs/en/plugin-evals | | the settings in the last part of `references/evals.md` | 2026-12-24 |
| OpenAI, blog post on testing skills with evals | | trigger tests with requests that must not start the skill | 2026-09-26 |

## Slim

| Source | Taken from it | Read |
|---|---|---|
| Anthropic, context engineering for agents: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents | the smallest text that does the job | not recorded |
| Anthropic, token counting: https://platform.claude.com/docs/en/build-with-claude/token-counting | newer models make about 30 percent more tokens of the same text | 2026-09-26 |
| Claude Code, skills page: https://code.claude.com/docs/en/skills | the cut at 1,536 characters and the shared room for the list | 2026-12-24 |
| caveman, https://github.com/JuliusBrussee/caveman (Apache-2.0), and rtk, https://github.com/rtk-ai/rtk (Apache-2.0 and BUSL-1.1) | named as tools for shorter replies and tool output | 2026-12-24 |

## Where to look for rivals of a skill

https://skills.sh · https://github.com/anthropics/skills · https://github.com/anthropics/claude-plugins-official · https://github.com/openai/plugins · the plugin directory of each tool you ship to.

## Rivals of skillwright

| Rival | Licence | What it does | Read |
|---|---|---|---|
| skill-creator (Anthropic): https://github.com/anthropics/skills | Apache-2.0 | asks, drafts, runs tests with and without the skill, compares results, tunes the description on held-back requests | 2026-12-23 |
| superpowers, writing-skills | MIT | writes a skill test first, against the excuses a model gives | 2026-12-24 |
| yao-meta-skill: https://github.com/yaojingang/yao-meta-skill | MIT | builds and checks a folder of skills, finds overlapping descriptions, packs for several tools | 2026-12-23 |
| plugin-dev (Anthropic): https://github.com/anthropics/claude-plugins-official | MIT | builds and checks skills and plugins for Claude Code | 2026-12-23 |
| Claude Code's own checks: `claude plugin eval`, `/skill-doctor`, `/doctor prompt-audit` | | run tests; show what the list costs; find outdated text | 2026-12-24 |
| promptfoo's eval skill: https://www.promptfoo.dev/docs/integrations/agent-skill/ | MIT | writes and runs test settings for its own runner | 2026-12-24 |
| claude-token-optimizer: https://github.com/nadimtuhin/claude-token-optimizer | not checked | measures, checks and compresses files by fixed rules | 2026-12-24 |
| skills-optimizer: https://github.com/claude-world/skills-optimizer | not checked | shortens skills with a list of what must stay and a check before it writes | 2026-12-24 |

| Ability | Against the rivals |
|---|---|
| Ask, draft, write short pages | as good |
| Look at rivals before a build and say "use theirs" | ours: none of them showed it. Cases 9 and 47 |
| Run tests, repeat them, compare with no skill | not ours: use the tool's runner or skill-creator |
| Tune a description | as good by hand; skill-creator does it by itself, so use it where it exists |
| Check tests without running them: counts, near misses, tests that cannot fail | ours: none of them showed it. Cases 60, 71 and 85 |
| Security check by reading, and a scanner's hits judged one by one | as good; a scanner is faster |
| One list with place, proof and change | ours in this form. Cases 5 and 38 |
| Shorten without losing a rule | as good as skills-optimizer |
| Overlap between skills of a set | as good as yao-meta-skill |

"Ours" means that the ability was not found in the pages we read. No run has compared a skill built with skillwright against one built with a rival or with no help, so a better result is not shown.

**What would make it pointless:** skill-creator, or one of the four tools, that looks at rivals before a build and checks tests without running them.
