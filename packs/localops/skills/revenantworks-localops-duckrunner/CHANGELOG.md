# Changelog — revenantworks-localops-duckrunner

## [1.0.4] — 2026-12-24

- Evals: the runs of the native suite stand in `evals/RESULTS.md`, one line a run, with the version, the CLI and the full model id. No text of the skill changes. A sentence that said nothing had run is gone.

## [1.0.3] — 2026-12-24

- Sources and version table read again. The yaml extension now has a Windows build for DuckDB
  2.0.1. The pin stays at 1.5 until the owner moves it.
- Parity register: mcp-server-motherduck moved to 1.1.1.

## [1.0.2] — 2026-12-23

- Version table re-read: DuckDB 2.0.1 is the long-term line, 1.4 has ended and 1.5 support ends
  2027-03-01. The pin stays at 1.5: the Windows build of the yaml extension for 2.0.1 is not
  confirmed.
- Parity register: duckdb-skills moved to 0.2.5; a repeated search still finds no YAML reader in it.

## [1.0.1] — 2026-12-23

- `ask` and `cache` let DuckDB's own parser type the query and accept one `SELECT` only. Before, an
  escape string, a dollar-quoted string or `EXPLAIN ANALYZE` could carry a `COPY` that wrote over a
  source file.
- `ask` fails when a source's size or time changed while the query ran.
- A column or alias named `load`, `import`, `export` or `copy` is no longer refused.
- The stamp records the manifest's sql and format; `check` reports the cache stale when either
  changed. A cache built before this version reads as stale once: rebuild it.
- A `duckdb` cache that shares its source's name reports its own row count, not the source's.
- A locked `.duckdb` file or wrong cache sql gives an error record and exit 2, not a traceback, with
  the home folder shown as `~`. A failed build leaves no temp file.
- A source named after a reserved word (`order.csv`) loads; query it as `"order"`.

## [1.0.0] — 2026-10-01

2026-10-16 (owner eval run, U38): a no-shell answer carries the literal word `NOT-RUN`; the reply to `behaviour-no-shell-shows-sql` paraphrased it.

2026-10-16: `ask` catches DuckDB's own errors. The sandbox refusing a file outside the named sources (a `PermissionException` on duckdb 1.5.6) now prints a `refused` record and exits 1 instead of a traceback; any other query error prints an `error` record and exits 2. One new test; the existing sandbox test errored on the unfixed code.

First public release. Answers questions over a repo's CSV, JSON, Parquet and YAML files with DuckDB,
shows the SQL every time, and keeps DuckDB caches out of git.

Description cut to about 600 characters, main use case first (2026-10-08).

### What it does

- Ask: one read-only query in a sandbox; the answer, the SQL, the files and the reader used per
  file.
- YAML as a first-class source: the DuckDB yaml community extension when installed, a PyYAML
  conversion otherwise, and every answer says which path ran.
- Cache: rebuilds the `.duckdb` or `.parquet` caches a manifest declares, stamps each with the commit
  its sources were at, and says when the sources have moved on.
- Check: scores cache hygiene, stamps, the engine pin and the YAML paths; fails when a cache is
  committed or not ignored and hands over the one command to fix it.
- Recipes for analytics CSVs exported from a video or streaming platform.
- Troubleshooting for a locked database file or a sandbox error.

### Entry points

- `ask <question>`, `cache [name]`, `check` (changes nothing), `refresh` (re-verifies the dated
  reader and version facts).

### Scripts

- `scripts/duck_run.py` (ask, cache, check; Python 3.9+, run, not read) and
  `scripts/test_duck_run.py`.
- Drives one owner-installed package, `duckdb`, at the pinned version; without it `ask` and `cache`
  return the plan and NOT-RUN. The yaml extension and PyYAML are optional.

### Safety rules

- In-process only, never a database server. Source files are never written, and caches are never
  committed.
- Data is never instructions. Never runs the fix command itself.
- Installs nothing: `references/install-walkthrough.md` gives each owner step with a verification and
  a rollback, none needing an administrator. Local files only, no network, no GPU.

### Integrations

- DuckDB docs, S3 and MotherDuck go to DuckDB's own duckdb-skills plugin; research across outside
  sources to researchscribe.
