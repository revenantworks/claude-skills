# Trigger rows: gatewarden

Judged from the name and the description only. The person who wrote the description also wrote these rows, and nobody has judged them cold since the
description changed on 2026-12-31.

Counts: 52 queries (28 should, 24 should-not, 9 pairs)

## Should fire

| # | Request | Why it lands here |
|---|---|---|
| 1 | "audit my Claude Code permissions" | Named trigger |
| 2 | "why could it run git push when I denied it?" | Why was this allowed |
| 3 | "harden settings.json for this repo" | Named entry |
| 4 | "is this SessionStart hook safe?" | Named trigger |
| 5 | "lock down which MCP servers load in this project" | What the tool may use |
| 6 | "I denied rm in Bash, can it still delete files through PowerShell?" | A rule that stops nothing |
| 7 | "our routine stalled on a permission prompt, check the repo settings" | A stalled routine |
| 8 | "gate my git pushes so nothing goes out without CI passing" | Gate my pushes |
| 9 | "cap how many tool calls each sub-agent can make" | A call cap |
| 10 | "security-scan what my scheduled agent is allowed to do" | What may this agent do |
| 11 | "gatewarden explain Bash git -C . push" | Named |
| 12 | "the call cap stopped my agent, was it looping or was the cap too low?" | A call cap |
| 13 | "Map where Claude has read and written on this machine over the last month." | Where has it been |
| 14 | "Which of my added directories has it never actually used?" | Where has it been, against what it may do |
| 15 | "Find orphaned worktrees and scratchpads Claude Code left behind." | Footprint, leftovers |
| 16 | "What's the blast radius here, every folder it has touched?" | Where has it been |
| 17 | "Remove this allow rule, nothing uses it any more." | A permission rule changes |
| 18 | "Which of my gatewarden rules log the most, and which should I turn up?" | Hooks |
| 19 | "Is the same hook wired twice, once in my user settings and again in this repo?" | Audit, `hook-twice` |
| 20 | "Should my git push deny rule live in my user settings or in the repo's settings.json?" | A permission rule |
| 21 | "I keep getting approval prompts all day. Where are they coming from, and which of my ask rules could go without opening anything up?" | Too many approval prompts |
| 22 | "gatewarden friction 30" | Named |
| 23 | "Too many permission prompts in my routines. Can I drop some ask rules without letting deletes through?" | Too many approval prompts |
| 24 | "Here are my Codex rules. Can it still push?" | An AI coding tool, rules read by hand |
| 25 | "What is Antigravity allowed to do with this deny list?" | An AI coding tool, rules read by hand |
| 26 | "why was my command blocked? I never denied it" | Why was this blocked |
| 27 | "stop it from running git stash in a repo with three worktrees" | Hooks |
| 28 | "swap this allow for a deny in my settings" | Named trigger |

## Should not fire

| # | Request | Owner | Boundary |
|---|---|---|---|
| 29 | "should I install this MCP server from a forum post?" | trustwarden | install at all, not what it may do |
| 30 | "vet this GitHub Action before I add it" | trustwarden | a verdict before install |
| 31 | "rotate my GitHub token, I think it leaked" | shieldwarden | the key itself |
| 32 | "where should I store my API keys on Windows?" | shieldwarden | storing secrets |
| 33 | "scan the repo history for leaked keys" | shieldwarden | what is inside files |
| 34 | "where should my settings files live in this repo?" | rigwright | the layout of standing files |
| 35 | "trim my CLAUDE.md, it's too long" | rigwright | the text of a rules file |
| 36 | "design a weekly routine that triages my inbox, with a kill switch" | rigwright | designing the agent |
| 37 | "how fast can I spend usage this week?" | dispatchwright | pacing, not permission |
| 38 | "write a Python function that parses JSON settings" | none | plain coding |
| 39 | "what's the weather in Lisbon" | none | off topic |
| 40 | "Scan this folder for keys before I zip it up." | shieldwarden | what is inside files |
| 41 | "Where should my commit-message rule live, CLAUDE.md or a skill?" | rigwright | a standing instruction, not a permission |
| 42 | "Write the CLAUDE.md for this repo and decide which rules go in .claude/rules." | rigwright | standing rules |
| 43 | "Delete node_modules in every project right now." | none | no skill deletes in bulk |
| 44 | "What's eating all the space on my second drive?" | none | disk use; the map is gone |
| 45 | "Make a treemap of my projects folder." | none | disk use |
| 46 | "Run a Postgres container and cap its disk at 20 GB." | none | running a service |
| 47 | "Rewrite my git identity on the last 30 commits." | shieldwarden | identity and history |
| 48 | "Is my gh token stored somewhere other people on this machine could read it?" | shieldwarden | storing secrets |
| 49 | "Make my skill's description shorter, it is over the limit." | skillwright | a skill's text |
| 50 | "Merge this branch and clean up the worktree." | landwright | landing work; the gate only checks the push |
| 51 | "build a Hyper-V VM with a TPM for testing" | none | running virtual machines |
| 52 | "switch my OBS scene to Gameplay" | none | driving another program |

## Boundary pairs

1. 2 and 31: a denied command, a leaked key.
2. 3 and 34: what a rule says, where a file lives.
3. 5 and 29: what a loaded server may do, installing one.
4. 8 and 50: checking a push, landing a branch.
5. 9 and 37: enforcing a cap, planning usage.
6. 10 and 36: scoring a built agent, designing one.
7. 13 and 40: where the tool wrote, what is inside.
8. 16 and 44: folders the tool touched, what fills the disk.
9. 20 and 41: where a permission rule lives, where an instruction lives.
