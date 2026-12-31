# Changelog — revenantworks-localops-comfyrunner

## [2.0.0] — 2026-12-31

Written again for five AI tools (Claude Code, Codex, Antigravity, Grok Build, LM Studio), and shorter. Its test cases ran again with one model in Claude Code.

- `check` takes one workflow or a folder. "audit" means the same and is no longer a separate entry.
- `status` also says who holds the graphics card.
- A workflow file that is missing or damaged gets one clear line and a non-zero exit code. Before, it looked like a server that does not answer, or ended in a traceback.
- Messages about crash sizes say which card they were measured on.
- `--help` of both scripts shows an example.
- Two sessions can no longer take the graphics card at the same moment. `free` works only for the session that holds it.
- The memory check covers renders too, and a failed or refused step ends with a non-zero exit code.
- A render longer than its lease keeps the card: the session can renew its own lapsed lease. A lease that someone else holds still refuses.
- Shorter text. Launch settings now stand in one place.

## Before 2.0.0

The entries up to 1.0.10 are in the repo's history, at the tag of the last 1.x release of the localops pack.
