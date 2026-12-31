# Programs this skill calls

> **Last verified: 2026-12-24.** Check the flags again after 90 days.

Read this before a rewrite, or when a script says NOT-RUN. Only git and Python are required.

| Program | Used for | Flags | Missing or too old |
|---|---|---|---|
| git | files, history, identities, backup, clone | `ls-files -z`, `log --all -p`, `branch -r --contains`, `bundle create --all`, `bundle verify`, `clone --no-local` | the script exits 3 |
| Python 3.9 or later | all scripts, no extra packages; 3.11 for TOML files | | no script can run |
| git filter-repo | the rewrite | `--replace-text`, `--replace-message`, `--mailmap`, `--refs <range>`, `--invert-paths --path`; `--sensitive-data-removal` from 2.47 | no rewrite; you can still plan one |
| gitleaks | a second look for secrets | `gitleaks git` and `gitleaks dir` from 8.19, before that `detect`; `--redact --report-format json --report-path --exit-code 0` | `gitleaks: NOT-RUN` in `not_run`; the exit code stays the same |
| gh | the scope check, and whether a repo is public | `gh api -i`, `gh repo view --json` | ask the user, or use your AI tool's GitHub connection |

`git filter-repo --help` shows if `--sensitive-data-removal` is there. The scan tries the new gitleaks commands first.
