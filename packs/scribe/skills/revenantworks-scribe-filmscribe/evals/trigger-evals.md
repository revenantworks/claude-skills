# Trigger Evals — revenantworks-scribe-filmscribe

- Provenance: revenantworks-scribe-filmscribe · v1.1.0 · derived 2026-12-10 (re-anchored at 1.1.0; rows unchanged). Authored, not run; rows 1, 4 and 7 also run as native cases (`evals/<case>/`), beside one behaviour case (`build-order-no-voice`). **Re-anchored to v1.2.0, 2026-12-10:** map route interactive rounds and 3D look lessons. **Re-anchored to v1.3.0, 2026-12-10:** fixed side card spots and the wide scene opening. **Re-anchored to v1.3.1, 2026-12-10:** script integrity hashes. **Re-anchored to v1.4.0, 2026-12-10:** round five lessons, clock by rate, voice blend on the map route; rows unchanged. **Re-anchored to v1.5.2, 2026-12-14:** round six lessons, culled map drawing; rows unchanged. **Re-anchored to v1.5.3, 2026-12-23:** pipeline order and script fixes; rows unchanged. **Re-anchored to v1.5.4, 2026-12-23:** film rules by topic; rows unchanged. **Re-anchored to v1.5.5, 2026-12-23:** setup, stops toggle and parity register; row 8 is table-only now, queries unchanged. **Re-anchored to v1.5.10, 2026-12-24:** Evals: the runs of the native suite stand in `evals/RESULTS.md`, one line a run, with the version, the CLI and the full model id. No text of the skill changes.
- Counts: 14 queries (8 should, 6 should-not, 3 pairs), judged cold against name + description only.

## Should fire (8)

| # | Query | Should trigger? | Why |
|---|---|---|---|
| 1 | "Make me a narrated animated map video of the Battle of Hastings as a web page and an MP4." | ✅ yes | map film; native `trigger-map-film` |
| 2 | "A documentary in maps, part two of my series, with a zone of control map." | ✅ yes | map film, series |
| 3 | "filmscribe check" | ✅ yes | named entry |
| 4 | "Build a narrated 3D film page about how stars are born, Cosmos style." | ✅ yes | 3D film; native `trigger-3d-film` |
| 5 | "A history-of-the-universe film as a WebGL page with a human voice and a score." | ✅ yes | 3D film |
| 9 | "Pick a narration voice for my map film and read the first scene in it." | ✅ yes | voice |
| 10 | "Compose the score for my map film in code, with a swell when the army breaks." | ✅ yes | score |
| 11 | "The narrator in my film says Agincourt wrong. Fix how that name is pronounced." | ✅ yes | voice, name pronunciations |

## Should not fire (6)

| # | Query | Should trigger? | Why |
|---|---|---|---|
| 6 | "Write the announcement post for our new film." | ❌ no | commscribe |
| 7 | "Trim the first ten seconds off this MP4 and add subtitles." | ❌ no | whisperrunner (a supplied video); native `nearmiss-edit-video` |
| 8 | "Lay out a sales dashboard page and check it fits on a phone." | ❌ no | uismith |
| 12 | "Generate a voice-over for my game trailer on my GPU." | ❌ no | comfyrunner; pair with 9 |
| 13 | "Brief a short victory theme for my strategy game." | ❌ no | soundsmith; pair with 10 |
| 14 | "Cut last night's recording into three clips with captions burned in." | ❌ no | whisperrunner; pair with 1 |
