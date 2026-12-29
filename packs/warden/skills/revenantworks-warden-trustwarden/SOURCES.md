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

## Windows Sandbox (moved from hypervrunner, 2026-12-29)

- **Windows Sandbox CLI** — learn.microsoft.com, "Windows Sandbox command line" (page updated
  2025-01-24), read 2026-12-24: the CLI starts with Windows 11 24H2; `start --config` takes a
  formatted settings string; `exec` returns only an exit code ("no support for process I/O");
  `share --allow-write`, `connect`, `ip`, `stop`, `list`, `--raw` for JSON. Its own example
  writes `Networking` as `Disabled`.
- **Windows Sandbox configuration** — learn.microsoft.com, "Use and configure Windows Sandbox"
  (updated 2026-03-31), read 2026-12-24: supported values `Enable` / `Disable` / `Default` for
  vGPU, Networking, AudioInput, VideoInput, ProtectedClient, PrinterRedirection,
  ClipboardRedirection; `ReadOnly` defaults to false; writable mapped-folder changes persist after
  the sandbox is disposed; networking and clipboard are on by default; MemoryInMB minimum 2048.

Competitors read there: virtualization-mcp (github.com/sandraschi/virtualization-mcp, read 2026-12-23): VirtualBox, Hyper-V and Windows Sandbox MCP server; sandbox network configurable, on in its examples; has a clean-PC install test in Windows Sandbox (`win_sandbox_naked_test`), and its page does not say what the test returns; sandbox-mcp (github.com/shanselman/sandbox-mcp, read 2026-12-23): Windows Sandbox MCP server, MIT, one person's repository: clipboard, printer, microphone and camera off, Protected Client on, read-only staging input; `sandbox_exec` returns stdout, stderr and the exit code; `detonate` runs with networking off and writes a findings report, its other commands default to networking on; its README names no network check after start.

**Standing against them:** behind on evidence (`wsb exec` gives an exit code only; sandbox-mcp returns
the program's output). Ahead on the network check after the start and the always read-only input.
**Never run live:** no real `wsb start` has been seen; the tests use a fake `wsb`.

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

| Capability | skillspector | agent-scan | vetter skills | trustwarden | Eval case |
|---|---|---|---|---|---|
| Static scan of skill files | yes | yes | checklist | **met** by driving skillspector | — |
| MCP server scan | via its MCP mode | yes, but starts the servers | checklist | **beaten on safety**: reads `.mcp.json` and source statically, never starts a server | test-cases 7 |
| GitHub Actions vetting | no | no | no | **met** by driving zizmor and pinact | test-cases 4 |
| Provenance and maintainer signals | partial | no | prose | **met** by `gh api` facts and Scorecard | — |
| Coverage report (what no scanner read) | its own gaps | no | no | **beaten**: margin 1 | test-cases 1, native `pyc-hold` |
| Verdict as install terms tied to Claude Code controls | no | no | partial | **beaten**: margin 2 | test-cases 3, 6 |
| Re-vet on update (diff since the pinned SHA) | no | descriptions only | no | **beaten**: `revet` diffs the whole tree and both tree hashes | test-cases 8 |
| Load-time and installer writes (skill `!` shell, hooks, `CLAUDE.md` blocks, git hooks) | partial | no | partial | **beaten**: rules `skill-shell`, `installer-writes-config` | test-cases 5, 9 |
| Runs offline, no account | yes | no | yes | **met** | — |

**Named margins.**
1. **One ledger across every reader and every kind.** Each file has a row; bytecode, archives,
   binaries and files over 1 MB are UNREAD; an UNREAD executable kind makes PASS impossible. Case: test-cases 1
   and native `pyc-hold` (a skill with a `.pyc` and a 2 MB companion must
   come back HOLD with both files UNREAD).
2. **Install terms tied to Claude Code's own controls.** Every PASS or CONDITIONAL names the SHA,
   auto-update off, and per-finding terms (`deniedMcpServers`, `disableSkillShellExecution`,
   `defaultEnabled: false`, deny rules for `bin/`). Cases: test-cases 3 and 6; script test
   `test_every_pass_or_conditional_carries_sha_and_autoupdate`.

**Iterate proposals.**
- Static scan: run cisco skill-scanner's static analyzers as the default second reader when
  installed, so two scanners can agree without the network.
- MCP scan: parse server source for the tool descriptions it would register, so tool poisoning is
  read without starting the server.
- Actions: feed pinact's resolved SHAs straight into the `pin-action` terms when a token is present.
- Provenance: record a maintainer-signal snapshot beside the pin so `revet` can show what changed in
  the maintainers as well as the code.
- Coverage: read oversized text files in chunks with the red-flag rules, so "oversized" stops
  meaning "unread by everyone" for text.
- Terms: emit gatewarden's rule list as a machine-readable block gatewarden can take as input.
- Re-vet: hash the tree of an installed plugin's cache copy and compare it with the pinned tree.

**Retire condition.** Retire when one scanner covers skills, plugins, MCP servers and Actions with a
coverage report and install terms, or when Claude Code ships an install-time vet that pins, scans and
reports skipped files itself.

**Verdict: PARITY + MARGIN**, as an orchestrator. Name collision SOFT (trustwarden.ai, an identity
product for agents; trustwarden.ca, a security firm; an empty GitHub repository; none on npm, PyPI or
crates.io; searched 2026-09-28).

## Adapted ideas (no text or code copied)

The review order (marketplace source, details pane, hooks, `.mcp.json`, `bin/`) follows the Claude
Code plugin security page. SHA pinning with a version comment follows pinact's convention.
Per-server consent before contact and link-local refusal follow snyk agent-scan's design. Reading a
scanner's report by file role and matched string is this pack's own doctrine (skillwright rubrics).
Added 2026-10-08 (K4 C4, ideas from a review of popular public skills, written in our own words):
Sentry's skill-scanner (`getsentry/skills`, Apache-2.0; its SKILL.md read for what it
checks and runs) as an optional, vetted second reader; lockfile supply-chain checks, credited to
Trail of Bits' supply-chain skills; the copied-name check, from the review's finding that five
look-alike "superpowers" packs showed 210k to 695k installs. Nothing was installed.
Licences: the docs are Anthropic's published documentation; the tools are each under their own
licence and are run, never vendored.
