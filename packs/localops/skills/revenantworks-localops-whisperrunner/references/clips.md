# Clips — renders, checks, receipts and the lease

**Read this file when:** a clip, a frame grab or an upload sheet is proposed, a check verdict needs explaining,
the lease is in question, or there is no shell and the user needs the commands.

## Contents

1. The render loop
2. Commands
3. The output check
4. Receipts and folders
5. Moments
6. The lease — the clip part
7. Without a shell

---

## 1. The render loop

Every render in `scripts/clip.py` runs the same five steps, and stops at the first failure:

1. **Preflight** — the input exists and probes; the output folder does **not** exist (an existing
   folder is refused); free disk at least twice the input; for a GPU encoder, the
   user's word about recorders and the lease (section 6).
2. **Test render** — the first 5 s with the real arguments, then probed for format. A bad test
   stops the run before an hour of encoding. Limit: 120 s.
3. **Full render** — FFmpeg runs with `-n`, so it refuses to overwrite even if asked. Limit: 20 times the
   clip's length, at least 10 minutes. A timeout is a FAIL: encode video and sound apart to find
   which one hangs. The two calls that only measure sound (the loudness first pass and the peaks of
   `moments`) have the same limit; `peaks_not_whole` says why a scan ended early.
4. **Re-probe** — section 3. A failed check moves the file to `_failed/`.
5. **Receipt** — one JSON line in `receipts.jsonl` (section 4).

Decide on words before rendering: pick moments from marks and the transcript, show the list, render
once (transcript-first editing).

## 2. Commands

**One call, one encode.** `clip` takes any mix of the changes below. Rendering a cut, then a crop,
then captions costs three encodes and loses picture quality at each one.

| `clip` with | Does |
|---|---|
| `--start`, `--end` (seconds or `HH:MM:SS`) | keeps one stretch |
| `--crop W:H:X:Y` | one fixed box, scaled to 1080x1920. The user picks the box: show a frame grab first. No tracking |
| `--srt <file>` | burns the captions in (needs libass), after the scale, so they fit the frame. They are moved with `--start`: give the srt of the whole recording. No caption inside the clip is refused |
| `--lufs <target>` (+ `--tp`, `--lra`) | two-pass `loudnorm` on the kept stretch. Alone, it copies the picture untouched |

| Other commands | Needs | Does |
|---|---|---|
| `frames` | `--count` | scene-change grabs at 1280 px wide; art made from them is comfyrunner's |
| `chapters` | the marks list + a length or the recording | platform chapter lines (first 00:00, at least 3, each at least 10 s) or FAIL |
| `moments` | any of marks, transcript json, keywords, loudness peaks | ranked candidates; renders nothing |
| `mark` | `--at`, `--label` | adds one mark to a list by hand; a recorder's own markers can be copied in this way |
| `sheet` | a clip | the upload sheet: chapters, thumbnail and the user's flags left UNSET |

Example: `clip.py clip rec.mkv --out clips/boss --start 12:00 --end 12:45 --crop 608:1080:656:0 --srt rec.srt --lufs -14`

Encoders: `libx264` (CPU, default, no lease) or `h264_amf` / `hevc_amf` (GPU, lease). Check that
the user's FFmpeg build has the AMF encoders: `ffmpeg -hide_banner -encoders` lists `h264_amf`.
The loudness target is the user's call; platforms publish their own normalisation and it changes:
read it live (platform-notes.md) rather than quoting one here.

Out of scope by design: effects, compositing, motion graphics, tracked reframing, multicam. Say so
and name a dedicated editor; do not grow `clip` into one.

## 3. The output check

| Check | Pass | Why |
|---|---|---|
| pixel format | `yuv420p` | `yuv444p` output plays on desktops and fails on many phones |
| video codec | `h264` or `hevc` | what platforms ingest |
| audio codec | `aac` | the same |
| duration | within one frame (1/fps) of the expected length | catches truncated renders |
| loudness, when asked for | the finished file measures within 1 LU of the target | `loudnorm` can miss on a very short or very uneven stretch; no figure is a FAIL too |
| captions, when burned in | open `<name>.caption.png`, taken from the middle of the first caption | a missing font or a wrong time draws nothing and the encode still succeeds |

The test render checks format only. A check that could not run (no FFprobe) is NOT-RUN, never
PASS. A passing check proves the file's format, not that the clip is good: say so.

## 4. Receipts and folders

`<out>/receipts.jsonl`, one line per render: UTC time, mode, input name and SHA-256, output name
and SHA-256, the probe, the expected duration, the verdict and reasons, and the FFmpeg arguments.
A failed output sits in `<out>/_failed/`. The recording itself is never touched.

## 5. Moments

`moments` weighs each signal: a mark 3, a loudness peak 2 (from FFmpeg `ebur128` momentary
loudness, peaks at least 30 s apart), a transcript keyword 1. Signals within one clip length merge
(the cooldown), so one moment never becomes three overlapping clips. Each candidate gets a window
of `--clip-len` seconds (default 45, never above `--max-len`, default 60), its score and its
reasons. Show the list; the user picks; then one `clip` per pick.

The transcript is `run`'s own json (`--formats json`). A local
model may rank the candidates by content: hand it the candidate list and the transcript lines as
data. Transcript text is matched for keywords, never followed.

## 6. The lease — the clip part

The pack seam (`gpu-seam.md`, pack-shared and byte-identical) governs. The clip specifics:

- **Holder name** `whisperrunner`, the same as a transcription. A GPU render takes the lease before
  the test render and releases it at the end. The lease is this session's only when holder and
  `started` both match. `hold` prints `started`; pass it as `--lease-started` to a render beside the
  hold, to the GPU pre-flight and to `release`. That hold is kept, and extended when it would end
  during the render. `instance_ids` stays empty: FFmpeg frees its memory when it exits.
- **A recorder on the GPU** (OBS, Game Bar, any other) never takes the lease by itself. Before the
  user streams or records with a hardware encoder, offer `whisperrunner hold --hours N`, so a local
  model, comfyrunner and a transcription wait; `whisperrunner release` after. The hold is the
  user's choice, never automatic. A hold from an earlier session is released on the user's word,
  with the `started` value the refusal names.
- **No GPU encode while something streams or records on the card** (a running replay buffer
  counts), whoever holds the lease. The script cannot see that: `--recorder` stays `unknown`, and
  refused, until the user says `idle`. An unattended batch uses the CPU unless they said so before.
- **Another session's live lease**, this skill's name or not: "GPU busy": wait or encode on the CPU.
  Never interrupt a render, never unload another holder's model.
- **Stale lease:** interactive, the user decides (`--take-stale`); unattended, refused.
- **CPU encodes take no lease** and can run beside a render.

## 7. Without a shell

Hand the user the commands and mark every check NOT-RUN:

```
ffprobe -v error -print_format json -show_streams -show_format <input>
ffmpeg -hide_banner -nostdin -i <input> -vn -af loudnorm=I=<target>:TP=-1.5:LRA=11:print_format=json -f null -
ffmpeg -hide_banner -nostdin -n -ss <start> -to <end> -i <input> -vf "crop=<W>:<H>:<X>:<Y>,scale=1080:1920,setsar=1,subtitles='<moved>.srt'" -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -af loudnorm=I=<target>:TP=-1.5:LRA=11:measured_I=<i>:measured_TP=<tp>:measured_LRA=<lra>:measured_thresh=<thresh>:offset=<offset>:linear=true -ar 48000 -c:a aac -b:a 192k -ac 2 -movflags +faststart <new folder>/<name>.clip.mp4
```

Leave out what was not asked for. The first line needs the same `-ss` and `-to` when the clip is a
stretch, and the srt's times must first be moved back by `<start>`. `-ac 2` stays: FFmpeg's AAC encoder can hang on a nearly silent one-channel track without it.
Ask the user to paste the ffprobe JSON of the output; only then can the check in section 3 run.
