# Sources

Last verified: 2026-12-24 (the pages below that carry no other date; next check after 90 days).

The facts that change stand in `references/surface-notes.md` and `references/agent-platforms.md`, each with its own date. Everything is written in this
skill's own words. No text or code was copied.

## Documentation

| Source | Read | Used for |
|---|---|---|
| [Agent Skills format](https://agentskills.io) and [best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices) | 2026-09-26 | how the skill is built |
| Claude Code: [memory](https://code.claude.com/docs/en/memory), [commands](https://code.claude.com/docs/en/commands), [sub-agents](https://code.claude.com/docs/en/sub-agents), [hooks](https://code.claude.com/docs/en/hooks), [model configuration](https://code.claude.com/docs/en/model-config), [skills](https://code.claude.com/docs/en/skills), [MCP](https://code.claude.com/docs/en/mcp) | 2026-12-23 | `surface-notes.md` |
| Claude Code: [settings](https://code.claude.com/docs/en/settings), [permissions](https://code.claude.com/docs/en/permissions), [status line](https://code.claude.com/docs/en/statusline), [features overview](https://code.claude.com/docs/en/features-overview) | 2026-10-01 | the same page, lines marked 10-01 |
| Claude Code: [routines](https://code.claude.com/docs/en/routines), [desktop tasks](https://code.claude.com/docs/en/desktop-scheduled-tasks), [scheduled tasks](https://code.claude.com/docs/en/scheduled-tasks), [sandboxing](https://code.claude.com/docs/en/sandboxing), [plugins](https://code.claude.com/docs/en/plugins-reference) | 2026-12-23 | `agent-platforms.md` |
| Claude Help Center: projects, organisation instructions (article 14546867), personalisation (10185728), Cowork tasks (13854387) | 2026-10-01 to 2026-12-23 | the chat app and Cowork rows |
| The Codex, Antigravity and Grok Build documentation | 2026-12-28 | the tables of four tools. Taken from one comparison of the four, not opened again for these pages |
| [GitHub Actions schedules](https://docs.github.com/en/actions/writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows#schedule) | 2026-10-01 | the GitHub Actions row |
| [Finance agents](https://www.anthropic.com/news/finance-agents) | 2026-09-26 | splitting reader and actor, few tools, checked fields |

Two size figures come from other sources and are marked "reported": about 8,000 characters for project instructions and about 1,500 for the account.

## Ideas taken from others

| Source | Licence | Idea |
|---|---|---|
| `ai-instructions-improver` (mll-lab/claude-plugin-marketplace) | MIT | the two tests that put a line nowhere; running the commands a rules file names |
| [`claude-md-management`](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/claude-md-management) | Apache-2.0 | collecting a session's lessons |
| [claude-mods, loop-ops](https://github.com/0xDarkMatter/claude-mods) | MIT | first runs only report; a check that the agent is alive |
| [loopify](https://github.com/Aboudjem/loopify) and the `ralph-loop` plugin | MIT; official plugin | a loop with a maximum and a test for done |
| [goal-prompt, Trail of Bits](https://github.com/trailofbits/skills) | CC-BY-SA-4.0 | writing a long goal down first (idea only) |
| [Agentic Radar](https://github.com/splx-ai/agentic-radar) | Apache-2.0 | listing the tools a run really used |
| [caveman](https://github.com/JuliusBrussee/caveman), [rtk](https://github.com/rtk-ai/rtk) | Apache-2.0; Apache-2.0 and BUSL-1.1 | named in `slim.md` as optional tools |

A public checker for rules files gave the idea of testing rules against past sessions. Its name was not recorded.

## Other tools that do part of this

Read, not run next to this skill, so nothing here says which is better: Claude Code's `/init`, `/doctor` and `/schedule`; the official plugins
`claude-code-setup` and `hookify`; mattpocock/skills (MIT); [blast-radius-drill](https://github.com/mohitagw15856/pm-claude-skills) (MIT); Microsoft's
[Agent Governance Toolkit](https://opensource.microsoft.com/blog/2026/04/02/introducing-the-agent-governance-toolkit-open-source-runtime-security-for-ai-agents/)
(MIT).

## With no outside source

The ten control areas, the five audit scores and most of the rules in `agent-checklist.md` come from the author's own scheduled agents. They are practice, not
a published standard.
