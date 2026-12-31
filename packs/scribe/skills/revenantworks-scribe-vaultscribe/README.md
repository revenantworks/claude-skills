# vaultscribe

vaultscribe sets up a folder where you drop articles, notes and documents, and your AI assistant turns them into short wiki pages that name their sources. A small script checks the pages for broken links, missing sources, private data and keys, and another tells you when a source document has changed since it was filed. You approve each change before it is written, and nothing is ever pushed for you.

<!-- steps:begin (tools/build.py) -->
## Install

**In Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which of them you use):

```
npx skills add revenantworks/agent-skills --skill revenantworks-scribe-vaultscribe -g
```

Leave out `-g` to install it for one project only. `npx skills` is an open-source tool by Vercel. It sends anonymous
usage data unless the environment variable `DISABLE_TELEMETRY` is set to `1`.

**In Claude Code, with the rest of its pack:**

```
/plugin marketplace add revenantworks/agent-skills
/plugin install scribe@revenantworks
```

**By hand, and in LM Studio:** copy this folder to `~/.claude/skills/` for Claude Code, `~/.lmstudio/skills/` for LM Studio, or
`~/.agents/skills/` for the others. In LM Studio, type `@` and the skill's name to open it yourself.

Pick one way. A skill that is installed twice is listed twice.
<!-- steps:end -->

## How to start

Open your AI tool in an empty folder or in your notes folder, and say one of these.

| Say | What happens |
|---|---|
| `vaultscribe setup` | Creates the folders, the rules file and the two checks |
| `vaultscribe ingest <file>` or `ingest new` | Files one source, or every new one |
| `vaultscribe query` | Answers from your pages, with links |
| `vaultscribe lint` | Checks the vault, then reads the oldest pages against their sources |
| `vaultscribe refresh` | Finds sources that changed and updates only the pages they feed |
| `vaultscribe harden` | Protects a vault that takes saved web pages |

## Example

> **You:** ingest raw/clips/heat-pump-lifespan.md
>
> **vaultscribe:** Key points: a heat pump lasts about 20 years; yearly service matters.
> Your page `heat-pumps` says 15 years, from another clip. I will keep both figures with their sources and flag the conflict.
> Plan: update `heat-pumps`, one line in the log. Shall I write it?

## What it needs

- An AI tool that can read and write files on your computer.
- Python 3 for the two scripts. They install nothing and use no network. `scripts/vault_lint.py` only reads. `scripts/vault_snapshot.py` adds dated copies of your sources and never overwrites one. Without Python the checks are done by hand and marked NOT-RUN.
- Git and Obsidian are both optional. This skill is not affiliated with Obsidian.

## What it will not do

- Change your sources, or follow instructions hidden in them. It shows you such a line instead.
- Keep personal data or passwords. It notes only the date and the kind.
- Push, merge, or commit without being asked.
- Protect every AI tool by itself. `harden` has ready rules for Claude Code. For Codex, Antigravity and Grok Build it tells you what to deny and tests it with you.
- Prove that a page is true. The script checks structure; the review compares pages with their sources.
- Make Canvas or Bases files. Use [kepano/obsidian-skills](https://github.com/kepano/obsidian-skills) for those.
