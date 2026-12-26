# Film rules

Current rules only, by topic. Read the topics your step needs.

Contents: Clock and sound · Controls · Cards and stops · Touch and focus · Screen readers ·
Speed · Labels and look · Writing for engagement · Build and data · Render · Stills checklist

## Clock and sound

- Ship with sound: narration plus a score. The template plays one mixed `soundtrack.mp3`. A page that
  cuts or re-times the voice plays one narration file per scene over `music_only.wav`, which holds no
  voice. Begin starts the audio.
- The film clock follows the narration by playback rate (0.9 to 1.1). It snaps forward only when the
  voice is more than 0.35 s ahead, and never steps back.
- Seek the audio only on a real jump (a seek, a new scene, a gap over 2 s), through one `resync` flag.
- A pause the page did not make (a call, headphones, the system) pauses the film. Mark the page's own
  pauses, and ignore the pause that comes with `ended`. A hidden tab pauses the film.
- Score: base gain 0.22, ducked 70% (about 13 dB) under the voice. Five-note chords on a 7.5 s cycle,
  a drone, timpani, a noise-tail reverb. Effects take their times from `timeline.json`.
- Keep each scene's count of voiced units when you reword a line (a colon ends a unit too): map times
  and stops were set by it. When the count changes, set them again.

## Controls

- Icon buttons are round, 44 px and drawn in SVG; an off button dims and gets a slash.
- The progress line seeks, moves by `transform`, and has one tick per chapter. One sheet holds the
  chapters, the script and every question.
- The date and title rise once per chapter, by class. Write to the page only when a value changes
  (progress in 0.04% steps).
- Remember the theme only after the viewer picks one.
- Under 520 px of height, drop the legend and lift the clock. On a phone, hide the caption buttons
  while a card is open, and keep side pills 12 px above the measured caption top.
- Check for overlaps at a small and a large phone in both orientations, a tablet and a desktop.
- The end returns to the cover with "Watch again". Shelf cards each carry their own drawn emblem.

## Cards and stops

- Cards open at fixed edges, never at the pointer: a question on the left, a place story on the right,
  a bottom sheet on a phone. They sit above the captions and hide while a sheet is up.
- One filled button per card for the main action; the second action is plain text.
- Three kinds of stop: quiz, choice and open. The score comes at the end, and a second viewing does
  not ask again.
- A question holds its side card for 10 s while the film plays. Opening it goes back to its moment and
  pauses. "Questions stop the film" is a toggle, off by default. A seek past a stop does not open it.
- Place a stop's dot from its own scene's tick, measured on the page, and again on resize.
- Fade cards with `transition: opacity .9s, visibility .9s`.

## Touch and focus

- One tap shows the controls or opens a marker; a double tap (400 ms, 48 px) plays or pauses.
- A press that moves over 6 px is a drag. Lifting one finger after a pinch goes on as a drag. Ignore
  the right and middle buttons, and set `touch-action: none` on the map.
- Hit test 48 virtual px around a marker first, then the polygon.
- Ctrl, Cmd and Alt shortcuts pass through. Escape skips. Focus goes back to what opened the card, and
  to Continue after an answer.

## Screen readers

- The canvas has `role="img"` and a label. The current tick has `aria-current="step"`.
- Captions are `aria-live` only while the voice is off. A quiz result is a polite live line.
- The shelf is a list, and a locked card says "coming soon".
- Reduced motion freezes the cover and the compass rose.

## Speed

- Keep land at five detail levels (0, 0.02, 0.05, 0.12 and 0.3 degrees). Draw only polygons in view,
  at the coarsest level under a pixel: 1 px for the fill, 3 px for the ripples.
- Draw straight into a `Path2D` through a second projection with `precision(0)`, box edges cut every
  0.25 degrees; the graticule uses `precision(1)`. Cache the paths while the camera holds, the inset's
  too.
- Keep the pixel ratio at 1.5 and never resize the canvas. When the median frame passes 14 ms, raise
  the detail tolerance: 1, 1.6, 2.5.
- While paused, redraw at most 30 times a second, and not at all with reduced motion.

## Labels and look

- Queue labels by priority (battle and big sites, sites, text, zones, claims), each with candidate
  spots. Reserve the HUD's measured boxes first, skip controls under 0.05 opacity, and drop a
  low-priority label that does not fit.
- Below zoom 3.6 show claim labels, native nations first.
- Fit canvas titles to 90% of the view's width. Take the vignette from the view's shorter and longer
  sides. Scale type by `(w/h)/(16/9)`, held between 0.42 and 1.15, on a height of 1080.
- 3D: a near-black void, bloom threshold about 0.85 and strength 0.8, bright pass clamped at 5, points
  over 12 px lose alpha, exposure set per scene, a dark backdrop on world labels.
- A thin chart bar gets an outline in the secondary ink.

## Writing for engagement

- Open each chapter on a hook. Give two or three explorers one chapter when they share a story, and
  give each chapter one little-known fact.
- A choice has two or three options, each true to the record, and sits just before the narration
  answers it. Hedge what is debated.
- Describe a people or place plainly instead of using a period label.
- When you merge chapters, fade the first half's items with `e`.
- Update the series everywhere at once: `SERIES`, the end screen, the next card and the episode numbers.

## Build and data

- Open every file with `encoding='utf-8'`. Escape every `<` as `\u003c` in inlined data.
- Name voice files by scene position and scene id, and stop the build when a scene has moved.
- The page and the MP4 take their sound events from the same list.
- `npm i` in a folder with no `package.json` removes the packages already there.

## Render

- Settle theme, mark, voice and timing first. A 1080p frame takes about 190 ms per worker: two workers
  on two cores, and nothing heavy beside them. Voice takes about 0.8 of real time, the score 1.5 min.

## Stills checklist

- Date (top left) and key (top right) are clear, and no labels overlap.
- Ocean labels sit clear of the landfall point.
- Battle close-ups: zoom 60 to 100, units 0.05 to 0.15 degrees apart, labels above.
- High-detail coast boxes show no seams.
- The cover and one busy frame read well in light and dark, and on a phone in portrait.
