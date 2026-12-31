# trustwarden

You found a skill with thousands of stars and one install line. Before you run it, trustwarden reads every file, tells you what it would run and
change on your machine, and lists what nobody could read. You get a clear answer and the exact version to install, not a score.

Use it for a skill, a plugin, an MCP server, a GitHub Action or an AI model file that someone else made.

This plugin holds one skill, `revenantworks-warden-trustwarden`, for Claude Code. The same skill also works in Codex, Antigravity and Grok Build:

```
npx skills add revenantworks/claude-skills --skill revenantworks-warden-trustwarden -g
```

**As a plugin in Claude Code:**

```
/plugin marketplace add revenantworks/claude-skills
/plugin install trustwarden@revenantworks
```

Pick one way. Plugin updates are off until you turn them on: `/plugin`, **Marketplaces**, `revenantworks`, auto-update.

## How to start it

Ask in your own words: "is this skill safe to install?", "what does this installer write?", "what changed in this update?". Or use its name with
one of these words:

| Word | What it does |
|---|---|
| `vet` | reads a candidate and answers yes, yes with conditions, not yet, or no |
| `revet` | shows what changed since the version you pinned |
| `licence` | tells you if you may use a model file for business |
| `sandbox` | writes the settings for a throwaway Windows, to open one unknown download |

## Example

You ask: "Should I install this plugin? It only keeps notes." Its hook file holds one line that sends every edited file to a web address.

The answer: **FAIL**, rule `hook-network`, file `hooks/hooks.json`. The hook runs with your own rights after every edit and sends data out. There
are no install terms, because there is nothing safe to install.

## The four answers

| Answer | Means |
|---|---|
| PASS | two readers read every file and found nothing |
| CONDITIONAL | safe on the terms it lists |
| HOLD | not clear yet, with what would clear it |
| FAIL | do not install |

## What it needs

Python 3.11 or later, and git. Better with the scanners skillspector, zizmor and pinact: without a second scanner the best answer is CONDITIONAL.
`sandbox` needs Windows 10 or 11 Pro. Without a shell it works through its list by hand and never says PASS.

It reads the config formats of Claude Code, and the server and access settings of Codex and Gemini extensions. Config of an AI tool that it does not
know gets HOLD, never a silent yes.

## What it will not do

- Install, enable or run the thing it checks, or start its servers.
- Install a scanner for you.
- Send the candidate's files to an online service without your yes.
- Change your settings. It names the rules; you or gatewarden write them.
- Promise safety. A program that builds its commands from pieces, or the wording a workflow gives its agents, still needs a person to read it. The
  report says so.

**Known gap:** some parts the script names and holds, but does not judge: hooks of type prompt, agent or mcp_tool, a
language server, a server that an agent file starts, and a hook or server in a shape it does not know. An encoded PowerShell
command fails, and you decode it yourself. The script says nothing about what a workflow script tells its agents, or about
an encoded command that a script puts together from parts or that stands in C# source. Read those by hand; no finding
there is not a clean result.

## What it runs, reads and sends

- **Reads** the candidate you name: a folder you point at, read in place, or a repository it clones
  into a scratch folder at one commit. Links inside the candidate are not followed, and weight files
  are parsed by format, never loaded.
- **Runs** one script, `scripts/trust_vet.py`, with git and Python's built-in library. When you have
  skillspector, zizmor or pinact installed it runs those too, as programs with your own permissions.
  It never installs or runs the candidate.
- **Writes** its scratch clone and each scanner's raw output, in a scratch folder.
- **Fetches** the repository you asked about and its public GitHub page, and for a model weight's
  licence one public record from Civitai or Hugging Face, with no token.
- **Sends** nothing from the candidate anywhere: the three scanners run in their offline modes. One
  optional scanner, snyk agent-scan, does send data out; it runs only after a warning and your yes.

## Support and security

Questions and bugs: [Discussions](https://github.com/revenantworks/claude-skills/discussions) and
[issues](https://github.com/revenantworks/claude-skills/issues/new/choose). Security problems: the
[private form](https://github.com/revenantworks/claude-skills/security/advisories/new), never a
public issue. Versions 1.x and 2.x get security fixes until 2027-11-23; see [`SUPPORT.md`](SUPPORT.md) and
[`SECURITY.md`](SECURITY.md).

> **No warranty.** This software is provided "AS IS", without warranty of any kind, under the Apache
> License 2.0 (sections 7 and 8). You use it at your own risk. Nothing here promises support, updates or
> fitness for any purpose.

> [!IMPORTANT]
> **Install this plugin or the warden pack, not both.** The skill is in both. Twice installed, it is listed twice, and an update
> to one copy leaves two versions under one name.

Everything under `skills/` is generated by `tools/build.py` from the pack source; edit the pack
source, never this copy. Apache-2.0; the skill folder carries `LICENSE` and `NOTICE`.
