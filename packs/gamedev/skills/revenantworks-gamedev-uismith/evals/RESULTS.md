# Eval results: revenantworks-gamedev-uismith

## Native suite runs

One line per run of the native cases, one try a case. `later` means the first try failed and at least two of three more tries passed.

| Date | Version | CLI, system | Model | Passed | Not passed at the first try |
|---|---|---|---|---|---|
| 2026-10-15 | pack 1.0.0 | 2.1.300, Linux | not recorded | 8 of 11 | `behaviour-direct-states` (later), `behaviour-probe-overflow` (later), `trigger-pane-dark-theme` (later), `ui-check-dist` (its files were missing), `ui-taste-p3` (its files were missing) |
| 2026-12-24 | 1.3.6 | 2.1.353, Windows | claude-opus-5-6 | 23 of 39 | `behaviour-alerts-rank`, `behaviour-consolidate-inventory`, `behaviour-direct-states`, `behaviour-feature-traps`, `behaviour-game-audit-intake`, `behaviour-godot-scale-matrix`, `behaviour-mockup-contact-sheet`, `behaviour-never-loosen`, `behaviour-overlay-tapthrough`, `behaviour-player-input-first`, `behaviour-playtest-friction`, `behaviour-positive-control`, `behaviour-probe-overflow`, `behaviour-real-back`, `behaviour-shared-asset-headroom`, `ui-check-dist` |
| 2026-12-24 | 1.3.24 | 2.1.353, Windows | claude-opus-5-6 | 25 of 40 | `behaviour-alerts-rank` (1 of 3 more tries), `behaviour-aria-modal` (0 of 3 more tries), `behaviour-budget-table` (1 of 3 more tries), `behaviour-consolidate-inventory` (0 of 3 more tries), `behaviour-flaky-fit` (later: 2 of 3), `behaviour-godot-scale-matrix` (0 of 3 more tries), `behaviour-mockup-contact-sheet` (0 of 3 more tries), `behaviour-never-loosen` (0 of 3 more tries), `behaviour-overlay-tapthrough` (1 of 3 more tries), `behaviour-player-input-first` (0 of 3 more tries), `behaviour-playtest-friction` (0 of 3 more tries), `behaviour-real-back` (0 of 3 more tries), `behaviour-shared-asset-headroom` (0 of 3 more tries), `behaviour-verify-list-grep` (1 of 3 more tries), `ui-taste-p3` (1 of 3 more tries) |
| 2026-12-24 | 1.3.28 | 2.1.353, Windows | claude-opus-5-6 | 26 of 40 | later: `behaviour-alerts-rank`, `behaviour-budget-table`, `behaviour-direct-states`, `ui-check-dist` (2 of 3 each). 0 of 3 more tries: `behaviour-aria-modal`, `behaviour-consolidate-inventory`, `behaviour-godot-scale-matrix`, `behaviour-mockup-contact-sheet`, `behaviour-never-loosen`, `behaviour-overlay-tapthrough`, `behaviour-player-input-first`, `behaviour-playtest-friction`, `behaviour-real-back`, `behaviour-shared-asset-headroom` |

## What these runs do not show

In the newest run, 10 of 40 cases failed on every try. Since that run the text of the skill was cut and rewritten, three cases were removed (`behaviour-aria-modal`, `behaviour-never-loosen`, `behaviour-player-input-first`: a model answers them without the skill), and the prompts or graders of others were corrected, for example the two that spoke of a file the case did not hold. No case has been run on the new text, so no failure above counts as repaired. All runs since December used one large model in one tool. No small model, no other AI tool and no full game has been tried. The hand-run cases in `test-cases.md` have no recorded run. The unit tests of the two scripts are separate and show only that the scripts work.
