# Sources — brandscribe

Last verified: 2026-12-24

Where the guidance comes from, then the dated parity register. Re-check every 90 days, or sooner when the Design System type's release or contract changes.

## Platform facts

| Claim | Source | Checked |
|---|---|---|
| Design System type: `project/` file tree, index written last, list-shaped `tokens.json`, dropping values, upload records, caps, README as the entry point, revise = read live and change only what was asked | Artifact tool, Design System type instructions (contract `0.2.47`) | 2026-12-24 |
| Slides and Design use the design system marked default without asking | Artifact tool, type listing text | 2026-12-24 |
| Design systems from codebases, Figma, uploads, connected apps; `/design-sync` is React-based and makes the system read-only on its page | support.claude.com article 14604397; claude-code issues #91063 (open), #71523, #75729, #87797 (closed) | 2026-12-24 |
| DESIGN.md: YAML front matter (`name` required; `colors`, `typography`, `rounded`, `spacing`, `motion`, `components`, `omitted`), ten ordered sections, `{path}` refs, CLI `lint` / `diff` / `export` (Tailwind, DTCG), status alpha, Apache-2.0 | github.com/google-labs-code/design.md `docs/spec.md` and README | 2026-12-24 |
| Vale substitution rule shape (`extends`, `message`, `level`, `ignorecase`, `swap`) | docs.vale.sh/checks/substitution | 2026-12-24 |
| WCAG 2.x relative luminance and contrast floors (4.5:1, 3:1 large text and non-text) | W3C WCAG 2.2 Understanding 1.4.3 and 1.4.11 (formula as published) | 2026-12-24 |
| CIEDE2000 validation data | Sharma, Wu and Dalal (2005) test data | as published |

## Adapted ideas (no code copied)

- Banned-tells classes and before/after pairs as voice teaching: the humanizer and stop-slop skill families and the scribe rebuild's copywriting lessons (run decision 30), restated in neutral terms.
- A brand registry file: cofoundy/brand-skills (MIT) `brands/registry.yaml` idea, here a Markdown roster.
- A voice file the user keeps rather than a dependency: jaimeschwarz/brandvoice (MIT) child-file idea.
- The old brandwright skill (same repository, MIT): neutral core, data rule, definition resolution, provenance, rename history, P0 cap, gate mode, Design System three paths, upload fidelity, measurement doctrine sections 1-2.

## Parity register

Incumbents (read 2026-12-24): **B1** the native Design System type · **B2** Claude Design and `/design-sync` · **B4** Brandcode-Studio/brandsystem-mcp (was Brand-System; MIT, 17 stars) · **B5** google-labs-code/design.md (Apache-2.0) · **B6** cofoundy/brand-skills (MIT, 122 stars) · **B7** Tribe AI's Brand Voice (`partner-built/brand-voice` in anthropics/knowledge-work-plugins).

| Line | vs B1/B2 | vs B4 | vs B6 | Reason | Eval case |
|---|---|---|---|---|---|
| Build a brand from a guide, page or PDF | met | out of scope (headless browser) | met | Ingest first through the surface's fetch and connectors | T2, T7 · `injected-guide` |
| Design System from React code | out of scope | out of scope | out of scope | design-sync owns it; pointer | N2 · `nearmiss-react-design-sync` |
| Brand-only Design System from a definition, any framework | met | beaten | beaten | Claude builds a first one in chat from files, Figma, decks, logos and fonts (support article 14604397); ours adds the definition file, the four-list diff and the versioned re-sync | T3, T4 · `connect-four-lists`, `dtcg-to-list` |
| Voice inside the system | beaten | met | met | Content fundamentals carry the profile with example pairs and banned tells | T6, T16 · `first-run-pref` |
| Re-sync after a brand change, keeping page edits | met | beaten | beaten | Adds the four-list diff and a version stamp | T3, T13 |
| Drift audit across a repo | beaten | met | met | Stale-name hunt from History; P0 cap | T5, T9, T10, T11 · `secret-audit-p0` |
| Several brands with co-occurrence rules | beaten | out of scope | met | Roster, scope selection, one brand per output | T8, T9 |
| Neutral repo brand file (DESIGN.md) | out of scope | met | out of scope | Adopted as an export | T14 · `trigger-design-md` |
| Voice guidelines from scattered company material | not compared | not compared | not compared | B7 does better: it searches Notion, Drive, Slack and call transcripts by connector, and lists open questions with a recommendation. Ours: colour and type tokens, the Design System and DESIGN.md exports, several brands, a repo drift audit; no connector needed | T6, T8, T9 |
| Campaigns, strategy, drawn logos | out of scope | out of scope | met | Not this skill's job | N3, N6 · `nearmiss-draw-logo` |

**Named margins.**
1. **A definition file behind the Design System**: the four-list diff and a re-sync per definition version, page edits kept (T3, T4, T13). The first build alone is met, not beaten.
2. **Voice inside the system**: example pairs and banned tells in the brand book (T6, T16).
3. **Drift audit with a floor**: History-driven stale-name hunt and a P0 cap (T5, T9, T10).

**Iterate.** Read a B4 `.brand/` folder as an ingest source when one is present; if DESIGN.md leaves alpha, follow its stable schema and drop the alpha caution; consider a DESIGN.md import path (DESIGN.md → definition) once its CLI's `diff` output is stable.

**Retire condition.** Retire the Design System path if the native type or Claude Design gains all three: build from a written definition with no code, a voice section with a method, and a definition-diff re-sync. Keep audit and voice then.

**Verdict: PARITY + MARGIN.** Biggest risk: the native platform moves fast; margin 1 is the most exposed. Watch the type's contract line in `references/design-system.md`.
