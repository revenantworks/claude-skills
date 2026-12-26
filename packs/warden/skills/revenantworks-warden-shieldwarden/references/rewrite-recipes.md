# Rewrite recipes

Loaded for `plan`, `rewrite`, `land` and `after`. Flags that move between releases live in
`tool-surface.md`; check it first. Every recipe works on a **fresh clone in a scratch folder
outside every repo**, never on the working checkout. `<outside>` below is such a folder.

**These steps bind any rewrite, not only this skill's.** A sweep once wrote its own rewrite script:
filter-repo ran in a TEMP mirror, the commit map stayed there for cleanup to delete, and no record
was re-pointed, so the next session found every run record citing ids that no longer existed
(observation 0336). Whoever writes the script copies the map in the same command as the rewrite and
ends with `after`. If someone else's script already ran, rescue `.git/filter-repo/commit-map` from
its clone before anything cleans it up.

**Commands for the user.** The auto-mode classifier refuses a history rewrite (`filter-branch`,
`filter-repo`) as destructive, so the user runs it. Hand it over as a plain-shell line without a `!`
prefix: a pasted `!` stops a PowerShell window with an error (observation 0360). Give the `!` form
as well only when the user runs it inside the Claude prompt.

## Contents

- Before anything: secrets
- Plan: measure and pick the mode
- Gate 1: the backup bundle
- Emit the inputs
- Gate 2: rewrite a fresh clone
- Gate 3: verify
- Gate 4: the user's go
- Land
- After

## Before anything: secrets

A rewrite removes a secret from the history you control, not from any clone, fork, cache or log
that already has it. The user rotates or revokes the secret first. Once it is revoked, a rewrite
is generally not needed for it: rewrite for what cannot be revoked, such as a name, a path, an
email or client data. When a revoked secret is the only hit, the plan says so and the rewrite is
the user's choice. The plan states this even when no secret was found, so the reader knows it was
checked. How to rotate (where the credential lives, the user's issue and revoke steps, the swap)
is keywarden's runbook; shieldwarden names it and keeps the rotation-first rule.

## Plan: measure and pick the mode

1. `python scripts/shield_scan.py scan <repo> --history --identities --json` (the names
   list resolves from the private folder; confirm `owner-name` is not NOT-RUN). Record counts
   by rule, never values.
2. For each flagged commit, `git -C <repo> branch -r --contains <commit>`.
   - Every list empty: **local mode**. The leak never left the machine.
   - Any list non-empty: **published mode**.
3. Name the branches and tags the rewrite touches. A leak on a branch nobody pushed is a
   local-mode rewrite even when other branches are published.

## Gate 1: the backup bundle

    git -C <repo> bundle create <outside>/pre-rewrite.bundle --all
    git -C <repo> bundle verify <outside>/pre-rewrite.bundle

The bundle is the undo. Keep it until `after` closes, then the user decides. Record each
branch's origin tip now (`git -C <repo> ls-remote origin <branch>`) as `<base-sha>`: the land
step leases on it.

## Emit the inputs

    python scripts/shield_scan.py emit <repo> --out <outside>/filters \
      --mailmap-to "Name <no-reply address>"

Writes `replace-text.txt`, `replace-message.txt` and, with `--mailmap-to`, `mailmap.txt`.
Account segments become `<user>` (or `user` in slugs and home folders), names become the
names list's replacement (default "the user"), emails and secrets become `***REMOVED***`.
The script prints paths and counts only. Read the files only if a line must be judged, and
never paste them anywhere.

## Gate 2: rewrite a fresh clone

    git clone --no-local <repo> <outside>/clone

**Local mode** (start at the last pushed commit, so published history is untouched):

    git -C <outside>/clone filter-repo --refs <upstream>..<branch> \
      --replace-text <outside>/filters/replace-text.txt \
      --replace-message <outside>/filters/replace-message.txt \
      --mailmap <outside>/filters/mailmap.txt

**Published mode** (every ref that carries the leak), from the parent of the first commit that
added the leaking blob:

    git -C <outside>/clone filter-repo --refs <first-leak-commit>^..<branch> \
      --replace-text <outside>/filters/replace-text.txt \
      --replace-message <outside>/filters/replace-message.txt \
      --mailmap <outside>/filters/mailmap.txt

Range it by default (#0687). filter-repo drops the `gpgsig` header of every commit it
re-exports, so a whole-history run gives every signed commit (host web merges, bots) a new id
with identical files, and every descendant follows: one rewrite changed 874 ids where the leak
touched 408. Before the force push, compare the commit map's changed count with
`git rev-list --count <first-leak-commit>^..<branch>`; more changed ids than that is a stop.

Add `--sensitive-data-removal` when the installed filter-repo supports it (see `tool-surface.md`);
it reports the first changed commits and what the host must purge. Both recipes use `--refs`,
which turns off the fetch of all refs that the option does alone: pull-request refs are not
rewritten, so name them in the purge request. Use the push block under Land, not the push line the
option prints. To drop a whole file instead of editing lines: `--invert-paths --path <file>`. The
emitted files change text only. For a hit marked `path` or `history-path`, add `--path-rename
<old>:<new>`; for `ref`, rename the branch (`git branch -m`) or add `--tag-rename <old>:<new>`.

**Keep the commit map.** filter-repo writes `<outside>/clone/.git/filter-repo/commit-map`
(one `old new` pair per line). Copy it beside the bundle in the same command as the rewrite, so no
script that copies the rewrite line can drop the copy:

    git -C <outside>/clone filter-repo <the flags above> && cp <outside>/clone/.git/filter-repo/commit-map <outside>/commit-map.txt    (PowerShell: Copy-Item)

`git filter-branch` writes no map; pair `git rev-list` of the old and new branch in order instead,
and check the pair count against the commit count before trusting it.

Old ids cited in tracked records (ledgers, handoffs, changelogs, run records, issue text in a
repo) stop resolving after the rewrite. The map is how they are found and fixed in `after`.

## Gate 3: verify

    python scripts/shield_scan.py verify <outside>/clone \
      --bundle <outside>/pre-rewrite.bundle

Exit 0 and an empty `not_scanned`, or stop until you clear each file by hand. Then run the repo's own
build and tests in the clone, and compare commit counts per branch with the plan. An unexplained
change is a stop.

## Gate 4: the user's go

Show: mode, branches and tags touched, counts by rule before and after, the build and test
result, and what the host keeps after the push (pull-request refs, pull request and
issue edit history, cached commit views, forks). Then the command block below. Wait for an explicit go.

## Land

The skill never pushes.

**Local mode.** Bring the rewritten commits back to the working checkout (for example
`git -C <repo> fetch <outside>/clone <branch>` and a fast-forward reset of the unpushed
branch after the user's go), then the ordinary push goes through the repo's normal gated
path.

**Paths that must stay on disk.** A rewrite that drops paths from history (`--invert-paths`, or
`filter-branch --index-filter 'git rm --cached ...'`) also removes them from the working tree when
the checkout moves to the rewritten HEAD. Never tell the user "they stay on disk, now ignored": 3123
logs vanished that way (observation 0360). End the land with the restore and the count, from the
pre-rewrite ref (`refs/original/...` after filter-branch, or the bundle):

    python scripts/rewrite_tools.py restore --ref <pre-rewrite ref> --repo <repo> <path> ... --apply

It prints `expected N = present N`; any other count is a stop.

**Size before a batch push.** Before pushing many commits at once, measure the new blobs, so a host's
per-file limit (100 MB on GitHub) stops the push here and not at the host:

    python scripts/rewrite_tools.py push-size --repo <repo> [--range <upstream>..<branch>] [--limit-mb 100]

It lists the five largest new blobs and the total, and exits 1 when one is over the limit.

**Published mode.** Hand the user one block, branches and tags by name, never `--mirror`.
The clone still has `<repo>` as its origin, so the block re-points it first.
Each lease names the origin sha the clone was built from (`<base-sha>`, recorded at Gate 1), so
the push refuses when anyone landed on that branch since the prep:

    cd <outside>/clone
    git remote set-url origin <remote-url>
    git push --force-with-lease=<branch-1>:<base-sha-1> origin <branch-1>
    git push --force-with-lease origin <tag-1> <tag-2>

**The freeze must reach every writer** (#0686). A `PAUSED` file stops routines only; an
interactive session merged a pull request onto a frozen repo hours after the prep, and the
planned push would have dropped it. Between prep and push: tell the user to hold merges on that
repo in every open session; right before the push, run `git ls-remote origin <branch>` and
compare it with `<base-sha>`. Any difference is a stop: re-run the prep from Gate 1 on the new
tip, never push the old clone. The named lease above is the barrier when the check is skipped.

**Clean start: carry the bindings before the first push** (observation 0436). Rebuilding a repo
under its old name (rename the old one to `<name>-old`, create a new one) moves everything bound
to the repo itself, not its name, to the `-old` copy: claude.ai project connections, secrets and
variables, branch protection, Dependabot and security settings, webhooks and app installs. Before
the new repo's first push, list the old repo's secrets and variables by name (`gh secret list`,
`gh variable list`), set each on the new repo from a local source or ask the owner (never print a
value), and re-apply the security settings: a CI that reads a guard secret fails closed on the
first push without it.

## After

1. Re-clone every copy of the repo: the rig checkout, worktrees, other machines, cloud
   routine clones. An old clone pushes the leak straight back. A checkout re-synced in place
   (`git reset --hard origin/<branch>`) is first read with `git status --porcelain`: a modified
   tracked file is shown and committed or saved before the reset, never counted and then
   overwritten (#0687).
2. Owner steps at the host: ask support to purge cached views and pull-request refs that
   still reference old commits; delete the old revisions in the edit history of a pull request or
   issue text that held the leak; review forks; turn on the email-privacy setting that keeps
   a private address out of web commits; confirm push protection is on.
3. Confirm each leaked secret is revoked, not only replaced.
4. **Re-point cited ids (a gated step).** List the records that cite a rewritten id, in every
   repo and run folder the user names (run records and briefs live outside the rewritten repo too):

       python scripts/rewrite_tools.py repoint --map <outside>/commit-map.txt <dir> [<dir> ...]

   It counts the old ids per file, full and the 7-character short form, and lists a cited id with
   no map row (a commit the rewrite dropped) and a short id two old commits share; those are fixed
   by hand, never guessed. With the user's yes, add `--apply`: it rewrites bytes, so each file
   keeps its own line endings, checks replaced = found, searches again and exits 1 unless none is
   left. Commit the edits as one ordinary commit per repo through its normal gated path. The map
   file itself sits outside every repo.
5. Delete `<outside>/filters` once the user confirms the rewrite landed. Keep the bundle and
   the commit map until the user says otherwise.
6. Record counts only: rules, commits rewritten, refs pushed, cited ids re-pointed. No values,
   no fingerprints of names in a tracked file.
7. **After a clean start, re-point every connection.** List every claude.ai project and routine
   that names the repo, each with the line "remove and re-add the connection" (a project connects
   by repo id, so it keeps reading the frozen `-old` copy with no error). The `-old` repo is
   deleted only once no binding points at it (observation 0436).
