# promptwright

promptwright turns a rough idea, or a prompt that misbehaves, into one you can paste and use. Before it hands the prompt over, it reads every line the way a lazy model would, finds the ones that can be obeyed and still give you junk, and fixes them. It can also make a long prompt cheaper without losing a rule, test it on your own examples, and tell you which model is good enough to run it.

<!-- steps:begin (tools/build.py) -->
## Install

**In Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which of them you use):

```
npx skills add revenantworks/agent-skills --skill revenantworks-foundation-promptwright -g
```

Leave out `-g` to install it for one project only. `npx skills` is an open-source tool by Vercel. It sends anonymous
usage data unless the environment variable `DISABLE_TELEMETRY` is set to `1`.

**In Claude Code, with the rest of its pack:**

```
/plugin marketplace add revenantworks/agent-skills
/plugin install foundation@revenantworks
```

**By hand, and in LM Studio:** copy this folder to `~/.claude/skills/` for Claude Code, `~/.lmstudio/skills/` for LM Studio, or
`~/.agents/skills/` for the others. In LM Studio, type `@` and the skill's name to open it yourself.

Pick one way. A skill that is installed twice is listed twice.
<!-- steps:end -->

## How to start it

Ask in your own words: "write a system prompt for a support bot", "why does this prompt ignore the word limit?", "which model should sort these emails?".

Or start it by name. In Claude Code, Antigravity and Grok Build type `/revenantworks-foundation-promptwright`. In Codex type `$revenantworks-foundation-promptwright`. Add what you want:

| Say | You get |
|---|---|
| a rough idea or an old prompt | a finished prompt, with every guess listed |
| `red-team this` | each weak line, and the junk it would allow |
| `optimize` and a few test cases | the wording that passes the most cases |
| `slim` | a shorter prompt, with token counts before and after |
| `model` and a task | one model tier, and what would change the choice |

## An example

You: "Fix this: *Summarize in 3 bullets. Be thorough.*"

promptwright: "Three long paragraphs with bullet marks would obey that, and nobody can say what 'thorough' means." It gives you this instead:

```
Summarize the report below in three bullets of 12 to 20 words. Each bullet carries
a different finding. If there are fewer than three, write fewer.

<report>{{report}}</report>
```

With it come two lines on what the prompt does, a suggested model, a list of what changed, and one test to try.

## What it needs

Nothing to install. It is text only, runs no code and writes no files. It searches the web only when a model name on its list is more than 60 days old, or when the prompt needs an outside fact.

## What it will not do

- It does not write a prompt that is meant to deceive people. It offers the honest version.
- It does not call a prompt better because it says so itself. Only runs on your cases show that, and a handful of cases is a hint, not proof.
- Hardening lowers the risk of a hijacked prompt. No wording removes it.
- Its model list covers Anthropic, OpenAI, Google and xAI. What was not checked is marked so.
- It does not build skills (skillwright), plan work across agents (dispatchwright) or compare products (researchscribe).

Sources and credits: [SOURCES.md](SOURCES.md). Tests and what was never run: [evals/RESULTS.md](evals/RESULTS.md). Licence: Apache-2.0.
