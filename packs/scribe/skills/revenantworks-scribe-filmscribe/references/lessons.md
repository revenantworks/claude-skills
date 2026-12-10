# Lessons from America in Maps, Part One (2026-12-10)

## Owner feedback, in the order it came

1. "I don't hear anything." The first cut was silent because it assumed a voice-over would be added later. Ship with sound: narration plus a score.
2. The owner's site mark goes in the bottom-right corner (`MARK` in the engine).
3. Add background music.
4. Make sure the narration is in it.
5. Make the theme brighter and match the Age of Discovery. A parchment chart worked. Then: use the owner's own theme, and support both light and dark.
6. "Leif Eric...son" sounded off, and so did "1492" and Cabot. "All the proper names need to sound more human." Speed the names up slightly.
7. The animation stuttered during playback.
8. As the timeline progresses, show who owns what land with zone lines.
9. The player must fill the whole page, like the Trafalgar film page, at that quality.
10. Give the intro screen cool cover art.

## What fixed each one

- **Voice:** Kokoro `af_heart` at speed 1.0, synthesized sentence by sentence. Gaps are 0.45 s after a full stop and 0.28 s after a colon. Each clip is trimmed below 0.01 amplitude.
- **Names:** an IPA table swapped into the phonemes. Drop secondary stress (ˌ), use `də` for "de", and `wˈɑːn` for "Juan". "Leif" is "Leaf". Years are written as words without hyphens ("fourteen ninety two"). The hyphen in "ninety-two" ran the syllables together.
- **Music:** five-note string chords on a 7.5-second cycle, built additively, plus a low drone, timpani at scene starts and an eighth-note ostinato in battle stretches. Reverb is an exponential noise tail. Base gain is 0.22, ducked by 70 % under the voice (about 13 dB below the narration).
- **Stutter:** the page stroked the coastline 7 times per frame and snapped the clock to `audio.currentTime`, which updates coarsely. The fix: one `Path2D` per layer per frame, the clock following the audio by rate (see Clock and sound in the last section; the first fix, a 0.08 ease with a two-way snap at 0.35 s, still stepped backwards), and the device pixel ratio capped at 1.5.
- **Claims:** a `CLAIMS` layer drawn under the scene items. Each claim fades in at `from` and out at `to`. Labels show only below zoom 3.6. Native nations go in first, so European claims read as laid over existing nations.
- **Full-screen page:** the canvas fills the viewport. The virtual height is fixed at 1080 and the width follows the aspect ratio. A fit factor KF = clamp((w/h)/(16/9), 0.42, 1.15) scales the map. The HUD is HTML on the page and is drawn into the canvas only in export mode (`#export`, `#exportdark`).
- **Cover:** every sea route drawn complete, land routes faded, all claims, and a large gold rose with rhumb lines, on a slow camera drift. The HUD stays hidden until Begin. Audio playback needs that click.

## Stills checklist (run before any full render)

- The date at top left and the key at top right overlap nothing.
- No site label overlaps another site label, a unit label or a zone label.
- Ocean labels sit clear of landfall labels.
- Battle close-ups (zoom 60 to 100) keep units 0.05 to 0.15 degrees apart, with labels above for the unit closest to the clash.
- Hi-res coast boxes show no straight seam lines.
- The cover and one mid-film frame look right in both themes. A phone portrait frame is readable.

## Cost and order

- Every change to frames after the render starts throws the render away. This happened three times. Settle the theme, brand mark, voice and timing first.
- Voice: about 0.8x real time on 2 cores (roughly 10 minutes for an 11-minute film). The score takes about 1.5 minutes. Rendering takes about 190 ms per 1080p frame per worker.
- Two render workers is the most that fits on 2 cores. More just competes for CPU.

# Lessons from Origins, Episode One (3D route, 2026-12-10)

## Owner feedback, in the order it came

1. Start as a slide deck in the style of Cosmos, "Michael Bay quality". Then make it a website like America in Maps.
2. Add narration and music, and the owner's house theme.
3. The voice must sound human, female, the top-rated one, and handle proper names.
4. The player must be the whole page, like the Trafalgar film. "This is the quality we are looking for."
5. "The voice is horrible": browser speech was replaced with recorded Kokoro `af_heart`.
6. Give the new title screen cool cover art.
7. Research the best AI-made films and make this one match them and own a niche.

## What fixed each one

- **Whole-page film:** a slide-style page with an embedded player was the wrong shape. The film is the page: full-bleed canvas, HUD over it, a title screen that fades out on Begin. See `three.md`.
- **Voice:** recorded per sentence with Kokoro (grades: `af_heart` A, `af_bella` A-). Speed 0.9 suits a documentary. Never ship `speechSynthesis`.
- **Cover art:** the film's own strongest frame (the fireball just after the bang), live and slowly breathing behind the title. No separate image needed.
- **Quality bar:** bloom, ACES, grain, vignette, a fade at each cut, a flash and camera shake only on the two or three biggest beats.
- **Parity and niche:** the research (AI demos, Explore gallery, 100,000 Stars, the JHU universe map, Neal.fun, web.dev motion rules) gave the checklist in `three.md`. The niche is pause-and-explore plus a personal end card.

## Two threads, one kit

Two chats asked for the same kit on the same night. Check the skills list and the other chats before making a new skill; extend the one that exists.

# Lessons from Origins, the interactive round (2026-12-10)

## Owner feedback, in the order it came

1. Find any gaps before release, then run one last adversarial pass and fix what it finds.
2. Add points where the viewer can pause, touch an object in the film and learn more. Make it "fully interactive".
3. Make the cover an animated SVG or other animation instead of a still.
4. At the start, show the film's title, then darken and show the next five films (locked) and a row of notable stories, events, myths and theories from the era, marked Coming soon. Pick a simple name for the row.
5. Link the end of the film to the next one, as a placeholder until it exists.
6. Put every lesson into this skill.

## What fixed each one

- **Interactive points:** hotspots and an info card, see `three.md` items 15 and 16. Sliders only where the answer is a real formula (calendar date, Hubble's law, CMB temperature), so nothing is invented.
- **Animated cover:** the live WebGL cover stays; an SVG one sits behind it for the no-WebGL case and for the first frames.
- **Shelf:** the row is called Side stories. Each entry carries an `href` field, so a later film plugs in by setting one string.
- **Adversarial pass:** one read-only reviewer, briefed on interaction, phone layout, reduced motion, races, accessibility and facts, found 15 problems. The worst: music in a hidden tab, a hotspot behind the camera, Space restarting a chapter after the menu closed, and the cover's top unreachable on short phones. Run this pass on every round, not only the first.

# Lessons from Origins, the pacing round (2026-12-10)

## Owner feedback, in the order it came

1. Compare the timing with other documentaries on the same subject and refine it to be as enjoyable as possible.
2. Add hotspots that ask the viewer to act: win this, which way would you go, explore, discover.
3. Don't linger. A run of "this is this person, they go here" drags; summarize two or three at a time.
4. Engage young people and history buffs. Bring up little-known true things about the era.
5. Then build through the night and decide without asking.
6. Hotspots should not stop the film. Let them pop up at the sides, stay a while and fade; a tap brings the viewer back to the moment to interact. Labels were landing on top of each other.
7. Plan the whole series to a fixed end point: the young Earth and its first microbes next, animals leaving the water later, and stop at the Copper Age. Cut it into slices and list every one as Coming soon.
8. On a phone, every touch to look around paused or restarted the film; make pause a double tap. The "close your eyes" opening was washed out and bright; start it black and let the light come in later. Then a full visual and dataviz pass: crisp, clean, cosmic.
9. The narration needs another pass: more human, more fluid, each step flowing into the next, smooth and silky. The narrator too.
10. The side cards still overlapped each other at times; give each a set place. And start every scene zoomed all the way out, then let the auto zoom and movement run, so the viewer gets the full picture first.
11. Still not fixed: on a phone, a name caption (Henrietta Leavitt) sat on the chapter title's subtitle. Check every pop-up of that kind, and keep the interaction cards off them too.

## What fixed each one

- **Timing:** a research pass on explainer channels and long documentaries set the target (see `three.md`, Pacing). The script lost 17% of its words; the film runs 6:15.
- **Act, don't watch:** six challenge cards with checkable answers (`three.md` item 21) and one more slider, each answer worked from a number the card states.
- **No lingering:** four discoverers became one detective montage; the theory fight became one scene with two stories; the evidence moved after the forge as the payoff.
- **Little-known stories:** a wage of 30 cents an hour, an insult from Einstein, a name coined on the radio, an April Fools' paper, a notebook line, pigeon droppings. Each one was fetched from a source before it went in.
- **Side cards and labels:** hotspots moved off the picture into side cards that hold 10 seconds and fade; a tap rewinds to the card's moment and pauses. A per-frame pass keeps labels apart and hides the least important when there is no room (`three.md` items 15, 16 and 23).
- **The whole series:** nine episodes, each one era: the beginning; stardust and the young Earth; the breath of life; out of the water; the age of reptiles; rise of the mammals; the human story; the first farmers; the Copper Age. Episode two's title moved to the end screen, the next-episode card and the narration that points to it, re-recorded. When the series changes, update all of them at once: `SERIES`, the end screen, the next scene's card and line, and any card that names an episode by number.
- **Touch:** drag and pinch now look around while the film plays; one tap shows the controls, two play or pause (`three.md` item 8).
- **Washed out:** the void colour was lifted to a teal grey by the tone curve, grain sat on black, and the pre-bang seed added thousands of bright points. A near-black void, brightness-scaled grain, a dimmer static overlay and a seed that appears only at its line fixed it (`three.md` item 25).
- **Charts:** each slider got a live line chart built to the dataviz rules (`three.md` item 24).
- **Flow:** the script was rewritten as one spoken piece: every scene opens by picking up the last one, contractions, fewer fragments, the same caption anchors kept so the visuals still land. The voice became a 70/30 `af_heart` and `af_bella` blend at 0.92 with fades, gaps that follow the punctuation and a light de-ess and compression (`voice.md`). The film runs 6:39.
- **Card spots:** cards shared a running slot counter, so a card moved when another faded and two could meet. Each card now keeps one fixed spot, a phone gives each its own row, and labels move off the cards (`three.md` items 15 and 23).
- **Captions on the title:** labels avoided each other and the cards but not the HUD. The chapter title block, tools and caption line are now obstacles too; a name caption drops below the title, and on a phone the cards start below a band kept for it (`three.md` item 23). Check a fix like this at phone width with the longest chapter subtitle, not only with the cards.
- **Wide opening:** every scene but the black open starts at 2.6 times the camera distance and eases in over 5 seconds (`three.md` item 26).
- **No questions overnight:** every call was made by the recommendation rule and written in the morning report, so the owner can undo any one of them.

## Round two, the same night (map route, 1.1.0)

| Feedback | Fix |
|---|---|
| Make it interactive | `STOPS` pause the film; tap a marker or a territory for an `INFO` card; drag and zoom while paused |
| Too slow, "this person went here" over and over | Group two or three explorers per chapter, open each chapter on a hook, cut chapters to 20 to 45 seconds; 17 chapters became 14 and 10:40 became about 8 minutes |
| Make it fun for young viewers and history buffs | "What would you do?" choice stops (pick an option, see what happened), plus little-known facts in the narration |
| Captions on by default | Start with captions off; the toggle stays |
| Cover too big on a phone | Size the cover rose to the screen width, widen the camera, shorten the intro copy on phones |
| Card title cut off on a phone | Fit canvas titles and subtitles to `VW * 0.9`, never a fixed 1640 |
| Dark and a black ring on a phone | Vignette radii from `min(VW,VH)` and `max(VW,VH)`, not VH and VW; start in light, with a Dark/Light toggle remembered per viewer |
| Tools over the date on a phone | Move the date block down on narrow screens; smaller tool buttons |

## Writing for engagement

- Open each chapter on a hook: a surprise, a myth to break, or a stake ("England's first colony vanished").
- Group explorers who share a story (rival crowns, the far west, the footholds), two or three per chapter.
- One little-known fact per chapter beats a list of dates. Examples that worked: the Fountain of
  Youth story was attached after the explorer's death; "America" was named by a mapmaker in
  1507; three crowns all hired Italians; a man from Morocco among the first known to cross the
  continent; sails sewn from shirts; St. Augustine 42 years before Jamestown.
- Choices: two or three options, each answer true to the record, with the real outcome and why it
  mattered. Put the stop just before the moment the narration resolves.
- Hedge what is debated, in the narration and in the answer text.
- When two chapters merge into one, fade the first half's items (`e` just before the split) so
  the second half is not drawn over old labels.
- A seek that jumps past a stop does not trigger it; stops fire only while the film plays through them.

## Sound

- Voice: per sentence, so caption times are exact. Blend, speed, fades and gaps: `voice.md` (0.28 s after a colon).
- Score: base gain 0.22, ducked by 70 % under the voice (about 13 dB below narration).
- Effects come from the film's own cues (`timeline.json` events): surf under sea routes, wind
  under storms, crackle under fire, steel and shot under battles. They duck with the score.
- Loudness: -14 LUFS for the video, -16 LUFS MP3 for the page.

## Film page

- Audio needs a click: the cover's Begin button starts it.
- The HUD is HTML on the page and drawn into the canvas only for export (`#export`, `#exportdark`).
- Stops: put the stop panel where it cannot cover the markers (left on desktop, above the
  captions on phones). A panel in the middle of the screen blocked the tap on the marker under it.
- Hit testing: markers within 48 virtual px, then claims by polygon; a click that moved more
  than 6 px is a drag, not a tap.
- At the end, return to the cover with "Watch again".
- Reduced motion: freeze the cover and the rose.

## Render

- `render(t)` is deterministic; 20 frames per call, JPEG 0.92, piped to ffmpeg.
- Two workers fit 2 cores. Anything else heavy (Playwright tests, voice, builds) on the same
  machine slows the render to a third of its speed. Run checks before or after, not during.
- Write each scene to a temporary name; rename on ffmpeg exit 0.
- `npm i` in a folder with no `package.json` prunes packages installed by hand; ship
  `package.json` with the scripts.

## Repo and tooling

- Ship a `package.json` with the scripts; ship a stdlib test for the scripts (`scripts/test_filmscribe.py`).
- A repo's instruction files (`CLAUDE.md`) are the owner's to edit; leave their counts to the owner and say so in the PR.
- Mod test steps that need hooks fail on hosts that turn hooks off; that is the host, not the change.

## Adversary pass (before release)

- Every number and date in the narration and cards traced to a source; debated sites hedged.
- Pronunciations checked by reading the IPA; the owner's ear is the last check.
- Keyboard: space, arrows, brackets, Escape. Captions toggle. Script panel copies the narration.
- No real person's likeness, no brand in a public kit, no personal path in any file.

## Round three: labels and interactive points

| Feedback | Fix |
|---|---|
| Names crowd each other on the map | A label queue: every label offers candidate spots, sorted by priority (battle sites and big sites, then sites, then text, then zone, then claim labels); the first spot that collides with nothing placed wins; low-priority labels that fit nowhere are dropped; HUD regions are reserved first |
| Interactive points should not stop the film | A side prompt slides in at the point, stays about ten seconds and fades; tapping it rewinds to the point, pauses and opens the explore or choice panel; gold dots on the timeline jump to every point |

## Round four: touch and the 3D look

| Feedback | Fix |
|---|---|
| On a phone every touch to look around paused the film | One tap shows controls or reads a marker; a double tap (two taps within 400 ms and 48 px) plays or pauses. Test it with both taps in one `evaluate`: a busy headless page spaces separate calls by a second |
| 3D colours washed out and too bright | Near-black void; bloom threshold about 0.85 and the bright pass clamped at 5, so one hot cluster cannot flood the frame; bloom 0.8; tighter point falloff; a point bigger than 12 px loses alpha as it grows, so near particles stay crisp |
| Dense scenes (fusion, fog, evidence) read as a milky wall | A per-scene exposure table scales particle alpha; a scene-level `fx.exp` dims the tone map until its reveal; a fog is a faint haze plus fine twinkling sparks over a near-black ground, not a bright background |
| The bang whited out the screen | Lower heat boost, alpha that ramps in over four seconds, a short dim flash, and exposure that climbs back over six seconds |
| Labels hard to read and crowding on a phone | A dark backdrop on world labels; labels kept above the caption band and off the hotspot cards; on a narrow screen each hotspot card gets its own row |
| Two sessions edited the same film page | Read the live version before publishing; on a conflict, diff it against the copy you started from and layer your changes on the live one, never over it |

## Round five: a second map film brought to the 3D film's level

A map film built before the 3D work was rebuilt on its lessons, then reviewed, checked against the
colour rules and code-reviewed. What the review found, and what now holds for every film page:

**Clock and sound**

- One narration file per scene, played on its own element, over a music bed rendered without the
  voice in it. The page can then mute either one, and a seek never waits on one long file.
- The film clock follows the narration by rate, between 0.9 and 1.1 times, and steps forward only when
  the voice is more than 0.35 s ahead. It never steps backwards: a backward step replays a word and
  reads as a stutter. Seek the audio only on a real jump (a seek, a new scene, a gap over 2 s); a
  `resync` flag set by seek and scene start does that, so the loop never fights a slow `currentTime`.
- A pause the page did not make (a call, headphones out, the OS) pauses the film. Mark the page's
  own pauses so the listener can tell them apart, and ignore the pause that comes with `ended`.
- Hiding the tab pauses the film.

**Touch, keys and focus**

- `touch-action:none` on the canvas, or a phone scrolls and zooms the page instead of the map.
- Keys pass through when Ctrl, Cmd or Alt is held (copy, find, zoom keep working).
- Pinch, then lift one finger: carry on as a drag from the finger left down. Ignore right and middle
  mouse buttons.
- A card or quiz returns focus to the control that opened it when it closes; an answered quiz moves
  focus to Continue. Escape at a stop skips it.

**Stops worth stopping for**

- Three kinds: a quiz (one right answer, marked right or wrong), a choice ("What would you do?",
  then what happened) and an open stop (explore, no answer). Keep a score of quizzes and choices and
  show it at the end. A second viewing does not stop again unless asked.
- Hide the side cards while a stop panel is up: on a phone they covered Continue.
- Put the gold stop dots on their scene's tick, measured from the tick's own position, and place them
  again on resize; a dot placed by total time drifts off its chapter.

**Screen readers**

- The caption line is `aria-live` only while the voice is off; with the voice on it read every line twice.
- The stop's result line is `aria-live="polite"`, the canvas has `role="img"` and a label, and the
  current chapter tick has `aria-current="step"`. A shelf of episode cards is a list of list items;
  a locked card says "coming soon" in its label.

**Speed**

- Set the device pixel ratio from measured draw time (the median of 60 frames): step down past 16 ms,
  step back up under 6 ms after 8 s. A fixed cap guesses. (Replaced in round six: keep the ratio and thin the map's detail instead.)
- While paused, redraw at most 30 times a second, and not at all with reduced motion.

**Build and data**

- Open every text file with `encoding='utf-8'`. The narration holds accented names, and Windows
  defaults to another code page.
- Split narration with `(?:St\.|Mt\.|Dr\.|\d\.\d|[^.!?:])+(?:[.!?:]+|$)` and keep non-empty parts. The
  old `[^.!?:]+[.!?:]+` broke at "St." and dropped any words after the last full stop.
- Name each voice file by scene position, record the scene id beside it, and stop the build if a
  scene moved: a reordered script otherwise plays the wrong narration under the right map.
- Build the export's sound events from the same list the page uses, so the video and page agree.
- In data inlined into a `<script>`, escape every `<` as `\u003c`, not only `</`.
- Theme: follow the system unless the viewer picked one; store only a pick.
- Measure the HTML controls and reserve their boxes before placing map labels; skip a control that
  is hidden (opacity under 0.05), or labels dodge empty space.
- A chart's thin start bar failed the colour check at 1.3:1 against its surface. An outline in the
  secondary ink fixed it (5.8:1 light, 7.7:1 dark) without darkening the fill.

## Round six: smooth playback and the controls (map route, 1.5.0)

The owner watched the rebuilt map film and found it choppy, and its controls and cards plainer than
the 3D film's. The page was measured headless with a counting canvas before anything changed.

**Smooth playback**

- The stutter was the base map. Every frame reprojected the whole world's coastline through
  `d3.geoPath` to an SVG string, parsed it back into a `Path2D`, and resampled it at precision 0.4:
  22 to 37 ms a frame on the counting canvas, before anything else was drawn.
- Keep the land at five levels of detail (Douglas-Peucker at 0, 0.02, 0.05, 0.12 and 0.3 degrees),
  each polygon with its longitude arc and latitude box. A frame takes only the polygons in view and
  the coarsest level that stays under a pixel (1 px for the fill, 3 px for the ripple strokes, which
  hide the difference). The template's `landFor(px)` and `lodFor(px)` do this.
- Build paths straight into a `Path2D` through a twin projection with `precision(0)`: no string, no
  resampling. Densify anything drawn from a few corners (boxes every 0.25 degrees) so it still bends
  with the projection, and give the graticule `precision(1)`.
- Cache the frame's paths while the camera holds (key: rotation, scale, translation, canvas width).
  A held frame dropped to about 2 ms. Cache the inset map's land the same way.
- Moving frames fell from about 35 ms to 7 to 16 ms on the counting canvas. A real browser is faster
  than that harness, so read the numbers as a ratio, not as frame times.
- Never resize the canvas to adapt to slow frames: every resize clears the canvas, drops caches and
  shows as a jump. This replaces round five's pixel-ratio steps. When the median frame stays over
  14 ms, thin the map's detail one step instead (pixel tolerance 1 to 1.6 to 2.5), and keep the
  pixel ratio fixed at 1.5.

**Controls and cards, the 3D film's pattern on the map route**

- Round 44 px glass icon buttons (blur behind, a faint rim, the accent on hover) with SVG stroke
  icons. An off state dims the button and draws a slash; a music button shows small level bars that
  stop when the music or the film stops. Text buttons in a toolbar read as a form, not a film.
- One primary action per card, drawn as a filled pill with a play mark (Begin, Resume, Continue);
  secondary actions are plain text buttons.
- Cards slide in at a fixed edge, never at the pointer: a question on the left, a place's story on
  the right, a bottom sheet on a phone. A card placed at the pointer covered the place it described
  and jumped around between taps.
- Places with a story show as pills with a ringed marker that pings, in the place's own colour.
- A thin progress line along the bottom edge that seeks on click, scaled with a transform. Chapter
  ticks light as they pass; the current one glows.
- Chapters and the script share one full-screen sheet that rises from the bottom: a chapter list
  that seeks, and the script beside it.
- The date and the chapter title rise in (opacity, 10 px, blur) once per chapter, by toggling a class.
- Write to the page only when a shown value changes (the time string, the progress at 0.04%
  steps): a style write every frame costs a layout pass on a phone.

**Questions that wait for the viewer**

- A question does not stop the film by default. It shows as a side card when the film reaches it,
  holds 10 seconds while playing (any time while paused) and fades if nobody opens it. Opening it
  rewinds to its moment, pauses and shows the question. The owner asked for the 3D film's challenge
  cards on the map route too.
- One toggle, "Questions stop the film", off by default and remembered on the device, brings back
  the pause at each unanswered question for viewers who want it.
- List every question in the chapters sheet: its kind, chapter, time and how it went this visit
  (right, not quite, answered, not tried), each one opening its stop, with a switch that mirrors the
  toolbar toggle. A seek into a question's 10 seconds shows its card again.
- Let `visibility` wait for the opacity transition (`transition: opacity .9s, visibility .9s`). A
  card that drops `visibility` at once vanishes instead of fading.

**Narration and phones**

- Measure the voice before you judge it by ear. Synthesise each unit, find every silence inside it and
  print its length with the words around it. The rebuilt film had 101 pauses inside sentences, up to
  0.54 s and 0.35 s on average, as long as the 0.4 s gap between sentences. Each one came after a
  comma. After `tighten()` the longest is 0.27 s, the film ran 14 s shorter and the sentence gaps
  stayed as they were.
- Fix the script too: a comma the sense does not need is a pause the voice will take.
- A layout pass without a browser still catches overlaps if you work through each size by its CSS:
  small and large phones in both orientations, tablet and desktop. The rebuilt film had four. On a
  landscape phone the legend under the toolbar covered the side pills. A centred card on a short
  screen reached down into the caption buttons, which painted over it. A phone's bottom sheet sat
  under the same buttons. A long caption (four or five lines at 390 px) ran into side pills fixed
  236 px above the bottom.
- So: cards take a z-index above the caption block. A phone hides the caption buttons while a card is
  open. The side pills sit 12 px above the caption block's measured top, written only when a caption
  changes or the window resizes. A screen under 520 px tall drops the legend and lifts the clock.

**Second voice pass and the shelf (owner flags, same day)**

- The owner flagged ten lines by ear after the pauses were fixed: four were wrong sounds (Verrazzano,
  de Soto, Grand Canyon, Santa Fe), four were colon splits or a missing pause, and two were lines that
  read badly or said too little ("Spanish cavalry won the day" with no how). A phoneme dump of every
  unit found the same sounds and one more (Spaniards). Do that dump first, then send the film.
- Keep each scene's unit count when you reword: map times and question stops are tied to caption
  units by index, so turn a colon pair into two full sentences, never one.
- Prefer the plain description to a period label the viewer may not know: "famine and disease killed
  most of them" says what "the Starving Time" names.
- Shelf cards need one drawn emblem each (a compass, a cabin, a cannon, a longship), centred on a
  small disc. A generated map sketch per card reads as the same picture eight times.
