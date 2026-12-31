# dispatchwright

Some jobs are too big for one chat: ten repos, forty files, a week of work. dispatchwright splits such a job into small
units, shows you a table of who does what with which model, and waits for your go. When an agent says it is done,
dispatchwright looks in the repo before it believes it.

<!-- steps:begin (tools/build.py) -->
## Install

**In Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which of them you use):

```
npx skills add revenantworks/agent-skills --skill revenantworks-foundation-dispatchwright -g
```

Leave out `-g` to install it for one project only. `npx skills` is an open-source tool by Vercel. It sends anonymous
usage data unless the environment variable `DISABLE_TELEMETRY` is set to `1`.

**In Claude Code, with the rest of its pack:**

```
/plugin marketplace add revenantworks/agent-skills
/plugin install foundation@revenantworks
```

**By hand, and in LM Studio:** copy this folder to `~/.claude/skills/` for Claude Code, `~/.lmstudio/skills/` for LM Studio, or
`~/.agents/skills/` for the others. In LM Studio, type `@` and the skill's name to open it yourself.

Pick one way. A skill that is installed twice is listed twice.
<!-- steps:end -->

## Start

Say what you want done, or use the name:

| Say | You get |
|---|---|
| `dispatchwright plan` and your job | the table of units, models and cost, then a question. Nothing starts before your go |
| `dispatchwright dispatch` | the approved plan runs |
| `dispatchwright resume` | a run that died goes on without redoing finished work |
| `dispatchwright audit` | what really landed, checked in the repo |
| `dispatchwright usage` | what is left of your allowance and how your pace compares with the week |
| `dispatchwright fit` | which units fit before the next reset |
| `dispatchwright spend` | what used up your allowance |

`context` and `refresh` exist too. It can also build a page that shows a running job, and keep a run going while you are
away.

## Example

> **You:** Rename the config key `api_url` to `base_url` in our three services and their docs.
>
> | unit | class | model | effort | est. tokens | est. wall | window |
> |---|---|---|---|---|---|---|
> | U1 to U3 | mechanical | small | low | 60k each | 2 min | this 5-hour window |
> | U4 | structured | everyday | medium | 120k | 5 min | this 5-hour window |
>
> Meters: 5-hour 30% used, this plan about 6 points. CI minutes: one push per repo at the end.
> U1 to U3 run now, one repo each. U4 reviews all three after them. Go?

The table shows real model names from your tool.

## What it needs

- An AI coding tool that reads skills. Without sub-agents it does the units one after the other.
- Git, to prove that work is done. Without git a row stays "unverified".
- Python 3, only for four optional helpers: ledger rows (`ledger_row.py`), the tracker page (`tracker_sync.py`), one
  full test run at a time (`suite_slot.py`) and safe worktree removal (`worktree_remove.py`).
- Your usage figure, when you ask about usage. In Claude Code it can read a status file. In other tools it asks you.

It writes a ledger and briefs to `.dispatch/` in your repo.

## What it will not do

- Start anything before you have seen the table.
- Stop or slow your work because a meter is high. It tells you the number.
- Use the most expensive model without asking.
- Set up schedules (rigwright), write a handoff (handoffwright) or shorten your CI (landwright).
