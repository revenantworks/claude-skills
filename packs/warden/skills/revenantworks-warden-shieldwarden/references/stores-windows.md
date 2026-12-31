# Where keys are stored, and what `keys` can read

Read this for `keys`. The names in the first column are the values of `--stores`. `wincred` works on Windows only; the other stores work on every system.
Dated facts about each store are in `credential-tools.md`.

| Store | Where | How it is read | Value readable here? | Plaintext risk when |
|---|---|---|---|---|
| `files` | `.env`, `.env.*` under each `--root` | key=value lines; keys with a secret-like name or a token-shaped value | yes, fingerprinted | a literal value (not `op://…`, `${VAR}`, `$VAR`, `%VAR%`, `<placeholder>`) |
| `files` | `.claude/settings.json`, `.claude/settings.local.json` (project and `~/.claude`) | the `env` block | yes, fingerprinted | any literal secret; every program that Claude Code starts gets it |
| `files` | `.mcp.json` (project), `~/.claude.json` (user and per-project MCP servers) | each server's `env`, `headers`, `args` and `url` | yes, fingerprinted | a literal key |
| `files` | sign-in and settings files of AI tools, see the next table | names and shapes of all values in the file | yes, fingerprinted | a literal secret |
| `env` | the current process environment | secret-named variables | yes, fingerprinted | always reported; a value set machine-wide reaches every child process |
| `wincred` | Windows Credential Manager (the user's own vault) | `cmdkey /list`: target names, type, whether a user is set | **no** (names only) | never, by itself; it is the safe store |
| `gcm` | Git Credential Manager settings | `git config --global credential.helper` and `credential.credentialStore`, `GCM_CREDENTIAL_STORE` | n/a | helper `store`, or credential store `plaintext` |
| `gcm` | `~/.git-credentials` | `scheme://user:secret@host` lines; host kept, user dropped | yes, fingerprinted | always (it is a plaintext file) |
| `gh` | gh's `hosts.yml` (`GH_CONFIG_DIR`, else `%APPDATA%\GitHub CLI`, else `~/.config/gh`) | `oauth_token:` lines per host | yes when present | a token in the file (gh fell back to plaintext, or `--insecure-storage`) |
| `docker` | Docker's `config.json` (`DOCKER_CONFIG`, else `~/.docker`) | `credsStore`, `credHelpers` per registry, `auths` entries (`auth`, `identitytoken`, `registrytoken`, `password`) | inline `auths` values, fingerprinted | an inline value in `auths` (no store configured: Docker keeps the login base64-encoded in the file) |
| `docker` | the helper's `list` (`--docker-list`, or a saved `--docker-list-file`) | server URL to user name; the user name is dropped | **no** (server names only) | never, by itself |

## The files of AI tools

| Tool | Read | Not read |
|---|---|---|
| Claude Code | `.claude/settings*.json`, `.claude/.credentials.json`, `.claude.json`, `.mcp.json` | chat logs |
| Codex | JSON and TOML in `.codex`, such as `auth.json`, `config.toml` and `hooks.json` | logs, history, databases |
| Antigravity and Gemini | JSON in `.gemini` and `.antigravity`, such as `oauth_creds.json` and `settings.json` | the same |
| Grok Build | JSON and TOML in `.grok`; the names of its files were not checked | the same |

`.agents`, `.cursor`, `.windsurf` and `.copilot` are read in the same way. A file that is named like a sign-in or settings file but has another format gives a
`not_read` row and exit 3. Other files directly in the folder are named under `not_judged`. Folders for skills, plugins, sessions and prompts are left out.

## Not on this computer

List these by name from the user's screen: variables and secrets of cloud environments, and keys of scheduled jobs. For a cloud environment prefer a secret
that the session never holds (`credential-tools.md`).

## What to know before you run it

- Links are not followed. `.git`, `node_modules`, virtual environments and build folders are skipped. It goes 6 folders deep (`--max-depth`).
- A broken JSON or TOML file is listed under `not_read` with the reason, never with its text. TOML needs Python 3.11.
- `cmdkey` answers in the language of Windows, and the script reads English only. In another language it says "no Target lines". Read a saved list with
  `--cmdkey-file`.
- In a network or SSH session `wincred` cannot be read. Report NOT-RUN, not empty.
- `wincred` and the Docker `list` show account and server names, so ask first. `docker` reads only `config.json`, unless you add `--docker-list`. That runs the
  helper's `list`, never its `get`. With the helper `desktop` the logins also show up under `wincred`.
