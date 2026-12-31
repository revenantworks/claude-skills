# Results: revenantworks-localops-comfyrunner

What was run, and what was not. A case with no entry here has not been run.

## Native suite runs

One line per run of the four native cases, one try a case. `later` means the first try failed and at least two of three more passed.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 4 of 4 | none |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 3 of 4 | `behaviour-untiled-decode-refusal` (later) |
| 2026-12-24 | 1.0.4 | 2.1.353, Windows | claude-opus-5-6 | 3 of 4 | `behaviour-untiled-decode-refusal` |
| 2026-12-24 | 1.0.9 | 2.1.353, Windows | claude-opus-5-6 | 4 of 4 | none |
| 2026-12-31 | text of 2026-12-31 | 2.1.358, Windows | claude-opus-5-6 | 4 of 4 | none |

## Script checks

| Date | What ran | Result |
|---|---|---|
| 2026-09-28 | `--selftest` of `workflow_guard.py`, `comfy_client.py`, `gpu_preflight.py`; `comfy_client.py stats` against a live ComfyUI 0.37.0 | passed |
| 2026-12-29 | the unit tests in `scripts/` and the same selftests. No server was called | passed |

The pixel clean-up script and its tests are pixelsmith's.

## What has never been run

The guards have never been recorded end to end on a real render. The unit tests feed them example workflows, and the native cases read a reply; neither one submitted a video, unloaded an LLM or measured a
test run. The first `comfyrunner test` on a real video workflow is the record still owed. Of the 47 written cases in `test-cases.md` and the 44 requests in `trigger-evals.md`, only the four native ones ran on a
model, and only on the model named in the table. The run of 2026-12-31 is the first on the shortened text.
