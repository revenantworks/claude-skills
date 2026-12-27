# Changelog — revenantworks-foundation-scoutwright

## [1.0.9] — 2026-12-24

- Evals: the runs of the native suite stand in `evals/RESULTS.md`, one line a run, with the version, the CLI and the full model id. No text of the skill changes.

## [1.0.8] — 2026-12-24

- source map and SOURCES.md re-read: RSS addresses for the apps changelog and the articles page, the Help Center sitemap is down by web fetch, the platform index lists 1,352 pages

## [1.0.7] — 2026-12-23

- description: the bench compares the whole skill set, one skill is skillwright's; one suite row for it

## [1.0.6] — 2026-12-23

- the unused mods page is gone, and the eval notes give each reason its own version again

## [1.0.5] — 2026-12-23

- Matching takes every name from a removal sentence, on either side of the verb, with or without code
  marks. Changes for another platform or a feature turned off here are set aside and counted; a
  Security or Breaking change never is. Changes that need the same edit share one row.
- Parity register: three rivals and the native `/changelog` added, one dead row dropped. Relevance to
  the setup is met with a wider scope, no longer beaten.
- The report has ten section headings; the text said eight. Bench names the verdicts for a built-in.
- Cases C25 and C26 (authored, not run).

## [1.0.4] — 2026-12-23

- A long source is read to its end: a fetch returns 100,000 characters, and the changelog and the
  platform index are longer. A cut read is reported as partly read, and a cut listing is never compared.
- The commands page is a watched source (O20); its new commands are compared with the parity registers.
- The sweep names the three sources it must always read (O12, O17, O19) in the step itself.
- Source map rows re-checked on 2026-12-23 are named in its stamp; the others keep their dates.
- `CLAUDE_CONFIG_DIR` replaces `~/.claude` where it is set.

## [1.0.3] — 2026-12-15

- Source map O10 (Claude apps release notes) reads `claude.com/changelog`. The support article now redirects there
  across hosts, which the probe rule records and never follows, so two weekly passes in a row left the apps group unread.

## [1.0.2] — 2026-11-24

- Description neighbour list cut to the nearest siblings (SK1a trim list); no behaviour change.
- Review RV-SK2c: "popular or little-known" is back in the bench clause; trigger rows #32 and #33 use those words.

## [1.0.1] — 2026-11-13

- bench reference update

## [1.0.0] — 2026-10-01

2026-10-16 (owner eval run, U38): `output-format.md` keeps the eight change-report headings word for word; a plain-language reply had renamed section 5 and dropped the word "undocumented" (case `docs-page-diff`).

2026-10-08 (K8 fix round): trigger row 26 names a current feature (`/rw-vigil`); row 31 and a fourth edge note pair `fit` with pacewright's `baseline` (audit K7-2-10, -27).

2026-10-08: description cut to about 600 characters, main use case first; trigger phrases and seams kept (routing proof: K9 evals).

First public release. Watches the Claude platform for change and turns each change into work for
this setup.

### What it does

- Reads Claude Code (hooks, settings, plugins, evals, subagents, workflows), claude.ai (Projects,
  Research, artifacts, design systems, Docs, connectors), Cowork, the API and models, docs,
  changelogs and community sources.
- Every relevant change lands as "affects X, change file Y, owning skill Z" in a dated change report.
- Catches what no changelog says: a docs page that vanished, a page whose outline moved, a tracker
  issue about a silent removal.
- Flags skills whose dated model or tier table has gone stale.
- Writes adopt rows for a skill currency sweep, with a read-back before every write.
- Judges how best to use a new model or feature in your own work: a fit card per item with use for,
  not for and unknown per job class (read from your tier tables, agent definitions, routines and run
  ledgers), the places a feature would replace a workaround, remove a manual step or cut cost, and
  a replay trial proposed with its cost for every unknown.
- Reads walled community sites only through lawful routes, with a capture queue for the owner.
- Benchmarks your skill roster once a month against public skill and plugin repos: the official
  listings, the most-starred repos and a long-tail sample chosen by need, so good ideas in small
  repos are found too. It reads your roster at run time, compares capability by capability, and
  gives each find one verdict: build (fold the idea into a named skill), adopt (rely on it as is,
  after a vet) or skip (with one reason).

### Entry points

- `sweep` (every source since the ledger), `since <date or version>`, `watch <area>`, `adopt`,
  `fit <model or feature>` (how best to use it here), `bench` (the monthly skill and plugin
  benchmark), `sources` (probes every source), `refresh` (re-verifies the source map).

### Safety rules

- Never installs, schedules itself or holds a key; writes only its change report, adopt rows and
  ledger. Without web fetch it says what it could not read and stops.
- `fit` changes nothing: it never edits a tier table or a setting, and runs a model trial only on
  the user's yes in the session (a scheduled run proposes, never runs). Trial figures go to
  pacewright's baseline as data.
- The report and ledger go to `.scout/` in the calling repo: committed in a private repo, kept out of
  git in a public one.

### Integrations

- A weekly sweep routine (designed by agentwright) calls `scoutwright sweep` as one step,
  then `scoutwright fit` on each new model or feature within a stated token budget.
- Optional: the gh CLI, a shell for exact page hashes, researchscribe for sites that block bots.
- A bench build row goes to skillwright; a bench adopt row to trustwarden for a vet before any
  install.
- An outside research topic is researchscribe's; applying an adopt row skillwright's; a config change
  rigwright's; a tier pick promptwright's.
