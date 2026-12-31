# Changelog — revenantworks-foundation-dispatchwright

## [2.0.0] — 2026-12-31

Written again for five AI tools (Claude Code, Codex, Antigravity, Grok Build, LM Studio), and shorter. Its test cases ran again with one model in Claude Code.

- pacewright is part of this skill now.
- It never proposes a stop, or a percentage for one.
- Usage is information now. No reading stops, holds or shrinks work. A stop you set still holds.
- A model table for Claude, OpenAI, Google and xAI: small, everyday, hard and most expensive.
- Ask for a model per step of any plan, also when nothing is launched.
- Pacing answers moved in: `usage`, `fit`, `spend`, `context`.
- The pages are about a quarter of their former length. Gone: turbo, budget file, spend bands, the hooks that blocked a launch, `rig_gate.py`.
- The tracker script names a missing or broken file in one line instead of a Python error. It reads `top model` in the usage line, and the old wording too.
- `--help` of all four scripts shows an example.
- A tool without sub-agents runs the units in turn. A tool that shows no token count closes a row with `n/a`.
- `worktree_remove.py` refuses a worktree with a link that git tracks, before it changes anything.

## Before 2.0.0

The entries up to 1.2.57 are in the repo's history, at the tag of the last 1.x release of the foundation pack.
