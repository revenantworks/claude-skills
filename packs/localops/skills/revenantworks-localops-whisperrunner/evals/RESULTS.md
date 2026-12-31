# Results: revenantworks-localops-whisperrunner

`claude plugin eval` over this skill's native cases, one try a case. `later` means the first try failed and at least two of three more passed.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 3 of 5 | `backend-failed-gpu`, `lease-busy-refusal` |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 4 of 5 | `backend-failed-gpu` (later) |
| 2026-12-24 | 1.0.3 | 2.1.353, Windows | claude-opus-5-6 | 5 of 5 | none |
| 2026-12-24 | 1.0.6 | 2.1.353, Windows | claude-opus-5-6 | 5 of 5 | none |

**Never run:** the three clip cases (`clip-lease-live`, `clip-playtest-anchor`, `clip-trigger-vertical`), which came later; any case on a smaller model or
in another AI tool; any case against the text as it stands since 2026-12-29; and the hand suites `trigger-evals.md` and `test-cases.md`. No run compared
the skill with no skill.

The scripts have unit tests (`python -m unittest discover -s scripts` in the skill's folder). `whisper_run.py` is tested against a fake whisper-cli, with no
graphics card. `clip.py` is also tested on small made-up recordings with a real FFmpeg on the processor. A GPU encode was never part of a test.
