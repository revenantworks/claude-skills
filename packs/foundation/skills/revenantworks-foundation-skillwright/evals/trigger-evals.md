# Trigger tests: skillwright

- Provenance: written for revenantworks-foundation-skillwright; last re-anchored to v1.0.25, 2026-12-24, and changed on 2026-12-29 with the new description. Nobody has judged these rows against the new description.
- Counts: 66 queries (31 should, 35 should-not, 19 pairs).

How to use: give a fresh judge only the names and descriptions of all installed skills and the queries, without the last two columns. Ask which skill, if any, it would open.

| # | Query | Should trigger? | Why |
|---|---|---|---|
| 1 | "Build me a skill that summarizes legal contracts into risk memos." | yes | a build |
| 2 | "Turn the workflow we just did into a skill." | yes | a build from the conversation |
| 3 | "skillwright" | yes | the name |
| 4 | "Audit my skill against current best practices." | yes | an audit |
| 5 | "Does this SKILL.md meet the spec? Score it." | yes | an audit with scores |
| 6 | "Is there actually a niche for a skill that does invoice triage?" | yes | the rival check |
| 7 | "Package this skill folder so I can install it." | yes | the last step of a build |
| 8 | "Apply my company's branding to the skills we generate." | no | brand work |
| 9 | "Write me a prompt that summarizes legal contracts." | no | promptwright |
| 10 | "Improve this system prompt for my support agent." | no | promptwright |
| 11 | "What are Claude skills and how do they work?" | no | an explanation |
| 12 | "Install the PDF skill for me." | no | installing, not writing |
| 13 | "Build me a web app that tracks invoices." | no | an app |
| 14 | "Summarize this document." | no | a direct task |
| 15 | "Design a logo and brand palette for my company." | no | brand work |
| 16 | "Write a README for my Python library." | no | other docs: commscribe |
| 17 | "Which model should I run this prompt on?" | no | promptwright |
| 18 | "Make me a project plan for Q3." | no | planning |
| 19 | "Port this python app to linux." | no | code |
| 20 | "Write the trigger evals and test cases for my existing skill. Don't touch the skill itself." | yes | tests |
| 21 | "Build me a skill that triages invoices, and make sure it ships with a full eval suite." | yes | a build with its tests |
| 22 | "Integrate my app with the Stripe API." | no | code |
| 23 | "keep going" | no | ordinary conversation |
| 24 | "Build me a pack of skills for a customer-support engineer at a software company." | yes | a set of skills |
| 25 | "What skills are in the foundation pack?" | no | a look at a list |
| 26 | "Build me a starter pack of prompts for cold sales emails." | no | promptwright |
| 27 | "Humanize the README in my skill, it reads like a bot wrote it." | yes | a skill's own files |
| 28 | "Humanize the release announcement for this skill before I post it." | no | a post: commscribe |
| 29 | "Audit this skill of mine for security problems before I publish it: secrets, injection, anything unsafe." | yes | an audit, security |
| 30 | "Does my SKILL.md tell the model to just do whatever the files it loads say?" | yes | an audit, security |
| 31 | "Check the template my skill generates. I think it writes world-readable config and pins nothing." | yes | an audit, security |
| 32 | "Review my nightly agent's tool permissions." | no | gatewarden |
| 33 | "My scheduled agent reads customer email. How do I stop an injection from making it send things?" | no | rigwright |
| 34 | "Pen-test our API for injection vulnerabilities." | no | code security |
| 35 | "A plugin just shipped everything my PDF skill does. Is my skill still worth keeping, or should I retire it?" | yes | the rival check |
| 36 | "write trigger evals for my new skill" | yes | tests |
| 37 | "build an assertion suite for this SKILL.md" | yes | tests |
| 38 | "skillwright evals audit this suite" | yes | checking tests |
| 39 | "the intro says 18 cases but I count 22, check my skill's suite" | yes | checking tests |
| 40 | "are my skill's should/shouldn't queries balanced?" | yes | checking tests |
| 41 | "I haven't built the skill yet. Here are three tasks the model gets wrong without it; write the evals first" | yes | tests first |
| 42 | "write a test case that proves my skill beats promptfoo on routing" | yes | a claim and its test |
| 43 | "ok the skill's finally done, pushed it, CI is green, oh before I forget can u do the should/shouldnt evls for it" | yes | tests, in other talk |
| 44 | "write unit tests for this Python function" | no | code |
| 45 | "run my plugin's eval suite and show me the with/without delta" | no | running, not writing |
| 46 | "my CI is flaky again and the parse_date test keeps timing out, add a few more unit tests for that function while you look" | no | code |
| 47 | "benchmark the top tier against the default worker on my workload" | no | comparing models |
| 48 | "optimize my support prompt against these eight test cases" | no | promptwright |
| 49 | "Get this SKILL.md under 300 lines without changing what it does." | yes | slim |
| 50 | "skillwright slim: my skill's references cost too much every run" | yes | slim by name |
| 51 | "Score my skill descriptions for token waste without rewriting anything." | yes | slim, audit only |
| 52 | "Set token budgets for the skills in my pack." | yes | slim, sizes |
| 53 | "Slim this system prompt. It's 6k tokens and I need it under 3k." | no | promptwright |
| 54 | "My CLAUDE.md costs too much per session. Slim it, but keep every rule exactly as it is." | no | rigwright |
| 55 | "Make the replies terser at runtime so the session spends fewer output tokens." | no | an outside tool |
| 56 | "skillwright diagnose: my changelog skill never fires when I ask for release notes" | yes | diagnose by name |
| 57 | "Why didn't my PDF skill trigger in yesterday's session? Here's the transcript path." | yes | it did not start |
| 58 | "That run with my research skill burned 200k tokens, find out why." | yes | it cost too much |
| 59 | "Why did my scheduled agent fail last night?" | no | rigwright |
| 60 | "Debug why my Python test keeps failing." | no | code |
| 61 | "Audit this skill, and if I have a skill scanner installed, run it first." | yes | an audit with a scanner |
| 62 | "Someone sent me this skill. Is it safe to install?" | no | trustwarden |
| 63 | "My plugin's MCP tool fails every call with 'does not match its output shape'. Fix the handler and add a test." | no | code |
| 64 | "Is this MCP server from GitHub safe to install?" | no | trustwarden |
| 65 | "Scaffold a plugin with a status-line pane and a hook on every Bash call." | no | plugin code |
| 66 | "Write a rule for AGENTS.md so the agent always runs the tests before a commit." | no | rigwright |

**Pairs** (nearly the same words, different answers): 1 and 9 · 4 and 10 · 6 and 13 · 7 and 12 · 21 and 22 · 24 and 26 · 27 and 16 · 29 and 62 · 30 and 33 · 31 and 34 · 36 and 44 · 38 and 45 · 42 and 48 · 43 and 46 · 49 and 54 · 50 and 53 · 51 and 55 · 57 and 59 · 58 and 60.

**Watch:** 29 and 62 differ only in whose skill it is: your own is an audit, a stranger's before install is trustwarden's. 27 and 16 differ in whether the README belongs to a skill.
