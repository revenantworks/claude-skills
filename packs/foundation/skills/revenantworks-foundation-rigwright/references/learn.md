# Learn: put a session's lessons where they load

Read this for `rigwright learn`, "add what we learned to AGENTS.md", or after the same trap twice. The result is one diff per file, after one question.

## 1. Collect

- **Corrections:** "no, use X", "that path moved".
- **Commands that worked in the end,** with their options.
- **Traps met more than once.**
- **Facts that took several searches.** Save where to find them, not a copy.
- **Habits of the repo** that nobody wrote down.

Note for each where in the session it came from. Without evidence, drop it.

## 2. Place

| The lesson | Home |
|---|---|
| True in every session in this repo | the project's rules file |
| True for one part of the repo | a path rule or a rules file in that folder |
| True only for this person or machine | the personal file, never the shared one |
| Several steps that some sessions need | a skill (skillwright) |
| A mistake a tool can find | the repo's own linter or tests, before any hook |
| Must always happen | a hook or a permission rule (gatewarden) |
| The state of current work | the file that keeps the status |
| Obvious, or found by one search, or a one-time thing | nowhere |

## 3. Compare with what loads

- Already there: skip it.
- Makes an existing line sharper: replace that line.
- Contradicts a line: ask the user. Never overwrite in silence.
- The user lifted or changed a rule: search also for what enforces it, such as settings, hooks and tests.

## 4. Ask once

Show the exact lines to add, replace or remove, the file's size before and after, and one line why for each. "Just add them" approves all. Keep each line short and
specific. If a lesson needs a paragraph, it is a page or a skill with a one-line link. This skill does not commit, and the user installs hooks.

In Claude Code the official plugin `claude-md-management` gives a rules file a general quality check. Name it if it is installed.
