# Special recipes: cut-outs and music

**Read this file when:** the job is a transparent cut-out or a piece of music. Everything else is in
`recipes.md`; the family table and a measured time for music are there too.

## Contents

- 1. Background removal
- 2. Music with ACE-Step

---

## 1. Background removal

| Model | File | Node | Known failure | Fallback |
|---|---|---|---|---|
| BiRefNet (Comfy-Org) | `models/background_removal/birefnet.safetensors` | core `RemoveBackground`; the only model it loads | on an AMD card under Windows ROCm (gfx1030), every GPU job can fail with `miopenStatusUnknownError` | the same weights on the CPU, below |
| BiRefNet-general (via the ComfyUI-RMBG extension) | downloaded by the node into `models/RMBG/BiRefNet/`, with two code files it runs (repair.md section 4) | `BiRefNetRMBG`, `background: Alpha` | none seen: it ran on the GPU on gfx1030 with torch 2.14 and ROCm 10.1 (2026-10-13), so the failure above may be version-bound | the CPU path below |

For sold work, use BiRefNet or InSPyReNet; the extension's RMBG-2.0 option is published under a
non-commercial licence, and its detector nodes load AGPL models (repair.md section 5).

**Never retry the GPU path blind.** One `miopenStatusUnknownError` (AMD only) means this node fails on this card. For a handful of images use the processor, well under a minute each at 1024:

- Run a short script with ComfyUI's own venv Python and its package folder on `sys.path`. Put `--cpu` in `sys.argv` **before** the first `import comfy`.
- Build `comfy.background_removal.birefnet.BiRefNet` in float32, load the safetensors into it, and check that no key is missing or left over.
- Feed RGB from 0 to 1 at 1024×1024, apply a sigmoid to the output, and scale the mask back to the source size as alpha.
- The script is written per run, because ComfyUI's code moves. Check each cut-out on a dark and on a light ground.

## 2. Music with ACE-Step

Measured on one setup, about 50 renders of 110 s, December 2026.

- **Re-render a track** (audio to audio): `LoadAudio` → `VAEEncodeAudio` in place of `EmptyAceStepLatentAudio`, and `denoise` under 1 on the
  KSampler. What survives is set by the noise share: at shift 5 it is `5d / (1 + 4d)`, so denoise 0.20 is 56% noise and 0.45 is 80%.
  - **To keep the timing: 0.15 to 0.20.** In 13 takes around half the attacks were lost at 0.27, and none
    matched from 0.35. Each take came back about 20 ms early and 44 ms short: line it up again.
  - **To keep the mood, judged by ear: 0.50 to 0.55** stays recognisably the same track; 0.65 to 0.70 changes more. For a new sound, start from an
    empty latent with new tags.
- **The guard reads "unmeasured"** there, because the length comes from the file and not from a `seconds` value. Read the file's length yourself and pass
  it as `--audio-seconds`; the guard scores it against the audio budget.
- **Save the node list again after each upload.** `LoadAudio`'s options hold the uploaded names, as `LoadImage`'s do.
- **A tempo in the tags is a wish.** Ask for "120 bpm" and measure: the takes held a steady tempo, not always the one asked for. Nothing it makes loops
  by itself. Cutting and levelling are soundsmith's (`brand-music.md`).
- **Other tags at one seed give sisters, not strangers.** For a set that must differ, change genre, tempo, metre and lead instrument together.
- Keep the graph JSON beside every render that is kept: seed, tags and settings make the same file again on the same setup.
