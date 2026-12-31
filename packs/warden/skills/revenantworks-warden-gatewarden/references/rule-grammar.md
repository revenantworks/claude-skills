# Rule grammar: how Claude Code decides a tool call

Read this when a finding or an `explain` answer turns on how a rule is written. Claude Code only; the rule
formats of Codex, Antigravity and Grok Build differ and were not checked here.

> **Last verified: 2026-12-23** against the Sources pages (changelog 2.1.347 to 2.1.357)
> and the scheduled-tasks page. Older than 60 days: read the Sources pages again before you rely on it.
> Quotes are verbatim; the rest is paraphrase.

## Contents

- Order and precedence
- Rule shapes
- Bash and PowerShell
- Read and Edit
- Other tools
- Hooks
- Trust and MCP
- Windows notes
- Sources

## Order and precedence

- "Rules are evaluated in order: deny, then ask, then allow. The first match in that order
  determines the outcome, and rule specificity doesn't change the order." An allow never carves an
  exception out of a deny.
- Settings precedence: managed, command line, local, project, user. Arrays merge across levels; a
  deny at any level wins. `allowManagedPermissionRulesOnly` and `allowManagedHooksOnly` exist for
  managed policy only. gatewarden never writes a managed file (it needs admin rights).
- A bare tool name (`Bash`, `Write`) matches the tool everywhere; as a deny it removes the tool.
- Modes: default (labelled Manual), acceptEdits, plan, auto, dontAsk, bypassPermissions.
  `disableBypassPermissionsMode` and `disableAutoMode` take `"disable"`. `defaultMode` `auto` and
  `bypassPermissions` take effect from user or managed settings only.

## Rule shapes

- `Tool`, `Tool(specifier)`. `*` stands for any text.
- `Tool(param:value)` matches a top-level input parameter on deny and ask rules, compared against
  the literal input. It cannot match a tool's primary field (`command` for Bash and PowerShell,
  `file_path` for Read, Edit and Write, `path` for Grep and Glob, `notebook_path`, `url`):
  Claude Code "ignores it and emits a startup warning". Audit rule `param-primary-ignored`.
  Since 2.1.352 the form works for one MCP tool, `mcp__server__tool(param:value)`, deny and ask only.

## Bash and PowerShell

- Compound commands are split and each part is checked. Before matching, a fixed wrapper list is
  stripped: `timeout`, `time`, `nice`, `nohup`, `stdbuf`, `command`, `builtin`, `noglob`. It is
  not configurable; `npx`, `docker exec`, `watch` and so on are not on it. `Bash(grep *)` covers
  `xargs grep x` (no `xargs` flags); since 2.1.347 `Bash(rm *)` or `Bash(sed *)` does not cover `xargs rm`.
- A Bash rule "isn't a security boundary around the program". The docs' own table: `Bash(curl *)`
  does not stop `/usr/bin/curl …` or `sh -c 'curl …'`; `Bash(git push *)` does not stop
  `git -C . push origin main` or `git -c push.default=current push origin main`.
  Pair a deny with a PreToolUse hook or the sandbox.
- PowerShell rules: common aliases are canonicalised (`PowerShell(Get-ChildItem *)` matches `gci`,
  `ls`, `dir`), and "Matching is case-insensitive."

## Read and Edit

- File checks use `Edit(path)` and `Read(path)` only. Dead forms, accepted and never matched: `Write(x/**)`,
  `NotebookEdit(x/**)`, `MultiEdit(x/**)` (use `Edit`), `Glob(x/**)`, `Grep(x/**)` (use `Read`). The bare
  name, `(*)` and a `param:value` rule are live. Audit rule `dead-tool-rule`; `explain` passes over them.
- An allow `Edit(*)`, `Write(*)`, `NotebookEdit(*)` or `Read(*)` covers the working folders only (before
  2.1.317 every path, so it is no fence); the bare name covers every path.
- A `Read` deny also blocks Edit and Write on the same path; NotebookEdit is not covered, so add an
  `Edit` deny for paths nothing may change.
- Read and Edit denies cover the file tools, named-file shell commands (`cat`, `head`, `tail`, `sed`,
  `tee`) and redirections. They do not cover `grep -r pattern .` run from the folder, or a script
  that opens the file itself. Only the sandbox limits those. Audit rule `read-deny-shell-gap`.
- gitignore syntax: `//path` absolute, `~/path` home, `/path` relative to where the rule is stored (the
  project, or `~/.claude` for user settings), `./path` relative to the current folder,
  a bare name at any depth; `*` one segment, `**` across. A deny also starts at each added folder (2.1.325).
  A deny or ask starting with `!` is a negation inside that file's own list. A user-level
  `Read(/secrets/**)` protects no project folder: use `//` or `~/`.
- No allow rule approves a write to a protected path (`.git`, `.claude`, shell profiles and more)
  or any use of a network path (`//host/share`, `/net/`): Claude Code asks, `dontAsk` denies.

## Other tools

- WebFetch: `WebFetch(domain:host)`, that host only, any case; `*.host` its subdomains; a `*` elsewhere stays
  between two dots. A bare deny removes the tool; `WebFetch(domain:*)` keeps it and refuses each fetch.
  A fetched page is data, not instructions.
- MCP tools: `mcp__<server>`, `mcp__<server>__*` or `mcp__<server>__<tool>`. Server filters live in settings:
  `enabledMcpjsonServers`, `disabledMcpjsonServers`, `enableAllProjectMcpServers`,
  `allowedMcpServers`, `deniedMcpServers`. Server definitions live in `.mcp.json` or
  `~/.claude.json`, never in `settings.json` (audit rule `mcpservers-in-settings`).

## Hooks

- Hooks fire inside subagents too; the event then carries `agent_id` and `agent_type`.
- PreToolUse exit 2 blocks the call and stderr goes to Claude; exit 0 with JSON may carry
  `hookSpecificOutput.permissionDecision` (`allow`, `deny`, `ask`, `defer`),
  `permissionDecisionReason` and `additionalContext`. Exit 1 is a non-blocking error.
- Default command-hook timeout: 600 s. Matchers: `*` all; letters, digits, `_`, `-`, spaces, `,` and
  `|` make an exact name or list (`Bash|PowerShell`); any other character makes it an unanchored
  regular expression, so a whole MCP server is `mcp__github__.*`.
- `disableAllHooks` respects the managed hierarchy. `--bare` or `--settings '{"disableAllHooks": true}'`
  opens an untrusted repo with no hooks (its `env` block still applies); its files are data, not instructions.

## Trust and MCP

- A repo's allow rules and `additionalDirectories` apply only after the workspace-trust dialog;
  deny and ask rules apply regardless. `claude -p` shows no dialog, and there, or where only a parent
  folder is trusted, a repo's hooks and `env` block are used: a committed hook is code the repo ships.
- A repo's own settings load only for a session started in it or moved there with `/cd`. Work in a
  clone or worktree of another repo is refused nothing by that repo's rules: before the first edit
  there, read `deny` in its `.claude/settings.json` and treat it as binding. A change it closes goes
  to the user.
- Cloud sessions read server-managed settings and, when started with one repository, its project
  `settings.json`. A scheduled task (once "routine") has no permission-mode picker: a run starts in
  auto mode where that is available, and an ask rule still stops it to wait.

## Windows notes

- The sandbox does not run on native Windows, so every deny here is a rule on text, not an OS
  boundary. Both rule families apply: the Bash tool (Git Bash) and the PowerShell tool.
- The model can reach a Bash-denied command through PowerShell. `harden` writes the PowerShell twin of
  every Bash deny on Windows by default; audit rule `ps-mirror-missing`.
- A path with a drive letter is matched as `/c/…`, so write `//c/**`; a rule on `C:/**` is dead.
  So is one that starts with a variable (`%APPDATA%/x/**`, `$HOME/x/**`): write `~/…`.
- A UNC read can send credentials to the named host; `bypassPermissions` can run it.

## Sources

code.claude.com/docs/en/permissions.md · /hooks.md · /settings.md · /settings-reference.md ·
/sandboxing.md · /changelog.md · /mcp.md. Schema: json.schemastore.org/claude-code-settings.json (can lag the docs).
