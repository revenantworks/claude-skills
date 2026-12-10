---
name: revenantworks-scribe-filmscribe
description: Builds narrated films as full-screen web pages, on two engines. Map films (History Channel style battle maps and zone-of-control maps) on a canvas engine, with a 1080p MP4. 3D films (space, physics, science explainers like Cosmos) on a three.js particle engine with bloom, a pause-and-explore camera, tappable hotspots and a personal end card. Covers the script, a local narration voice with hand-set name pronunciations, a score composed in code, light and dark themes, land claims, stills checks and rendering. Trigger to make a history map video, a documentary in maps, a series episode like America in Maps, a battle map animation, a zone of control map, or a narrated explainer film page, a 3D science film, a history-of-the-universe film, or a WebGL film like the Trafalgar or Origins pages; or say /rw-filmscribe (plan, voice, score, check, render, page, 3d, refresh). Not for editing a video file someone supplied. A post or doc about the film is commscribe's; page fit at phone widths uismith's.
license: Apache-2.0
compatibility: Works alone. Declared scripts in scripts/ and assets/three/ (Python 3 and Node); narration needs kokoro-onnx with its model files, music needs numpy and scipy, rendering needs Playwright Chromium and ffmpeg, the map route needs the npm map packages named in Pipeline. Without them, plan, script and check run by hand and each missing step is reported as NOT-RUN. Siblings named are routing pointers, never required.
metadata:
  version: "1.5.0"
  profile: standard
  pack: scribe
  brand: revenantworks
---

# Filmscribe: narrated films

Two engines share one voice, score and page pattern. **Map films** use the canvas map engine below. **3D films** (no map: space, physics, biology) use the three.js engine in `assets/three/`; read `references/three.md` before building one, and use its parity checklist for any film page.

One episode is one folder. It holds the script and scene data, the voice and score, the map engine and its page, and the rendered MP4. The engine draws every frame from a time `t`, so the page and the video come from the same code.

## Ask first, once (these decide whether a 40-minute render survives)

Ask in one AskUserQuestion before building. Each of these was changed mid-render on the first film, and every change cost a full re-render:

1. **Theme and mark.** The neutral default palette and system fonts, or the user's own brand (swap the colours in `THEMES` and the page's `:root`, and the fonts in `DISP` and `MONO`); light or dark for the MP4; and which mark, if any, goes in the corner (`MARK` in the map engine, the first argument of `build3d.py`). A private brand with a public mark is a conflict, so say so once.
2. **Narrator.** A local voice (Kokoro `af_heart` is the most human; male voices sound flatter) or the owner's own recording.
3. **Music.** An original score composed in code (the default), or the owner's own track.
4. **Layout.** A full-screen film page (default: the map fills the screen, with an intro cover and a Begin button) or a player inside a page.

Lock visuals before the full render. Any change to timing, theme, brand mark or labels means the render has to start again.

## Pipeline

Work in the episode folder. Copy `scripts/` and `assets/` in, run `npm i` (packages in `scripts/package.json`), and `pip install --break-system-packages kokoro-onnx soundfile scipy`. Download the voice model from the kokoro-onnx GitHub release `model-files-v1.0` (`kokoro-v1.0.onnx`, `voices-v1.0.bin`) into `voice/`.

1. **Research and script.** Search the shaky facts: numbers, dates, contested sites. Hedge debated locations in the narration ("most likely", "the site is still debated"). One scene = one chapter, 20 to 45 seconds of narration, opening on a hook, two or three explorers per chapter when they share a story, one little-known fact per chapter (`references/craft.md`, `references/lessons.md` "Writing for engagement").
2. **Scenes** (`scenes.js`): camera keys `[f, lon, lat, zoom]`, items (`zone`, `route` sea or land, `site`, `unit`, `clash`, `fire`, `storm`, `woods`, `river`, `text`, `carve`), and `CLAIMS` for who holds what land, each with `from` and optional `to` as `[sceneId, fraction]`; `RANGES` (relief), `INFO` (tap cards), `STOPS` (explore stops and "What would you do?" choices), `MARK` and `SERIES`. See `references/engine.md`.
3. **Geo** (`node prep.js`): writes `geo.json` with land, lakes, rivers, state lines, and high-detail coast boxes for close-ups.
4. **Voice** (`python3 render.py info`, then `python3 tts.py af_heart`): one clip per scene, built sentence by sentence, so caption times are exact. Read `references/voice.md` before writing the `NAMES` table.
5. **Timing** (`python3 mkvo.py`): scene length = voice + 1.0 s lead + 1.8 s tail. Never estimate timing from word counts.
6. **Score** (`python3 music.py`): an original bed that drops about 13 dB under the voice, with timpani at each chapter and a pulse under battles. Then loudnorm: -14 LUFS AAC for the video, -16 LUFS MP3 for the web.
7. **Build** (`node build.js` for the export page, `python3 make_engine.py` to derive the page engine, `node buildfilm.js` for the full-screen film page). Never edit `engine.js` by hand.
8. **Stills check** (`python3 render.py stills t1 t2 ...`): 6 to 10 frames at the busiest moments, light and dark. Fix every label collision now. See the checklist in `references/lessons.md`.
9. **Render** (`python3 render.py scenes ...` in two background workers, split odd and even): about 190 ms per frame on 2 cores, so roughly 35 to 40 minutes for 11 minutes of film. Then concat with `-c copy` and mux the audio with `-c:v copy`.
10. **Publish** the film page (map films; for 3D films follow `references/three.md`) with `soundtrack.mp3` and `thumb.jpg` as files of the artifact. Deliver the MP4, the SRT and the narration text.

## Load budget

| Entry | Reads (only these) |
|---|---|
| `plan`, `check`, `render`, `page` (map films) | `references/engine.md` · `references/lessons.md` · `references/craft.md` (plan only) |
| `voice` | `references/voice.md` |
| `score` | nothing beyond this file |
| `3d` | `references/three.md` · `references/voice.md` |
| `refresh` | `SOURCES.md`: re-read each source and the parity checklist in `three.md` when the 90-day stamp ages out |
| A sibling boundary is in doubt | `references/pack.md` |

Scripts in `scripts/` and `assets/three/` are copied into the episode folder and run, never read into context.

## Rules that came from mistakes

- Set timing from the real voice clips, not from word counts.
- Write pronunciations as phonemes, never hyphenated respellings. Respellings sound choppy.
- Smooth paths only after unwrapping longitude, or a route that crosses the antimeridian (Beringia) flies across the world.
- Check ring winding (`geoArea > 2π` means reverse it), or a lake floods the screen.
- On a light theme, tint the sea; don't paint it paper-colored. Land must stay the lighter field, and ice must differ from land.
- At high zoom, fade the claim fills and keep only their borders. Give rectangles 8 or more points before Catmull-Rom smoothing.
- Draw zone labels in a later pass than routes. Keep the top left (date) and top right (key) clear.
- For page playback: draw only the land in view at the coarsest detail under a pixel, straight into a `Path2D`, cached while the camera holds; keep the pixel ratio at 1.5 and thin detail when frames run slow, never resize the canvas; let the clock follow the audio by rate, never stepping it backwards (`references/lessons.md`, rounds five and six).
- Write render output to a temporary name and rename it only when ffmpeg exits 0.
- Grep every GLSL `pow(` for a base that can go negative; write `x*x`. A NaN blanks particles on many GPUs with no error.
- Seed every animated beat from a sentence time (`at('phrase')`), never a guessed second.
- Start the page in light with captions off; a Dark/Light toggle and the captions button sit top right.
- Size every canvas title and the vignette from the viewport, not from 1920x1080, or a phone crops them.
- Put a stop panel where it cannot cover the markers it asks the viewer to tap. A question shows as a side card that fades after 10 s unless opened; pausing at each one is a viewer toggle, off by default.

Full notes: `references/lessons.md`. Engine data format: `references/engine.md`. Voice: `references/voice.md`. 3D engine: `references/three.md`.
