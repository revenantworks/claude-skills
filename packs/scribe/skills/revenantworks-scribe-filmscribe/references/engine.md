# The map film: files, scene data, render

**Read this page when** you plan, build, check or render a map film.

## Files

- `assets/src.html`: the export page, fixed at 1920x1080 with the display drawn into the canvas.
  `#export` renders light, `#exportdark` dark. `build.js` turns it into `index.html`.
- `assets/film.html`: the full-screen film page (animated cover, captions word by word, chapter
  ticks, stops, info cards, explore on pause, script panel). `make_engine.py` makes `engine.js`
  from `src.html`; `buildfilm.js` writes `site/index.html`. Never edit `engine.js` by hand.
- `assets/scenes.js`: the episode. A complete film ships as the worked example.

## Scene format

```js
{ id, yr:[y0,y1]?, title, date, where, cam:[[f,lon,lat,zoom],...], items:[...], narr }
// card scenes: { id, card:{kicker,title,sub}, min, cam, items:[], narr }
```

A first camera key after 0 flies from the previous scene's last camera. Item timing uses
fractions of the scene: `a` appear, `b` finish, `e` start fading.

| type | fields |
|---|---|
| zone | `pts`, `c`, `label`, `at`, `grow`, `style` (`ice`, `land`) |
| route | `pts`, `c`, `kind` (`sea` dotted with a ship, `land` thick arrow), `w`, `dash`, `raft` |
| site | `at`, `kind` (`dot`, `star`, `city`, `fort`, `battle`), `label`, `sub`, `side`, `big` |
| unit | `from`, `to`, `c`, `cav`, `label`, `lu` |
| clash, fire, storm (`r`), woods (`r`, `n`), river (`pts`), text (`txt`, `s`, `ls`, `italic`), carve (`txt`) | |

Faction keys: `SP FR EN NO NT DU MIG ICE SEA INK`, mapped per theme in `THEMES`.

## Episode-wide data in scenes.js

- `CLAIMS`: `{c, label, at, pts, from:[sceneId,f], to?}`; drawn under items, fills fade with zoom.
- `RANGES`: mountain lines for the relief glyphs.
- `INFO`: card text keyed by site label; shown on tap while paused.
- `STOPS`: `{sceneId: {f, q?, opts?: [[label, answer], ...]}}`; at `f` a side card shows for
  10 s and fades unless opened; the page pauses at `f` only when the viewer turns question stops on
  (off by default). Without `q` it is an explore stop (tap markers, drag, zoom); with `q` and `opts` it is a
  "What would you do?" choice that reveals the answer for the option picked.
- `MARK`, `SERIES`: the corner mark and series line.

## A new film changes

| File | What still holds the first film |
|---|---|
| `scenes.js` | everything: this is the episode |
| `src.html` | page title, search text, header, canvas label, `THEMES`, `DISP`, `MONO`, `ERA` and its tick loop |
| `film.html` | page title, search text, canvas label, the clock's start text, cover text, the note above the script |
| `prep.js` | `inRegion` and `BOXES` (the map area and its close-ups) |
| `tts.py`, `music.py` | `NAMES`; `SCENE_MOOD` and `BATTLE` (scene ids) |

`node build.js` warns while the example's best-known words are still in one of the first three files. It does not
know every word, so read the title, the cover and the search text yourself before you publish.

## Zoom guide (BASE 2050)

0.42 to 0.55 an ocean or continent · 1 the continental US · 2 to 4 a region · 9 to 12 a bay or
colony (high-detail coast boxes) · 60 to 100 a battle plate.

## Map traps

- Smooth paths only after unwrapping longitude, or a route across the 180th meridian flies
  around the world.
- Check the direction of each ring (`geoArea > 2π` means reverse it), or a lake floods the screen.
- Give rectangles 8 or more points before Catmull-Rom smoothing.
- On a light theme, tint the sea. Land stays the lighter field, and ice must differ from land.

## Soundtrack

`music.py` writes `voice/soundtrack.wav`. The video needs `voice/soundtrack.m4a`, the page needs
`site/soundtrack.mp3` beside `site/index.html`. Two channels, always: FFmpeg's AAC encoder can hang
on one that is nearly silent. Run both after `node buildfilm.js`, which makes `site/`:

```bash
ffmpeg -i voice/soundtrack.wav -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 48000 -ac 2 -c:a aac -b:a 192k voice/soundtrack.m4a
ffmpeg -i voice/soundtrack.wav -af loudnorm=I=-16:TP=-1.5:LRA=11 -ar 48000 -ac 2 -c:a libmp3lame -b:a 128k site/soundtrack.mp3
```

With the user's own track, put it under the voice after `music.py` and before the two commands above:

```bash
ffmpeg -y -i voice/voice_only.wav -stream_loop -1 -i track.mp3 -filter_complex "[1:a]volume=0.25[m];[0:a][m]amix=duration=first:normalize=0" -ar 48000 -ac 2 voice/soundtrack.wav
```

The page also shows `site/thumb.jpg` where it is shared: copy one good still there.

## Render

`python render.py stills 12.5 80` writes `frames/still_<seconds>.jpg`. For dark, set `THEME=dark` in front of the
command. In PowerShell run `$env:THEME='dark'` before it and `$env:THEME=''` after it.
`python render.py scenes 0 1 2` writes `scenes/s01.mp4` and so on, and exits 1 when a scene
failed. Render that scene again, and every scene you changed. When all clips are there it writes `list.txt`.
Then join them:

```bash
ffmpeg -f concat -safe 0 -i list.txt -c copy film.mp4
ffmpeg -i film.mp4 -i voice/soundtrack.m4a -map 0:v -map 1:a -c:v copy -c:a copy -shortest final.mp4
```
