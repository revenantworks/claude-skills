# Music for a brand, a website or a trailer

For a theme for a brand, a site or a channel, its short cuts, who owns it, and music for a trailer. A game's own music is in `palette-and-lists.md`.

Last verified: 2026-12-16. Read the venue rows and the ownership section again after 90 days. **[V]** was read on the source page. **[S]** was seen only in a search summary. A rule with no tag comes from one real site theme and is experience, not proof.

## Contents

1. Should the site have music
2. The brief, in numbers
3. Rounds
4. A model render, or a score in code
5. Measure against the pick
6. Short cuts, and levels by venue
7. Who owns it, and what to disclose
8. Checks before it ships
9. Music for a trailer or short film

## 1. Should the site have music

- No accepted practice says which music a site should carry. Say so when asked. Never promise more sales: a field test in a real shop found no effect **[S]**.
- Instrumental on any page with text. Lyrics cost some reading comprehension, instrumental music close to nothing **[S]**.
- Off by default, one labelled control, easy to stop. Sound over 3 s that starts by itself needs a pause or its own volume (WCAG 1.4.2) **[V]**. Browsers block audible autoplay before a press **[V]**.

## 2. The brief, in numbers

Read the brand definition first, if there is one. Then turn every mood word into numbers, because a model misses "calm":

| Word | Numbers that carry it |
|---|---|
| calm | 55 to 80 BPM or no beat; energy above 5 kHz at least 8 dB under the energetic theme; no 100 ms hit more than 7 dB over its surroundings; −20 LUFS against −18 |
| driving | 100 to 130 BPM; the bass absent, then landing on a named bar |
| dark | minor key, a low drone or sub; little above 5 kHz |
| busy or bright | name the limit: share of energy at 2 to 5 kHz |

- Say which sections may be quiet. The loudness range depends on how long the quiet parts last.
- A tempo and a sample count can disagree: say which wins. At 48 kHz pick a tempo whose sixteenth is a whole number of samples (90, 96, 100, 112.5, 120), and a loop of whole bars.
- **Several themes must differ in beat, not only in mood.** Give each its own metre, tempo and lead instrument, or listeners call them "too similar".

## 3. Rounds

- Four to eight candidates in a round, each a different direction, each with a plain name and one line on what is different. Set them to the same loudness, or the loudest wins.
- Keep every picked or "also good" render at once, with its seed, settings and prompt.
- Repeat the feedback back in one line before the next render. "Too much piano" changes one voice; "start over" changes the genre. A later instruction replaces an earlier one.
- Numbers can rank candidates. They cannot tell whether the tune is good. Say so.

## 4. A model render, or a score in code

| | Model render | Score in code |
|---|---|---|
| Good at | rich sound, speed, many directions | exact loops, exact bass landings, one value to change |
| Weak at | exact tempo, loops, doing one named thing | bowed strings; needs a polish pass |
| Ownership | weakest | better: no third party's audio, but still not human authorship when an AI wrote the notes |

A route that worked: explore with the model, pick a style, then write an original score in that style in code and measure it against the pick. Never copy the render's tune.

- **Score in code.** Settings first, then one marked block for the motif. Render a circle of exactly the loop's length: tails wrap to the front, filters and reverb are circular, every drone makes a whole number of cycles. The seam then needs no crossfade.
- **Making a model render loop.** Find the tempo in three bands (bass, middle, hats). When 60, 90, 120 and 180 all peak, they are fractions of one tempo. Cut a whole number of bars, take the join whose band levels agree best, and crossfade one bar at equal power.

## 5. Measure against the pick

Level, true peak and seam: `python scripts/audio_post.py measure <file> --category music --loop --target-lufs -19 --tolerance 1`. Not `mix`, whose targets are a game's. The checks below have no script here. Compute them with your own code and show the method, or mark them NOT-RUN. Compare with the render the user picked, never with an ideal.

1. Energy by band (under 60, 60 to 250, 250 to 800, 800 to 2k, 2k to 5k, above 5k Hz).
2. The melody against its bed, in the melody's own band.
3. Each section's level.
4. The seam against the piece's other bar lines: a join on a downbeat is as abrupt as any downbeat. Check the decoded lossy file too.
5. Stereo under 150 Hz near mono; loss in the mono sum under 1.5 dB.

## 6. Short cuts, and levels by venue

From one hook: a 3 s logo, a 1 s tick, 6 s and 15 s stings, 30 s and 60 s edits, the loop, stems. The lengths are custom, not a standard. Cut on bar lines and end on a written last chord: a fade is not an ending. For the web, deliver Opus in Ogg and AAC in MP4, never MP3 for a loop.

| Venue | Level | Status |
|---|---|---|
| Web bed | −20 to −18 LUFS, with the visitor in control | our choice |
| Video and social | −14 LUFS, true peak at most −1 dBTP | Spotify **[V]**; YouTube, Instagram and TikTok **[S]**, they publish no figure |
| Steam trailer | no loudness figure; stereo AAC; the first seconds must work muted | **[V]** |
| Podcast | about −16 LUFS | **[S]** |

Keep a 24-bit master with at least 3 dB of true-peak headroom and no limiter, and cut the others from it.

## 7. Who owns it, and what to disclose

Not legal advice. Say the limits before the user picks, not after.

- US: prompts and direction alone are not authorship. What a person wrote and can still be heard in the result is that person's **[V]** (Copyright Office, report part 2, 2025-01-29). A score an AI wrote is not human authorship either.
- An open licence on the weights (Apache-2.0, MIT) lets you use the model. Its text says nothing about the output **[V]**.
- What strengthens a claim, best first: the user writes or changes the melody; arranges the sections; logs each choice with its date; plays a part.
- Keep a record: the direction in order, who made each choice, model and version, seeds, tools, and what was never compared with existing music.
- Disclose where a platform asks: YouTube when the music is the main thing **[V]**, Steam's content survey **[V]**, itch.io **[S]**. Write the line before the launch.

## 8. Checks before it ships

- [ ] Instrumental, off by default, stops with one press
- [ ] Each theme has its own metre and tempo
- [ ] Every file measured against the pick; level, true peak and seam inside the limits
- [ ] Opus and AAC both play; the loop ran three times
- [ ] The user listened; what no one has heard is named
- [ ] Ownership record and disclosure lines written

## 9. Music for a trailer or short film

- Write the cue sheet first: time, picture, what the sound does.
- One continuous piece, never joined loops. No silence longer than a beat unless the cue sheet asks for it.
- Measure the music and effects stems apart with `measure`. Report momentary max minus integrated for each, and effects minus music. Sounds that fire together count as one event.
