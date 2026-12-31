# revenantworks-gamedev-godotsmith

A Godot test run can end with "All tests passed" when one of your test files never ran. godotsmith counts the test scripts
that ran, compares that with the number you expect, and helps you find the missing file. Use it when you want to trust a test
run, write a CI check, close a milestone, review a Godot 4 project, or release a Godot addon.

<!-- steps:begin (tools/build.py) -->
## Install

**In Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which of them you use):

```
npx skills add revenantworks/agent-skills --skill revenantworks-gamedev-godotsmith -g
```

Leave out `-g` to install it for one project only. `npx skills` is an open-source tool by Vercel. It sends anonymous
usage data unless the environment variable `DISABLE_TELEMETRY` is set to `1`.

**In Claude Code, with the rest of its pack:**

```
/plugin marketplace add revenantworks/agent-skills
/plugin install gamedev@revenantworks
```

**By hand, and in LM Studio:** copy this folder to `~/.claude/skills/` for Claude Code, `~/.lmstudio/skills/` for LM Studio, or
`~/.agents/skills/` for the others. In LM Studio, type `@` and the skill's name to open it yourself.

Pick one way. A skill that is installed twice is listed twice.
<!-- steps:end -->

## How to start it

Ask in your own words, or name the skill and one of its entries:

| Entry | What you get |
|---|---|
| `check` | the real counts of a test run, and every place where they disagree |
| `guard` | a CI check that fails when it should |
| `gate` | a verdict on a figure or a milestone, with its conditions |
| `review` | findings on scenes, signals, threads, saves and repeatable results, the worst first |
| `intake` | import settings for finished art and sound, written after your yes and read back |
| `addon` | licence, notice, version, support and zip checks before you release an addon |

## Example

You: "GUT says all tests passed. Can I trust it?"

```
python <skill-dir>/scripts/godot_check.py --project game --expect-scripts 43 --expect-tests 411

import: exit 0
suite run 1/1: scripts 42/43 (-1) · tests 402/411 (-9) · failures 0 · exit 0 -> FAIL: ...
godot_check: FAIL
```

The answer: no. One test file did not run. The next step is to find it, not to change the expected number.

## What it needs

- Godot 4. The commands are written for the GUT test add-on.
- Python 3 for the script `scripts/godot_check.py`. `<skill-dir>` stands for the full path of the skill's folder. It needs no packages. With `--lint` it uses gdtoolkit's linter when you
  have it.
- Without a shell it reads your saved logs and settings, and says that nothing was run.

The script starts Godot without a window. It can also run one file (`--one`), repeat a run to find a flaky test (`--repeat`),
and parse every script in a repository (`--parse-all`). Parsing runs static initialisers, so use it only on code you trust.

## What it will not do

- It does not write or fix game code, draw art or make sound.
- It does not lower a check until it passes.
- It does not decide if your game is fun.
- It does not merge, tag or publish.
- It is not a Godot manual. For the engine's functions read the Godot documentation.

History is in `CHANGELOG.md`, sources are in `SOURCES.md`. Licence: Apache-2.0.
