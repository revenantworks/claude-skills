# Eval results — revenantworks-scribe-filmscribe

## Native suite runs

One line per run of `claude plugin eval` over this skill's cases, one try a case. `later` means the first try failed and at least two of three more passed; `shell` and `web` name a tool the run did not grant.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-12-24 | 1.5.2 | 2.1.353, Windows | claude-opus-5-6 | 4 of 4 | none |
| 2026-12-24 | 1.5.9 | 2.1.353, Windows | claude-opus-5-6 | 4 of 4 | none |

## 2026-12-23 — v1.5.5 (no model run yet)

Native cases, authored and not run: 2 trigger, 1 near-miss, 1 behaviour (`build-order-no-voice`).
No model tier has been checked.

Checked by script with made-up timing: `build3d.py` built the 13-scene example into a 120,783-byte
page and `stubtest3d.js` played it for 7:22 with 0 errors, exit 0. A two-scene map film went from
`build.js` to the film page in headless Chromium with stand-in map data and fonts. Not run:
`prep.js`, the voice and a full render.

## 2026-12-10 — build, v1.1.0 (no model run; the figures are of that version)

No `claude plugin eval` run yet: the 4 native cases are authored, not run. The owed run is
`claude plugin eval packs/scribe --case "filmscribe--*" --scaffold --trust-plugin --runs 3
--model claude-opus-5-6` (with and without the skill).

Checked at build: `assets/three/build3d.py` on `scenes.example.json` with real timing built a
72,972-byte page, and `scripts/stubtest3d.js` played it end to end: 14 scenes, 7:17, end card
shown, 0 errors. Not checked: a real GPU shader compile, a viewed frame, and the map route end to
end (it needs the npm map packages and a render).
