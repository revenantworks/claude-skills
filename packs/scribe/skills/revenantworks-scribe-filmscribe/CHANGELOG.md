# Changelog — revenantworks-scribe-filmscribe

All notable changes to this skill. Format: Keep a Changelog; versions follow SemVer.

## [1.1.0] — 2026-12-10

### New

- 3D films are interactive: hotspots on the objects worth a closer look pause the film, fly the
  camera there and open a card, some with a slider (cosmic calendar, Hubble's law, afterglow
  temperature). The `i` key opens the visible one.
- A series shelf on the cover: the title, then this episode live, the next five locked and a Side
  stories row, each entry with an `href` placeholder. The end screen's next-episode button turns on
  when episode two has one.
- An animated SVG cover behind the live one, for browsers without WebGL.
- `stubtest3d.js` opens every hotspot and checks the shelf.

### Fixed

- The score kept playing in a hidden tab; a hidden tab now pauses and suspends audio.
- Space could restart a chapter after the drawer closed; the drawer is `inert` when closed and
  focus goes to Play.
- The cover's top could not be scrolled to on short phones; the info card and end screen now
  scroll too.
- Reduced motion turns shake, flashes and looping animation fully off.
- Five science lines corrected (hydrogen nuclei formed in the first second, not the first twenty
  minutes, among them).

### Docs

- `three.md`: parity items 15 to 20 and six new gotchas. `lessons.md`: the interactive round.

## [1.0.0] — 2026-12-10

First public release. Sixth member of the scribe pack. Narrated films as full-screen web pages on
two engines: a canvas map engine with a 1080p MP4 render, and a three.js particle engine for 3D
science films with explore mode, adaptive quality, a personal end card and a stub playback test.
Brought in from a private build; brand content was stripped on the way in (neutral palette,
system fonts, an optional corner mark in place of a fixed one). Public installs receive it with
the scribe pack's next version bump.
