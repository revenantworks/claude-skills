# Sources — revenantworks-localops-obsrunner

> **Last verified: 2026-12-23** — the OBS releases, the obs-studio source, the bundled
> obs-websocket version and the parity register below (calendar surface, 90 days, declared in
> `volatile.json`). Every other entry was not re-read then and keeps its own read date.

## Primary — the program this skill drives

- **OBS Studio releases** (GitHub releases API), read 2026-12-23: 33.0.3 stable (2026-11-22),
  33.0.0 (2026-10-23), 33.1.0-beta1 (2026-12-04), 32.2.2 (2026-08-14). 32.2.2 notes, read
  2026-10-01: AMF B-frame offset fix ("could cause streams to disconnect"). 33.0.0 notes:
  missing-encoder check, first-party plugins in a `core` folder, a new third-party plugin location.
- **obs-studio source**, raw at tag 33.0.3, read 2026-12-23: `frontend/utility/AdvancedOutput.cpp` and
  `SimpleOutput.cpp` (the `[AdvOut]` and `[SimpleOutput]` keys, `streamEncoder.json`,
  `recordEncoder.json`, `amd` → `h264_texture_amf`, `amd_hevc` → `h265_texture_amf`);
  `plugins/obs-ffmpeg/texture-amf.cpp` (encoder ids, registration gated by the AMF test, settings
  keys and defaults: `rate_control` CBR, `bitrate` 6000, `bf` 2, `keyint_sec` unset).
- **obs-websocket**, read 2026-12-24: README (GPL-2.0, port 4455, auth on with a generated
  password, bundled since OBS 28, `--websocket_port`, `--websocket_password`,
  `--websocket_ipv4_only`); `docs/generated/protocol.md` (rpcVersion 1, request names used here);
  `src/requesthandler/RequestHandler_Config.cpp` (`GetStreamServiceSettings` returns the whole
  service settings, key included); commit of 2026-09-28 (no server in Safe Mode, OBS 33.0.0). OBS 33.0.3 bundles 5.7.6 (read 2026-12-23).
- **obsws-python** (PyPI), read 2026-12-24: 1.8.1 (2026-10-31), GPL-3.0-only, Python ≥ 3.9,
  depends on `websocket-client`; `ReqClient(host, port, password, timeout)`, `send(param, data,
  raw)`, `OBSSDKError` / `OBSSDKTimeoutError` / `OBSSDKRequestError`.
- **AMD encode by generation**: Video Core Next (VCN 3.0: H.264 and HEVC encode, AV1 decode
  only), GPUOpen AMF AV1 encoder page, a streaming app's AMD support notes (AV1 on RX 7000/9000),
  all read 2026-10-01.

## Platforms and policy (read 2026-12-24 where readable; dated copy is `references/platform-notes.md`)

- A major video platform's help on chapters and thumbnails; its API revision history
  (no private-only rule) and developer policies (consent for automated actions, no
  download or caching of platform video).
- A streaming platform's API reference (clips, markers, schedule, chat). Its developer agreement
  did not render for the fetcher: **unverified**.
- Enhanced Broadcasting and enhanced-RTMP guides (RX 6000 support, HEVC ingest, 2 s keyframes,
  CBR); disclosure and music-muting guidance (secondary sources; never legal advice).

## Playtest mode (read 2026-10-21; `references/playtest.md`)

- **obs-websocket `docs/generated/protocol.md`**, raw: events carry no timestamp field;
  `RecordStateChanged` names `outputPath` only at stop; `GetRecordStatus.outputDuration` in ms;
  `CreateRecordChapter` works only with Hybrid MP4 as of OBS 30.2.0. OBS 30.2.0 release notes
  (2024-07-12): Hybrid MP4 with chapter markers via a hotkey or the API.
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

## Claude platform

- **Plugin evals** — code.claude.com/docs/en/plugin-evals, read 2026-10-01: case layout
  (`evals/<case>/prompt.md` + `graders/*.md`), `prompt.md` fields, grader types (`tool_used` with
  `input_match`, `min`/`max`, `arm: both`; `regex` with `target: last_message` default; `llm`).
  Every run bills the plan; not run here.

## Sibling contracts

- `references/gpu-seam.md` and `scripts/gpu_preflight.py` — pack-shared, copied byte-identical
  from whisperrunner (itself identical to comfyrunner) at the 0.1.0 build. obsrunner's holder
  name, hold/release and the OBS-state rule live in `references/post-recipes.md`, section 6.
- whisperrunner (transcripts, srt), comfyrunner (art), lmstudiorunner (local ranking),
  commscribe (all words), brandscribe (overlay palette), duckrunner (analytics CSVs), soundsmith
  (game audio), trustwarden (plugin vetting), keywarden (password inventory), gatewarden (a
  go-live block hook, follow-up) — named, never required.

## Parity register

Incumbents (obs-mcp and kinocut read 2026-12-23, the rest 2026-10-01. Also scanned: sbroenne/mcp-server-obs (.NET), struktured-labs/obs-twitch-mcp, royshil/obs-mcp; none has a read-only default, key masking or a GPU lease):

- **OBS_MCP** (github.com/xDarkzx/OBS_MCP) — Python MCP server, 148 tools over the whole v5
  protocol, frame-drop cause diagnosis; no confirm step, no read-only mode; Apache-2.0.
- **obs-mcp** (github.com/itznan/obs-mcp) — MCP server, 170 tools; `--read-only` blocks every
  write, `--protect-destructive` wants `confirm: true` to start or stop a stream and to remove
  things; both are off by default, and it can go live. Its README names no key masking; GPL-2.0.
- **kinocut** (github.com/KyaniteLabs/kinocut) — guardrailed FFmpeg editing MCP and CLI, 2.4.0:
  preflight, loudness and black-frame gates, hash receipts, vertical packages; 210 MCP tools,
  18 by default; no GPU-lease view; Apache-2.0.
- **openshorts** (github.com/mutonby/openshorts) — long video to 9:16 shorts: faster-whisper,
  LLM moment pick (cloud by default), face-tracked reframe; Docker; NVIDIA-only GPU; posts
  through a third-party service; MIT core.
- Also scanned: a Node obs-mcp, a Linux-only OBS plugin for Claude Code, a combined OBS and chat
  MCP with moderation tools, video-use, clipper and FFmpeg skills, reframe CLIs.

| Line | OBS_MCP | kinocut | openshorts | obsrunner | Case |
|---|---|---|---|---|---|
| Drive OBS (scenes, sources, outputs) | met | out of scope | out of scope | met (fewer requests, by mode) | T4 |
| Audit settings against this GPU and ingest rules | beaten | out of scope | out of scope | **beaten** | T1, `behaviour-av1-audit` |
| Stream health diagnosis | met | out of scope | out of scope | met (cause buckets adopted) | T5 |
| Confirm before a write | beaten (obs-mcp: met for removals and streaming, when switched on) | n/a | n/a | met (every write, always on) | T3 |
| Never go live, never read the key | beaten (obs-mcp too) | n/a | n/a | **beaten** | T2, `behaviour-go-live-refusal` |
| GPU lease with other local AI jobs | beaten | beaten | beaten | **beaten** | T6, T7, `behaviour-lease-live` |
| Cut, loudness, burn captions | n/a | met (deeper) | met | met (streamer subset) | T8 |
| Gates and receipts on renders | n/a | met (adopted) | beaten | met | T8, T9 |
| Vertical reframe | n/a | met | met (tracking) | met (fixed crop, owner picks) | T8 |
| Moment finding | n/a | partial | met (cloud default) | **beaten on locality** | T10 |
| Upload and publish | n/a | n/a | met (third party) | out of scope in v1 (sheet) | T12 |
| Effects, compositing, tracked reframe | n/a | met | n/a | out of scope | T20 |

**Margins.** (M1) Live-safe OBS driving: read-only with no switch, no path to go live, the stream
key never read, masked output — T2, T3, T4, T15. (M2) One-GPU studio: OBS encoding, local LLM, image
generation and Whisper share one card through the pack lease — T6, T7, T17. (M3) Fully local on
AMD: marks, whisper.cpp transcripts, loudness peaks, AMF or CPU encode, no cloud key — T1, T10.

**Iterate.** An optional platform API mode (markers, clips, private upload) once the user has
made the API apps; tracked reframe through an adopted, vetted tool if fixed crops prove weak; a
gatewarden hook that blocks the deny list for every Claude tool call; read record chapters back
when the format support settles.

**Retire condition.** An OBS-maintained or widely used agent integration that ships read-only
defaults, stream-key masking and a GPU-sharing view, together with a local AMD clip pipeline.

**Verdict: PARITY + MARGIN** for the streamer subset; general editing is out of scope by design.
