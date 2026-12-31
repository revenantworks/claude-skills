# Trigger Evals — 26 queries (12 should / 14 shouldn't)

Counts: 26 queries (12 should, 14 should-not, 5 pairs)

Provenance: re-anchored to v2.0.0, 2026-12-31. **Not run against the current description.** Give a fresh model only the names and descriptions of the pack's skills, ask which one starts for each query, and compare with the Expected column.

| # | Query | Expected |
|---|---|---|
| 1 | "The huts disappear against the forest terrain when I zoom out to the formation view" | SHOULD — vanishes against terrain |
| 2 | "Run the cross-band art look test on this scene" | SHOULD — test entry |
| 3 | "Write a pixel-art style guide for the carrier game — fighters, wings, and fleets have to read at every zoom" | SHOULD — art bible, zoom bands |
| 4 | "Brief a pixel artist for 16 px units that must read as formation blocks at distance" | SHOULD — brief entry |
| 5 | "Which sprite size should I use for a colony sim that zooms from one person to the whole region?" | SHOULD — per-scale rule |
| 6 | "Design the strategic icons for the zoomed-out map, like an RTS does" | SHOULD — far-band icon vocabulary |
| 7 | "pixelsmith audit — score this art bible against your rules" | SHOULD — audit entry |
| 8 | "Write the prompt for the sprite generator so the warriors read on both hills and forest" | SHOULD — generator brief |
| 9 | "I can't upload the screenshot — can we still check whether the scene reads at each band?" | SHOULD — text-described path |
| 10 | "pixelsmith" | SHOULD — bare invocation; Direct (the default) is the expected reply |
| 11 | "Draw me a 32x32 warrior sprite" | SHOULD NOT — drawing is an art tool's |
| 12 | "Implement the crossfade shader between the near and mid render bands in Godot" | SHOULD NOT — engineering |
| 13 | "Pick the brand palette for the studio's launch page" | SHOULD NOT — brandscribe |
| 14 | "Make my platformer's hero sprite look better" | SHOULD NOT — near-miss: single scale, no band model |
| 15 | "Add dithering and a CRT filter to my retro game's sprites" | SHOULD NOT — near-miss: single-scale pixel-art polish |
| 16 | "Convert this photo into pixel art" | SHOULD NOT — near-miss: conversion, not direction |
| 17 | "Write the LOD system so distant units swap to billboards" | SHOULD NOT — near-miss: LOD code, not art rules |
| 18 | "Summarize this GDC talk about art bibles for my team" | SHOULD NOT — summary, not direction |
| 19 | "The band alpha clamp hides units at mid — check the clamp value against the band spacing" | SHOULD NOT — near-miss: godotsmith (a number checked against a bar), pair of 1 |
| 20 | "Balance the unit stats so cavalry beats archers" | SHOULD NOT — game design, not art |
| 21 | "My units are pixel sprites on billboards in the 3D orbit view and they blur when I zoom — what are the art rules?" | SHOULD — `3d` mode, billboard rules |
| 22 | "pixelsmith 3d — write the rules for carrying our pixel look into the 2.5D band" | SHOULD — `3d` mode, explicit |
| 23 | "Write a low-poly style guide for my 3D platformer" | SHOULD NOT — near-miss: general 3D art, no pixel grid |
| 24 | "Set up the SubViewport so my 3D scene renders at 640x360 and upscales cleanly" | SHOULD NOT — near-miss: engine setup (godotsmith / the game's engineering) |
| 25 | "Run this diffusion workflow on my GPU and save the sprites" | SHOULD NOT — near-miss: comfyrunner (rendering a workflow, not directing art) |
| 26 | "My footstep loop clicks at the seam" | SHOULD NOT — near-miss: soundsmith (game audio, not pixel art) |

## Edge notes

- **1 and 14:** both say "my sprite looks wrong". Query 1 names a second zoom level and a terrain. Query 14 names one scale and no terrain, and stays off.
- **1 and 19:** both say units vanish at mid. Query 1 is a complaint by eye. Query 19 asks for a number checked against a bar, which is godotsmith's.
- **3 and 18:** building a style guide starts the skill. Summing one up does not.
- **21 and 24, 22 and 23:** art rules for pixel art in 3D start it. Viewport setup is the engine's, and a 3D style with no pixel grid is general 3D art.
- **17** asks for code and must stay off although the description says "billboards".
