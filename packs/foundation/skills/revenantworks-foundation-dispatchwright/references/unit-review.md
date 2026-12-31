# Unit review and the decision list

Read this when a writer unit returns, and when a run will last more than one session.

## Review of one unit

Every writer unit gets two stages, in this order. A mechanical row (a docs sync, a status table) may take
stage 1 alone; its row says so. The reviewer has a fresh context. A different model or company is better
still, because it does not share the writer's blind spots.

**Stage 1. Did it do what the brief says, and only that?**

1. Every item in the brief is there, by path or commit and not by the unit's word.
2. `git diff --name-status <base>..<sha>` lists only paths in `files_allowed`.
3. No push the brief did not name, no deleted test, no changed assertion the brief did not name.
4. The test total matches the expected total.

A failure goes back as one fix round with the failed item quoted. The row stays `unverified`, and stage 2
waits.

**Stage 2. Is the work good?** The reviewer reads the diff and the source files the brief names. It looks
for correctness, a test that proves the change, readable code, dead or repeated code, and anything that
weakens a check. It ties every changed block to a finding or a request, and works out any headline figure
again. It checks each claim against the source, not against the report.

- The reviewer reports. It does not fix. A finding becomes a fix round.
- A reviewer that recommends a command runs it first on a scratch copy. A command that signs, sells,
  publishes or deletes is only read, and the report says so.
- **To disprove a diagnosis, run the real repair** on inputs the finder did not use. Write the build brief
  after that result.
- After a fix round, check only what the round changed. One such check is enough; record what is left.

## Decision list

Keep `decisions.md` beside the ledger. The ledger says what each unit did. This list says what is settled
and what is not.

| Part | One line per | Columns |
|---|---|---|
| Decided | decision | id, decision, who settled it, date, the words or commit it rests on |
| Open | question | id, question, who settles it, rows it blocks, options with the recommended one first |
| Blocks | ledger row | row, the open questions it waits on |

- A question moves to Decided only on the person's own words, quoted, or on a landed commit. A unit's
  report settles nothing.
- A row that waits on an open question is not started. Start every other row first, then ask.
- Strike a changed decision through and write the new one below it. Do not delete it.
- `resume` reads this list after the ledger.
- A decision that changes the scope or a milestone stops the wave for the user's go.
- In a public repo the list stays out of git, like the ledger.
