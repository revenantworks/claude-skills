# Pixel 3D: pixel art in a 3D or 2.5D band

For `pixelsmith 3d`, or when a band renders in 3D. Only for 3D that must still look like pixel art on the game's art grid. Decline general 3D art (materials, modelling, topology, rigging) in one line.

**PROVISIONAL.** Every number marked (P) is a draft pass line that no running prototype has confirmed. A rule set that uses one writes PROVISIONAL next to it until a capture confirms or moves it.

## Contents

- Render rules
- Camera
- Billboard sprites
- Eight directions
- Meshes and light
- The seam test
- 3D scorecard
- Who does the rest

## Render rules

The 3D band renders at the art resolution (640x360 for 16:9) and is scaled up by the whole number P = screen height / 360 with nearest filtering. Outline, palette and dither passes run at art resolution, before the scaling. Nothing runs after it. The HUD stays outside the low-resolution path. A breach (P not a whole number, smooth filtering, a pass after the scaling) goes to godotsmith by name: the rule is art, the setup is engineering.

## Camera

- Orthographic, fixed pitch. Default 30 degrees, which gives the 2:1 pixel diagonal (P).
- Turns only in steps. Default 8 steps of 45 degrees (P). Free rotation makes pixels creep.
- Movement snaps to the art grid, and the rest is a shift of the final image. Zoom is never snapped.

## Billboard sprites

Every unit and marker in a 3D band is a pixel sprite on a billboard, never a mesh.

- Full billboard: it faces the camera on both axes, so one texel is one art pixel. A billboard that turns on Y only squashes the sprite when the camera tilts, and is a finding.
- Texel = art pixel at the band's nearest zoom: one texel covers exactly P x P screen pixels.
- Pivot at the feet. Even pixel width, so the centre falls on a grid line.
- Alpha cut with no blended edges, unshaded, constant screen size within a band.
- The same drawing the 2D bands use (law 1). A 3D band that needs new sprite art is a failed test.

## Eight directions

- Eight frames at 45 degrees, clockwise from the frame that faces the camera (index 0).
- Mirror left and right only when the design is symmetric. A weapon in one hand means all eight are drawn.
- The switch between two frames needs some slack at the 22.5-degree border, so that a unit on the line does not flicker. The code is godotsmith's.
- Marks without a direction (icons, rings, flags) are one frame.

## Meshes and light

Meshes carry terrain and large structures only.

- At most 3 light steps (P), one directional light. Cast shadows only if the 2D bands draw them.
- Every mesh colour comes from the master palette. One named extra ramp is allowed (a sky, for example), never on a unit sprite.
- Mesh outline: 1 art pixel, same colour and width as the sprite outline.
- Terrain meshes stay inside the terrain values of `band-rules.md`. Sprites keep the ends and the 25-step gap.
- No mesh feature or texture finer than one art pixel at the band's nearest zoom: it disappears in the scaling. Texture density comes from the density table in `band-rules.md`.

## The seam test

Where a 2D band hands over to a 3D band, capture both over the same view at the handover zoom. They must be the same picture: at least 99% of pixels within 2 palette steps of each other (P), with the same outline colour and width.

## 3D scorecard

Its own block in the look test's scorecard. Each line needs a capture or a measured number. Without one it reads `NOT ASSESSED`, never an estimate.

| # | Line | Pass line |
|---|---|---|
| D1 | Even blocks | every P x P block in the scaled capture is one colour (P) |
| D2 | Crisp billboards | only colours from the sprite's palette, at its exact native size |
| D3 | Directions | 8 frames, or mirroring justified by a symmetric design; no flicker at the border |
| D4 | Palette | every pixel of the capture at art resolution is in the master palette or the one named extra ramp |
| D5 | Seam | at least 99% of pixels within 2 palette steps across the 2D-to-3D handover (P) |
| D6 | First look | the user sees the capture once and names each unit class and owner |

The 2D checklists (N, M, F) still run on the 3D capture. List art fixes first (a palette slot, then a sprite edit, then a redraw), then what goes to the engine (billboard mode, filter, P), named for godotsmith.

## Who does the rest

godotsmith sets up the renderer, the viewport and P, and measures every number against its bar. comfyrunner takes briefs for 2D sprites only; a request for generated meshes gets the billboard path. Asked to "just do it in Blender", decline in one sentence, because letting a tool run arbitrary code in Blender is a risk this skill does not take, and hand back the rules and the brief.
