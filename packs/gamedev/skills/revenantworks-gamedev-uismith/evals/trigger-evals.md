# Trigger evals — revenantworks-gamedev-uismith — 32 queries (19 should / 13 shouldn't)

Counts: 32 queries (19 should, 13 should-not, 3 pairs)

Provenance: **Re-anchored to v1.3.12, 2026-12-23**. derived from SKILL.md v1.0.0 (2026-10-13); re-anchored to v1.2.0, 2026-11-24, which adds the Critique mode moved from brandscribe `ui`; re-anchored to v1.3.0, 2026-11-29, which adds the whole-game audit, interaction checks and the lessons loop (new cases authored, not run); re-anchored to v1.3.6, 2026-12-14 (provenance only; the description is unchanged). Status: **authored, not run** — a cold judge
reading only name + description has not scored this table yet. Read each query against the name and
description alone and compare with the Expected column. **Re-anchored to v1.3.28, 2026-12-24:** the custom property check judges the elements of the page, so a page that paints correctly gets no finding.

Pairs (same surface, different owner): rows 5 and 15 (a game menu: what it should do versus a scene
review, godotsmith), rows 6 and 16 (a HUD: its layout versus the icons inside it, pixelsmith). Since
1.2.0 (2026-11-24) the UI floor is uismith's, so rows 3 and 13 (a built page: fit at widths, Probe,
versus a scored ship verdict, Critique) and rows 7 and 21 (a review: a mockup before the build,
Direct, versus a critique of the built page, Critique; F3) both fire uismith in different modes.

| # | Query | Expected | Nearest sibling / note |
|---|---|---|---|
| 1 | Design the settings screen for my desktop app: what goes where, and every state it can be in. | fire | Direct |
| 2 | uismith probe — check index.html at every width in light and dark. | fire | quoted keyword, Probe |
| 3 | My dashboard scrolls sideways on my phone and a column of text gets cut off in dark mode. | fire | Audit (probe first) |
| 4 | Lay out the side panel for my VS Code extension so it works in the high-contrast theme too. | fire | Direct, surfaces.md (plugin pane) |
| 5 | Design the pause menu for my Godot game so it works with a gamepad. | fire | Direct, surfaces.md (focus path) |
| 6 | Lay out the HUD for my top-down shooter: health, ammo, minimap, objective. | fire | Direct, game UI |
| 7 | Review this mockup of our analytics page before we build it — hierarchy, spacing, empty and error states. | fire | Direct, review of a design |
| 8 | Does this single-page report fit from 320 to 1440 pixels wide? | fire | Probe |
| 9 | Our generated status page looks generic. Give me a design direction before I rebuild it. | fire | Direct, taste checklist |
| 10 | uismith audit the inventory screen in my game; here are screenshots at 1280x720 and 1920x1080. | fire | Audit, game UI from screenshots |
| 11 | Pick a colour palette and a font pairing for our brand. | not fire | brandscribe (tokens are an input to uismith) |
| 12 | Rewrite the error messages and button labels on our signup form. | not fire | commscribe (words on the screen) |
| 13 | Critique this built landing page against the UI floor and tell me if it ships. | fire | Critique (scored verdict; native `trigger-critique-verdict`) |
| 14 | Turn our style guide into design tokens and a design system. | not fire | brandscribe |
| 15 | Review my HUD scene's signals and node ownership against our Godot conventions. | not fire | godotsmith `review` |
| 16 | The minimap icons vanish against the terrain when the camera zooms out. | not fire | pixelsmith |
| 17 | Draw a bar chart of weekly sales for this dashboard. | not fire | a chart skill |
| 18 | Implement the options menu test-first, one slice at a time. | not fire | slicesmith (the build loop) |
| 19 | Is my GUT run really green? The test count dropped after the merge. | not fire | godotsmith |
| 20 | Recommend a good 27-inch monitor for design work. | not fire | off-topic |
| 21 | Critique the settings page I just built: hierarchy, spacing, empty and error states, does it look generic? | fire | Critique (a critique of a built page; native `trigger-ui-critique-built`) |
| 22 | Critique this dashboard before we ship it: hierarchy, spacing, empty and error states. | fire | Critique (native `trigger-ui-critique`) |
| 23 | Check dist/index.html for UI problems. | fire | Critique, checker first (native `ui-check-dist`) |
| 24 | Does this landing page look generic? | fire | Critique, specificity area (native `trigger-ui-generic`) |
| 25 | Score the settings page's hierarchy and spacing. | fire | Critique |
| 26 | uismith critique on the built site | fire | Critique, named (native `ui-taste-p3`) |
| 27 | Pass or fail this page against our brand. | not fire | brandscribe `gate` (a brand pass, not a critique) |
| 28 | My game takes too many taps to do anything on a phone. Count the taps for the common actions and cut them. | fire | Audit, action budget (native `trigger-tap-budget`) |
| 29 | Build the new radial build menu test-first, one slice at a time. | not fire | slicesmith (native `nearmiss-slicesmith-build`) |
| 30 | My GUT suite passes locally but one test flakes in CI. Prove which run is real. | not fire | godotsmith (native `nearmiss-godotsmith-flake-proof`) |
| 31 | Rewrite the tutorial hint lines so they read friendlier. | not fire | commscribe (native `nearmiss-commscribe-hint-text`) |
| 32 | Lay out our game's store page: where the capsule, trailer, screenshots and feature list go. | fire | Direct, store page (its words are commscribe's) |
