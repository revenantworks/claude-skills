# Engine and scene data

## Files

- `assets/src.html`: the export page. `#export` renders light and `#exportdark` dark, fixed at
  1920x1080 with the HUD drawn into the canvas. `build.js` writes `index.html`.
- `assets/film.html`: the full-screen film page (animated cover, HTML HUD, word-by-word captions,
  chapter ticks, stops, info cards, explore on pause, script panel). `make_engine.py` derives
  `engine.js` from `src.html`; `buildfilm.js` writes `site/index.html`.
- `assets/scenes.js`: the episode. The first film's data ships as the worked example.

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
| `src.html` | page title, search meta, header, canvas label, `THEMES`, `DISP`, `MONO`, `ERA` and its tick loop |
| `film.html` | page title, meta, canvas label, the clock's start text, cover text |
| `prep.js` | `inRegion` and `BOXES` (the map area and its close-ups) |
| `tts.py`, `music.py` | `NAMES`; `SCENE_MOOD` and `BATTLE` (scene ids) |
| `gen_files.py` | nothing: pass the title, `python3 gen_files.py "<title>"` |

## Zoom guide (BASE 2050)

0.42 to 0.55 an ocean or continent · 1 the continental US · 2 to 4 a region · 9 to 12 a bay or
colony (high-detail coast boxes) · 60 to 100 a battle plate.

## Render

`python3 render.py stills t...` writes `frames/still_<t>.jpg`; `THEME=dark` for dark.
`python3 render.py scenes i j ...` writes `scenes/sNN.mp4`. Then:

```bash
for f in scenes/s*.mp4; do echo "file '$f'"; done > list.txt
ffmpeg -f concat -safe 0 -i list.txt -c copy film.mp4
ffmpeg -i film.mp4 -i voice/soundtrack.m4a -map 0:v -map 1:a -c:v copy -c:a copy -shortest final.mp4
```
