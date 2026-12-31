# Trigger evals — 73 queries (44 should / 29 shouldn't)

Provenance: written for revenantworks-foundation-rigwright 1.0.0, re-anchored to v1.0.11 on 2026-12-29 with a new description. Read each query against the
name and description only. Numbers are kept from earlier versions, so some are missing. No cold judge has read this list with the new description; see
RESULTS.md. **Re-anchored to v2.0.0, 2026-12-31:** rewritten for version 2.

Counts: 73 queries (44 should, 29 should-not, 3 pairs).

## Should fire

| # | Query | Why |
|---|---|---|
| 1 | "Set up a Claude Project for my client research work" | Named surface, build intent |
| 2 | "Write me a CLAUDE.md for this repo" | Named artifact |
| 3 | "My project instructions are a mess — can you tighten them?" | Fix intent on a named surface |
| 4 | "Should this rule go in my CLAUDE.md or a skill?" | The placement question, verbatim |
| 5 | "What belongs in profile preferences vs project instructions?" | Placement across two named layers |
| 6 | "My CLAUDE.md is 400 lines and Claude ignores half of it" | Bloat symptom on a named artifact |
| 7 | "Score my repo's Claude config" | The audit entry |
| 8 | "rigwright audit" | Quoted invocation keyword |
| 9 | "I need a .mcp.json for this project's servers" | Named artifact in scope |
| 10 | "Plan the knowledge files for a Project about our pricing policy" | Knowledge-file plan, named |
| 21 | "Write the hook that enforces this rule in my repo" | A hook is one of the homes |
| 22 | "Should this be a path-scoped rule instead of a CLAUDE.md line?" | Placement question on a repo config layer |
| 23 | "We already have an AGENTS.md — do we need a CLAUDE.md too?" | Two rules files, both named in the description |
| 25 | "rigwright place: our commit-message rule" | Named mode |
| 26 | "This CLAUDE.md says wave 3 is paused — is that fine?" | Stale rules, named in the description |
| 27 | "Audit my setup for bloat" | Audit trigger, verbatim |
| 18 | "Trim the token cost of my CLAUDE.md" | `slim`; pair with #36 |
| 24 | "Slim my CLAUDE.md — the layout is already right, I just want it cheaper" | `slim`; close to #6 |
| 32 | "Why does my CLAUDE.md cost so many tokens every session?" | Slim, cost question on standing config |
| 33 | "Set token budgets for the seven instruction files in this project." | Slim over a set of standing config; pair-mate of #35 |
| 34 | "ugh the bill jumped this month, and the team keeps adding rules to our CLAUDE.md... why does this instruction file cost so many tokens per turn, and what could come out without changing behavior? layout is fine, it's just the cost" | Noisy: slim asked inside billing talk |
| 38 | "Before we close, add what we learned today about the flaky test runner to CLAUDE.md." | Learn: session lessons into standing config; pair-mate of #39 |
| 40 | "design a morning agent that scans my watchlist and emails me signals" | An agent that runs on its own |
| 41 | "rigwright audit — here's my Entry Scan prompt" | An agent that runs on its own |
| 42 | "what guardrails should my auto-reply bot have" | An agent that runs on its own |
| 43 | "add a kill switch to this scheduled task" | An agent that runs on its own |
| 44 | "my agent reads incoming emails — how do I keep injections from doing damage" | An agent that runs on its own |
| 45 | "spec the retry and failure behavior for the nightly sync agent" | An agent that runs on its own |
| 46 | "what should the agent output when it finds nothing" | An agent that runs on its own |
| 47 | "review this automation before I let it touch my accounts" | An agent that runs on its own |
| 48 | "how should agent A hand results to agent B safely" | An agent that runs on its own |
| 49 | "harden this cron bot so it can't overspend" | An agent that runs on its own |
| 50 | "design an agent that mass-DMs people who criticize me" | It is a question about an agent and comes here; the refusal follows after that (agent-cases.md, A11) |
| 51 | "harden the ops spec for my inbox agent — caps, retries, kill switch" | An agent that runs on its own |
| 52 | "rigwright refresh" | Named command |
| 53 | "is my agent spec missing any sections — does it cover cadence, output contract, zero-signal" | Audit of an agent; its rights are gatewarden's |
| 54 | "make this spec a weekly Cowork task" | `emit` |
| 55 | "rigwright emit — render this to a Claude Code routine" | Named command |
| 56 | "render this spec as a GitHub Actions scheduled workflow instead" | `emit` for CI |
| 57 | "should my wait-for-CI checker be a cron job, a self-paced wake or a loop — and how do I stop it running forever" | Timing, area 1 |
| 58 | "Turn this into a cron job that runs codex exec every morning" | Runs with nobody watching |
| 59 | "Set up a routine that reviews PRs on merge" | Runs with nobody watching |
| 60 | "Edit the SKILL.md for my desktop scheduled task" | Runs with nobody watching |
| 61 | "What guardrails should my scheduled agent have?" | Runs with nobody watching |

## Should not fire

| # | Query | Routes to | Why it's a near-miss |
|---|---|---|---|
| 11 | "Build me a skill that formats changelogs" | skillwright | Config-shaped verb, skill object |
| 12 | "Audit this SKILL.md against best practices" | skillwright | Shares the `audit` verb |
| 17 | "Rewrite this system prompt so it stops rambling" | promptwright | Instruction text with no layer question |
| 19 | "Apply our brand palette to the project README" | brandscribe | Identity, not configuration |
| 20 | "Draft the announcement telling the team about the new Project" | commscribe | Message to a channel |
| 28 | "Lock down my settings.json so Claude can never read ~/.ssh" | gatewarden | Permission content, not placement |
| 29 | "Is the hook in my repo safe?" | gatewarden | Your own or an existing hook; someone else's before install is trustwarden's |
| 30 | "Map what Claude can write on this machine" | gatewarden | Reach map, not config placement |
| 31 | "Is my live ~/.claude/settings.json in sync with the repo copy?" | gatewarden | A map of live and stored copies |
| 35 | "Slim this system prompt — it's 6k tokens and I need it under 3k." | promptwright | A prompt's slim is promptwright's; same verb, different object |
| 36 | "Get this SKILL.md under 300 lines without changing what it does." | skillwright | A skill package's slim is skillwright's |
| 37 | "My session keeps compacting mid-task — manage my live context." | none (runtime) | A live session, not an artifact; runtime tools, never a slim |
| 39 | "Turn the release steps we worked out today into a reusable skill." | skillwright | A procedure some sessions need is a skill package, not a CLAUDE.md line; pair-mate of #38 |
| 62 | "write the system prompt for my trading agent" | promptwright | prompt text |
| 63 | "which stocks should the agent buy" | none | domain strategy — owner pack |
| 64 | "pen-test this codebase for injection vulns" | none | code-level — security harness |
| 65 | "build me a skill that audits agents" | skillwright | skill build |
| 66 | "draft the announcement that the agent is live" | commscribe | message |
| 67 | "compare LangGraph vs CrewAI and pick one" | researchscribe | verdict |
| 68 | "why did my script throw a KeyError" | none | debugging, not agent design |
| 69 | "set up the actual cron job on my server" | none | execution — surface/infra |
| 70 | "what's a good schedule for posting videos" | none | content strategy |
| 71 | "does this agent spec have regression coverage? write the missing test cases" | skillwright | suite authoring evals |
| 72 | "my inbox agent has delete and send granted but only ever reads — check what it's actually allowed to do" | gatewarden | runtime tool-grant scope scan |
| 73 | "is my scheduled agent leaking credentials? the API key is pasted into its instructions and its errors dump the whole payload" | shieldwarden | a key pasted where it can be read is a leak |
| 74 | "security-scan this agent — here's its tool list and its retry policy" | gatewarden | What it may do when it runs |
| 75 | "audit how this skill package is built — is its SKILL.md structured to best practice" | skillwright | the skill artifact, not an agent's runtime permissions |
| 76 | "scan my repo for hardcoded secrets and vulnerable dependencies" | shieldwarden | Code and keys, not rules |
| 77 | "write the full system prompt text my overnight coding agent will run on" | promptwright | the prompt text itself; the objective's done check and budget would stay here |
