# Turbo — the full rules

Read only when turbo is on or asked for (SKILL.md — Load budget). The shared base, precedence and
the other modes are in `modes.md`.

**On only on the user's word**, for a stated period inside one waking work block. A plan, a ledger
line or a routine never turns it on, and it never runs into Overnight (the budget file cannot
expire past the next 22:00 user-local), unless the user explicitly orders turbo for the night
(`modes.md`, Overnight).

**What turbo lifts: the spend throttle, nothing physical** (owner ruling 2026-10-20, observation
0470; it reverses the 2026-10-16 "no cap" ruling). The gap table (SKILL.md §3) is off and the
week's allowance may run to the stop bands. Turbo does not lift the base cap of 6 writer units,
and it never lifts a machine limit. What bounds turbo is the rig, the check queue and the land,
read fresh before every launch. A second breach of the same machine limit (0446, then 2026-10-19)
made this a gate in code, not a sentence.

**Entry, one question once:** "Rig-aware turbo (pick), or a lower number?" The answer goes into the
budget file through the writer: `--mode turbo --ttl 2h` (rig-aware; entering turbo this way drops
a number kept from an earlier file) or `--parallel <n>` with n <= 6, which the ledger guard then
holds as written. There is no "no cap" answer: the writer refuses `--parallel none` and a turbo
number above 6. An unattended start takes the
pick. A later answer from the user replaces it; it is not asked again at each check.
The entry call carries no `--parallel` unless the user named a lower number: a number copied from
a normal-mode call shape becomes the "lower number", and every renewal keeps it, because a renewal
without `--parallel` keeps the file's number (observation 0626). The writer prints `carried
parallel_ceiling N` on such a renewal; to return the file to rig-aware, renew with `--parallel rig`.

**Every launch passes four launch gates:**
1. **Real work only**: a planned row on the path to a landed row — builds of designed rows first,
   then their checks, then designs under the lead cap (`modes.md`, base rule 8; spend pressure never creates
   a row).
2. Its file set does not overlap a running writer's (one writer per repo or worktree).
3. It can land in this session, measured: unlanded WIP under its limit (the rig gate, below).
4. Its tier comes from the shared table.

**The rig gate.** Every heavy launch in turbo passes `rig_gate` (dispatchwright
`scripts/rig_gate.py`, called by the ledger guard inside a 6-second budget; register the guard with
a hook timeout of 10 s or more, since a killed hook does not block). It reads, in one call: the
slot registry, every headless engine and suite process on the machine, the check queue, the land
flag and land verdict, the base's status and the run's verified unlanded branches. A run-tool
signal it cannot read is reported "not measured", never a crash. A process listing that fails,
exits non-zero, times out or comes back empty is "not measured" too, never a measured 0, and a
heavy launch with neither the listing nor the CPU sample measured is refused. **Without
dispatchwright's rig gate or its ledger guard** (pacewright alone), apply the bounds table below by
hand before each heavy launch and state "rig gate: by hand" in the check line. It refuses a launch,
naming the bound, when any of these fails:

| bound | value (default; key in `~/.dispatch/rig-gate.json`) | counts |
|---|---|---|
| writer units | <= 6 open writer rows (base cap; in the ledger guard, every mode) | a row is open until its check verdict exists (`checking` counts) |
| all units | <= 12, writers included (the ledger guard, in a turbo file the writer stamped) | read-only design, briefs, docs, research, reviews that run no local suite |
| busy engines | busy <= B - 2 for a heavy launch, B = the rig budget (`rig_budget`, default physical cores + 2: 10 on 8 cores / 16 threads) | every headless engine or suite process on the machine, counted as the process that is the engine (a slot waiter, a shell or a `timeout` wrapper is none; a waiting slot never counts; the slot registry's running count is a floor), leaf engines only: an engine with an engine below it (ci_local over its Godot shards) counts none itself, the engines under it one each, and a headless Godot always counts, so a 6-shard walk is 6, + 2 while the self-hosted runner has a job, + the container shards no host process shows (`extra_busy_file`) |
| CPU | under 85% for a heavy launch (`cpu_max_pct`), over a 3-second sample | machine-wide |
| check-queue wait | expected queue wait <= H = 45 min (`queue_horizon_min`) for a writer whose work ends in a check | (expected seconds of queued checks + half of each running one, a running check counted once) / check lanes |
| land state | no writer launch while a land walk runs, or while the land, a branch CI run or main is red | the land flag, the land verdict, the nightly status file; a row noting `fixer-of: <land>` is that red's fixer and passes the red bound (a land walk still holds it) |
| unlanded WIP | < 6 verified branches not on origin/main (`wip_limit`) for a build | verified = the branch tip carries a GREEN, current queue verdict, or the branch is named in `wip.verified_file`; any branch name; a running unit's branch, an abandoned or a red one is not counted. At the limit the next launch is a join or a land (a row noting `kind: join` or `kind: land`), never a build |
| top tier | closed unless the stamped file says `top_tier_open: true` with the user's quoted word and the row's notes say `owner-called` | `fable-*` agent types, in every mode |

A heavy launch is a unit that will run a local suite, build, render, measure or engine run (a
ledger `lane` cell says `heavy` or `light`; without it a writer row is heavy). A light launch passes
only the writer, all-units and top-tier bounds. An escalation is a launch and passes the gate. A
unit stalled behind a closed gate is not a failure: it frees its slot and requeues; only a
verifiable failed check escalates (dispatchwright §7). A check that timed out on a loaded rig is
`TIMEOUT`: it requeues and never counts toward the escalation rule. In turbo every ledger row
carries a numeric token estimate, so the 2x-estimate stop has a number to compare.

**The older machine limits still hold; the stricter wins.** The derived heavy-lane cap — floor(logical
threads ÷ threads per heavy lane), at least 1, threads per heavy lane from one measured heavy run
(overlay key `turbo.heavy_lane_threads`, `accounting.md`; until measured, one heavy lane per 5
logical threads: 3 on 16 threads) — and the machine-wide suite ceiling: a suite starts below 2
running, or under the cap (default 4, `~/.dispatch/suite-cap.json`) while the CPU is under its
target (default 75%). A wrapper and the suite it starts share one slot; separate suites each
count. Every background suite starts at below-normal priority with no window, through
dispatchwright's `scripts/suite_slot.py` where installed, and logs to `~/.dispatch/suite-perf.jsonl`.

**Stop launching** (light lanes may continue unless the line says otherwise) when any of these holds:
busy engines over B - 2; queue wait over H; a land walk running; a land, branch CI or main red (only its
fixer and light lanes); WIP at the limit; the 5-hour window at 85% or more, or any stop band (the
slow and stop bands default to 80% and 95%, both windows, and the 95% weekly stop: all launches);
the clock past the file's expiry or inside Overnight without the user's night order (all
launches); an owner stop (all launches). Never message running units with a new cap or flag. The
slot runner and the queue own the CPU; read them first (observation 0462).

**Checks** every 2 hours and at every land, one log line: rows landed since the last check, busy
engines / B, queue wait / H, WIP, land state, the 5-hour and weekly readings, and with a spend
target the needed rate and its lane count (`modes.md`, The spend target). **Renewal is a check**: the
writer renews turbo only with `--landed <n>` and a reading under 15 minutes old, at a TTL of 2 h at
most. Count `<n>` from the record at each renewal (ledger rows that turned done, or main's merges,
since the file's `written_at`); never reuse a renewal line from earlier in the session, whose
copied `--landed 0` drops a landing run to normal (observation 0518). **Drops to normal** after two checks in a row with 0 rows landed (the writer does it), with
queue wait over 2 x H, or below the baseline rate (rows landed per meter point; the first measured
figure was 0.21, from one turbo day — a local overlay replaces it with the environment's own).
**Ends** at PACE + 15, at the end of the stated period, at the Overnight start (unless the user
ordered a turbo night), or on the user's word.

**Lands go first and in batches.** The land walk takes the reserved long slot, ahead of any row's
suite, and is never queued behind row suites. Finished, reviewed rows wait and merge in batches,
so one land run (and one CI run) covers several rows; lands stay serial. While a branch CI run is
in flight on the rig's own runner, check lanes drop to 4 and no writer whose check would join the
queue launches.
