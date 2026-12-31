# revenantworks-gamedev-uismith

Your page looks fine on your screen. On a phone it scrolls sideways, the close button is too small to hit, and dark mode hides a label. uismith opens the page at the sizes and themes your users have, measures what breaks, and gives you a short list with the worst problem first.

<!-- steps:begin (tools/build.py) -->
## Install

**In Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which of them you use):

```
npx skills add revenantworks/agent-skills --skill revenantworks-gamedev-uismith -g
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

## How to start

Say what you have and what worries you:

- "Does `site/pricing.html` fit on a phone, in light and dark?"
- "Critique the built page in `dist/`. Can this ship?"
- "Design the pause menu for keyboard and gamepad, before I build it."
- "Audit the whole UI of my game: too many taps, and players miss the alerts."

You can also run the two scripts yourself, from the skill's folder:

```
python scripts/probe.py path/to/page.html
python scripts/ui_check.py path/to/dist
```

## A short example

You ask: "Does this pricing page fit on a phone?" An answer looks like this, with made-up numbers:

| Width | Page width | Past the edge | Cut text |
|---|---|---|---|
| 320, light | 612 | the plan table | none |
| 768, light | 768 | none | none |

> F1 · P1 · 320 and 375, light and dark · the plan table is 612 px wide, so the whole page scrolls sideways · put the table in a wrapper with `overflow-x: auto` · Apply

You approve the changes you want. Nothing in your source changes before that.

## What it needs

- An AI tool that can read a folder of skills.
- For the two scripts, Python 3.9 or later and a tool that can run commands.
- For the measured fit, Playwright for Python with its Chromium browser. You install both yourself: `pip install playwright`, then `playwright install chromium`.

Without these it still writes briefs and reviews source or screenshots. It then marks each unmeasured line as not run.

## What it will not do

- Choose colours, fonts or a logo, or write the words on the screen.
- Build or redesign the page. It names the exact change; you or your tool make it.
- Look inside a running game. For a game it works from your screenshots, one per resolution.
- See what opens after a click, unless you name that view.
- Promise a full accessibility check. It covers contrast, target size, labels, focus and reflow, not a test with a screen reader.
- Install anything, sign in anywhere, or send your page to a service.
