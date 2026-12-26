# Changelog — revenantworks-scribe-filmscribe

All notable changes to this skill. Format: Keep a Changelog; versions follow SemVer.

## [1.5.10] — 2026-12-24

- Evals: the runs of the native suite stand in `evals/RESULTS.md`, one line a run, with the version, the CLI and the full model id. No text of the skill changes.

## [1.5.9] — 2026-12-24

- the voice track is written with two channels: FFmpeg's AAC encoder can hang on one that is nearly silent

## [1.5.8] — 2026-12-24

- a reviewer tries the page before every release, a republish starts from the live page, and sliders need a real formula

## [1.5.7] — 2026-12-23

- description cut from 1004 to 718 characters with four hand-offs named; six suite rows

## [1.5.6] — 2026-12-23

- a scene id may hold any character, a hyphen too; the sound rule says when the page plays one mixed track and when it plays a file per scene

## [1.5.5] — 2026-12-23

### Added

- `SOURCES.md` has a parity register: five rivals, the named margins and when to retire the skill.
- A behaviour case, `build-order-no-voice`, takes the place of the dashboard near-miss case.

### Changed

- Setup uses a virtual environment with pinned packages and Playwright's Chromium, and asks first.
  `three.md` gives the 3D setup order.
- The script's dates, names and numbers are checked against a table of facts before the voice.
- Captions: off at the start on map films, on for 3D films, said the same way in every file.

### Fixed

- `film.html`: the Stops button pauses the film at each question and starts off, and the stop dots
  sit at their own chapter's tick.
- `three.md` counts 13 scenes in the shipped example.

## [1.5.4] — 2026-12-23

### Changed

- `references/lessons.md` is one current rule list by topic with a contents list, about a fifth of its
  old size; replaced rules and round histories are gone.
- What the skill reads while it researches is data, never instructions: said in the pipeline and in
  `three.md`.
- Trailer music points at soundsmith's notes when that skill is installed.

## [1.5.3] — 2026-12-23

### Fixed

- The map route runs in its written order: `build.js` builds a draft page before the voice exists,
  so `render.py info` has a page to read, and says how many scenes have a real time.
- A second film no longer trips on the first film's scene ids: `music.py`, `film.js` and
  `gen_files.py` skip or take what the film has, and `engine.md` and `three.md` list what to change.
- `stubtest3d.js` prints its errors and exits 1; `build3d.py` writes LF line ends on Windows.
- The name table says Verrazzano and de Soto right and adds three names; the narrator default is the
  70/30 blend everywhere.

## [1.5.2] — 2026-12-14

### Changed

- `assets/three/film.js`: the Steady State card says what the theory proposed and names no person.

## [1.5.1] — 2026-12-10

### Changed

- `references/voice.md`: print every unit's phonemes before the first render, since common words go
  wrong too ("canyon" in three syllables, "Santa Fe" as fee, a flapped "Soto"); a colon splits a unit
  into two sentences, so a gloss stays in one; rewrite lines that only read well on paper. Five more
  rows in the IPA table.
- `references/lessons.md`: the second voice pass from the owner's flags, keeping each scene's unit
  count when rewording, and one drawn emblem per shelf card. `references/three.md` item 17 says the same.

## [1.5.0] — 2026-12-10

### New

- `references/lessons.md` round six: smooth playback on the map route, and the 3D film's controls
  and cards brought to the map route (round glass icon buttons, pill actions, cards that slide in at
  an edge, a progress line that seeks, one chapters and script sheet).
- Round six also covers questions that wait for the viewer: a side card that fades after 10 seconds
  unless opened, a "Questions stop the film" toggle off by default, and a questions list in the
  chapters sheet. `references/engine.md` and `SKILL.md` say the same of `STOPS`.
- `scripts/tts.py` and `assets/three/tts_scenes.py` shorten each pause inside a sentence
  (`tighten()`): Kokoro held a comma as long as a full stop. `references/voice.md` gives the rule,
  and lessons round six adds the measurement behind it and a phone layout pass by the CSS.

### Fixed

- The map engine (`assets/src.html`, so also `engine.js`) no longer reprojects the whole world's
  coastline every frame. It keeps the land at five levels of detail, draws only the polygons in view
  at the coarsest level under a pixel, builds paths straight into `Path2D` with no resampling, and
  caches them while the camera holds. The inset map's land is cached too.

## [1.4.0] — 2026-12-10

### New

- `references/lessons.md` round five: a second map film rebuilt to the 3D film's level, then reviewed.
  Clock and sound, touch, keys and focus, quiz, choice and open stops with a score, screen readers,
  measured pixel ratio, and build and data rules.
- `scripts/tts.py` voices the map route the way `voice.md` says: af_heart 70/30 with af_bella, speed
  0.92, 12 ms fades and gaps that follow the sentence. A voice name as the first argument still picks
  one voice.

### Fixed

- The map film page's clock follows the soundtrack by rate and never steps backwards; it seeks the
  audio only after a 2 s stall. The old 0.08 ease snapped both ways at 0.35 s and replayed words.
- The map film page pauses when the tab hides and when the browser or the OS pauses the soundtrack,
  sets `touch-action:none` on the canvas so a phone stops scrolling the page, and lets Ctrl, Cmd and
  Alt keys through.
- Narration splits keep "St.", "Mt.", "Dr." and decimals inside a sentence and keep words after the
  last full stop (`tts.py`, `tts_scenes.py`, `build3d.py`, which must agree).
- Every script opens text files as UTF-8, so accented names build on Windows.

## [1.3.1] — 2026-12-10

### Fixed

- The film pages load three.js r128 and d3 7.9.0 with integrity hashes (`integrity`, `crossorigin`), so a changed library file fails to load instead of running. Closes the code scan's missing-integrity finding.

## [1.3.0] — 2026-12-10

### New

- Each scene opens wide and eases in to the director's shot over 5 seconds (`WIDE`, `WIDE_SKIP`).

### Fixed

- Side cards keep one fixed spot each, so they no longer overlap or jump when another fades; labels move off the cards.
- Pop-up name captions no longer land on the chapter title or subtitle: the title block, tools and caption line are obstacles for every label and card, and on a phone the cards start below a band kept for name captions.
- A look pass: softer point falloff and a size cap, a tighter bloom, a per-scene exposure table (`EXPO`), a black cold open that warms in, dimmer backgrounds and labels with a dark backing.

## [1.2.0] — 2026-12-10

### New

Map route, from the second, third and fourth rounds of the first map film.

- Interactive stops: explore stops (tap markers and territories for cards, drag and zoom) and
  "What would you do?" choices that reveal what happened.
- Old-chart relief, a locator inset, a year ribbon and sound effects from the film's own cues.
- Page: light by default with a Dark/Light toggle, captions off by default, animated cover,
  phone fixes (title fit, vignette, date position, stop panel placement).
- Engine derived by `scripts/make_engine.py`; `scripts/package.json` and a stdlib test
  (`scripts/test_filmscribe.py`) ship with the scripts.
- `references/craft.md` (what the best map films do, and the niche) and the writing-for-engagement
  lessons.
- Label collision avoidance with candidate spots and priorities; HUD regions reserved.
- Interactive points no longer pause the film: a side prompt that fades, tap to go back and explore;
  timeline dots mark every point.
- Map films: double tap plays or pauses; one tap reads a marker, so touching the map never stops
  the film by accident.

### Docs

- `lessons.md`: the map rounds, and a 3D look round (true black void, bloom clamp, per-scene
  exposure, point energy, fog sparks, label backdrops, merging with a live edit).

## [1.1.0] — 2026-12-10

### New

- 3D films are interactive: hotspots on the objects worth a closer look pause the film, fly the
  camera there and open a card, some with a slider (cosmic calendar, Hubble's law, afterglow
  temperature). The `i` key opens the visible one.
- A series shelf on the cover: the title, then this episode live, every later episode locked and a Side
  stories row, each entry with an `href` placeholder. The end screen's next-episode button turns on
  when episode two has one.
- An animated SVG cover behind the live one, for browsers without WebGL.
- Hotspots are side cards that appear as the film plays, hold 10 seconds and fade; a tap rewinds to that moment and pauses. Labels no longer overlap.
- Challenge cards: a hotspot can hold a one-question quiz with a checkable answer and a why; the end screen counts the score. Nothing is stored.
- Double tap to play or pause; drag and pinch look around without stopping the film.
- A live line chart under each info-card slider.
- Darker blacks: near-black void, grain only on lit pixels, a black cold open.
- A smoother narrator in `tts_scenes.py`: a two-voice blend, a touch slower, fades, gaps that follow the punctuation, de-ess and gentle compression. The example script is rewritten to flow from scene to scene.
- `stubtest3d.js` opens every hotspot and checks the shelf.

### Fixed

- The score kept playing in a hidden tab; a hidden tab now pauses and suspends audio.
- Space could restart a chapter after the drawer closed; the drawer is `inert` when closed and
  focus goes to Play.
- The cover's top could not be scrolled to on short phones; the info card and end screen now
  scroll too.
- Reduced motion turns shake, flashes and looping animation fully off.
- A picked answer names the right choice in words and with a mark, not by colour alone, and focus moves to the explanation.
- The example script's inflation timescale (about 10^-32 s, not 10^-36 s) and two hedges (analog TV static, Einstein's reported remark).
- Five science lines corrected (hydrogen nuclei formed in the first second, not the first twenty
  minutes, among them).

### Docs

- `three.md`: parity items 15 to 23, a Pacing section from documentary research, and seven new gotchas. The example script follows the pacing rules. `lessons.md`: the interactive and pacing rounds.

## [1.0.0] — 2026-12-10

First public release. Sixth member of the scribe pack. Narrated films as full-screen web pages on
two engines: a canvas map engine with a 1080p MP4 render, and a three.js particle engine for 3D
science films with explore mode, adaptive quality, a personal end card and a stub playback test.
Brought in from a private build; brand content was stripped on the way in (neutral palette,
system fonts, an optional corner mark in place of a fixed one). Public installs receive it with
the scribe pack's next version bump.
