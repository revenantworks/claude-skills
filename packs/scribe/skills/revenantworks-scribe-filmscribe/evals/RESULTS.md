# Eval results — revenantworks-scribe-filmscribe

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-12-24 | 1.5.2 | 2.1.353, Windows | claude-opus-5-6 | 4 of 4 | none |
| 2026-12-24 | 1.5.9 | 2.1.353, Windows | claude-opus-5-6 | 4 of 4 | none |
| 2026-12-31 | text of 2026-12-31 | 2.1.358, Windows | claude-opus-5-6 | 4 of 4 | none |

**What these runs do not show.** They ran in one tool, Claude Code, with one model. Codex, Antigravity, Grok Build and smaller models were not
tried. The run of 2026-12-31 is the first on the shortened text. No case
makes a film.

**Checked by script, 2026-12-29:** the unit tests, among them the ffmpeg lines of `references/engine.md` on a two-second test film. With made-up voice
times, `build3d.py` built the 13-scene example and `stubtest3d.js` played its 7:22 with 0 errors. **Never shown with this skill:** a map film from
`prep.js` to the final MP4, a real voice in a run of these tests, and the 3D shader on a real graphics card.
