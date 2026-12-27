# Changelog — revenantworks-foundation-rigwright

## [1.0.11] — 2026-12-24

- Evals: the runs of the native suite stand in `evals/RESULTS.md`, one line a run, with the version, the CLI and the full model id. No text of the skill changes.

## [1.0.10] — 2026-12-24

- a lifted rule is searched in what enforces it too; a fact that moves has one home

## [1.0.9] — 2026-12-24

- a commit message goes by file again, because Git Bash rewrites a subject that starts with a slash

## [1.0.8] — 2026-12-24

- SOURCES.md re-read: I2 is now ai-instructions-improver and places session lessons, mattpocock's retro joins the register, rtk is part BUSL-1.1

## [1.0.7] — 2026-12-23

- suite: row 29 asks about a hook already in the repo, gatewarden's side of the key

## [1.0.6] — 2026-12-23

- the eval note says that Case 30 was corrected; the mods page names both things the mods refuse: a placeholder over a real secret, and a write of their own switch file

## [1.0.5] — 2026-12-23

- `surface-notes.md` re-read: `paths:` rules and nested files also load on a write or edit and are cut
  at a size limit, `CLAUDE_CONFIG_DIR` moves user memory, `/doctor` covers permissions and usage, the
  auto-compact order of precedence, credential names in `.mcp.json`. The pages not read again keep
  2026-10-01. The section on one machine's line endings is gone.
- The layer table gains a twelfth home, the subagent.
- Audit flags copies: a rule restated in memory, a rule held only in memory, a config file copied under
  its own name. It also checks nested and `paths:` files against the size limit.
- Learn sends a mistake a tool can detect to the repo's own check, and saves a hard-won fact as a pointer.
- Earlier refreshes, moved here from `surface-notes.md`: full passes on 2026-08-17 and 2026-10-01;
  `AGENTS.md`, monorepo, symlinked-rules and subagent effort rows on 2026-09-28.

## [1.0.4] — 2026-12-23

- Hook template: the script path goes in `args`, so a project path with a space works and no executable
  bit is needed; `onFailure: "block"` named for a hook that must fail closed; what a missing script does.
- Subagent effort: the definition sets the default, an Agent-call effort overrides it.
- The rule for a handed-over command is shorter and covers both PowerShell versions and the receipt.

## [1.0.3] — 2026-12-09

- references/artifact-templates.md: a handed-over command is run once against planted data first; validate in memory then write, never a write chained before its check; patch helpers test for the old text; CRLF-safe replaces; commit messages by `-F`; subprocess output names its encoding. Observation 0798.

## [1.0.2] — 2026-11-24

- Description neighbour list cut to the nearest siblings for the listing budget (SK1a trim list, run 2026-11-23-weekly-loop); no behaviour change.
- Description: "unattended work, agentwright's" restored after the trim made trigger row #15 (a SKILL.md-named scheduled task) ambiguous; the rigwright and agentwright seam's cold-listing cell now reads both descriptions (run 2026-11-23-weekly-loop SK2e).

- hook template: a moved session keeps the old `CLAUDE_PROJECT_DIR`; fall back to the input's `cwd` (observation 0656)

## [1.0.1] — 2026-11-13

- audit-evidence reference gains new checks

## [1.0.0] — 2026-10-01

2026-10-08 (K8 fix round): the subagent template's `model:` line names the `fable` alias (audit K7-1-23).

2026-10-08: description cut to about 600 characters, main use case first; trigger phrases and seams kept (routing proof: K9 evals).

First public release. Decides which layer a standing rule belongs in, then builds the config Claude
reads before work, across claude.ai and Claude Code.

### What it does

- A layer table with eleven homes: four on claude.ai (profile preferences, Project instructions,
  knowledge files, project memory) and seven in Claude Code (`CLAUDE.md` or `AGENTS.md`, path-scoped
  `.claude/rules/`, nested `CLAUDE.md`, a skill, an output style, a hook or permission rule, auto
  memory), decided by how often a rule is true and whether the model can be trusted to follow it.
- Place: answers "where should this rule live?" from the table, with no build.
- Build: Project instructions and a knowledge-file plan, `CLAUDE.md`, the `.claude` layout,
  `.mcp.json`, subagents and hook entries, checked against each surface's limits.
- Audit: runs `/init`, `/doctor` and `/doctor prompt-audit` first where they exist, then scores
  placement, budget, enforceability, rot and coverage, and flags prose rules that belong in a hook.
- Slim: cuts what standing config costs with every rule kept — resolves what loads first, applies
  lossless rungs, gates any lossy cut, and states counts with their method and per-turn arithmetic.
- Refresh: re-verifies the dated surface notes; rows are marked published or reported, and reported
  figures are never treated as hard limits.

### Entry points

- `place` (default), `build`, `audit` (reports, never rewrites), `learn` (a session's lessons,
  each placed by the layer table and deduplicated against what loads, as one gated diff per
  file), `slim`, `refresh`.

### Safety rules

- Writes config files only on build, after the gate; without file tools it delivers pasteable
  blocks. Emits neutral. Ships no code.

### Integrations

- Anything unattended is agentwright's; permission rules, hook safety, a config map and an
  installed-item inventory gatewarden's; which identity drives which remote shieldwarden's
  (both re-pointed 2026-10-08, when the warden pack went from six members to four); a skill
  package skillwright's; a block's wording promptwright's. Runtime output cutting is left to
  external tools (caveman, rtk), named as optional.
