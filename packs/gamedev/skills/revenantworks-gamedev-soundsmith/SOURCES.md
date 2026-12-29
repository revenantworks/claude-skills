# Sources

Last verified: 2026-12-24 (the list of similar skills; every other row carries its own date).

## Engine and loudness facts

| Claim | Source |
|---|---|
| WAV for short repeated SFX, Ogg Vorbis for music, speech and long SFX, MP3 for CPU-limited mobile and web; WAV Force Mono / 8 Bit / Max Rate, Trim below −50 dB, Normalize to 0 dB, Loop Mode values, loop begin and end in samples (end −1 = file end), compress modes with Quite OK Audio the default; Ogg and MP3 Loop, Loop Offset in seconds, BPM, Beat Count, Bar Beats; no audible benefit from 24-bit or rates above 48 kHz; voices acceptable at 22 kHz | docs.godotengine.org, "Importing audio samples", page version 4.8 (fetched 2026-12-23) |
| Import keys and defaults; loaded loop modes Disabled 0, Forward 1, Ping-Pong 2, Backward 3 | docs.godotengine.org 4.8, class reference: ResourceImporterWAV, ResourceImporterOggVorbis, AudioStreamWAV (fetched 2026-12-23) |
| Home console −24 (±2) LKFS, portable −18 (±2) LKFS, true peak at most −1 dBTP; measure as a whole, not per dialogue, effects or music; at least 30 minutes of representative play; BS.1770-3 algorithms | Sony ASWG-R001 (gameaudiopodcast.com/ASWG-R001.pdf, recommendations items 4, 5, 7, 9, 10; text extracted and read 2026-12-24) |
| K-weighting coefficients at 48 kHz; 400 ms blocks, 75 % overlap; gates at −70 LUFS and −10 LU; a 0 dBFS 1 kHz sine in one channel reads −3.01 | ITU-R BS.1770 (method as published; the script's calibration tests pin the figures) |

## Model licences and limits (model-briefs.md)

| Claim | Source |
|---|---|
| ACE-Step 1.5: 10 s to 10 min; XL (4B) models beside the 2B | github.com/ace-step/ACE-Step-1.5 README (fetched 2026-12-23) |
| ACE-Step 1.5 and XL weights: MIT, and the cards say the music may be used commercially | huggingface.co/ACE-Step/Ace-Step1.5 and huggingface.co/ACE-Step/acestep-v15-xl-base, model cards (fetched 2026-12-29) |
| Stable Audio 3: Small-Music and Small-SFX 433M, up to 120 s, CPU; Medium 1.4B, up to 380 s, CUDA; Large API-only; 44.1 kHz autoencoder; Stability AI Community License | github.com/Stability-AI/stable-audio-3 README (fetched 2026-12-23) |
| Community License: free commercial use below USD 1,000,000 annual revenue; last updated 2024-07-05 | stability.ai/community-license-agreement (fetched 2026-12-23) |
| Woosh: code MIT and Apache-2.0; open weights CC-BY-NC | github.com/SonyResearch/Woosh README, License section (fetched 2026-12-23) |
| MMAudio: code MIT; checkpoints CC-BY-NC 4.0; no guarantee of commercial suitability | github.com/hkchengrex/MMAudio README (fetched 2026-12-23) |
| AudioCraft: code MIT; model weights CC-BY-NC 4.0 | github.com/facebookresearch/audiocraft README (fetched 2026-12-23) |
| ElevenLabs sound effects: duration 0.5 to 30 s; loop flag | elevenlabs.io/docs, text-to-sound-effects convert reference (fetched 2026-12-23) |

## Brand and website music (brand-music.md)

| Claim | Source |
|---|---|
| Audible autoplay is blocked before a gesture; an audio context starts suspended | developer.chrome.com/blog/autoplay; MDN, Autoplay guide (fetched 2026-12-15) |
| Audio over 3 s that starts by itself needs a pause, a stop or its own volume | W3C, WCAG 2.2, Understanding 1.4.2 (fetched 2026-12-15) |
| Lyrics impair reading comprehension, instrumental music about zero | Vasilev and others, 2018 (search summary, 2026-12-16; paper not read in full) |
| Faster background music raises arousal in online shopping; no effect on conversion in a field test | Ding and Lin, 2012; Lehr, thesis, University of Gloucestershire, 2023 (search summaries, 2026-12-16) |
| Prompts alone do not make a work protectable; a person's perceptible contribution is protected | US Copyright Office, NewsNet 1060, 2025-01-29 (fetched 2026-12-15) |
| Apache-2.0 has no clause on output | apache.org/licenses/LICENSE-2.0.txt (fetched 2026-12-15) |
| Disclosure of AI music | support.google.com/youtube/answer/14328491; partner.steamgames.com content survey (fetched 2026-12-15) |
| -14 LUFS, at most -1 dBTP | support.spotify.com/artists loudness normalization (fetched 2026-12-15); other venues only reported |

## Similar skills (read 2026-12-23 and 2026-12-24; read again after 90 days)

Compared by reading only. No run shows that this skill does better than any of them.

| Skill | Licence | What it covers |
|---|---|---|
| audio-forge, github.com/Eshannaithani/audio-forge | MIT | Game audio for Unity: brief and rundown, generation through Unity AI, trim, loop and gain edits, import settings per category, a measured check inside Unity |
| audio-design, github.com/gamedev-skills/awesome-gamedev-agent-skills | Apache-2.0 | Buses, ducking, adaptive music, variation; −24 and −18 LUFS and −1 dBTP on a 2 to 5 minute capture through ffmpeg. No licence check seen |
| godot-skill `inspect_audio`, github.com/haxqer/godot-skill | MIT | Peak, RMS, clipping, silence at the edges, loop seam and Godot loop settings. No LUFS, true peak or licence check seen |

What none of them was seen to do: refuse a model whose weights are non-commercial, and hold each file to a true-peak ceiling and to its own category.

**Would make this skill pointless:** a maintained public skill that covers Godot audio direction with a measured check on any file and a licence gate.

## Not verified

- What people complain about in forums was not read. The need comes from READMEs and docs.
- Rows marked "search summary" were not read in full.
