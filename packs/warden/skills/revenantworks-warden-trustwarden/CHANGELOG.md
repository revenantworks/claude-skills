# Changelog — revenantworks-warden-trustwarden

## [2.0.0] — 2026-12-31

Written again for five AI tools (Claude Code, Codex, Antigravity, Grok Build, LM Studio), and shorter. Its test cases ran again with one model in Claude Code.

- Reads or holds the config of other AI tools: Codex, Gemini and Antigravity server entries are read; any AI-tool config it does not know gives HOLD, never PASS.
- An installer that writes to another tool's rules file gives HOLD, and one that asks for full access gives FAIL.
- A candidate whose kind it cannot tell is reported as unknown.
- The sandbox script only writes the sandbox file. `--start` is gone.
- Every script has an example in `--help` and ends a mistake in one line.
- Shorter pages; the install steps are one page.
- Files that a clone leaves out (Git LFS, submodules) give HOLD. A script with one reader gives CONDITIONAL. Civitai rights without `Image` give HOLD.
- The sandbox script refuses a personal folder as input and never replaces a file.

## Before 2.0.0

The entries up to 1.0.21 are in the repo's history, at the tag of the last 1.x release of the warden pack.
