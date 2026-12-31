# Ready to go public?

Read this for `ready`: a repo is about to become public, or a release is about to be tagged. The question is what the world sees the moment it happens.
The answer is READY or NOT READY, with one line per blocker. The user changes the visibility, never this skill.

## 1. The whole history

Run `python scripts/shield_scan.py scan <repo> --history --identities` with the private names list. Every old commit, path, branch name and tag becomes
public too, so a hit in any of them blocks. Rewrite history before the change, while no stranger has a copy. Replace a key first, whatever the rewrite does.
`owner-name: NOT-RUN` and `gitleaks: NOT-RUN` block as well. So does an `exposure` hit in code that ships.

For a release, scan the whole tree of tracked files, also in a private repo. A check on each commit sees only what changed. It misses text that was there
before the check.

## 2. Files that must not be there

Read the names from `git ls-files`:

- environment and key files: `.env*` (a `.env.example` without real values is fine), `*.pem`, `*.key`, `*.p12`, `*.pfx`, `id_*` without `.pub`, files named
  after passwords or tokens;
- local files: editor and AI tool settings with paths of one computer, caches, databases, logs, `settings.local.json` and the like;
- large files that the licence does not cover.

A file found here and in history needs a rewrite, not only a delete.

## 3. Files that should be there

A missing one is a remark, not a blocker, unless the user says so:

- LICENSE, with the same licence in the package files. A mismatch blocks, because nobody can tell which one holds.
- README that says what the project is and how to run it.
- SECURITY.md, or another private way to report a weakness.
- .gitignore that covers the files of part 2.

## 4. Internal references

Read what the scan left alone for things a pattern cannot know: addresses of private systems, links to a private tracker or chat, computer names, internal
code names, a comment that names a person or a customer. Give file and line.

## 5. Automatic jobs that strangers can start

Anyone can open a pull request on a public repo. Read every workflow file. These block:

- a `pull_request_target` or `workflow_run` job that runs the pull request's code with secrets in reach;
- a pull request job on the user's own computer (a self-hosted runner).

These are remarks: secrets in a job that a pull request starts, actions pinned to a tag instead of a commit, and a job with more rights than it needs.
trustwarden checks the actions themselves. gatewarden checks the permission rules and hooks inside the repo.

## 6. Code from elsewhere

Copied code keeps its licence and its notice. A copied folder without a licence, or with one that forbids sharing, blocks.

## 7. The answer

```
READY | NOT READY, <repo> at <commit>
Blockers: <check, place, the way to fix it>
Remarks: <what does not block>
NOT-RUN: <each check that did not run, and why>
```

READY needs a clean history scan with the names list and no blocker. A file or workflow that nobody read, `not_scanned` included, blocks until someone has
looked at it. A check that does not apply is named with the reason.

**After the change**, clone the public address without a sign-in into an empty folder outside every repo
(`git -c credential.helper= clone <https address>`). Scan it with `--history --identities`, and compare its last commit with the one the user approved.
Tell the user at once when something differs. No clone: a NOT-RUN line.
