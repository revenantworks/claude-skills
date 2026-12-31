# Install terms: what a yes comes with

> **Last verified: 2026-12-24.** Checked every 90 days (`volatile.json`). The Claude Code settings named here were read that day in its docs. The
> same settings in Codex, Antigravity and Grok Build are not checked: say what must hold, and let the user find the switch in that tool.

**Read this file when:** the verdict is PASS or CONDITIONAL.

A PASS or CONDITIONAL always carries **the commit to pin and auto-update off**. A HOLD carries reasons, no terms. A FAIL has none. This skill
names terms. The user installs, and gatewarden writes any permission or settings rule. Finish the vet before you show an install command: in
Claude Code `/plugin install` runs at once.

## Always

| Term | What must hold | In Claude Code |
|---|---|---|
| `pin-sha` | this commit is installed and no other | a marketplace entry's `github`, `url` or `git-subdir` source takes `sha`, the full 40 characters; it wins over `ref`. An `archive` source takes `sha256` |
| `auto-update-off` | the files you vetted do not change by themselves | `/plugin`, Marketplaces, the marketplace, Disable auto-update. On by default only for the official names and claude.ai marketplaces |
| `read-only-copy` (skills) | a copy of the pinned files, not a live clone that can be pulled | the same |
| `inventory-match` (plugins) | after the install only the parts you vetted are there | `claude plugin details <name>` prints a `Component inventory` |
| `default-enabled-false` (your own marketplace) | the plugin stays off until the list matches | `defaultEnabled: false` in the entry, then `claude plugin enable <name>` |

## By finding

| Rule id | Term | In Claude Code |
|---|---|---|
| `hook-present`, `skill-hooks` | every hook command was read and stands in the report. Hooks run with your full rights | permission rules and the sandbox do not cover hooks |
| `skill-shell`, no network call (with one it is FAIL) | a skill line that runs a command when the skill loads is switched off, or you accept each command by name | `disableSkillShellExecution: true` |
| `skill-allowed-tools` | the skill's own tool grant is taken out of your copy, or you accept each tool by name | `allowed-tools` lasts until your next message |
| `mcp-stdio`, `mcp-remote`, `mcp-local-url` | each server stays off until you approve it by name. A local server is a program on your machine; a remote one receives the tool calls | `deniedMcpServers`, or `disabledMcpjsonServers` for a project's `.mcp.json`; `enableAllProjectMcpServers` stays off |
| `bin-on-path` | programs the job does not need are denied | each enabled plugin's `bin/` joins the shell's PATH; permission rules apply |
| `network-external` | list each host and what is sent; deny what the job does not need | |
| `network-internal` | name what listens on that port and whether it sends data on; vet it too | |
| `unpinned-action` | replace `owner/repo@tag` with the commit, the version in a comment. The user finds the commit on the release page, or with pinact and GitHub's API | |
| `install-scripts`, `installer-present` | no installer runs on this machine. A first run goes to `sandbox.md` | |
| `no-lockfile`, `lockfile-no-integrity`, `unpinned-requirement` | install only from a lockfile with exact versions and hashes (`npm ci`, `pip install --require-hashes`). A changed dependency is a `revet` | |
| `licence-restricts`, `no-licence` | ideas only, no code or text; cite the source | |
| `weights-licence` | run `licence` for each model file. The repo's licence covers the code only | |
| any pickle file | load it with `torch.load(weights_only=True)`, or convert it to safetensors in a sandbox | |
| a scanner NOT-RUN | name the missing reader; the verdict rests on the others | |

## Rules for gatewarden

End a CONDITIONAL with this list: the setting, the value, the finding it answers.

```
Rules for gatewarden
- deniedMcpServers: add "<server-name>" until approved by name   (mcp-stdio in .mcp.json)
- disableSkillShellExecution: true                               (skill-shell in SKILL.md:41)
- permissions.deny: Bash(<plugin-bin-tool>:*)                    (bin-on-path, not needed)
```

These are Claude Code's names. For another tool, write what must be off or denied in plain words. gatewarden decides file and syntax. Without
gatewarden the list goes to the user, marked "not yet applied". Settings that only an organisation can set (`strictKnownMarketplaces`,
`blockedMarketplaces`, `disableCommandPluginSources`, `allowManagedHooksOnly`) are named for an administrator, never as a personal setting.
