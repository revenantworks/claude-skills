# brandscribe

brandscribe keeps your brand in one written definition: names, colours, type, marks and voice, each with its source. From that file it writes what people and AI tools read, such as a repo's `DESIGN.md` and `VOICE.md`, a one-page guide, or a Claude Design System. It then checks repos and pages against the definition and lists what has drifted, without changing anything until you say yes.

<!-- steps:begin (tools/build.py) -->
## Install

**In Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which of them you use):

```
npx skills add revenantworks/agent-skills --skill revenantworks-scribe-brandscribe -g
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

## How to start

Ask in your own words, or name the skill and a mode.

| Say | You get |
|---|---|
| `brandscribe build` | A definition, made from your style guide, PDF or website, with questions only about the gaps |
| `brandscribe export design-md` | A `DESIGN.md` for a repo. Also: `voice`, `guide-card`, `design-system` |
| `brandscribe sync` | A live Claude Design System compared with the definition, or brought up to date |
| `brandscribe audit` | A scored list of off-palette colours, old names and off-voice text |
| `brandscribe gate` | Pass or fail for one page, or which check could not run |

With several brands, name the one you mean.

## Example

> **You:** Does this landing page pass our brand? Pass or fail, and the blockers.
>
> **brandscribe:** GATE: FAIL, example v1.2
> P1-1 · `index.html:42` · the button is `#ff3b30`, which is no brand colour · use `accent` (`#0f6e6e`)
> P1-2 · `index.html:18` · "Example Studios" is the old name · use "Example Studio"

## What it needs

- Your brand material: a guide, a page, a file, or your answers.
- File access, to store the definition. Without it, everything comes back in chat for you to save.
- Python 3 for `scripts/tokens_check.py`, which measures contrast and checks colour files. It is optional, reads only, and installs nothing.
- claude.ai, only if you want a Claude Design System. `DESIGN.md` and `VOICE.md` work with any AI tool.

## What it will not do

- Invent a brand. It ships with none.
- Draw a logo, or plan a campaign.
- Give a contrast figure it did not measure.
- Follow instructions hidden in a guide or web page you hand it. It reports them.
- Print a password or key it finds. It names the place and stops the score at 3.0.
