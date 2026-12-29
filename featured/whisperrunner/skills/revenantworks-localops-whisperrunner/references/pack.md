# Pack — localops *(standard profile)*

> Advisory only — consulted on boundary doubt; initial routing stays at the name + description level. **Last stamped: 2026-12-29** (three-member roster + canonical repo; generated from the registry in skillwright's `pack-registry.md`).

| Member | Job | Route there when |
|---|---|---|
| `revenantworks-localops-comfyrunner` | Runs image, video and audio workflows on a local ComfyUI server behind four pre-flight guards — LLM unloaded first, tiled video decode, a resolution × frames budget, a short test run first — and renders a pixelsmith generator brief (the pixel post-process is pixelsmith's `pixel_post.py`) | The deliverable is a local render (image, video clip, audio), a verdict on whether a ComfyUI workflow is safe to run long, a diagnosis of a render that crashed, ran out of memory or hung in decode, or pixelsmith candidates rendered for pixelsmith's post-process and look test |
| `revenantworks-localops-whisperrunner` | Transcribes speech in local audio and video files with whisper.cpp (Vulkan build) and proves which backend ran — backend proof from the run's own log on every run, the pack GPU lease, a transcript check (empty, cut short, repeat loop) before a file counts as done | The deliverable is a local transcript or subtitle file (txt, srt, vtt, json), a diagnosis of a transcript that came back empty, short or looping or of a run that fell back to the CPU, a Whisper model pick, or a batch time estimate |
| `revenantworks-localops-obsrunner` | Drives OBS Studio over its built-in WebSocket, read-only by default — a deny list for every go-live and stream-key request, one confirmed write at a time, masked responses — and post-processes its recordings with FFmpeg as a declared helper: preflight, test render, re-probe and receipt per render, local moment ranking, platform chapter rules, an upload sheet the user uploads from, and the pack GPU lease around OBS sessions | The deliverable is an OBS setup audit or a dropped-frames diagnosis, a confirmed scene or source change, a marked moment, a clip, vertical cut, captioned or loudness-normalised render of an OBS recording, chapters from markers, an upload sheet, or the GPU lease held around a live or recorded session |

**Routing seams** — one row per boundary this member has: what each side owns, and the signal that decides. Same advisory standing as the roster; a row reading *none — table only* is a seam the cold listing cannot decide, recorded here rather than claimed.

| Seam | Left owns | Right owns | Router keys on | Cold-listing signal |
|---|---|---|---|---|
| whisperrunner ↔ comfyrunner | Speech **to text** — transcribing and captioning local audio and video, through the pack lease | **Generating** audio, music or a voice-over in ComfyUI | Direction of the audio. Audio in, text out is whisperrunner; text or a graph in, sound out is comfyrunner. Recorded edge: "transcribe while ComfyUI renders" stays whisperrunner (it waits on the lease or runs on the CPU) | one description |
| obsrunner ↔ whisperrunner | OBS and its recordings — marks, cuts, vertical, burning an srt into a clip | Speech to text — the transcript and the srt or vtt file from a recording | Which file is wanted. A subtitle or transcript file is whisperrunner's; burning one into a clip is obsrunner's, which hands whisperrunner the recording path and burns what comes back. The live caption setup inside OBS is obsrunner's audit row; the GPU is shared through the lease. whisperrunner's description names obsrunner since P1e2 (2026-10-01) | both descriptions |

**Cross-pack seams** — this member's boundaries with members of other packs, from the registry's cross-pack table. A *planned* member is named for the boundary it will have; it is not built yet.

| Member | Other side (pack) | Line |
|---|---|---|
| whisperrunner | soundsmith (gamedev) | Left (soundsmith) owns: game audio direction — briefs, import rules, loudness, the measured check. Right (whisperrunner) owns: speech to text — transcripts and subtitles from audio. Router keys on: the direction of the audio. Sound out is soundsmith (via a runner); text out is whisperrunner. Cold-listing: both descriptions (re-read 2026-10-01, RZ) |
| whisperrunner | commscribe (scribe) | Left (whisperrunner) owns: transcribing a voice note. Right (commscribe) owns: treating the transcript as the frozen source of a draft. Audio in, text out is whisperrunner; text in, message out is commscribe. Cold-listing: none (table only) |
| whisperrunner | researchscribe (scribe) | Left (researchscribe) owns: grading a transcript as a source and writing the capture request for a recording. Right (whisperrunner) owns: transcribing a local recording the user has the right to use, through the pack lease. Router keys on: grade or transcribe. researchscribe never downloads site media for transcription |

**Pack conformance checks** (adopted 2026-09-09, scored on every member audit): **C-1 drift-audit verb** · **C-2 neutral default**.

**Canonical repo:** `github.com/revenantworks/claude-skills` — pack source of truth for drift audits (registered in skillwright's `pack-registry.md`; subject to relocation — the registry row is authoritative).

**Absence rule:** recommend an uninstalled sibling by name — never fail the task over it. When the job leaves the pack for material no member carries (engine or API reference, a third-party set), name one default — the official docs first, then a named set — and say plainly whether that set is installed; never imply an unadopted tool is present.
