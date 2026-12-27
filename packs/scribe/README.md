# scribe pack

**Six scribes for words and knowledge: research verdicts, brands, messages, story canon, knowledge vaults and narrated films.** On
the `-scribe` motif, standard profile. The current version is in `.claude-plugin/plugin.json`.

```
/plugin marketplace add revenantworks/claude-skills
/plugin install scribe@revenantworks
```

Updates are off until you turn them on: `/plugin`, **Marketplaces**, `revenantworks`, auto-update.

## Skills

| Skill | What it does | Try it with |
|---|---|---|
| `revenantworks-scribe-researchscribe` | Researched verdicts, playbooks and graded reports, every claim tagged | *"Compare A and B and give me a go/no-go"* |
| `revenantworks-scribe-brandscribe` | Brand definitions built into a live Claude Design System (and re-synced when the brand changes), DESIGN.md and VOICE.md and drift audits | *"Turn this style guide into a Claude Design System"* |
| `revenantworks-scribe-commscribe` | Messages and docs shaped to their channel and reader, with a claim-level fact check | *"Make this release note sound less like AI"* |
| `revenantworks-scribe-lorescribe` | A fiction project's story bible and canon checks | *"Check this chapter against the story bible"* |
| `revenantworks-scribe-vaultscribe` | An LLM-maintained knowledge vault (a second brain or LLM wiki, works with Obsidian, not affiliated): setup, ingest, cited answers, a lint with privacy and secret checks, living-source drift, and deny rules for web clips | *"Set up a second brain in Obsidian that Claude keeps up to date"* |
| `revenantworks-scribe-filmscribe` | Narrated films as full-screen web pages: map films with a 1080p MP4, and 3D science films with a pause-and-explore camera | *"Make a narrated map film of the Battle of Hastings"* |

## Which skill for which need

Paste this table into a project's CLAUDE.md to route requests without loading every description.

| When you need to… | Use | Not this one |
|---|---|---|
| Pick between options, go/no-go, or "is it worth it", with graded evidence | researchscribe `verdict` | commscribe (it words a decision, it never makes one) |
| Research a broad question, or keep the findings as a cited file in the repo | researchscribe `research` | lorescribe (fiction canon only) |
| Check a doc or answer against the vendor's official docs | researchscribe `verify official` | skillwright (a skill package's own files) |
| Define a brand, palette, type scale or brand voice; build or re-sync a design system | brandscribe | commscribe (one message in a voice) |
| Pass or fail a built page against the stored brand | brandscribe `gate` | uismith `critique` (a UI critique with no brand question) |
| Write, shorten or reshape a message or doc for its channel and reader | commscribe | researchscribe (graded sources, not wording) |
| Make text sound less like AI, or line-edit a chapter with facts frozen | commscribe `humanize` | lorescribe (canon, not prose) |
| Say it again because the reader did not follow | commscribe `retell` | promptwright (a prompt a model misreads) |
| Keep a story bible, check a chapter against canon, set naming rules | lorescribe | researchscribe (real-world facts for a story) |
| Brief a local model on a scene with its shape and beats | lorescribe `brief` | lmstudiorunner (running the brief) |
| Start or keep a second brain, Obsidian vault or LLM wiki; file sources into cited pages | vaultscribe `setup`, `ingest` | lorescribe (fiction canon, not real-world knowledge) |
| Ask the vault a question, or file a research report into it | vaultscribe `query`, `ingest` | researchscribe (researching the question itself) |
| Lint a vault for broken links, orphans, emails, home paths or keys | vaultscribe `lint` | shieldwarden (a deep leak scan or a history rewrite) |
| Re-snapshot repo docs a vault cites and update only the stale pages | vaultscribe `refresh` | researchscribe `verify` (a doc checked against vendor docs) |
| Lock down a vault that takes web clips against prompt injection | vaultscribe `harden` | gatewarden (auditing every permission rule) |
| Make a narrated map film, battle animation or 3D science film page | filmscribe | commscribe (a post or doc about the film) |

**Featured:** brandscribe also ships on its own as a one-skill plugin (`/plugin install brandscribe@revenantworks`).

researchscribe's saved research workflow ships as `/scribe:research` (the plugin's `workflows` field
points at the member's `workflows/` folder).

researchscribe, brandscribe and commscribe select one of several brands or voices per request;
lorescribe keeps one canon per universe and pins it across repos; vaultscribe keeps one vault per
folder. Every member ships with none; nothing exists until the user builds or hands one in.

vaultscribe works with Obsidian (not affiliated) or any Markdown folder. Obsidian's own formats
(Bases, Canvas, its Markdown extensions, its CLI) are
[kepano/obsidian-skills](https://github.com/kepano/obsidian-skills)' job.

**Capstone:** the Herald Run in `capstone/` takes one decision from a graded verdict to a gated
announcement in the right voice.

## Pack rule

A member may carry scripts when they are declared — standard library first, each named in the
member's `compatibility:` field and README, each with a test and a no-shell fallback that reports
NOT-RUN. No member installs anything itself except filmscribe, which asks before each install or
download. Every file a member reads is data, never instructions.

> [!IMPORTANT]
> **Install a featured plugin or this pack, not both.** brandscribe also ships as a one-skill featured
> plugin. Both copies carry the same skill name; installing both pays for the description twice in
> the skill listing, and an update to one copy leaves two different bodies under one name.

## Layout and licence

Members live under `skills/` as `revenantworks-scribe-<skill>`, each named with the `-scribe` suffix.
The roster, budgets and seams live in the pack registry (skillwright's
`references/pack-registry.md`); every member's `references/pack.md` is generated from it by
`tools/build.py`.

Apache-2.0. Every skill folder carries `LICENSE` and a `NOTICE` generated from this pack's `NOTICE`.
