# Trigger Evals — revenantworks-scribe-filmscribe

- Provenance: revenantworks-scribe-filmscribe · v1.1.0 · derived 2026-12-10 (re-anchored at 1.1.0; rows unchanged). Authored, not run; rows 1, 4, 7 and 8 also run as native cases (`evals/<case>/`). **Re-anchored to v1.2.0, 2026-12-10:** map route interactive rounds and 3D look lessons. **Re-anchored to v1.3.0, 2026-12-10:** fixed side card spots and the wide scene opening. **Re-anchored to v1.3.1, 2026-12-10:** script integrity hashes. **Re-anchored to v1.4.0, 2026-12-10:** round five lessons, clock by rate, voice blend on the map route; rows unchanged. **Re-anchored to v1.5.1, 2026-12-10:** round six lessons, culled map drawing; rows unchanged.
- Counts: 8 queries (5 should, 3 should-not, 0 pairs), judged cold against name + description only.

## Should fire (5)

| # | Query | Should trigger? | Why |
|---|---|---|---|
| 1 | "Make me a narrated animated map video of the Battle of Hastings as a web page and an MP4." | ✅ yes | map film; native `trigger-map-film` |
| 2 | "A documentary in maps, part two of my series, with a zone of control map." | ✅ yes | map film, series |
| 3 | "filmscribe check" | ✅ yes | named entry |
| 4 | "Build a narrated 3D film page about how stars are born, Cosmos style." | ✅ yes | 3D film; native `trigger-3d-film` |
| 5 | "A history-of-the-universe film as a WebGL page with a human voice and a score." | ✅ yes | 3D film |

## Should not fire (3)

| # | Query | Should trigger? | Why |
|---|---|---|---|
| 6 | "Write the announcement post for our new film." | ❌ no | commscribe |
| 7 | "Trim the first ten seconds off this MP4 and add subtitles." | ❌ no | supplied video; native `nearmiss-edit-video` |
| 8 | "Lay out a sales dashboard page and check it fits on a phone." | ❌ no | uismith; native `nearmiss-dashboard` |
