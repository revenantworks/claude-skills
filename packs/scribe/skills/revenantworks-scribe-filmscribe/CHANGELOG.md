# Changelog — revenantworks-scribe-filmscribe

All notable changes to this skill. Format: Keep a Changelog; versions follow SemVer.

## [1.2.0] — 2026-12-10

### New

- Each scene opens wide and eases in to the director's shot over 5 seconds (`WIDE`, `WIDE_SKIP`).

### Fixed

- Side cards keep one fixed spot each, so they no longer overlap or jump when another fades; labels move off the cards.
- A look pass: softer point falloff and a size cap, a tighter bloom, a per-scene exposure table (`EXPO`), a black cold open that warms in, dimmer backgrounds and labels with a dark backing.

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
