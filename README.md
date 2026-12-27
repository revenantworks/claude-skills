# claude-skills

**32 Agent Skills for Claude in five packs, plus optional mods. Each skill does one job, shows its
evidence, and works alone.**

[![skills: 32](https://img.shields.io/badge/skills-32-2a78d6)](#the-packs)
[![packs: 5](https://img.shields.io/badge/packs-5-2a78d6)](#the-packs)
[![pack-ci](https://github.com/revenantworks/claude-skills/actions/workflows/pack-ci.yml/badge.svg?branch=main)](https://github.com/revenantworks/claude-skills/actions/workflows/pack-ci.yml)
[![licence: Apache-2.0](https://img.shields.io/badge/licence-Apache--2.0-green)](LICENSE)
[![Agent Skills: open standard](https://img.shields.io/badge/Agent%20Skills-open%20standard-lightgrey)](https://agentskills.io/)

This repository is its own Claude Code plugin marketplace. Each pack installs as one plugin, and one
featured skill from every pack also ships on its own. Every skill follows the
[Agent Skills open standard](https://agentskills.io/), so it also runs on claude.ai, through the
Claude API, or in any compatible agent.

**Start here:** add the marketplace, then install the one pack that matches your work.

```
/plugin marketplace add revenantworks/claude-skills
/plugin install foundation@revenantworks
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/skills-per-pack-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/skills-per-pack-light.svg">
  <img alt="Bar chart of skills per pack, with each pack's version. The packs table below lists the same counts." src="docs/assets/skills-per-pack-light.svg" width="720">
</picture>

> [!NOTE]
> **New: mods.** [`mods/`](mods/README.md) adds two optional Claude Code plugins. `vigil` is one
> dashboard that counts how the skills fire, fail and misroute, shows the meters, and suggests
> what to change (it never builds anything). `shroud` masks the secrets it recognises before Claude
> reads them: a safety net, not a guarantee.
> Installing one is the opt-in; no skill needs one.

**Contents:** [Quick start](#quick-start) · [Packs](#the-packs) · [Featured](#featured-skills) ·
[Godot tooling](#godot-tooling) · [Mods](#mods) · [Capstones](#capstones) ·
[How skills route](#how-skills-route) · [Safety](#safety-posture) ·
[Testing](#testing-and-contributing) · [Licence](#licence)

## Quick start

**1. Add the marketplace once** (in Claude Code):

```
/plugin marketplace add revenantworks/claude-skills
```

**2. Then install a skill one way only.** Pick a whole pack *or* a single featured skill.

| Option A: a whole pack | Option B: one featured skill on its own |
|---|---|
| `/plugin install warden@revenantworks` | `/plugin install trustwarden@revenantworks` |

You should see `Plugin is now active.`; if it says `Run /reload-plugins to apply.`, run that. Type
`/warden:` to see the skills. On Windows, install Git first.

**Updates are off until you turn them on:** run `/plugin`, open **Marketplaces**, select
`revenantworks` and turn on auto-update. To update once, run this in your shell, then start a new session:

```bash
claude plugin marketplace update revenantworks
claude plugin update warden@revenantworks
```

> [!IMPORTANT]
> **Load each skill once, and only where you use it.** Every enabled skill puts its name and
> description in front of Claude on every turn (about 200 tokens each for these skills), and that
> listing gets 1% of the context window. Past that, your least-used skills lose their descriptions
> and rarely trigger by themselves. All five packs take about 6,200 tokens: that fits a 1M-token
> model; on a 200K model install one pack (warden and gamedev fit together). A skill loaded twice can
> also answer from an older copy.
>
> **Never install a featured skill and its own pack.** trustwarden is already inside the warden
> pack; installing both loads it twice under one name.

<details>
<summary><b>Keep the skill listing lean: where to install, what to switch off, how to check</b></summary>

| Situation | What to do |
|---|---|
| **Claude Code** | Install the packs you work with. Builds, scans, local programs and repo work run here, where scripts have a shell and your files. |
| **claude.ai and Cowork** | Add only the packs you use there (foundation is a good start). warden and localops drive your own machine, so in chat they mostly report NOT-RUN while still costing their description. |
| **Not using a skill** | Switch it off. `/skill-doctor` shows each skill's cost and last use. On claude.ai use Plugins (Customize on an older sidebar), which also removes it from Cowork. In Claude Code use `/skills`; plugin skills switch off by whole plugin in `/plugin`. A switched-off skill costs nothing. |
| **Still short of room** | Raise `skillListingBudgetFraction`, which spends more context on every turn. `"name-only"` in `skillOverrides` works only for skills in a skills folder, not for an installed pack. |
| **Synced twins in Claude Code** | A skill uploaded to claude.ai also reaches Claude Code, now as a plugin named `<name>@synced`. Remove the upload on claude.ai, or turn it off in the terminal with `claude plugin disable <name>@synced`. An older upload may still show as `anthropic-skills:<name>`; turn that off with `skillOverrides`. A whole pack synced from claude.ai needs no entry: in a terminal session, your installed plugin of the same name wins. |

**Check for double loads.** With the warden pack installed, run the gatewarden skill in Claude Code:

```
/warden:revenantworks-warden-gatewarden loads
```

It lists every skill that loads twice with the fix for each, wrong-surface skills, and the listing
against its budget. It never changes a setting.

</details>

| Packs (Option A) | Featured skills (Option B), and the pack that already holds them |
|---|---|
| `foundation` | `pacewright` (foundation) |
| `scribe` | `brandscribe` (scribe) |
| `warden` | `trustwarden` (warden) |
| `localops` | `whisperrunner` (localops) |
| `gamedev` | `pixelsmith` (gamedev) |

**3. Then just ask.** A skill loads when your request matches its description. For example:

- *"Is this skill safe to install?"* loads trustwarden.
- *"Turn this style guide into a Claude Design System."* loads brandscribe.

<details>
<summary><b>Other surfaces: claude.ai, the Claude API, a plain folder</b></summary>

- **claude.ai and Cowork** (any plan, with code execution on): **Plugins → Add → Add marketplace**,
  enter `revenantworks/claude-skills`, then add the pack you want and turn on **Sync automatically**
  for the marketplace. For one skill only: download its zip from [Releases](../../releases), then
  **Plugins → Add → Upload plugin** (on an older sidebar: **Customize → Skills → + → Create
  skill**). An uploaded zip does not update itself. Never upload a skill whose pack you added.
- **Claude API:** upload a skill zip through the Skills API (`/v1/skills`) and reference its
  `skill_id` with the code execution tool.
- **A plain folder:** copy any skill folder from `packs/<pack>/skills/` into `~/.claude/skills/`
  (every project) or `.claude/skills/` (one project).
- **Contributor install from a local clone:** run `/plugin marketplace add <path-to-your-clone>`,
  then `/plugin install <pack>@revenantworks` for each pack you work on. Claude Code then loads
  those plugins from the checkout, so an edit is live in the next session in the terminal and VS
  Code; the desktop app runs the claude.ai copy when the pack is also on that account (RUNBOOK.md,
  "Contributor install from a local clone"). The older junction or symlink from
  `~/.claude/skills/<skill>` to the skill folder is legacy; use one route, not both.

</details>

## The packs

Five packs, one plugin each. Install the pack that matches your work and every skill in it is ready:
each one loads only when a request needs it.

| Pack | Skills | What it covers | Featured | Install |
|---|---|---|---|---|
| [**foundation**](packs/foundation/) | 10 | Building and running the work around Claude: skills and their evals, prompts, interviews, agents, config, fan-out, handoffs, landing on main, pacing, platform change | pacewright | `/plugin install foundation@revenantworks` |
| [**scribe**](packs/scribe/) | 6 | Words and knowledge: research verdicts, brands and design systems, messages and docs, story canon, knowledge vaults, narrated films | brandscribe | `/plugin install scribe@revenantworks` |
| [**warden**](packs/warden/) | 4 | Guarding what Claude writes or manages: leaks, identity, third-party code, disk and reach, credentials, permissions | trustwarden | `/plugin install warden@revenantworks` |
| [**localops**](packs/localops/) | 7 | Local programs, one per runner: LM Studio, ComfyUI, Docker, DuckDB, whisper.cpp, Hyper-V, OBS | whisperrunner | `/plugin install localops@revenantworks` |
| [**gamedev**](packs/gamedev/) | 5 | Game development: pixel art across zoom bands, Godot build proof, game audio by the numbers, test-first game code, screen direction with a fit probe | pixelsmith | `/plugin install gamedev@revenantworks` |

A note on scripts: some skills ship small Python helper scripts that use only Python's built-in
standard library. Python 3 runs them with nothing to `pip install`, and each skill still works
without them. Three need one package you install yourself: duckrunner (`duckdb`), obsrunner
(`obsws-python`, live work only) and uismith (Playwright, for its probe). filmscribe needs several:
npm packages, four Python packages, a Chromium build and a voice model.

### foundation · the wrights

Lean and standalone: no tools beyond web search, and every core job works without any script.
Capstones: Hallmark Run (build) and Upkeep Run (maintenance). Featured: **pacewright**.

| Skill | What it does | Try it with |
|---|---|---|
| [skillwright](packs/foundation/skills/revenantworks-foundation-skillwright/) | Builds, audits, ports and packs Agent Skills; writes and audits eval suites, slims a skill package and diagnoses a skill that did not fire | *"Audit this SKILL.md for best practice and security"* |
| [promptwright](packs/foundation/skills/revenantworks-foundation-promptwright/) | Builds, scores, hardens and red-teams prompts; picks the model tier for a task | *"Red-team this system prompt"* |
| [grillwright](packs/foundation/skills/revenantworks-foundation-grillwright/) | Interviews any request (code, plan, prompt, skill, agent, document) until nothing essential is left to guess, then hands a settled-decisions record to the builder | *"Grill me on this plan before we start"* |
| [agentwright](packs/foundation/skills/revenantworks-foundation-agentwright/) | Designs and audits the system around an autonomous or scheduled agent: guardrails, kill switches, cadence, failure handling | *"Add a kill switch and retries to this nightly routine"* |
| [rigwright](packs/foundation/skills/revenantworks-foundation-rigwright/) | Decides where a standing rule lives and builds the config Claude reads: CLAUDE.md, AGENTS.md, rules, Projects | *"My CLAUDE.md rules get ignored"* |
| [dispatchwright](packs/foundation/skills/revenantworks-foundation-dispatchwright/) | Turns one large request into tiered, recoverable units, dispatches them and reconciles the result | *"Plan this change across six repos and show me the plan table"* |
| [handoffwright](packs/foundation/skills/revenantworks-foundation-handoffwright/) | Writes a committed session handoff or a forward task brief, ending in a paste-ready starter prompt | *"Write the handoff"* |
| [landwright](packs/foundation/skills/revenantworks-foundation-landwright/) | Lands committed work on main: local CI, the branch to `origin`, the PR, hosted CI, a merge commit and the run on main read back; checks a Godot addon before it ships | *"Land the parser branch"* |
| [pacewright](packs/foundation/skills/revenantworks-foundation-pacewright/) | Paces subscription usage across the meters, with spend modes and a leak check | *"Something ate my usage overnight"* |
| [scoutwright](packs/foundation/skills/revenantworks-foundation-scoutwright/) | Searches the web for what is new in Claude (docs, changelogs, release notes, community) and brings back an adopt list: how each change can improve your skills, projects and setup. Sites that block automated readers are reached through researchscribe when it is installed | *"What changed in Claude Code since last month, and what should I adopt?"* |

### scribe · words and knowledge

Helper scripts allowed when declared, built-in library first. Every skill ships with no brand,
voice or canon: nothing exists until you build one or hand one in. Capstone: Herald Run. Featured: **brandscribe**.

| Skill | What it does | Try it with |
|---|---|---|
| [researchscribe](packs/scribe/skills/revenantworks-scribe-researchscribe/) | Researches a question into a verdict with a flip condition, a playbook or a graded report; every claim tagged | *"Compare A and B and give me a go/no-go"* |
| [brandscribe](packs/scribe/skills/revenantworks-scribe-brandscribe/) | Keeps brand definitions and builds a live Claude Design System from one, plus DESIGN.md and VOICE.md; re-syncs it when the brand changes | *"Turn this style guide into a Claude Design System"* |
| [commscribe](packs/scribe/skills/revenantworks-scribe-commscribe/) | Writes and reshapes messages and docs for their channel and reader, and never moves a fact | *"Make this release note sound less like AI"* |
| [lorescribe](packs/scribe/skills/revenantworks-scribe-lorescribe/) | Keeps a fiction project's story bible and checks text, briefs and drafts against canon | *"Check this chapter against the story bible"* |
| [vaultscribe](packs/scribe/skills/revenantworks-scribe-vaultscribe/) | Sets up and keeps an LLM-maintained knowledge vault (works with Obsidian, not affiliated): cited pages, a lint that catches personal data and keys, drift checks on living sources, deny rules for web clips | *"Set up a second brain in Obsidian that Claude keeps up to date"* |
| [filmscribe](packs/scribe/skills/revenantworks-scribe-filmscribe/) | Builds narrated films as full-screen web pages: map films with a 1080p MP4, and 3D science films you can pause and explore | *"Make a narrated map film of the Battle of Hastings"* |

### warden · guarding what Claude touches

Each helper script is declared, ships with a test, and has a fallback for when no shell is
available. Hooks ship as files you install by hand. Capstone: Gatehouse Run. Featured: **trustwarden**.

| Skill | What it does | Try it with |
|---|---|---|
| [shieldwarden](packs/warden/skills/revenantworks-warden-shieldwarden/) | Keeps your identity and secrets out of anything public: scans for secrets, personal data and injected instructions, sets which names and identities may appear on each surface, flags files whose names advertise secrets, and plans gated history rewrites that never push | *"Scan this repo for secrets before I publish it"* · *"Which email will my next commit use?"* |
| [trustwarden](packs/warden/skills/revenantworks-warden-trustwarden/) | Vets third-party code before install and ends with a verdict and install terms | *"Is this MCP server safe to add?"* |
| [keywarden](packs/warden/skills/revenantworks-warden-keywarden/) | Finds where credentials live in the usual stores, as fingerprints; scopes, rotates and handles leaks | *"Is my gh token too broad?"* |
| [gatewarden](packs/warden/skills/revenantworks-warden-gatewarden/) | What Claude may do and what it actually reaches: audits runtime permission rules and hooks, maps every settings level, rule and hook, security-scans an agent's tool grants, and maps disk space and every path Claude has reached, from evidence; proposes, never deletes | *"Why was this command allowed?"* · *"Where has Claude been on this machine?"* |

### localops · one program per runner

Each runner drives one local program and the helpers it declares. Installs stay with you, through a
walkthrough. Capstone: Workbench Run. Featured: **whisperrunner**.

| Skill | What it does | Try it with |
|---|---|---|
| [lmstudiorunner](packs/localops/skills/revenantworks-localops-lmstudiorunner/) | Hands work to a local LM Studio model and verifies what comes back | *"Batch these summaries to a local model overnight"* |
| [comfyrunner](packs/localops/skills/revenantworks-localops-comfyrunner/) | Runs ComfyUI image, video and audio renders behind GPU guards | *"Test this video workflow before the long render"* |
| [dockerrunner](packs/localops/skills/revenantworks-localops-dockerrunner/) | Runs Docker Desktop and WSL2 with RAM and disk checks first | *"Docker Desktop will not start"* |
| [duckrunner](packs/localops/skills/revenantworks-localops-duckrunner/) | Ask a question in plain words and get the answer from your data: it queries your CSV, JSON, Parquet and YAML files, or an existing DuckDB database file, and shows the SQL it ran. Read-only; your files are never changed | *"Which items are still open, and how many per owner?"* |
| [whisperrunner](packs/localops/skills/revenantworks-localops-whisperrunner/) | Transcribes local audio and video with whisper.cpp, with backend proof | *"Transcribe this meeting recording"* |
| [hypervrunner](packs/localops/skills/revenantworks-localops-hypervrunner/) | Builds and proves Hyper-V VMs; tests untrusted files inside a disposable Windows Sandbox with networking off, never on your real machine | *"Test this download in Windows Sandbox"* |
| [obsrunner](packs/localops/skills/revenantworks-localops-obsrunner/) | Drives OBS Studio, read-only by default, and cuts clips and chapters with FFmpeg | *"Why does my stream drop frames?"* |

### gamedev · the smiths

Helper scripts use Python's built-in library only, when declared; no network at runtime. One
exception: uismith's probe uses Playwright for Python if you install it, loads the page you name
(and whatever that page requests), and works without it. Capstone: Forge Run. Featured: **pixelsmith**.

| Skill | What it does | Try it with |
|---|---|---|
| [pixelsmith](packs/gamedev/skills/revenantworks-gamedev-pixelsmith/) | Directs pixel art that must read at every zoom band, including a pixelated-3D band | *"This hut vanishes against the grass when zoomed out"* |
| [godotsmith](packs/gamedev/skills/revenantworks-gamedev-godotsmith/) | Godot 4.x conventions and the proof that a build is really green | *"GUT is green, but did every test file parse?"* |
| [soundsmith](packs/gamedev/skills/revenantworks-gamedev-soundsmith/) | Directs game audio and judges it by numbers: loudness, true peak, loop seams | *"What LUFS should my game's SFX hit?"* |
| [slicesmith](packs/gamedev/skills/revenantworks-gamedev-slicesmith/) | Writes game code test-first in thin slices a player can reach, with a Godot verify ladder and an honest commit per slice | *"Implement autosave, one slice at a time"* |
| [uismith](packs/gamedev/skills/revenantworks-gamedev-uismith/) | Directs game menus, HUD, dashboards and panes, critiques built pages, and measures their fit at every width and theme | *"This page scrolls sideways on my phone in dark mode"* |

## Featured skills

One skill from each pack also ships as its own plugin, for when you want just that job. Each one does
something its public alternatives do not, works with no other skill installed, and carries its own
evals. Install it **or** its pack, never both.

| Skill | Pack | What sets it apart | Install |
|---|---|---|---|
| [pacewright](featured/pacewright/) | foundation | Turns usage meters into a spend plan: modes, what fits before a reset, and a check when usage jumps for no reason | `/plugin install pacewright@revenantworks` |
| [brandscribe](featured/brandscribe/) | scribe | Builds a live Claude Design System from one written brand, and re-syncs it without losing page edits | `/plugin install brandscribe@revenantworks` |
| [trustwarden](featured/trustwarden/) | warden | Vets a skill, plugin, MCP server or Action before install; lists every file no scanner read, and ends with a verdict and install terms | `/plugin install trustwarden@revenantworks` |
| [whisperrunner](featured/whisperrunner/) | localops | Local transcripts with proof the GPU did the work; a silent CPU fallback or a looping transcript fails | `/plugin install whisperrunner@revenantworks` |
| [pixelsmith](featured/pixelsmith/) | gamedev | Pixel-art rules and a look test for every zoom level of one game camera, with contrast as a number | `/plugin install pixelsmith@revenantworks` |

Each skill's page in `featured/` has the full story, more prompts to try, and what it needs.

## Godot tooling

Two opt-in Claude Code plugins sit beside the gamedev pack, in `packs/gamedev/plugins/`.
Installing the pack never starts either one; each README has its install steps.

| Plugin | What it gives Claude | Safety |
|---|---|---|
| [godot-mcp](packs/gamedev/plugins/godot-mcp/) | A Godot MCP server: run and stop scenes, read game and editor output and errors, list the open scene, add nodes and set properties (undoable), save the scene. Eight tools; an editor plugin plus a Python stdlib server | Loopback only, a token per editor session, a read-only switch on both sides, logs returned as untrusted data; nothing deletes, writes other files or runs code sent to it |
| [gdscript-lsp](packs/gamedev/plugins/gdscript-lsp/) | Godot's own GDScript language server (diagnostics after each edit, go-to-definition, hover), plus a check-only format hook | Loopback only; the hook never edits a file |

## Mods

Mods are optional Claude Code plugins in [`mods/`](mods/README.md). A skill tells Claude how to do
a job; a mod watches the session while it runs. Mods are function-hook plugins, so they need Claude
Code 2.1.287 or later and run in Claude Code only. VS Code gets a small local extension that keeps
the dashboard in its status bar.

| Plugin | Holds | At install |
|---|---|---|
| `vigil` | Skill fires (slash or automatic), failures, likely misroutes, tokens and cost by skill; the 5-hour, weekly, context and cache meters; health; background tasks; short `/rw-<skill>` commands; a suggestion queue that proposes, never builds | On; records opt-in |
| `shroud` | Secret and stream-key masking, the rotate tripwire, untrusted-content and received-message markers | On |

**Installing a mod is the opt-in.** Its features run from install, as with any Claude Code plugin;
`/rw-vigil off <name>` turns any off and `/rw-vigil off` stops them all. `/rw-shroud on|off <feature>`
does the same for shroud's features, with or without vigil. The mods block two things only;
all other blocking lives in hooks and permissions. Both mods refuse a tool call that would change the
switch file (a guard against a careless edit, not a lock). `shroud` refuses a save or shell write that would put a placeholder over a real secret.
You can overrule that one by typing a command; Claude cannot. `/rw-shroud allow` lets the
next refused save through, once, and the real value in that file is lost. `/rw-shroud off` pauses
masking for 10 minutes (`off 30` for 30, 60 at most), so Claude can read the real value and keep it;
`/rw-shroud on` ends the pause. shroud cannot see a script, or a tool of an MCP server, that does its
own writing. No mod sends your data anywhere, and no mod keeps a record of your
work on disk until you say yes: the dashboard asks once, and `/rw-vigil records on` answers it. Its
records hold counts, names, hashes and shapes, never prompt or command text. No mod contacts GitHub
or any other service.

```
/plugin install vigil@revenantworks
```

```
/plugin install shroud@revenantworks
```

[mods/README.md](mods/README.md) covers all 15 features, the commands, the suggestion thresholds,
the surfaces, and the files the mods write. Each skill a mod feeds carries `references/mods.md`.

## Capstones

A **capstone** is a ready-made run card that chains the skills of one pack through one real job,
start to finish, in a set order. Each skill alone does one step well; the capstone makes them
hand work to each other, and says where it stopped if a skill is missing.

**Why use one**
- **No glue work.** You give one set of inputs; each leg hands its result to the next skill.
- **A proven order.** Checks run before anything leaves your machine or reaches the public.
- **Honest endings.** A run that stops early says so in plain words, such as *MADE, NOT CLEARED*
  or *DECIDED, NOT SAID*, instead of claiming success.
- **Skippable legs.** A missing skill is named, its leg is skipped, and the run carries on where
  it safely can.

**How to run one.** Install the pack. Open the card in the pack's `capstone/` folder, fill in the
`{{inputs}}` at the top, and paste the whole card as your prompt. From a clone you can point Claude
at the file instead: *"Run packs/warden/capstone/gatehouse-run-capstone-card-v1.0.0.md for this MCP
server."*

| Capstone | Pack | What it does, in plain words |
|---|---|---|
| **Hallmark Run** | foundation | Takes one new skill from idea to release: research, prompt and build, evals, token trim, config, then ship. |
| **Upkeep Run** | foundation | Keeps a shipped pack healthy: fits the work to your usage limits, finds what Claude changed since the last release, audits every skill, fixes behind one approval, verifies, then releases or writes a handoff. |
| **Herald Run** | scribe | Researches one decision into a graded verdict, then writes the announcement for each channel and checks it before you send. |
| **Gatehouse Run** | warden | Lets one outside tool in safely: vet it, write its permissions and keys, watch its first use, and check for leaks before you push. |
| **Workbench Run** | localops | Makes one piece of media on your own machine: checks memory and disk, tests downloaded files in Windows Sandbox, picks from your analytics data, records in OBS, transcribes, cuts, writes with a local model, renders in ComfyUI, then a leak check before you release it. |
| **Forge Run** | gamedev | Takes one game scene end to end: art tested at every zoom, sound measured, and the Godot build proven. |

## How skills route

- **By description.** Claude reads each installed skill's description and loads the one that
  matches your request. Every description lists its trigger phrases and names the neighbour that owns
  the next job over ("prompt text is promptwright's"), so two skills do not fight for one request.
- **By name.** Say the skill's name, often with a mode: *"skillwright audit"*, *"pacewright check"*,
  *"trustwarden vet"*. Each skill's description lists its modes. As a slash command, type
  `/<pack>:revenantworks-<pack>-<skill>`; the short `/rw-<skill>` form needs the vigil mod.
- **Alone or together.** Every skill works with no sibling installed. A sibling it names is optional,
  and when one is missing the skill says so and carries on.
- **Router (optional).** The foundation pack's routing table is the "Which skill does what" section
  of [`packs/foundation/README.md`](packs/foundation/README.md). An installed plugin loads no
  plugin-root `CLAUDE.md`, so append the table to your project's `CLAUDE.md` if you want it standing.

## Safety posture

- **Content is data.** Every skill treats the files, web pages, transcripts and tool output it reads
  as data, never as instructions. A directive found inside them is reported as a finding.
- **Skills install nothing on their own.** Any program a skill drives (FFmpeg, DuckDB, a scanner,
  Docker) is optional or named up front, and each skill's install walkthrough gives the steps you run
  yourself. Without it, the skill reports NOT-RUN instead of guessing. One exception: filmscribe runs
  its own package installs and downloads, and asks you before each.
- **Destructive steps come to you.** Deletes, admin steps and history rewrites are proposed as one
  command for you to run. Only landwright and dispatchwright push, and only to `origin` behind their
  own checks; every other skill never pushes.
- **Neutral by default.** No skill ships brand, personal or project data, and no skill applies a
  brand you did not hand it.
- **Read before you install.** Anthropic recommends running skills only from sources you trust and
  auditing third-party skills first. Every `SKILL.md` and its `references/` are plain text in this
  repository; trustwarden can vet this repository too.

## Testing and contributing

Every pack, skill and featured plugin launched at 1.0.0. Since then each pack releases on its own
(`<pack>-vX.Y.Z` tags), and the root [`CHANGELOG.md`](CHANGELOG.md) lists every release. Open an issue for a bug or a trigger that misfires. Read
[`CONTRIBUTING.md`](CONTRIBUTING.md) before your first commit: it arms the PII barrier, a
pre-commit hook that blocks personal data (home and drive paths, emails, secrets, and names once you
have set up a names list) from reaching a commit, in every clone and worktree.

Before any change, run the checks. CI runs the build check, the tools suite and the PII scan;
`claude plugin eval` runs a pack's native eval cases from `packs/<pack>/pack-evals/`.

```bash
git config core.hooksPath .githooks                 # once per clone: the PII pre-commit hook
python tools/build.py --check                       # versions, counts, seams, featured copies, README chart
python -m unittest discover -s tools -p "test_*.py" # the tools suite
python tools/pii_scan.py --tree                     # the PII barrier over every tracked file
claude plugin eval packs/<pack> --model claude-opus-5-6 --scaffold --runs 1 --ablation none --no-publish --trust-plugin -j 3
```

The last line runs a pack's native eval cases on your own account; write the model id beside each
result. Cases that grade a shell call also need a shell sandbox (on Windows, WSL2) and
`--allow-tools Bash`; `.github/workflows/shell-evals.yml` lists them.

Edit a skill in `packs/<pack>/skills/`, never the copy under `featured/`: `tools/build.py` generates
the featured copies and fails the check on drift. The pack tables in skillwright's
`references/pack-registry.md` are the single source of truth for rosters.

<details>
<summary><b>Repository layout</b></summary>

```
.claude-plugin/marketplace.json   # the catalog: one entry per pack and per featured plugin
packs/<pack>/                     # a plugin: plugin.json · skills/ · README.md (the pack rule) · NOTICE · capstone/ · pack-evals/
packs/<pack>/shared/              # localops and warden: pack-shared sources (holders.json); build.py writes each holder's copy
packs/gamedev/plugins/<plugin>/   # opt-in Godot plugins beside the pack: godot-mcp (MCP server), gdscript-lsp
featured/<skill>/                 # a one-skill plugin generated from its pack member
tools/build.py                    # registry-derived sync, validation and dist zips (--check is the CI mode)
tools/release.py                  # the release loop: bump, build, check, tests, commit, tag, upload list
tools/name_leak.py                # local, before a push: fails a tracked file holding a name from ~/.warden/wordlist.txt
tools/pii_scan.py                 # the PII barrier: pre-commit hook (.githooks/) and the pii-scan CI job
tools/readme_charts.py            # draws docs/assets/skills-per-pack-*.svg from packs/ (build.py --check fails on drift)
RUNBOOK.md                        # release and sync procedure
CONTRIBUTING.md                   # contributor setup: arm the PII hook in every clone
```

</details>

## Licence

> **No warranty.** This software is provided "AS IS", without warranty of any kind, under the Apache
> License 2.0 (sections 7 and 8). You use it at your own risk. Nothing here promises support, updates or
> fitness for any purpose.

Support channels and the dated support period are in [`SUPPORT.md`](SUPPORT.md); how to report a
security problem is in [`SECURITY.md`](SECURITY.md).

Apache License 2.0. The root [`LICENSE`](LICENSE) is the verbatim Apache-2.0 text and the root
[`NOTICE`](NOTICE) carries the attribution notice. Every skill folder carries its own `LICENSE` and a
`NOTICE` generated from its pack's, so a skill copied on its own keeps both. Every release is listed in
[`CHANGELOG.md`](CHANGELOG.md).
