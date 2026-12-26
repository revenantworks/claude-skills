# Refresh living sources

Read on `refresh`. A living source keeps changing after it is filed: a repo's README, a runbook,
a handbook kept in a clone. The vault never cites the live file. It cites a dated copy under
`raw/snapshots/<date>/`, and `vault_snapshot.py` tells when that copy has gone stale.

## Contents

- The source list
- Check
- Refresh
- Adding a source
- Hand checklist (no shell)

## The source list

`tools/snapshot-sources.txt`, one `<group>:<path>` per line, `#` for a comment:

```
# Living sources that tools/vault_snapshot.py copies into raw/snapshots/<date>/.
# <group> is a folder under the sources root (a repo clone); <path> is relative to it.
team/handbook:README.md
team/handbook:docs/onboarding.md
team/tools:README.md
```

A line that is absolute, holds a drive letter or a second colon, or climbs out with `..` is refused, and nothing is copied (exit 2). The list names only documents the user trusts and owns; a public web page is a clip, not a living source.

## Check

```
python tools/vault_snapshot.py --check --root <sources root>
python tools/vault_snapshot.py --check --root <sources root> --expect team/handbook,team/tools,team/site
python tools/vault_snapshot.py --check --root <sources root> --ref origin/main
```

A clone's files can stand behind its remote or hold unfinished edits. So with clones run `git fetch` in each one first, then give the check and the copy the same `--ref origin/main` (`origin/HEAD` when their main branches differ in name): a clone is read at that commit, any other group from its folder, and a `from:` line per group says which. When a fetch fails or is refused, do not retry: name the group and say that its copy is as old as its last fetch. A clone without the ref is a usage error and nothing is copied; never drop `--ref` to get past it without telling the user. An older `tools/` copy that does not know `--ref` is replaced by this skill's on the user's yes.

`--root` is the folder holding every group (`~` is accepted in both shells). It writes nothing and compares the newest snapshot with the originals, line endings set aside:

| Line | Means | Next |
|---|---|---|
| `CHANGED: <line>` | The original differs from its snapshot | Refresh, then update the pages that cite it |
| `NOT-IN-SNAPSHOT: <line>` | Listed after the newest snapshot was taken | Refresh; no page cites it yet, so offer an ingest |
| `GONE: <line>` | The original no longer exists (with `--ref`: not at that commit) | Tell the user; pages keep citing the old snapshot until the user decides |
| `NEW-REPO: <group>` | A group named in `--expect` that no line covers | Offer to add its main doc to the list |
| `snapshot <date>: N stale` | The summary | — |

Exit 0 fresh, 1 stale, 2 usage error, 3 NOT-RUN (no snapshot yet).

## Refresh

1. **Check** (above) and show its lines.
2. **Snapshot**: `python tools/vault_snapshot.py --root <sources root>`, with the check's `--ref`. It writes `raw/snapshots/<today>/…` byte for byte. Run again the same day, it adds only listed files that folder lacks, and refuses when it lacks none; no copy is ever overwritten. `--dry-run` lists what it would copy.
3. **Find the affected pages**: every page whose `sources:` cites any earlier snapshot of a `CHANGED` line: search `wiki/` for the source's `<group>/<path>`, whatever the date in front of it. Pages that cite only unchanged sources are not touched, not re-read and not re-dated, except those the search for a lifted rule finds (step 4).
4. **Plan**: per affected page, the claims that changed (old text, new text, from the two snapshot copies) and the source line repointed at the new snapshot. A newer copy of the same source is an update, not a second source disagreeing, so the claim is updated in place and the plan shows old and new text; when the user wants the history on the page, the old line stays marked `superseded` with its snapshot date. A claim that another source still supports keeps both, and a rule or decision that the new copy replaces or lifts is searched for in the whole wiki, both per `ingest-query.md` (Conflicts).
5. **Execute on the user's yes**, then one log entry: `## YYYY-MM-DD refresh | snapshot <date>`, one line per page updated.
6. **Lint**, and report the count and its `GAP:` and `MISS:` lines (`lint-review.md`, Real questions).
7. **Check once more** when the pass took hours (fetch first; once, not a loop). Name each source that moved meanwhile, and the pages that cite it, in the log. Today's copy is never overwritten and a page cites only what a copy holds, so those pages are looked at again from the next dated snapshot.

Older snapshot folders stay as they are: they are evidence for the pages that cited them. Pruning one is the user's call and needs every page moved off it first.

## Adding a source

A new living source is one list line, then a refresh (its line shows `NOT-IN-SNAPSHOT` until then), then an ingest of the new snapshot copy.

## Hand checklist (no shell)

Say `vault_snapshot.py: NOT-RUN (no shell)`. With file tools only: for each list line, read the original and the newest snapshot copy and compare them; report `CHANGED`, `GONE` or `NOT-IN-SNAPSHOT` the same way, labelled a hand check. Without a shell no snapshot is taken: the user copies the files into a new dated folder, or the refresh waits.
