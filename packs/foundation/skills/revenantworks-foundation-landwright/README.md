# revenantworks-foundation-landwright

landwright takes work you have committed and gets it onto main, step by step. It tests the exact commit on your machine, opens the pull request, reads every
check, merges, and then reads the run on main, because a merge is not proof. It stops and asks you before anything public or hard to undo.

<!-- steps:begin (tools/build.py) -->
## Install

**In Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which of them you use):

```
npx skills add revenantworks/agent-skills --skill revenantworks-foundation-landwright -g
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
| "land it", "get this merged" | The whole way: local test run, push of the branch, pull request, checks, merge, the run on main |
| `landwright check` | What would land and what would stop it. It reads GitHub and changes nothing there |
| `landwright read` | The run on main for a pull request or commit, row by row |
| "why is CI so slow", `landwright ci` | How long each step takes, and cuts ranked by seconds saved. No test is dropped |
| "why is this check red", `landwright cause` | The one cause, proved. A fix only if you ask for one |
| "tag a release" | A tag and a draft release, after your yes to each |

## Example

You: "The parser work is committed on feature/parser. Land it."

The end of its report:

```
Landed: 3 commits (4f1c2ab..9d03e71) from feature/parser, merge commit 77ab012
Local run: green. lint 12 s, tests 3 min 40 s. Nothing left out
Pull request 41: merge commit; checks lint pass, tests pass
Run on main: 118 tests, success
Waiting for you: nothing
```

## What it needs

git, and the GitHub command line tool `gh`, signed in. Without `gh` it stops after the push and says what is left to do. It ships no code. gatewarden is optional: it records that the exact commit was
tested, and refuses a push you did not announce. Without it, landwright writes both in its report.

## What it will not do

- Force-push, or print a command that does.
- Merge with a red or unfinished check, over a reviewer's objection, or onto a red main.
- Push a public repo, delete a branch, tag, release or change CI without your yes.
- Make a check green by dropping or loosening a test.
- Check a Godot addon before a release: that is godotsmith. Release notes are commscribe's.

Sources are in `SOURCES.md`, test runs in `evals/RESULTS.md`, changes in `CHANGELOG.md`. Licence: Apache-2.0.
