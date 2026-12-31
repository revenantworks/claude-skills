# The description: how a skill gets started, and why it did not

Read this when you write or repair a description, and for Diagnose.

A tool shows the model only names and descriptions. From these it decides what to open. The best body is useless behind a weak description.

## Contents

- Rules
- The test with ten requests
- Tuning
- Mistakes
- Diagnose: it did not start, or it cost too much

## Rules

- **What, then when, in the third person.** Use the words a user would type, not yours.
- **The main use first.** Lists of skills are cut from the end. Aim for 600 characters, never over 900. The format refuses more than 1,024.
- **When, not how.** Do not describe the steps. A model that has read a summary may follow it and never open the skill.
- **Cover every job.** If the body can audit, build and repair, each has its words here. Put the list of jobs in the body beside the description and compare them one by one. A job that is missing here is never found.
- **Name the words that call it,** such as its name and its sub-commands.
- **Lean towards starting.** Models open skills too rarely. "Also when they do not say X" helps. Push towards the job, never beyond it.
- **Close with the border.** Name the nearest thing it is not for, and who does that.
- **Nothing important only in the body.** The body is read after the choice.
- No colon followed by a space, unless the whole text is in quotes.

## The test with ten requests

This is the quick check while you write; the trigger table in `evals.md` is the full one. Write ten real requests: seven that should start it, three near misses that should not. Decide each with only the name and description in view. A wrong answer is a fault of the description. For a set of skills, test the whole set at once: each request has one owner or none.

"Summarize this" is too easy to tell you anything, since no model opens a skill for it. Use requests with some substance.

## Tuning

Split the trigger table: 60 percent to work with, 40 percent put away, with near misses in both. Change the text at most three times, looking only at the first part. Keep the version that does best on the part you put away. If your tool can do this by itself, use that (Claude Code's skill-creator has such a loop).

After a change, test again with a judge that sees only the descriptions. A new date in the test file is not a test.

## Mistakes

"Helps with documents". Words only the author uses. The when-part in the body. A border so wide that it takes another skill's work. Brand talk in place of trigger words.

## Diagnose: it did not start, or it cost too much

**No citation, no finding.** Each finding says where it was read: a line of the session record, a row of the trigger table, the text of the description. Each number comes from the record or from a command you ran now.

1. Get what is missing in one round: which skill, which session, the exact request, and what happened. "It didn't work" is not enough to go on.
2. Read the description and the trigger table. Is the request, or one like it, in the table?
3. Read the record around the request. Was the skill in the list? Was it opened? Did another one start? For cost: which files were read, and does the skill say they should be? Your tool's own report helps if it has one (in Claude Code: `/context`, `/skill-doctor`).
4. Name one cause. If there are two, put the bigger first.

| Cause | What shows it | The repair |
|---|---|---|
| The user's words are not in the description | no row for the request, skill not opened | description and a new trigger row (Audit) |
| Another skill claims the request | the other one started | the border line in both descriptions |
| The list was cut | long description, or many skills installed | shorten it (Slim), or install fewer |
| It started and read too much | files read that the job did not need | body and pages (Slim) |
| The rules files used the room | a long AGENTS.md or CLAUDE.md, read each time | rigwright |
| The prompt itself is long | a system prompt of thousands of tokens | promptwright `slim` |
| The model was too weak or too strong | it failed and tried again, or a simple task on an expensive model | promptwright `model` |

Then stop. The repair is its own job and gets its own yes. If the record does not decide it, write **not determined**, and name the one thing that would.
