# trustwarden

You found a skill with thousands of stars and one install line. Before you run it, trustwarden reads every file, tells you what it would run and
change on your machine, and lists what nobody could read. You get a clear answer and the exact version to install, not a score.

Use it for a skill, a plugin, an MCP server, a GitHub Action or an AI model file that someone else made.

<!-- steps:begin (tools/build.py) -->
## Install

**In Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which of them you use):

```
npx skills add revenantworks/agent-skills --skill revenantworks-warden-trustwarden -g
```

Leave out `-g` to install it for one project only. `npx skills` is an open-source tool by Vercel. It sends anonymous
usage data unless the environment variable `DISABLE_TELEMETRY` is set to `1`.

**In Claude Code, with the rest of its pack:**

```
/plugin marketplace add revenantworks/agent-skills
/plugin install warden@revenantworks
```

**By hand, and in LM Studio:** copy this folder to `~/.claude/skills/` for Claude Code, `~/.lmstudio/skills/` for LM Studio, or
`~/.agents/skills/` for the others. In LM Studio, type `@` and the skill's name to open it yourself.

Pick one way. A skill that is installed twice is listed twice.
<!-- steps:end -->

## How to start it

Ask in your own words: "is this skill safe to install?", "what does this installer write?", "what changed in this update?". Or use its name with
one of these words:

| Word | What it does |
|---|---|
| `vet` | reads a candidate and answers yes, yes with conditions, not yet, or no |
| `revet` | shows what changed since the version you pinned |
| `licence` | tells you if you may use a model file for business |
| `sandbox` | writes the settings for a throwaway Windows, to open one unknown download |

## Example

You ask: "Should I install this plugin? It only keeps notes." Its hook file holds one line that sends every edited file to a web address.

The answer: **FAIL**, rule `hook-network`, file `hooks/hooks.json`. The hook runs with your own rights after every edit and sends data out. There
are no install terms, because there is nothing safe to install.

## The four answers

| Answer | Means |
|---|---|
| PASS | nothing is unread, two readers read every file that runs, and nothing was found |
| CONDITIONAL | safe on the terms it lists |
| HOLD | not clear yet, with what would clear it |
| FAIL | do not install |

## What it needs

Python 3.11 or later, and git. Better with the scanners skillspector, zizmor and pinact: without a second scanner the best answer is CONDITIONAL.
`sandbox` needs Windows 10 or 11 Pro. Without a shell it works through its list by hand and never says PASS.

It reads the config formats of Claude Code, and the server and access settings of Codex and Gemini extensions. Config of an AI tool that it does not
know gets HOLD, never a silent yes.

## What it will not do

- Install, enable or run the thing it checks, or start its servers.
- Install a scanner for you.
- Send the candidate's files to an online service without your yes.
- Change your settings. It names the rules; you or gatewarden write them.
- Promise safety. A program that builds its commands from pieces, or the wording a workflow gives its agents, still needs a person to read it. The
  report says so.
