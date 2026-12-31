# Sources — revenantworks-warden-trustwarden

> **Last verified: 2026-12-24** — the Claude Code controls and tool flags below, and the parity
> register (calendar surface, 90 days, declared in `volatile.json`). A row not read again carries
> its own date.

## Claude Code controls the terms rest on

| Claim | Source |
|---|---|
| "A Claude Code plugin you install can execute arbitrary code on your machine with your user privileges." Hooks and MCP servers run outside the sandbox; `bin/` joins the Bash and PowerShell tools' PATH; mods run JavaScript inside Claude Code; auto-update can change reviewed files on disk; `defaultEnabled: false` | code.claude.com/docs/en/plugins/security.md |
| Review order: marketplace source (`claude plugin marketplace list`), the details pane, then `hooks/hooks.json`, `.mcp.json`, every file in `bin/`; `plugin details` starts no session | code.claude.com/docs/en/plugins/security.md |
| A mod is `modules` in a hooks file | …/plugins/mods/reference.md (2026-12-23) |
| An agent that a plugin ships ignores `hooks`, `mcpServers` and `permissionMode`; copied into `.claude/agents` or `~/.claude/agents` it does not | code.claude.com/docs/en/sub-agents (2026-12-24) |
| Hook types: `command`, `http`, `mcp_tool`, `prompt`, `agent` | code.claude.com/docs/en/hooks (2026-12-24) |
| A plugin's language servers: `.lsp.json`, then `lspServers`; `command` names the program | code.claude.com/docs/en/plugins-reference (2026-12-24) |
| A plugin's saved workflows: `workflows/`, `.js` files | code.claude.com/docs/en/plugins-reference (2026-12-24) |
| Official and community marketplace names accepted only from `github.com/anthropics/`; `claude-community` pins nearly every entry to a commit SHA; `archive` `sha256` mismatch refuses the install | code.claude.com/docs/en/plugins/security.md (2026-12-24) |
| Auto-update on by default for official names (except two) and claude.ai marketplaces, off for every other marketplace; toggled per marketplace in `/plugin` → Marketplaces | code.claude.com/docs/en/discover-plugins.md |
| Plugin source types and pins: `github`, `url`, `git-subdir` take `ref` and `sha` (40-char lowercase; `sha` wins); `archive` takes `sha256`; `npm` never runs install scripts; a `command` source runs a command at install and once per session | code.claude.com/docs/en/plugins/marketplace-reference.md |
| `deniedMcpServers`, `allowedMcpServers`, `enableAllProjectMcpServers`, `enabledMcpjsonServers`, `disabledMcpjsonServers`, `enabledPlugins` (any file); `strictKnownMarketplaces`, `blockedMarketplaces`, `disableCommandPluginSources`, `allowManagedHooksOnly` (managed only) | code.claude.com/docs/en/settings-reference.md `deniedMcpServers` "Block specific MCP servers by URL, command, or name"; `disableSkillShellExecution` "Stop skills and custom commands from running inline shell"; `permissions.disableBypassPermissionsMode` "Prevent anyone from entering bypassPermissions mode" |
| Skill `allowed-tools`: tools allowed without a prompt once the skill is invoked; the grant clears at your next message. Skill `hooks` register on invoke and run for the session. ``!`<command>` `` "runs shell commands before the skill content is sent to Claude"; `"disableSkillShellExecution": true` replaces each with a placeholder (bundled and managed skills unaffected) | code.claude.com/docs/en/skills.md |

## Windows Sandbox

- learn.microsoft.com, "Use and configure Windows Sandbox" (updated 2026-03-31), read 2026-12-24: the values `Enable`, `Disable` and `Default` for
  vGPU, Networking, AudioInput, VideoInput, ProtectedClient, PrinterRedirection and ClipboardRedirection; `ReadOnly` defaults to false; changes in a
  writable mapped folder stay after the sandbox closes; network and clipboard are on by default; `MemoryInMB` is at least 2048.
- Read for comparison on 2026-12-23: github.com/sandraschi/virtualization-mcp and github.com/shanselman/sandbox-mcp (MIT). sandbox-mcp starts the
  sandbox and returns a program's output; this skill only writes the configuration.
- **Not run:** the written file was never opened in a real Windows Sandbox by a test. The tests check its text.

## Other AI tools

Formats the script reads outside Claude Code: `[mcp_servers]`, `[hooks]`, `sandbox_mode` and `approval_policy` in Codex's `config.toml`; `mcpServers` in
`gemini-extension.json` and in any JSON config; the display keys of `agents/openai.yaml`. Everything else in an AI tool's own folder holds. The full
formats of Codex, Antigravity and Grok Build were not checked against their docs.

## Tools driven

| Tool | Facts used | Source |
|---|---|---|
| skillspector | `scan [TARGET]`, `--format terminal\|json\|markdown\|sarif`, `--output`, `--no-llm`, `--fail-on-incomplete`; exit 0/1/2; `analysis_completeness`; `MAX_FILE_BYTES` 1 MB per file | README, github.com/NVIDIA/skillspector |
| zizmor | `--offline` / `ZIZMOR_OFFLINE`; collects workflows (in a git root, only the root's own), actions, Dependabot, pre-commit; `--collect=all`, `--strict-collection`, `--no-config`, `--no-ignores`; `--format json`; exit 0, 1, 2, 3, 11–14 | docs.zizmor.sh: usage, release-notes |
| pinact | `pinact run --check` is `--fix=false`, edits nothing; exit 0, 1 unpinned, 2 not fixable by itself, 3 error; `--no-api` offline; token optional against rate limits; install via go, Homebrew, aqua, scoop, release binaries | README and docs/, github.com/suzuki-shunsuke/pinact |
| OpenSSF Scorecard | Docker image `ghcr.io/ossf/scorecard`, `GITHUB_AUTH_TOKEN`, `--format=json`, `--checks=`, `--repo=` | raw README, github.com/ossf/scorecard |
| cisco skill-scanner, snyk agent-scan | package names, key needs, agent-scan starting stdio servers and sending data to Snyk | READMEs and docs/ of both |
| fickling, modelscan, picklescan | commands and exit codes (`model-weights.md`) | READMEs and CLI source |

## User complaints that set the margins

skillspector #363 (oversized files skipped, open), #268 (verdict-bypass attempts in scanned content),
#72 (pre-commit use, open); cisco skill-scanner #220 (unrelated files skipped), #229 (signatures
read only `SKILL.md`), both fixed 2026-10-02; snyk agent-scan #421 and #462 (`.pyc` bypass), #482 (pinning covers descriptions only),
#412, #392, #472 (false positives), read 2026-09-28: its issues are turned off now.

## Parity register

**Incumbents** (read 2026-12-24): NVIDIA/skillspector v2.14.0 (30.5k stars) ·
cisco-ai-defense/skill-scanner 2.3.4 (2.9k) · snyk/agent-scan 0.7.5 (3.4k) ·
cisco-ai-defense/mcp-scanner 4.8.9 (1.2k; reads a live server or saved JSON) · ossf/scorecard v5.7.0 · zizmorcore/zizmor v1.33.1 · suzuki-shunsuke/pinact v5.0.2
and stacklok/frizbee · SocketDev/socket-cli (account needed; unverified) · skill-vetter checklist
skills (UseAI-pro/openclaw-skills-security `skill-vetter`; the mcpmarket ones and a `vet-skill` gist
last seen 2026-09-28) · the Claude Code plugin security page · Claude Enterprise skill and plugin
scanning (Enterprise plan; no MCP servers).

| Ability | skillspector | agent-scan | checklist skills | trustwarden | Test |
|---|---|---|---|---|---|
| Scan of skill files | yes | yes | checklist | as good: runs skillspector | |
| MCP servers | through its MCP mode | yes, but starts them | checklist | reads config and source, never starts one | test-cases 7, not run |
| GitHub Actions | no | no | no | runs zizmor and pinact | test-cases 4, not run |
| Says what nobody read | its own gaps | no | no | one list over every reader | native `pyc-hold`, passed 2026-12-24 |
| Install terms | no | no | partly | commit, auto-update, a term per finding | script tests |
| What changed since the pin | no | descriptions only | no | the whole tree (`revet`) | native `revet-command-hold`, passed 2026-12-24 |
| Runs offline, no account | yes | no | yes | yes | |

No rival was run side by side on the same candidates, so none of this shows better results. What none of them claims on its page: one list of files
nobody read, across every reader and every kind of candidate.

**Retire condition.** Retire when one scanner covers skills, plugins, MCP servers and Actions with a
coverage report and install terms, or when Claude Code ships an install-time vet that pins, scans and
reports skipped files itself.

**To check again:** every 90 days read the tools' and Claude Code's pages again, set the versions in `scanner-matrix.md`, drop a setting the
docs no longer carry, then change the date.

## Adapted ideas (no text or code copied)

The review order (marketplace source, details pane, hooks, `.mcp.json`, `bin/`) follows the Claude
Code plugin security page. SHA pinning with a version comment follows pinact's convention.
Per-server consent before contact and link-local refusal follow snyk agent-scan's design. Reading a
scanner's report by file role and matched string is this pack's own doctrine (skillwright rubrics).
Ideas from a review of popular public skills, written in our own words (2026-10-08):
Sentry's skill-scanner (`getsentry/skills`, Apache-2.0; its SKILL.md read for what it
checks and runs) as an optional, vetted second reader; lockfile supply-chain checks, credited to
Trail of Bits' supply-chain skills; the copied-name check, from the review's finding that five
look-alike "superpowers" packs showed 210k to 695k installs. Nothing was installed.
Licences: the docs are Anthropic's published documentation; the tools are each under their own
licence and are run, never vendored.
