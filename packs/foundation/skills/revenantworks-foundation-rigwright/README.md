# rigwright

You wrote a rule for your AI and it still ignores it. Often the rule is fine and sits in the wrong place. rigwright tells
you where each rule belongs, writes the file, and plans the limits and the off switch for an agent that works while you are
away.

<!-- steps:begin (tools/build.py) -->
## Install

**In Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which of them you use):

```
npx skills add revenantworks/agent-skills --skill revenantworks-foundation-rigwright -g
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

## Start

| Say | You get |
|---|---|
| "Where should this rule live?" | one place and the reason, nothing else |
| `rigwright build` | the finished rules file, folder layout or project instructions, after one question |
| `rigwright audit` | five scores and a list of exact changes to pick from |
| `rigwright learn` | what this session taught, each lesson in its place, as one diff per file |
| `rigwright slim` | a shorter file with every rule kept |
| `rigwright agent` | limits, off switch, timing, retries and output for a bot or schedule, or a check of one you have |
| `rigwright emit` | that design as a definition to paste into your scheduler, with a list of what it cannot enforce |
| `rigwright refresh` | file names, limits and schedulers checked against the companies' own pages |

## Example

> **You:** My AI keeps committing without running the tests. The rule is in AGENTS.md. Where should it live?
>
> **rigwright:** In a hook. A rule in AGENTS.md is followed most of the time, and this one has failed more than once. A hook that
> runs before `git commit` can refuse it every time. Keep one line in AGENTS.md that names the test command, so the AI knows
> what to run. If the tests take ten minutes, check before the push instead. gatewarden checks a hook before you install it.

## What it needs

- Any AI tool that reads skills. It knows the file names and limits of Claude Code, Codex, Antigravity and Grok Build.
- Your rules files, or their text pasted into the chat. Without file access you get blocks to paste.
- Web access only for `refresh`.

It has no scripts.

## What it will not do

- Start, schedule or turn on an agent. You do that.
- Commit, or install a hook or permission file.
- Change anything during an audit.
- Write permission rules or judge a hook's safety (gatewarden), write prompts (promptwright) or build skills (skillwright).
- Promise that a rule written as text is always followed.
