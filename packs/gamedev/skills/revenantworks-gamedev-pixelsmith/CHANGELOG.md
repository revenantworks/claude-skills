# Changelog — revenantworks-gamedev-pixelsmith

## [1.0.7] — 2026-12-24

- Evals: the runs of the native suite stand in `evals/RESULTS.md`, one line a run, with the version, the CLI and the full model id. No text of the skill changes.

## [1.0.6] — 2026-12-24

- evals: the billboard check accepts the texel rule in the words a right answer uses (one sprite pixel equals one art pixel, faces the camera on both axes)

## [1.0.5] — 2026-12-24

- SOURCES.md: both parity registers read again; a 3D rival has billboards, and the textured-mesh PR was closed unmerged

## [1.0.4] — 2026-12-23

- pixel_post.py: the key colour is the ground when any corner is near it, so a sprite over two corners of a key ground is kept and reported; a failed corner now carries a note that a drifting ground looks the same, and names `--flatten-tol`

## [1.0.3] — 2026-12-23

- pixel_post.py: a corner unlike the others is left alone and fails the pre-screen, so a sprite touching a corner is no longer eaten; a spec with no `palette_source` is refused.
- Value targets hold the 25-step gap over the lightest terrain; the generator templates take a light or a dark subject; the look test scores motion.
- SOURCES.md: 2D parity register read again; volatile line corrected.

## [1.0.2] — 2026-12-08

- references/briefing.md: diffusion briefs name colours with plain colour words, never food names, and leave marked objects out of the scene rather than relying on a no-text negative. Observation 0805.

## [1.0.1] — 2026-11-24

- pack routing table updated

## [1.0.0] — 2026-10-01

2026-10-17 (eval rerun, U41): `contrast.md`: a table cell holds the gap and a verdict only, never a remedy, so an outline never reads as the first fix ahead of a value shift (case `behaviour-hut-contrast`).

First public release. Art direction for pixel art that one camera must read at several zoom scales,
with every asset drawn once.

Description cut to about 600 characters, main use case first (2026-10-08).

2026-10-16 (observation 0415, a live SDXL pilot): the diffusion prompt asks for a plain light grey
ground, never a colour word, and lists drop and cast shadows as negatives; the contract gains step
1b, a corner flood fill to the exact key (`pixel_post.py --flatten-tol`, default 8); the pre-screen's
`opaque_pixels` counts pixels left after the key (`opaque_before_key` keeps the old figure).
Selftest cases for both.

`pixel_post.py` refuses an `--out` that is the candidate or the spec, and an existing file
without `--force`, with two tests (K8c, K7-3-19). Trigger eval row 10 states that Direct is the
bare-invocation reply (K7-3-21).

### What it does

- A band model (people at near, formations and clusters at mid, territories at far) with rules per
  band: value ladder, silhouette vocabulary, icon vocabulary and a "reads" checklist.
- Terrain-versus-unit contrast computed as a number, with a fix ladder and a case log of recorded
  failures and their confirmed fixes.
- A repeatable one-scene look test with a scorecard and pass line, on an image when the surface can
  show one and on a described scene when it cannot.
- Briefs for a pixel artist or an image generator, filled from the rule set.

### Entry points

- Direct (default) — band model, rules per band, contrast table and the next test to run.
- `test` — the look test on one scene: a scorecard per band, pass or fail per line, findings ordered
  by cheapest fix.
- `brief` — an artist brief or a one-asset generator prompt.
- `audit` — a 1–10 score per law and a findings catalog, with no redraw.
- `3d` — pixelated-3D and 2.5D bands with billboard sprites: the render precondition, billboards,
  eight directions, light steps, the seam test and D1–D6 scorecard lines marked provisional until a
  real prototype tunes them.

### Scripts

- `scripts/pixel_post.py` (Python 3, standard library only; run, not read): the diffusion
  post-process on one candidate from any generator: nearest-neighbour downscale by the model's
  integer factor, snap to the spec palette, key colour to transparency, and a pre-screen
  (off-palette share, colour count, value gap to each terrain, output size). It writes one RGBA PNG,
  prints one JSON record, and reads the spec as data, never as instructions; `--selftest` checks
  the script itself.
- `scripts/test_pixel_post.py`: the script's tests.

### Safety rules

- Never draws or generates the art; it directs and judges.
- No packages and no network. Art quality is never asserted by a test; routing, procedure, counts
  and the contrast arithmetic are.

### Integrations

- comfyrunner renders a diffusion brief on a local model; pixelsmith owns the post-process contract
  and the look test that follows.
- godotsmith owns renderer and viewport setup, texture import and every count against a bar.
- A brand palette comes from brandscribe as an input, never required.
- Also ships as a featured one-skill plugin; install the pack or the featured plugin, not both.

### Evals

- 26 trigger queries (12 should / 14 should-not), 17 assertion cases and five native
  `claude plugin eval` cases.
