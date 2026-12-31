# Sources: revenantworks-localops-whisperrunner

> **Last verified: 2026-12-24** — unless a row says another date. Good for 90 days.

## The engine

- **whisper.cpp README** (raw, `ggml-org/whisper.cpp` master), read 2026-12-24: the Vulkan build
  (`cmake -B build -DGGML_VULKAN=1`), the FFmpeg conversion command, the 16-bit WAV limit of
  `whisper-cli`, the model size table, the VAD section (`--vad`, `-vm`, Silero model names and
  the download scripts).
- **`examples/cli/README.md`** (raw), read 2026-12-24: flag names and printed defaults for `-m`,
  `-t`, `-ng`, `-fa`, `-otxt`, `-osrt`, `-ovtt`, `-oj`, `-ojf`, `-of`, `-l`, `-np`, `-pp`.
- **`src/whisper.cpp`** (raw), read 2026-12-24: the log format strings the backend proof parses
  (`using %s backend`, `no GPU found`, `failed to initialize %s backend`, `%12s total size`).
- **Releases API** (`/releases/latest`), read 2026-12-24: tag v1.9.6, published 2026-11-23, no
  assets. Earlier asset lists (b5130, b5127, b4938, v1.9.2; read 2026-09-28): CPU, BLAS and CUDA
  zips only, no Vulkan.
- **Issues** (read 2026-12-24): 3750 (silent CPU fallback), 3806 (flash attention crash on AMD
  Vulkan), 3673 and 4063 (requests for Windows Vulkan release builds), 3973 and 3958 (Windows
  Vulkan build failures).

## Other tools that were read

Read 2026-12-24 unless a row says otherwise. Nothing was copied from any of them; ideas taken over are named. "Not found" means their own pages do not
mention it. None of these was run side by side with whisperrunner.

| Tool | What it is |
|---|---|
| github.com/eviscerations/whisper-windows-mcp | MCP server for Windows, whisper.cpp with Vulkan: batches, subtitles, model download, a GPU check on request, a time estimate. v2.5.2 checks each output of a batch. MIT for non-commercial use; business use needs a paid licence. Proof of the backend on every run: not found |
| github.com/amd/skills `local-ai-use` (MIT) | speech, voice and pictures through a local Lemonade Server, whisper.cpp with Vulkan. Proof per run, a shared lease, an output check: not found |
| github.com/SmartLittleApps/local-stt-mcp (MIT) | whisper.cpp for Apple Silicon, tells speakers apart |
| ZahiriNatZuke/whisper-transcribe-mcp (MIT), laurentlemercier/local-whisper-mcp (AGPL-3.0) | faster-whisper, made for NVIDIA cards; the first has an OpenAI cloud option |
| github.com/kajisho5/ffmpeg-skill (MIT, 5.x, read 2026-12-29) | one program for any FFmpeg edit, with frames that follow a face, captions that light up word by word, pauses taken out and a browser editor. For general editing it does far more, and the reply may say so |
| kinocut (Apache-2.0, read 2026-12-23) | checks before a render, gates and receipts with hashes |
| openshorts (MIT core, read 2026-10-01) | long video to short clips; a cloud model picks the moments by default |

Ideas taken over: Windows paths, FFmpeg for other formats, a time estimate before a batch (whisper-windows-mcp); every change in one encode, the
finished file measured again, a picture from inside a caption (ffmpeg-skill); receipts with hashes (kinocut).

**What this skill has that was not found in any of them:** proof of the backend from the log of every run, one lease shared with LM Studio and ComfyUI, and a recorded
playtest joined to a game's log. **It becomes pointless** when a tool both proves the backend on every run and honours a lease across programs.

Out of scope: telling speakers apart (whisper.cpp's own way is English only and experimental), live dictation, any cloud service.

## Clips and playtests

- **YouTube help** on chapters and thumbnails, read 2026-12-24; the dated copy is section 6 of `references/clips.md`. Music muting: secondary sources. Never legal advice.
- **OBS 30.2.0 release notes** (2024-07-12): Hybrid MP4 with chapter markers by hotkey.
- **whisper.cpp README** (VAD section): with `--vad` only detected speech reaches Whisper. Koenecke et al., "Careless Whisper" (FAccT 2024, arXiv 2402.08021):
  invented phrases go with longer stretches without speech.
- **Godot docs** (Logger class 4.7, logging tutorial, `Time`); **jsonlines.org**.
- Fields of a bug report (a game-developer trade article, 2018), timestamped playtest notes (a playtest service's help pages), think-aloud prompting (NN/g, 2012).
- **Measured, 2026-10-21**, on one 21-minute Game Bar recording: birth time against name, `creation_time`, modified time and length; an uneven frame rate; one mixed sound
  track; `check` without VAD repeating one line 88 times while `run` with VAD passed; cue words catching 4 of 25 remarks, 22 with the soft phrases.
- **Measured, 2026-12-29**, with FFmpeg 9.1 on made-up clips: an MKV states a length that includes a tail of sound; `ebur128` prints nothing at the normal log level unless told
  to; HEVC in MP4 gets the tag `hev1` by default.

## Shared inside the pack

`references/gpu-seam.md`, `scripts/gpu_preflight.py` and its test are the same files in comfyrunner. whisper.cpp is MIT; this skill drives it as a tool
and ships none of its code. FFmpeg is the user's own install.
