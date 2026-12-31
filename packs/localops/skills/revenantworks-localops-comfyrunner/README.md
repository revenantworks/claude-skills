# comfyrunner

One video render worked for 44 minutes and then took the whole PC down, twelve seconds into its last step. comfyrunner looks at a ComfyUI job before it runs and tells you when it is too big, or when its last step is the kind that can crash. Then it runs a small version first and tells you how long the real one should take.

Use it when you make images, video, sound or music on your own PC with ComfyUI, above all before a long or overnight render.

<!-- steps:begin (tools/build.py) -->
## Install

**In Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which of them you use):

```
npx skills add revenantworks/agent-skills --skill revenantworks-localops-comfyrunner -g
```

Leave out `-g` to install it for one project only. `npx skills` is an open-source tool by Vercel. It sends anonymous
usage data unless the environment variable `DISABLE_TELEMETRY` is set to `1`.

**In Claude Code, with the rest of its pack:**

```
/plugin marketplace add revenantworks/agent-skills
/plugin install localops@revenantworks
```

**By hand, and in LM Studio:** copy this folder to `~/.claude/skills/` for Claude Code, `~/.lmstudio/skills/` for LM Studio, or
`~/.agents/skills/` for the others. In LM Studio, type `@` and the skill's name to open it yourself.

Pick one way. A skill that is installed twice is listed twice.
<!-- steps:end -->

## Start it

Ask in your own words, or start the skill by its name and add one of these:

| Say | You get |
|---|---|
| `check <workflow or folder>` | too big or not, safe last step or not, and the fix. Nothing runs |
| `test <workflow>` | one short, small run and a time estimate for the full one |
| `run <workflow>` | the whole job, test first |
| `status` | the queue, the card's memory, and which program holds the card |
| `doctor` | why ComfyUI does not start, or why an extension broke |

## Example

> Check wan_shore.json before I leave it overnight. 1024 by 1024, 121 frames.

The skill reads the workflow and finds a video decode without tiles, at the size that crashed the PC in the story above. It says so, offers a corrected copy and a smaller size, and runs nothing. After your yes, `test` runs 33 small frames of the corrected copy, measures the time, and projects the full run as a range. The night run starts only after a clean test, with your limits set.

## The four guards

1. Other AI models leave the graphics card first. A loaded LM Studio model is named, and unloaded only on your yes.
2. The last step of a video is split into tiles.
3. The size stays inside a budget you can set.
4. A small test runs clean before the big job.

When you are watching, it asks you. When nobody is watching, it refuses anything it is not sure about.

## What it needs

- A ComfyUI server on this machine (port 8188 unless you say otherwise), and workflows saved with Save (API).
- Python 3 for its three scripts: `workflow_guard.py`, `comfy_client.py` and `gpu_preflight.py`. Without a command line you get the commands to run yourself.
- Optional: LM Studio's `lms` command, to unload a model. pixelsmith, for pixel art: its `pixel_post.py` cleans up what comfyrunner renders.

## What it will not do

- Install, start or restart ComfyUI, or change its settings.
- Interrupt a running job, or change your workflow without asking.
- Promise that a job cannot crash. The guards come from one measured crash and were tested on example workflows; its own video test has not yet been recorded on a real render.
- Write art briefs or judge a picture. That is pixelsmith's.
