# whisperrunner

Whisper can fall back to the processor without telling you, or repeat "thank you" two hundred times, and still hand you a file. whisperrunner transcribes your recordings on your own PC, shows which chip did the work, and flags a transcript that stopped early or got stuck. It also cuts clips from the same recordings: upright, captioned and at the loudness you ask for.

Use it for meetings, interviews, podcasts, stream recordings and playtests that should not leave your machine.

This plugin holds one skill, `revenantworks-localops-whisperrunner`, for Claude Code. The same skill also works in Codex, Antigravity and Grok Build:

```
npx skills add revenantworks/claude-skills --skill revenantworks-localops-whisperrunner -g
```

**As a plugin in Claude Code:**

```
/plugin marketplace add revenantworks/claude-skills
/plugin install whisperrunner@revenantworks
```

Pick one way. Plugin updates are off until you turn them on: `/plugin`, **Marketplaces**, `revenantworks`, auto-update.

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
- Promise that every word is right. It checks that the transcript is complete, not that Whisper heard well.
- Follow a face, cut out pauses or add effects. That is a video editor's job.

## What it runs, reads and sends

- **Reads** the audio and video files you name, and its own small state files.
- **Runs** the `whisper-cli` and FFmpeg you installed, and read-only checks of the graphics card. Its
  own scripts use Python's built-in library only.
- **Writes** transcripts and clips, beside the recording or in the folder you name, and never over an
  existing file unless you say so. whisper-cli's own log lands next to them; it holds the spoken
  words too. In the `localops` folder under `%LOCALAPPDATA%` it keeps its settings, the last test, the
  last run (the recording's file name, and where the transcripts and the log are) and the lease that
  stops two programs from using the graphics card at once.
- **Connects** only to this machine: it asks LM Studio and ComfyUI, when they run, whether they hold
  the graphics card. One exception: `refresh`, only when you run it, reads the whisper.cpp pages on
  the web again.
- **Sends** nothing and downloads nothing. The transcript stays on disk until you ask your AI tool to read
  it; from then on it is part of the chat like any other text.

## Support and security

Questions and bugs: [Discussions](https://github.com/revenantworks/claude-skills/discussions) and
[issues](https://github.com/revenantworks/claude-skills/issues/new/choose). Security problems: the
[private form](https://github.com/revenantworks/claude-skills/security/advisories/new), never a
public issue. Versions 1.x and 2.x get security fixes until 2027-11-23; see [`SUPPORT.md`](SUPPORT.md) and
[`SECURITY.md`](SECURITY.md).

> **No warranty.** This software is provided "AS IS", without warranty of any kind, under the Apache
> License 2.0 (sections 7 and 8). You use it at your own risk. Nothing here promises support, updates or
> fitness for any purpose.

> [!IMPORTANT]
> **Install this plugin or the localops pack, not both.** The skill is in both. Twice installed, it is listed twice, and an update
> to one copy leaves two versions under one name.

Everything under `skills/` is generated by `tools/build.py` from the pack source; edit the pack
source, never this copy. Apache-2.0; the skill folder carries `LICENSE` and `NOTICE`.
