# Sources

Where this skill's guidance comes from, and how to re-check it. Anything time-sensitive lives in `references/surface-notes.md` behind its own stamp — this file records provenance, not current values.

Last verified: 2026-12-24 (the parity register, the last section of this file; upkeep reads this stamp, 90-day cadence).

**Surface rows** follow the stamp at the head of `surface-notes.md`: the memory, commands, sub-agents, hooks, model-config, skills and MCP pages and the Projects article were read 2026-12-23. The flat-structure row was carried, not re-verified.

## Claude Projects and profile preferences

| Claim | Source | Grade |
|---|---|---|
| Instructions apply to every chat; context not shared between chats unless in knowledge | Claude Help Center — "What are projects", "How can I create and manage projects" | published |
| RAG auto-scales knowledge capacity on paid plans | Claude Help Center — "What are projects" | published |
| Flat structure, no nesting, no cross-project access | Carried from 2026-07-30; not stated in the Help Center articles read 2026-08-17 — consistent secondary sources | **reported** (was published) |
| Organization instructions — Team/Enterprise, 3,000 chars, precede a member's own | Claude Help Center — "Set organization instructions" | published |
| Profile field labeled "Instructions for Claude", account-wide | Claude Help Center — "Understanding Claude's personalization features" | published |
| ~8,000-character instruction budget | Consistent secondary sources; no Anthropic figure | **reported** |
| ~1,500-character profile preference budget | Consistent secondary sources; no Anthropic figure | **reported** |

## CLAUDE.md and the memory hierarchy

| Claim | Source | Grade |
|---|---|---|
| Four-scope hierarchy; higher scopes load first | Claude Code docs — memory | published |
| `@path` imports, relative and absolute, nesting several hops | Claude Code docs — memory | published |
| `CLAUDE.local.md` supported as the gitignored personal file; a home-directory import is the worktree-safe form | Claude Code docs — memory (the 2026-07-30 row read it as deprecated) | published |
| `.claude/rules/` topic files; `paths:` frontmatter scopes a rule to files Claude reads, writes or edits; `~/.claude/rules/` user-level | Claude Code docs — memory | published |
| On-demand files (nested `CLAUDE.md`, `paths:` rules) are cut at a size limit; `CLAUDE_CONFIG_DIR` moves user memory | Claude Code docs — memory (raw `.md`, 2026-12-23) | published |
| Project instructions may live at `./.claude/CLAUDE.md`; imports max four hops; external imports in a project file prompt once | Claude Code docs — memory | published |
| Delivered as a user message after the system prompt, no strict-compliance guarantee | Claude Code docs — memory, troubleshooting | published |
| Imports load at launch and do not reduce context cost | Claude Code docs | published |
| `/init` generates a baseline; `/memory` inspects loaded files | Claude Code docs | published |
| Under-200-line target per CLAUDE.md | Claude Code docs — memory ("target under 200 lines") — moved from reported 2026-08-17 | published |
| `AGENTS.md` read natively when no `CLAUDE.md`, `.claude/CLAUDE.md` or `CLAUDE.local.md` sits at or above the cwd (v2.1.277+); the "Remove an earlier AGENTS.md workaround" list. Replaces the 2026-08-17 row that said Claude Code does not read `AGENTS.md` | Claude Code docs — memory, sections "AGENTS.md" and "Remove an earlier AGENTS.md workaround" (raw `.md`, 2026-09-28) | published |
| `claudeMdExcludes`; symlinked rules treated as external imports, network paths not followed; Cowork skips out-of-cwd user imports; contradicting rules may be picked arbitrarily | Claude Code docs — memory (raw `.md`, 2026-09-28) | published |
| Subagent frontmatter `effort` overrides the session level | Claude Code docs — sub-agents, "Supported frontmatter fields" (raw `.md`, 2026-09-28) | published |
| An `effort` on the Agent call overrides the definition's `effort`; `CLAUDE_CODE_EFFORT_LEVEL` beats both | Claude Code docs — sub-agents (raw `.md`, 2026-12-23); replaces a reported row that said the call carries no effort | published |
| Hook exec form (`args`), quoting in shell form, exit codes, `onFailure` | Claude Code docs — hooks (raw `.md`, 2026-12-23) | published |

## Settings, permissions, and MCP configuration

| Claim | Source | Grade |
|---|---|---|
| Settings merge by scope with a managed layer above all | Claude Code docs — settings | published |
| Permission evaluation order, trust gating, `ask` semantics | moved to gatewarden 2026-10-01 (`rule-grammar.md`); rigwright keeps placement only | — |
| `$schema` line `https://json.schemastore.org/claude-code-settings.json` gives editor validation and can lag new keys | Claude Code docs — settings (read raw 2026-10-01) | published |
| `/doctor` (alias `/checkup`) and `/doctor prompt-audit`: trims, migrations, contradiction and stale-reference audit | Claude Code docs — commands and skills (read 2026-12-23) | published |
| Output styles as an always-on home for reply shape | Claude Code docs — features-overview (read 2026-10-01, R5) | published |
| Skill frontmatter: `allowed-tools` is a per-turn grant, `disallowed-tools` exists, six keys accepted by claude.ai uploads | Claude Code docs — skills | published |
| `.claude/settings.local.json` auto-gitignored | Claude Code docs — settings | published |
| MCP servers in `.mcp.json` (project) / `~/.claude.json` (user), not in `settings.json` | Claude Code docs — MCP; settings | published |
| `.mcp.json` at the project root; `${VAR}` / `${VAR:-default}` expansion; project-server approval prompt | Claude Code docs — MCP (open item of 2026-07-30 closed 2026-08-17) | published |

## Auto-memory

| Claim | Source | Grade |
|---|---|---|
| Auto memory at `~/.claude/projects/<project>/memory/`; `MEMORY.md` first 200 lines / 25 KB loaded at start; `/memory` toggles, `autoMemoryEnabled`, `CLAUDE_CODE_DISABLE_AUTO_MEMORY` | Claude Code docs — memory | published |

## Skill-format conformance

Built against the Agent Skills format as documented at platform.claude.com (agents-and-tools/agent-skills, overview and best practices) and the open standard at agentskills.io, re-verified 2026-07-30: frontmatter `name` and `description`, ≤500-line body guidance, progressive disclosure, one-level reference links.

## Parity register (dated 2026-12-24; 90-day cadence)

The incumbents that do this skill's job, what each covers, and the capability rows (the 2026-09-26 parity table, rows 1–16) each one bears on. Re-check before claiming a capability no incumbent has.

| Incumbent | Licence / origin | Covers | Rows |
|---|---|---|---|
| **I1** `claude-md-improver` + `/revise-claude-md` (plugin `claude-md-management`) | Anthropic official plugin, Apache-2.0 | Discovers every `CLAUDE.md`, scores six criteria on 100 points, reports before editing, applies additive diffs after approval; `/revise-claude-md` harvests session learnings into `CLAUDE.md` | 1, 2, 3, 7, 13 (partial) |
| **I2** `ai-sdlc:ai-instructions-improver` (mll-lab/claude-plugin-marketplace; `claude-md-audit` until 2026-09-24) | MIT — **idea source only**, no text copied | Subtractive audit, `AGENTS.md` included, with three per-claim tests; a derivability cut names its grep; enforcement moves carry config; runs the claimed commands. `/revise-ai-instructions` redacts, tests and places session lessons | 3, 4, 5, 6, 15. The *would it happen anyway* and *can one grep answer it* placement tests and the run-the-commands `rot` rule take the idea from I2 |
| **I3** `claude-automation-recommender` (plugin `claude-code-setup`) | Anthropic official plugin | Read-only; maps codebase signals to recommended MCP servers, skills, hooks, subagents, plugins; emits no config | 1 (partial), 5, 11, 12, 16 |
| `hookify` | Anthropic official plugin | Writes hook rules from a described behaviour or recent corrections | 11 |
| mattpocock/skills `retro`, `writing-for-agents` (read 2026-12-23) | MIT | Learns from a session; drops what the model can find | — |
| `/init` (read 2026-12-23) | First-party Claude Code command | Generates a baseline `CLAUDE.md` from the repo; suggests improvements to an existing one | 2 |

**Re-scored 2026-10-01 (pack-split research R5; owner Q21 kept rigwright, slimmed).** Built-ins now cover the Claude Code half: `/init` builds a repo `CLAUDE.md`, `/doctor` trims and migrates always-loaded guidance into skills and nested files, `/doctor prompt-audit` finds stale references and contradictions, startup warnings check size. Verdict: **GAPS** on the Claude Code build and audit (rigwright runs the natives first and does not redo them); **PARITY + MARGIN** on cross-surface placement.

**Margin held on 2026-10-01** (no incumbent has it): one placement answer across claude.ai and Claude Code (profile preferences, Project instructions, knowledge files and project memory beside the eight Claude Code homes); Project instruction and knowledge-plan emission against published and reported caps; restated status detected as rot and fixed by a pointer; an enforceability backtest of prose rules against session history; a score-only P0/P1/P2 catalog with an owner-install boundary per row; the attended-versus-unattended seam; `[published]`/`[reported]` grading with a scoped Refresh. **Moved out 2026-10-01:** rig inventory and live/tracked pair mapping (filewarden), permission rules, trust and hook safety (gatewarden), multi-identity routing (identitywarden). Re-pointed 2026-10-08 (warden 6 → 4): the inventory and pair mapping are gatewarden's, identity routing shieldwarden's. Out of scope by choice: recommending which MCP servers or plugins to adopt (row 16) is a verdict job, researchscribe's. Re-read 2026-12-24: I1, I3 and `hookify` unchanged, I2 renamed and wider; none places across surfaces.

**Retire condition** (R5): if a native-eval baseline (`evals/` case folders, with and without the skill) shows no measured gain on the placement and Projects cases, or if Anthropic ships a tool that decides placement across claude.ai and Claude Code, rigwright retires and its placement table moves to a skillwright reference. Re-check at each 90-day stamp.

**Adopted 2026-10-08** (owner-approved estate review; idea only, our own words): I1's `/revise-claude-md` session-learnings harvest became Entry — Learn (`references/learn.md`). What rigwright adds: the layer table also offers a path rule, a skill and a status file, and contradictions go to the user; I2 now places lessons and drops duplicates too, among instruction files and enforcement. The generic CLAUDE.md quality pass stays I1's, recommended by name.

## Re-checking

`rigwright refresh` re-verifies `references/surface-notes.md` against these sources and restamps that file only. Nothing else here is time-sensitive. Where a **reported** figure becomes published, move the row and note the move — never silently promote it.

## Slim (added 2026-10-08)

*Applies to: Entry — Slim and `references/slim.md`.* The ladder, preservation contract, measuring rules and cache-floor rule were moved here, condensed, from the retired tokenwright when each owner took the slim of its own artifacts; the pack's full doctrine and its sources (Anthropic's context-engineering guidance, the token-counting and prompt-caching docs, the description-cap sources) now sit in skillwright's `SOURCES.md` — Slim entry, which this file does not restate. Runtime tools named as optional, never required: JuliusBrussee/caveman (https://github.com/JuliusBrussee/caveman, Apache-2.0, output compression) and rtk-ai/rtk (https://github.com/rtk-ai/rtk, Apache-2.0 and BUSL-1.1, command-output compression), both read 2026-12-24.

## From agentwright (folded in 2026-12-29)

### Doctrine sources

| Source | Guidance drawn |
|---|---|
| Anthropic — Agent Skills best-practices + overview docs (platform.claude.com, re-read 2026-09-26) | Body/reference split, description routing, body under 500 lines, one-level references, a contents list past 100 lines, eval-driven iteration. |
| Agent Skills open standard — https://agentskills.io | Frontmatter, naming/description limits. |
| Anthropic — finance-agents reference architecture (anthropic.com/news/finance-agents) | Trust tiers: quarantined reader, deny-by-default tools, schema-validated boundaries, centralized connector access. |
| ironclaw / shellward agent-security review guides | Code-level threat review — cited as adopted references; not duplicated here. |
| Production guardrail practice (kill-switch layering, permission/approval/audit/kill framing; build-time research 2026-07-12) | Soft-vs-hard tiering, kill-switch drill, cap-as-number rule. |

The checklist encodes control doctrine (durable). `references/agent-platforms.md` is their stamped, calendar-class companion.

### Parity register (dated 2026-12-24; 90-day cadence)

The incumbents that do part of this skill's job, what each covers, and where this skill stands. Re-check before claiming a capability no incumbent has. This register supersedes the 2026-07-12 niche verdict, which called the corner uncontested; the 2026-09-26 re-audit of that ceded corner found three real incumbents (observation #0190).

| Incumbent | Licence / origin | Covers | Verdict |
|---|---|---|---|
| **AR** Agentic Radar — https://github.com/splx-ai/agentic-radar | Apache-2.0 — **idea source only**, no text copied | Static scan of framework-agent workflows: workflow graph, tool and MCP-server enumeration, findings mapped to the OWASP LLM and agentic lists, runtime adversarial tests. No kill-switch, cadence or schedule design | Ahead on the graph and runtime probes. The runtime scan it competes with moved to gatewarden `scan` on 2026-10-01; agentwright's design and emit margin is untouched |
| **AGT** Microsoft Agent Governance Toolkit — https://opensource.microsoft.com/blog/2026/04/02/introducing-the-agent-governance-toolkit-open-source-runtime-security-for-ai-agents/ | MIT, 2026-04-02 — **idea source only** | Runtime policy engine that intercepts each action, execution rings, an emergency kill switch, OWASP agentic coverage its README now rates 7 full and 3 partial, framework hooks and a Claude Code plugin. No design-time spec, cadence, zero-signal line or scheduler rendering | Runtime infrastructure, so it is named as a hard-tier mechanism for framework agents (`agent-platforms.md`), not rebuilt |
| **SCH** Anthropic `/schedule` + the cloud scheduled task (formerly routine) docs — https://code.claude.com/docs/en/routines.md | First-party Claude Code (re-read 2026-12-23) | Creates, updates, lists and runs cloud tasks in conversation; runs start in auto mode; reads a run's log to explain tool errors and denials (v2.1.227) | Creation is the platform's. Emit drives it: a Claude Code routine hand-back carries one `/schedule` line and a post-create check |
| **LO** claude-mods `loop-ops` — https://github.com/0xDarkMatter/claude-mods (skills/loop-ops) | MIT (SKILL.md re-read 2026-12-23, not its reference files) — **idea source only** | Outer-loop design across session cron, desktop tasks, cloud routines and `/goal`: when the native tool is enough on its own, tiers L1 report, L2 assisted, L3 unattended that a loop earns in order, a state/run-log/budget spine, a kill switch checked first, heartbeat staleness, one catch-up for the latest missed window | The nearest rival. It shares restraint about using a loop at all and had staged rollout first; it has no enforcement-gap table, no kill-switch verify read or absence proof, no zero-signal line, no surface-is-wrong verdict at emit |
| **BR** pm-claude-skills `blast-radius-drill` — https://github.com/mohitagw15856/pm-claude-skills | MIT — **idea source only** | A worst-case drill before go-live: caps, kill switch, reversibility, isolation, a recovery runbook | Covers the blast-radius-first framing; no schedule, cadence or target rendering |

**Ideas borrowed** (cited, not copied): the effective tool surface read from a run log (AR's enumeration, SCH's run-log reading) became audit-only question 4; the per-meter cost of a routine (SCH's usage-and-limits section) became checklist areas 1 and 6; the `/schedule` hand-back line comes from SCH.

**Margin re-checked 2026-12-24, unchanged.** LO and BR cover a kill switch per loop, a missed-run catch-up rule and a blast-radius drill. Still no incumbent has: ten control areas with never-pad excusal; an enforcement-gap table per target, thin targets named as thin; one kill-switch verify read per target with the stop order and one-minute absence proof; the zero-signal line and first actionable fire on every emitted schedule; the surface-is-wrong verdict at emit; the regeneration-guard question; terminal conditions read from loaded state, hold-and-announce; the audit-only questions no scanner asks.

**Adopted 2026-10-01 from LO** (idea only, cited, no text or code copied): the heartbeat-staleness check, now a named control in `design-checklist.md` area 7. **Adopted 2026-12-23 from LO** (idea only): a new agent first only reports, area 1.

**Adopted 2026-10-08** (owner-approved estate review; ideas only, restated in our own words, no text or code copied): loop pacing — the cron / dynamic wake / `/loop` pick with interval floor, ceiling and pass cap — from the `ralph-loop` plugin (a Stop hook re-feeds a prompt until a completion phrase or a pass limit) and `loopify` (https://github.com/Aboudjem/loopify, MIT); the long-run objective draft from Trail of Bits' `goal-prompt` skill (https://github.com/trailofbits/skills, CC-BY-SA-4.0), which itself drops non-goals. All three read 2026-12-24. Both now sit in `design-checklist.md` area 1.

**Moved, 2026-10-01 (owner Q3):** the runtime security scan, with its data-flow diagram and probe plan (audit P1-14, P2-2), is gatewarden's `scan`; this skill keeps two spec questions from it (audit-only questions 6 and 7). **Out of scope by choice:** runtime enforcement (the platform's), prompt hardening (promptwright's), compliance grading.

### Re-checking

`rigwright refresh` re-verifies `references/agent-platforms.md` and restamps that file only. This register is re-checked on its own 90-day stamp: re-read each incumbent's page, update the Covers and Verdict cells, and restamp the line above.
