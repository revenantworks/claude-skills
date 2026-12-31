# gatewarden

You wrote a rule that blocks `git push`. Your AI tool can still run `git -C . push`, or the same push
through PowerShell. gatewarden finds rules like that, shows which rule decides any command, and writes the
repaired settings file for you to install.

<!-- steps:begin (tools/build.py) -->
## Install

**In Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which of them you use):

```
npx skills add revenantworks/agent-skills --skill revenantworks-warden-gatewarden -g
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

## Start it

Ask in your own words: "audit my permissions", "why could it run git push when I denied it", "why do I get so many
approval prompts", "is this hook safe". Or say `gatewarden` and one of these words:

| Say | You get |
|---|---|
| `audit` | every rule and hook, and the ones that do not hold |
| `harden` | the repaired settings file, and one command to put it in place |
| `explain` | which rule decides one command |
| `friction` | where the approval prompts come from, and which you can safely lose |
| `scan` | what an agent that runs by itself is allowed to do |
| `hooks` | four optional guards: pushes, call caps, private names, lost work |
| `footprint` | the folders the tool really touched, against what you granted |

## Example

Your settings on Windows deny `Bash(git push *)`. You say "audit my permissions" and get:

- `ps-mirror-missing`: the same push through PowerShell is not blocked.
- `abs-path-escape`: `git -C . push` is not blocked.

Then you say "harden it". You get `settings.hardened.json` with the PowerShell rule added, one copy command, and
the push gate named as the way to stop the second one. It does that once you switch it on.

## What it needs

Python 3.9 or later, and git for the push check. The scripts read Claude Code's settings and session records.
For Codex, Antigravity and Grok Build it reads the rules you paste, by hand, and says so. The hooks are for
Claude Code. The push check and the local CI stamp are plain commands that work with any tool.

## What it will not do

- Change a live settings file, or install or run a hook. You copy the file.
- Stop you. The hooks bind the AI tool, not your own terminal.
- Promise a wall. A command rule can be got round. It tells you how.
- Block an ordinary push from day one. The push check only logs until you switch it on. Refused at once:
  force, delete, mirror, `--all` and `--tags` pushes, a push it cannot read, and one to a public repository whose own
  `pre-push` check fails or is missing.
- Judge whether to install a tool (trustwarden), or look for leaked keys (shieldwarden).

Apache-2.0. Sources are in `SOURCES.md`, test runs in `evals/RESULTS.md`.
