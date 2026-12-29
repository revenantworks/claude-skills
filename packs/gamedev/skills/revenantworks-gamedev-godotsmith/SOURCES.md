# Sources: revenantworks-gamedev-godotsmith

Last verified: 2026-12-24 (read again every 90 days). Stars and dates go out of date. Read them again before you say that no other
skill does something. No text was copied from any source below. Ideas were restated.

## Godot itself

- The [Godot documentation](https://docs.godotengine.org/) and the engine's own help text. `--check-only` was run on Godot 4.7.2 on
  2026-11-03: a broken script, and a helper that wrongly overrides an engine function, exit 1 with `Parse Error`. A valid script
  runs no `_init` and no `_ready`. Static initialisers do run. `LiveParse` in `scripts/test_godot_check.py` repeats this where Godot
  is installed.
- A folder without `project.godot`: Godot 4.8 for Windows, started with `--headless --import`, did not come back within two minutes
  (2026-12-29). `scripts/godot_check.py` now refuses such a folder before it starts the engine.
- The empty frames of a compressed sprite sheet were seen on Godot 4.8. The renamed config keys in `--one` were read from GUT 9.7.1.

## Skills and tools for the same job

| Source | Licence, state | What it covers | Use here |
|---|---|---|---|
| [haxqer/godot-skill](https://github.com/haxqer/godot-skill) | MIT, 245 stars, read 2026-12-23 | runs GUT and GdUnit4, gives JSON, reports a script that did not load, starts every scene | can run the tests; its JSON is still a summary. Its exit codes informed the table in `gut-traps.md` |
| [Qb-Lab/godot-agent-skills](https://github.com/Qb-Lab/godot-agent-skills) (`godot-verify`) | MIT, pushed 2026-12-20 | a check before "done", five error patterns, the note that Godot can print an error and exit 0 | the patterns and the note, in `ci-guards.md` section 1 |
| [thedivergentai/Game-Dev-Agentic-Skills](https://github.com/thedivergentai/Game-Dev-Agentic-Skills) (was GD-Agentic-Skills) | LGPL-3.0, 1,100 stars, pushed 2026-10-16 | 184 skills for Godot and Bevy, tests with GdUnit4 | two ideas: one minor version per upgrade, state flows one way. A good place for engine questions after the Godot documentation |
| [mjasnikovs/godot-gdUnit4](https://github.com/mjasnikovs/godot-gdUnit4) | MIT, pushed 2026-12-22 | GdUnit4 examples with eleven traps | exit code 101 |
| [jame581/GodotPrompter](https://github.com/jame581/GodotPrompter) | MIT, 1.1k stars, read 2026-12-23 | 59 skills, tests with GUT and GdUnit4 | thread rules, checks after an `await`, calling the parent first, state machines sized to the problem, the list of topics in `systems-and-export.md` |
| [gamedev-skills/awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) | Apache-2.0, read 2026-12-23 | 73 skills for ten engines, a runner of its own | small scenes, one writer per state, freeing nodes late, no secrets in shipped files |
| [vl4dt/godot-skills](https://github.com/vl4dt/godot-skills) | MIT, read 2026-09-12 | 22 skills | state that leaks between tests, line endings, lambda connections |
| [Randroids-Dojo/Godot-Claude-Skills](https://github.com/Randroids-Dojo/Godot-Claude-Skills) | see the repository, read 2026-09-12 | tests that drive the engine | waiting for the engine before a check |
| [fernforestgames/agent-skill-godot](https://github.com/fernforestgames/agent-skill-godot) | MIT, read 2026-09-12 | scene scripting | freeing nodes late, never changing a list of children while walking it |
| [Coding-Solo/godot-mcp](https://github.com/Coding-Solo/godot-mcp) | MIT, 7,294 stars, pushed 2026-04-16 | starts the editor and the game, reads the output | nothing; it runs no tests |
| [fenixnix/Godot-Skills](https://github.com/fenixnix/Godot-Skills) | MIT, read 2026-09-12 | a copy of the documentation's topics | nothing |
| [alexmeckes/godot-claude-skills](https://github.com/alexmeckes/godot-claude-skills) | see the repository, read 2026-09-12 | 3D and platform games | nothing; it runs any script inside the editor |

**What this skill adds.** On those dates, none of the pages read compared files on disk, scripts reported and an expected total, or
had a verdict for "nobody measured it". No run has compared this skill with any of them.

None of the fetched files tried to give orders to the reading AI. One README asks its reader to read before installing, which is
harmless.

## The maintainer's own projects

The laws of proof, the rule that a promise in the code is checked, the ban on global randomness with a CI check, the tests at both
limits of a value, the test tiers, the release checks for an addon and the balance rules come from the maintainer's own Godot games
and addons.

## Guidance from Anthropic

- [Agent Skills best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices): the description decides
  when a skill starts, the body stays short, pages load when needed. Read 2026-09-12.
