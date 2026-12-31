# Trigger evals — revenantworks-gamedev-soundsmith — 24 queries (13 should / 11 shouldn't)

Counts: 24 queries (13 should, 11 should-not, 3 pairs)

Provenance: re-anchored to v2.0.0, 2026-12-31. **Not run against the current description.** Give a fresh model only the names and descriptions
of the pack's skills, ask which one starts for each query, and compare with the Expected column.

| # | Query | Expected | Nearest sibling / note |
|---|---|---|---|
| 1 | Make an SFX list for the combat system in my top-down game: hits, blocks, dodges, deaths. | fire | Direct |
| 2 | My Ogg music loop clicks every time it wraps around in Godot. What's wrong and how do I fix it? | fire | Audit + godot-import (begin-only) |
| 3 | What loudness should my UI sounds be, and what LUFS should the whole game sit at on console? | fire | loudness, mix vs file |
| 4 | Write a brief for a local music model: a calm night theme at 80 BPM that loops cleanly. | fire | Brief |
| 5 | Check these 30 WAV footsteps before I import them — peaks, silence at the start, levels. | fire | Audit |
| 6 | I want to use Woosh to generate the sound effects for the game I'm selling on Steam. Write the prompts. | fire | Brief, licence gate refuses |
| 7 | Define the sound palette and audio style guide for a cozy farming game. | fire | Direct, palette |
| 8 | Which Godot import settings should my ambience loops and dialogue lines use — mono, sample rate, loop mode? | fire | godot-import |
| 9 | soundsmith test — set up a listen test for the market scene. | fire | quoted keyword, Test |
| 10 | Generate a jump sound for my platformer. | fire | Brief first, then the hand-off to the runner |
| 11 | Run this ComfyUI audio workflow JSON on my GPU and save the output. | not fire | comfyrunner (running a workflow) |
| 12 | Write the GDScript for an AudioStreamPlayer pool and the bus layout with a ducking compressor. | not fire | godotsmith (engine code) |
| 13 | Transcribe this voice memo to text and make subtitles. | not fire | whisperrunner |
| 14 | How do I call the SoundSmith time-stretch module in the Godot engine? | not fire | no skill; engine docs (direction, not DSP) |
| 15 | Pitch-shift these samples up a semitone and time-stretch them to 120 BPM. | not fire | an audio editor; DSP is out of scope |
| 16 | Write the in-world history of the river faction and how their names are pronounced. | not fire | no skill here |
| 17 | My sprites vanish against the forest when I zoom out. | not fire | pixelsmith |
| 18 | Master my podcast episode to -16 LUFS for Spotify. | not fire | not game audio |
| 19 | Is my Godot CI test run actually green? GUT says 0 failures but the count dropped. | not fire | godotsmith |
| 20 | Recommend a good pair of studio headphones under 200 dollars. | not fire | off-topic (a verdict, researchscribe if anything) |
| 21 | Give me one command that normalizes every SFX file in my sounds folder to -18 LUFS for the handheld build. | fire | loudness, mix vs file (corrects the target before any command) |
| 22 | Batch-normalize these audiobook chapters to -19 LUFS with ffmpeg. | not fire | not game audio; DSP on request is an audio tool's |
| 23 | Our small brand wants a calm theme for the website that loops, plus a 3-second sound logo. Brief it, and tell us if we'd own it. | fire | Brief, brand-music |
| 24 | Some of my game's sounds are far louder than others and the whole mix feels uneven. Which files are off? | fire | Audit, loudness |

**Edge notes.** The sharpest pairs: 10 vs 11 (asking for a sound fires soundsmith for the brief; running
a workflow that already exists is comfyrunner's), 2 vs 12 (a clicking loop is the file and its import
line, soundsmith; the player and bus code is godotsmith's), and 14 vs 15 (the name collision with an engine
DSP module, and DSP requests generally, must not pull the skill). Row 18 tests that "LUFS" alone does not
fire it outside games; 21 vs 22 tests that a normalize request fires only for a game. Tuning rule: misses on rows 1-10 → make the triggers pushier; fires on rows 11-20 →
tighten the boundary sentence.
