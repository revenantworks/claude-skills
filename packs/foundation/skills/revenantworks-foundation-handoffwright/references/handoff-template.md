# Handoff template

**Read this file when:** you write a handoff or a task brief (SKILL.md, Write, step 2) or run `now`. Copy the shape, never the example words. Leave out a section
that has nothing real in it.

## Contents

- Resume shape
- Task-brief shape
- Rules for both
- Starter prompt
- Where the file lives
- Before you commit

## Resume shape

```markdown
# RESUME: <name of the work> (<status in one line>)

Written <date and time>, <why now>. Start the next session from <path>.
<In a dispatchwright run: "Load dispatchwright, then run its `resume`.">

## Incident notes
<Only if work was nearly lost: what happened, how it was recovered, the one rule that stops a repeat.>

## State now (read from git, not from a report)
- <repo>: <what landed>, at <sha> on <branch>, seen with `git log --oneline origin/<default branch> -5` after a fetch.
- <change outside git>: undone by `<exact command>`, or restored from `<place of the old value>`.

## Owner decisions (do not ask again)
- Verbatim: "<the user's own words>"
  Reading: <your interpretation, only if one is needed>

## Tried and ruled out
- <approach> · evidence: <sha, test name or log line that shows it failed> · why: <one line>

## Next (in order)
1. <step, with enough context to start cold>
   Done when: <a command, or a result anyone can check>

## Questions for the user
1. <a decision only the user can make, with the options>
```

- A `Verbatim:` line holds the user's own words. A `Reading:` line is yours; the next session confirms it.
- A ruled-out approach without evidence is a guess: leave it out, or mark it unverified.
- A step goes under Next only after you read its log, output or file and saw that it is unfinished. "Still to do" is a claim, just like "done".

## Task-brief shape

Same head, Owner decisions, Tried and ruled out, and Questions. In place of State now and Next:

```markdown
## Starting point
<what exists now, at <base sha> on <branch>; what was already found, so nobody searches again>

## Work, limits, exclusions
<the job; what is out of scope; what must not change>

## Dependencies
- <what this work builds on>: landed at <sha> | not landed: <build it first, or wait for what>

## Steps
1. <step>
   Done when: <command or visible result>
   Undo (risky steps only): <the command, or the place of the old value>

## Model
Model: <model and effort, from promptwright>
<Without promptwright: "Model: unassigned, ask promptwright". Never a guess.>
```

- A dependency has landed only if git shows it at the base sha.
- If a step edits files with a script, say so in the brief: keep each file's own line endings and check the number of matches. A text write on Windows can
  change every line ending, and the next exact match then finds nothing.

## Rules for both

- **Every command works in a fresh session on another machine.** Point at the repo's own command block, or give the form for each system.
- **No handle that belongs to this session**: a script path or run id the tool gave this session, or a path in its working folder. A later session is
  refused when it uses one. Put the text itself in the file, and say how a fresh session gets its own.
- **Any command that makes a branch for a push starts from origin:** `git fetch origin`, then `git switch -c <branch> origin/<default branch>`.
  A local main can hold history that was removed on purpose, and the push would publish it again.
- **About one screen for each repo.** Past 150 lines, move detail to linked files.
- **One home for a status that can change.** Other places point to it.

## Starter prompt

It goes in the chat, in a fenced block that ends the reply. It is never part of the file. It points at the file and does not repeat it.

```
Work in <repo name> (<path of the clone, or how to get one>).

Read <path/to/handoff.md> first. It is committed at <sha> on <branch>,
<local only, not pushed | on origin>.

<Only if the first task needs one: Load <skill> first.>

First task: <one sentence>

<Only what the file cannot carry: a decision made just now, an access
note, a "do not do X" a reader might otherwise do.>
```

- **Read sha, branch and worktree path from git in the call that commits** (`git rev-parse HEAD`, `git rev-parse --abbrev-ref HEAD`), never from the text of the
  brief. In an ignored folder, or after a commit that failed, there is no sha: write *uncommitted* and the path.
- **Always give the path of the file.** A search for "the handoff" can find an old one.
- **Say "local only" when it is not pushed**, and tell the user to land it before the prompt is used in the cloud or on another machine.
- **Name the clone this machine already has** (its `git remote get-url origin` matches). A second clone means two writers and tools wired to the wrong folder. Only a machine without a clone gets the clone command.
- **No secret values.** Drop every line that has nothing to say.

**How to hand it over.** In a web chat, the user pastes the block. For a session in a terminal, save the prompt in a file outside the repo and give one command, run in the repo,
whose message is `Read <absolute path> and follow it exactly.`:

| Tool | Open a session with that message | Run it without a window (for `now`) |
|---|---|---|
| Claude Code | `claude "<message>"`; press Enter if it opens without sending | `claude -p "<message>"` |
| Codex | not checked: open it in the repo and paste the message | `codex exec "<message>"` |
| Antigravity | not checked: open it in the repo and paste the message | `agy -p "<message>"` |
| Grok Build | not checked: open it in the repo and paste the message | `grok -p "<message>"` |
| any other tool | open it in the repo and paste the message | none known: end as Write does |

## Where the file lives

- **In a dispatchwright run:** `.dispatch/runs/<run-id>/RESUME.md`, beside the ledger.
- **Otherwise:** `RESUME.md` in the project root.
- **More than one open handoff in a repo:** `HANDOFF-<slug>.md`, the slug a short name of the work (`HANDOFF-auth-migration.md`). A later handoff for the same
  work overwrites its own file; it never adds a dated copy.
- **The work is finished:** whoever finishes it adds `> Closed <date>: <how it ended> (<sha>).` under the title, in the same commit.
- **An older file for the same work under another name:** add `> Superseded by <path> on <date>.` to the old file, in the same commit, and leave nothing in it
  that reads as the next step. A note in the new file does not help the reader who opened the old one.
- **No remote:** say in the first lines that this local commit is the only copy.

## Before you commit

Look for these, and fix what you find:

- a State now line without a sha, or with a sha copied from the chat;
- "done" beside a step whose test or push nobody saw;
- a Next step that says "continue" and names no file, command or decision;
- two files in the repo that both read as the current handoff.
