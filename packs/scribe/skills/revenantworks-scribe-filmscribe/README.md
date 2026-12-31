# revenantworks-scribe-filmscribe

You have a story that needs a map or a universe to tell it, and no film crew. filmscribe turns a script into a narrated film that plays in the
browser, and the viewer can pause it and look around. The voice, the music and every picture are made on your own computer, by code you can change.

<!-- steps:begin (tools/build.py) -->
## Install

**In Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which of them you use):

```
npx skills add revenantworks/agent-skills --skill revenantworks-scribe-filmscribe -g
```

Leave out `-g` to install it for one project only. `npx skills` is an open-source tool by Vercel. It sends anonymous
usage data unless the environment variable `DISABLE_TELEMETRY` is set to `1`.

**In Claude Code, with the rest of its pack:**

```
/plugin marketplace add revenantworks/agent-skills
/plugin install scribe@revenantworks
```

**By hand, and in LM Studio:** copy this folder to `~/.claude/skills/` for Claude Code, `~/.lmstudio/skills/` for LM Studio, or
`~/.agents/skills/` for the others. In LM Studio, type `@` and the skill's name to open it yourself.

Pick one way. A skill that is installed twice is listed twice.
<!-- steps:end -->

## Start it

Ask in your own words, or say its name:

| Say | You get |
|---|---|
| *"Make a narrated map film of the Battle of Hastings"* or `filmscribe plan` | four questions, then research and a script |
| `filmscribe voice` · `filmscribe score` | the narration, with names said right · the music |
| `filmscribe check` · `filmscribe render` | test pictures of the busiest moments · the 1080p video (map films) |
| `filmscribe page` | the full-screen film page |
| *"Make a 3D film about how stars are born"* or `filmscribe 3d` | a page the viewer can pause and look around in |

## A short example

> **You:** Make a narrated map film of the Battle of Hastings.
> **filmscribe:** Four questions first: which look, which narrator, which music, a full-screen page or a player inside a page?
> **You:** Your defaults. Dark for the video.

It checks the facts, writes a script of short scenes, draws the map, makes the voice and the music, and shows you still pictures before the long
render. You get a folder with the page, an MP4, subtitles and the narration text.

## What it needs

- Python 3.12 or 3.13, Node and ffmpeg, plus the packages and the voice model that the skill names. It asks before each download.
- Time. Eleven minutes of map film took about 35 to 40 minutes to render on two processor cores.
- For a 3D film: new picture code for every scene. The shipped film is an example, not a template you only fill in.

## What it will not do

- Cut or caption a video you already have, or make a short advert.
- Make an MP4 of a 3D film. That one is a page.
- Show real people's faces, or photographs of the land.
- Say that a step worked when its tool is missing. It reports NOT-RUN.

## The scripts

Each runs in the film's folder and explains itself with `--help`. Map films: `prep.js` (map data), `build.js`, `make_engine.py` and `buildfilm.js`
(pages), `tts.py` (voice), `mkvo.py` (timing), `music.py` (score), `render.py` (stills and video), `gen_files.py` (subtitles, narration text). 3D films,
in `assets/three/`: `tts_scenes.py`, `build3d.py`, and `scripts/stubtest3d.js`, which plays the page without a browser.

Tests and their results: `evals/RESULTS.md`. Licence: Apache-2.0.
