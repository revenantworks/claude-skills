# Context: compact, clear or neither

Read this for `dispatchwright context`, or for "should I compact?". A long conversation is read again on
every turn, so a full context costs usage all the time. This page gives an answer. It writes only when the
user asks for that too, or while a run is under way.

## Read first

1. **How full the context is,** from the tool's status line or its context screen (`/context` in Claude
   Code). No figure: ask for it in one line. Never estimate it from the number of turns.
2. **What still runs:** background agents, a workflow, a loop, and ledger rows at `dispatched`.
3. **The user's own line** for compacting, if they set one.

## The first row that fits

| State | Answer |
|---|---|
| A landing, a migration or another write in several steps is half done | **Neither.** Finish it first. |
| Something still runs | **Neither now.** Never clear while it runs. Compact at the quiet point after the next landing. Save the list below first, so that an automatic compaction does no harm. |
| Quiet, the same work goes on, and a piece has just landed or the user's line is passed | **Compact,** after the list below. |
| Quiet, and the work ends or moves to another repo | **Clear** or a new session, after the handoff is written. |
| Quiet, nothing landed, the line is not passed | **Neither.** Say the figure and when to look again. |

## What must be on disk first

1. The ledger: what landed, what runs, what is next.
2. Open questions, in the run's question file.
3. The current step and the one next action.
4. Any rule that exists only in the conversation, into a file.
5. Commit, or name what is not committed.

Before a clear, handoffwright writes the handoff. Afterwards, read these files before you act, and never
start a unit again that still runs.

## Automatic compaction

State no recommended size. Say "automatic, no setting of yours" and offer a test: run the same kind of work
at two settings, and compare the cost per turn, the number of compactions and what was lost. A controller
of many units can compact early, because its state is in the ledger. Research with long pages should compact
late.

In Claude Code, `claude --autocompact <n>` sets the size for one session, and `/autocompact <n>` saves it
for later sessions too. For other tools, look at the tool's own settings. Where the key belongs is
rigwright's.

## The answer

Context and its source · what runs · compact, clear or neither, with one reason · what is not on disk
yet · when to look again.
