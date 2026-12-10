# Engine and scene data

## Files

- `assets/src.html`: the export page. `#export` renders light and `#exportdark` renders dark, at a fixed 1920x1080 with the HUD drawn in the canvas. Built by `build.js` into `index.html`.
- `assets/film.html` with `assets/engine.js`: the full-screen film page (intro cover, HTML HUD, word-by-word captions, chapter ticks, script panel). Built by `buildfilm.js` into `site/index.html`. Publish it with `site/soundtrack.mp3` and `site/thumb.jpg`.
- The engine exposes `render(t)` (deterministic) and `window.__doc` in export mode. `render.py` takes batches of 20 frames per call, encodes them as JPEG at quality 0.92 and pipes them to ffmpeg, writing one MP4 per scene.

## Scene format

```js
{ id, title, date, where, cam:[[f,lon,lat,zoom],...], items:[...], narr }
// A first camera key after 0 flies from the previous scene's last camera.
// card scenes: { id, card:{kicker,title,sub}, min, cam, items:[], narr }
```

Item timing uses fractions of the scene: `a` appear, `b` finish drawing or moving, `e` start fading.

| type | fields |
|---|---|
| zone | `pts`, `c`, `label`, `at`, `grow` origin, `style` (`ice`, `land`) |
| route | `pts`, `c`, `kind` (`sea` dotted with a ship, `land` thick arrow), `w`, `dash`, `raft` |
| site | `at`, `kind` (`dot`, `star`, `city`, `fort`, `battle`), `label`, `sub`, `side` (`r`, `l`, `t`, `b`), `big` |
| unit | `from`, `to`, `c`, `cav`, `label`, `lu` (label above) |
| clash, fire, storm (`r`), woods (`r`, `n`), river (`pts`), text (`txt`, `s`, `ls`, `italic`), carve (`txt`) | |

Faction keys: `SP FR EN NO NT DU MIG ICE SEA INK`. Each theme maps them to its own colours.

## Claims

`CLAIMS = [{c, label, at, pts, from:[sceneId,f], to:[sceneId,f]?}]`, drawn under the items. Fills fade with zoom; borders stay.

## Zoom guide (BASE scale 2050)

- 0.42 to 0.55: an ocean or the whole continent.
- 1: the continental US.
- 2 to 4: a state or a region.
- 9 to 12: a bay or a colony (use hi-res coast boxes).
- 60 to 100: a battle plate.
