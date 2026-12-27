# Craft: what the best map films do, and the niche

Scanned 2026-12-10 (see SOURCES.md). The references are broadcast map documentaries and the
large animated-history channels, text-to-map-video tools, and shared interactive films on
Claude's Explore page.

## Parity checklist (what viewers expect)

- Movement tells the story: routes draw in time with the words, armies move as unit blocks.
- Territory changes are shown, not said: who held what, building over the timeline.
- Terrain gives scale: relief, rivers, coastline detail at close range.
- A date that moves: a year counter or ribbon so the viewer knows when they are.
- Orientation when zoomed: a locator inset.
- Sound design: narration first, a score under it, effects at the moments that matter.
- A captions toggle on every film (off at the start on map films), and a script the viewer can read.
- A cover that moves, and a thumbnail made from it.

## Where this kit goes past the field (the niche)

- One source, two outputs: the same engine renders the MP4 and runs the interactive page.
- Interactive stops: at chosen moments viewers tap markers and territories for cards, then drag and
  zoom the map. A question shows as a side card; pausing at each one is a viewer toggle, off by default.
- Remixable: an episode is one data file (`scenes.js`), so a new episode is new data, not new
  code. That fits Explore's "Make your own" copy-and-change model.
- Offline and owned: local voice, a score composed in code, public map data, no stock footage.

## Things the field does that this kit leaves out

- Portraits and reenactments of real people (no likeness of real people here).
- Photographic terrain (the kit uses chart-style relief instead).
