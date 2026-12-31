# Sources: revenantworks-localops-comfyrunner

> **Last verified: 2026-12-24** — the sources and the list of similar tools below. Good for 90 days.

## The server this skill drives

- **ComfyUI server routes** — `docs.comfy.org` (server routes) and `server.py` on
  Comfy-Org/ComfyUI master: `/system_stats`, `/queue`, `/object_info`, `/prompt`,
  `/history`, `/view`, `/upload/image`, `/free`, `/interrupt`, the WebSocket events.
  Read 2026-12-24 (source: v0.50.0).
- **Built-in node pages** — `docs.comfy.org`: `VAEDecodeTiled` (tile size, overlap,
  temporal size and overlap; lower memory for large images and video),
  `VAEDecodeAudioTiled`, and the Wan 2.2 tutorial. Read 2026-12-24. The TI2V 5B
  size and rate (1280×704, 24 fps) are in the Wan-Video/Wan2.2 README;
  frame counts 4n+1 follow the node's `length` step.
- **A live, read-only probe of ComfyUI 0.37.0**, 2026-09-28: `GET /system_stats`
  (device name, `vram_total` 17,163,091,968, empty queue) and `GET /object_info/<class>`
  for `VAEDecodeTiled`, `VAEDecodeAudioTiled`, `Wan22ImageToVideoLatent`,
  `EmptyLatentAudio` and `EmptyHunyuanLatentVideo`. The node table in
  `references/comfy-api.md` is transcribed from those responses. Nothing was submitted.
- **Launch flags** — `docs.comfy.org`, startup flags, and `comfy/cli_args.py`, read 2026-12-24. The
  README's AMD section is gone. The flags are the user's; the skill never applies one.

## Measured on one machine

- **The crash reference** — 2026-09: Wan 2.2 TI2V
  5B at 1024×1024×121 frames, 20 steps, plain `VAEDecode`, math attention; 44 minutes
  of sampling, then bugcheck 0x133 twelve seconds into the decode. One case; the cause
  is not proven. `references/media-budgets.md` uses it as a reference size.
- **SDXL at 1024² runs at about 1.5 it/s** on the same card (2026-09-26):
  the basis for the proposed 1 MP image budget.

## Files shared with other skills

- **pixelsmith** (`packs/gamedev/skills/revenantworks-gamedev-pixelsmith`),
  `references/briefing.md`, "Diffusion generator": the spec block and the
  post-process steps. `references/pixel-contract.md` follows them and repeats no number.
- **The pack's `shared/` folder** — `references/gpu-seam.md` and `scripts/gpu_preflight.py`,
  the same file in each skill of the pack that uses the graphics card.

## Similar tools, read 2026-12-24

Each page was read on the date shown, as data. AK was read in full, the others from their repository or docs listing. "Not stated" means that the page did not say, not that the tool lacks it. None of
these tools has been run against this skill, so this list says what each one states and not which is better.

| Code | Tool | Kind | Read | What it does |
|---|---|---|---|---|
| AK | `github.com/artokun/comfyui-mcp` | MCP server + agent skills, MIT | 2026-12-24 | Generates image, video and audio; authors, runs and edits workflows. A VRAM watchdog warns when under 1 GB is free before a run; `clear_vram`; per-model VRAM estimates in a troubleshooting skill; an interrupt on a stalled render |
| CL | comfy-local plugin (`github.com/Comfy-Org/comfy-skills`) + `github.com/Comfy-Org/comfy-mcp` | Official plugin + local MCP server, AGPL-3.0 or commercial, beta | 2026-12-24 | The closest one: 44 tools run workflows on the user's own ComfyUI. `validate_workflow`, `system_stats`, `free_memory`, job cancel, template search. Its README has a recipe for sharing VRAM with LM Studio, Ollama or llama.cpp, but the client must do the unloading. No tiled-decode refusal, size budget or scaled test stated; its source was not searched |
| SR | `github.com/shawnrushefsky/comfyui-mcp` | MCP server, MIT | 2026-12-24 | Image, video and audio from an assistant through ComfyUI; can interrupt a running job |
| CC | Comfy Cloud MCP (`docs.comfy.org`) | Official MCP server, cloud | 2026-12-24 | Runs templates and API-format workflows on Comfy Cloud, with a status poll; searches models, nodes and templates |
| MS | `github.com/MieMieeeee/comfyui-agent-skill` | Agent skill + CLI, Apache-2.0 | 2026-12-24 | Runs registered image, video, speech and music workflows on a local ComfyUI server |
| HY | `github.com/HuangYuChuh/ComfyUI_Skill_CLI` | CLI for skills, MIT | 2026-12-24 | Server status, workflow discovery, validate, run, cancel, free memory; JSON output |

| What it does | AK | CL | SR, CC, MS, HY | This skill |
|---|---|---|---|---|
| Run an API workflow and collect the outputs | yes | yes | yes | yes |
| Write or edit graphs from a request | yes | not stated | SR partly, CC yes | no, it runs the user's saved workflows |
| Warn on little free memory before a run | yes, under 1 GB | reads it | not stated | yes |
| Refuse an untiled video decode before submit | no; advises tiling when memory runs out | not stated | not stated | yes |
| Score resolution × frames against a crash size | no | not stated | not stated | yes |
| Run a small test first and project the time | no | not stated | not stated | yes |
| Make room when an LLM holds the card | its panel unloads LM Studio, Ollama and llama.cpp | a recipe; the client unloads | not stated | asks, unloads, and takes a lease that other programs can read |
| Interrupt a running job | a stalled one | cancels jobs | SR, HY yes | never |

**When this skill should shrink.** If one of these tools checks the graph before submit (tiles, size, a small test) and can make room for another program on the card, keep only the pixelsmith steps and the lease here.

Also seen: `Peleke/comfyui-mcp` (MIT, read 2026-12-24; images, speech and
lip-sync video) and several image-only ones on LobeHub (2026-09-28).
