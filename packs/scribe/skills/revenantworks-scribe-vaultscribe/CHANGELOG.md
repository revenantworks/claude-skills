# Changelog — revenantworks-scribe-vaultscribe

## [2.0.0] — 2026-12-31

Written again for four AI tools (Claude Code, Codex, Antigravity, Grok Build), and shorter. Its test cases ran again with one model in Claude Code.

- New `privacy-ok.txt`: list a raw file whose email address or folder path may stay, and lint stops failing on it. Never for a key or a wiki page.
- Lint recognises xAI keys.
- `harden` says for every AI tool what to deny and tests it with you; ready rules are for Claude Code only.
- New vaults get `AGENTS.md` as the rules file.
- Refresh fetches clones first, and a new repo is offered for the source list instead of starting a snapshot.
- A list that is not UTF-8 and a folder that cannot be written give one clear line.
- Removed: `tools/questions.txt` with the GAP and MISS lines, and the ready-made CI file. An existing vault's `questions.txt` is ignored.

## Before 2.0.0

The entries up to 1.0.15 are in the repo's history, at the tag of the last 1.x release of the scribe pack.
