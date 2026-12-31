# Sources

> **Last verified: 2026-12-23** for Anthropic's model and prompting pages, the Sentry skill and Claude Code's `claude-api` skill. Other rows carry their own date.

What promptwright is built on, and who had the idea first. Ideas were taken as patterns. No text or code was copied.

## Prompt writing

| Source | What it gave | Read |
|---|---|---|
| Anthropic, prompt engineering overview and best practices: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview | clear orders, tags around data, three to five different examples, no started answers on current models | 2026-09-26 |
| Anthropic, long context tips: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/long-context-tips | documents first, question last | 2026-07-06 |
| Anthropic, context engineering for agents: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents | few tools, neither rigid nor vague system prompts | 2026-07-06 |
| Anthropic, develop tests: https://platform.claude.com/docs/en/test-and-evaluate/develop-tests | say what success is before you tune | 2026-09-26 |
| Agent Skills format: https://agentskills.io/ | the shape of this folder | 2026-07-06 |

## Models

`references/models.md` names the models. The Claude part comes from the models overview (https://platform.claude.com/docs/en/about-claude/models/overview), the effort page, and the pages `prompting-claude-fable-5-2`, `-opus-5-6`, `-sonnet-5-6` and `-haiku-5-5` under https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/, read 2026-12-23. The names for OpenAI, Google and xAI come from a survey of the companies' plans on 2026-12-28. Their model pages were not read, so depth settings and prompting advice for them are missing.

## Frameworks

| Name | Origin |
|---|---|
| CO-STAR | Sheila Teo, winner of Singapore's first GPT-4 prompt engineering competition, 2023 |
| RISEN | Kyle Balmer |
| BAB | the before, after, bridge pattern from copywriting |
| RTF, APE, TIDD-EC | community patterns without a known author |

## Research

| Paper | Used for |
|---|---|
| Wei et al., 2022, Chain-of-Thought Prompting, arXiv:2201.11903 | explicit steps for models that do not think by themselves |
| Madaan et al., 2023, Self-Refine, arXiv:2303.17651 | draft, judge, revise; the hostile read is a relative of it |
| Adams et al., 2023, Chain of Density, arXiv:2309.04269 | tightening a summary |
| Bai et al., 2022, Constitutional AI, arXiv:2212.08073 | background for judging by named rules |

The four failures of the hostile read are our own. No paper stands behind them.

## Security

OWASP Top 10 for LLM Applications, 2025, https://genai.owasp.org/: LLM01, LLM02, LLM06 and LLM07 shape `references/prompt-hardening.md`.

## Other tools

| Tool | Licence | Idea taken, or how it is used | Read |
|---|---|---|---|
| Sentry prompt-optimizer, https://github.com/getsentry/skills | Apache-2.0 | who owns each rule and what is not the prompt's job; cases before a rewrite; several changes on the same cases; a held-back case; when to stop; the list of files an agent reads | 2026-12-23 |
| Claude Code's `claude-api` skill, https://github.com/anthropics/skills | Apache-2.0 | measure the noise first; ask of an old line which failure it prevented. Stronger than Optimize inside a project, so it is named first there | 2026-12-23 |
| promptfoo, https://github.com/promptfoo/promptfoo | MIT | named as a tool to run cases | 2026-09-26 |
| GEPA with DSPy, https://github.com/gepa-ai/gepa | MIT | named as a tool to search for wording | 2026-09-26 |
| wshobson prompt-engineering-patterns, https://github.com/wshobson/agents | MIT | compared only: a list of techniques | 2026-09-26 |
| caveman, https://github.com/JuliusBrussee/caveman | Apache-2.0 | named for shorter replies at run time | 2026-12-24 |
| rtk, https://github.com/rtk-ai/rtk | Apache-2.0 and BUSL-1.1 | named for shorter tool output | 2026-12-24 |

What promptwright has and these did not show when read: a check of each line's wording before any run, three cases where it advises against a prompt, a rule that a handed-in prompt never steers the work, and a pick of the model tier. No run compares promptwright with any of them, so none of this is shown to give better prompts.

**What would make it pointless:** a prompt tool in one of the four products that also checks wording before a run and keeps every rule when it shortens.
