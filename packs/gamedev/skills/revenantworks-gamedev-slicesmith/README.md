# revenantworks-gamedev-slicesmith

Ask an AI for a game feature and you often get a lot of code, with tests that were written to agree with it. slicesmith turns
that round: a small piece at a time, a test that fails first, then the code that makes it pass. Use it to build a feature or fix
a bug in a Godot 4 game, or in other code when you want tests first.

<!-- steps:begin (tools/build.py) -->
## Install

**In Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which of them you use):

```
npx skills add revenantworks/agent-skills --skill revenantworks-gamedev-slicesmith -g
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

| Entry | What it does |
|---|---|
| `spec` | reads your code, writes a short spec with the one thing that will prove it, and waits for your yes |
| `plan` | splits the spec into small slices, each with its test and its command |
| `slice` | builds the next slice: test, code, check, commit |
| `fix` | reproduces a bug, proves its cause, and fixes it |
| `exit` | checks that a milestone is really finished, also in the exported game |

## Example

You: "Add stamina to the player. Just write the code, we can test later."

slicesmith answers in one line that the test comes first, then writes it:

```gdscript
func test_sprinting_uses_stamina() -> void:
	var player: Player = autofree(Player.new())
	player.sprint(1.0)
	assert_lt(player.stamina, player.max_stamina, "one second of sprinting costs stamina")
```

It adds an empty `sprint()` so that the test can run, and shows that it fails. Then it writes the code, connects it to the
sprint key, says how many tests should pass now, runs them all, and commits after your yes.

## What it needs

- Files it can read and write. To test and commit, a shell with git.
- For Godot: Godot 4 with the GUT or gdUnit4 test add-on, or C# with `dotnet`.
- For other code: the test command your CI file or README names. It asks if it finds none.
- Without a shell it plans and writes code, and marks every check as not run.

## What it will not do

- It does not design your game or decide if a jump feels right.
- It does not call a slice done when fewer tests ran than expected.
- It does not go on guessing. After three tries that failed it stops and asks you.
- It does not delete your code, and it never force-pushes.

History is in `CHANGELOG.md`, sources are in `SOURCES.md`. Licence: Apache-2.0.
