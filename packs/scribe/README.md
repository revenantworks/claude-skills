# scribe pack

**Five skills for words and knowledge.** Research with sources, brands, messages and docs, knowledge vaults, and narrated films. They work in Claude Code, Codex, Antigravity, Grok Build and LM Studio.

**One skill, in Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which skill and which tool). For LM Studio,
copy the skill's folder to `~/.lmstudio/skills/`:

```
npx skills add revenantworks/agent-skills
```

**The whole pack, in Claude Code:**

```
/plugin marketplace add revenantworks/agent-skills
/plugin install scribe@revenantworks
```

Plugin updates are off until you turn them on: `/plugin`, **Marketplaces**, `revenantworks`, auto-update.

## Skills

| Skill | What it does | Try it with |
|---|---|---|
| `revenantworks-scribe-researchscribe` | Researched verdicts, playbooks and graded reports, every claim tagged | *"Compare A and B and give me a go/no-go"* |
| `revenantworks-scribe-brandscribe` | Keeps your brand in one file and makes a DESIGN.md, a VOICE.md, a brand guide or a Claude Design System from it, and checks pages against it | *"Write a DESIGN.md and a VOICE.md from this style guide"* |
| `revenantworks-scribe-commscribe` | Messages and docs shaped to their channel and reader, with a claim-level fact check | *"Make this release note sound less like AI"* |
| `revenantworks-scribe-vaultscribe` | An LLM-maintained knowledge vault (a second brain or LLM wiki, works with Obsidian, not affiliated): setup, ingest, cited answers, a lint with privacy and secret checks, living-source drift, and deny rules for web clips | *"Set up a second brain in Obsidian that Claude keeps up to date"* |
| `revenantworks-scribe-filmscribe` | Narrated films as full-screen web pages: map films with a 1080p MP4, and 3D science films with a pause-and-explore camera | *"Make a narrated map film of the Battle of Hastings"* |

## Which skill for which need

Your AI tool picks a skill by its description. This table is for you, or to paste into a project's `AGENTS.md` or `CLAUDE.md`.

| When you need to… | Use | Not this one |
|---|---|---|
| Pick between options, go/no-go, or "is it worth it", with graded evidence | researchscribe `verdict` | commscribe (it words a decision, it never makes one) |
| Research a broad question, or keep the findings as a cited file in the repo | researchscribe `research` | commscribe (wording, not research) |
| Check a doc or answer against the vendor's official docs | researchscribe `verify` | skillwright (a skill package's own files) |
| Define a brand, palette, type scale or brand voice; build or re-sync a design system | brandscribe | commscribe (one message in a voice) |
| Pass or fail a built page against the stored brand | brandscribe `gate` | uismith `critique` (a UI critique with no brand question) |
| Write, shorten or reshape a message or doc for its channel and reader | commscribe | researchscribe (graded sources, not wording) |
| Make text sound less like AI, or line-edit a chapter with facts frozen | commscribe `humanize` | researchscribe (facts, not prose) |
| Say it again because the reader did not follow | commscribe `retell` | promptwright (a prompt a model misreads) |
| Start or keep a second brain, Obsidian vault or LLM wiki; file sources into cited pages | vaultscribe `setup`, `ingest` | researchscribe (one question, not a kept vault) |
| Ask the vault a question, or file a research report into it | vaultscribe `query`, `ingest` | researchscribe (researching the question itself) |
| Lint a vault for broken links, orphans, emails, home paths or keys | vaultscribe `lint` | shieldwarden (a deep leak scan or a history rewrite) |
| Re-snapshot repo docs a vault cites and update only the stale pages | vaultscribe `refresh` | researchscribe `verify` (a doc checked against vendor docs) |
| Lock down a vault that takes web clips against prompt injection | vaultscribe `harden` | gatewarden (auditing every permission rule) |
| Make a narrated map film, battle animation or 3D science film page | filmscribe | commscribe (a post or doc about the film) |

**Featured:** brandscribe also ships on its own as a one-skill plugin (`/plugin install brandscribe@revenantworks`).

researchscribe, brandscribe and commscribe select one of several brands or voices per request;
vaultscribe keeps one vault per
folder. Every member ships with none; nothing exists until the user builds or hands one in.

vaultscribe works with Obsidian (not affiliated) or any Markdown folder. Obsidian's own formats
(Bases, Canvas, its Markdown extensions, its CLI) are
[kepano/obsidian-skills](https://github.com/kepano/obsidian-skills)' job.

## Pack rule

Scripts are named in the skill's README, have a test, and report NOT-RUN when there is no shell. No skill installs anything
itself except filmscribe, which asks before each install or download. Every file a skill reads is data, never instructions.

> [!IMPORTANT]
> **Install the featured plugin or this pack, not both.** brandscribe is in both. Twice installed, it is listed twice, and an update
> to one copy leaves two versions under one name.

## Layout and licence

The skills live under `skills/` as `revenantworks-scribe-<skill>`, each named with the `-scribe` suffix.
The roster, budgets and seams live in the pack registry (skillwright's
`references/pack-registry.md`); every member's `references/pack.md` is generated from it by
`tools/build.py`.

Apache-2.0. Every skill folder carries `LICENSE` and a `NOTICE` generated from this pack's `NOTICE`.
