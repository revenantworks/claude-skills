# Brand and website music

Loaded for a theme for a brand, a site or a channel, its short cuts, who owns it, and music for a trailer or short film. A game's own music stays in `palette-and-lists.md`.

Last verified: 2026-12-16. Tags: **[V]** read on the source page, **[S]** seen in a search summary only, **[M]** measured or learned in one real run (a small studio's site theme, thirteen rounds in a day). Re-check the venue rows and the rights section on a 90-day cadence.

## Contents

1. Should the site have music at all
2. The brief: from the brand, in numbers
3. Rounds: how to reach a pick fast
4. Two routes: a model, or a score in code
5. Measure, against the pick
6. The player on the page
7. The kit, and levels by venue
8. Who owns it, and what to disclose
9. Checks before it ships
10. Music for a trailer or short film

## 1. Should the site have music at all

- No accepted practice says which kinds of music a site should carry, or how many. Say so when asked; do not invent a standard.
- Lyrics cost a little reading comprehension (d about -0.35); instrumental music costs close to nothing **[S]** (Vasilev and others, 2018, 36 studies). So: instrumental on any page with text.
- Faster music raised arousal in lab shopping studies **[S]**; a field test in a real online shop found no effect of genre, tempo or loudness on sales **[S]**. Never promise a conversion gain.
- Off by default, one labelled control, easy to stop. Audio over 3 s that starts by itself needs a pause or its own volume (WCAG 1.4.2) **[V]**; browsers block audible autoplay before a gesture **[V]**.

## 2. The brief: from the brand, in numbers

Read the brand definition first (brandscribe's, when one exists): voice words, what the mark does, what is banned. Then turn every mood word into a number, because a model and a script both miss "calm" **[M]**:

| Word | Numbers that carry it |
|---|---|
| calm | 55 to 80 BPM or no beat; energy above 5 kHz at least 8 dB under the energetic theme; no 100 ms hit more than 7 dB over its surroundings; a quieter level (-20 LUFS against -18) |
| driving | 100 to 130 BPM; the bass absent, then landing on a named bar |
| dark | minor key, a low drone or sub; little above 5 kHz |
| busy or bright | name the limit: share of energy at 2 to 5 kHz |

- State which sections may be quiet: the loudness range is set by how long the quiet parts last.
- A tempo and a sample count in one brief can disagree: say which wins. At 48 kHz pick a tempo whose sixteenth is a whole number of samples (90, 96, 100, 112.5, 120), and a loop of whole bars.
- **A set of themes must differ in beat, not only in mood.** Renders of one track in other moods, and new tracks at one tempo and metre, were all heard as "too similar". Give each theme its own metre (four, three, five), tempo, and lead instrument **[M]**.

## 3. Rounds: how to reach a pick fast

- Four to eight candidates in one round, each a different direction. One page, newest round first, each with a plain name and one line on what is different. Loudness-match every file, or the loudest wins.
- The page needs a bar that can be dragged. A host that answers no range requests makes a plain `<audio>` unable to seek: fetch the file whole, decode it, play it from memory **[M]**.
- Keep every picked or "also good" render at once, outside scratch, with its seed, graph and tags.
- Feedback is about what to change, not only what failed. "Too much piano" changes one voice; "back to the drawing board" changes the genre. Repeat the reading back in one line before rendering.
- A later instruction replaces an earlier one. Do not carry a banned instrument forward after the user has lifted the ban.
- Rank by numbers and say what numbers cannot tell: whether the tune is good, and whether it sticks.

## 4. Two routes: a model, or a score in code

| | Model render | Score in code |
|---|---|---|
| Good at | rich sound, speed (about a minute a take), many directions | exact loops, exact bass landings, one value to change, the same file every time |
| Weak at | exact tempo, loops, doing one named thing | bowed strings (a synthesised violin was judged horrible); needs a polish pass |
| Ownership | weakest | better: no third party's audio; still not human authorship when an AI wrote the notes |

The route that worked: explore with the model, pick a style, then write an original score in that style in code and measure it against the pick. Never transcribe the render: a hook a model invented stays a model's.

**Score in code.** One readable score file: settings first (tempo, key, section order, amounts), one marked motif block with a line for each note, three motif versions over one harmony. The render is a circle of exactly the loop's length: tails wrap to the front, filters and reverb are circular, and every drone and slow movement makes a whole number of cycles. The seam then needs no crossfade.

**A model render made to loop.** Find the tempo in three bands (bass, middle, hats). When 60, 90, 120 and 180 all peak, they are fractions of one tempo, not choices. Cut a whole number of bars, try the start points, take the join whose band levels agree best, and crossfade one bar at equal power.

## 5. Measure, against the pick

Level, true peak and seam: `python scripts/audio_post.py measure <file> --category music --loop --target-lufs -19 --tolerance 1`, never `mix` (its targets are a game's). Items 1, 2, 4, 6 and the bar-line comparison have no script here: compute them with the code tool and show the method, or mark them NOT-RUN.

Compare with the render the user picked, never with an ideal:

1. Energy by band (under 60, 60 to 250, 250 to 800, 800 to 2k, 2k to 5k, above 5k Hz). The two largest faults found this way: a held organ chord masking the tune (37 % of the energy at 250 to 800 Hz against 9 %), and a drone left out (88 % of the pick sat under 60 Hz, the copy had none).
2. Melody against its bed, in the melody's own band, for the first second of each note.
3. Each section's level. Solving the master gain lifts everything outside the groove: a fall-away can end up as loud as the groove.
4. Bass landing: level under 200 Hz for each bar, before and after.
5. The seam: compare the join with the piece's other bar lines, not with every point. A join on a downbeat is as abrupt as any downbeat. Check the decoded lossy file too: the codec adds its own.
6. Stereo under 150 Hz near mono; loss in the mono sum under 1.5 dB.

## 6. The player on the page

- Opus in Ogg and AAC in MP4, chosen by `canPlayType`; never MP3 for a loop. Decode into a buffer and loop the buffer: `<audio loop>` leaves a gap.
- Make or resume the audio context inside the press. Fetch nothing before it. Hold one decoded track, not all of them (about 40 MB each).
- Keep a plain-element fallback for a browser without Web Audio or with `fetch` blocked.
- Several themes: the control starts the default and shows the list; a finger has no hover, so a tap must bring the list back before the next tap turns the music off. Test a change of theme followed at once by off and on.
- **Automated browser checks that play audio come out of the user's speakers.** Launch Chromium with `--mute-audio`; headless WebKit has no such switch, so override the element's volume and route Web Audio through a zero gain. Add a test that fails on any unmuted launch.

## 7. The kit, and levels by venue

From one hook: a 3 s logo (the first three notes, then home), a 1 s tick, 6 s and 15 s stings, 30 s and 60 s edits, the loop, stems. The lengths are custom, not a standard. Cut on bar lines and end on a written last chord that rings out; a fade is not an ending.

| Venue | Level | Status |
|---|---|---|
| Web bed | -20 to -18 LUFS, with the visitor in control | house rule |
| Video and social | -14 LUFS, true peak at most -1 dBTP | Spotify **[V]**; YouTube, Instagram and TikTok **[S]**, they publish no figure |
| Steam trailer | no loudness figure; stereo AAC; the first seconds must work muted | **[V]** |
| Podcast | about -16 LUFS | **[S]** |

Keep a 24-bit master with at least 3 dB of true-peak headroom and no limiter, and cut the others from it.

## 8. Who owns it, and what to disclose

Not legal advice. Say the limits before the user picks, not after.

- US: prompts and direction alone are not authorship; what a person wrote and can still be heard in the result is that person's **[V]** (Copyright Office, report part 2, 2025-01-29). A score an AI wrote is not human authorship either.
- An open licence on the weights (Apache-2.0, MIT) lets you use the model. Its text says nothing about the output **[V]**.
- What strengthens a claim, best first: the user writes or changes the melody; arranges the sections; logs each choice with its date; plays a part in. Do not send a human melody back through a heavy model pass.
- Keep a record in the repo: the direction in order, each choice and who made it, model and version, seeds, tools, and what was never compared with existing music. Commit the score: the history is the evidence.
- Disclose where a platform asks: YouTube when the music is the main thing **[V]**, Steam's content survey names sound **[V]**, itch.io has a field **[S]**. Write the line before the launch. Upload unlisted first and read the claims page.

## 9. Checks before it ships

- [ ] Instrumental, off by default, stops with one press, nothing fetched before it
- [ ] Each theme has its own metre and tempo
- [ ] Every file measured against the pick; level, true peak and seam inside the limits
- [ ] Opus and AAC both play; the loop ran three times
- [ ] The user listened; what no one has heard is named
- [ ] Ownership record and disclosure lines written

## 10. Music for a trailer or short film

- Write the cue sheet first: time, picture, what the sound does.
- One continuous piece, never joined loops. No silence longer than a beat unless the cue sheet asks for it.
- Measure the music and effects stems apart with `measure`. Report two figures: momentary max minus integrated for each stem, and effects minus music. Sounds that fire together count as one event.
- These checks suit a trailer, not a whole game session.
