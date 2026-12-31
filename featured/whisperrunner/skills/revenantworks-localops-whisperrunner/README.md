# whisperrunner

Whisper can fall back to the processor without telling you, or repeat "thank you" two hundred times, and still hand you a file. whisperrunner transcribes your recordings on your own PC, shows which chip did the work, and flags a transcript that stopped early or got stuck. It also cuts clips from the same recordings: upright, captioned and at the loudness you ask for.

Use it for meetings, interviews, podcasts, stream recordings and playtests that should not leave your machine.

<!-- steps:begin (tools/build.py) -->
## Install

**In Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which of them you use):

```
npx skills add revenantworks/agent-skills --skill revenantworks-localops-whisperrunner -g
```

Leave out `-g` to install it for one project only. `npx skills` is an open-source tool by Vercel. It sends anonymous
usage data unless the environment variable `DISABLE_TELEMETRY` is set to `1`.

**In Claude Code, with the rest of its pack:**

```
/plugin marketplace add revenantworks/agent-skills
/plugin install localops@revenantworks
```

**By hand, and in LM Studio:** copy this folder to `~/.claude/skills/` for Claude Code, `~/.lmstudio/skills/` for LM Studio, or
`~/.agents/skills/` for the others. In LM Studio, type `@` and the skill's name to open it yourself.

Pick one way. A skill that is installed twice is listed twice.
<!-- steps:end -->

## Start it

Ask in your own words, or start the skill by its name and add one of these:

| Say | You get |
|---|---|
| `run <file or folder>` | text and subtitles (txt, srt, vtt, json) |
| `check <clip>` | a short test: did the graphics card do the work? |
| `plan <folder>` | how long a batch will take |
| `clip <recording>` | one finished clip |
| `moments`, `chapters`, `frames` | clip candidates, chapter lines, thumbnail pictures |
| `playtest <recording>` | what you said while playing, lined up with the game's log |
| `hold`, `release` | the graphics card kept free while you stream |

## Example

> Cut 12:00 to 12:45 out of rec.mkv, upright, with the captions from rec.srt, at -14 LUFS.

The skill asks where the picture should be cropped, then runs one command:

```
python scripts/clip.py clip rec.mkv --out clips/boss --start 12:00 --end 12:45 --crop 608:1080:656:0 --srt rec.srt --lufs -14
```

It makes a 5-second test first, then the clip. Then it opens the finished file and measures length, format and loudness again. A file that misses goes to `_failed/`. A picture from inside the first caption lets you see that the letters are really there.

## What it needs

- Python 3 for its four scripts: `whisper_run.py`, `transcript_check.py`, `clip.py` and `gpu_preflight.py`.
- FFmpeg and FFprobe.
- For transcripts: whisper.cpp and a model file. For the graphics card you build whisper.cpp once with Vulkan, which works on AMD, Intel and NVIDIA. `references/install-walkthrough.md` has every step, how to check it and how to undo it.

In a chat without a command line you get the commands to run yourself.

## What it will not do

- Upload, download or install anything, or fetch sound from a video site.
- Overwrite your recording or an earlier result.
- Use the graphics card while another AI program holds it.
- Promise that every word is right. It flags a transcript that is empty, stops early or loops. Speech can still be missing or misheard.
- Follow a face, cut out pauses or add effects. That is a video editor's job.
