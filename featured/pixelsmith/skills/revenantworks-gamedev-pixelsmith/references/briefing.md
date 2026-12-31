# Briefing: the artist brief and the generator prompt

For Brief. Fill the templates from a rule set, never from nothing. The brief states the test the art will face, so that whoever makes it aims at the pass line and not at "nice".

## Contents

- What every brief carries
- The spec block
- Artist brief
- Prompt for a generator that follows counts and colours
- Diffusion generator
- Style lock for a set
- What stays out of a brief
- When the result comes back

## What every brief carries

- What each band shows, and what one asset becomes in it.
- The value ladder: the reserved ends, the 25-step gap, base, shadow and highlight per material.
- Colours per asset, and the owner-colour slot.
- The shape word per class and the pose word per activity.
- The two check terrains, with their values.
- The pass line: the checklist lines by number, and the scene it will be tested in.
- For an animated asset: frames per activity, directions per class (4 or 8), and the animation rule from `band-rules.md`.
- The spec block.

## The spec block

The hard limits also go out as one block that a script can read. If text and block differ, correct the block.

**Every palette entry is a hex taken from the palette's own record** (the brand definition, the style guide), with its source. A colour named without a hex ("gunmetal grey") is an open question, settled there before the snap runs. Never sample it from the art: the art carries the generator's drift.

```spec
asset:        <class>, <activity>
native:       <w>x<h> px            # the sprite's real pixel size
grid:         <cell> px
directions:   <1 | 4 | 8>              # 8 for a sprite on a 3D-band billboard
palette:      [#rrggbb, #rrggbb, …]  # ordered: darkest to lightest
palette_source: <record and section>  # where every hex above was read; the script and a runner refuse a palette without it
count:        <n>                    # len(palette); the snap enforces it
owner_slot:   <index into palette>
dominant:     <value 0-100>          # target dominant value after the snap
terrains:     {<A>: <value>, <B>: <value>}
key_colour:   #rrggbb                # background only; outside the palette, far from every value
pass_lines:   [N1, N2, N3, M2, M3, …]  # add D2, D3 for a 3D band
```

For a sprite shown in a 3D band (`pixel-3d.md`), also state: even pixel width, pivot at the feet, when it may be mirrored, and the outline shared with the meshes.

## Artist brief

```
BRIEF: <asset class or set>, <game>, <date>

Purpose. This art is drawn once and read at <n> zoom bands: <near / mid / far, what each shows>.
It is tested in one scene on <terrain A> (value <a>) and <terrain B> (value <b>) and must
pass every line of the attached checklists.

Canvas. <grid> px grid. Person <h> px tall; building at least <2h> wide; animal under <h> tall.
Top-down / three-quarter view at <angle>. No anti-aliasing against transparency.

Value. Dominant value <v: 70+ and 25 above the lighter terrain | 15 or less and 25 below the darker>.
Shadow = base minus 15 to 20; highlight = base plus 10 to 15, on at most a tenth of the sprite.
Six to twelve colours per asset.

Owner colour. One slot, hue only, value <v> ± 5, at most a fifth of the pixels. Owners: <hues>.

Silhouette. <class>: <shape word>. Working: <pose word>. Fighting: <pose word>. Idle: <pose word>.
Each shape belongs to one class or activity only.

Zoomed out. At mid this sprite is one even cell in a block: no highlight the size of the body.
At far it is not shown. Do not draw an icon.

Style lock. Match the set to <reference sprite>.

Deliver. <sprites and frames>, PNG, transparent background, unscaled.
Attached. The checklists (N1–N6, M1–M6, F1–F6) and the contrast table.
```

## Prompt for a generator that follows counts and colours

For a sprite service that takes a palette and a size. A diffusion model does not: use the next section. When the request does not say which kind, fill this one and offer the other in one line. Ask for one object per image. A scene is put together from separate sprites, and a set in one prompt drifts.

```
Pixel art sprite, <w>x<h> pixels, <top-down | three-quarter> view, of <asset class> <doing activity>.
Flat colors, exactly <n> colors: base <#hex>, shadow <#hex>, highlight <#hex>, owner accent <#hex>.
Dominant value <light, above v | dark, below v> of 100 so it reads on <the check terrains>. Silhouette: <shape word>,
<pose word>. One-pixel outline in <#hex>. Transparent background. Crisp pixels, no smoothing.
Negative: no gradients, no anti-aliasing, no drop shadow, no text, no background scene, no
dithering, no extra colors.
```

Say what each colour paints, and what the lightest colour must never touch. A bare list lets the generator put its brightest colour on the biggest shape.

## Diffusion generator

A diffusion model cannot hold an exact colour count, a hex palette, a pixel size or a transparent background. So the prompt carries only the intent, and the hard limits go into the steps after it. Settings of the model itself belong to whoever runs it.

```
<the model's own style words>, pixel art, <top-down | three-quarter> view, <asset class> <doing activity>,
silhouette <shape word>, <pose word>, simple, flat colors, limited palette, <light | dark> high-contrast subject,
plain flat background
Negative: <the model's own negatives>, 3d render, realistic, gradient, soft shading, blurry,
anti-aliased, text, background scene, drop shadow, cast shadow
```

Never in this prompt: "transparent background", "exactly <n> colors", a hex value, a pixel size, or a colour for the background (it leaks into the subject). One object per image: two objects in one prompt merge.

**Post-process contract.** On every candidate, in this order:

1. **Native grid.** Find the real pixel grid first. A model draws soft cells of uneven size, a different size in each render. A fixed factor cuts across them and breaks outlines: in one test on 16 renders from two models, a fixed factor of 8 passed none, and a tool that detects the grid passed 12. So run a grid detector (for example proper-pixel-art, MIT) and pass its output on with `--factor 1`. Use a real factor (generation size = `native` × one whole number) only for art with a known, even grid. The size found differs from render to render. Set `native` to a size you accept and render again until it fits; never resample smoothly to reach it. Crop a subject that does not fill the frame.
2. **Flatten.** The near-flat ground becomes the exact key colour, by a fill from the corners. A corner unlike the ground is left alone and fails the check: the subject touches it, or the ground drifts (then raise `--flatten-tol`).
3. **Downscale**, nearest neighbour, whole factor only (1 after a grid detector). Any smooth resampling fails the asset.
4. **Palette snap** to the spec block's exact palette. The value gap is measured after the snap.
5. **Key out** the key colour. Transparency is made here, never asked for. Do not cut a dark subject from a dark ground by brightness: use a segmentation model, or render again on a flat ground.
6. **Check** from the spec block: size, colour count, off-palette share, dominant value (within 5 of the target), gap per terrain. Only survivors go on to Test.

Keep a record per candidate: model, add-on weights, sampler, steps, guidance, seed, and the model's licence.

`scripts/pixel_post.py` runs steps 2 to 6 on any generator's image:

```
python scripts/pixel_post.py candidate.png --spec spec.txt --factor 1 --out sprite.png
```

`revenantworks-localops-comfyrunner` can render the candidates on a local model and write the record. It is named, never required.

## Style lock for a set

A set briefed one asset at a time drifts. Every brief of a set carries one lock line. For an artist: the one reference sprite. For a generator: one seed family, one style weight and one reference image, kept in each record. When the set is done, run the contrast table again across all of it, so that drift shows as a number.

## What stays out of a brief

- Engine detail the artist cannot act on: crossfade times, which zoom switches the band.
- Brand palette, logo or tagline, unless brandscribe supplied it and the user says so.
- Names of people, employers or clients, and any key, token or account detail.

## When the result comes back

It goes into the scene and through Test. A result that passes near and fails mid goes back with the failed line and the fix, not with "try again". A change with several visual parts is split: one part at a time, shown at real size and in place, approved before the next. If candidates of one base each get a different part right, line them up and combine those parts instead of describing the whole picture again.
