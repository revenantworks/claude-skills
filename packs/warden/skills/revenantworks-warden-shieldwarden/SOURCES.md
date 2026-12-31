# Sources: shieldwarden

> **Last verified: 2026-12-24** (a calendar page, read again every 90 days, see `volatile.json`). A line with another date was not read again.

Every page was read as data. No text or code of another project was copied.

## What the steps follow

| Source | Used for |
|---|---|
| GitHub Docs, "Removing sensitive data from a repository" | replace a secret first; a rewrite is for what cannot be replaced; what the host keeps |
| git filter-repo, its manual page | the replacement files, `--mailmap`, `--refs`, `--invert-paths`, the commit map |
| gitleaks, its README | `git` and `dir`; `detect` is hidden since 8.19; `--redact` and the JSON report |
| git, `Documentation/config.adoc` | how `user.email` is chosen, `includeIf`, `user.useConfigOnly` |
| GitHub Docs, email addresses, and blocking pushes that expose your email | the no-reply address; "we'll check the most recent commit" |
| code.claude.com, settings reference | the `attribution` setting of Claude Code |

That a rewrite with `--refs` leaves the old commits under `origin/` in the clone, and that tags must be named, comes from this skill's own test
(2026-12-31, `scripts/test_rewrite_tools.py`), not from a page.

## Key stores and vault programs

| Fact | Source |
|---|---|
| storage of gh, `--show-token`, `GH_TOKEN`; limits of fine-grained tokens; headers that name rights | cli/cli source, docs.github.com |
| `gh auth status` prints no part of an invalid `GH_TOKEN` | tried on 2026-10-01 with a made-up token |
| Git Credential Manager stores | its docs/credstores.md |
| Docker keeps a login base64-encoded without a store; `list` and `get` of a helper | docs.docker.com/reference/cli/docker/login/, github.com/docker/docker-credential-helpers |
| `op run` hides secrets in the output | 1password.dev/cli/reference/commands/run |
| `bws run`, `bws secret get` | bitwarden.com/help/secrets-manager-cli |
| variables and network secrets of cloud environments | code.claude.com/docs/en/cloud-environments.md |
| `sandbox.credentials`, `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` | code.claude.com/docs/en/sandboxing.md, settings-reference.md, env-vars.md |

Where Codex, Antigravity and Grok Build keep sign-ins and settings: only the folder names and the file names in `references/stores-windows.md` are known here.
Their full formats were not checked. So the scripts look at names and shapes of values, and say "not judged" for the rest.

## Other tools for the same work

Read from their own pages. None was installed or run beside this skill, so nothing here says which one is better.

| Tool | Licence | What it does |
|---|---|---|
| git filter-repo | open source | rewrites history; this skill uses it |
| BFG Repo-Cleaner | open source | a simpler rewriter |
| gitleaks | MIT | finds secrets in history and folders; this skill runs it when it is there |
| trufflehog | AGPL | finds secrets and tests online if they still work |
| GitHub secret scanning and push protection | part of the host | finds secrets on push, in history, issues and pull requests |
| github-sensitive-data-cleanup (daymade/claude-code-skills) | MIT | a skill with a backup, a rewrite and a check, that also pushes |
| git-identity (broneq/bdk) | MIT | sets an identity per repo |
| uktrade/pii-secret-check-hooks | archived | a check before each commit |
| GitGuardian ggshield | needs an account | looks at commands and output while an AI tool runs |
| nopeek (spences10) | | runs one command with chosen keys |
| 1Password's plugin for Claude Code | | its server and mounted `.env` files run on Mac and Linux only |
| dev-machine-guard (step-security) | | lists which AI tools and servers keep a key on disk |

## Ideas, in this skill's own words

| Idea | Credit |
|---|---|
| secrets that reach a log or a dump | Sentry, `secret-serialization` (getsentry/skills, Apache-2.0) |
| a check before a repo goes public | Trail of Bits, `open-sourcing` (trailofbits/skills, CC-BY-SA-4.0, ideas only) |
| a view of identity settings that disagree | git-identity (broneq) |
| reading messages and branch names, not only files | claude-ops, pull request 990 (Lifecycle-Innovations-Limited, read 2026-09-28, gone since) |
| a list of hits that are known to be fine | uktrade/pii-secret-check-hooks |

## When to retire this skill

When one maintained tool finds secrets, personal paths, names and commit identities without showing them, reads the settings of AI tools, and works
without a network.
