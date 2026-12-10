# Eval results — revenantworks-scribe-filmscribe

## 2026-12-10 — build (no model run yet)

No `claude plugin eval` run yet: the 4 native cases are authored, not run. The owed run is
`claude plugin eval packs/scribe --trust-plugin --runs 3` (with and without the skill).

Checked at build: `assets/three/build3d.py` on `scenes.example.json` with real timing built a
72,972-byte page, and `scripts/stubtest3d.js` played it end to end: 14 scenes, 7:17, end card
shown, 0 errors. Not checked: a real GPU shader compile, a viewed frame, and the map route end to
end (it needs the npm map packages and a render).
