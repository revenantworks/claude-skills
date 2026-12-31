# revenantworks-foundation-handoffwright

handoffwright makes sure the next person or AI that touches your work does not have to guess. Before a build, it asks you the few questions that matter and
saves your answers in one file. When you stop, it writes where things stand, checks that against git, commits the file and gives you a prompt to paste into the next session.

<!-- steps:begin (tools/build.py) -->
## Install

**In Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which of them you use):

```
npx skills add revenantworks/agent-skills --skill revenantworks-foundation-handoffwright -g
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

| Say | You get |
|---|---|
| "write the handoff", "pause here" | A handoff file: what landed, your decisions, what was tried, the next steps in order. Committed, with a prompt for the next session |
| "give me a prompt to hand off this work" | A brief for work that starts later: starting point, limits, steps, how to check each one |
| `handoffwright now` | The same handoff, given to a fresh agent at once |
| `handoffwright resume` | A check of the repo first, then a short report on how old the handoff is and what changed since. It waits for your go |
| "grill me", "interview me before you build" | One real choice at a time, each with a recommendation, until nothing important is open |
| `handoffwright record` | The decisions of this conversation in one file, no questions asked |
| `handoffwright questionnaire` | Questions for someone else to answer, the most important first |

## Example

You: "Pause here, I continue tomorrow on the laptop."

It fetches, reads git, writes `RESUME.md`, commits only that file, and ends with something like:

```
Work in parser (~/code/parser).

Read RESUME.md first. It is committed at 4f1c2ab on feature/parser,
local only, not pushed.

First task: make tests/test_nested.py pass.
```

It also tells you to push the branch before you open the prompt on the laptop.

## What it needs

git, for the checks and the commit. Without git it still writes the file, marks what it could not check, and says that nothing was committed. It uses the network only for
`git fetch`. It ships no code. Other skills are optional: promptwright picks the model for a brief, dispatchwright keeps the state of a running fan-out, landwright pushes and merges.

## What it will not do

- Push, or commit anything it did not name.
- Call a step done because a report says so.
- Start an interview nobody asked for, or build the thing it asked about.
- Write a secret into a file, or set up its own trigger.

Sources are in `SOURCES.md`, test runs in `evals/RESULTS.md`, changes in `CHANGELOG.md`. Licence: Apache-2.0.
