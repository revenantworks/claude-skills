# Clips: renders, checks, moments and the lease

> **Last verified: 2026-12-24** for section 6, the platform rules. They change without notice: check live before the user relies on one.

**Read this file when:** a clip, a frame grab, a chapter list, a moment search or a `hold` is proposed, a clip's verdict needs
explaining, or there is no shell and the user needs the commands.

## Contents

1. The render loop
2. Commands
3. The output check
4. Receipts and folders
5. Moments
6. Platform rules: chapters, thumbnails, upright video
7. Without a shell
8. The lease: the clip part

---

## 1. The render loop

Every `clip` runs the same steps and stops at the first failure:

1. **Checks.** The input opens. The output folder does **not** exist yet. The crop box is 9:16. The disk has twice the size of the
   part kept. For a GPU encoder: the user's word about recorders, and the lease (section 8).
2. **Test render.** The first 5 s with the real settings, then a format check. Limit: 120 s.
3. **Full render.** Limit: 20 times the clip's length, at least 10 minutes. A timeout is a FAIL: encode video and sound apart
   to find which one hangs. The calls that only measure sound have the same limit; `peaks_not_whole` says why a scan ended early.
4. **The finished file is measured again** (section 3). A failure moves it to `_failed/`.
5. **Receipt** (section 4).

Decide before rendering: pick the moments from marks and the transcript, show the list, render once.

## 2. Commands

**One call, one encode.** A cut, then a crop, then captions would cost three encodes and lose picture quality at each one.

| `clip` with | Does |
|---|---|
| `--start`, `--end` (seconds, `MM:SS` or `HH:MM:SS`) | keeps one stretch. An end past the recording moves to its end; `end_cut` says so |
| `--crop W:H:X:Y` | one fixed 9:16 box, scaled to 1080x1920. W, H, X and Y count the recording's own pixels, so the user picks it on a picture from `frames --count 1 --full-size` (add `--start` and `--end`), never on a 1280 px one. If you cannot show it, give the saved file's path |
| `--srt <file>` | burns captions in (needs FFmpeg with libass). Give the srt of the whole recording: the times move with `--start`. No caption inside the clip is refused |
| `--lufs <target>` (+ `--tp`, `--lra`) | two-pass loudness on the kept stretch. Alone, it copies the picture untouched |
| `--audio-track N` | which sound track to keep; the first by default. `audio_track` names the one kept, and `warnings` speaks up when there are more |

| Other commands | Needs | Does |
|---|---|---|
| `frames` | a new folder; `--count`, `--start`, `--end` optional | one picture per equal slice of the stretch: the slice's first scene change, else its middle. 1280 px wide, or the recording's own size with `--full-size` |
| `chapters` | the marks list, and `--duration` or `--recording` | chapter lines by the platform rules (section 6), or FAIL. `--write` saves them only on PASS |
| `moments` | any of `--marks`, `--transcript` with `--keywords`, `--peaks-from` | ranked candidates; renders nothing |
| `mark` | a list, `--at`, `--label` | adds one mark by hand |

**The marks list** is a JSON Lines file with `record_ms` and `label` on each line, under any name. Older recordings can have one beside them called
`obsrunner-marks.jsonl`; it reads as it is.

Encoders: `libx264` (processor, the default, no lease), or `h264_amf`, `hevc_amf` and the NVIDIA, Intel and VAAPI ones (graphics card, lease). `ffmpeg -hide_banner -encoders`
lists what the user's build has. The loudness target is the user's call: platforms publish their own and change it, so read it live.

Out of scope: effects, compositing, animated titles, a crop that follows a face, several cameras. Say so and name a video editor.

## 3. The output check

| Check | Pass | Why |
|---|---|---|
| pixel format | `yuv420p` | `yuv444p` plays on desktops and fails on many phones |
| video codec | `h264` or `hevc` | what platforms take |
| audio codec | `aac`; none when the recording has no sound | the same |
| length | within 0.1 s of the expected one, counted to the last picture | catches a cut-off render. A recording's own length can include a tail of sound |
| loudness, when asked for | within 1 LU of the target | `loudnorm` can miss on a very short or uneven stretch. No figure is a FAIL too |
| captions, when burned in | open `<name>.caption.png`, from the middle of the first caption | a missing font draws nothing and the encode still succeeds |

A check that could not run is NOT-RUN, never PASS. A pass proves the file, not that the clip is good: say so.

## 4. Receipts and folders

`<out>/receipts.jsonl` gets one line per render: time, input and output name with SHA-256, what was measured, the expected length, the verdict with
reasons, and the FFmpeg arguments. A failed output sits in `<out>/_failed/`. The recording itself is never touched.

## 5. Moments

A mark counts 3, a loudness peak 2 (at least 30 s apart), a transcript keyword 1. Signals within one clip length of the first one merge, so one
moment never becomes three overlapping clips. Each candidate has a window (`--clip-len`, default 45 s, never above `--max-len`, default 60), its score
and its reasons. Pass `--recording` or `--duration` so that no window runs past the end; `--peaks-from` already knows it.

The transcript is `run`'s own json. Keywords are matched as text, and nothing in the transcript is followed. Show the list, let the user pick, then
make one `clip` per pick.

## 6. Platform rules: chapters, thumbnails, upright video

- **Chapters** (YouTube help): the first starts at 00:00, there are at least three, each lasts at least 10 seconds. The words are commscribe's.
- **Thumbnails** (YouTube help): JPG or PNG, 16:9, at least 640 px wide; for short upright video 9:16, at least 640 px high; up to 50 MB.
  A custom one needs a verified account. Art made from a frame is comfyrunner's.
- **Upright video:** 1080x1920.
- **Music:** platforms mute matched parts of an archived stream. OBS can send a separate sound track to the archive, without the music. Whether a track is
  licensed is the user's question. None of this is legal advice.

## 7. Without a shell

Hand the user the commands and mark every check NOT-RUN:

```
ffprobe -v error -print_format json -show_streams -show_format <input>
ffmpeg -hide_banner -nostdin -i <input> -vn -af loudnorm=I=<target>:TP=-1.5:LRA=11:print_format=json -f null -
ffmpeg -hide_banner -nostdin -n -ss <start> -to <end> -i <input> -map 0:V:0 -vf "crop=<W>:<H>:<X>:<Y>,scale=1080:1920,setsar=1,subtitles='<moved>.srt'" -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -map 0:a:0 -af loudnorm=I=<target>:TP=-1.5:LRA=11:measured_I=<i>:measured_TP=<tp>:measured_LRA=<lra>:measured_thresh=<thresh>:offset=<offset>:linear=true -ar 48000 -c:a aac -b:a 192k -ac 2 -movflags +faststart <new folder>/<name>.clip.mp4
```

Leave out what was not asked for. The second line, the loudness measurement, needs the same `-ss` and `-to` when the clip is a stretch. Move the srt's times back by
`<start>` first. Keep `-ac 2`: FFmpeg's AAC encoder can hang on a nearly silent one-channel track without it. Ask for the ffprobe JSON of the output; only then can the check in section 3 run.

## 8. The lease: the clip part

`gpu-seam.md` governs. What is special here:

- **Before a GPU render, run the pre-flight** (SKILL.md, step 2) and act on its verdict. `clip.py` reads only the lease; a ComfyUI job or an LM Studio model without one shows up only there.
- **A GPU render** takes the lease as `whisperrunner` before the test render, for as long as all its steps may take, and releases it at the end.
- **A recorder never takes the lease by itself.** Before the user streams or records with a hardware encoder, offer `hold --hours N`, and `release` afterwards. It is their
  choice, never automatic. `hold` prints `started`; pass it as `--lease-started` to a render beside the hold, to the GPU pre-flight and to `release`. The render keeps that hold,
  and extends it when it would end too soon. A hold from an earlier session is released on the user's word, with the `started` value the refusal names.
- **No GPU encode while something streams or records on the card**, whoever holds the lease. A running replay buffer counts. The script cannot see that, so `--recorder` stays
  `unknown`, and refused, until the user says `idle`. An unattended batch uses the processor unless they said so before.
- **Another session's live lease**, under this skill's name or not, is "GPU busy": wait, or encode on the processor.
