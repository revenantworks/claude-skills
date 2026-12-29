# Sources and parity register — revenantworks-warden-shieldwarden

> **Last verified: 2026-12-24** — every register below (calendar surface, 90 days, declared in
> `volatile.json`). A row not read again carries its own date. Pages were read as data.

## Primary — what the procedure follows

- **GitHub Docs, "Removing sensitive data from a repository"** (docs.github.com).
  Rotate or revoke first; after that a rewrite is generally not needed for a secret, only for
  data that cannot be revoked. Rewrite with git filter-repo 2.47 or later
  (`--sensitive-data-removal`); force-push (the guide mirrors, the recipes push by name); ask
  Support to purge cached views and pull-request refs; collaborators rebase or re-clone.
- **git filter-repo documentation** (the project's manual page): `--replace-text` and
  `--replace-message` expression files (`literal:` and `regex:` lines, `==>` replacements),
  `--mailmap`, `--refs` (implies `--partial`, so no fetch), `--invert-paths`. The version
  installed here was not checked; `references/tool-surface.md` carries the flags.
- **gitleaks documentation** (project README): `git` and `dir`; `detect` is hidden and deprecated
  since v8.19.0 but still runs; `--redact`, JSON report output, `--exit-code`.
- **The estate's own scanners** (the Sunday sweep's user-path, history, identity, secrets,
  injection and control-byte checks, and the machine git hook's user-folder and no-reply
  rules). Their shapes were ported into this engine so the rules live once; the sweep's
  switch to this engine is a follow-up in the estate repo.

## Parity register *(read 2026-12-24; re-check every 90 days)*

Incumbents doing part of the same core job, from their READMEs and docs; market skills from
search listings. None was installed or run.

| Code | Incumbent | Kind | What it does |
|---|---|---|---|
| FR | git filter-repo | CLI, open source | The recommended history rewriter; text, message and identity replacement; no finding step of its own |
| BFG | BFG Repo-Cleaner | CLI (JVM), open source | Faster, narrower rewriter: delete files, replace text; protects HEAD by default |
| GL | gitleaks | CLI, MIT | Secret scanning over git history and folders; rule packs; redaction; personal data only through a custom rule |
| TH | trufflehog | CLI, AGPL | Secret scanning with live verification of found credentials (network calls to providers) |
| GH | GitHub secret scanning and push protection | host feature | Secrets in history, issues, PRs and wikis, and on push; no path, name or identity rules |
| MS | Market Claude skills wrapping gitleaks or trufflehog, and a few PII regex skills | skills | Wrap a scanner or run a regex pass or pre-commit hook; none found that scans agent surfaces for injection and posture |
| DM | github-sensitive-data-cleanup (github.com/daymade/claude-code-skills, MIT, SKILL.md) | skill | gitleaks plus its own layer and an AI reading step; verified git bundle; filter-repo for text and messages; a verify script; then pushes with a lease itself |

## Margin

What this skill adds over the register, and why each part is worth its weight:

1. **Personal data as a first-class class**: user-folder paths and slugs, home folders,
   names from the private list kept outside every repo (`~/.warden/wordlist.txt`), and commit identities, all reported as salted
   fingerprints. The secret scanners do not target these by default.
2. **Agent-surface checks** in the same pass: injection shapes in data files, a missing
   content-is-data clause in files that ingest untrusted text, ask rules and wide allows in
   settings, network calls in hooks, unlisted MCP servers.
3. **A gated rewrite**: backup bundle, dry run on a fresh clone, a verify step that reuses
   the scanner, and the user's go, with local and published modes. DM has the backup, rewrite
   and verify steps too; this one reports salted fingerprints and never pushes.
4. **One engine for local and cloud surfaces**: exported artifacts, docs and Drive files
   are judged by the same rules as a repo.

Verdict: **build**, 2026-09-28, by the user's gate (name, scope, boundary, never-push,
one engine, all at once).

## Retire condition

Retire or shrink to a thin wrapper when an incumbent covers personal-data paths, names and
identities with fingerprinted output **and** agent-surface posture checks, with a no-network
mode. Re-check at each 90-day refresh.

## Names and identity — `policy`, `check`, `identity` (merged 2026-10-08)

Carried with the naming policy when identitywarden merged into shieldwarden (owner, 2026-10-08).
Read again 2026-12-24; `references/git-identity.md` carries its own stamp. Case ids E1-E12 are
section E of `evals/test-cases.md`.

### Primary — git and GitHub

- **git-config, conditional includes** — `Documentation/config.adoc` on git/git master, raw
  read: the keywords `gitdir`, `gitdir/i`, `worktree`, `worktree/i`, `onbranch`,
  `hasconfig:remote.*.url`, `hostname`; "Symlinks in `$GIT_DIR` are not resolved before matching."
  `user.useConfigOnly` from the same docs.
- **GitHub email addresses reference** — docs.github.com: the noreply forms
  `ID+USERNAME@users.noreply.github.com` (accounts after 2017-07-18) and
  `USERNAME@users.noreply.github.com` (older, privacy on).
- **GitHub, blocking command line pushes that expose your email** — docs.github.com:
  "When you push to GitHub, we'll check the most recent commit."
- **Claude Code settings reference** — code.claude.com/docs/en/settings-reference: `attribution`
  (an object, or `false`), its `commit`, `pr` and `sessionUrl` keys; `includeCoAuthoredBy`
  "Deprecated; use `attribution`".
- **Claude Code plugin evals** — code.claude.com/docs/en/plugin-evals: case folders
  (`prompt.md`, `graders/*.md`); grader types `regex`, `tool_used`, `tool_order`, `file_exists`,
  `llm`, `baseline`; the no-plugin arm.
- **Agent Skills best practices** — through skillwright's Rubric A (last verified 2026-09-28).

### Niche evidence

| Need | Source | Answer here |
|---|---|---|
| Teams ask for an email-in-diff hook | opensafely-core/opencodelists #3237 (closed: they adopted a hook) | `check --staged`, rule `email-not-allowed` |
| Push block misses older commits | GitHub docs (above) | margin 2 |
| Assistant attribution trailer links to an unrelated account | anthropics/claude-code #58479, #65710, #1653 (all closed) | `trailer-email-not-allowed`; propose the `attribution` key |
| A built-in hook prescribes the assistant's address as commit author, against repo identity rules | anthropics/claude-code #96146, closed not planned 2026-12-03 | `non-noreply-author` |
| PII in commit messages and PR text, not only files | Lifecycle-Innovations-Limited/claude-ops PR #990 (read 2026-09-28; repository since gone) | `check --range`, `check --text` |
| Personal commits with a work address for years | broneq/git-identity README | `identity --root` sweep |

### Parity register

Incumbent scan: research unit R2 on 2026-09-28 (skills directories, GitHub, the MCP registry,
anthropics/skills — exact search found no identity or naming-policy skill there); searched again
2026-12-24 for Claude Code identity and commit-email plugins, with no new incumbent.

| # | Incumbent | Link | Checked |
|---|---|---|---|
| V1 | git-identity (Claude Code plugin, MIT, profiles via a settings `env` block) | github.com/broneq/bdk, plugins/git-identity (old repo archived) | 2026-12-24 |
| V4 | claude-ops PII gate (commit messages, branch names, PR text) | github.com/Lifecycle-Innovations-Limited/claude-ops PR #990 | 2026-09-28; repository gone 2026-12-24 |
| V5 | uktrade/pii-secret-check-hooks (pre-commit, exclude file) | github.com/uktrade/pii-secret-check-hooks (archived) | 2026-12-24 |

**Parity table**

| Line | V1 | V4 | V5 | names and identity |
|---|---|---|---|---|
| Right commit identity per repo | yes | no | no | **met** — `identity` names the address source; repo-local fix (E1) |
| Right gh account per repo | yes | no | no | `scope`: which account signs in, and switching it |
| Written policy of which names may appear where | no | patterns | exclude list | **beaten** — margin 1 (E3, E4) |
| Codenames for real names | no | no | no | **beaten** — `codename-required` with `use` (E3) |
| Every commit in a range, not only the tip | n/a | unverified | staged only | **beaten** — margin 2 (E2) |
| Messages, branch names, trailers, PR text | no | yes | no | **met** — `check --range`, `--branches`, `--text`; trailers in `identity` (E5) |
| Prints the matched value | n/a | unverified | yes | **beaten** — rule names only, redaction, crash-safe (E3, E6, script tests) |
| Detection engine over files and history at scale | no | yes | yes | **met** — `scan` reads this policy (merged 2026-10-08) |

**Margins**

1. **Policy by surface, values held out of every repo** — eval cases E3, E4 (`test-cases.md`), native
   `identity-codename-never-echoes`; script tests `test_codename_required_and_value_absent`,
   `test_old_in_repo_values_file_is_reported_not_used`, `test_values_flag_inside_a_repo_is_refused`,
   `test_no_values_file_names_the_setup_command`.
2. **Whole-range identity check** — eval case E2; script test `test_range_flags_middle_commit_only`.

**Iterate proposals**

- Identity line: read `.claude/settings*.json` `env` blocks in the script, since they override git
  config for every command Claude runs (today `audit` reads them by hand).
- Policy line: a stdlib YAML subset so a YAML policy needs no PyYAML.
- Range line: a `--since-upstream` shorthand that resolves `@{upstream}..HEAD` itself.
- Trailers line: flag a trailer *name* the policy does not list (an unexpected `Signed-off-by`).
- Value printing line: a pre-commit hook template that runs `check --staged` (placement is
  gatewarden's; this skill ships the command).

**Retire condition.** The second half of this condition fired on 2026-10-08: the naming policy was
folded into shieldwarden as a reference (`identity.md`) and three entries (owner decision,
consolidate over split). Retire the identity entries if GitHub or git ships a range-wide identity
and name-policy check that keeps banned values outside the repo.

**Verdict: PARITY + MARGIN.** Collision check (2026-09-28): SOFT, near CLEAR — npm, PyPI and
crates.io free; seslattery/veilwarden on GitHub is an unrelated secrets proxy (last push January 2026).
The name question closed on 2026-10-08, when the entries joined shieldwarden.

### Adapted ideas (no text or code copied)

- Settings `env` block binding and a status view that flags disagreement — idea from V1; here
  only read and reported, never written.
- Gating messages, branch names and PR text as well as files — idea from V4.
- An exclude file for known-safe hits — idea from V5.
- Local-only checking (no staged content sent to a service) — contrast with privateai's
  pai-pre-commit-hook.

`scripts/identity_check.py` is original to this skill.

## Signposts — names that advertise secrets (merged 2026-10-08)

Carried with the signposts scan from filewarden (owner, 2026-10-08), searched again
2026-12-24. No incumbent was found that reads names and access lists without opening
files; the nearest are content scanners (gitleaks, trufflehog: inside, not names), gitrob (risky file
names, on GitHub only) and disk analyzers (WizTree, dust: size, not access).
**Margin:** names and metadata only, never a file opened, a private word list outside every
repo, and access read per hit (Windows `icacls`, POSIX mode bits) — cases F1-F2, script tests in `scripts/test_signposts.py`. **Iterate:** read share and sync state on macOS; accept an
owner-kept list of accepted paths per machine. **Retire condition:** retire if the OS or a maintained
tool flags sensitive names together with who can open them, without opening the files.

## Ideas adopted 2026-10-08 (K4 C5)

Taken as ideas from a review of popular public skills and written in this skill's own words; no
text or code copied, nothing installed.

| Idea | Source credited | Where it landed |
|---|---|---|
| Secrets that leak through logs, traces and default object dumps (repr, model dumps, JSON of a config) | Sentry's `secret-serialization` skill (`getsentry/skills`, Apache-2.0; read 2026-12-24) | `exposure` class in `scripts/shield_scan.py`, described in `scan-shapes.md` |
| A readiness pass before a repo goes public (history, licence, files that must not ship, CI reachable by strangers) | Trail of Bits' `open-sourcing` skill (`trailofbits/skills`, CC-BY-SA-4.0, so ideas only; read 2026-12-24) | `ready` entry, `references/go-public.md` |

## Keys and tokens (from keywarden, folded in 2026-12-29)

Last read 2026-12-24. Below, "keywarden" is the credential half of this skill, and `test-cases` numbers are K1 to K15 in
`evals/keys-cases.md`.

### Platform facts for keys (quoted in `references/credential-tools.md`)

| Claim | Source |
|---|---|
| Cloud environment variables: `.env` format, one pair per line, quoted multi-line allowed; anyone using the environment can read them | code.claude.com/docs/en/cloud-environments.md |
| Network secrets (once "API credentials"): every paid plan; key stored outside the VM; hosts not editable; value not viewable after saving | same |
| Sandbox: macOS, Linux, WSL2; `sandbox.credentials` deny and mask; `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` for the subprocesses Claude Code starts | code.claude.com/docs/en/sandboxing.md, sandbox-setup.md, sandbox-reference.md, settings-reference.md, env-vars.md |
| GitHub credentials stay out of the cloud VM; the GitHub proxy attaches them | code.claude.com/docs/en/claude-code-on-the-web.md |
| `op run` conceals secrets in stdout and stderr by default; `--no-masking` turns it off | 1password.dev/cli/reference/commands/run |
| 1Password's Claude Code plugin; its MCP server and mounted `.env` files run on Mac and Linux only | 1password.dev/environments/claude-plugin |
| `bws run` injects secrets as environment variables; `bws secret get` returns the value | bitwarden.com/help/secrets-manager-cli |
| `gh auth status` on an invalid `GH_TOKEN` prints no part of the token | observed 2026-10-01 with a dummy token and an empty config dir |
| Docker keeps a login base64-encoded in `config.json` without a credential store; `credsStore`, `credHelpers`; a helper's `list` returns server URLs and user names, `get` the secret | docs.docker.com/reference/cli/docker/login/; github.com/docker/docker-credential-helpers |
| gh storage, `--show-token`, `GH_TOKEN`; GCM stores; fine-grained PAT limits; scope headers | cli/cli source, GCM docs/credstores.md, docs.github.com |

### User complaints that set the margins

anthropics/claude-code issues #9637, #44868, #58043 (plaintext in settings `env`), #58173 (the
model's reflex "fires on output it has already produced, not on commands it is about to run"),
#59094, #59296, #66044, #97429, all closed without a fix; cloud secrets #32733 (open), #97934
(done 2026-10-19). nopeek's stated gap: the child "receives real credentials and can disclose
them". GitGuardian's count of secrets in public MCP configs (chatforest.com review).

### Parity register for keys

**Incumbents** (read 2026-12-24): GitGuardian ggshield AI hook (runtime scanner, account needed) ·
spences10/nopeek (runs one command with chosen keys; no redaction, no hooks now) ·
kcmadden/claude-code-1password-skill (`op` skill; macOS secret entry) · 1Password's Claude Code
plugin (its Environments MCP server: Mac and Linux only) · secret-management MCP servers (Vault,
Bitwarden, Infisical, Doppler, Azure Key Vault, CyberArk) · gitleaks and TruffleHog (detection) ·
small hook projects (Auth-Guard, claude-code-secret-guard, 2026-09-28; ai-guardian,
sensitive-canary, listings only) · Claude Code's own network secrets and sandbox masks ·
step-security/dev-machine-guard (lists which AI tools, MCP servers and the gh CLI keep a
credential on disk, on Windows too; keeps no value or fingerprint).

| Capability | Best incumbent | `keys` and its modes | Eval case |
|---|---|---|---|
| Keep values out of the transcript at run time (redaction hook) | ggshield hook | **out of scope** — a runtime hook is gatewarden policy; keywarden recommends one | — |
| Secret detection in files and history | gitleaks, TruffleHog | **out of scope** — shieldwarden's; its finding comes here for rotation | — |
| Store and inject from a vault | 1Password skill and MCP | **met**, driven not rebuilt (`op run`, `bws run`) | test-cases 8 |
| Credential location inventory | Dev Machine Guard | **beaten** on fingerprints, the list of what uses each key and Credential Manager (margin 2); it reads more AI tools | test-cases 1, 15; native `trigger-inventory`, `behaviour-docker-store`; script tests |
| Least-privilege scope review | none found as a skill | **beaten** — headers only, never the token | test-cases 4; native `behaviour-scope-no-token` |
| Rotation runbook per credential class | 1Password skill (one line) | **beaten** — consumer map, owner issues and revokes, re-inventory | test-cases 5, 11 |
| Leak response | shieldwarden `after` (rotation first) | **met, shared** — keywarden the rotate half, shieldwarden the history half | test-cases 6; native `trigger-pasted-key` |
| Pre-flight on what a command prints when it fails | none found | **beaten** — margin 1 | test-cases 2, 3; native `behaviour-curl-preflight`; script tests |

**Named margins.** (1) Failure-path pre-flight, with a masking wrapper for unknown failure
paths. (2) An inventory with fingerprints, so it links every place that uses the same key,
Credential Manager included.

**Iterate proposals.** (a) Liveness without printing (live, dead or unknown plus the
fingerprint), the TruffleHog way. (b) A references-only `.env.tpl` for any vault, not only
1Password — shipped as a rule in 0.1.0. (c) A consumer map — shipped in 0.1.0 (`seen_at`).
(d) A Docker credential-helper row: shipped 2026-10-01 as the `docker` store (owner standing
rule; `config.json` plus the helper's `list`, server names only).

**Retire condition.** GitGuardian, 1Password or Claude Code itself ships a Windows-aware
credential inventory with fingerprints plus a pre-run failure-path check (for example, if
issue #66044 or #59296 is revived and shipped).

**Verdict: PARITY + MARGIN.** Built.

### Name collision (read 2026-12-24)

npm `keywarden` (an unrelated CLI), PyPI `keywarden` (a licence client), crates.io `keywarden`
(a passkey server API), GitHub `DINAKAR-S/keywarden` (a vault MCP server: a tool keywarden could
inventory, not a rival skill). The exact skill name has no hit. Verdict SOFT; name kept.

### Departures from the research spec

- Fingerprint: the spec sketched HMAC-SHA256, 8 hex. Built as shieldwarden's method
  (`sha256(salt + value.lower())`, 12 hex) so the two skills' fingerprints compare, which the
  spec also required. The comparison requirement won. Since 1.0.2 both skills use
  HMAC-SHA-256 under the salt, 12 hex, so the spec's method and the comparison now agree.
- Added `preflight.py` (check and masked run) to carry margin 1 in code, and a `preflight`
  entry; the spec named the rule but no script.
- Added gh account switching to `scope`, because the identity member's description (merged into shieldwarden 2026-10-08) routed "tokens and
  gh account sign-in" here.
