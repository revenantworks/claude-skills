# revenantworks-scribe-filmscribe

Narrated films as full-screen web pages. One episode is one folder: a script, a voice, a score
composed in code, and an engine that draws every frame from a time `t`, so the page and the
rendered MP4 come from the same code. Two engines share the voice, score and page pattern:

- **Map films** on a canvas engine: battle maps, explorers' routes and zone-of-control maps that
  show who held which land, with a 1080p MP4 render.
- **3D films** on a three.js particle engine: space, physics and science explainers with bloom, a
  pause-and-explore camera, tappable hotspots with info cards, a series shelf on the cover, a
  personal end card, chapters, captions and a full script drawer.

Neutral by default: a neutral paper and night palette and system fonts. Swap in your own colours,
fonts and corner mark at the "Ask first" step. Part of the **scribe** pack (standard profile).

## Declared scripts

Python 3 and Node. Each runs in the episode folder; none reaches the network except the npm and
pip installs, Chromium for Playwright and the voice model download that Pipeline names.
Claude asks before it installs or downloads any of them.

| Script | What it does |
|---|---|
| `scripts/prep.js` | Builds `geo.json` (land, lakes, rivers, state lines, coast boxes) for a map film |
| `scripts/tts.py` | Kokoro narration, sentence by sentence, with a hand-set names table |
| `scripts/mkvo.py` | Scene timing from the real voice clips |
| `scripts/music.py` | The original score, ducked under the voice |
| `scripts/build.js` · `scripts/buildfilm.js` | The export page and the full-screen film page |
| `scripts/render.py` | Stills checks and the frame render to MP4 |
| `scripts/make_engine.py` | Derives the film page's `engine.js` from the export page, so the two never drift |
| `scripts/test_filmscribe.py` | Standard-library checks of the engine edits, theme keys, package list and spoken years |
| `scripts/package.json` | The npm packages the map route builds with (`npm i`) |
| `scripts/gen_files.py` | SRT, narration text and a PowerShell mux script for an owner-recorded voice |
| `scripts/stubtest3d.js` | Plays a built 3D film through a stubbed browser and counts errors |
| `assets/three/tts_scenes.py` | 3D route narration and `audio/timing.json` |
| `assets/three/build3d.py` | Joins scenes and timing into `film3d.html` (optional corner mark as its argument) |

Without a script's tools, plan, script and check run by hand and that step is reported as
NOT-RUN, never as a pass.

## Package

```
revenantworks-scribe-filmscribe/
├── SKILL.md
├── README.md · CHANGELOG.md · SOURCES.md · LICENSE · NOTICE · volatile.json
├── references/  engine.md · three.md · voice.md · lessons.md · craft.md · pack.md
├── scripts/     prep.js · tts.py · mkvo.py · music.py · build.js · buildfilm.js · render.py · make_engine.py · gen_files.py · stubtest3d.js · test_filmscribe.py · package.json
├── assets/      engine.js · film.html · src.html · scenes.js (a worked map episode)
│   └── three/   film.js · page.html · build3d.py · tts_scenes.py · scenes.example.json
└── evals/       trigger-evals.md · RESULTS.md · <case>/prompt.md + graders/
```

## Install

Claude Code: add the marketplace and install the scribe pack (`/plugin marketplace add
revenantworks/claude-skills`, then `/plugin install scribe@revenantworks`). claude.ai: upload the
folder as a skill (Customize, then Skills).

## Commands

| Say | Entry |
|---|---|
| `filmscribe plan` | the ask-first questions, research and script |
| `filmscribe voice` | narration with the names table |
| `filmscribe score` | the code-composed score and loudness |
| `filmscribe check` | stills checks before any full render |
| `filmscribe render` | the 1080p MP4 (map films) |
| `filmscribe page` | the full-screen film page |
| `filmscribe 3d` | the three.js route (`references/three.md`) |
| `filmscribe refresh` | re-read the dated sources and the parity checklist |

Not for editing a video file someone supplied. Page fit at phone widths is uismith's; script
wording is commscribe's; real-world fact research is researchscribe's.
