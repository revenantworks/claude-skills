# soundsmith

Your music loop clicks, one sound is twice as loud as the rest, and you are not sure the model you used allows a game you sell. soundsmith plans the sounds your game needs, checks the licence, and measures each file with a script. You get a pass or a fail for every file, the fix for each fail, and the import settings for Godot.

<!-- install:begin, written by tools/build.py -->
## Install

**In Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which of them you use):

```
npx skills add revenantworks/claude-skills --skill revenantworks-gamedev-soundsmith -g
```

Leave out `-g` to install it for one project only. `npx skills` is an open-source tool by Vercel. It sends anonymous
usage data unless the environment variable `DISABLE_TELEMETRY` is set to `1`.

**In Claude Code, with the rest of its pack:**

```
/plugin marketplace add revenantworks/claude-skills
/plugin install gamedev@revenantworks
```

**By hand:** copy this folder to `~/.claude/skills/` for Claude Code, or to `~/.agents/skills/` for the other three.

Pick one way. A skill that is installed twice is listed twice.
<!-- install:end -->

## How to start it

Ask in your own words, or name the skill.

| You want | Say |
|---|---|
| A plan for the sound of a game | "Make the list of sounds for my combat system" |
| A brief for a sound, a loop, a voice line or a website theme | "Write the prompt for the music model" |
| A check of finished files | "Check these WAVs before I import them" or "My loop clicks" |
| A listening test | "Set up a listen test for the market scene" |

You can also run the script yourself, from the skill's folder:

```
python scripts/audio_post.py measure steps/*.wav --category sfx
python scripts/audio_post.py mix capture.wav --platform portable
```

## A short example

You ask: "My rain ambience clicks every time it wraps around. Check it."

The script reports, for example:

```
FAIL    loop-seam   step -6.7 dBFS vs local -30.1 dBFS  - a jump larger than twice any nearby step is an audible click
```

soundsmith tells you where to cut the file, shows the command that writes a new file beside the old one, and waits for your yes. It then gives you the Godot line for the new file: `edit/trim=false edit/loop_mode=2 edit/loop_begin=0 edit/loop_end=-1`.

## What it needs

- Python 3.9 or later for the script. It uses no other packages.
- ffmpeg, only to read Ogg, MP3 and FLAC. Without it those files are marked NOT-RUN.
- Without a shell, the skill gives you the command to run and scores the numbers you read back.

## What it will not do

- Make, stretch or pitch-shift a sound. It writes the brief; a model, a tool or a person makes the sound.
- Say that something sounds good. It measures, and you listen.
- Change your files. Every fix is a new file, and only after your yes.
- Suggest a model whose weights are non-commercial for a game you sell. This is a reading of the licence text, not legal advice.

The import settings are for Godot 4. Planning, briefs, loudness and measuring work for any engine.

Sources and licences: [SOURCES.md](SOURCES.md). Changes: [CHANGELOG.md](CHANGELOG.md).
