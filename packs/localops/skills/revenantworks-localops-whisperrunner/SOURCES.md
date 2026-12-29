# Sources — revenantworks-localops-whisperrunner

> **Last verified: 2026-12-24** — the primary sources and the parity register below
> (calendar surface, 90 days, declared in `volatile.json`). A row with an older date was not
> read again.

## Primary — the engine this skill drives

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

## Claude platform

- **Plugin evals** — code.claude.com/docs/en/plugin-evals, read 2026-12-24: the case layout
  (`evals/<case>/prompt.md` + `graders/*.md`), `prompt.md` fields (`max_turns`, `allowed_tools`,
  `description`, `expected_outcome`), grader types and keys (`tool_used` with `input_match`,
  `min: 0`, `max: 0`, `arm: both`; `regex` with `match: not_contains`, `flags`; `llm` with the body
  as criteria). Not run here: each run bills the plan.

## Sibling contracts

- `references/gpu-seam.md` and `scripts/gpu_preflight.py` — pack-shared, copied byte-identical
  from comfyrunner at the 0.1.0 build. whisperrunner's holder name, release verb and CPU rule
  live in `references/checks.md`, section 6, because the shared copy is not edited per member.
- comfyrunner (audio generation), soundsmith (game audio direction), researchscribe (transcripts as sources), trustwarden
  (vetting a third-party binary) — named in the body, never required.

## Parity register *(dated 2026-12-24; re-check every 90 days)*

**Incumbents** (checked 2026-12-24 unless marked):

| Incumbent | What it is |
|---|---|
| github.com/eviscerations/whisper-windows-mcp | Node MCP server, Windows-native, whisper.cpp Vulkan; batch, subtitles, model download, a GPU check on request, time estimate. v2.5.2: `start_batch` validates each output, one whisper process at a time, no backend proof per run described. MIT for non-commercial use; business use needs a paid licence. The strongest. |
| github.com/SmartLittleApps/local-stt-mcp | whisper.cpp MCP for Apple Silicon, MIT; diarization; last push 2025-06-03. |
| faster-whisper MCPs (ZahiriNatZuke/whisper-transcribe-mcp, laurentlemercier/local-whisper-mcp) | MIT (with an OpenAI cloud backend) and AGPL-3.0; CUDA-oriented, CPU-only on AMD under Windows in practice. |
| ~11 generic "run whisper on a file" skills (GitHub code search) | None handles AMD or Windows GPU choice (2026-09-28). |
| claude-plugins-official; anthropics/skills (2026-09-28) | No speech-to-text skill or plugin of their own by name; the marketplace now lists AMD's `local-ai-use` (next row). |
| github.com/amd/skills `local-ai-use` (official Claude marketplace, MIT) | Routes STT, TTS and image generation to a local Lemonade Server; whisper.cpp with an installable Vulkan backend; no backend proof per run, no GPU lease, no output check. The reach leader for local transcription on AMD. |

**Parity table:**

| Capability | Line | Reason | Eval case |
|---|---|---|---|
| Transcribe to txt, srt, vtt, json with timestamps | met | `whisper-cli` output flags | `scripts/test_whisper_run.py` (outputs written) |
| GPU on AMD under Windows | met | same engine as the Windows MCP (Vulkan) | T2 |
| Batch a folder | met | `run` takes a folder | T4, T7 |
| Model choice; download as a named owner step | met | engine.md model table; walkthrough step 8 | T1 |
| Proof the GPU actually ran | **beaten** | asserted from the log on every run, not on request | **T2**, native `backend-failed-gpu` |
| Sharing the GPU with LM Studio and ComfyUI | **beaten** | the pack lease; no incumbent knows other GPU tenants exist | **T3**, native `lease-busy-refusal` |
| Unattended batches | **beaten** | output check before a file counts as final; `_failed/` staging; known-hash rule | **T4**, **T7** |
| Speaker diarization | out of scope | whisper.cpp tinydiarize is English-only and experimental | — |
| Live dictation, streaming | out of scope | file-to-text only | — |
| Cloud API fallback | out of scope | local-only pack rule | N4 |

**Named margins:** M1 backend proof (T2) · M2 GPU lease (T3) · M3 repeat-loop check and `_failed/` staging (T4, T5).

**Iterate proposals:** VAD by default once the user has the Silero model; pin the known-good
build hash in `audit` (done: the config's `sha256`); a CTranslate2-ROCm probe as an optional
second engine once a Windows success report exists for consumer RDNA2 cards; a measured VRAM
figure per model from the `total size` line, written into the audit record.

**Retire condition:** an incumbent (most likely whisper-windows-mcp, or an official Windows
Vulkan release plus a first-party skill) that both proves the backend on every run **and**
honours a cross-tool GPU lease. Either alone does not erase the margin.

**Verdict: PARITY + MARGIN.** Name collision: CLEAR (exact-match `whisperrunner` on GitHub,
npm, PyPI and the web, 2026-09-28).

## Licence notes

Nothing is copied from the incumbents. The adopted patterns (Windows-native paths, FFmpeg for
non-WAV input, turbo on GPU and q5_0 on CPU, a time estimate before a batch, "nothing leaves the
machine") are ideas, re-implemented. whisper.cpp is MIT; this skill drives it as a tool and
ships none of its code.

## From obsrunner (its clip half, folded in 2026-12-29)

### Platforms and policy (read 2026-12-24 where readable; dated copy is `references/platform-notes.md`)

- A major video platform's help on chapters and thumbnails; its API revision history
  (no private-only rule) and developer policies (consent for automated actions, no
  download or caching of platform video).
- A streaming platform's API reference (clips, markers, schedule, chat). Its developer agreement
  did not render for the fetcher: **unverified**.
- Enhanced Broadcasting and enhanced-RTMP guides (RX 6000 support, HEVC ingest, 2 s keyframes,
  CBR); disclosure and music-muting guidance (secondary sources; never legal advice).

### Playtest mode (read 2026-10-21; `references/playtest.md`)

- **OBS 30.2.0 release notes** (2024-07-12): Hybrid MP4 with chapter markers via a hotkey.
- **whisper.cpp README** (VAD section), raw: with `--vad` only detected speech reaches Whisper.
  Koenecke et al., "Careless Whisper" (FAccT 2024, arXiv 2402.08021): hallucinated phrases linked
  to longer non-vocal stretches.
- **Godot docs** (Logger class 4.7, logging tutorial, `Time`): custom loggers since 4.5, threads,
  monotonic ticks; the Godot side is godotsmith's.
- **jsonlines.org** (the format rules); **MDN Same-origin policy** (`file://` origins, `<script
  src>` embedding allowed where `fetch` is not).
- Bug-report fields (a game-developer trade article, 2018), timestamped playtest notes (a
  playtest service's help pages), think-aloud prompting (NN/g, 2012).
- **Measured locally, 2026-10-21**, on one 21-minute Game Bar recording: birth time vs name vs
  `creation_time` vs modified time and duration; variable frame rate; one mixed audio track; a
  save anchor inside a 2 s frame window; `check` without VAD looping one line 88 times against
  `run` with VAD passing; cue-word recall 4/25 strict and 22/25 with the soft tier.

### Clip parity (kinocut read 2026-12-23, openshorts 2026-10-01, ffmpeg-skill 2026-12-29)

- **ffmpeg-skill** (github.com/kajisho5/ffmpeg-skill, MIT, 5.x): one program for any FFmpeg edit, with
  face-following vertical frames, word-lit captions, pauses taken out and a browser editor. Three ideas
  adopted, no code: every change in one encode, the finished file measured again for loudness, and a
  picture from inside a caption, because a successful encode does not show that the letters are there.
- **kinocut** (Apache-2.0): preflight, gates and hash receipts on renders. Met.
- **openshorts** (MIT core): long video to shorts, moments picked by a cloud model by default.

| Line | ffmpeg-skill | kinocut | openshorts | whisperrunner | Case |
|---|---|---|---|---|---|
| Trim, crop, captions, loudness in one encode | met | partial | n/a | met | T17 |
| Finished file measured again | met | met | beaten | met | T17, T18 |
| Follows a face, takes pauses out | met | n/a | met | out of scope (fixed box; an editor) | T24 |
| GPU shared with other local AI jobs | beaten | beaten | beaten | **beaten** | T16, `clip-lease-live` |
| Hash receipt per render | not found | met | beaten | met | T17 |
| Recorded playtest joined to a game's log | none | none | none | **beaten** | T26, `clip-playtest-anchor` |

For general editing ffmpeg-skill is the deeper tool, and the reply may say so.
