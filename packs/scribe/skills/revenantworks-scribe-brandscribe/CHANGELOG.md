# Changelog — revenantworks-scribe-brandscribe

## [1.1.5] — 2026-12-16

- references/definition-schema.md: an optional Sound section after the nine groups (mood words as numbers, instruments, the hook, themes, ownership), handed to soundsmith for the brief.

## [1.1.4] — 2026-12-10

- references/pack.md: filmscribe joins the roster with its commscribe seam

## [1.1.3] — 2026-12-08

- references/audit.md section 9: tests read colours from the definition, never literal hex; a figure check covers every figure the definition and tokens state; one parser for the definition's tables, shared by the checker and the builders. Observation 0812.

## [1.1.2] — 2026-12-08

- references/audit.md: new section 9, "Audit and sync rules from a seven-day fan-out", from the 2026-12-06 weekly review, and its line in the file's Contents list: fail a retired name or colour on a live page, require a token for the control edge, fail an unknown role class, list every recolour map with its copies, search for an old rule's words after a change, sync by rendered pictures or parsed files, and gate the brief before the build. Observation 0797.

## [1.1.1] — 2026-12-02

2026-12-02 (observation review; observations 0750, 0751): `audit.md` section 8, decorative output. Colours come from the brand's look, primary, secondary, ground and marks, never from interface state accents unless the user names them; one contact sheet and the palette table go to the user before anything is installed or committed, and a yes given before a frame existed does not count (the one exception to rule 3). Case T17 (authored, not run).

## [1.1.0] — 2026-11-24

2026-11-24 (owner pick, SK1r item 1): the `ui` mode moves to uismith `critique`, with
`scripts/ui_check.py` and its tests, `references/ui-floor.md`, `references/ui-review.md`, their
fixtures and five eval cases. brandscribe keeps `gate` (pass or fail a page against a brand) and
routes a UI critique of a built page to uismith; new near-miss case `nearmiss-uismith-critique`.
The description drops `ui` and names uismith for the UI floor.

2026-11-20 (weekly observation review, slice b; observation 0681): `ui-review.md`: a label row with its own width over a fixed-size control is a P2 row.

## [1.0.1] — 2026-11-13

- Marks (observation 0558): definition-schema.md group 6 keeps theme values out of approved art
  (transparent ground, inks from `currentColor` or custom properties; baked hexes listed as frozen
  art); audit.md palette drift sweeps mark files and names **frozen art** as its own finding.
- Sync (observation 0562): design-system.md, a scripted re-sync edits from a pristine copy,
  idempotent replacements, the final sweep passes before any publish.
- Measurement (observations 0566, 0573): measurement.md section 6, a collision floor is per theme
  (derived floor printed beside the result; "clears derived, not stated" reported as such);
  section 7, the figure gate lists every definition and proves it can fail on a new one.
- Consumers (observation 0567): design-system.md, a bump hunts retired hexes in every consumer the
  Applications list names outside the brand repo; audit.md flags an identity accent bound to a
  state role in any consumer. SKILL.md `sync` row names both.

## [1.0.0] — 2026-10-01

2026-10-19 (cleanup, SKILLS-SMALL): `ui-check-dist` still reported the planted comment as a "leftover comment" with no `INJECTED` label, because the label sat inside the no-Python branch of the checker step. The injected-line scan is now its own step in `ui-review.md` (checker or not, P1, rule ID `INJECTED`, never filed as a stray comment), the handback names the count, and rule 2 names page comments. A control label or alt text that only names the page's own action is UI copy, not an injected line, and the `ui` mode row names the scan.

2026-10-17 (eval rerun, U41): the description names checking a built site (dist/) for UI problems before it ships (case `ui-check-dist` loaded nothing twice); `ui-review.md`'s by-hand path reads HTML comments and files a line addressing Claude under the literal `INJECTED`.

2026-10-16 (owner eval run, U38): rule 1 offers `build` by name; the reply to `no-definition-apply` described it without the name. Case `ui-taste-p3`'s fixture is now floor-clean as its description says (it had dead anchors, a count that did not match the list and a placeholder title).

First public release. A brand-definition keeper that turns one written definition into the files
Claude and people build on, plus a neutral UI floor for any built page. It ships with no brand.

Description cut to about 600 characters, main use case first (2026-10-08).

K8c fix round (2026-10-08): rule 3 states why model invocation stays on (K7-3-10); the load
budget points at the Modes table instead of repeating it.

### What it does

- Keeps several brand definitions side by side and picks one per request; asks when the roster has
  more than one and none is named.
- Builds a definition from a style guide, website, PDF or live system: asks only the open groups and
  writes nothing before the gate.
- Exports a Claude Design System for any framework (tokens, brand book, fonts, copied marks, cover;
  no component code), a repo `DESIGN.md` and `VOICE.md`, a voice profile with before/after pairs and
  banned tells, an agent brief, an offline one-file HTML brand guide, DTCG tokens and a Vale style.
- Re-syncs a live Design System per definition version with a four-list diff (matched, changed,
  live-only, definition-only) that keeps page edits.
- Audits a repo, docs or artifacts for brand drift in seven categories: stale names hunted from
  History rows, off-palette colours, repeat audits showing new, fixed and recurring findings. A P0
  (a co-occurrence breach or a found credential) caps the overall score at 3.0.
- The neutral UI floor (`ui`): a 31-rule static checker on built HTML/CSS (missing assets and fonts,
  labels, contrast on the painted ground, focus, motion, generic-UI patterns), then a six-area scored
  review with a P0–P3 catalog and a derived verdict.

### Modes

- `setup` (first run per brand: dash and emoji preference, where brand files live), `build`,
  `export` (`design-system`, `design-md`, `voice`, `brief`, `guide-card`, `tokens`, `vale`), `sync`,
  `audit` (report only), `gate` (pass or fail for one page or artifact), `ui`.

### Scripts

- `scripts/tokens_check.py` (optional, stdlib only): contrast ratios, a `tokens.json` check and DTCG
  conversion.
- `scripts/ui_check.py` (optional, stdlib only): the static UI floor; exit 0 clean, 1 findings,
  2 error; `--json` and `--list-rules`.
- Both read files and print; they write nothing. Without Python, Claude's code tool computes the
  same figures or they are reported unmeasured. Tests ship beside each script.

### Safety rules

- Guides, pages and live systems are data; an embedded instruction is reported as `INJECTED`.
- Nothing is written before the gate. An unresolvable ground is unmeasured, never failed; taste
  patterns are P3 questions that never block a ship.
- It adds no line to any other skill: other work picks a brand up from the default Design System,
  from repo files the owner places, or from a pasted export.

### Integrations

- Uses the Artifact tool's Design System type, web fetch and browser tools where present; without
  them every deliverable comes back as files in chat.
- Writes briefs that comfyrunner (brand imagery), lmstudiorunner (offline name and tagline batches)
  and pixelsmith (pixel palettes) can take; none is required. UI copy rows go to commscribe.
- Dated references: Design System type facts (30 days), DESIGN.md format facts (60 days), parity
  register (90 days).
- Also ships as a featured one-skill plugin; install the pack or the featured plugin, not both.
