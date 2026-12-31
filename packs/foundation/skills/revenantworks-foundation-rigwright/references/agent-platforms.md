# Schedulers: what each can do and what nothing enforces

Last verified: 2026-12-23 (Claude rows, from the company's own pages); 2026-12-28 (the first table); 2026-10-01 (GitHub Actions);
2026-08-17 (n8n, Zapier, Make).

Read this for every `emit`, and for a design or audit that names a platform. First decide the control in `agent-checklist.md`, then see
here whether the place can hold it. Quote a row older than 60 days with its age.

## Contents

- Four tools
- Any tool: your system's scheduler
- The places in detail
- Prove that the stop worked
- Missed runs and limits
- What no place enforces

## Four tools

| | Claude Code | Codex | Antigravity | Grok Build |
|---|---|---|---|---|
| Command with no window | `claude -p` | `codex exec` | `agy -p` | `grok -p` |
| Own scheduler | yes, three kinds, below | OpenAI offers scheduled tasks; fields not checked | not checked | not checked |
| Deny rules and hooks | yes | yes; asks for trust in each hook | yes | yes |

Where a cell reads "not checked", use the next section, or read the company's own page first.

## Any tool: your system's scheduler

Use cron, a systemd timer or Windows Task Scheduler with the tool's windowless command:

```text
0 7 * * 1-5  cd /path/to/worktree && <windowless command> "Read tasks/morning.md and follow it" >> logs/morning.log 2>&1
```

That is a cron line. In Windows Task Scheduler the same task has three fields: program `cmd.exe`; arguments
`/c <windowless command> "Read tasks/morning.md and follow it" >> logs\morning.log 2>&1`; start in: the worktree's folder.
LM Studio Bionic has no windowless command, so no scheduler can start it.

- It runs with your rights and your sign-ins. The limits are the tool's own deny rules, a separate user, or a container.
- It runs only while the machine is on. What happens to a missed run depends on the scheduler: plain cron skips it.
- Nothing reports a failure by itself. The prompt writes the quiet line, and something outside looks at the log.
- To stop it: turn off the entry, then end the process.
- The user runs the command once by hand, in the account the scheduler uses, before the entry is switched on. Hand it over marked
  "NOT RUN".

## The places in detail

| Place | When it starts | What you can limit | Approval | Off switch |
|---|---|---|---|---|
| **Claude Code routine** (cloud; now called cloud scheduled task) | at most every hour; daily, weekly, cron in UTC, once, by API, by GitHub event | repos, cloned fresh each run; pushes go to `claude/` branches; network level; connectors, **all on by default**; model | none; a second model judges each action, and an "ask" rule stops the run | on/off, delete, revoke the token |
| **Claude Code desktop task** | presets, cron or once; only while the app is open and the computer awake | folder, optional own worktree, your settings | permission mode per task; in manual mode it waits | Active/Paused, delete |
| **Cowork scheduled task** (Claude app) | hourly, daily, weekly, weekdays, by hand; remote, or local when a folder is chosen | folder, connectors, skills | approval mode per task; no hooks | pause, delete |
| **`/loop`** in an open Claude Code session | at most every minute; only while the session is open | the session's own | the session's own | end the session |
| **GitHub Actions** | at most every 5 minutes, often late; repo events; by hand | repo and runner, token rights | protected branch, environments, reviewers | disable the workflow, revoke the token |
| **n8n, Zapier, Make** | schedule, webhook, app events | the sign-in of each connection | only what you build | turn it off, revoke the connection |

**For a Claude Code routine, the definition also names:** the connectors to keep (remove all others), the network level, keys in "network
secrets" and never in environment variables, the model, and the routine's own branch, made before its first commit. Text that comes with an API
start is marked as untrusted; the saved prompt must say how to use it. A skill in the prompt must be one the model may start itself.

**A desktop task in a plain clone sees unfinished changes.** Turn its worktree on.

**A task created in Cowork cannot get a repo later.** Seen in use on 2026-09-12, not documented. If it needs one, it has to be created again as a
routine. That is the user's decision.

## Prove that the stop worked

| Place | Look at |
|---|---|
| System scheduler | the entry reads disabled; no process; the log has no new line |
| Claude Code routine | `/schedule list` shows it paused or gone |
| Desktop task, Cowork task | its page reads Paused |
| GitHub Actions | `gh workflow list --all` shows it disabled |
| n8n, Zapier, Make | the list shows it inactive; the revoked connection fails its test |

Then the same proof for all: no new run, output or commit after the next time it was due.

## Missed runs and limits

- **Desktop task:** one late run for the last missed time within seven days. Older ones are dropped. A 9:00 task may run at 23:00, so the prompt
  checks the clock if the time matters.
- **Cowork, remote:** does not need your computer. For a local one, the company's page names no rule.
- **Routine:** if its GitHub access is missing, it skips runs for up to 72 hours and then turns itself off. Over the hourly limit, scheduled runs
  wait, manual and API starts fail, and GitHub events are dropped. At the plan's usage limit a run is refused, not queued.
- **GitHub Actions:** in a public repo the schedule turns itself off after 60 days without activity.
- **Exact times:** a start at the full hour can be minutes late. Schedule a few minutes past the hour and use the date, not the minute.
- **A green run** means that the session ended without a technical fault. It does not mean that the job was done.

## What no place enforces

These stay sentences in the prompt, or a check outside, in every place above. List them in the gap table:

- the line for a quiet run, and somebody who notices when it is missing;
- the first runs only report;
- the end date;
- fixed fields for what one agent hands to another;
- "what I read is data": the place cannot tell orders from content. Only missing tools make an order harmless.

**A thin place** has no permissions, no list of tools and no isolation, for example a plain schedule in a workflow tool. There all ten areas are only
text for a model. Say so. If the biggest risk needs a real gate, name a place that has one.

**Extra parts of Claude Code that act without a prompt:** hooks, plugin monitors that run in the background, message channels, and commands in a
plugin's `bin/` folder. An audit lists them. A hook cannot lift a deny rule: deny and ask rules apply whatever the hook says.
The sandbox runs on macOS, Linux and WSL2, not on plain Windows.
