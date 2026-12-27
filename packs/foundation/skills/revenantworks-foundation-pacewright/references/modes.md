# Modes — one shared base, one throttle per mode

Loaded when a mode other than normal is on or about to start (SKILL.md — Load budget). SKILL.md
§3 carries PACE, the normal throttle, the unit-fit rule and the live gate; this file carries the
rest of each mode, and the CI-minutes modes. Every figure here is a percentage or a ratio. A
figure in tokens, units or CI minutes comes from `plan-profiles.md`, never from this file.

## Contents

- The shared base
- Precedence
- Auto-mode switches
- The spend target (any mode)
- Pace
- Turbo (full rules: `turbo.md`)
- Overnight
- Work day
- Owner-away
- Reset-eve
- CI minutes
- Switches (reset-eve and turbo)
- Modes not yet defined
- Testing a mode

---

## The shared base

Every mode keeps all of these. A mode differs only in its throttle, so no mode loses a rule that
saves the meter (observation 0180):

1. **One tier table** — the fan-out's own (dispatchwright's `tier-routing.md`). A mode never
   carries its own tier choices. Without dispatchwright, the mode names no tier: pick each unit's
   tier with promptwright `model`, or by hand (the lowest tier that passes, effort raised before
   the tier).
2. **No rework.** A branch lands in the session that built it. Units write progress to disk. The
   controller stays idle while units run, so a human message never lands mid-turn and kills them.
3. **A small controller.** Read ledgers in slices; do lands and CI reads inline, not as extra
   units. **Auto-compact replaces the controller handover** (owner 2026-09-28, observation
   0210): no manual new session at a context line. Keep the ledger, the handover block and the
   pace log current at every event. After a compaction, re-read the handover block and the
   ledger before acting, and never re-launch a unit that is still running: background units
   and session crons survive a compaction. A new session is only for a crash, a restart or an
   owner request, and it starts with `dispatchwright resume` (without dispatchwright: the run's own
   resume file, after `git stash list` and `git reflog`).
   **Compact on purpose at a quiet point; auto-compact is the backstop** (owner 2026-10-01).
   Every controller turn re-reads the whole context, so a large context costs usage on every
   turn, not only at the limit. When no unit is running and a wave has just landed, write the
   ledger checkpoint and the open owner questions to disk, then run `/compact` (or ask the user
   to). Do not wait for auto-compact on a large window: it fires late, and can land in the
   middle of a land step. Never compact while a land or integrate is half done. A fresh session
   (with a handoffwright handoff) is for the end of a work block or a switch of repo or
   project, not for a context line.
4. **A design lead cap.** No new design while more than about one wave of designed builds waits.
5. **Skip the re-check round** when a review's findings are minor-only.
6. **Small briefs and short returns.**
7. **Measure on the harness count.** Rows landed per meter point, with a rework column. A unit's
   own token report is not evidence: one reported 145k where the harness counted 205k.
8. **Real work only** (owner rule 2026-10-06, observation 0347). In every fill or catch-up mode an
   eligible lane is a planned row whose blockers are clear. Spend pressure never creates a row:
   no extra review of code a later planned pass covers, no brief written early only because a
   lane is idle. When nothing real is unblocked, the check says "the gap stands until <row>
   lands" and launches nothing. Filler spends the allowance and still reports a success.
9. **A pace check says where the points went, not only how many** (observation 0488): spend by
   class (review, tools, fix, build, join) from the ledger's actual cells. Review workflows once
   took 72% of a build day while game builds took 4%, and nobody saw it until the owner asked.
10. **The controller's own checks are priced in** (observation 0500). Re-reading the procedure
    before a push, land or CI dispatch, and reading the outcome back, costs less than one lost CI
    run. No mode skips them to save the meter.
11. **One morning file per run** (observation 0473). The run names its morning (or check-in) file
    once, and every mode appends to it. On a case-insensitive drive, a new name in another case is
    the same file: writing `MORNING-QUESTIONS.md` replaced the tracked `morning-questions.md`.

The costs that turbo showed were not parallelism (observation 0176): they were relaunches,
rebases, controller context and design built far ahead of the builds that need it. The base rules
above are the fix; a throttle alone does not remove them.

## Precedence

Hard stops (95% weekly, the stop band, identity and green-gate rules) > overnight, work-day and
owner-away conduct rules > reset-eve > pace > turbo > normal. A higher line always wins; a mode never lifts a
hard stop, with the one exception, on the user's word, named under reset-eve's final 3 hours.

## Auto-mode switches

Three modes can start by themselves: **pace** (by the gap), **overnight** (by the clock) and
**reset-eve** (by the projected close). Each can be switched off (owner, 2026-10-23) in
`~/.dispatch/spend-modes.json`:

```json
{"schema": 1, "written_at": "2026-10-23T05:00:00Z", "auto": {"pace": true, "overnight": false, "reset-eve": true}}
```

- **The user is the one writer**: by hand, or through vigil's spend-mode switch (`/rw-vigil spend
  auto <mode> on|off`, or the button on its Spend mode tile). pacewright reads it at every check
  and never writes it.
- **A mode switched off is entered only on the user's word**, the way turbo is. The check that
  would have entered it says so in one line ("overnight is switched off; staying in normal") and
  runs the next mode down the precedence line.
- **A missing file, an unreadable file or a mode the file leaves out means on**: the shipped
  behaviour. The switch never lifts a hard stop or a conduct rule the user asked for by word.
- A mode already running when it is switched off ends at the next check.

## The spend target (any mode)

With `target_pct` by `target_at` in the budget file (the user's goal, observation 0350), every
2-hour check in every mode prints two figures: the **needed rate** = (target - reading) / hours
left to `target_at`, and the **lane count that meets it** = the needed rate / the mix's measured
points per lane-hour (`accounting.md`, Lane rates). Under the line, add lanes in reset-eve's
order — verifiable units first, then reviews, then briefs for queued rows — within the rig gate
(`turbo.md`). **The rig gate always wins over the target**: a closed gate holds the lane, and the
check says which bound held it. **Never padding work** (base rule 8, the pace-lanes rule): when
no real row is unblocked, the check prints "the gap stands until <row> lands" and adds nothing.
A lane with no measured rate is named, not guessed.

## Pace

**On** when the gap is above PACE + 3, or on the user's word. **Off** when the gap is back within
3 of PACE for two checks in a row.

- **Burn budget:** %/h = 0.565 − gap ÷ hours to the weekly reset. (0.565 %/h is 95% spread over a
  168-hour week.) A negative result means no new spend until the next check.
- **Running budget, not stop-start.** Launch when the harness tokens spent since the last owner
  reading are under budget %/h × hours since that reading. A rule of "launch only if the gap shrank
  since the last check" fails every check while a unit runs, because a running unit grows the gap,
  and leaves budget unused.
- **One builder**, plus an optional small read-only unit.
- **A log line per check:** time, reading, PACE, gap, budget, spent since, launched or held, why.
- **Halt a launch** when the gap did not shrink by at least half of what the plan said since the
  last check, read across checks, not one.

## Turbo

**On only on the user's word**, for a stated period. It lifts the spend throttle, never a machine
limit: at most 6 writers and 12 units, and each heavy launch passes the rig gate. Read `turbo.md`
before turbo starts and at each of its checks.

## Overnight

**On by clock**, 22:00–09:00 in the user's time zone. An owner message at night is answered and
does not end the mode.

**Entry is a gate, not a label** (observation 0340). An unattended mode is only as good as its
least-allowed command. Before the user leaves:

- Every command form the queued units will run is on the allow list. The briefs carry fixed
  command strings, and the controller lists them for the user to check. A command form held by
  an `ask` rule stops the whole session on a prompt nobody answers.
- Liveness is watched from something that prompt cannot block: a scheduled cloud check, or a
  monitor on each unit's journal or worktree modification time that reports a unit silent for one
  interval. A session cron does not count: it needs an idle prompt.
- Setup steps count as command forms (observation 0803): a dependency install or a toolchain step
  that the permission layer refuses is the user's step, done before they leave. Each brief says no
  prompt will be answered: a refusal is final, so the unit keeps its work, goes on with the rest and
  reports the exact text.
- A "waiting for permission" note from a unit while nobody is there means that unit is dead. Stop
  it and dispatch it again at once, not at the next tick.

- The throttle is picked from the gap, **never turbo** — unless the user explicitly orders turbo
  for the night (the writer records their words: `--night-order "<quote>"`). Turbo then runs
  under the rig gate and its 2-hour checks, the renewals are the controller's, and Overnight's
  conduct holds: no questions, defaults taken, a morning file, a morning report.
- **Write paths are checked, not only commands** (observation 0477). List every path the queued
  units will write and check it against the platform's protected paths as well as the ask rules:
  edits inside a `.claude/` folder (settings, hooks, agents, skills) ask for approval whatever the
  allow list says. A unit whose files sit there runs while the user is present, or its brief stages
  the edits outside `.claude/` and a later attended step copies them in. A "nothing will prompt
  tonight" claim names what was checked: the command forms and the write paths.
- **No questions, and never a blocking question tool** (observation 0348). Launch every
  launchable row first; each question then goes to a morning file with a recommended answer, and
  only the rows that depend on it wait. A reversible fork takes the default; an irreversible one
  parks that row. One interactive question asked at night stalled a whole chain about 5 hours.
  "Ask interactively when the user has time" applies only while the user is present.
- The controller acts only on events, in the fewest calls. Auto-compact carries it through the
  night (base rule 3); no new session until morning.
- **Morning report:** rows landed, spend, gap, the questions and their recommended answers.

## Work day

The user is around but busy. Between check-ins the run behaves as Overnight; at set times the
controller checks in with the user. **On** at the user's word ("work day", "check in with me at
lunch and 5"), never by clock alone.

- **Between check-ins, Overnight's conduct holds.** The same entry gate (every queued command form
  on the allow list; liveness watched from outside the session), because the gaps between
  check-ins are hours long. **No blocking question tool** (observation 0348): launch every
  launchable row first; each question goes to the day's **check-in file** with a recommended
  answer, stamped from the clock in the writing command (observation 0343), and only the rows that
  depend on it wait. A reversible fork takes the recommended default and records it there; an
  irreversible one parks that row until the next check-in. Work never pauses for a question.
- **The throttle** comes from the gap. Turbo only on the user's word, as in every mode.
- **Check-ins** at the user's local times, default **12:00 and 17:00**. Launch every launchable
  row first, then present, in order:
  1. The queued questions, one at a time with the question tool, the recommended answer first.
  2. Owner tasks: steps only the user can do, one runnable command each.
  3. Status in three lines: landed, running, spend against PACE.

  Running units keep running through the check-in; nothing pauses for it. An unanswered question
  rolls to the next check-in; after the day's last check-in it rolls to the morning file.
- **Waking at a check-in:** a session cron at each check-in time, the controller's first event
  after that time, whichever comes first, and a push notification where the surface has one.
  **Its limit:** a session cron fires only at an idle prompt (observation 0340), so a check-in can
  arrive late; the next event then runs it.
- **A user message mid-day** is answered and does not end the mode. "Ask me now" runs a check-in
  at once.
- **Ends** on the user's word, at the optional end time, or by handing over to Overnight at its
  start; open questions then move to the morning file.

**Config** lives in the local overlay, `.dispatch/local.yaml` (`accounting.md`), as owner keys.
The default needs no entry; to change it, edit the values:

```yaml
entries:
  - key: workday.checkins
    value: ["12:00", "17:00"]   # user-local HH:MM; the default
    source: owner
  - key: workday.end            # optional; absent = until Overnight starts
    value: "18:00"
    source: owner
```

Times said in the session ("check in at 11:30 and 16:00") are an owner ruling for that day and
beat the overlay. A value not in `HH:MM` is ignored and reported, and the default stands.

## Owner-away

Overnight for several days. **On** only at the user's word ("away until X"). After 12 waking hours
with no message the check suggests it in the morning file and stays in the mode it has.

- A **daily digest** in place of the morning report.
- **No design rounds.** No top-tier unit except an escalation.
- Maintenance only when no decision-free row is left.
- **Its limit:** it lasts only as long as the controller session. A true multi-day controller is
  fresh scheduled sessions that read the ledger, act and exit — agentwright's wrapper.

## Reset-eve

Spend the allowance that a weekly reset would otherwise throw away, on high-value queued work.
**A spend target is a rate problem, not a deadline problem** (observation 0345). Reset-eve is on
from the first reading where the **projected close** misses the target: weekly % + measured burn
per hour × hours to the reset < target. It is not defined by hours to the reset. Without a measured
burn, it is on from 36 hours before the reset when all-models is under 85%.

- **Target** 93% by default, or the user's `target_pct` by `target_at` in the budget file
  (observation 0350); the need is then (target − reading) ÷ hours to `target_at`, and PACE is not
  the yardstick. Dispatch stops at 95%; **never credits**.
- **Under pace is a deficit, never "fine".** Every reset-eve check prints the needed rate and the
  lane count that meets it (lanes = needed points per hour ÷ the mix's measured rate per lane,
  `accounting.md`, Lane rates). A check that reads "pace is fine" while points under pace is the
  failure this mode exists to catch.
- **The budget file's parallel ceiling defaults to the wave cap on reset eve**, never a
  conservative 3; a lower ceiling names its reason (a writer limit, the 5-hour window binding).
- **Order:** verifiable units first, then reviews, then designs under the lead cap.
- **The top model only in the last 12 hours.** The cheaper tier goes first; the top model gets
  only the room the cheaper lanes cannot spend before the reset (room left − lane capacity × hours
  left). A top-model unit must be expected to finish at least 1 hour before the reset. Fill spare
  allowance with the tier that does the most work per point; the expensive tier takes the leftover
  that would otherwise be lost.
- **The final 3 hours may go past 95% only on the user's word for this reset.** The check asks once,
  before the stage opens. With the word, the aim is 100%, a launch carries the line `owner-override`,
  alone on its line, and the user's quote on another where the ledger guard is installed, and nothing
  launches at 99% or more. Without it
  the stage stops at 95%. The unit-fit factor becomes 1.0. Cheap-to-lose work goes first (verifiers, reviews, research, small builds).
  About 1% is kept back for the controller to reconcile. Anything unlanded lands after the reset.
- **The reset is exact to the minute, and the last check is one minute before it** (owner rule
  2026-10-01, observation 0281; a reading at the reset minute showed every weekly meter at 0%).
  The last usage check and the last launch decision fall at reset − 1 minute, not 20 to 40
  minutes earlier. A cut-tolerant unit that saves as it goes may run to the reset; only a unit
  that must land a commit keeps a finish margin. In the final hour, pace checks run every 10 to
  15 minutes.

**Capacity against room** (observations 0253, 0279). A target the lanes cannot reach is a gap
found too late. At every reset-eve checkpoint — window entry, the top model's window opening,
the final window opening, and every check inside the final window — compute:

- **Room** = target − weekly %, in points, and the hours left to the last launch.
- **Capacity** = the lanes' measured points per hour: writers (one per repo) × each unit's burn
  rate, plus the read-only lanes. Burn rates come from the pace log or the calibration, in
  harness tokens; a lane with no measured rate is named, not guessed.
- **If capacity < room**, say so at that checkpoint, not hours later, and plan the extra lanes
  before the window opens: parallel non-writer work that still advances the end goal (brief and
  design checks for rows ahead, verifiers, research, another project's queue). Never filler.
- **In the final window, size the lane count to the room:** lanes needed = room points ÷ hours
  left ÷ the mix's measured points per lane-hour (`accounting.md`, Lane rates; never one
  constant: an Opus build lane and a Fable lane differ several times over). Launch that many cut-tolerant lanes at
  once, re-compute at each check, and add lanes whenever the projected close is under the aim.
- **A pace-log row whose gap is negative carries the launch count that closes it**, or says why
  it cannot (no unit cut-tolerant, a lane rate unmeasured, the 5-hour window binding).

Facts behind it (observation 0180, from the provider's documentation): nothing rolls over; the
top model's usage counts toward the all-models meter too; at a weekly limit, background and
headless runs stop with no model fallback; credits are opt-in.

## CI minutes

Hosted CI minutes run their own modes, from the CI gap (`accounting.md` — CI minutes), one per
account. **Self-hosted first in every mode**: a CI mode only says whether a **hosted** run may be
used, and only for one of three reasons — the self-hosted runner is busy (a job waited over 20
minutes), it is offline (its heartbeat is over 15 minutes old, or the machine is off), or a check
needs a clean hosted machine. The opposite failure counts too: minutes left unused at the reset
are lost, so a month well under PACE spends them as overflow instead of queueing behind one
machine. A public repo is never counted; a hosted Linux runner is the default hosted choice.

| CI mode | On when | Hosted runs |
|---|---|---|
| **hold** | the read failed; or used % is at the hosted floor (100 − floor) before reset-eve; or 98% is used | none. A run that truly needs hosted goes to the user with repo, minutes and reason |
| **pace** | CI gap above +3 | none for busy or offline: the run waits for the self-hosted runner. A clean-machine need asks the user |
| **normal** | CI gap above −10 and up to +3 | as overflow: runner busy or offline |
| **fill** | CI gap −10 or lower | as overflow, and a run that waited 20 minutes moves to hosted instead of waiting longer |
| **turbo** | only on the user's word, for a stated period | up to CI PACE + 15, for any of the three reasons |
| **reset-eve** | the last 3 days of the billing month | the floor is released: queued work may use hosted up to 98%, since the rest expires at the reset |

- **Precedence:** hold (failed read, 98%) > reset-eve > turbo > hold at the floor > pace > fill >
  normal. Turbo never lifts a hold; reset-eve never runs past 98%.
- **CI turbo is its own word**, kept in `~/.dispatch/ci-turbo.json`
  (`{"until": "<ISO time>", "word": "<the user's words>"}`; no word or a past `until` is off),
  written by the session that heard it. It is separate from the Claude turbo on purpose: a Claude
  turbo never opens hosted CI by itself, and a CI turbo never lifts a Claude throttle.
- **The floor** is a percent of the pool (`plan-profiles.md` — CI plans turns it into minutes):
  kept back for runs only a hosted machine can prove, and as the margin for the report's lag.
- **`hosted_ci_allowed`** in the budget decision file is true only when every account the plan
  pushes to reads a mode that allows hosted for the plan's reason; a failed or stale reading is
  false.
- **A mode never changes a workflow, a variable or a runner by itself.** A repo opts in to a
  hosted path on the user's word; until then its runs stay self-hosted and the mode is advice.

## Switches (reset-eve and turbo)

- `weekly` — spend toward the target.
- `top` — top-model work, one unit at a time; closes at all-models 90%; needs a top-model reading
  under 2 hours old (it comes only from `/usage` or the user — the statusline docs name no
  per-model field), and opens only on the user's quoted word (`--top-open --owner-word "<quote>"`; the
  ledger guard refuses a `fable-*` launch without it and an `owner-called` row).
- `5h` — keep each 5-hour window busy within the unit-fit rule; stop at 90%.

## Modes not yet defined

Named so they are not re-invented ad hoc (observation 0180): **recovery** (a red base or the CI
runner down: one fixer, nothing else lands — a fan-out's rule, applied by dispatchwright),
**playtest** (main frozen, branches only), **deadline sprint** (turbo with a dated target),
**maintenance** (checks only). Each needs a pass line before it is used.

## Testing a mode

Every mode is judged on one scoreboard (`accounting.md`): rows per point, gap against plan,
rework share, first-pass rate, controller calls per event, idle hours. The pass line is fixed
before the test, and a verdict needs three or more meter readings.
