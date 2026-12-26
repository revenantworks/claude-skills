# Changelog — revenantworks-localops-comfyrunner

## [1.0.10] — 2026-12-24

- Evals: the runs of the native suite stand in `evals/RESULTS.md`, one line a run, with the version, the CLI and the full model id. No text of the skill changes. A sentence that said nothing had run is gone.

## [1.0.9] — 2026-12-24

- The untiled-decode judge asks for the untiled video decode as the reason, as Case K1 does, and no longer for a sentence about both modes.

## [1.0.8] — 2026-12-24

- Sources and API page read again. ComfyUI's README no longer gives attention advice per AMD card,
  and its Triton backend is off unless asked for; the launch section now says so.
- The 1280×704 and 24 fps figures are credited to the Wan 2.2 README, not to the tutorial.
- Parity register: Comfy's local server now documents sharing VRAM with LM Studio, but only as
  steps for the client, with no lease. Three rivals' rows corrected.

## [1.0.7] — 2026-12-23

- A tiled decode of a video that fits one 256 x 256 x 32 tile passes; before, the guard refused it, and refused the
  file its own `--write-fixed` wrote. One tile over a larger video is still refused.

## [1.0.6] — 2026-12-23

- `references/recipes-special.md` holds the cut-out and music recipes, so an ordinary image or video job no longer loads
  them. Re-rendering a track: the noise-share formula and the range that keeps the timing (denoise 0.15 to 0.20).
- No saved video or audio workflow: the skill names ComfyUI's template browser or comfy-local's search (test case A6).
- The description names `doctor`. SOURCES.md adds the official comfy-local plugin and comfy-mcp server.

## [1.0.5] — 2026-12-23

- `submit` takes a verdict only for the workflow it was made for (SHA-256 in the guard's JSON), needs this
  session's own lease, and exits 2 when it refuses.
- The lease belongs to a session: pass the `started` value back as `--lease-started`. A renewal keeps the purpose and
  the estimates; a damaged lease file is stale, never free.
- `fetch` never overwrites a file; two outputs of one name both arrive.
- The guard: Wan 2.2 14B passes on the latent class it shares with Hunyuan; the test variant moves a two-stage split
  with the steps; a projection over `max_run_minutes` moves the verdict; one tile over the whole video counts as
  untiled; a decoder known to ignore tiling asks; LTXV frames are 8n+1; ACE-Step tags and lyrics are read back;
  `--audio-seconds` gives the length of a graph that starts from a file.

## [1.0.4] — 2026-12-16

- references/recipes.md section 3: music with ACE-Step. Re-rendering a track with `VAEEncodeAudio` and a lower `denoise`, what to do when the guard cannot read the length, and what tempo tags do and do not set.

## [1.0.3] — 2026-12-08

- references/recipes.md: new Prompt nouns section for distilled models at cfg 1 (plain colour words, marked objects left out, seamless tiles checked 2x2). references/repair.md: the torch pin is temporary with a removal condition, and the No solution found signature it causes points to uv.toml first. Observations 0770, 0805.

## [1.0.2] — 2026-12-04

- the eval files are `trigger-evals.md` and `test-cases.md`, like every other member's, with the fixed Counts line that `build.py --check` reads. No behaviour change.

## [1.0.1] — 2026-11-13

- `comfy_client.py nodes --all --save-info FILE` (observation 0579): the batch path saves the
  server's whole `/object_info` in one call, for a runner that guards many graphs (different
  model families) against one file; SKILL.md Discover and recipes.md name it. Two tests.

## [1.0.0] — 2026-10-01

First public release. Runs image, video and audio generation on a local ComfyUI server, and checks
each job before it reaches the GPU.

Description cut to about 600 characters, main use case first (2026-10-08).

2026-10-16 (observation 0418): the recipe check refuses a node that leaves a required input
unset, naming the node and the input (selftest case added); a batch runs as a submit-wait loop
(`recipes.md`, Batching by model); scripts are called by absolute path from a short working
folder (SKILL.md step 5).

Repair and recipes from a live post-update repair (2026-10-13): a `doctor` entry and
`references/repair.md`. It covers a torch/torchvision pair out of step after an update (read from
package metadata, fixed from the vendor index, pinned with a scoped `uv.toml`), extension update
and import traps, code a node downloads at first use, and a licence-and-hash check for models
added for sold work. Recipes gain ACE-Step music settings, IP-Adapter plus ControlNet strengths
from a same-seed sweep, a second background-removal row, and five measured times. Discover saves
node info per workflow file.

### What it does

- Discovers the server and classifies each job from its graph (image, video, audio), never from a
  model list.
- Four guards, in order, before every run:
  1. the local LLM is off the GPU: each resident model is named and unloaded by its instance id on
     the owner's yes (or under a standing rule when unattended), never all at once;
  2. video decodes are tiled: an untiled decode on a video latent is refused, with the
     `VAEDecodeTiled` swap offered;
  3. the size fits a budget: pixels for images, pixels times frames for video, seconds for audio,
     scored against the owner's values with the ratio to the card's crash size;
  4. a small test runs first (832×480, 33 frames, 8 steps) with a projection of the full run's time.
- Two modes: interactive (proposals and missing readings are put to the owner) and unattended (every
  value must be the owner's, every reading measured and a clean test on record, or the job is set
  aside with the reason).
- Verifies each output and records what ran. Runs a pixelsmith generator brief and hands the
  candidates to pixelsmith's post-process and look test.

### Entry points

- `audit` (score the server and saved workflows; nothing runs), `check <workflow>`,
  `test <workflow>`, `run <workflow>` (test first), `status` (queue, VRAM, who holds the GPU, the
  last result), `refresh` (re-verifies and restamps the API notes).

### Scripts

- `workflow_guard.py` (the graph lint), `comfy_client.py` (the API client) and the pack-shared
  `gpu_preflight.py` (read-only GPU pre-flight), Python 3 stdlib, run and never read; tests ship
  beside them. The `lms` CLI is an optional, declared helper for the LLM unload.

### Safety rules

- Never starts or restarts ComfyUI, never edits its launch flags, never interrupts a running job,
  never commits or sends anything.
- Files reach ComfyUI through its API only. No packages, no cloud network; local HTTP only (default
  `127.0.0.1:8188`). Without a shell it hands back curl commands and marks each guard NOT-RUN.

### Integrations

- The localops GPU lease, shared with lmstudiorunner, whisperrunner and obsrunner, tells each runner
  whether another is mid-run.
- pixelsmith writes art briefs, owns the pixel post-process and judges the result; soundsmith writes
  game-sound briefs; agentwright designs the cadence and kill switch around a scheduled run.
