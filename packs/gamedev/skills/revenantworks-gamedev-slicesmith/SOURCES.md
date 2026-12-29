# Sources: revenantworks-gamedev-slicesmith

Last verified: 2026-12-24 (read again every 90 days). No text or code was copied from any source below. Ideas were restated.

## Where the rules come from

The six laws and the done gate come from the maintainer's own game and tool projects, built with AI agents. The faults behind them:
hundreds of passing tests on systems no player could reach, a stand-in connection that hid a crash, an export that exited 0 with no
code in it, and green runs in which the new tests never ran.

The change of 2026-12-29 (`fix` stops after three fixes that did not hold) follows the same limit as landwright's `cause` and as
superpowers' systematic-debugging below.

## Guidance from Anthropic

| What it says | Source | Read |
|---|---|---|
| Give the AI a check it can run, ask for the evidence, use a reviewer in a fresh session | https://code.claude.com/docs/en/best-practices | 2026-12-24 |
| Description in the third person, body under 500 lines, a test with and without the skill | https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices | 2026-12-24 |

## Other skills that were read

| Skill | Licence | Read | What was taken from it |
|---|---|---|---|
| [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) (spec-driven-development, planning-and-task-breakdown, incremental-implementation, test-driven-development, debugging-and-error-recovery) | MIT | 2026-12-24 | a spec with assumptions and Always / Ask first / Never, a command per task, "noticed, not touching", reading the project's own commands, a table of excuses |
| [obra/superpowers](https://github.com/obra/superpowers) (brainstorming, writing-plans, test-driven-development, verification-before-completion, finishing-a-development-branch, systematic-debugging) | MIT | 2026-12-24 | sizes that only grow, the expected line per step, taking the fix out to prove the test, three ways to finish a branch, one cause at a time, a stop after three failed fixes |
| [mattpocock/skills](https://github.com/mattpocock/skills) (to-spec, to-tickets, tdd, implement) | MIT | 2026-12-24 | agreeing where tests attach, slices that fit one session |
| [Trail of Bits skills](https://github.com/trailofbits/skills) (mutation-testing, property-based-testing, second-opinion) | CC-BY-SA-4.0 | 2026-12-24 | ideas only, no text: rules tested over many inputs, code broken on purpose, a review by another model |
| [BMad Game Dev Studio](https://github.com/bmad-code-org/bmad-module-game-dev-studio) (gds-dev-story) | MIT | 2026-10-08 | the stop after three failures |
| [awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) (godot-gdscript-headless-testing) | Apache-2.0 | 2026-12-24 | the import on a fresh checkout |
| [Claude-Code-Game-Studios](https://github.com/Donchitos/Claude-Code-Game-Studios) (dev-story, story-done, vertical-slice) | MIT | 2026-12-23 | nothing |
| [GodotPrompter](https://github.com/jame581/GodotPrompter) (godot-testing) | MIT | 2026-12-23, README only | nothing |

**What this skill adds.** On those dates, none of the pages read compared a run with a test total stated beforehand, asked for one
test through the real path in each slice, or checked what an export holds. No run has compared this skill with any of them.

**When to drop it.** When a maintained game skill has a test-first loop with engine checks, a proof per milestone and a person's
verdict on the feel, use that one and keep godotsmith beside it.
