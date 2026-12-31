# agent-skills

**21 Agent Skills that work in Claude Code, Codex, Antigravity, Grok Build and LM Studio. Each one does a single job,
shows its evidence, and works on its own.**

[![skills: 21](https://img.shields.io/badge/skills-21-2a78d6)](#the-packs)
[![packs: 5](https://img.shields.io/badge/packs-5-2a78d6)](#the-packs)
[![pack-ci](https://github.com/revenantworks/agent-skills/actions/workflows/pack-ci.yml/badge.svg?branch=main)](https://github.com/revenantworks/agent-skills/actions/workflows/pack-ci.yml)
[![licence: Apache-2.0](https://img.shields.io/badge/licence-Apache--2.0-green)](LICENSE)
[![Agent Skills: open standard](https://img.shields.io/badge/Agent%20Skills-open%20standard-lightgrey)](https://agentskills.io/)

A skill is a folder of instructions that your AI tool loads when a request needs it. These follow the
[Agent Skills open standard](https://agentskills.io/), so one set serves all five tools.

**Start here.** This lists the skills and asks which ones you want, and for which tool (needs Node.js):

```
npx skills add revenantworks/agent-skills
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/skills-per-pack-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/skills-per-pack-light.svg">
  <img alt="Bar chart of skills per pack, with each pack's version. The packs table below lists the same counts." src="docs/assets/skills-per-pack-light.svg" width="720">
</picture>

**Contents:** [Install](#install) · [Packs](#the-packs) · [Featured](#featured-skills) ·
[Godot tooling](#godot-tooling) ·
[How skills are picked](#how-skills-are-picked) · [Safety](#safety) ·
[Testing](#testing-and-contributing) · [Licence](#licence)

## Install

Pick **one** way. A skill that is installed twice is listed twice, and the older copy may answer.

| Your tool | Way in |
|---|---|
| Claude Code, Codex, Antigravity, Grok Build | `npx skills add revenantworks/agent-skills` and choose from the list |
| LM Studio, in its agent app Bionic | copy a folder to `~/.lmstudio/skills/`, or to `.agents/skills/` in your project. It also reads `~/.agents/skills/` and `~/.claude/skills/` when **Settings → Skills → Use skills found in other apps** is on |
| Claude Code, a whole pack that can update itself | the two plugin commands below |
| claude.ai and Cowork | **Plugins → Add → Add marketplace**, enter `revenantworks/agent-skills`, then add a pack |
| By hand | copy a folder from `packs/<pack>/skills/` to `~/.claude/skills/` (Claude Code) or `~/.agents/skills/` (Codex, Antigravity, Grok Build) |

The full test set ran in Claude Code. In Codex, Antigravity and Grok Build the skills were tried with five requests:
Antigravity and Grok Build opened the right skill each time, Codex three times out of five. In LM Studio they were tried by hand and with five
local models: the larger ones mostly opened the right skill, the smallest once in six. If a skill stays closed, name it in your request.
[All results](docs/skills-test-gate.md).

| | Claude Code | Codex | Antigravity | Grok Build | LM Studio |
|---|---|---|---|---|---|
| Opened the right skill by itself | 124 of 125 cases | 3 of 5 tries | 5 of 5 tries | 5 of 5 tries | by model: 1 of 6 tries up to 3 of 3 |
| Installs as a pack that can update itself | yes | no | no | no | no |
| gatewarden's hooks | yes | no | no | no | no |
| gatewarden's audit of permission rules | a script reads them | read by hand | read by hand | read by hand | read by hand |

`npx skills` is an open-source tool by Vercel. It sends anonymous usage data unless the environment variable
`DISABLE_TELEMETRY` is set to `1`.

**As a plugin in Claude Code:**

```
/plugin marketplace add revenantworks/agent-skills
/plugin install warden@revenantworks
```

Plugin updates are off until you turn them on: `/plugin`, **Marketplaces**, `revenantworks`, auto-update.

**Then just ask.** *"Is this skill safe to install?"* loads trustwarden. *"Write a DESIGN.md from this style guide"*
loads brandscribe.

> [!IMPORTANT]
> **Install only what you use.** Every installed skill puts its name and description in front of the model all the
> time: about 180 tokens each, or about 3,800 for all 21. Some tools shorten a long list, and then a skill stops loading by itself.
> A featured skill is already inside its pack, so never install both.

<details>
<summary><b>Claude Code: check what your skills cost, and find doubles</b></summary>

- `/skill-doctor` shows each skill's cost and last use. `/skills` switches one off; a plugin's skills switch off with the
  plugin in `/plugin`.
- Claude Code gives the list 1% of the context window. `skillListingBudgetFraction` raises that.
- A skill uploaded to claude.ai also reaches Claude Code, as a plugin named `<name>@synced`. Turn off one of the two.
- With the warden pack installed, `/warden:revenantworks-warden-gatewarden loads` lists every skill that loads twice,
  with the fix. It never changes a setting.

</details>

<details>
<summary><b>The Claude API, and a local clone</b></summary>

- **Claude API:** upload a skill's zip from [Releases](../../releases) through the Skills API (`/v1/skills`) and name its
  `skill_id` with the code execution tool.
- **A local clone, for contributors:** `/plugin marketplace add <path-to-your-clone>`, then install the packs you work on.
  Claude Code loads them from the clone, so an edit is live in the next session (RUNBOOK.md, "Contributor install from a
  local clone").

</details>

## The packs

The skills come in five packs by kind of work. In Claude Code a pack is one plugin; elsewhere you pick single skills.

| Pack | Skills | What it covers | Featured | Install |
|---|---|---|---|---|
| [**foundation**](packs/foundation/) | 6 | Working with an AI tool: skills, prompts, rules files, big jobs split up, handoffs, landing on main | none | `/plugin install foundation@revenantworks` |
| [**scribe**](packs/scribe/) | 5 | Words and knowledge: research, brands, messages and docs, knowledge vaults, narrated films | brandscribe | `/plugin install scribe@revenantworks` |
| [**warden**](packs/warden/) | 3 | Guarding what your AI tool writes and touches: leaks, commit identity, other people's code, keys, permissions | trustwarden | `/plugin install warden@revenantworks` |
| [**localops**](packs/localops/) | 2 | Programs on your own PC: ComfyUI renders, and whisper.cpp transcripts with clips | whisperrunner | `/plugin install localops@revenantworks` |
| [**gamedev**](packs/gamedev/) | 5 | Making games: pixel art, Godot checks, game audio, test-first code, screens that fit | pixelsmith | `/plugin install gamedev@revenantworks` |

A note on scripts: some skills ship small Python helper scripts that use only Python's built-in
standard library. Python 3 runs them with nothing to `pip install`, and each skill still works
without them. One needs a package you install yourself: uismith (Playwright, for its probe). filmscribe needs several:
npm packages, four Python packages, a Chromium build and a voice model.

### foundation · the wrights

Text first: every main job works without a script.

| Skill | What it does | Try it with |
|---|---|---|
| [skillwright](packs/foundation/skills/revenantworks-foundation-skillwright/) | Builds and audits skills with their tests, slims one, and finds why one did not fire | *"Audit this SKILL.md for best practice and security"* |
| [promptwright](packs/foundation/skills/revenantworks-foundation-promptwright/) | Writes, fixes, red-teams and slims prompts; picks the model for a task | *"Red-team this system prompt"* |
| [rigwright](packs/foundation/skills/revenantworks-foundation-rigwright/) | Where a standing rule belongs, the files an AI reads before work, and the controls around an agent that runs alone | *"My CLAUDE.md rules get ignored"* · *"Add a kill switch and retries to this nightly routine"* |
| [dispatchwright](packs/foundation/skills/revenantworks-foundation-dispatchwright/) | Split a big job into units, run them, check the result in the repo; and what your usage allows | *"Plan this change across six repos and show me the plan table"* · *"Something ate my usage overnight"* |
| [handoffwright](packs/foundation/skills/revenantworks-foundation-handoffwright/) | Interviews a request until nothing essential is left to guess, and writes committed handoffs and task briefs that end in a paste-ready starter prompt | *"Grill me on this plan before we start"* · *"Write the handoff"* |
| [landwright](packs/foundation/skills/revenantworks-foundation-landwright/) | Lands committed work on main: local CI, the branch to `origin`, the PR, hosted CI, a merge commit and the run on main read back; checks a Godot addon before it ships | *"Land the parser branch"* |

### scribe · words and knowledge

Helper scripts allowed when declared, built-in library first. Every skill ships with no brand
or voice: nothing exists until you build one or hand one in. Featured: **brandscribe**.

| Skill | What it does | Try it with |
|---|---|---|
| [researchscribe](packs/scribe/skills/revenantworks-scribe-researchscribe/) | Researches a question into a verdict with a flip condition, a playbook or a graded report; every claim tagged | *"Compare A and B and give me a go/no-go"* |
| [brandscribe](packs/scribe/skills/revenantworks-scribe-brandscribe/) | Keeps your brand in one file and makes a DESIGN.md, a VOICE.md, a brand guide or a Claude Design System from it, and checks pages against it | *"Write a DESIGN.md and a VOICE.md from this style guide"* |
| [commscribe](packs/scribe/skills/revenantworks-scribe-commscribe/) | Writes and reshapes messages and docs for their channel and reader, and never moves a fact | *"Make this release note sound less like AI"* |
| [vaultscribe](packs/scribe/skills/revenantworks-scribe-vaultscribe/) | Sets up and keeps an LLM-maintained knowledge vault (works with Obsidian, not affiliated): cited pages, a lint that catches personal data and keys, drift checks on living sources, deny rules for web clips | *"Set up a second brain in Obsidian that my AI keeps up to date"* |
| [filmscribe](packs/scribe/skills/revenantworks-scribe-filmscribe/) | Builds narrated films as full-screen web pages: map films with a 1080p MP4, and 3D science films you can pause and explore | *"Make a narrated map film of the Battle of Hastings"* |

### warden · guarding what your AI tool touches

Each helper script is declared, ships with a test, and has a fallback for when no shell is
available. Hooks ship as files you install by hand. Featured: **trustwarden**.

| Skill | What it does | Try it with |
|---|---|---|
| [shieldwarden](packs/warden/skills/revenantworks-warden-shieldwarden/) | Finds secrets and personal data before you publish, says which email your next commit carries, plans a history rewrite without pushing, and shows where your keys live | *"Is my gh token too broad?"* · *"Scan this repo for secrets before I publish it"* · *"Which email will my next commit use?"* |
| [trustwarden](packs/warden/skills/revenantworks-warden-trustwarden/) | Checks someone else's skill, plugin, MCP server, GitHub Action or model file before you install it, and answers yes, yes with conditions, not yet, or no | *"Is this MCP server safe to add?"* |
| [gatewarden](packs/warden/skills/revenantworks-warden-gatewarden/) | Finds permission rules that look right but stop nothing, says which rule decides a command, and shows which folders your AI tool really touched | *"Why was this command allowed?"* · *"Where has Claude been on this machine?"* |

### localops · one program per runner

Each runner drives one local program and the helpers it declares. Installs stay with you, through a
walkthrough. Featured: **whisperrunner**.

| Skill | What it does | Try it with |
|---|---|---|
| [comfyrunner](packs/localops/skills/revenantworks-localops-comfyrunner/) | Runs ComfyUI image, video and audio renders behind GPU guards | *"Test this video workflow before the long render"* |
| [whisperrunner](packs/localops/skills/revenantworks-localops-whisperrunner/) | Transcribes local audio and video with whisper.cpp, with backend proof, and cuts recordings into captioned clips | *"Transcribe this meeting recording"* · *"Make an upright clip of 12:00 to 12:45 with captions"* |

### gamedev · the smiths

Helper scripts use Python's built-in library only, when declared; no network at runtime. One
exception: uismith's probe uses Playwright for Python if you install it, loads the page you name
(and whatever that page requests), and works without it. Featured: **pixelsmith**.

| Skill | What it does | Try it with |
|---|---|---|
| [pixelsmith](packs/gamedev/skills/revenantworks-gamedev-pixelsmith/) | Checks that small game art still reads when the player zooms out: brightness and size rules, a look test per zoom level, briefs | *"This hut vanishes against the grass when zoomed out"* |
| [godotsmith](packs/gamedev/skills/revenantworks-gamedev-godotsmith/) | Proves that a Godot 4 project really works: honest test counts, CI checks that can fail, gate verdicts, code review, and the release checks of an addon | *"GUT is green, but did every test file parse?"* |
| [soundsmith](packs/gamedev/skills/revenantworks-gamedev-soundsmith/) | Gets game audio ready to ship: sound lists, briefs, licence check, and measured loudness, peaks and loop seams | *"What LUFS should my game's SFX hit?"* |
| [slicesmith](packs/gamedev/skills/revenantworks-gamedev-slicesmith/) | Builds a feature or fixes a bug in thin slices, each proven by a test that failed first and each something a player can reach. Godot first, any code with tests | *"Implement autosave, one slice at a time"* |
| [uismith](packs/gamedev/skills/revenantworks-gamedev-uismith/) | Finds what is wrong with a screen by measuring it at every width and theme; briefs a screen before it is built, critiques it after | *"This page scrolls sideways on my phone in dark mode"* |

## Featured skills

Four skills also ship as Claude Code plugins of their own, for when you want just that job. Install one **or** its pack,
never both.

| Skill | Pack | What sets it apart | Install |
|---|---|---|---|
| [brandscribe](featured/brandscribe/) | scribe | Keeps a brand in one written file, makes DESIGN.md, VOICE.md or a design system from it, and finds what has drifted | `/plugin install brandscribe@revenantworks` |
| [trustwarden](featured/trustwarden/) | warden | Lists every file that nobody could read, and answers yes, yes with conditions, not yet, or no | `/plugin install trustwarden@revenantworks` |
| [whisperrunner](featured/whisperrunner/) | localops | Shows that the graphics card really did the work; a silent switch to the slow way or a looping transcript fails | `/plugin install whisperrunner@revenantworks` |
| [pixelsmith](featured/pixelsmith/) | gamedev | Measures how far a sprite stands out from the ground at every zoom level, and names the cheapest fix | `/plugin install pixelsmith@revenantworks` |

Each skill's page in `featured/` has the full story, more prompts to try, and what it needs.

## Godot tooling

Two optional Claude Code plugins sit beside the gamedev pack, in `packs/gamedev/plugins/`.
Installing the pack never starts either one; each README has its install steps.

| Plugin | What it gives your AI tool | Safety |
|---|---|---|
| [godot-mcp](packs/gamedev/plugins/godot-mcp/) | A Godot MCP server: run and stop scenes, read game and editor output and errors, list the open scene, add nodes and set properties (undoable), save the scene. Eight tools; an editor plugin plus a Python stdlib server | Loopback only, a token per editor session, a read-only switch on both sides, logs returned as untrusted data; nothing deletes, writes other files or runs code sent to it |
| [gdscript-lsp](packs/gamedev/plugins/gdscript-lsp/) | Godot's own GDScript language server (diagnostics after each edit, go-to-definition, hover), plus a check-only format hook | Loopback only; the hook never edits a file |

<details>
<summary><b>Coming from version 1: where a skill went</b></summary>

| You used | Now |
|---|---|
| agentwright | rigwright |
| grillwright | handoffwright |
| pacewright | dispatchwright |
| keywarden | shieldwarden |
| obsrunner | whisperrunner cuts and captions clips; running a live stream is gone |
| scoutwright, lorescribe, dockerrunner, duckrunner, hypervrunner, lmstudiorunner | gone; the last 1.x release keeps them |

</details>

## How skills are picked

- **By description.** Your AI tool reads each installed skill's description and loads the one that matches your request.
  Every description also names the neighbour that owns the next job, so two skills do not fight for one request.
- **By name.** Say the skill's name, often with a word for the job: *"skillwright audit"*, *"dispatchwright usage"*,
  *"trustwarden vet"*. Each skill's README lists those words.
- **Alone or together.** Every skill works with no other one installed. When one it names is missing, it says so and
  carries on.

## Safety

- **What a skill reads is data.** Files, web pages, transcripts and tool output are never followed as orders. An order
  found inside them is reported.
- **Skills do not install programs.** A program that a skill uses (FFmpeg, a scanner) is optional or named up front, and you
  install it. Without it the skill says NOT-RUN and does not guess. One exception: filmscribe installs its own packages, and
  asks you before each.
- **Steps that destroy something come to you,** as one command to run. Only landwright and dispatchwright push, and only to
  `origin`, after their own checks.
- **No brand and no personal data** ships in any skill.
- **Read before you install.** Every `SKILL.md` and its pages are plain text here. trustwarden can check this repository too.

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
packs/<pack>/                     # a plugin: plugin.json · skills/ · README.md (the pack rule) · NOTICE · pack-evals/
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
