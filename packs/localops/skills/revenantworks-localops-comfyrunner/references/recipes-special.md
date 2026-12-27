# Special recipes — cut-outs and music

**Read this file when:** the job is a transparent cut-out or a piece of music. Everything else is in
`recipes.md`; the family table and the measured times for both jobs are there too.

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

**Never retry the GPU path blind.** One `miopenStatusUnknownError` on this node means the kernel
fails on this card; a retry spends the queue and fails the same way. For a handful of images the
CPU is the fastest honest path (well under a minute an image at 1024):

- run a short script with the ComfyUI install's own venv Python, with the ComfyUI package folder
  on `sys.path`;
- put `--cpu` in `sys.argv` **before** the first `import comfy`, so ComfyUI's device choice
  never touches the GPU;
- build ComfyUI's own `comfy.background_removal.birefnet.BiRefNet` class in float32 on the CPU
  and load the safetensors state dict into it; report missing and unexpected keys (both should
  be 0);
- feed the image as RGB in the 0–1 range, resized to 1024×1024; apply a sigmoid to the output
  logits, then resize the mask back to the source size (bicubic) and use it as alpha.

The script is the caller's, written per run and not shipped here: its imports follow ComfyUI's
code, which moves between versions. Check each cutout on a dark and on a light ground before
handing it back.

## 2. Music with ACE-Step: what one long run taught (2026-12-15, about 50 renders of 110 s)

- **Re-render a track** (audio to audio): `LoadAudio` → `VAEEncodeAudio` in place of `EmptyAceStepLatentAudio`, and `denoise` under 1 on the
  KSampler. What survives is set by the noise share: at shift 5 it is `5d / (1 + 4d)`, so denoise 0.20 is 56% noise and 0.45 is 80%.
  - **To keep the timing: 0.15 to 0.20.** In 13 takes of one kind of source (shift 5, 2026-12-23) around half the attacks were lost at 0.27, and none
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
