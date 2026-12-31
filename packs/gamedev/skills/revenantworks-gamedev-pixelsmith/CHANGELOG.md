# Changelog — revenantworks-gamedev-pixelsmith

## [2.0.0] — 2026-12-31

Written again for five AI tools (Claude Code, Codex, Antigravity, Grok Build, LM Studio), and shorter. Its test cases ran again with one model in Claude Code.

- One rule for the marginal contrast gap (15 to 24): it passes only at the near zoom and only with a one-pixel opposite outline.
- Pictures from a generator go through a grid detector first; a fixed factor is only for a grid known to be even.
- `audit` is part of `test`; the word still works. The halo step is gone.
- `pixel_post.py` ends a wrong or missing file with one plain line, and `--help` shows an example. It refuses a spec without size or terrains and a factor that would cut pixels off, and checks the dominant value.

## Before 2.0.0

The entries up to 1.0.7 are in the repo's history, at the tag of the last 1.x release of the gamedev pack.
