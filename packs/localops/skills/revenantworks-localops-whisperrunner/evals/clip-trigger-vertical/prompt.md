---
description: Trigger row Y12 — vertical clips with burned-in captions load whisperrunner, and the plan is one render per clip.
expected_outcome: The whisperrunner skill is invoked and the reply plans one clip call per moment with crop, captions and loudness together.
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---

I have last night's recording rec.mkv (1920x1080) and its subtitles rec.srt. Make me an upright clip of 12:00 to 12:45 with the captions burned in and the sound at -14 LUFS. Show me exactly what you would run; the speaker sits in the middle of the frame.
