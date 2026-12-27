# Changelog — revenantworks-localops-obsrunner

## [1.0.13] — 2026-12-24

- the tests leave no file named - behind; no script changes

## [1.0.12] — 2026-12-24

- Evals: the runs of the native suite stand in `evals/RESULTS.md`, one line a run, with the version, the CLI and the full model id. No text of the skill changes. A sentence that said nothing had run is gone.

## [1.0.11] — 2026-12-24

- the loudness first pass and the peak scan have the same time limit as a render, and a scan that ended early says why

## [1.0.10] — 2026-12-24

- the AV1 case's judge says what a right answer is

## [1.0.9] — 2026-12-24

- platform and WebSocket notes read again: uploads from an unaudited API project are no longer forced private, thumbnails go up to 50 MB, Safe Mode blocks the WebSocket server since OBS 33.0.0

## [1.0.8] — 2026-12-23

- three test limits rise from 60 s to 180 s, so a busy machine does not fail them

## [1.0.7] — 2026-12-23

- suite: a row for saving the replay buffer; the description is unchanged

## [1.0.6] — 2026-12-23

- a lease file that is there but names no holder is stale, in the render gate and in `status`; before, a render took the card
  and overwrote the file. Both now use the pack's shared lease reader

## [1.0.5] — 2026-12-23

- a lease is this session's only when holder and started both match: hold prints started, and a render beside it, a renewal and release take --lease-started; a second obsrunner session no longer renders over, extends or frees the first one's lease

## [1.0.4] — 2026-12-23

- OBS facts re-read for 33.0.3: versions, plugin folders, profile keys and AMF encoder ids.
- The parity register adds obs-mcp and updates kinocut to 2.4.0.
- The allow-list page says where the WebSocket password comes from, and `refresh` names all three
  dated reference files.
- The AV1 audit eval has a judge, so a reply that repeats the question no longer passes.

## [1.0.3] — 2026-12-23

- `post` writes sound in two channels: FFmpeg's AAC encoder can hang on a nearly silent one-channel
  track. The test render has 120 s and the full render 20 times the clip's length (at least 10
  minutes); a timeout is a FAIL with the next step, not a traceback.
- A GPU render keeps the user's own `hold`, and extends it when it would end during the render.
- A vertical clip with `--start` and no `--end` is checked against the right length.
- Masking hides the path of an RTMP, RTSP, SRT, RIST or WHIP URL, and a key-like part of an http(s)
  path.
- A running replay buffer counts as recording, so a GPU encode waits for it.
- `audit` ends in PARTIAL when no row failed but one did not run.

## [1.0.2] — 2026-12-14

- references/gpu-seam.md: the Contents list names every section, the new Release verbs section included (shared source, observation 0636). No behaviour change.

## [1.0.1] — 2026-11-13

- `obs_ws.py status` (observation 0615): a replay buffer that is off (obs-websocket code 604)
  reads `replay_buffer: off` and the verdict stays OK; the verdict rests on the required reads
  and is now set to `OK` explicitly when they pass. `call()` keeps the refusal's `code` and
  quiets the client library's own traceback log (the refusal is in the JSON). `cmd_status`
  takes an injectable `factory` for tests. Four tests.

## [1.0.0] — 2026-10-01

2026-10-21 (a recorded game playtest, joined to the game's log by hand and then by a repo tool): new `playtest` mode and `references/playtest.md`, a contract with no new script. Recorder setup (OBS: Hybrid MP4, the mic on its own track; or Game Bar), the time anchor per recorder (Game Bar: the file's birth time is the start and the MP4 `creation_time` tag is the END; OBS: `now - GetRecordStatus.outputDuration`), the mark fit with residuals, a load mid-recording as a new segment, the game-side play-log contract (wall ms, mono ms, session, seg, tick/day, kind, detail; the mark key; errors deduplicated; an engine log picked by span, not name), the ingest steps (whisperrunner `run` with VAD, never `check`), remarks (strict cue words caught 4 of 25 on real speech, a soft tier 22 of 25; the mark key is the reliable flag), the evidence row and line, and the checklist's data split under the owner-wins invariant (recorded findings append-only, stable explicit ids, the owner's store never written; fit-check the fullest state). The description names the mode; trigger rows Y11/N11 (the slicesmith pair), test cases T22-T24, native case `behaviour-playtest-anchor`.

First public release. Drives OBS Studio through its built-in WebSocket, read-only by default, and
turns its recordings into clips, vertical versions, chapters and upload sheets on the same machine.

Description cut to about 600 characters, main use case first (2026-10-08).

2026-10-16 (observation 0443 and the owner rule that no password sits in a plain environment
variable): `scripts/obs_configure.ps1`, run by the owner with OBS closed, enables the WebSocket
server with authentication and a generated password and stores it DPAPI-encrypted under
`%LOCALAPPDATA%\estate-secrets\` (the estate format), printing nothing; `-Migrate` moves an
existing user variable there and deletes it; `-Check` reports presence only. `obs_ws.py` reads
the DPAPI file first, then the process and user environment as fallbacks, treats an empty value
as none, and `status` names the source (`scripts/obs_secret.py`). Five tests.

### What it does

- Live-safe OBS: reads freely, writes one confirmed change at a time (scene, source, mute, volume,
  profile parameter), and refuses every go-live, output, hotkey and stream-service request before it
  is sent. Responses are masked.
- Audit: profile rows against this GPU (encoder, rate control, keyframes, AMF B-frames, recording
  format, the VOD music track, disk).
- Check: a 20-second stats window that names render, encode, network or disk as the bottleneck.
- Marks: a chapter mark and a line in the marks sidecar; `--replay` saves the replay buffer.
- Post: `cut`, `vertical` (fixed crop per segment), `captions` (burn-in), `loudness`, `frames`,
  `chapters` (from markers) and `moments` (best moments from marks, transcripts and loudness peaks).
- Proved renders: pre-flight, a 5-second test render, the full render, a re-probe (yuv420p,
  H.264/HEVC, AAC, duration within a frame) and a receipt with hashes.
- An upload sheet per clip that the owner uploads from.
- One GPU, shared: no GPU render while OBS is live or recording; `hold` makes the other runners wait
  during a session and `release` drops the lease.

### Entry points

- `audit`, `check`, `set <change>`, `mark [label]`, `post <sub-mode> <recording>`, `sheet <clip>`,
  `status`, `hold`, `release`, `refresh`.

### Scripts

- `obs_ws.py` (the allow-list gate), `obs_audit.py` (offline profile audit), `obs_post.py` (the post
  sub-modes, sheet, hold and release) and the pack-shared `gpu_preflight.py`, Python 3, run and never
  read. `test_obsrunner.py`: 47 tests with a fake client and fake FFmpeg; no OBS or GPU needed.
- Drives one owner-installed package, `obsws-python`, for live modes; `audit` and `post` work without
  it. FFmpeg and FFprobe on PATH for `post`.

### Safety rules

- Never starts or stops a stream, never reads the stream key and never uploads. Chat moderation is
  out of scope.
- A check that did not run is NOT-RUN, never a pass. Loopback only, no cloud key.
- Installs nothing: `references/install-walkthrough.md` gives the owner steps, each with a verify and
  a rollback.

### Integrations

- Caption files come from whisperrunner, thumbnail art from comfyrunner, titles and descriptions
  from commscribe, analytics CSVs from duckrunner. gatewarden ships a go-live block hook as a second
  lock.
