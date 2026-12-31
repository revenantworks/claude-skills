# Trigger tests: promptwright

- Provenance: written for revenantworks-foundation-promptwright; last re-anchored to v2.0.0, 2026-12-31, and changed on 2026-12-29 with the new description. Nobody has judged these rows against the new description.
- Counts: 50 queries (20 should, 30 should-not, 14 pairs).

How to use: give a fresh judge only the names and descriptions of all installed skills and the queries, without the last two columns. Ask which skill, if any, it would open.

| # | Query | Should trigger? | Why |
|---|---|---|---|
| 1 | "Write me a prompt that turns meeting notes into action items." | yes | a new prompt |
| 2 | "Can you improve this prompt? It keeps ignoring the word limit." | yes | a prompt that misbehaves |
| 3 | "promptwright" | yes | the name |
| 4 | "I need a system prompt for a customer-support bot." | yes | a system prompt |
| 5 | "Why isn't my prompt returning valid JSON?" | yes | finding the fault in a prompt |
| 6 | "Rewrite this meta-prompt so it works on GPT instead of Claude." | yes | improving for another model |
| 7 | "Give me a prompt template for writing cold emails." | yes | a template |
| 8 | "Which model should I run this extraction prompt on?" | yes | a model for a prompt |
| 9 | "Turn this rough idea into a proper prompt: summarize legal docs for clients." | yes | a rough idea |
| 10 | "Which model should our team's OpenAI account use for sorting invoices?" | yes | a model for a task, any company |
| 11 | "What's the capital of France?" | no | a fact |
| 12 | "Summarize this article for me." | no | wants the summary, not a prompt |
| 13 | "Write a birthday poem for my mom." | no | wants the poem |
| 14 | "Explain how transformers work." | no | an explanation |
| 15 | "Debug this Python function." | no | code |
| 16 | "Compare the three leading AI assistants for my team, with sources." | no | researchscribe |
| 17 | "Book me a flight to Denver." | no | unrelated |
| 18 | "Translate this paragraph into Spanish." | no | a direct task |
| 19 | "Draft an email to my landlord about a repair." | no | wants the email |
| 20 | "Which model does the Claude mobile app use by default?" | no | a fact about a product |
| 21 | "Build me a skill that reviews pull requests." | no | skillwright |
| 22 | "Audit this SKILL.md against best practices." | no | skillwright |
| 23 | "Write the test cases for my release-notes skill." | no | skillwright |
| 24 | "Write a prompt that grades essays, and include a short eval rubric with it." | yes | a prompt with its checks |
| 25 | "Which model should I use for triaging ~500 support emails a day?" | yes | a model for a live task |
| 26 | "Use CO-STAR to write me a prompt for our launch email." | yes | a named framework |
| 27 | "Red-team this prompt: could a model follow it exactly and still miss the point?" | yes | the hostile read |
| 28 | "Quick one: a prompt that turns a list of URLs into a markdown table." | yes | a small prompt |
| 29 | "What does CO-STAR stand for?" | no | a fact |
| 30 | "Red-team my nightly scan agent's tool permissions and add a kill switch." | no | an agent's rights: rigwright, gatewarden |
| 31 | "Here's the build plan for the importer. Assign each subtask a model tier so the routine steps stop running on the flagship." | no | a whole plan: dispatchwright |
| 32 | "Mid-project we've added a data-migration subtask. What tier should that one run at?" | yes | one live task |
| 33 | "Break this project into subtasks for me." | no | planning |
| 34 | "Set up a .claude/agents roster: a haiku scout, a sonnet executor, an opus architect." | no | rigwright |
| 35 | "Grill me on what I want before anything gets built." | no | handoffwright |
| 36 | "Grill me on this before you write the prompt. I don't want you guessing at the output format." | no | the interview is handoffwright's |
| 37 | "Grill my nightly backup agent on what it's allowed to delete." | no | gatewarden |
| 38 | "Interview me about my product and then write the launch copy." | no | wants the copy |
| 39 | "Give me a prompt to hand off to a fresh session to do this work later." | no | handoffwright |
| 40 | "Write the handoff and commit it before I close this out." | no | handoffwright |
| 41 | "Optimize this classification prompt against these six labelled test cases and keep whichever version passes most." | yes | Optimize |
| 42 | "Which of the models I have installed in LM Studio should run this summarization prompt?" | no | installed local models: no skill here |
| 43 | "Tier the eight units in my dispatch run before the fan-out launches." | no | dispatchwright |
| 44 | "promptwright slim: this system prompt is about 3,000 tokens and goes out on every request; get it under 1,500 without changing what it does." | yes | Slim by name |
| 45 | "This system prompt costs too many tokens per call. Cut its token count without changing its behavior at all." | yes | Slim by its purpose |
| 46 | "Would caching this 400-token prompt pay off, and what does it cost per call?" | yes | the cost of a prompt |
| 47 | "Get this SKILL.md under 300 lines without changing what it does." | no | skillwright |
| 48 | "My CLAUDE.md costs too much per session. Slim it, but keep every rule." | no | rigwright |
| 49 | "Shorten this email to a client to three sentences." | no | commscribe |
| 50 | "Check these five claims in my article and give me a source for each." | no | researchscribe |

**Pairs** (nearly the same words, different answers): 1 and 12 · 4 and 21 · 5 and 15 · 6 and 22 · 7 and 19 · 8 and 42 · 10 and 20 · 24 and 23 · 25 and 16 · 26 and 29 · 27 and 30 · 32 and 31 · 44 and 47 · 45 and 48.

**Watch:** 27 and 30 share "red-team"; 32 and 31 share "tier". What the words apply to decides: a prompt or one task is ours, an agent's rights or a whole plan is not.
