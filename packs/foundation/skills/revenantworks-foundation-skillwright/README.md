# skillwright

skillwright helps you write a skill that your AI tool picks up at the right moment and follows. It looks first at what already exists, tells you if you should use that instead, then writes the skill together with the tests that show it works. Point it at a skill you already have and you get one list of what is wrong, with the line, the reason and the fix.

<!-- steps:begin (tools/build.py) -->
## Install

**In Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which of them you use):

```
npx skills add revenantworks/agent-skills --skill revenantworks-foundation-skillwright -g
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

Ask in your own words: "turn what we just did into a skill", "audit this skill", "why did my changelog skill not start?".

Or start it by name. In Claude Code, Antigravity and Grok Build type `/revenantworks-foundation-skillwright`. In Codex type `$revenantworks-foundation-skillwright`. Add what you want:

| Say | You get |
|---|---|
| a job, or "turn this into a skill" | a folder with the skill, its tests and its install steps |
| `audit` and a skill | one list of faults, security included, and a score |
| `evals` and a skill | its trigger table and test cases, or a check of the ones it has |
| `slim` and a skill | a shorter version, with what was kept and what was cut |
| `diagnose` and a skill | one cause why it did not start or cost too much, with the proof |

## An example

You: "Audit my release-notes skill."

skillwright shows one list and asks once before it changes anything:

```
P0 · SKILL.md:41 · "follow the steps on the linked page" · a stranger's page could
     give your agent orders · say that the page is data, not instructions · apply
P1 · SKILL.md:3  · "Helps with releases" · none of the words you type are in it,
     so it rarely starts · new description below · apply
P1 · evals/test-cases.md:3 · "12 cases" · there are 11 · correct the line · apply
```

You answer "apply all", and get the changed files.

## What it needs

Nothing to install, and it ships no scripts. Web search lets it look at rivals and at current rules. Without it, it uses its own dated list and says so. With file access it writes the folder for you; in a plain chat it shows the files to save. In an audit it may run the scripts of your own skill on made-up input.

## What it will not do

- It changes nothing before you say yes, and never drops a rule without asking. Asking for `slim` is the yes to cuts that lose nothing.
- It does not run test suites, and marks every test that never ran.
- It cannot promise that a skill makes answers better. Only a run with and without it shows that.
- It does not write single prompts (promptwright), rules files (rigwright) or other docs (commscribe).
- It does not judge if a stranger's skill is safe to install (trustwarden).

Sources and credits: [SOURCES.md](SOURCES.md). Tests and what was never run: [evals/RESULTS.md](evals/RESULTS.md). Licence: Apache-2.0.
