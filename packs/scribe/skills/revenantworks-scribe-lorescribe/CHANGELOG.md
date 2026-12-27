# Changelog — revenantworks-scribe-lorescribe

## [1.0.8] — 2026-12-24

- Evals: the runs of the native suite stand in `evals/RESULTS.md`, one line a run, with the version, the CLI and the full model id. No text of the skill changes.

## [1.0.7] — 2026-12-24

- SOURCES.md: the parity register read again; one rival is gone, one was renamed and one now runs local models

## [1.0.6] — 2026-12-23

- a chapter line may also carry an ordinal past the tenth, a single letter or zero

## [1.0.5] — 2026-12-23

- SOURCES.md: story-skills re-read on 2026-12-23; it now checks branches, extracts facts and waits for approval, so three parity marks and margin 7 are narrower
- SOURCES.md: the default subagent limit is 64, or 32 with 4 GB of memory or less

## [1.0.4] — 2026-12-23

- entity-schema.md: `timeline.md` has a stated row format (at, event, entities, level, source, branch)
- check-codes.md: an exemption is kept as an `exemptions:` row in `bible.md`
- names-method.md: the worked example's onsets include `l`, so `Kelin` parses; the distance rule names its four-letter floor
- SKILL.md: the three-file limit is gone, since the table itself asks for more
- manuscript-mode.md: the build measurements moved to SOURCES.md
- Evals: `brief-contra` and `pin-drift` gained a judge, so a reply that repeats the prompt fails
- references/mods.md removed: no mod serves this skill

## [1.0.3] — 2026-12-23

- `manuscript.py collate`: names in any script are checked (a non-Latin name was dropped, two accented names could merge); a row with no usable name is printed as `SKIPPED` and exits 1; list fields (`aliases`, `links`, `visual`, stances to different factions) no longer count as contradictions
- `manuscript.py chunk`: a paragraph that starts with "Part of" or "Book in" is no longer a chapter heading
- `manuscript.py`: a file that is not UTF-8 is a usage error naming the file; output is always UTF-8
- manuscript-mode.md: a re-run chunks the whole folder again, so a later edit to any chapter is still seen

## [1.0.2] — 2026-12-10

- references/pack.md: filmscribe joins the roster with its commscribe seam

## [1.0.1] — 2026-11-24

- pack routing table updated

## [1.0.0] — 2026-10-01

2026-10-17 (eval rerun, U41): case `branch-leak`'s judge no longer reads "flags only" as forbidding the ORPHAN the fixture really holds; the bible-contradiction FAIL stays.

First public release. A story-bible keeper for fiction projects that live beyond one manuscript. It
checks new text against canon and proposes changes; the owner writes canon. It never drafts prose.

Description cut to about 600 characters, main use case first (2026-10-08).

`manuscript.py chunk` refuses an `--out` inside the chapters folder or on the manuscript file, not
only the folder itself, with two tests (K8c, K7-3-18).

### What it does

- One bible (characters, places, factions, canon levels) feeds prose, game text, art briefs and
  audio briefs. Entity files carry visual tags and a motif line, so an art or audio brief is checked
  against canon like a chapter is.
- Checks a chapter, scene, in-game strings, a brief, or generated drafts and images for
  contradictions, dead characters acting, name variants and timeline paradoxes, with coded findings.
- A world timeline with dated events, entity state and story branches, drawn as one offline
  HTML/SVG chart.
- Branch-conditional canon: a fact can hold on one story path only; checks run per path and report
  `BRANCH-LEAK`.
- Franchise canon across repos: a universe bible above several projects, each pinned to a canon
  version; `PIN-DRIFT` reports what changed since.
- Naming rules that both generate and test names: phonology, forbidden clusters, sound folds, a
  near-duplicate test and a pronunciation key.
- Generation briefs from canon: a story-draft card for a local model, an entity-visual brief for an
  image workflow, a timeline-visual brief. New material comes back through `check` as a
  `GEN-CANDIDATE`, never canon by itself.
- Manuscript mode: chapters in, a proposed bible out. Every fact is cited by chapter file and line
  with a quote the script re-finds in the text; ungrounded rows are dropped. `SELF-CONTRA` lists
  both lines of each place the book contradicts itself, and the owner picks. Re-runs read only
  changed chapters and re-anchor moved quotes. On Claude Code, chapter groups can run as parallel
  subagents.
- A score-only audit of the bible itself.

### Modes

- `bible`, `manuscript`, `check`, `timeline`, `names`, `brief`, `audit`.
- A story-draft brief carries a scene shape and canon-checked beats; the return check reports
  beats hit, missed or reordered.

### Scripts

- `scripts/manuscript.py` (Python 3 standard library, no network, read-only on chapters, writes only
  its ledger folder): chunk, ground, collate, rehash, cast, evidence and score. Without Python the
  manuscript loop runs by hand.
- `scripts/test_manuscript.py`: the script's tests.

### Safety rules

- Proposes; never writes into a folder handed over read-only, and nothing reaches the bible without
  the owner's yes. Writes follow a plan → validate → execute loop.
- Brand words are not canon.

### Integrations

- lmstudiorunner and comfyrunner run its briefs, with pixelsmith for pixel art; none is required, and
  without one the brief comes back as text.
- Reads the JSON report of story-skills' deterministic engine as evidence for promise, clock, route
  and prop-custody checks, and can propose the per-chapter frontmatter that engine needs.
- Boundaries: real-world research is researchscribe's, line edits commscribe's, charts of real data
  dataviz's, audio soundsmith's.
