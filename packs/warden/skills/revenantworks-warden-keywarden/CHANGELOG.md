# Changelog — revenantworks-warden-keywarden

## [1.0.14] — 2026-12-24

- Evals: the runs of the native suite stand in `evals/RESULTS.md`, one line a run, with the version, the CLI and the full model id. No text of the skill changes. A sentence that said nothing had run is gone.

## [1.0.13] — 2026-12-24

- API key runbook: 1Password ships a Claude Code plugin for the swap step. Its MCP server and
  mounted `.env` files run on Mac and Linux only; this skill never installs it, and trustwarden
  vets a vault server first.

## [1.0.12] — 2026-12-24

- Platform facts, tool surface and parity register read again. Claude's cloud environments call
  API credentials network secrets now, and Team and Enterprise have them too; the runbooks, stores
  page and case 10 follow.
- Git Credential Manager's `cache` store is macOS and Linux only; the page listed it for Windows.
- `cmdkey` checked against Microsoft's page. nopeek is now a command runner, not a redactor.

## [1.0.11] — 2026-12-23

- `preflight.py check` reads a very long command in under a second instead of stalling, follows every `from os import`, and `run` masks a named value with a third item behind it

## [1.0.10] — 2026-12-23

- the description names designing a routine's credentials as agentwright's; same length

## [1.0.9] — 2026-12-23

- `preflight.py check` flags more commands that print a stored value: `git diff`, `git show` and
  `git log -p` on a secret file, `find -exec cat`, `sort`, `tac`, `base64`, `od` and `uniq`,
  `kubectl get secret -o=yaml`, `printenv` of any secret-named variable,
  `aws secretsmanager get-secret-value`, `aws ecr get-login-password` not piped to a login,
  `az keyvault secret show`, `heroku config` and `vault kv get`.
- `dangerous-shapes.md` lists them, inside the same budget.

## [1.0.8] — 2026-12-23

- `preflight.py run` masks the quoted fields `token`, `password` and `secret`, a header written as a
  pair (`('Authorization', 'Bearer …')`), and the bytes form of both. A number, an empty field and a
  list of field names stay as they are.
- `failure-paths.md` names every masked field. `tool-surface.md` no longer points at a line that
  left SKILL.md.

## [1.0.7] — 2026-12-23

- `preflight.py check` flags `list(os.environ.values())`, `sorted(os.environ.items())`, a loop over
  the items, `console.log({env: process.env})` and names imported with `from os import environ`.
  Names only, a set or not test, and an environment handed to a child process stay quiet.
- It no longer flags a `grep`, `rg` or `git grep` for `os.environ` or `process.env` in code. A line
  that also names an interpreter keeps the finding.

## [1.0.6] — 2026-12-23

- the scripts carry the skill's version again, which the member's own test checks; the mods page names both things the mods refuse: a placeholder over a real secret, and a write of their own switch file

## [1.0.5] — 2026-12-23

- The always-read text is back under its size limit. The failure paths and what the wrapper cannot
  mask moved to `references/failure-paths.md`, read when no row of the table matches or a command
  runs wrapped.

## [1.0.4] — 2026-12-23

- The inventory finds a token in an MCP server's args, url or custom key header, a secret inside an
  env value (a URL password, a token query), the `_SK`, access-key and private-key names, and Stripe
  keys. It reads UTF-16 and BOM env files.
- A file the inventory could not read gives exit 3, never a clean exit 0.
- The skill says which stores it covers and names the ones it does not. `wincred` runs only after
  the user agrees.
- rotate: one fixed `SHIELD_SALT` for the whole rotation; a last check under a per-run salt is
  NOT-RUN.
- tool-surface: the sandbox and environment-scrub facts are re-read. SOURCES names Dev Machine Guard
  as the rival for the location inventory.
- evals: new native case `behaviour-rotate-consumers`.

## [1.0.3] — 2026-12-23

- `preflight.py check` flags more commands that print a secret: `grep`, `sed`, `awk`, `jq` and other
  search verbs on a secret file; `.mcp.json`, `.claude.json`, Claude settings and Docker config as
  secret files; `printenv NAME`; an inline script that reads a secret variable; the cloud CLIs'
  print-token commands; an opaque value typed into a header or a secret-named variable.
- A command that matches no rule now gets `NO-KNOWN-SHAPE` instead of `SAFE`. It exits 0 as before.
- `preflight.py run` also masks JWTs, cookies, quoted and JSON header fields, token queries, every
  word of an authorization value, a URL password without a user, and the URL-encoded and
  JSON-escaped forms of a known value.
- `preflight.py run` no longer crashes when the console cannot show a character of the output.
- dangerous-shapes: the table, and what the check and the wrapper still miss, match the scripts.
- The version the scripts print matches the skill version, and a test keeps it so.

## [1.0.2] — 2026-12-05

- Fingerprints use HMAC-SHA-256 of the value under the salt (first 12 hex) instead of a salted
  SHA-256, through the pack's shared `warden_keyed.py`. The inventory report says so in a new
  `fingerprint` field. A fingerprint from an older report won't match a new one, so re-run the
  inventory before you compare. A random per-run salt is now 32 bytes.

## [1.0.1] — 2026-11-24

- scope-recipes: a permission named in an owner step is checked against GitHub's fine-grained
  list first; check runs are out of a fine-grained token's reach (#0662). gh's active account is
  global across sessions, a private-repo 404 is an account check first, and `GH_CONFIG_DIR` per
  account routes calls without the switch (#0721).

## [1.0.0] — 2026-10-01

First public release. Knows where every credential on a Windows dev machine lives, what each one
may do, and how to replace it, and never shows a value.

Description cut to about 600 characters, main use case first (2026-10-08).

### What it does

- Inventory: Windows Credential Manager, Git Credential Manager, gh, `.env` files, the `env` blocks
  in Claude Code settings, the `env` and `headers` of MCP servers in `.mcp.json`, and cloud
  environments, as fingerprint rows (salted hash, length, class name), plaintext risks first.
- Rows that share a fingerprint are linked, so a rotation has a checklist of every consumer.
- Scope: what a GitHub token may do, read from headers only, and the least grant to cut it to;
  which gh account is active, and switching between two accounts.
- Rotate: consumer checklist, new value, swap, verify, one revoke command for the owner,
  re-inventory. Runbooks for a PAT, OAuth, an API key, an SSH key, a routine and Credential Manager.
- Leak: rotation first; the history half goes to shieldwarden.
- Preflight: what a command prints on success, failure and crash, with a safe rewrite; a masking
  wrapper runs a command whose failure output is unknown.
- Drives 1Password `op` and Bitwarden `bw` or `bws` when present.

### Entry points

- `inventory [roots]` (changes nothing), `scope`, `rotate <credential>`, `leak`,
  `preflight "<cmd>"`, `refresh` (re-reads the dated tool facts).

### Scripts

- `cred_inventory.py`, `preflight.py` (`check` and `run`), `scope_check.py`, with `kw_common.py`
  for fingerprints, prefix classes, masking and crash reporting (Python 3 stdlib; run, never read).
- `test_keywarden.py`: 36 cases; canaries built at run time, asserted absent from stdout, stderr and
  JSON on the success path, a failing command, a traceback and a crash.

### Safety rules

- Never prints, logs, writes or commits a value, and never reads a secret file into the
  conversation.
- Never asks for a secret in chat; sign-ins happen in the owner's own terminal.
- Never issues or revokes a credential; one command or one page per step.
- Never writes a filled `.env`: a references-only `.env.tpl`, or injection at run time.
- No admin rights; no network except `gh api` in `scope_check.py`. Optional tools are never
  installed by the skill (`references/install-walkthrough.md`).

### Integrations

- Scanning files or history is shieldwarden's; allow, deny and hook rules gatewarden's; a routine's
  credential design agentwright's; a vault's MCP server is vetted by trustwarden first; which email a
  commit uses is shieldwarden's.
