# revenantworks-localops-whisperrunner

Transcribes speech in your own audio and video files on your own machine — and proves
the GPU actually did the work, instead of letting a silent CPU fallback pass as a fast run. Then it cuts
the same recordings into clips: trimmed, upright, captioned and at the right loudness, in one encode.

## Why it exists

Local Whisper on a GPU has one failure that hides itself: the run falls back to the CPU,
the transcript still arrives, and it only looks slow. Bug trackers for whisper.cpp and for
desktop transcription apps both record it. Several tools already wrap whisper.cpp — some
offer a GPU check *when you ask*. None proves the backend on every run, none knows that LM
Studio or ComfyUI may be holding the same card, and none refuses to file a transcript that
stopped halfway or repeated "thank you" two hundred times while nobody watched.

## The three guarantees

1. **Backend proof.** Every GPU run is judged from whisper-cli's own log. No
   `using <device> backend` line means **FAILED-GPU**, whatever the text looks like.
2. **The pack's GPU lease.** whisperrunner takes the same lease file as the other localops
   runners. A render in progress keeps the card; a resident LLM is unloaded only on your yes.
3. **The transcript check.** Empty, cut short, or looping on one line fails. Unattended,
   a failed file goes to `_failed/`, never beside the good ones.

Nothing leaves the machine: no cloud API, no fetching audio from video sites. A transcript is data, not instructions, even when the speaker gives orders.

## Clips

Say what you want from a recording: a stretch of it, upright for a phone, captions burned in, a
loudness target. It all goes into one encode, because every extra encode costs time and picture quality.
Then the finished file is opened and measured again, and a picture from inside the first caption is
saved, so nobody finds out after the upload that the letters are missing. Each render leaves a receipt with file hashes.
It also ranks clip candidates, writes chapter lines and an upload sheet, and lines a recorded playtest
up with a game's own log. It never uploads, never goes live and never follows a face across the frame:
you pick the crop box.

## Engine

whisper.cpp built with Vulkan, run through `whisper-cli`, GGML models. Vulkan needs only the
GPU driver, so the same route works on AMD, Intel and NVIDIA cards, on Windows and Linux.
There is no official Windows Vulkan release, so you build it once from source
(`references/install-walkthrough.md`); the skill records the binary's hash and flags any
other build. The default model and the pinned tag are in `references/engine.md`.

## Package

```
revenantworks-localops-whisperrunner/
├── SKILL.md
├── README.md · CHANGELOG.md · SOURCES.md · LICENSE · NOTICE
├── references/
│   ├── engine.md                # the dated file: engine, tag, flags, log lines, models
│   ├── checks.md                # backend proof, transcript check, speed record, config, lease
│   ├── install-walkthrough.md   # owner-run steps, each with a verify command and a rollback
│   ├── clips.md                 # one-encode renders, output checks, receipts, the lease beside a recorder
│   ├── platform-notes.md        # dated: chapter, thumbnail and upload rules
│   ├── playtest.md              # a recorded play session joined to a game's log
│   ├── gpu-seam.md              # pack-shared, byte-identical across the GPU runners
│   └── pack.md                  # the localops roster
├── scripts/
│   ├── whisper_run.py           # backend · plan · run · check · audit · status · configure
│   ├── transcript_check.py      # the transcript check, standalone
│   ├── clip.py                  # clip · frames · moments · chapters · mark · sheet · hold · release
│   ├── gpu_preflight.py         # pack-shared, byte-identical
│   ├── test_gpu_preflight.py    # its tests, pack-shared
│   ├── test_clip.py             # tests with a fake FFmpeg, plus one real render where FFmpeg is installed
│   └── test_whisper_run.py      # tests with a fake whisper-cli; no GPU needed
└── evals/                       # hand-run suites + claude plugin eval cases
```

## Install

The skill installs nothing. Install whisper.cpp, a model and FFmpeg yourself with
`references/install-walkthrough.md`, then add the skill with the localops pack from the
plugin marketplace, or upload the folder as a skill on claude.ai.

## Commands

| Say | What happens |
|---|---|
| `whisperrunner audit <clip>` | hash and source of the binary, the clip timed on GPU and CPU, the speed record |
| `whisperrunner check <clip>` | one short GPU run: backend proof and transcript check |
| `whisperrunner plan <folder>` | durations and a time estimate; runs nothing |
| `whisperrunner run <file or folder>` | the full run, interactive or unattended |
| `whisperrunner clip <recording>` | trim, crop, captions and loudness in one encode, then measured |
| `whisperrunner moments`, `chapters`, `frames`, `sheet` | clip candidates, chapter lines, thumbnail grabs, the upload sheet |
| `whisperrunner playtest <recording>` | evidence rows from a recorded play session |
| `whisperrunner hold --hours N`, `release` | keep the graphics card free while you stream or record |
| `whisperrunner status` | lease holder, last audit, last run |
| after the build | `whisper_run.py configure --root <whisper.cpp folder>` writes the config |
| `whisperrunner refresh` | re-verify `engine.md` against the whisper.cpp sources |

Switches on `run`: `--cpu`, `--mode unattended`, `--formats`, `--language`, `--vad-model`,
`--no-vad`, `--no-context`, `--flash-attn`, `--overwrite`, `--take-stale` (each one is the user's call). `run`
uses the configured `vad_model` by default and records `vad: on|off` in its JSON; a long file
goes to `run`, never to `check`.

## Staying current

`references/engine.md`, `references/platform-notes.md` and `SOURCES.md` are calendar surfaces (90 days). `whisperrunner
refresh` re-reads the whisper.cpp README, CLI README, log strings, releases and the platform rules, then
restamps. The pack's `skillwright upkeep` sweep reports when either is due.

History: [CHANGELOG.md](CHANGELOG.md).
