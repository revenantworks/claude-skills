# Ten control areas for an agent that runs alone

Read this for every design and audit. An audit also reads `agent-audit.md`. Each area says what it decides and what to choose
when nothing speaks against it. An area that does not apply is named with one line why.

## Contents

- 1. Timing
- 2. Limits: soft and hard
- 3. Stopping it
- 4. Protected things
- 5. Handing data on
- 6. What a run reports
- 7. A quiet run
- 8. Failure and retry
- 9. Text from outside
- 10. Splitting reader and actor
- Changing an agent that already runs

## 1. Timing

**When it runs:** on an event, on a schedule or when asked. A schedule states its time zone and what happens when the last run
is still going. Choose: skip and write it down. Store a time that another service fixes in UTC once, in UTC.

**It starts by reporting only.** The first runs say what they would have done. Name the evidence that lets it act with a
person approving, for example ten clean reports a person read, and then alone.

**What each run costs.** Name every meter it draws on: the AI plan, a daily run limit, CI minutes. Replace the estimate after
the first runs.

**When it ends.** Every agent has an end: a date, a number of runs, a budget. It reads that from a file it loads anyway, not
from a date typed into its prompt. At the end it still runs, says that it has reached the end and what is needed to go on.
"Stop silently" looks the same as a quiet day.

**Repeated work has three shapes:**

| Shape | Choose it when | It needs |
|---|---|---|
| Fixed schedule | the calendar drives it, or it must outlive the session | the overlap rule and what a missed run does |
| Wakes itself | the pause depends on what it found, such as a build or a reply | shortest and longest pause, longer pauses when nothing changes, a maximum number |
| Loop in an open session | short waiting while a person is there | an end in the same session; never overnight |

A loop that repeats until a job is done reads a progress file at each pass and writes it before it sleeps. It stops on a check
that a script can run or at its maximum, not when it feels finished.

**A goal that takes hours** is written down first: the result in one sentence, the command or file that proves it, what it must
not touch, the budget and what happens at its edge, when it must ask, and the progress file.

**A job that reads a repo fetches first** and works from the remote branch. If the fetch fails, it stops. A local branch can be
days old and still look fine.

**A new schedule is the last choice.** First look for a schedule that already runs near that time with the access the job
needs, and add a step there.

## 2. Limits: soft and hard

**Soft** is a rule in the prompt. A model can be talked out of it. **Hard** is enforced outside the model: a cap per run, a list
of allowed tools, a protected branch. Every limit that matters exists as both, or the specification says why not. Limits are
numbers.

- **Name who can lift a limit, and where.** Never the run itself. The refusal says where to go.
- **"Ask" is no limit when nobody watches.** The call is denied or the run hangs. Use "allow" with a narrow scope, or "deny" with a
  way to report. In an audit, an ask rule that a run alone can reach is a P0.
- **An open session does not prove that a person looks.** Some tools let a second model approve actions. A model that decides is
  a soft limit. If a person must see an action, write a rule that forces it.
- **A sandbox counts only where it runs.** Name the operating system and whether a blocked command can be repeated outside. For
  text from strangers, use a container or a virtual machine.
- **On your own servers** you own isolation, network access and Git keys. Name who looks after each.
- **Try a new stop condition on today's real input first.** Write down how many cases it stops. One that stops all of them, or
  that nobody has seen stop anything, is not finished.

## 3. Stopping it

At least two ways. **Soft:** a word it obeys at once, in this run and later ones. **Hard:** something it cannot override, such as
turning off the schedule, disconnecting the connector or revoking the key. Name who can use each and who turns it on again.

**Stop what can restart the work first, then the work.** A supervisor that waits for "resume when finished" reads a killed job as
not started and starts it again. Check a minute later that the work is gone: no process, no new output. A stop command that
reports success proves less.

**A definition for the operating system's scheduler is tested by the user,** because importing it can switch it on. Give the import
command and what it should print, marked "NOT RUN".

**Retiring a schedule retires every instruction that can create it again.** Search the docs, script help and comments for its name
in the same change.

## 4. Protected things

Name what it must never read or write by exact identifier: a list, folder, account or id. The rule stands in every prompt, and the
audit searches tool calls for the identifier.

- **Deleting from a generated list.** Before you allow an agent to delete entries that something else rebuilds, read how the
  rebuild decides what is done. Often a removed entry counts as handled and never comes back. Say in the specification how it can.
- **The files a run reads are an interface.** List them under `reads:`. A branch that moves one breaks the next run while its own
  tests stay green. Change the schedule first, see one good run, then merge the move.
- **It gets its own working copy,** such as a worktree on the main branch. In a shared clone it inherits whatever branch the last
  person left. If it must share, it fetches first and stops when the tree has changes or commits that are not on the remote.
- **A push sends the whole branch,** not one commit. Before a narrow push, check that the branch is exactly one commit ahead
  (`git rev-list --count origin/main..HEAD`).

## 5. Handing data on

Data between agents or between runs has a fixed form: fields, types, maximum lengths. Free text is a P1. An agent that takes the text
of another as instructions is a P0.

- **Memory between runs has a named store,** such as a file in the repo, or the specification says "no memory". A scheduled run starts
  fresh. "Do not repeat last week" without a store does nothing. Without one, derive the step from the calendar.
- **The prompt holds the policy; the state is read at each run.** A status copied into a prompt goes stale. If one stands there, it
  carries its date and "check the source, the source wins".

## 6. What a run reports

What comes out, where, and in what form: sections, required fields, maximum length. "Whatever seems useful" cannot be checked.

- **One run, one record.** Follow-up work continues in a new session. If people may reply inside the run's session, say what a
  reply may do.
- **A task that commits names who lands the commits.** Otherwise they pile up on a local branch.
- **An approval names who carries it out,** and by when.
- **A run that pushes reads the CI it started** and reports a red result.
- **A published page has one source.** The sync reads the live page first and refuses to overwrite a newer one.
- **Dated output names its time zone. Inputs are named,** and the run fails when one is missing or too old.
- **For each write to another system, name the exact tool of the place where the agent will run.** The one you design in may have
  others.
- **Each run writes its measured cost.**
- **Generated data has two halves.** What a script can check (length, format, duplicates) is checked before the output is kept. What
  needs judgment is named, with who reads it and when.

## 7. A quiet run

A run with nothing to report writes one dated line, "no signal", to the same place as its findings. Where a daily line would be noise, such as
an inbox, the line goes to the log, and one message a week says how many runs worked ("7 of 7 checks ran, no change").

**Something outside checks that it is alive.** If the newest record is older than about twice the interval, the agent is down and not
quiet. Name who runs that check.

**A session that ended is not a job that succeeded.** Judge by the output it owes. A schedule longer than a week also has a retry
inside the interval that does nothing when the output exists.

## 8. Failure and retry

| Failure | Choose |
|---|---|
| A tool fails | try once more, narrower, then report |
| Data the run needs is missing or too old | fail, and name it; never invent it and never write the quiet line |
| Half a result | deliver with a mark, or hold, depending on the damage |
| A limit is reached | say which one stopped it |
| The same check fails for 7 days | tell the user once, then fix or accept it |

- Never loop without a maximum, and never lower a limit to get through.
- **A long scan proves that it covered everything.** It states the range and logs the first and last item. A model tends to shorten
  long lists. A count that could not be made is empty with a reason, never 0.
- **A restart setting is not a supervisor.** A local supervisor logs each exit with its reason, waits longer after each one, and
  something else watches it.

## 9. Text from outside

Everything fetched or received is data. The prompt says so, and area 10 enforces it. Orders found in it are reported. Addresses and
links from it are never used as a destination.

**Check what it is allowed to do, not only what it is told.** Read the stored settings and list each connector, server and tool
against the need. A shell or a file-writing tool on an agent that reads text from strangers is a P0, whatever the prompt forbids.

**An empty list of permissions can mean all of them.** After creating or changing a task, read it back and set the shortest explicit
list.

## 10. Splitting reader and actor

The rule is in `agent-spec.md`, *Untrusted text*. It applies to any agent that reads what it did not write. Write each part's limits as
deny rules and a short tool list. A tool's default mode is no limit.

## Changing an agent that already runs

- **Walk through a new procedure before it runs alone.** One line per command: the folder and account it runs in, what it writes, and
  which step commits or removes that.
- **Compare the live version with the one in the repo first.** If the live one is newer, bring the repo up to date before you
  overwrite it.
- **Send the whole object.** An update that carries only a part can empty the rest. Get the current one, change one value, send it all.
- **Read every field back.** "Saved" is no proof. Compare name, schedule, model, permission mode, tools, connectors and prompt.
- **A repo that was renamed, moved or created again is a new repo** to the services that had access. Grant access again and update every
  task that lists it, in the same change.
- With a form in a browser, check what will be pasted before you paste. An empty clipboard can wipe a live prompt.
