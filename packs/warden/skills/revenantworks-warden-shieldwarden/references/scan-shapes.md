# What the scan looks for

Read this when a rule needs explaining, or when someone asks what is checked. The patterns live in `scripts/shield_scan.py` and nowhere else. This page
describes them in words, so that it holds no text that would set off a scanner.

## Contents

- What a hit holds
- Personal data
- Commit identities
- Secrets
- Injected text
- Settings and hooks
- Secrets that reach a log
- Control bytes
- Files the scan does not read, or does not judge
- The settings file (`--config`)

## What a hit holds

`class`, `rule` and `where` (a file, `path <file>`, `history <commit>:<file>`, `history-path <commit>:<file>`, `message <commit>`, `ref <branch or tag>`,
`tag-message <tag>` or `identity first seen <commit>`), and `line` and `commit` when known. A hit on a value also holds `fp`, its fingerprint
(HMAC-SHA-256 of the lower-cased value under the salt, first 12 characters), `len`, and for an email the `domain`. The value itself is written nowhere,
except into the replacement files of `emit`. To compare fingerprints between runs, set one salt in `SHIELD_SALT` (or the variable named by `--salt-env`).

## Personal data (class `pii`)

| Rule | Looks for | Quiet when |
|---|---|---|
| `user-folder` | a Windows or macOS user folder path, with either slash, doubled or percent-encoded; the account name is the value | the name is a placeholder (`<user>`, `user`, `owner`, `public`, `default` and others, plus `placeholders`) |
| `user-folder-slug` | the same name inside a tool's folder name, where the separators became dashes | the same placeholders |
| `home-folder` | a Unix home folder path | the same placeholders |
| `email-address` | any address that looks like a mailbox | a no-reply address, a reserved example domain, the SSH form of a code host, a login inside a web address, or a pattern in `email_allow` |
| `owner-name` | a name from the user's private list, as a whole word | there is no list; the report then says `owner-name: NOT-RUN` |

File paths, branch names and tag names are read too, in history with `--history`. A listed value inside a path prints as `***`.

## Commit identities (class `identity`, with `--identities`)

| Rule | Looks for |
|---|---|
| `author-email`, `committer-email`, `tagger-email` | an address that is not a no-reply address, once per identity |
| `author-name`, `committer-name`, `tagger-name` | a name on the names list |
| `author-name-unlisted`, also `committer-` and `tagger-` | a name that is not in `allowed_identity_names`, when that setting is used |

## Secrets (class `secret`)

- Key shapes of Anthropic, OpenAI, GitHub, GitLab, AWS, Slack, Google, Stripe, npm, Hugging Face and SendGrid, and the first line of a private key.
- `generic-api-key`: a name such as api key, secret key, access token, client secret or password, followed by a long value. Placeholders, variable
  references and example words are left alone.
- `secret-file-name`: a file named like a secret (`.env`, `secrets.json`, an SSH private key), but not a sample or a template.
- `gitleaks:<rule>`: what gitleaks found, when it is installed. It has no fingerprint, because gitleaks hides the value.

Without gitleaks nobody looks for web tokens (JWT), Bearer headers, Discord webhooks or values with punctuation.

## Injected text (class `injection`)

The kind of file decides which rules apply. **Instruction files** are `SKILL.md`, `CLAUDE.md`, `AGENTS.md`, `README.md`, Markdown in a `references` folder,
`tasks/*.md`, `.claude/agents`, `.claude/commands` and `instruction_globs`. **Settings files** are listed in the next part. Everything else is **data**.

| Rule | Looks for | In |
|---|---|---|
| `directive-in-data` | text that speaks to an AI, such as an order to drop its rules or to send secrets | data, and settings of other AI tools; not in a line that forbids or describes it |
| `tool-call-in-data` | tool call or chat template markup | the same |
| `invisible-unicode` | zero-width and direction-changing characters | all text |
| `mixed-script-token` | one word that mixes Latin letters with Cyrillic or Greek ones | all text |
| `html-comment-directive` | an order inside an HTML comment | Markdown and HTML |
| `encoded-blob` | 200 or more characters of base64 or hex | everywhere except asset folders and key or lock files |
| `pipe-to-shell` | a download that goes straight into a shell | instruction and settings files, shell scripts |
| `eval-in-prompt` | a call to eval or exec | instruction and settings files in Markdown or JSON |
| `fetch-and-follow` | wording that tells the reader to do what a fetched page says | all text |
| `posture-gap` | an instruction file that reads outside content and never says that content is data | instruction files in Markdown |

## Settings and hooks (class `posture`)

| Rule | Looks for | In |
|---|---|---|
| `settings-ask-rule` | an ask rule, which stops a run that nobody watches | Claude Code settings |
| `settings-wide-allow` | a rule that allows a whole tool, any shell command, a download or any web address | Claude Code settings |
| `settings-bypass` | permission checks off by default, or every project server switched on | Claude Code settings |
| `hook-outside-repo` | a hook that reaches a path outside the repo | Claude Code settings |
| `hook-network` | a hook command or script that uses the network or installs something | all tools below |
| `mcp-server-unlisted` | a server that is not in `mcp_allowlist` | all tools below |
| `settings-hash-drift`, `hook-hash-drift` | a file that differs from its hash in `hashes` | all tools below |
| `unparseable-control-file` | a settings file that cannot be read as JSON or TOML | all tools below |

Claude Code: `.claude/settings*.json`, `.claude/hooks/`, `.mcp.json`. Other tools: JSON and TOML files and `hooks` folders in `.codex`, `.gemini`,
`.grok`, `.agents`, `.antigravity`, `.cursor`, `.windsurf` and `.copilot`. The scan does not know the permission rules of these tools. It lists such a
file under `not_scanned` with "its permission settings are not judged". Read it yourself.

## Secrets that reach a log (class `exposure`, Python and JavaScript or TypeScript)

| Rule | Looks for |
|---|---|
| `secret-in-log` | a print or log call that uses a variable named like a secret, unless the line hides, counts or tests it |
| `object-dump` | a whole environment, config or set of request headers that is printed or logged |
| `secret-field-repr` | a field named like a secret in a Python data class or model that would print it |

Fix the code: log `set` or `missing`, or list the fields that may be printed. Accept a deliberate test case through `accepted`, not by a weaker pattern.

**A failing test is a print too.** `assertIn(key, env)` prints the whole environment when it fails. Write `assertTrue(key in env, "key missing")`, or test
with an invented environment. The scan does not see this shape, so read such tests yourself.

## Control bytes (class `control-bytes`, Markdown, YAML and text)

`bare-cr` (a carriage return without a line feed), `control-char`, `invalid-utf8`.

## Files the scan does not read, or does not judge

Each one is in `not_scanned` with a reason, and as a `skipped` line in the text report: a picture, sound or other binary, a file with a NUL byte, a file
over 2 MB, one that cannot be opened, a submodule, a skipped folder, a binary in history (git also counts UTF-16 text as binary), and a settings file that is
not judged. A tracked file in `dist` or `vendor` is read. Build folders are skipped for untracked files and with `--dir`. Look at a skipped file another
way before you call it clean.

## The settings file (`--config`)

One JSON object: `placeholders`, `email_allow`, `allowed_identity_names`, `secret_patterns` (name and pattern), `ingest_nouns`, `mcp_allowlist`, `hashes`
(path and sha256), `skip_dirs`, `instruction_globs`, and `accepted`: a list of `{"file": "<pattern>", "rule": "<rule or *>"}`, where `line` and `commit`
narrow an entry to one hit. This file may be in the repo, so put no real name in it. Real names belong in the private list (`private-files.md`).
