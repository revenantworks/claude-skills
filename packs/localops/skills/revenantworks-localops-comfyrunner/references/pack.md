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
| obsrunner ↔ comfyrunner | Frame grabs from a recording as thumbnail candidates; OBS encoding as a lease holder | Generating any image, thumbnail art or video in ComfyUI | Grab or generate. obsrunner never generates pixels; comfyrunner never reads OBS. Recorded edge: "render while I stream" routes to obsrunner first (the lease and OBS state decide), then comfyrunner | one description |

**Cross-pack seams** — this member's boundaries with members of other packs, from the registry's cross-pack table. A *planned* member is named for the boundary it will have; it is not built yet.

| Member | Other side (pack) | Line |
|---|---|---|
| comfyrunner | soundsmith (gamedev) | Left (soundsmith) owns: the audio brief (palette, length, loop, licence gate) and the measured check of what comes back, whatever made it. Right (comfyrunner) owns: running the brief as a ComfyUI workflow on the local GPU, the model and recipe checks, and the GPU lease. Router keys on: direct and judge, or render. "Generate a jump sound" is soundsmith first (the brief), then comfyrunner (the run). Cold-listing: both descriptions (soundsmith's says a request to generate a game sound starts there with the brief, J1 E5, FX5; comfyrunner's names a game-sound brief as soundsmith's, J1 E6, FX4) |
| comfyrunner | brandscribe (scribe) | Left (brandscribe) owns: the imagery or mood-board brief cut from the definition (roles, values, do/don't, size) and judging what comes back against it; a generated image never becomes a mark without the user's yes and a real file. Right (comfyrunner) owns: rendering the brief as a ComfyUI workflow, the GPU guards, the run record. Router keys on: brand in and brief out, or a render. brandscribe never calls ComfyUI; without comfyrunner the brief is returned as text. Cold-listing: none — table only |
| comfyrunner | filmscribe (scribe) | Left (filmscribe) owns: a narrated map or 3D film page and its narration voice. Right (comfyrunner) owns: any other generated clip or voice-over, a game trailer's included. Router keys on: a narrated film page or a single generated file. Cold-listing: one description (filmscribe names comfyrunner) |

**Pack conformance checks** (adopted 2026-09-09, scored on every member audit): **C-1 drift-audit verb** · **C-2 neutral default**.

**Canonical repo:** `github.com/revenantworks/claude-skills` — pack source of truth for drift audits (registered in skillwright's `pack-registry.md`; subject to relocation — the registry row is authoritative).

**Absence rule:** recommend an uninstalled sibling by name — never fail the task over it. When the job leaves the pack for material no member carries (engine or API reference, a third-party set), name one default — the official docs first, then a named set — and say plainly whether that set is installed; never imply an unadopted tool is present.
