# Sources

Last verified: 2026-12-24 (the list of similar tools; read again after 90 days). A row read on another day carries its own date.

## Similar tools (read 2026-12-23 and 2026-12-24)

Compared by reading only. No run shows that this skill does better than any of them.

| Tool | Licence | What it covers | What it gave this skill |
|---|---|---|---|
| PixelLab MCP, https://github.com/pixellab-code/pixellab-mcp and https://www.pixellab.ai/mcp | proprietary service | characters in 4 or 8 directions, animation, tilesets, style matching, a colour cap | the direction count and the reference image in the style lock |
| `create-game-assets`, https://github.com/gamedev-skills/awesome-gamedev-agent-skills | Apache-2.0 | palette and grid checks, nearest filtering, a style test before the full set, clarity at real size and in motion | the motion line of the look test |
| godot-skill `pixel_art`, https://github.com/haxqer/godot-skill | MIT | draws and cleans sprites, a colour-count gate, a tile-seam check | nothing |
| Pixel Art XL and ComfyUI-PixelArt-Detector, https://huggingface.co/nerijs/pixel-art-xl and https://github.com/dimtoneff/ComfyUI-PixelArt-Detector | creativeml-openrail-m; MIT | local diffusion in a pixel style, downscale, palette conversion | the shape of the diffusion brief |
| proper-pixel-art, https://github.com/KennethJAllen/proper-pixel-art (read 2026-12-29) | MIT | finds the uneven pixel grid of a generated image and recovers its true size | named in `briefing.md` as a grid detector; not shipped |
| xenodot-forge, https://github.com/arthur0n/xenodot-forge | MIT | pixel art in 3D for Godot: low-resolution viewport, pixel lighting, billboards | nothing; the setup is godotsmith's |
| `art-direction`, https://github.com/SummerEngine/summer | MIT | an interview for a style guide, a colour-count limit, a light plan | nothing |
| `asset-audit`, https://github.com/Donchitos/Claude-Code-Game-Studios | MIT | budgets for file size, names and formats | the rule "NOT ASSESSED, never an estimate" |

What none of them was seen to do: rules and checklists for several zoom levels, a numeric brightness gap between unit and ground with a pass line, and one scene tested at every level.

**Would make this skill pointless:** a maintained tool that does those three. For the 3D part: one with billboard rules, a 2D-to-3D seam test and measured pass lines.

**Not in scope:** making the asset, engine code, and turning images into 3D models.

## Craft

| Claim | Source |
|---|---|
| Grayscale value test; black-silhouette test; squint test; 6–12 colors per sprite; clustered shading | Pixnote "Pixel Art Tips and Tricks" and "How to Draw Pixel Art Characters"; generalistprogrammer "Pixel Art Tutorial"; sprite-ai "How to create 16x16 pixel art sprites" (searched 2026-08-29) |
| Strategic icons: shape = unit class, glyph = role, tick marks = tier; icons replace models when zoomed out | Stardock dev journal, "Supreme Commander: Forged Alliance Analysis" (searched 2026-08-29) |
| Icons too small at high resolution, invisible with dark team colors, confusing when stacked | FAForever forum, "Color coded strategic icons" (searched 2026-08-29) |
| Zoom-out swaps buildings for icons and the map for a colored overview | Songs of Syx Steam discussions, "Zoom out screenshots?" and "Map Zoom" (searched 2026-08-29) |
| Far pawns become dots, silhouettes, or markers at far zoom | pardeike/CameraPlus README (searched 2026-08-29) |
| Square tilesets read as graphics, rectangular ones as text — legibility trades against look | Dwarf Fortress wiki, "Tilesets" (searched 2026-08-29) |
| Luminance weights 0.30 / 0.59 / 0.11 | The Rec. 601 luma coefficients, as used across pixel-art value tutorials above |
| CIELAB L* = 116 f(Y/Yn) − 16, f(t) = t^(1/3) above (6/29)^3, else t/(3 (6/29)^2) + 4/29; L* 0 black to 100 white; intended as perceptually uniform | en.wikipedia.org "CIELAB color space" (fetched 2026-10-01) |
| sRGB to linear: c/12.92 at or below 0.04045, else ((c + 0.055)/1.055)^2.4; Y = 0.2126 R + 0.7152 G + 0.0722 B | en.wikipedia.org "sRGB" (fetched 2026-10-01) |
| Hue-shifted ramps: shadows toward cool, highlights toward warm | `pixel-art-sprites` marketplace listing (fetched 2026-09-26) |
| Keep detail when close and hide it when zoomed out, so units do not blend into the ground | https://temesagames.itch.io/the-omins (devlog, fetched 2026-09-26) |
| Pixel art in 3D: low-resolution render, camera snap to the pixel grid with a shift of the image, outlines, toon light, billboards | davidhol.land, "3D Pixel Art Rendering" (read 2026-12-24) |
| 640x360 base: 360 divides 720, 1080, 1440 and 2160, so P = screen height / 360 is a whole number at each | Arithmetic |
| Art density per band: art pixels per world unit = zoom at band centre / P | Texel-density practice (artyx-marketplace `texel-density`, read 2026-10-01), restated in art pixels |
| A diffusion pixel-art LoRA merges a two-object prompt into one object | One local model test, 2026-09-29 (a hut beside a campfire became one object) |
| A fixed factor of 8 passed 0 of 16 AI renders, and a grid detector (proper-pixel-art 2.0.0) 12 of 16, on checks for palette, halo, outline breaks and stray pixels | One own test on two image models, 2026-10-25. A third check, for an even grid in the render itself, failed for every method: the models draw uneven cells |

## The worked case

The hut in `contrast.md` and in the README comes from a strategy game with three zoom levels. Colours and fix were recorded on 2026-08-29.
