# Key stores and vault programs: dated facts

> **Last verified: 2026-12-24.** Each fact names its source. Read the source again after 90 days, and drop a fact that it no longer states.

Read this when an answer depends on what a store or a program does.

## GitHub CLI and GitHub tokens (cli/cli source, docs.github.com)

- gh keeps the token in the system's store and falls back to a plain text file. `--insecure-storage` forces the text file. `GH_TOKEN` overrides both.
- `gh auth token` and `gh auth status --show-token` print the token. `GH_DEBUG=api` prints the request headers; `scope_check.py` switches it off.
- With a made-up, invalid `GH_TOKEN`, `gh auth status` printed no part of it (tried on 2026-10-01). With a valid token this was not tried.
- gh needs at least the classic rights `repo`, `read:org` and `gist`.
- Classic tokens answer with `X-OAuth-Scopes`, fine-grained ones do not. A fine-grained token belongs to one owner. It has no access to repos where you are
  an outside collaborator, to Packages, to Checks or to a user's own Projects. Tokens that nobody uses are cancelled after a year.

## Git Credential Manager (its docs/credstores.md)

The Windows default is `wincredman`. Others are `dpapi`, `plaintext` (not safe) and `none`. `GCM_CREDENTIAL_STORE` or `credential.credentialStore` sets it.
`wincredman` does not work in a network or SSH session. Git's own `store` helper writes `~/.git-credentials` in plain text.

## Docker (docs.docker.com, docker/docker-credential-helpers)

Without a credential store, Docker keeps the login base64-encoded in `config.json`. That is not encryption. A helper's `list` returns server addresses and user
names; `get` returns the secret. Docker Desktop sets the helper `desktop`.

## Windows Credential Manager (learn.microsoft.com)

`cmdkey /list` shows targets and user names, never a password.

## Vault programs

| Program | Safe | Prints values, never run | Source |
|---|---|---|---|
| 1Password `op` | `op run` (hides secrets in the output), `op whoami` | `op read`, `op item get --reveal`, `op inject` to the screen, `op run --no-masking` | 1password.dev/cli/reference |
| Bitwarden Secrets Manager `bws` | `bws run -- '<command>'` | `bws secret get` | bitwarden.com/help/secrets-manager-cli |
| Bitwarden `bw` | `bw status` | `bw get`, `bw list items` | bitwarden.com/help/cli |

## Only in Claude Code (code.claude.com)

Other tools: not checked.

- **Cloud environments.** Everyone who uses the environment can read its variables. Write one `KEY=value` per line and put quotes around a value with a `#` or
  several lines. A line cut off without a warning was seen once, so keep values on one line. A **network secret** is safer: the key stays outside the
  session and is added to requests for the hosts you list. It cannot be read or edited after saving, so delete it and add a new one. GitHub needs none.
- **Sandbox.** `sandbox.credentials` hides a file or a variable from commands in the sandbox (`deny`), or shows a stand-in (`mask`; not from a project's own
  settings file). It works on macOS, Linux and WSL2, not on plain Windows. The sign-in files of npm, gh, git, Docker and Kubernetes stay readable by default.
- **`CLAUDE_CODE_SUBPROCESS_ENV_SCRUB=1`** removes keys from the variables of commands, hooks and servers that Claude Code starts. GitHub tokens stay.
