# Changelog — revenantworks-warden-shieldwarden

## [2.0.0] — 2026-12-31

Written again for five AI tools (Claude Code, Codex, Antigravity, Grok Build, LM Studio), and shorter. Its test cases ran again with one model in Claude Code.

- keywarden is part of this skill now: `keys`, `scope`, `leak`, `preflight`.
- The description also reacts to "rotate this token".
- A file it cannot judge is reported as not judged, never as clean. It reads the sign-in and settings files of other AI tools.
- `identity` works without a policy file. **Removed:** the naming policy with `policy` and `check`, `signposts`, and the push-size check.
- The history-rewrite recipe is corrected: remove the old remote after the rewrite, and name every branch and tag. A test runs the whole recipe in a made-up repository.
- `identity` also judges `GIT_AUTHOR_EMAIL` and `GIT_COMMITTER_EMAIL`. `keys`, `repoint` and `restore` name a link and never go through it.

## Before 2.0.0

The entries up to 1.0.23 are in the repo's history, at the tag of the last 1.x release of the warden pack.
