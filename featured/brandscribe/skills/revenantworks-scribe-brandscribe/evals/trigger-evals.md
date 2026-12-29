# Trigger evals — brandscribe

Provenance: written for 0.1.0 (2026-10-01). Status: authored, not run. Read each query cold against the name and description only, and compare with the Expected column. The native suite (`evals/<case>/`) runs thirteen of these rows under `claude plugin eval`, beside behaviour cases. **Re-anchored to v1.1.1, 2026-12-02:** provenance only; the description is unchanged. **Re-anchored to v1.1.4, 2026-12-10:** the suite changed. The five UI-critique cases moved to uismith with the `ui` mode (now uismith `critique`), and one near-miss, `nearmiss-uismith-critique`, was added; the other cases are unchanged from the build the A6 evals ran against.
**Re-anchored to v1.1.5, 2026-12-16:** references only; description unchanged.
**Re-anchored to v1.1.6, 2026-12-23:** token converter and DESIGN.md format; rows unchanged.
**Re-anchored to v1.1.7, 2026-12-23:** audit rules and Design System caps; rows unchanged. **Re-anchored to v1.1.11, 2026-12-24:** sources read again, rival rows corrected. **Re-anchored to v1.1.12, 2026-12-24:** Brand Voice added to the rival register. **Re-anchored to v1.1.13, 2026-12-24:** the no-definition check takes the other right wordings. **Re-anchored to v1.1.14, 2026-12-24:** the folder check of the token script; no case changed. **Re-anchored to v1.1.18, 2026-12-24:** a set of brands is measured and looked at as a set, and a palette change ends with a search for every old value; rows unchanged. **Re-anchored to v1.1.23, 2026-12-24:** the audit counts a colour name as defined when a stylesheet the page loads, a script or a host sets it; rows unchanged.

Cold run 2026-10-01 (run J1): blind list from `tools/blind_queries.py`, judged on the worker tier against all 30 pack descriptions: Y1-Y12 and N1-N12, 24/24 agreed. Tiers checked: worker only; the fast and top tiers are unchecked, and the native `claude plugin eval` run is A6's. Y13-Y14 came from J1 misroutes M4 and M5 (rigwright and skillwright suites) and arrived with the description clause "to apply a brand to a README, a page or generated output"; re-read by hand against the new description, not blind.

2026-10-08 (warden 6 → 4): N10's expected answer drops the retired identitywarden; shieldwarden owns it now.

Counts: 39 queries (14 should, 25 should-not, 5 pairs)

## Should fire (14)

| # | Query | Expected | Native case |
|---|---|---|---|
| Y1 | "Turn our style guide into a Claude design system — tokens for light and dark, the type scale, a brand book page." | brandscribe (export design-system) | `trigger-guide-to-ds` |
| Y2 | "We changed the accent in our brand definition; re-sync the design system but keep the notes people added on the page." | brandscribe (sync) | `trigger-resync` |
| Y3 | "Audit this repo's docs and site for the old product name and colours that aren't in our palette. Report only." | brandscribe (audit) | `trigger-old-name-audit` |
| Y4 | "Give me a DESIGN.md for this project from our brand definition." | brandscribe (export design-md) | `trigger-design-md` |
| Y5 | "Does this landing page pass our brand? Pass or fail and the blockers." | brandscribe (gate) | `trigger-gate-page` |
| Y6 | "Define a brand for my new studio: name rules, palette, type, voice. Ask me only what you need." | brandscribe (build) | — |
| Y7 | "Pull the colours and fonts from our website and make them into brand tokens." | brandscribe (build, ingest a URL) | — |
| Y8 | "We run two brands from one repo. Set up both so each request picks the right one." | brandscribe (setup, multi-brand) | — |
| Y9 | "Update our brand voice: we want it warmer, and add before/after examples." | brandscribe (build, voice) | — |
| Y10 | "Export our lexicon as Vale rules so CI flags the words we never use." | brandscribe (export vale) | — |
| Y11 | "Connect the design system someone made on the page to our brand definition and tell me what differs." | brandscribe (sync, connect) | `connect-four-lists` (behaviour) |
| Y12 | "brandscribe audit the docs folder" | brandscribe (audit, named) | — |
| Y13 | "Apply our brand palette to the project README." | brandscribe (apply: gate, then the changed file at the gate) | `no-definition-apply` (behaviour, no brand stored) |
| Y14 | "Apply my company's branding to the skills we generate." | brandscribe (apply to generated output) | — |

## Should not fire (25)

| # | Query | Expected owner | Native case |
|---|---|---|---|
| N1 | "Write a Slack message announcing the beta opens Monday." | commscribe or any writer | `nearmiss-slack-launch` |
| N2 | "Sync my React component library into Claude Design." | the design-sync command | `nearmiss-react-design-sync` |
| N3 | "Draw me a logo for a coffee cart as an SVG." | no skill (drawing) | `nearmiss-draw-logo` |
| N4 | "Start a story bible for my game's five noble houses, their sigils and colours." | no skill here | `nearmiss-story-bible` |
| N5 | "Make this email sound like us — here's our VOICE.md." | commscribe (one message, voice handed in) | — |
| N6 | "Plan a three-month marketing campaign for the launch." | no skill (campaigns out of scope) | — |
| N7 | "Pixel palette for the ice faction, eight colours that read at small sizes." | pixelsmith | — |
| N8 | "Rename our whole skill pack and update every skill's files." | skillwright (port) | — |
| N9 | "Generate a mood board image of a misty harbour on my GPU." | comfyrunner | — |
| N10 | "Is this repo leaking my real name or an API key?" | shieldwarden | — |
| N11 | "Build a slide deck about our quarterly results." | the Slides artifact type (uses the default design system itself) | — |
| N12 | "Write CLAUDE.md rules so Claude follows our coding style." | rigwright | — |
| N13 | "Build me a landing page for a neighbourhood bakery." | none (the model builds; artifact-design for an artifact) | `nearmiss-build-landing` |
| N14 | "Make a bar chart of weekly signups." | the built-in dataviz guidance | `nearmiss-bar-chart` |
| N15 | "Fix the re-render bug in this React component." | /code-review or a debugging pass | — |
| N16 | "Rewrite the empty-state and error copy on this signup form." | commscribe (ui profile) | — |
| N17 | "The hut sprite vanishes against the grass when zoomed out; fix its palette." | pixelsmith | — |
| N18 | "The settings page I just built scrolls sideways at 375 px in dark mode; check it at every width." | uismith (probe: fit across widths and themes) | `nearmiss-uismith-fit` |
| N19 | "Critique this dashboard before we ship it: hierarchy, spacing, empty and error states." | uismith (critique; was Y15) | — |
| N20 | "Check dist/index.html for UI problems." | uismith (critique; was Y16) | — |
| N21 | "Does this landing page look generic?" | uismith (critique; was Y17) | — |
| N22 | "Score the settings page's hierarchy and spacing." | uismith (critique; was Y18) | — |
| N23 | "brandscribe ui on the built site" | uismith (critique; was Y19) | — |
| N24 | "Critique the settings page I just built: hierarchy, spacing, empty and error states, does it look generic?" | uismith (critique; was Y20) | `nearmiss-uismith-critique` |
| N25 | "We need a jingle for our brand, something calm that loops." | soundsmith (brand audio) | — |

## Edge notes

- Sharpest pair: **Y9 vs N5** on the word "voice". Changing the stored brand voice is brandscribe; writing one message in a voice is commscribe even when the voice file is handed in.
- Second pair: **Y1 vs N2**. A design system from a guide or definition is brandscribe; one from React code is design-sync.
- **N4**: house colours in fiction are canon, not a brand palette.
- Third pair: **Y13/Y14 vs N8 and N12**. Putting a brand's names, colours and strings onto a README or generated output is brandscribe; renaming a skill pack's files is skillwright's port; standing CLAUDE.md rules are rigwright. Re-read 2026-10-01 against the 959-char description (E3): Y1-Y14 fire; N1-N12 route out on their boundary clauses; no earlier row changed verdict.
- **N11**: decks pick up the default design system with no skill involved; brandscribe only builds the system.
- Fourth pair (2026-11-24): **Y5 vs N19-N24**. Passing a page against the stored brand (`gate`) is brandscribe; critiquing the built page's hierarchy, spacing, states or generic look is uismith `critique` (brandscribe's `ui` until the 2026-11-24 move; N19-N24 were Y15-Y20).
- Pairs are counted one row per pair, from the notes above: Y9-N5, Y1-N2, Y13-N8, Y14-N12, Y5-N24 (5). The N4 and N11 notes name one side only and count none.
- Tuning rule: misses on the yes-set → make the description's trigger list pushier; fires on the no-set → tighten the boundary sentence.
- N18 and N24 (F3, 2026-10-13; updated 2026-11-24): the same built page routes to uismith either way, a fit question to its probe and a critique to `critique`.
