# Sources: gatewarden

> **Last verified: 2026-12-23.** A row with an older date was not read again since that date.
> The comparison comes from reading pages. No other tool was run against this skill, so it claims parity or a
> gap, never "better".

## Claude Code facts the rules rest on

| Claim | Source |
|---|---|
| Deny, then ask, then allow; first match wins; specificity does not change the order | code.claude.com/docs/en/permissions.md (2026-12-23) |
| Wrapper list `timeout`, `time`, `nice`, `nohup`, `stdbuf`, `command`, `builtin`, `noglob`; not configurable | same |
| A Bash rule "isn't a security boundary around the program"; the curl, rm and git push escape table | same |
| PowerShell aliases canonicalised; "Matching is case-insensitive." | same |
| Path rules for Write, NotebookEdit, MultiEdit, Glob, Grep accepted and never matched | same |
| `Tool(param:value)` cannot match a primary field; ignored with a startup warning | same |
| Read and Edit denies cover file tools, named-file shell commands and redirections, not `grep -r` from the folder | same |
| Hooks fire inside subagents; `agent_id`, `agent_type`; PreToolUse exit 2 blocks; `permissionDecision`, `additionalContext`; default timeout 600 s; matcher syntax | code.claude.com/docs/en/hooks.md (2026-12-23) |
| Settings precedence, trust dialog, hooks held until trust except under `claude -p`, MCP filter keys, sandbox not native on Windows | settings, settings-reference, hooks, sandboxing, mcp pages (2026-12-23) |

## Parity register (first scan 2026-09-28; read again 2026-12-23)

| Incumbent | What it does | gatewarden |
|---|---|---|
| getsentry/skills `claude-settings-audit` | stack detection, writes a read-only allow list; reads settings with `cat`, so `env` values reach the transcript (skill still there; its text last read 2026-10-01) | **met** on allow seeding (idea adopted); its page does not show masking |
| trailofbits/claude-code-config | sandbox-first baseline, credential-folder deny template | **met** (template adopted and extended for Windows); its page does not cover Windows without a sandbox |
| HarmonicSecurity/claudit-sec (Apache-2.0) | read-only audit of Claude Desktop on macOS and, still in progress, Windows: MCP servers, plugins and their hooks, connectors, scheduled tasks | **met** on MCP scope; **behind** on Desktop; it checks Claude Code settings only briefly |
| affaan-m/agentshield (MIT) | 268 rules over a `.claude/` setup: secrets, permissions, hooks, MCP servers, agents; severities, a score, SARIF, a baseline drift gate, a GitHub Action, `--fix` with a re-scan and rollback | **behind** on rule count, score and CI output; its page names no PowerShell twin, no `ask` in a tracked file and no which-rule-decided answer |
| volleio/claude-permissions-audit (MIT) | a skill: broad wildcards, duplicates, embedded credentials, misplaced rules; writes after approval | **met** on rule lint; its page does not cover hook review or Windows |
| jackchuka/skills `claude-permissions-audit` (MIT) | a prose skill over every settings scope: redundant rules, stale one-time allows, rules in the wrong scope; writes live settings after a yes | **behind** on stale one-time allows; its page shows no tested script and no staged write |
| letsur-dev/ccperm (MIT) | a terminal view of allow, deny and ask rules across every project, with risk levels and duplicates of global rules; can delete or copy an allow and rewrite old `:*` forms | **behind** on the all-projects view; hooks not on its page |
| Claude Code native: `/doctor`, `/skill-doctor`, `/permissions`, `/hooks` | setup checkup with fixes after a yes; each skill's cost and use; rules by scope, with edits; the hook list | the commands page names no bypass shapes or PowerShell twins |

**Retire when** Claude Code ships a built-in check for dead rules, ways round a rule and missing PowerShell twins
(on 2026-12-23 `/doctor` and `claude doctor` did none of these). Each hook retires when a built-in control covers it.

## Records on disk (for `footprint` and `friction`)

| Fact | Source | Checked |
|---|---|---|
| Session records live at `~/.claude/projects/<project>/<session>.jsonl`, sub-agents beside them; plain text | code.claude.com/docs/en/claude-directory | 2026-12-23 |
| `cleanupPeriodDays` is 30 by default | same page | 2026-12-23 |
| `claude purge <path> --dry-run` shows a clean-up before it runs | same page | 2026-12-23 |
| The scratch folder of each system; `CLAUDE_CODE_TMPDIR` moves it | same page | 2026-12-23 |
| Path fields of a tool call: `file_path`, `path`, `notebook_path`, `command` | code.claude.com/docs/en/hooks | 2026-12-23 |
| The shape of a `permissionDecision` record | not documented; read from real records | 2026-12-17 |
| How tool calls nest in a record | not documented; the script walks every level | not checked |

Read for `footprint` on 2026-12-23: claude-code-cleaner by GarrickZ2 (MIT), a menu that finds leftover projects and deletes them;
and the `/audit` skill in a gist by lghupan, which lists the files a session touched. Neither compares reach with grants on its page.

## Other tools

What the pages say about Codex, Antigravity and Grok Build (where settings live, that hooks exist, the deny form of
Antigravity) comes from a comparison of the four tools made in December 2026. Their rule formats were not tried here.

## Credits (ideas only, no code copied)

- Read-only allow list and settings audit: getsentry/skills `claude-settings-audit`.
- Deny list for credential folders: trailofbits/claude-code-config.
- Leftovers found by a missing source folder, with an age limit and protected paths: claude-code-cleaner (MIT).
- Naming the files a command would destroy before it runs: `blast-radius` in anthropics/claude-code-playground.
- The classes of the agent scan are mapped to the OWASP Top 10 for Agentic Applications (2026).

## The name

PyPI has a package `gatewarden` (it gates agents), and 15 GitHub repositories hold the word (searched 2026-12-23). None uses
`revenantworks-warden-gatewarden`.
