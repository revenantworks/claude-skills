# Lessons: the rule register and the weekly fold

Load only during a fold (the weekly observation review that turns `skill: uismith` observations into
rules) or a rule census. Never on a Direct, Probe, Audit or Critique run.

## The loop

1. **Capture.** Each UI unit's report ends with a Candidate observations block (`game-audit.md`
   §8). The session's task observer writes each as an observation tagged `skill: uismith`, with its
   area: `rule`, `check`, `metric` or `eval`. Without a task observer the block is report-only:
   it stays in the unit's report for the controller or the next fold to read, and nothing is
   written to a log.
2. **Fold weekly.** The review folds the open uismith observations into the reference that owns the
   subject. One commit per fold, with a CHANGELOG line naming the observation ids, and at least one
   eval case per new rule (a behaviour case, plus a near-miss when the rule sits on a sibling's
   seam).
3. **Register.** Each folded rule gets a row below.
4. **Census.** Every rule has an eval, and every eval case maps to a rule or a mode. A row with no
   eval is an open item for the next fold.
5. **Retire.** A rule that finds nothing in three whole-game audits moves out of the load path (into
   this file's Retired list), never deleted; it comes back on its next finding.
6. **Adopt in the game.** A game repo records the bars it adopted (hit size, text floor, play-area
   share, alert budget, action ceilings) in its own `CLAUDE.md` under "UI bars", so a later session
   reads them without loading uismith.

No new system: the observation log, the weekly review and the eval suite already exist.

## Register

Evidence is written neutrally; the source for R1-R16 is one review of two games (a web strategy
game and a Godot city-builder), plus the observations named.

| Rule | Rule | Reason | Evidence | Eval | Folded |
|---|---|---|---|---|---|
| R1 | Budget the commonest actions | a tap count nobody states grows unseen | two-game review | behaviour-budget-table | Unreleased |
| R2 | Inventory before consolidating | a merge without a table can drop a job | two-game review | behaviour-consolidate-inventory | Unreleased |
| R3 | One home per job, one modal at a time | two open modals split focus and input | two-game review | behaviour-overlay-tapthrough | Unreleased |
| R4 | Each input is its own code path | the synthesized click and app-side role checks | a web strategy game's touch rework | behaviour-touch-path, behaviour-aria-modal | Unreleased |
| R5 | Tap through every overlay | the load-time probe never opens an overlay | two-game review | behaviour-overlay-tapthrough | Unreleased |
| R6 | Positive control on every invariant | a zero-match check reads green | two-game review | behaviour-positive-control | Unreleased |
| R7 | Fit is a matrix with a text floor | the default scale is the cell least likely to fail | two-game review | behaviour-godot-scale-matrix | Unreleased |
| R8 | Keep the play area, keep controls still | an overlay that hides the board stops play | two-game review | behaviour-overlay-tapthrough | Unreleased |
| R9 | Alerts ranked, capped, actionable, true | routine lines bury the one that needs the player | two-game review | behaviour-alerts-rank | Unreleased |
| R10 | Danger by position and friction | a destructive control beside a common one gets hit | two-game review | behaviour-danger-friction | Unreleased |
| R11 | Word slots carry input and state | a key hint means nothing on touch | two-game review | behaviour-input-word-slot | Unreleased |
| R12 | A redesign keeps every bar | verify lists written from memory named suites that did not exist | a brief's e2e list | behaviour-verify-list-grep, behaviour-never-loosen | Unreleased |
| R13 | Layout reads are deterministic | a read that differs twice is no evidence | two-game review | behaviour-flaky-fit | Unreleased |
| R14 | Measure the playtest | a summary loses the friction moments | two-game review | behaviour-playtest-friction | Unreleased |
| R15 | Mockups are probed; a contact sheet before install | visual work was installed before anyone saw it | a visual build | behaviour-mockup-contact-sheet | Unreleased |
| R16 | Size UI slices to the check | a slice with no proving check cannot close | two-game review | behaviour-game-audit-intake | Unreleased |
| R17 | A live page is tested with a store that echoes | input is lost on the redraw a write causes | a card page that lost typing | test-cases.md Case 31 | 1.3.1 |
| R18 | Look at the final head at real sizes and scaling | numbers pass while the picture is wrong | visual units in a seven-day fan-out (0776) | behaviour-final-head-look | 1.3.3 |
| R19 | Test Back with the real browser Back | a scripted back skips the page's own history guard | navigation units in the same fan-out (0781) | behaviour-real-back | 1.3.3 |
| R20 | Start from the player's input alone | a focus call hides a dead control | screen checks in the same fan-out (0784) | behaviour-player-input-first | 1.3.3 |
| R21 | One list of feature traps, checked per feature | each trap was found again from scratch | probes in the same fan-out (0793) | behaviour-feature-traps | 1.3.3 |
| R22 | Read a shared asset's built weight headroom before adding to it | a one-page fix pushed a shared file over its budget | a site build in the reset-week run (0817) | behaviour-shared-asset-headroom | 1.3.4 |

R18-R21 were folded at the 2026-12-06 weekly review. Their homes: R18 `ui-review.md` §5, R19
`interaction-checks.md` §8, R20 `interaction-checks.md` §1, R21 `artifact-pages.md` "Probe traps"
(pointed to from `probe.md` §6). R22 was folded at the 2026-12-08 weekly review; its home is
`artifact-pages.md` "Shared assets", and the same review widened R19 with the fragment-Back case.


## Retired

None yet.
