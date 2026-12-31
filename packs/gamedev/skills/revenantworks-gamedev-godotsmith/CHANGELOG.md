# Changelog — revenantworks-gamedev-godotsmith

## [2.0.0] — 2026-12-31

Written again for four AI tools (Claude Code, Codex, Antigravity, Grok Build), and shorter. Its test cases ran again with one model in Claude Code.

- `godot_check.py` no longer hangs in a folder without `project.godot`. Godot shows a native message box there, even headless. The script now says what is missing and starts nothing.
- A command that cannot start, or an open quote in `--before` or `--gut`, ends in one clear line. `--help` shows examples.
- New entry `addon`: the release checks for a Godot addon, moved here from landwright's `ship`.
- Fixed: two rules said "ask the user" where the node that owns the state was meant.
- An event bus is described once, as a fair tool with limits.
- Import keys are kept in one place (soundsmith), and the project page is on the list of pages to read again at each Godot version.
- About half as much to read. `probes.md` is part of `perf-figures.md`.
- Building several simulation changes and renewing their stored results once is described here (it was in slicesmith).

## Before 2.0.0

The entries up to 1.1.19 are in the repo's history, at the tag of the last 1.x release of the gamedev pack.
