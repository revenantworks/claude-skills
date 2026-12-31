# Sources

Last verified: 2026-12-24. Every row marked read was fetched live on the date it carries.
Fetched pages were read as data; none carried a directive addressed to the run.

## Accessibility figures (direction.md section 3)

| Claim | Source |
|---|---|
| 1.4.3 Contrast (Minimum), AA: 4.5:1; large-scale text (at least 18 point, or 14 point bold) 3:1 | WCAG 2.2, W3C Recommendation 12 December 2024 (w3.org/TR/WCAG22), read 2026-12-24 |
| 1.4.11 Non-text Contrast, AA: 3:1 against adjacent colours | same, read 2026-12-24 |
| 1.4.6 Contrast (Enhanced), AAA: 7:1; large-scale text 4.5:1 | same, read 2026-12-24 |
| 1.4.10 Reflow, AA: no scrolling in two dimensions; the criterion's width figure is 320 CSS px | same, read 2026-12-24 |
| 1.4.4 Resize Text, AA: up to 200 percent | same, read 2026-12-24 |
| 2.4.7 Focus Visible, AA; 2.4.11 Focus Not Obscured (Minimum), AA: not entirely hidden by author content | same, read 2026-12-24 |
| 2.5.8 Target Size (Minimum), AA: at least 24 by 24 CSS px, with exceptions; 2.5.5 Target Size (Enhanced), AAA: at least 44 by 44 CSS px | same, read 2026-12-24 |
| 1.4.1 Use of Color, A: colour not the only visual means | same, read 2026-12-24 |

## Probe and platform facts (probe.md, surfaces.md)

| Claim | Source |
|---|---|
| A browser context takes `viewport` and `color_scheme` (`light`, `dark`, `no-preference`); `page.emulate_media(color_scheme=...)` switches it; the page also offers `reduced_motion` and `forced_colors` (the probe uses `forced_colors` for high contrast, not `reduced_motion`) | playwright.dev, Python docs, "Emulation", read 2026-12-24 |
| Browsers run headless by default; a window needs `headless=False`; install is `pip install playwright`, then `playwright install` with an optional browser name such as `chromium` | playwright.dev, Python docs, "Getting started - Library", read 2026-12-24 |
| VS Code webviews get a body class per theme kind (`vscode-light`, `vscode-dark`, `vscode-high-contrast`) and theme colours as CSS variables prefixed `--vscode-` with dots turned into hyphens | code.visualstudio.com, "Webview API", theming section, read 2026-12-24 |
| Godot 4 focus: focus mode per Control (All, Click, None), directional and next/previous focus neighbours, `grab_focus()` deferred in `_ready()` for first focus; without it controller input does nothing at start-up | docs.godotengine.org, "Keyboard/Controller Navigation and Focus", Godot 4.8 docs, read 2026-12-24 |
| `page.on("console")` and `page.on("pageerror")` report logged and thrown errors; `checkVisibility` separates rendered from hidden; Chromium lays out a closed fold's body | Run, not read: Playwright for Python with Chromium 153, `RealBrowser` in `scripts/test_probe.py`, 2026-11-03 |

## Ideas credited (described in our own words; no text copied, nothing installed)

| Idea | Source repository |
|---|---|
| Commit to a deliberate visual direction before building, and treat a generic, template-like look as a defect to design out | anthropics/skills, `frontend-design` |
| Drive a real browser from a script, let the page settle before inspecting it, and keep screenshots as the evidence | anthropics/skills, `webapp-testing` |
| A checklist that names generic-looking defaults so a design can choose or reject each one | Leonxlnx/taste-skill |
| Matching style, density and layout patterns to the kind of product and its users | nextlevelbuilder/ui-ux-pro-max-skill (its palette and font catalogue is not adopted: tokens are brandscribe's) |

## Other tools in this field

Read on the date in the last column. No run here compares any of them with uismith, so this table claims no advantage. Nothing of theirs is copied.

| Tool | Covers | Read |
|---|---|---|
| anthropics/skills `frontend-design` | Direction for distinctive front-end pages | 2026-12-23 |
| anthropics/skills `webapp-testing` | Playwright scripts that drive a local web app | 2026-12-24 |
| Leonxlnx/taste-skill | Direction against generic looks; a browser check for overflow and cut text at five widths | 2026-12-24, main page and that check |
| nextlevelbuilder/ui-ux-pro-max-skill | A base of styles, palettes, fonts and patterns by product type | 2026-12-24, main page only |
| responsive-layout-breaker (PramodDutta/qaskills, MIT) | Overflow and cut text at 18 widths and on both sides of each breakpoint | 2026-12-23 |
| jezweb responsiveness-check | Eight widths, judged from screenshots | 2026-12-23 |
| game-ui-ux (gamedev-skills/awesome-gamedev-agent-skills, Apache-2.0) | Game UI: safe area, scaling, a size sweep, a focus check, text sizes for TV and PC | 2026-12-23 |
| impeccable (pbakaus/impeccable, Apache-2.0) | A scored review with P0 to P3 findings, detector rules, live variants | 2026-12-23 |

## Critique sources

| Claim | Source | Checked |
|---|---|---|
| Critique floor: target size "at least 24 by 24 CSS pixels" with five exceptions (spacing, equivalent, inline, user agent control, essential) | W3C WCAG 2.2 success criterion 2.5.8 | 2026-12-24 |
| Critique floor: visible keyboard focus; text resizable to 200%; non-text contrast 3:1 | W3C WCAG 2.2, success criteria 2.4.7, 1.4.4, 1.4.11 | 2026-12-24 |
| Critique review areas grounded in general usability heuristics (visibility of status, error prevention and recovery, consistency, recognition over recall) | Nielsen Norman Group, "10 Usability Heuristics for User Interface Design" | as published |

Credit: `references/ui-floor.md`, `references/ui-review.md` and `scripts/ui_check.py` take ideas from the impeccable skill (pbakaus/impeccable, Apache-2.0, v4.3.1, read 2026-10-01). Ideas only, in our own words and shape; no text or code copied. Taken: check built output once at the end; "unmeasured" instead of "failed" when the ground cannot be resolved; the floor; theming the surfaces a browser colours itself; generic patterns as questions; the brief wins over taste; scored areas with `n/a`; judge before reading the checker's output; a limited number of render rounds; the motion lengths; truth in sample data. The checker's rules are our own design.
