# shieldwarden

You are about to make a repo public. Somewhere in its history there may be a key, your home folder's name or your private email. shieldwarden finds
them, tells you the file and line without repeating the value, and walks you through the repair.

Use it before you publish or share work, and on the day a key leaks. It also shows where your keys are stored and what a GitHub token may do.

<!-- steps:begin (tools/build.py) -->
## Install

**In Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which of them you use):

```
npx skills add revenantworks/agent-skills --skill revenantworks-warden-shieldwarden -g
```

Leave out `-g` to install it for one project only. `npx skills` is an open-source tool by Vercel. It sends anonymous
usage data unless the environment variable `DISABLE_TELEMETRY` is set to `1`.

**In Claude Code, with the rest of its pack:**

```
/plugin marketplace add revenantworks/agent-skills
/plugin install warden@revenantworks
```

**By hand, and in LM Studio:** copy this folder to `~/.claude/skills/` for Claude Code, `~/.lmstudio/skills/` for LM Studio, or
`~/.agents/skills/` for the others. In LM Studio, type `@` and the skill's name to open it yourself.

Pick one way. A skill that is installed twice is listed twice.
<!-- steps:end -->

## How to start it

Ask in your own words: "is this repo safe to publish?", "which email will my next commit use?", "I pasted my key into the chat, what now?". Or use
its name with one of these words:

| Word | What it does |
|---|---|
| `scan` | finds secrets, home paths, emails and names in a repo, its history or a folder |
| `ready` | says READY or NOT READY before a repo goes public |
| `identity` | shows the email your next commit will carry, and which setting decides it |
| `rewrite` | takes something out of git history, tried on a copy first |
| `keys` | lists where keys and tokens are stored on this computer |
| `scope` | says what your GitHub token may do, and the least it needs |
| `leak` | replaces a key everywhere it is used |
| `preflight` | says what a command would print about your key, before it runs |

## Example

You ask: "Did my email end up in this repo?" The answer:

`email-address` in `docs/setup.md`, added in commit `4f1c2ab`, line 12, domain `example.org`. The file is clean today, but the old commit is still
public. Next comes a plan: a backup, a rewrite on a copy, a second scan, and one command for you to run.

The address itself is never shown. You open the line yourself.

## What it needs

Python 3.9 or later and git. Better with gitleaks, which looks for more kinds of keys. `rewrite` needs git filter-repo. `scope` needs the GitHub CLI.
Whatever is missing is listed as NOT-RUN.

Your real names go into a private list on your computer, outside every repo. The skill gives you the command that creates it. Without that list, names
are not checked, and the report says so.

It reads the settings files of Claude Code in full. In the settings of other AI tools it looks for secrets, hooks that use the network and unknown
servers; their permission rules are listed as not judged.

## What it will not do

- Push, or force-push. You run that command.
- Show a value it found, even when you ask.
- Create or cancel a key, or ask you to paste one.
- Read your mail, or work that is not yours.
- Promise that nothing is left. A scan finds known shapes. A secret that looks like ordinary text needs a person to read it.
