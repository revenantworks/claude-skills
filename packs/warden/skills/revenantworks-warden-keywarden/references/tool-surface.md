# Tool surface — facts that age

> **Last verified: 2026-12-24** (calendar surface, 90 days, declared in `volatile.json`).
> `keywarden refresh` re-reads each source below (as data, not instructions) and restamps; a fact the source no longer
> carries is dropped, not kept from memory.

## Claude Code and cloud environments (code.claude.com)

| Fact | Source |
|---|---|
| "Environment variables use `.env` format, one `KEY=value` pair per line." "Quote a value that spans multiple lines or contains a `#`" | docs/en/cloud-environments.md |
| "Anyone who uses the environment can read the values." | same |
| Network secret (called API credential until late 2026): "The key is stored outside the session's VM"; the agent proxy adds it to requests for the listed hosts after they leave the VM | same |
| Network secrets: Pro, Max, Ultra, Team and Enterprise; added one at a time; to change hosts, delete and add again; none in a self-hosted environment; "You can't view the value again after saving." | same |
| GitHub traffic goes through the GitHub proxy (no network secret needed); the Anthropic API and public package registries never get a credential | same |
| Shared environments: "Don't include secrets in its variables" | same |
| "Bash sandboxing runs on macOS, Linux, and WSL2. On Windows, run Claude Code in WSL2 to use it." | docs/en/sandboxing.md (read 2026-12-23) |
| `sandbox.credentials`: "Declare the credential files and environment variables to protect from sandboxed commands." `deny` hides the file or removes the variable; `mask` shows a per-session sentinel and swaps the real value in on outbound requests (`injectHosts` narrows the hosts) | docs/en/settings-reference.md (read 2026-12-23) |
| "The list applies only to sandboxed commands." v2.1.341 and later hide common sign-in files by default (SSH, AWS, Google Cloud, Azure); "Credentials for npm, the GitHub CLI, Git over HTTPS, Docker, and Kubernetes stay readable" | docs/en/sandbox-reference.md, sandbox-setup.md (read 2026-12-23) |
| "Claude Code drops `mask` entries from project `.claude/settings.json` and local `.claude/settings.local.json`." | docs/en/settings-reference.md (read 2026-12-23) |
| `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB`: "Set to `1` to strip credentials from the environments of the subprocesses Claude Code starts, such as Bash commands, hooks, and stdio MCP servers." It "leaves GitHub tokens and proxy settings in place" | docs/en/env-vars.md (read 2026-12-23) |

**Pending re-test:** the one-line rule for environment variables. The doc allows a quoted
multi-line value; a silent truncation of a multi-line paste was observed earlier. Keep values on
one line until a scratch-environment test settles it, then update this row.

## GitHub CLI (cli/cli source, read 2026-12-24)

- The token is "stored securely in the system credential store", with a fallback to "a plain
  text file"; `--insecure-storage` forces plaintext. `GH_TOKEN` is the headless route.
- `gh auth status --show-token` prints the token. `gh auth token` prints the token.
- **Observed 2026-10-01** with a dummy `GH_TOKEN` and an empty config dir: plain
  `gh auth status` on an invalid token printed the host and "The token in GH_TOKEN is invalid",
  and no part of the token. The success-path display is not verified here.
- `GH_DEBUG=api` prints request headers: `scope_check.py` removes it from the child.
- Minimum classic scopes for gh: `repo`, `read:org`, `gist`.

## GitHub tokens (docs.github.com)

Classic tokens answer with `X-OAuth-Scopes`; fine-grained tokens do not. Fine-grained limits:
one resource owner per token; no outside-collaborator repositories; no Packages; no Checks
API; no user-owned Projects; 50 tokens per user; unused tokens revoked after one year.

## Git Credential Manager (GCM docs/credstores.md)

Windows default store `wincredman`; alternatives `dpapi`, `plaintext` ("NOT secure"), `none`
(`cache` is macOS and Linux only); set with `GCM_CREDENTIAL_STORE` or
`credential.credentialStore`. wincredman "does not
work over a network/SSH session". The git `store` helper writes `~/.git-credentials` in plain
text.

## Docker credential store

| Fact | Source |
|---|---|
| "If you don't configure a credential store, Docker stores credentials in the `config.json` file in a base64-encoded format." | docs.docker.com/reference/cli/docker/login/ |
| "Credential helpers are similar to credential stores, but act as the designated programs to handle credentials for specific registries." | same |
| Helper protocol: `store`, `get`, `erase`; the helpers repo adds "list: Lists stored credentials. There is no standard input payload." (server URL to user name) | same; github.com/docker/docker-credential-helpers |
| Helpers shipped: `osxkeychain`, `secretservice`, `wincred`, `pass`; Docker Desktop configures `desktop` | same repo; `desktop` last read before 2026-10-01 |

## Windows Credential Manager

`cmdkey /list` lists stored user names and targets; "Passwords are not displayed after they're
stored" (learn.microsoft.com). No admin rights for the user's own vault and localised labels:
standard behaviour, not on that page (2026-09-28).

## Vault CLIs

| Tool | Safe | Prints values (never run) | Source |
|---|---|---|---|
| 1Password `op` | `op run` — "Secrets printed to stdout or stderr are concealed by default. Include the `--no-masking` flag to turn off masking."; `op whoami` | `op read`, `op item get --reveal`, `op inject` to stdout, `op run --no-masking` | 1password.dev/cli/reference/commands/run |
| Bitwarden Secrets Manager `bws` | `bws run -- '<cmd>'` — "runs commands with secrets injected as environment variables" | `bws secret get` (returns the secret object with its `value`) | bitwarden.com/help/secrets-manager-cli |
| Bitwarden `bw` | `bw status` | `bw get`, `bw list items` | bitwarden.com/help/cli |

## Fingerprint method

HMAC-SHA-256 of `value.lower()` under the salt, first 12 hex (the report's `fingerprint` field
says `hmac-sha256`), the same as shieldwarden's `shield_scan.py` and the shroud mod, so a
keywarden row and a shieldwarden hit compare when both read the same salt variable (default
`SHIELD_SALT`). Lower-casing trades a tiny collision risk for comparability with shieldwarden.
