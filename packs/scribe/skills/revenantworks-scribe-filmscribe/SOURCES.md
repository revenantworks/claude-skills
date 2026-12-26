# Sources

Last verified: 2026-12-10

Where filmscribe's guidance comes from. The parity checklist in `references/three.md` is a
calendar surface (90 days): re-read the benchmark pages when it ages out.

## Guidance

| Area | Claim | Source | Checked |
|---|---|---|---|
| Voice | Kokoro `af_heart` grades highest of the English voices; models ship as GitHub release assets | kokoro-onnx project README and release `model-files-v1.0`; the Kokoro voice list | 2026-12-10 |
| Install pins | kokoro-onnx 0.6.1 (Python 3.10 to 3.13), soundfile 0.14.0, scipy 1.18.1 (Python 3.12 or newer), playwright 1.66.1 | the PyPI project pages | 2026-12-23 |
| Map data | Land, lakes, rivers and state lines from world-atlas, us-atlas and @geo-maps packages | the npm package pages | 2026-12-10 |
| 3D engine | three.js r128 Points, ShaderMaterial and the bloom post passes | threejs.org documentation and examples (r128) | 2026-12-10 |
| Motion | Honour reduced motion; keep camera shake and flashes to the biggest beats | web.dev and MDN guidance on `prefers-reduced-motion` | 2026-12-10 |
| Parity checklist | Benchmarks for science film pages (full-bleed, explore while paused, chapters, captions, deep links) | public web science films and AI-built film demos, read at page level; the list is in `references/three.md` | 2026-12-10 |
| Lessons | Every rule in "Rules that came from mistakes" | two private film builds (a map film and a 3D film), generalised here | 2026-12-10 |

## Parity register

| # | Incumbent | Link | Checked |
|---|---|---|---|
| F1 | HyperFrames: HTML, CSS and JS to MP4, with a three.js adapter, map and chart blocks, voiceover, music, captions and an embeddable player | github.com/heygen-com/hyperframes (Apache-2.0, about 113k stars) | 2026-12-23 |
| F2 | remotion-maps: five map techniques for Remotion (static satellite, Mapbox, MapLibre, MapTiler, CesiumJS) | github.com/remotion-dev/skills, its SKILL.md | 2026-12-23 |
| F3 | Claude Motion: short template animations up to five minutes with AI voiceover and music; Team and Enterprise plans | support.claude.com article 17454997 | 2026-12-23 |
| F4 | mapcast: a JSON scene file to a map video or still that highlights countries and states | skillsdirectory.com listing only; the repo was not read | 2026-12-23 |
| F5 | cinematic-skill: a researched, fact-checked script to a narrated MP4 with captions and credits; a draft before the long render | github.com/Moh4696/cinematic-skill (MIT) | 2026-12-23 |

"Not stated" means the page read does not say; it is not counted as a win.

| Line | F1 | F2 | F3 | F4 | F5 |
|---|---|---|---|---|---|
| Short product or social video | behind | out of scope | behind | out of scope | behind |
| Animated map | met | met | not stated | met | not stated |
| Land claims that change through a timeline | not stated | not stated | not stated | not stated | not stated |
| Film page the viewer pauses and explores, from the same code as the video | not stated (it has a player) | not stated | not stated | not stated | not stated |
| Local narration with a phoneme table for names | not stated (local voices, yes) | not stated | not stated | not stated | not stated |
| Score written in code, offline | not stated | not stated | part (music from code; offline not stated) | not stated | not stated |
| Script checked against a table of facts before the voice | not stated | not stated | not stated | not stated | met |
| Draft before the long render | met (stills) | out of scope | out of scope | out of scope | met |

**Named margins.**
1. Land claims that change through a timeline.
2. One pause-and-explore page and one video from the same code.
3. Phoneme tables for names.
4. An offline score in code.

**Retire when** one of these tools does margins 1 and 2 together with local narration. Until then,
send short product and social videos to F1.
