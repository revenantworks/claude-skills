# pixelsmith

A sprite that looks great in the editor can turn into a grey smudge when the player zooms out. pixelsmith measures how far each sprite stands out from the ground at every zoom level, and tells you which fix to try first. Use it before you draw or order fifty more sprites in the same style.

<!-- steps:begin (tools/build.py) -->
## Install

**In Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which of them you use):

```
npx skills add revenantworks/agent-skills --skill revenantworks-gamedev-pixelsmith -g
```

Leave out `-g` to install it for one project only. `npx skills` is an open-source tool by Vercel. It sends anonymous
usage data unless the environment variable `DISABLE_TELEMETRY` is set to `1`.

**In Claude Code, with the rest of its pack:**

```
/plugin marketplace add revenantworks/agent-skills
/plugin install gamedev@revenantworks
```

**By hand, and in LM Studio:** copy this folder to `~/.claude/skills/` for Claude Code, `~/.lmstudio/skills/` for LM Studio, or
`~/.agents/skills/` for the others. In LM Studio, type `@` and the skill's name to open it yourself.

Pick one way. A skill that is installed twice is listed twice.
<!-- steps:end -->

## How to start it

Ask in your own words, or name the skill.

| You want | Say |
|---|---|
| Brightness and size rules for your game's art | "Write art rules so my units read at every zoom level" |
| A check of one scene, or of your style guide | "Run the look test on this scene", "pixelsmith audit" |
| A brief for an artist or an image generator | "Brief the pixel artist for the map icons" |
| Rules for pixel sprites in a 3D or 2.5D view | "My billboard sprites blur when I zoom" |

## A short example

You ask: "My hut is `Color(0.45, 0.30, 0.15)`. The hills are `Color(0.55, 0.50, 0.40)` and the forest is `Color(0.25, 0.45, 0.25)`. Can players see it when they zoom out?"

| Asset | Brightness | Hills (50) | Forest (37) | Result |
|---|---|---|---|---|
| hut | 33 | gap 17 | gap 4 | FAIL |

A gap of 25 or more passes. The first fix is not an outline: make the hut lighter. Light sand, `Color(0.92, 0.80, 0.52)`, has a brightness of 80. The gaps become 30 and 44, and the hut passes on both.

## What it needs

- Nothing for the rules, the briefs and the test. If your AI tool can open images, it scores your screenshots. If not, you answer a list of yes-or-no questions, and it scores your answers.
- Python 3.9 or later for the one script, `scripts/pixel_post.py`. It uses no other packages. It snaps a generated image to your palette, removes the background and checks the result.

The script does not find the pixel grid of an AI-made image. Run a tool that does (for example proper-pixel-art) first, then this script with `--factor 1`.

## What it will not do

- Draw, generate or model anything. It writes the brief.
- Judge whether art is beautiful. It checks whether it can be read.
- Run an image model, write engine code, or change your brand's colours.
- Claim a result for a zoom level it has not seen. That one is marked "not run".

The pass lines for 3D views are drafts. No finished game has confirmed them yet, and the skill says so each time.

Sources and licences: [SOURCES.md](SOURCES.md). Changes: [CHANGELOG.md](CHANGELOG.md).
