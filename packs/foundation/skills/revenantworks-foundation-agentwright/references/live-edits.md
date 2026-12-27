# Changing a live task's stored prompt, config or procedure

Read only when a prompt, schedule, model or other setting of a task that already runs is about to
change, when saving one fails, or before a new or changed procedure (a runbook the task follows) runs
unattended. The control areas are in `design-checklist.md`.

**A new or changed procedure is walked before it runs unattended.** Write one row per command: the
folder and account it runs in, what it writes, and which step commits or removes that. A command that
is refused in that place, or a write that no step picks up, is fixed before the next fire. Green tests
prove the scripts, not the procedure.

**A source repo's identity is part of the routine's config.** Access granted per repository follows the repository's identity, not its name. When a repo a routine lists is deleted and recreated under the same name, renamed, or moved between accounts, the Claude GitHub App no longer covers it, and the server refuses every save of that routine (model, schedule, on/off switch alike) with `repo_access_denied`; the web editor shows only "Failed to save changes" and names no repo. The scheduled run would also fail to clone it. The maintenance step for any such change: re-grant the app's access to the new repo and update every routine that lists it, in the same change. A sweep that inventories routines compares each routine's sources against the repo ids it last saw and flags a changed id as "routine edits will fail; re-grant app access".

**A config write is proven by reading the field back.** An API or editor save that returns success has not set anything until a read-back shows the field, field by field. A routine triggers API accepted two auto-mode fields with HTTP 200 and dropped both; only the read-back showed it. Auto-mode rules are not settable per routine (the Claude Code docs, as read 2026-10-11, load `autoMode` from user, managed and `--settings` scopes only, never from a project settings file, and list no routine field for it), so no spec promises one; re-check that line at each platform refresh. Likewise, read the outcome-branch field back after every web-editor save — one save re-attached it, and every fire then cut a new `claude/<name>-<suffix>` branch — and count stale `claude/*` branches on origin in the audit.

**An unattended edit of a live prompt verifies its input first.** With the screen locked the clipboard cannot be written, and nothing says so until the paste empties the box; saving then wipes the live prompt. Before any paste, read the clipboard length back against the file's. Prefer an in-page edit that applies the file's diff as exact replacements, each anchor matching once or nothing written; finish with a get call compared against the versioned file.

**Editing a live Cowork task prompt.** Five facts an upkeep run plans around:
- **Check the write path first.** The routine API reads every prompt, but its update replaces
  `job_config` (and `ccr`) whole: a partial body is refused with HTTP 400, and the full one carries
  a generated system prompt of about 90k characters that must never be retyped through a tool
  parameter. Its `list` ignores `cursor`, so find a task past the first page by `get` with its
  registry id. The working write path is the signed-in claude.ai edit form (built-in pane or the
  owner's browser); confirm the sign-in before planning an unattended edit, and ask the owner for a
  one-time sign-in rather than handing over pastes.
- **Check the base before overwriting.** Hash the live prompt against the repo file the change was
  built on and stop on a mismatch: a prompt edited in claude.ai and never committed is ahead of the
  repo, and a repo-to-live paste rolls it back. When live is ahead, sync the repo copy and its tests
  first.
- **Name the equality.** The paste box drops the file's final newline, so a byte-for-byte check
  fails on every task. Equality for a prompt install is the file's bytes, LF line ends, with exactly
  one trailing newline removed; install briefs quote that rule.
- **A form save rewrites platform fields.** Every save regenerates the platform's system prompt
  (with a dated line), refreshes the account-instructions snapshot, appends default disallowed
  tools and reissues event ids. Promise "no owner-set field changed", never "nothing changed":
  diff name, cron, model, permission mode, tools minus platform defaults, `mcp_connections` and the
  task prompt before and after, and report the platform churn in one line.
- **A model or other nested-config change** is an owner step in the claude.ai form unless a tool
  can send the body from a file.

**A Code routine's update replaces `job_config` whole too.** The tool calls it a partial update, but that holds at the top
level only. A body that carried `job_config.ccr` with just `environment_id` and `session_context`, meant to clear one
outcome branch, was accepted and emptied the routine's prompt and its event list until a second
call sent the whole object back. Any update that touches `job_config` sends the whole object from
a fresh `get` (events included), changed only at the target path, then runs a `get` that compares
the prompt byte for byte. Prefer a helper that does get, patch one path, update, compare, so the
full body is never retyped.
