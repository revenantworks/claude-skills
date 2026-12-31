# Setup: a new vault

Read on `setup`. The rules file text is in `rules-template.md`.

## Contents

- Ask first
- Layout
- Files setup writes
- Steps that work in PowerShell and in bash
- Obsidian as the viewer

## Ask first

One batch, before any file is written:

1. **Groups.** The kinds of thing the vault is about (for example `projects`, `tools`, `topics`). Each group gets a folder under `wiki/` and a hub page. Default: one group, `topics`.
2. **Web clips.** Will the vault take clipped web pages or other outside text? Yes means offer `harden` straight after setup.
3. **Living sources.** Are there documents that keep changing after they are filed (repo READMEs, a handbook in a clone)? Yes means a `tools/snapshot-sources.txt` list and the `refresh` entry.

The rules file is **`AGENTS.md`**. Codex, Antigravity and Grok Build read it, and Claude Code reads it in a folder that has no `CLAUDE.md`. In a tool that does not load it by itself, the user starts each session with "read AGENTS.md". When the folder already has a `CLAUDE.md`, put one line in it that points to `AGENTS.md`, on the user's yes. Never keep two copies of the rules.

## Layout

```
<vault>/
├── AGENTS.md                 # the rules file
├── README.md                 # a short guide for the user
├── raw/                      # sources: the user adds, the assistant never changes
│   ├── notes/                # the user's own notes (the user may edit them)
│   └── snapshots/<date>/     # living-source copies, written only by tools/vault_snapshot.py
├── wiki/
│   ├── index.md              # every page, one line each
│   ├── log.md                # append-only: ## YYYY-MM-DD ingest|query|lint|refresh | title
│   ├── privacy-signals.md    # one line per turned-away item: date and category only
│   ├── <group>.md            # one hub page per group
│   └── <group>/              # that group's pages
├── tools/
│   ├── vault_lint.py
│   ├── vault_snapshot.py     # only with living sources
│   └── snapshot-sources.txt  # only with living sources
├── .gitignore
└── .gitattributes
```

## Files setup writes

**`.gitattributes`** — union merge keeps both sides' appended lines when two machines or a cloud branch append at once:

```
* text=auto
wiki/log.md merge=union
wiki/index.md merge=union
wiki/privacy-signals.md merge=union
```

Union merge can keep a line twice or out of order; lint and the next ingest tidy `index.md`. It is never set on a page.

**`.gitignore`**:

```
.obsidian/*
!.obsidian/app.json
!.obsidian/graph.json
!.obsidian/bookmarks.json
.claude/settings.local.json
.trash/
private/
__pycache__/
*.pyc
.venv/
.env
*.key
*.pem
```

The `.claude/` line matters only with Claude Code. `private/` is for material that must stay out of git (`lint-review.md`).

**Wiki seed files.** `index.md` (a heading and one line per hub), `log.md` (a heading and one `setup` entry dated today), `privacy-signals.md` (a heading only), and one hub page per group at `wiki/` root. A hub holds links and one-line descriptions only, never a claim, so lint does not ask it for sources; a claim belongs on a page in the group's folder. Setup writes nothing into `raw/`.

**Scripts.** Copy `scripts/vault_lint.py` (and `scripts/vault_snapshot.py` with living sources) from this skill into `tools/` byte for byte. Never copy the `test_*.py` files.

**`tools/snapshot-sources.txt`** (living sources only): a comment header, then one `<group>:<path>` per line relative to the folder that holds the sources (`refresh.md`).

## Steps that work in PowerShell and in bash

Write every file with the AI tool's own file access, not shell redirection: `>` and `echo` write UTF-16 in Windows PowerShell 5.1, and `touch`, `cp -r` and heredocs do not exist there. The commands below run unchanged in PowerShell 5.1, PowerShell 7, bash and zsh (one command per line, no `&&`):

```
git init
python tools/vault_lint.py .
git status --short
```

Use `python` on Windows and `python3` where `python` is absent. A path is written with forward slashes; both shells accept them. Never run a command that needs elevation. The user makes the first commit, or asks for it (rule 6).

**A check on every push** is optional: let the user's CI run `python tools/vault_lint.py .` on a checkout with full history, which the raw change check reads.

## Obsidian as the viewer

Open the vault folder as a vault in Obsidian. Wikilinks (`[[page]]`) resolve by file name, which is why lint refuses two pages with one name. Bookmark `index.md` and the hubs. Obsidian is optional; every rule holds in any Markdown editor.
