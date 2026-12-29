# Record: the settled decisions

**Read this file when:** you run `record` or `questionnaire`, or a grill has its first answer. Any builder can use the record without knowing this skill.

## Where it lives

- In a repo: `GRILL-<slug>.md` in the project root, the slug a short name of the work. A later grill of the same work updates the same file.
- The user names a spec, a plan or an issue: a section `## Clarifications` at its end, and no new file.
- No file tools: in the chat, in one fenced block, and say so.

Write it as the answers land, not from memory at the end. Never commit it unasked.

## Shape

```markdown
# Grill: <title>

Lens: <target> · Rounds: <n>
Outcome: <Clear | Open MUST: <areas> | Open SHOULD: PROOF | Not worth building: <reason>>

## Settled
| # | Area | Decision | Source |
|---|---|---|---|
| 1 | JOB | Autosave every 5 minutes and on scene change | Said |
| 2 | CONTRACT | Old saves load unchanged | Said |
| 3 | DETAIL | No on-screen notice | Assumed (➡ accepted) |

## Done means
- <the check, test or reviewer that proves it>

## Out of scope
- <what this work will not do>

## Open
- [?] <question>: <why it matters>

## Log
### Session <YYYY-MM-DD>
- Q1 Trigger → A: timer plus scene change
- Q2 Slot → B ➡: rotating slot
```

## Rules

- **Source** is `Said` (the user stated it), `Read` (from a named file) or `Assumed` (a recommendation without a plain yes, or a DETAIL closed on an assumption).
- **Done means** is never empty when the Outcome is Clear. PROOF never answered: `Open SHOULD: PROOF`, or `Open MUST` when a MUST area is open too.
- **A promise carries a number.** "Reachable", "in year one" or "every season" is settled only with a figure beside it ("about 30", "by day 60"). Ask for it first:
  without one, several different builds all fit the words and none has to reach the goal.
- **The log only grows.** A changed decision gets a new log line, and its Settled row is edited.
- **The last line of the reply**, not of the file: `Next: <who builds>, <command or first step>, reading GRILL-<slug>.md.`

## record

Write it from the conversation so far and ask nothing. A decision the user did not state is marked Assumed.

## grill resume

Read the record. Report its Outcome and the number of `[?]` items. Ask only those, in the order of the areas, then apply "When to stop" in `interview.md`. Each is a question from
an older note: check first that it still holds today. Outcome Clear and no `[?]`: say so and stop.

## questionnaire

For someone else to answer later. Ask the user only two things: who it goes to, and what they need back. If nobody is there to say, write "not known" for both. Then:

```markdown
# Questions for <role>: <title>

Needed by: <date or event> · Return to: <who>

1. <question>?
   Why this matters: <one line>
   Options considered: <A / B / C, or "open">
   Answer:
```

Most important first, JOB and CONTRACT before the rest. Leave out what the reader cannot answer from their own role. A question about how something behaves today goes out only after
you saw it in the current build; `Why this matters` says where.
