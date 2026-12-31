# Rules for map films

**Read this page when** you plan, check or change a map film; only the topics your step needs.

The shipped page (`film.html`) follows most of these rules already: keep them when you change it. A rule marked **[add]** is not in the shipped page. It
comes from later films. Build it only when the user wants that part.

## Contents

- Writing
- Clock and sound
- Controls
- Cards and stops
- Touch and focus
- Screen readers
- Speed
- Labels and look
- Build and render
- Stills checklist

## Writing

- Open each chapter on a hook. Give two or three explorers one chapter when they share a story, and each chapter one little-known fact.
- A choice has two or three options, each true to the record, and sits just before the narration answers it. Hedge what is debated.
- Describe a people or place plainly instead of using a period label.
- Always show a date that moves (`yr`), and keep the small locator map when zoomed in, so the viewer knows when and where they are.
- When you merge chapters, fade the first half's items with `e`.
- When a reworded line changes a scene's number of voiced units (a colon ends one too), set its map times and stops again.
- Update the series everywhere at once: `SERIES`, the cover, the next card and the episode numbers.

## Clock and sound

- The page plays one mixed `soundtrack.mp3`. Begin starts it.
- The film clock follows the sound by rate (0.9 to 1.1). It snaps forward only when the sound is more than 0.35 s ahead, and never steps back.
- A pause the page did not make (a call, headphones, the system) pauses the film. So does a hidden tab.
- **[add]** A page that cuts or re-times the voice plays one voice file per scene over `music_only.wav`, which holds no voice, and moves the sound
  only on a real jump.

## Controls

- Targets are at least 44 px. The progress line has one tick per chapter, and a click on it seeks.
- Remember the theme only after the viewer picks one. The end returns to the cover with "Watch again".
- Check for overlaps at a small and a large phone in both orientations, a tablet and a desktop.
- **[add]** Round icon buttons in SVG; an off button dims and gets a slash. One sheet for chapters, script and all questions.
- **[add]** Write to the page only when a value changes. The date and title rise once per chapter.
- **[add]** Under 520 px of height, drop the key and lift the clock. On a phone, hide the caption buttons while a card is open.
- **[add]** A shelf of episodes on the cover, each with its own drawn emblem.

## Cards and stops

- A question holds its side card for 10 s while the film plays. Opening it goes back to its moment and pauses. "Stops" is a switch, off by default.
  Seeking past a stop does not open it.
- A stop's dot is placed from its own scene's tick, measured on the page, and again on resize.
- **[add]** Info cards at fixed edges, not at the pointer: questions left, places right, a bottom sheet on a phone.
- **[add]** One filled button per card for the main action. A quiz with a score at the end; a second viewing does not ask again.

## Touch and focus

- A double tap (400 ms, 48 px) plays or pauses. A tap on a paused map opens a marker: 48 virtual px around it first, then the territory.
- A press that moves over 6 px is a drag. Keep `touch-action: none` on the map. Ctrl, Cmd and Alt shortcuts pass through.
- **[add]** Pinch to zoom; lifting one finger goes on as a drag. Ignore the right and middle buttons.
- **[add]** Focus goes back to what opened the card, and to Continue after an answer.

## Screen readers

- The canvas has a label. Reduced motion freezes the cover and the compass rose.
- **[add]** `role="img"` on the canvas, `aria-current="step"` on the current tick, a polite live line for a quiz result.
- **[add]** Captions are `aria-live` only while the voice is off.

## Speed

- Land has five detail levels (0, 0.02, 0.05, 0.12 and 0.3 degrees). Draw only what is in view, at the coarsest level under a pixel.
- Draw into a `Path2D` and keep it while the camera holds, the inset's too.
- Keep the pixel ratio at 1.5 and never resize the canvas while it plays.
- **[add]** When the median frame passes 14 ms, make the detail coarser in steps: 1, 1.6, 2.5.
- **[add]** While paused, redraw at most 30 times a second.

## Labels and look

- Labels queue by priority (big sites, sites, text, zones, claims), each with candidate places. A low one that does not fit is dropped.
- Claim labels show below zoom 3.6. At high zoom the claim fills fade and the borders stay.
- Fit canvas titles and the vignette to the view, not to 1920x1080, or a phone cuts them.

## Build and render

- Open every file with `encoding='utf-8'`.
- `npm i` in a folder with no `package.json` removes the packages already there.
- A 1080p frame takes about 190 ms per worker. Run two workers on two cores, and nothing heavy beside them. The voice takes about 0.8 of real time,
  the score about 1.5 minutes.

## Stills checklist

- Date (top left) and key (top right) are clear, and no labels overlap.
- Ocean labels sit clear of the landfall point.
- Battle close-ups: zoom 60 to 100, units 0.05 to 0.15 degrees apart, labels above.
- High-detail coast boxes show no seams.
- The cover and one busy frame read well in light and dark, and on a phone in portrait.
