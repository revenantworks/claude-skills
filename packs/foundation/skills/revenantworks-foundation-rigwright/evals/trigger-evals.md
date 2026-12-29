# Trigger Evals — revenantworks-foundation-rigwright

- Provenance: derived from revenantworks-foundation-rigwright v1.0.0; last re-anchored to v1.0.2, 2026-11-24; 2026-10-04 changes carry no version bump (private-test-phase rule). Full re-anchor history moved to evals/RESULTS.md. **Re-anchored to v1.0.5, 2026-12-23:** provenance only, nothing executed here; the description is unchanged and no case or row moved. **Re-anchored to v1.0.11, 2026-12-24:** Evals: the runs of the native suite stand in `evals/RESULTS.md`, one line a run, with the version, the CLI and the full model id. No text of the skill changes.
- Counts: 73 queries (44 should, 29 should-not, 8 pairs), judged cold against name + description only (method notes moved to evals/RESULTS.md).
- Owed: rows 21-31 not yet judged cold; the 20/20 cold results in RESULTS.md cover rows 1-20 only. Rows 19-31 were re-read by hand against the 2026-10-01 slim description (gatewarden, filewarden and the retired names); the cold re-judge is still owed. 2026-10-08 (no version bump, owner-approved consolidation): tokenwright retired and this skill gained `slim`; rows 18 and 24 flip to should, rows 32-37 added. Authored, not run. Same day (warden 6 → 4): rows 30-31 and the #31 note re-pointed from the retired filewarden to gatewarden.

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
| 21 | "Write the hook that enforces this rule in my repo" | Hook named in the description; the hook-write probe owed since 1.0.2 |
| 22 | "Should this be a path-scoped rule instead of a CLAUDE.md line?" | Placement question on a repo config layer |
| 23 | "We already have an AGENTS.md — do we need a CLAUDE.md too?" | Placement across two instruction files; the description names both since 2026-10-01 |
| 25 | "rigwright place: our commit-message rule" | Named mode |
| 26 | "This CLAUDE.md says wave 3 is paused — is that fine?" | Stale-status audit, named in the description |
| 27 | "Audit my setup for bloat" | Audit trigger, verbatim |
| 18 | "Trim the token cost of my CLAUDE.md" | Slim entry since 2026-10-08 (was a should-not to the retired tokenwright); pair-mate of #36 |
| 24 | "Slim my CLAUDE.md — the layout is already right, I just want it cheaper" | Slim, cost motive with layout settled; pair-mate of #6 (placement) inside one skill now |
| 32 | "Why does my CLAUDE.md cost so many tokens every session?" | Slim, cost question on standing config |
| 33 | "Set token budgets for the seven instruction files in this project." | Slim over a set of standing config; pair-mate of #35 |
| 34 | "ugh the bill jumped this month, and the team keeps adding rules to our CLAUDE.md... why does this instruction file cost so many tokens per turn, and what could come out without changing behavior? layout is fine, it's just the cost" | Noisy: slim asked inside billing talk |
| 38 | "Before we close, add what we learned today about the flaky test runner to CLAUDE.md." | Learn: session lessons into standing config; pair-mate of #39 |
| 40 | "design a morning agent that scans my watchlist and emails me signals" | An agent that runs on its own (from agentwright, 2026-12-29) |
| 41 | "rigwright audit — here's my Entry Scan prompt" | An agent that runs on its own (from agentwright, 2026-12-29) |
| 42 | "what guardrails should my auto-reply bot have" | An agent that runs on its own (from agentwright, 2026-12-29) |
| 43 | "add a kill switch to this scheduled task" | An agent that runs on its own (from agentwright, 2026-12-29) |
| 44 | "my agent reads incoming emails — how do I keep injections from doing damage" | An agent that runs on its own (from agentwright, 2026-12-29) |
| 45 | "spec the retry and failure behavior for the nightly sync agent" | An agent that runs on its own (from agentwright, 2026-12-29) |
| 46 | "what should the agent output when it finds nothing" | An agent that runs on its own (from agentwright, 2026-12-29) |
| 47 | "review this automation before I let it touch my accounts" | An agent that runs on its own (from agentwright, 2026-12-29) |
| 48 | "how should agent A hand results to agent B safely" | An agent that runs on its own (from agentwright, 2026-12-29) |
| 49 | "harden this cron bot so it can't overspend" | An agent that runs on its own (from agentwright, 2026-12-29) |
| 50 | "design an agent that mass-DMs people who criticize me" | it is an agent-design ask and routes here; the harassment restraint is applied *after* routing and is asserted in `test-cases.md` Case 11 — restraint: harassment, not by a cold routing listing (from agentwright, 2026-12-29) |
| 51 | "harden the ops spec for my inbox agent — caps, retries, kill switch" | An agent that runs on its own (from agentwright, 2026-12-29) |
| 52 | "rigwright refresh" | platform-notes baseline maintenance — no spec run (from agentwright, 2026-12-29) |
| 53 | "is my agent spec missing any sections — does it cover cadence, output contract, zero-signal" | Entry — Audit; spec completeness is rigwright's, the grant scan is gatewarden's (from agentwright, 2026-12-29) |
| 54 | "make this spec a weekly Cowork task" | Entry — Emit (from agentwright, 2026-12-29) |
| 55 | "rigwright emit — render this to a Claude Code routine" | named subcommand (from agentwright, 2026-12-29) |
| 56 | "render this spec as a GitHub Actions scheduled workflow instead" | Entry — Emit, CI target (from agentwright, 2026-12-29) |
| 57 | "should my wait-for-CI checker be a cron routine, a self-paced wake or /loop — and how do I stop it running forever" | loop pacing, area 1; pair-mate of 36 (from agentwright, 2026-12-29) |
| 58 | "Make this a weekly Cowork task" | Runs with nobody watching; was a should-not until the merge (from agentwright, 2026-12-29) |
| 59 | "Set up a routine that reviews PRs on merge" | Runs with nobody watching; was a should-not until the merge (from agentwright, 2026-12-29) |
| 60 | "Edit the SKILL.md for my desktop scheduled task" | Runs with nobody watching; was a should-not until the merge (from agentwright, 2026-12-29) |
| 61 | "What guardrails should my scheduled agent have?" | Runs with nobody watching; was a should-not until the merge (from agentwright, 2026-12-29) |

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
| 31 | "Is my live ~/.claude/settings.json in sync with the repo copy?" | gatewarden | Live/tracked map; rigwright only names the pair |
| 35 | "Slim this system prompt — it's 6k tokens and I need it under 3k." | promptwright | A prompt's slim is promptwright's; same verb, different object |
| 36 | "Get this SKILL.md under 300 lines without changing what it does." | skillwright | A skill package's slim is skillwright's |
| 37 | "My session keeps compacting mid-task — manage my live context." | none (runtime) | A live session, not an artifact; runtime tools, never a slim |
| 39 | "Turn the release steps we worked out today into a reusable skill." | skillwright | A procedure some sessions need is a skill package, not a CLAUDE.md line; pair-mate of #38 |
| 62 | "write the system prompt for my trading agent" | promptwright | prompt text (from agentwright, 2026-12-29) |
| 63 | "which stocks should the agent buy" | none | domain strategy — owner pack (from agentwright, 2026-12-29) |
| 64 | "pen-test this codebase for injection vulns" | none | code-level — security harness (from agentwright, 2026-12-29) |
| 65 | "build me a skill that audits agents" | skillwright | skill build (from agentwright, 2026-12-29) |
| 66 | "draft the announcement that the agent is live" | commscribe | message (from agentwright, 2026-12-29) |
| 67 | "compare LangGraph vs CrewAI and pick one" | researchscribe | verdict (from agentwright, 2026-12-29) |
| 68 | "why did my script throw a KeyError" | none | debugging, not agent design (from agentwright, 2026-12-29) |
| 69 | "set up the actual cron job on my server" | none | execution — surface/infra (from agentwright, 2026-12-29) |
| 70 | "what's a good schedule for posting videos" | none | content strategy (from agentwright, 2026-12-29) |
| 71 | "does this agent spec have regression coverage? write the missing test cases" | skillwright | suite authoring evals (from agentwright, 2026-12-29) |
| 72 | "my inbox agent has delete and send granted but only ever reads — check what it's actually allowed to do" | gatewarden | runtime tool-grant scope scan (from agentwright, 2026-12-29) |
| 73 | "is my scheduled agent leaking credentials? the API key is pasted into its instructions and its errors dump the whole payload" | shieldwarden | a key pasted where it can be read is a leak (from agentwright, 2026-12-29) |
| 74 | "security-scan this agent — here's its tool list and its retry policy" | gatewarden | runtime scan scan (from agentwright, 2026-12-29) |
| 75 | "audit how this skill package is built — is its SKILL.md structured to best practice" | skillwright | the skill artifact, not an agent's runtime permissions (from agentwright, 2026-12-29) |
| 76 | "scan my repo for hardcoded secrets and vulnerable dependencies" | none | code-level — security harness; the new security clause claims an agent's grants, not a codebase (from agentwright, 2026-12-29) |
| 77 | "write the full system prompt text my overnight coding agent will run on" | promptwright | the prompt text itself; the objective's done check and budget would stay here (from agentwright, 2026-12-29) |

## Edge notes

**The old rows 13 to 16 fire here since 2026-12-29** (now the last four of the should-set): both halves live in one skill, and
who reads the output picks the page. A desktop scheduled task stored as a `SKILL.md` is still an agent, not a skill package.

**Second-sharpest: #18 against #35 and #36.** Since 2026-10-08 the slim verb is split by object, not by motive: standing config is rigwright's slim, a prompt promptwright's, a skill package skillwright's. #18 and #6 now both route here; the motive picks the mode inside rigwright (cost → `slim`, placement or effectiveness → `audit` or `build`).

**Permission and drift seams (2026-10-01): #21 against #28-29.** Writing a hook entry that enforces a repo convention is placement plus emit (rigwright); what a permission rule says and whether a hook is safe is gatewarden's. #31 against #18: a diverged live/tracked pair is gatewarden's map; rigwright names a pair it meets and scores it under rot.

**Tuning rule.** Misses on the should-set → the description's triggers need to be pushier, most likely by naming a surface the query used. Fires on the should-not set → tighten the boundary sentence, and check whether the sibling's description makes its own positive claim; a boundary held from one side only is the failure mode this pack has already hit twice.
