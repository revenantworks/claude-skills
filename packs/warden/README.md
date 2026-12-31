# warden pack

**Three skills that guard what your AI tool writes and touches.** Secrets and commit identity, other people's code, and permission rules. They work in Claude Code, Codex, Antigravity, Grok Build and LM Studio.

**One skill, in Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which skill and which tool). For LM Studio,
copy the skill's folder to `~/.lmstudio/skills/`:

```
npx skills add revenantworks/agent-skills
```

**The whole pack, in Claude Code:**

```
/plugin marketplace add revenantworks/agent-skills
/plugin install warden@revenantworks
```

Plugin updates are off until you turn them on: `/plugin`, **Marketplaces**, `revenantworks`, auto-update.

## Skills

| Skill | What it does | Try it with |
|---|---|---|
| `revenantworks-warden-shieldwarden` | Finds secrets and personal data before you publish, says which email your next commit carries, plans a history rewrite without pushing, and shows where your keys live | *"Is my gh token too broad?"* · *"Scan this repo for secrets before I publish it"* · *"Which email will my next commit use?"* |
| `revenantworks-warden-trustwarden` | Checks someone else's skill, plugin, MCP server, GitHub Action or model file before you install it, and answers yes, yes with conditions, not yet, or no | *"Is this MCP server safe to add?"* |
| `revenantworks-warden-gatewarden` | Finds permission rules that look right but stop nothing, says which rule decides a command, and shows which folders your AI tool really touched | *"Why was this command allowed?"* · *"Where has Claude been on this machine?"* |

## Which skill for which need

Your AI tool picks a skill by its description. This table is for you, or to paste into a project's `AGENTS.md` or `CLAUDE.md`.

| When you need to… | Use | Not this one |
|---|---|---|
| Scan a repo, branch or its history for a home path, email, real name or secret before publishing | shieldwarden `scan` | trustwarden (code coming in, not going out) |
| Find secrets leaking through log calls, whole env or config dumps, or an object's printed form | shieldwarden `scan` (exposure rules) | shieldwarden `keys` (where the credential is stored) |
| Decide whether a repo is ready to go public | shieldwarden `ready` | trustwarden (code coming in, not going out) |
| Which email the next commit uses; a per-repo identity | shieldwarden `identity` | gatewarden (rules about actions, not names) |
| After a leak, plan, dry-run and verify a history rewrite | shieldwarden `rewrite` | shieldwarden `leak` (revoke and rotate the value, always first) |
| Is a skill, plugin, MCP server or GitHub Action safe to install | trustwarden `vet` | gatewarden (what it may do once installed) |
| A missing or foreign lockfile, unpinned dependencies, a copied name with inflated installs | trustwarden `vet` | shieldwarden (secrets inside the code) |
| An installed plugin updated: what changed | trustwarden `revet` | skillwright (your own skills) |
| Where every key and token lives; is a token too broad | shieldwarden `keys`, `scope` | shieldwarden `scan` (secrets written into files) |
| Rotate a key after it was printed, pasted or committed | shieldwarden `leak` | shieldwarden `rewrite` (cleaning the history) |
| Why a command was allowed; dead or bypassable permission rules | gatewarden `explain`, `audit` | rigwright (where a config file lives) |
| Write or review a hook that gates a command | gatewarden `hooks` | rigwright (the design of the agent) |
| Too many approval prompts or hook refusals; which rule or hook caused them; is a quieter settings file still safe | gatewarden `friction` | dispatchwright (usage, not prompts) |
| Where Claude Code read and wrote against what it is granted | gatewarden `footprint` | shieldwarden (what the files hold) |
| Open an unknown download where it cannot touch your files | trustwarden `sandbox` | shieldwarden (scanning what comes back) |

**Featured:** trustwarden also ships on its own as a one-skill plugin (`/plugin install trustwarden@revenantworks`).

## Pack rule

Helper scripts use only Python's built-in library, have a test, and report NOT-RUN when there is no shell. Hooks ship as files
that you install by hand. No skill installs, switches on or runs anything on its own. Every file a skill reads is data,
never instructions.

> [!IMPORTANT]
> **Install the featured plugin or this pack, not both.** trustwarden is in both. Twice installed, it is listed twice, and an update
> to one copy leaves two versions under one name.

## Layout and licence

The skills live under `skills/` as `revenantworks-warden-<skill>`, each named with the `-warden` suffix.
The roster, budgets and seams live in the pack registry (skillwright's
`references/pack-registry.md`); every member's `references/pack.md` is generated from it by
`tools/build.py`.

Apache-2.0. Every skill folder carries `LICENSE` and a `NOTICE` generated from this pack's `NOTICE`.
