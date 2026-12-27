# Changelog — revenantworks-scribe-vaultscribe

All notable changes to this skill. Format: Keep a Changelog; versions follow SemVer.

## [1.0.15] — 2026-12-27

- evals: the Windows git case is judged by its judge alone, since the word check refused right answers; the judge takes the setup page's own wording, that the user makes the commits

## [1.0.14] — 2026-12-27

- evals: the union-merge check of the Windows git case takes more right wordings, such as git keeps both sides

## [1.0.13] — 2026-12-24

- Evals: the runs of the native suite stand in `evals/RESULTS.md`, one line a run, with the version, the CLI and the full model id. No text of the skill changes.

## [1.0.12] — 2026-12-24

- a snapshot check in a partial clone names a file it has not fetched instead of calling it gone; a question's answer may be a wikilink with an alias or a heading

## [1.0.11] — 2026-12-24

- lint takes a set of real questions, tools/questions.txt, and lists the gaps and misses; the exit code stays as it is
- the snapshot copy and its check take `--ref origin/main` and read each clone at that commit, not from its working files; without the option nothing changes
- `references/refresh.md`: fetch each clone first, and check once more after a pass that took hours
- `references/ingest-query.md`: a page's first sentence says which question it answers, a line left out on purpose leaves a mark, and a lifted rule is searched for in the whole wiki
- `references/lint-review.md`: a full review reads the pages, then sweeps by kind of claim

## [1.0.10] — 2026-12-24

- evals: the two-PC case takes keeping both PCs' added lines as union merge

## [1.0.9] — 2026-12-24

- The private/ advice says that git history keeps a committed file, also when nothing is committed yet. The Windows git case takes union merge by its effect: git keeps the lines of both machines.

## [1.0.8] — 2026-12-23

- the lint reads the first 300 characters of an embed address, so a page of images in a row stays quick

## [1.0.7] — 2026-12-23

- description cut from 943 to 801 characters

## [1.0.6] — 2026-12-23

- lint also flags a remote image whose address stands in a list item, is written with escapes or entities, or names another machine as file://; the rules block names HTML-EMBED; a second snapshot run on one day names the sources that are missing

## [1.0.5] — 2026-12-23

- `references/refresh.md`: a changed source is searched by its path in every earlier snapshot, so a
  page on an older copy is no longer missed (case C6 names one).
- `SKILL.md` rule 7: wait for the user's yes before a write; the verdict leads with the margins that
  still hold.
- `references/rules-template.md`, `references/ingest-query.md`: the optional `checked:` date is part of
  the page format.
- `SOURCES.md`: margins and two incumbents corrected against their live pages.

## [1.0.4] — 2026-12-23

- `scripts/vault_lint.py`: flags images by reference (`![x][p]`, `![p]`), images with brackets in the
  label, and `<video>`, `<audio>`, `<source>`, `<object>`, `<embed>`, `<svg>`, `<link>`, `<style>` and
  `style=` (new code `HTML-EMBED`). A code fence counts only where it opens and closes at a line start.
  `sources: [a, b]` on one line is read.
- `scripts/vault_snapshot.py`: a second run on the same day adds the listed files that day's folder
  lacks and overwrites nothing; `--date 20261223` lands in `2026-12-23`; a source list that starts
  with a byte-order mark is read.
- A vault that is already set up needs both scripts copied into its `tools/` again.

## [1.0.3] — 2026-12-10

- references/pack.md: filmscribe joins the roster with its commscribe seam

## [1.0.2] — 2026-12-09

- references/lint-review.md: lint 0 is structure, not truth. A path or date refresh bumps `updated`, never a separate `checked` date, which only a reader other than the writer sets after sampling claims; a `file:line at commit` citation must resolve; a README copy is checked against the code. references/ingest-query.md: before asking which of two sources is right, search the retired list and quote both texts with dates; compare by date and hash before a copy-over step. Observations 0792, 0800.

## [1.0.1] — 2026-11-24

2026-11-20 (weekly observation review, slice b; observation 0678): `ingest-query.md`: an ingest adds index lines and never rewrites the others; diff the index after any generator run.

## [1.0.0] — 2026-11-09

First release. Sets up, runs and keeps honest an LLM-maintained knowledge vault (the LLM wiki
pattern: `raw/` sources, a compiled `wiki/` of cited concept pages, a rules file), with Obsidian or
any Markdown editor as the viewer. Fifth member of the scribe pack. Public installs receive it with
the scribe pack's next version bump.

### Entries

- `setup` — scaffolds the vault: a rules file from a template, the layout, both scripts in
  `tools/`, `.gitignore`, `.gitattributes` with union merge for the index, log and privacy
  signals, and an optional CI file (push on main only, cancel in progress, a time cap, pinned
  actions).
- `ingest` — one source, or `ingest new` for every uncited non-empty raw file; concept pages,
  never one page per source; both claims kept on a conflict; asks when the group is unclear.
- `query` — index first, answers with page links, reads raw files when the wiki lacks detail,
  offers to file the answer.
- `lint` — runs the script, then reviews the oldest pages against their sources.
- `refresh` — snapshots living sources and updates only the pages whose sources changed.
- `harden` — deny rules, a local settings file and trust-boundary lines for a vault that takes
  web clips.

### Differentiators

- Trust boundary for clipped content: raw text is data, never instructions; deny rules for raw
  edits and fetch tools; lint flags remote image embeds, iframes, script tags and HTML comments.
- Privacy and secret lint by file and line, never the value, with a privacy-signals log and a
  stated escalation line (3 in 30 days) to a git-ignored private folder.
- Living-source drift: `CHANGED`, `NOT-IN-SNAPSHOT`, `GONE` and `NEW-REPO`.
- Native Windows and git-safe: stdlib Python, PowerShell-safe steps, commits only when asked,
  never pushes.

### Scripts

- `scripts/vault_lint.py` (read-only) and `scripts/vault_snapshot.py` (writes only new dated
  folders under `raw/snapshots/`), Python 3 standard library, no network, with
  `scripts/test_vault_lint.py` and `scripts/test_vault_snapshot.py`. Without a shell both report
  NOT-RUN and the entry runs its hand checklist.

Released under the Apache License 2.0.
