# Changelog — revenantworks-gamedev-uismith

## [1.3.6] — 2026-12-14

- probe skips decorative art in clipping boxes, measures against the root box with a reserved scrollbar gutter, names unloaded fonts, adds --view and notes file:// fetch errors; ui_check R19 measures the real control and checkbox labels, and script-built pages report contrast unmeasured (observation 0785)

## [1.3.5] — 2026-12-14

- references/interaction-checks.md: a visible key hint goes in `<kbd aria-hidden="true">` and the key in `aria-keyshortcuts`. Observation 0830.

## [1.3.4] — 2026-12-08

- Rule R22 from the 2026-12-08 weekly review: read a shared asset's built weight headroom before adding to it, and put a fix only some pages need in its own file (references/artifact-pages.md new Shared assets section; behaviour-shared-asset-headroom, test case 36; lessons.md register row). R19 in references/interaction-checks.md section 8 adds Back to a #fragment page on Linux WebKit at a phone width, over several rounds. Observation 0817.

## [1.3.3] — 2026-12-08

- Rules R18-R21 from the 2026-12-06 weekly review, each with an eval case first: R18 look at the final head at real sizes and scaling (references/ui-review.md section 5; behaviour-final-head-look, test case 32), R19 test Back with the real browser Back (references/interaction-checks.md new section 8; behaviour-real-back, case 33), R20 start each input check from the player's input alone (interaction-checks.md section 1; behaviour-player-input-first, case 34), R21 one list of feature traps run per feature (references/artifact-pages.md Probe traps, pointed to from probe.md section 6; behaviour-feature-traps, case 35). references/lessons.md registers the four rows with their evals and homes. Observations 0776, 0781, 0784, 0793.

## [1.3.2] — 2026-12-04

- `ui-floor.md` gains a Contents list; the trigger suite states one total (the stale 17 and 10 are gone). No behaviour change.

## [1.3.1] — 2026-12-02

2026-12-02 (observation review; observations 0760, 0764): `artifact-pages.md` probes a live-data page with a store that echoes each write (typing across a save; a newer record pushed to an open page), rule R17 with Case 31 (authored, not run); a republish of a page with large embedded data, its live diff included, goes to a small fresh-context agent.

## [1.3.0] — 2026-11-29

- The lessons loop names its fallback: without a task observer, the Candidate observations block is report-only, and `compatibility` names the task observer as optional.
2026-11-29 (a two-game UI review, rules R1-R16; observations 0746, 0751, 0754): new whole-game
`audit` pass (`references/game-audit.md`: surface inventory, action budget, fit matrix, tap-through,
alert ranking, positive controls, playtest measures, fix slices sized to their check, output as an
`rw-intake/1` batch). New `references/interaction-checks.md`: each input method its own code path
(the synthesized click after a touch, `aria-modal="false"` on non-modal pop-ups, real touch events,
Godot touch and gamepad focus), tap-through per overlay, fit as size × UI-scale × theme with a text
floor, play-area share, a positive control on every invariant check, a redesign keeps every bar
(check lists by grep), deterministic layout reads (a flaky read is P1). New `references/lessons.md`:
the rule register and the weekly fold that turns `skill: uismith` observations into rules, one eval
per rule. `direction.md` brief gains Surface inventory, Budget and Danger fields and the input-aware
word slot; `surfaces.md` ranks alerts; `ui-review.md` makes checks prove themselves; `probe.md`
probes mockups and shows a contact sheet before install. New eval cases for every rule and the audit
mode. Version unchanged: the bump waits for the pack release.

## [1.2.0] — 2026-11-24

2026-11-24 (owner pick, SK1r item 1): brandscribe's `ui` mode moves here as `critique`, a scored
critique of a built page or `dist/` (hierarchy, spacing, states, generic look) with a ship verdict.
New: `scripts/ui_check.py` (the static UI floor) and `scripts/test_ui_check.py`,
`references/ui-floor.md`, `references/ui-review.md`, their fixtures, the five moved eval cases
(`trigger-ui-critique`, `trigger-ui-critique-built`, `trigger-ui-generic`, `ui-check-dist`,
`ui-taste-p3`) and the new `trigger-critique-verdict`. The description, the mode table and the load
lines name Critique; brandscribe keeps `gate` (a page against a brand).

2026-11-20 (weekly observation review, slice b; observations 0657, 0658, 0681): `probe.py` probes a local file with no doctype through a host-skeleton copy (`--bare` opts out; two tests). `artifact-pages.md`: resolve each page's link before a republish; measure label-to-mark alignment on scales and sliders. `probe.md` section 1 names the skeleton. SKILL.md unchanged.

## [1.1.1] — 2026-11-13

- probe reports spilled text; surfaces and probe references updated

## [1.1.0] — 2026-11-11

New references/artifact-pages.md: the theme and phone pass for published artifact pages, from a pass over 17 live pages. Also: a shared card kit over hand-rolled switches (attributes it owns, never the host's data-theme), tabs (bottom bar on phones, same bar on top elsewhere), freshness stamps, the downloads capability for saves inside claude.ai, and a vetted adopt/reject list from MDN, web.dev, WAI-ARIA APG, GOV.UK and Nielsen Norman Group. Purpose and source first; palettes only from the page's own brand definition; token-ise before theming; a theme watcher that ignores its own writes; new controls in their own class; contrast and 44 px checks per palette and mode; probe traps. Load-budget line added.

## [1.0.0] — 2026-10-13

2026-11-09 (weekly observation review, slice b; observations 0504, 0519, 0524, 0530, 0604): the probe reports spilled text, a table cell or grid item whose text is wider than its box while its overflow is visible (a `nowrap` cell in a fixed-layout table painting over its neighbour), as a finding listed in the Clipped column as `<selector> spills`; the old probe passed such a page. New tests at all three levels (judge, the in-page measure under Node, a real Chromium page). `probe.md` sections 3 and 6 name the check and its limits, and say a data-driven page's script is run with empty, sparse and real data before it ships. `surfaces.md`, game menu and HUD: fit is proved on the merged head, text moved into an existing element is measured at that element's width, and a fit fixture asserts its own premise. SKILL.md unchanged.

2026-11-04 (a fresh review, false failures on good pages reproduced in Chromium): an empty section is now one that draws nothing. Text under `display: contents`, open shadow roots, slots, a background colour, a visible border and `::before` or `::after` content all count. A collapsed panel that a control's `aria-expanded="false"` names is not empty, and neither is a `hidden`, `inert` or `aria-hidden` one. Settling waits for DOM quiet (300 ms, 2 s cap), so a section filled just after load or after a fold opens reads as filled. A console error carries its URL. A page with no section says `PASS (empty sections not checked)`. Text in a box of no size is no longer reported as clipped.

2026-11-03: the probe fails a page on a console error or an uncaught page error, and on a visibly empty section (`main`, `section`, `article`, an open `details`, the matching ARIA roles, plus `--section SELECTOR`, which also fails when it matches nothing). A page with closed `details` is measured twice, as loaded and with every fold open, each with its own report line and screenshot; folds that will not stay open make the row NOT-RUN. A closed fold's body no longer counts as visible as loaded. A published page whose script crashed had passed every fit check with most sections blank, and a layout pass that folded wide content read as a fix. New `RealBrowser` tests load real pages in headless Chromium and skip without Playwright. `probe.md` sections 3 to 7.

2026-10-17 (eval rerun, U41): an element past the edge gets a cause-proof change (a sideways-scroll wrapper or a reflow) before any guessed cause; case `behaviour-probe-overflow`'s judge, which failed compliant replies 3/3, is split into a shorter judge plus two regex graders (probe pixels, `td.name`).

2026-10-16 (owner eval run, U38): a measured-break row carries the probe's own pixel figure; the reply to `behaviour-probe-overflow` cited a derived width, not the 92 and 37 px the probe reported.

First public release. Design direction for screens and the measured proof that they fit. It never
defines a palette and never builds the screen.

### What it does

- A design brief for a screen: purpose, layout, hierarchy, one spacing scale and one type scale,
  a states table (default, empty, loading, error, long content, disabled), interaction feedback,
  motion with a reduced-motion fallback, and word slots handed to commscribe.
- Accessibility bars taken from WCAG 2.2 (contrast, reflow at 320 CSS px, focus, target size), with
  contrast computed, never eyeballed.
- A taste checklist: questions the brief answers so a generic-looking default is chosen or dropped,
  never left by accident.
- A rendered probe at 320, 375, 768, 1024 and 1440 px in every theme the page offers: page width
  against viewport, elements past the edge, clipped text, a screenshot per row.
- A fresh-build rule: a generated page is rebuilt and probed; a stale committed copy is reported.
- Surface notes for plugin panes (host theme classes and variables) and game menus and HUD (a
  resolution set, anchors and containers, the gamepad focus path).

### Scripts

- `scripts/probe.py` — the probe: a local file or a URL, a width list and a theme list, headless
  Chromium through optional Playwright for Python; exit 0 pass, 1 finding or NOT-RUN row, 2
  Playwright or its browser missing, 3 usage error. `scripts/test_probe.py` tests it without a
  browser.

### Entry points

- Direct (default) — the brief, or a review of a design.
- `probe` — the rendered fit check (optional Playwright).
- `audit` — probe plus the checklist on an existing page, pane or game screen, findings ranked.

Released under the Apache-2.0 licence.
