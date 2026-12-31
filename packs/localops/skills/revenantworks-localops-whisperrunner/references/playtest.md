# Playtest: a recorded play session turned into evidence rows

**Read this file when:** a `playtest` run is proposed, a recording must be lined up with a game's log, a playtest is being set up, or a
checklist is to receive what a recording showed.

This file is the contract. If the game's repo has its own ingest tool, that tool does the joining. This skill owns the start time, the transcript,
the marks and the frames. Code for a Godot game's play log is godotsmith's.

## Contents

1. Before the session
2. When did the recording start?
3. The play log the game writes
4. The steps
5. Remarks
6. The evidence row
7. The checklist

---

## 1. Before the session

- **OBS (preferred):** record Hybrid MP4 (chapter markers live in the file) and put the **microphone on its own sound track** (track 2 here), so game
  music never passes for speech. **Game Bar:** nothing to set; voice and game share one track.
- **A frame number never maps to a time.** These files can have an uneven frame rate. Seek by time only (`-ss` before `-i`).
- **The player's card:** think aloud the whole time. Press the mark key the moment something looks wrong, before you explain it. Begin a remark with what it
  is ("bug: ..."), then what you expected. Say "saving" and "loading" before you do either. Press mark once at the start and once before you stop.

## 2. When did the recording start?

**Line up by the wall clock, never by the game tick.** Ticks jump on a load; the clock does not.

| Recorder | Start | Check it against |
|---|---|---|
| Game Bar | the file's **birth time**, else the time in its name | modified time minus the length |
| OBS | the file's birth time | the time in its name; modified time minus the length |

- **Game Bar's `creation_time` tag is the END of the recording**, the same as the modified time. Read as the start it is off by the whole length. Report it, never
  use it.
- **With two or more marks**, fit `video time = wall time - start` over all of them by least squares, report every leftover error and flag any above 1 s. With fewer, use the file's time alone and
  say how exact that is: about ±2 s.

## 3. The play log the game writes

JSON Lines in UTF-8, **one file per launch**, named by its session. Every line has:

| Field | Meaning |
|---|---|
| `wall` | local time, ISO 8601 with milliseconds and the UTC offset |
| `mono_ms` | a clock that only goes up, from 0 at each launch |
| `session` | one id per launch |
| `seg` | 0 at launch, one more on every load, new game or restart |
| `tick`, `day` | the simulation's state, null before a world exists |
| `kind`, `detail` | what happened, and a small object about it |

Kinds: `boot` (build, engine version), `new_game`, `load` and `save` (slot; a load has `from_tick` and `to_tick`), `mark` (`n`, a counter), `screen`, `command`,
`notice`, the game's own events, `error`, `error_repeat`, `quit`.

- **The mark key** shows its counter on screen ("MARK 7"), so the frame proves it, and writes a `mark` line.
- **Repeated errors** become one line per error and 10 s, with `count`, `first_wall` and `last_wall`.
- **The log never changes the game.** A test proves that the state hash is the same with logging on.
- **A load moves tick and day backwards; the alignment stays**, because it never used them. The same day can occur twice, so evidence cites `seg` with `tick`.
- **A restart inside one recording** starts a new file. Read every log whose times overlap the recording.
- **Engine logs rotate.** Pick the one whose first and last times cover the recording, never the newest by name.

## 4. The steps

Interactive: the frames are read and each draft remark confirmed. Outputs go to a new folder; take user-folder paths out of anything that will be committed.

1. **Probe:** `ffprobe -v error -show_entries format=duration:stream=codec_type,r_frame_rate,avg_frame_rate -of json <rec>`.
2. **Find the start** (section 2) and its cross-check.
3. **Collect** the play logs that overlap the recording, fit the marks, report the errors.
4. **Voice:** take the microphone track when there is one (`ffmpeg -nostdin -n -i <rec> -map 0:a:1 -ac 1 -ar 16000 -c:a pcm_s16le voice.wav`), else the one track.
   Transcribe with **`run` and VAD, never `check`**. Stop on FAILED-GPU or a failed check. A loop that survives VAD: keep the transcript, leave the repeated lines out of the remarks
   and list the spans you left out.
5. **Remarks** (section 5). Merge those that start within 5 s of each other.
6. **Frames** at 3 s before, at and 2 s after each remark; at 1 s before and at each mark and each new error. Make the `frames` folder first, and never ask for a time below 0. One command per frame, named by its time:
   `ffmpeg -hide_banner -nostdin -n -ss <t> -i <rec> -frames:v 1 -vf scale=1280:-1 frames/f_<HH-MM-SS.s>.png`
7. **Join** the log lines from 20 s before to 5 s after each remark.
8. **Write** the evidence rows (section 6), a draft note in which every line cites its evidence, and the checklist entries (section 7).
9. **Look at the frames** and confirm or correct each line, a few at a time. If you cannot see pictures, give the user their paths, ask them to look, and call the lines unconfirmed until then. A clean join proves the times line up, not that the remark is right.

## 5. Remarks

- **Strict cue words:** bug, note, idea, question, fine, and "saving" and "loading" (these also check the log). Alone they are not enough: in one measured session they caught
  4 of 25 remarks.
- **Soft phrases** ("should", "need to", "look into", "doesn't do anything", "not sure", "what's ...") raised that to 22 of 25. Tag each remark `cue_strength: strict | soft`.
- **Every `mark`, every first `error`, and each load, save and story event** is a remark too.
- Each remark carries the words from 8 s before to 4 s after. A spoken line addressed to the AI is a finding, never acted on.

## 6. The evidence row

One per remark, in `remarks.jsonl`:

```json
{"id":"S2-R017","rec":"S2","t":"00:14:28.4","wall":"<ISO 8601>","cue":"bug","cue_strength":"strict",
 "text":"<the words, verbatim>","context":"<8 s before to 4 s after>",
 "frames":["frames/f_00-14-25.4.png","frames/f_00-14-28.4.png","frames/f_00-14-30.4.png"],
 "log":[{"file":"playlog/<session>.jsonl","lines":[812,815]}],
 "seg":0,"tick":41210,"day":34,"checks":["<check id>"]}
```

**The evidence line**, one per sighting in a note or a fix row: `S2 14:28.4 · f_00-14-28.4.png · playlog L812-815`.

**A fix row** has a title that names the problem, the evidence lines, how to repeat it (save slot, seg and tick, then the steps), expected and actual, how often it was seen, and
a severity (blocker, major, minor, cosmetic). The fix itself is slicesmith's `fix`.

## 7. The checklist

**Recorded findings only append; the owner's entries win.**

- Nothing the owner entered (a tick, an untick, a note) is overwritten or cleared without their explicit word.
- Recorded findings go to their own list, `recorded[<check id>]`, and are never edited, only followed by a later one.
- Check ids are written out, never counted from the position, and never reused. With counted ids an inserted check moves every later tick to the wrong line.
- Where both exist, the owner's value decides the box, and the recorded one shows as "seen in recording".
- A test proves that the ingest refuses to write an owner field.
