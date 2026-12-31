# Trigger evals — brandscribe

Provenance: brandscribe v1.1.23. The rows with a native case ran under `claude plugin eval`; results are in `RESULTS.md`. An early draft of rows Y1 to Y9, Y11, Y12 and N1 to N12 was judged once, cold, on one model on 2026-10-01, and all agreed; the description has changed since. No other row was run. Read each query against the name and description only. **Re-anchored to v2.0.0, 2026-12-31:** rewritten for version 2.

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
| Y8 | "We run two brands from one repo. Set up both so each request picks the right one." | brandscribe (build, two brands) | — |
| Y9 | "Update our brand voice: we want it warmer, and add before/after examples." | brandscribe (build, voice) | — |
| Y10 | "Make a one-page guide of our colours, type and logo rules that I can send to a printer." | brandscribe (export guide-card) | — |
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
| N11 | "Build a slide deck about our quarterly results." | none (a slide tool) | — |
| N12 | "Write CLAUDE.md rules so the AI follows our coding style." | rigwright | — |
| N13 | "Build me a landing page for a neighbourhood bakery." | none (the model builds) | `nearmiss-build-landing` |
| N14 | "Make a bar chart of weekly signups." | none (a chart) | `nearmiss-bar-chart` |
| N15 | "Fix the re-render bug in this React component." | none (debugging) | — |
| N16 | "Rewrite the empty-state and error copy on this signup form." | commscribe (ui profile) | — |
| N17 | "The hut sprite vanishes against the grass when zoomed out; fix its palette." | pixelsmith | — |
| N18 | "The settings page I just built scrolls sideways at 375 px in dark mode; check it at every width." | uismith (probe: fit across widths and themes) | `nearmiss-uismith-fit` |
| N19 | "Critique this dashboard before we ship it: hierarchy, spacing, empty and error states." | uismith (critique) | — |
| N20 | "Check dist/index.html for UI problems." | uismith (critique) | — |
| N21 | "Does this landing page look generic?" | uismith (critique) | — |
| N22 | "Score the settings page's hierarchy and spacing." | uismith (critique) | — |
| N23 | "brandscribe ui on the built site" | uismith (critique) | — |
| N24 | "Critique the settings page I just built: hierarchy, spacing, empty and error states, does it look generic?" | uismith (critique) | `nearmiss-uismith-critique` |
| N25 | "We need a jingle for our brand, something calm that loops." | soundsmith (brand audio) | — |

## Edge notes

- **Y9 and N5** share the word "voice". Changing the stored brand voice is brandscribe. Writing one message in a voice is commscribe, even with the voice file handed in.
- **Y1 and N2.** A design system from a guide or definition is brandscribe. One from React code is the design-sync command.
- **Y13 and N8, Y14 and N12.** Putting a brand onto a README or generated output is brandscribe. Renaming a skill pack is skillwright. Standing rules for the AI are rigwright.
- **Y5 and N24.** Passing a page against the stored brand is brandscribe. Judging the page's layout, states or generic look is uismith.
- N4: house colours in fiction are no brand palette. N11: slides may pick up the default design system with no skill involved.
- Misses among the should rows: make the triggers plainer. Fires among the should-not rows: sharpen the boundary sentence.
