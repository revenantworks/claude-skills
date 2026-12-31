# Sources

Last verified: 2026-11-24. That is the date of the whole page; a row read later carries its own date. `volatile.json` asks for a new look every 90 days.

## Where the content comes from

| Content | From |
|---|---|
| The eight steps, pushes in batches, `[skip ci]`, the owner's stops | Our own landing rule and the mistakes behind it |
| The intent before the push, the stamp of the local run | gatewarden's `push_gate.py` and `ci_stamp.py`, in this repository |
| The rules for faster CI | Measurements in two of our own projects, a Godot game and a web game |
| `cause` | The method is common practice. Closest to it: superpowers' systematic-debugging (row SD) |

## Skills and tools for the same job

Ideas only; no text or code was copied.

| Id | Skill | Read | What it does, and what we took |
|---|---|---|---|
| CC | anthropics/claude-plugins-official, `commit-commands` | 2026-11-23 | Commits, pushes and opens a pull request in one command |
| RM | releasemaster (community) | 2026-11-23 | Release notes from commits |
| SH | Claude Code `/ship` and `/steward` (code.claude.com/docs/en/ship-command) | 2026-12-23 | Opens the pull request, reviews it, then watches it and repairs checks, conflicts and comments. The merge stays with the user |
| SY | openai/symphony, `.codex/skills/land` | 2026-12-23 | Local checks before a push, a watch on checks, comments and the head, then a squash merge. Taken: read the reviews |
| GS | garrytan/gstack, `land-and-deploy` | 2026-12-23 | Reads the CI verdict for the exact head, merges with `--match-head-commit`, reads the deploy run. Taken: the pinned head |
| CH | chronicle (community) | 2026-11-23 | Changelog and release notes |
| SD | obra/superpowers, `systematic-debugging` (https://github.com/obra/superpowers, MIT) | 2026-12-29 | Finds the root cause before any fix: read the error, reproduce, ask what changed, compare with a working case, one idea at a time, a failing test first, stop after three fixes and question the design. Taken: this order and the stop |

What `cause` says beyond SD: how to use `git bisect run`; both counts for a fault that shows only sometimes; the search for the same fault elsewhere; and no fix when the user asked only why. SD goes further in one
point: it logs each layer of a system with many parts.

What none of the landing rows had when we read them: the local run on the exact commit as the verdict, the run on main read for every workflow, and the list of stops for the owner. This is from reading them, not from a test side by side.
