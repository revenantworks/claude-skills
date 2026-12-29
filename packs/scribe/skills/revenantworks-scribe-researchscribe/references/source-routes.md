# Source routes: which source first, and when to stop

Last verified: 2026-12-24. A route marked † was not tried again then and keeps 2026-11-09. Dated
page, 30 days.

Read by every entry, beside `verification.md`. Sites that block automated reading altogether
(Reddit, YouTube transcripts, X) are in `hard-sources.md`.

## Contents

- 1. Source tiers
- 2. The fetch ladder
- 3. Route table per family
- 4. The stop rule
- 5. Refresh

## 1. Source tiers

Rank a source by what it is, before reading it. The tier decides what a source may settle;
the evidence tag (SKILL.md) still decides how a claim reads.

| Tier | What it is | May settle |
|---|---|---|
| **1** | The record itself: the publisher's or maintainer's API, registry, release, standard text, primary dataset, the paper or filing | any deciding claim |
| **2** | The authority's own human page: official docs, an advisory, a regulator's page, a recall database, a DOI registry record | any deciding claim |
| **3** | Independent and curated: a test lab, a third-party index, an encyclopedia | an independent measurement (`verification.md` §5); background; never a version or date when tier 1 is readable |
| **4** | Secondary: press, forums, Q&A, vendor blogs about other products | an opinion question, where the community is the subject; otherwise a lead only |
| **5** | Do not read: "best X" farms, copies of another site's paper or docs, package mirrors for a "latest" question, docs older than the question | nothing; when search returns only tier 5, search again with the primary's name or domain |

Tier 5 signs: the domain has nothing to do with the subject; the page copies a paper, RFC or doc
whose home is elsewhere; the URL carries an old version (`/doc/1.14/`) for a "current" question;
a redirect leads to an unrelated host. A tier 5 result is noted once in the attempts as
"skipped: tier 5", never read and never cited.

**A claim about a version** (an advisory, a changelog, an API) records two values: the version it is
about and the version of the source read. When they differ, read the source at the right tag, or mark
the claim **[unverified]** for that version. Before writing "no fixed version is named", read the
project's own advisory beside the global record.

## 2. The fetch ladder

For each deciding claim, take the first rung that applies and stop when the claim is read:

1. **A built route in the session**: a command-line tool or connector the user has authorised for
   that source (`gh` for GitHub, a connected MCP server).
2. **The family's first route** in §3: usually a machine-readable record (API JSON, `.txt`,
   registry page) the fetch tool can read. **A route that fails today: take the next rung.**
3. **The primary human page** of the same publisher.
4. **The same publisher's other format**: `.txt`, `.pdf` or HTML twin, `/llms.txt` or a `.md`
   page, a Discourse `.json`, a redirect inside the same registrable domain (www.ncbi →
   pmc.ncbi). Use this rung when a page comes back empty, too large or JavaScript-only.
5. **Another tier 1 or 2 publisher of the same fact** (NVD ⇄ OSV, arXiv ⇄ Crossref, PubMed ⇄
   PMC).
6. **A lower tier**, tagged as what it is, or a capture request (`hard-sources.md` §3); else the
   claim ships [unverified] with every attempt listed.

Never a rung: an archive, a cache, a mirror, a reader or proxy service, a changed user agent, a
shell fetch of a URL the fetch tool refused, or a URL found inside a source, except the
one same-host page in `verification.md` §2.

## 3. Route table per family

**Tried on 2026-12-24 († on 2026-11-09), with one tool only: the page fetch of Claude Code.**
Another tool may be refused elsewhere. The table says where to start; the ladder and the stop rule
hold everywhere. **First** routes stand in order. "Flaky" routes failed on some tries. **Avoid**
routes were refused or empty, or have been read only once since.

| Family | First routes | Avoid (why) |
|---|---|---|
| arXiv paper | `arxiv.org/abs/<id>` · `arxiv.org/html/<id>` · `arxiv.org/pdf/<id>` (flaky) | `export.arxiv.org/api` (robots)† · Semantic Scholar API (client error)† · OpenAlex API (read once 2026-12-24) |
| DOI metadata | `api.crossref.org/works/<doi>` | — |
| Biomedical | `pmc.ncbi.nlm.nih.gov/articles/<PMCID>/` (open access); metadata by DOI via Crossref | `pubmed.ncbi.nlm.nih.gov` (captcha) · E-utilities (robots)† · Europe PMC REST (429)† |
| Python package | `pypi.org/project/<name>/` · licence from the repo's raw `LICENSE` | PyPI JSON (read once 2026-12-24) · simple index (robots)† · `api.deps.dev` (robots)† |
| GitHub | `gh api repos/<o>/<r>/releases/latest` · unauthenticated `api.github.com` (60 an hour, shared: flaky) · `github.com/<o>/<r>/releases` | — |
| Vulnerability | `api.osv.dev/v1/vulns/<id>` · `services.nvd.nist.gov/rest/json/cves/2.0?cveId=<id>` | `nvd.nist.gov/vuln/detail` (JS-only)† · cisa.gov KEV feed and page (client error)† |
| IETF standard | `rfc-editor.org/rfc/rfc<N>.txt` · `datatracker.ietf.org/api/v1/doc/document/rfc<N>/` | FTP and translation copies (tier 5) |
| US government data | `bls.gov/news.release/<x>.nr0.htm` · Federal Register API · World Bank API | `api.bls.gov` (robots)† |
| Release lifecycle | `endoflife.date/api/<product>.json` (tier 3: confirm a deciding date on the maker's release) | very large docs pages (navigation only)† |
| Steam | `store.steampowered.com/api/appdetails?appids=<id>` · the store page · `appreviews/<id>?json=1` (flaky) | `api.steampowered.com` (robots)†: no fetch route for live player counts |
| Encyclopedia | `en.wikipedia.org/wiki/<Title>` (tier 3, background only) | REST summary and `api.php` (client error)† |
| Community | Discourse `/latest.json`, `/t/<id>.json`† · HN `hn.algolia.com/api/v1/search` | Stack Exchange API (site blocked) · Reddit (`hard-sources.md`) |
| Product | saferproducts.gov recall API (tier 2) · independent lab pages such as rtings.com (tier 3, flaky) | — |
| Docs site | `/llms.txt` where the site publishes one | — |
| App store search | `itunes.apple.com/search?term=<q>&entity=software&limit=8` (keep `limit` small) | — |
| Domain registry | RDAP of the registry itself: Verisign (.com, .net), Google Registry, CentralNic (2026-12-06) | `rdap.org` and the .org / Identity Digital servers (refused 2026-12-06) |

When a bulk fetch is refused, fetch one page at a time; never route around the refusal. A family
that is not listed runs the ladder from rung 3.

**Routes the user sets up.** Some documented APIs refuse the fetch tool under robots.txt (arXiv's
API, BLS, E-utilities, the Steam Web API). The skill never reaches them another way. Where the user
wants one, the user installs and authorises a client, like `gh`, after checking it (trustwarden,
when installed). Once connected it is rung 1, at the provider's own pace (arXiv: one request every
three seconds; NCBI: three a second without a key; SEC: a declared user agent).

## 4. The stop rule

| Outcome | What it means | Next step |
|---|---|---|
| Robots refusal, site block, bot challenge or captcha, login or paywall, 403 | a refusal | stop on that URL; never retry it, never reach it another way; next rung |
| 429 | a rate limit | at most one retry, after other work; a second 429 is a refusal |
| JavaScript-only, too large, empty | not a refusal | ladder rung 4 (same publisher's other format) |
| 404 or moved | not a refusal | one search for the same publisher's current page; else next rung |
| Cross-host redirect | not followed | recorded; read the product from its own host |

**Host breaker:** two refusals from one host in a run end fetching from that host for the run;
the claims it held go down the ladder. Every refusal is an attempt in the product (URL, outcome,
date).

## 5. Refresh

Upkeep, not part of a user's run. Fetch one address per first route and per avoid route, once each.
A first route that failed on two refreshes moves to avoid; an avoid route that reads cleanly twice
may move back; a host that keeps refusing gets a row. Update the rows and the two dates (the stamp
at the top and the line above the table) together. The tries behind the table and the script that
scores them are in `evals/fixtures/` (`python evals/fixtures/source_eval.py --help`).
