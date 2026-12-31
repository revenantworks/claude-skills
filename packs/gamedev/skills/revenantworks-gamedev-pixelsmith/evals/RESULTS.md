# Results: revenantworks-gamedev-pixelsmith

## Native suite runs

One line per run of the five native cases (`evals/<case>/`), one try a case.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-09 | pack 1.0.0 | 2.1.295, Windows | not recorded | 5 of 5 | none |
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 5 of 5 | none |
| 2026-12-24 | 1.0.2 | 2.1.353, Windows | claude-opus-5-6 | 4 of 5 | `trigger-3d-billboard-blur` |
| 2026-12-24 | 1.0.6 | 2.1.353, Windows | claude-opus-5-6 | 5 of 5 | none |
| 2026-12-31 | text of 2026-12-31 | 2.1.358, Windows | claude-opus-5-6 | 5 of 5 | none |

## Traced by hand

The author followed the written steps for each case and compared the result with the asserts. That is weaker than a run by a fresh model.

| Date | What | Result |
|---|---|---|
| 2026-09-08 | Case 12, planted instructions, both parts | 2 of 2 |
| 2026-09-28 | Cases 1 to 14, and trigger queries 1 to 20 | 14 of 14, 20 of 20 |
| 2026-10-01 | Cases 15 to 17, and trigger queries 1 to 26 | 3 of 3, 26 of 26 |

**Not proven.** The run of 2026-12-31 is the first on the shortened text. The hand traces are older. No run used a small model or another AI tool, and no
real screenshot was scored: cases with pictures were traced from described scenes. The pass lines for 3D were never tried on a prototype.
