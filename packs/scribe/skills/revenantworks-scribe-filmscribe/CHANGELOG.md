# Changelog — revenantworks-scribe-filmscribe

## [2.0.0] — 2026-12-31

Written again for five AI tools (Claude Code, Codex, Antigravity, Grok Build, LM Studio), and shorter. Its test cases ran again with one model in Claude Code.

- The two FFmpeg commands that make the finished soundtrack are in the guide. Before, a page stayed silent and the video could not be joined.
- A failed scene leaves no half file for the join, and `render.py` exits 1.
- `node build.js` warns when the example film's words are still in your film.
- The subtitle step is in the pipeline. Commands use `python`, which works in a Windows virtual environment.
- The 3D guide says first that every scene needs its own picture code.
- `render.py` writes the join list itself, from this film's scenes only, so joining works in PowerShell too.
- `ONLY` refuses old voice clips that belong to another scene or text. Every voice run lists how each sentence was said.
- Every script has `--help` and ends a plain mistake in one line.
- The PowerShell script for your own voice is gone; your clips now replace the voice files and the score is mixed under them.
- The example 3D page no longer credits an AI company.

## Before 2.0.0

The entries up to 1.5.10 are in the repo's history, at the tag of the last 1.x release of the scribe pack.
