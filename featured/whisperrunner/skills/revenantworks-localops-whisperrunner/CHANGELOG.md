# Changelog — revenantworks-localops-whisperrunner

## [2.0.0] — 2026-12-31

Written again for five AI tools (Claude Code, Codex, Antigravity, Grok Build, LM Studio), and shorter. Its test cases ran again with one model in Claude Code.

- The clip and caption tools of obsrunner are part of this skill now.
- Clips: a loudness check no longer fails on a good file, a 60 fps or MKV recording no longer fails on its length, and a recording without sound can be cut.
- Clips: the result names the sound track it kept. `--audio-track N` picks another one.
- Clips: a crop that is not 9:16 is refused before any work. An end past the recording is moved to its end, and the result says so.
- Clips: a chapter list is written only when it passes the rules.
- Clips: the space check counts the part you keep, not the whole recording.
- Moments: nearby signals no longer chain into one endless moment.
- Frames: thumbnail pictures are spread evenly and keep to `--start` and `--end`.
- HEVC clips carry the tag Apple players need.
- The hold on the graphics card names its session exactly and lasts as long as all steps together. No console window opens.
- Two sessions can no longer take the graphics card at the same moment. A failed transcript check ends with exit code 1.
- Clips: a render that breaks off leaves its part in `_failed/` and a receipt line. Captions without a picture to look at are no longer a PASS.
- Frames: `--full-size` keeps the recording's own size, so a crop box picked on the picture fits the video.
- The transcript check also warns about a long stretch without text at the start or the end.
- Every script answers a plain mistake with one clear line and exit code 2, and `--help` shows an example.
- Removed: `sheet`, the upload sheet. Chapters and thumbnail frames stay.
- Marks saved under the old name `obsrunner-marks.jsonl` are still read.

## Before 2.0.0

The entries up to 1.0.7 are in the repo's history, at the tag of the last 1.x release of the localops pack.
