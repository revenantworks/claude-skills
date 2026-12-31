# commscribe

commscribe writes and cleans up the text you send or publish: emails, chat messages, release notes, store pages, READMEs, and the words on buttons and errors. It fits the text to the channel and the reader, removes the phrases that sound machine-made, and checks every sentence so that no fact moves. It never sends anything, and it saves a voice or a setting only after you say yes.

<!-- steps:begin (tools/build.py) -->
## Install

**In Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which of them you use):

```
npx skills add revenantworks/agent-skills --skill revenantworks-scribe-commscribe -g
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
| `commscribe draft` | A message or document from your facts |
| `commscribe reshape` | The same facts for another channel, tone or length |
| `commscribe humanize` | Your text without the AI-sounding parts, your own habits kept |
| `commscribe audit` | A score and a list of problems, with nothing rewritten |
| `commscribe retell` | A second try at an explanation that did not land |
| `commscribe cadence` | The dated set of posts around a release |
| `commscribe voice learn` | A voice file made from 3 to 5 samples of your writing |
| `commscribe voice diff` | What to learn from the edits you made to a draft |
| `commscribe docs` | A guide, memo or README |

## Example

> **You:** Make this less robotic: "Great question! I'm excited to share that the onboarding revamp is now live. Moreover, sign-up completion rose from 61% to 74% this week."
>
> **commscribe:** The onboarding revamp is live. Sign-up completion rose from 61% to 74% this week.
>
> Removed: the opener, the announcement phrase, "Moreover".

## Dashes and emoji

Both are off by default. Ask for emoji on one message and you get them there. To change it for good, say so once, and commscribe offers to save the choice in `voices/defaults.md`. Your voices sit in the same folder, one file each. The skill ships none.

## What it needs

Nothing to install. With file access it can read and save your voice files. Without it, everything comes back in chat.

## What it will not do

- Send or post anything.
- Add a fact, a name or a number you did not give. It asks instead.
- Write fake reviews, false deadlines or "best in the world" lines.
- Pose as a real person to deceive someone.
- Check style as fully in other languages. The full set of rules is for English, and it says what it did not check.
- Rewrite a skill's own files (skillwright), define a brand's voice (brandscribe) or research with sources (researchscribe).
