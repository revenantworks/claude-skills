# Changelog — revenantworks-gamedev-soundsmith

## [2.0.0] — 2026-12-31

Written again for five AI tools (Claude Code, Codex, Antigravity, Grok Build, LM Studio), and shorter. Its test cases ran again with one model in Claude Code.

- The README and the description say in plain words what it does and how to start.
- The ACE-Step row cites the licence on the model's own cards; a model whose licence is not known gets "check first".
- Import examples use the names Godot's importer uses. The install page is part of `measure.md`.
- `audio_post.py --help` shows examples, and it expands `*.wav` itself in PowerShell.
- A loudness target on a file under 400 ms is NOT-RUN, not a pass on its peak. The loop gap counts both sides of the seam, also at points inside the file. A batch with a short file is compared by RMS throughout.

## Before 2.0.0

The entries up to 1.1.5 are in the repo's history, at the tag of the last 1.x release of the gamedev pack.
