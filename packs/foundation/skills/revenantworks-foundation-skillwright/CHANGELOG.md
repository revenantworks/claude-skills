# Changelog — revenantworks-foundation-skillwright

## [1.0.3] — 2026-12-17

- references/mods.md: the retired-features note no longer says mods never block; shroud 1.1.0 refuses one thing, a placeholder written over a real secret. Reference only; body and description unchanged.

## [1.0.2] — 2026-12-10

- `slim-doctrine.md` gains "Eval cases that share words with a cut": list the trigger, shell and graded cases sharing words with the text being cut, then keep the cue, run them, or mark the land "hosted eval read before merge"; a reply-wording grader's sentence is fixed word for word in the body (observation 0733). Reference only; body unchanged.

## [1.0.1] — 2026-11-13

- eval-audit and mcp-tools reference updates from the 2026-11-09 review

## [1.0.0] — 2026-10-01

2026-10-20 (review RV-SKILLS-WF F15): `pack-registry.md` records the measured bodies after the dispatchwright, godotsmith and slicesmith slims (≈4938, ≈3198, ≈2198), each under its unchanged row.

2026-10-17 (eval rerun, U41): `eval-audit.md` files a never-fail test under its pattern name word for word (`constant`, `assertion-free`), names a clean test as clean, and fixes by asserting a computed value, never deletion or a swapped-in exception check (case `evals-audit-never-fail-tests`).

2026-10-16 (owner eval run, U38): the description names the runner's seam ("running a suite, claude plugin eval's"); the near-miss `evals-nearmiss-run-plugin-eval` loaded skillwright.

2026-10-16 (dash triage S4): `build-templates.md` Packaging gives the plugin validation one-liner, `claude plugin validate --strict <plugin folder>`, the line that means pass (`✔ Validation passed`, exit 0), and points at the claude-skills `tools/ci_local.py` run.

2026-10-16 (full observation review, U21): `mcp-tools.md` item 6, a local-path marketplace does not prove which copy runs; prove it by a string only one copy holds (observations 0420, 0429). `tools/build.py --check` fails a plain `description:` or `when_to_use:` holding ` #`, which YAML reads as a comment that silently cuts the text (observation 0389); one test.

2026-10-08 (K8 fix round): pack-registry drops the pointer to a history file that never shipped (git history holds it); SOURCES points at the live prompt-caching page instead of copying per-model rates and floors (audit K7-1-07, -08).

2026-10-08: description cut to about 600 characters, main use case first; trigger phrases and seams kept (routing proof: K9 evals).

First public release. Builds, audits, ports and integrates Agent Skills, from a one-line intent to a
packaged, install-ready skill or multi-skill pack.

### What it does

- Build: fresh best-practices research and a parity verdict against the two or three strongest
  incumbents, with at least one named margin, an eval case for every "better than" claim, and a
  dated parity register in the skill's own `SOURCES.md`; then one design catalog, one gate, the
  package and a self-audit.
- Builds to a declared policy profile (standalone by default; packs may allow declared tools,
  scripts and sibling skills).
- Every skill is born testable, with trigger evals and an assertion suite in the box.
- Audit: dual scoring (best practices and the declared profile), a parity re-check that can
  recommend retiring the skill, a security pass (injection surface, secrets, undeclared or ungated
  capability, unsafe defaults), a prose pass on the package's own files with every statement frozen
  and diffed, and a currency pass against the live docs.
- Security pass stage 1: an optional third-party skill scanner, vetted with trustwarden first and
  never required; its hits are evidence and skillwright's own audit stays the verdict
  (`references/scanner-stage.md`).
- Pack: whole-pack design from a domain or role, with a capability map, one roster gate and staged
  builds.
- Integrate: propagates a new or changed member across its pack (registry row, capstone roster,
  manifests, packages, upload checklist).
- Port: an identity-scrubbed, renamed, re-verified copy for a new owner, with a port report; the
  source is never modified.
- Upkeep: a pack-wide staleness sweep of every member's dated surfaces, report-only by default.
- Refresh: re-verifies the best-practices baseline (60-day stamp).
- Evals: writes, audits and refreshes the trigger evals and assertion suite of a skill, prompt card
  or agent spec — a coverage map as the contract, count integrity, claim cases, native
  `claude plugin eval` case folders, and suites that run cold with no tooling.
- Slim: cuts what a skill package costs with behavior held constant — a waste taxonomy, a
  lossless/lossy ladder where lossy cuts always gate, a preservation contract, an equivalence
  probe, measured before/after counts, a score-only audit and a set budget sheet.
- Diagnose: why a skill did not fire or a run cost too much, as one cited cause and the owning fix.
- MCP: builds, contract-tests and audits the MCP tools a plugin or mod ships — routing names and
  descriptions, input schemas, the output shape the host checks (structured or text content),
  error results — with no type cast at a tool boundary and one contract test per tool, run by the
  repo's plugin test step (`references/mcp-tools.md`).
- An excuses and red-flags table read at Build step 7, before the scoreline, naming the reasons a
  build skips research, evals, guards or the self-audit.

### Entry points

- `build`, `audit`, `evals`, `slim`, `diagnose`, `mcp`, `refresh`, `upkeep`, `port`, `integrate [member]`,
  `pack [domain]`. "just build
  it" or "apply all" skips the single gate.

### References

- Rubrics (the dated baseline, security S-1..S-4, generator G-1..G-3, policy profiles), build
  templates, description crafting, eval doctrine (core, suite standards, claim cases, eval audit,
  eval refresh), slim doctrine, diagnose, MCP tools, pack design, pack integration, the pack registry,
  release doctrine and upkeep doctrine.

### Safety rules

- Builds spec-clean neutral: no brand or voice is applied.
- Writes only the package it builds, ports or fixes, on approval. Ships no code; packaging may use an
  optional shell and stdlib Python, which skip cleanly when absent.

### Integrations

- Prompts, their slim and their tuning cases are promptwright's; standing config and its slim
  rigwright's; docs prose outside a skill package commscribe's; applying a brand brandscribe's;
  runtime permissions gatewarden's. Runtime and output token cutting is left to external tools
  (caveman, rtk), named as optional. A skill scanner such as getsentry skill-scanner runs first in
  an audit's security pass when installed.
