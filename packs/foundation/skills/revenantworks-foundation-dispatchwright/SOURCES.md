# Sources — revenantworks-foundation-dispatchwright

Last verified: 2026-12-23 (the parity register below; upkeep reads this stamp, 90-day cadence).

## Contents

- Parity register — the incumbents, the parity rows, the margin, what is owed
- Prior-art read — orchestrate-skill and deliver, ideas only
- Surface sources — the degradation table in README.md
- Lineup source — the tier table's model row
- Internal sources
- Unsourced by design
- Unit review and decision map — idea credits (2026-10-08)

## Parity register (dated 2026-12-23; 90-day cadence)

The incumbents that do part of this skill's job. Every page was fetched again on 2026-12-23.
Re-check them before claiming a capability no incumbent has.

| Key | Incumbent | Checked | Licence / state | What it does |
|---|---|---|---|---|
| **O** | [Casey-Stewart/orchestrate-skill](https://github.com/Casey-Stewart/orchestrate-skill) | 2026-12-23 | Gone: the page answers 404. MIT when last read, 2026-10-01 | A committed file ledger with git as the truth; a per-batch scope fence checked by `git diff --name-status`; a fresh read-only reviewer that maps every diff hunk to a batch item; file-disjoint batches in worktrees; a metrics token per row; resume by reconciling against git; a fail-first check on fix batches; since 2026-09-27 a compaction window, reviewer at effort max and a four-line implementer reply (BL-064). Green means the local integration tip, not remote CI; no non-git reversal field. |
| **S** | [obra/superpowers — subagent-driven-development](https://github.com/obra/superpowers/blob/main/skills/subagent-driven-development/SKILL.md) | 2026-12-23 (repo page) | MIT | A fresh subagent per task with a review after each (spec compliance and code quality); read on 2026-09-26 and not again: a progress ledger as the recovery map, role-based model choice, a tier-up after repeated fix rounds; never runs implementers in parallel |
| **T** | [Claude Code agent teams](https://code.claude.com/docs/en/agent-teams) | 2026-12-23 | First-party, experimental | A shared task list with dependencies and locked claiming, task hooks, a model per teammate; a teammate on the lead's model inherits the lead's effort; no resume of in-process teammates, no nested teams |
| **B** | [pmcbride/claude-cost-control](https://github.com/pmcbride/claude-cost-control) | 2026-12-23 | Public repo, no licence shown | A budget adjunct: hooks on agent launch escalate across the 5-hour window and block new spawns at 80%; a gate on the Workflow tool denies every workflow launch at 80% and, from 70%, a script with an agent stage that names no model. Pacing is now pacewright's; B stays here only for the window rows |
| **W** | [Claude Code dynamic workflows](https://code.claude.com/docs/en/workflows) | 2026-12-23 | First-party | The strongest rival: a script runs up to 16 agents at once (a setting raises it) and 1,000 a run, with a model per stage; finished agents keep their results on a same-session resume, and a run can wait out a usage limit. No plan table with a stop, ledger, `files_allowed` fence or check against origin |
| **P** | [Claude Code Projects](https://code.claude.com/docs/en/claude-projects) | 2026-12-23 | First-party, public beta | A coordinator conversation splits work into parallel cloud threads, each on its own branch and pull request, with an overview of what waits on you. No ledger or tier table on the page |
| — | [deliver (josteinhanssen/skills)](https://github.com/josteinhanssen/skills) | 2026-12-23 | MIT | A ticket-batch delivery skill: a carry list, a token target per ticket, explicit tools per agent, report word caps, one strong review per batch, risk tags answered in the commit |
| — | [shanehaynes/apex-training PR 319](https://github.com/shanehaynes/apex-training/pull/319) | 2026-12-23 | Public PR, merged | Supporting evidence: shared resources classed as partition, serialize or orchestrator-owned; a lane-declaration hook; a lessons ledger |
| — | [Agent Skills best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices) | 2026-12-23 | First-party docs | The authoring bar: a short body, references one level deep, a contents list on long references, no time-sensitive text, at least three evaluations |

**Parity rows** (the 2026-09-26 audit's table; the dispatchwright column re-read from this
package's files at 1.4.0, not re-audited):

| # | Core-job capability | Audit 2026-09-26 | At 1.4.0 |
|---|---|---|---|
| 1 | Shape check — is this a fan-out at all | beaten | beaten |
| 2 | Decompose — boundaries, stop conditions, sizing | beaten | beaten |
| 3 | Per-unit model tiering | met | met |
| 4 | Effort binds to the executor | missing | met — through an agent definition or the call's `effort` parameter (tier-routing.md) |
| 5 | Committed ledger, git as truth | met | met |
| 6 | Resume from real state | met | met — row repair to `unverified` stated |
| 7 | Scope fence by `git diff --name-status` | missing | met — `files_allowed` per row |
| 8 | Independent per-unit review | missing | met — fresh context, every hunk mapped |
| 9 | Parallel writers in one repo on disjoint files | missing | met — disjoint `files_allowed` and worktrees |
| 10 | Per-row actuals in fixed form | missing | met — `actual` and `rework` |
| 11 | Test ratchet | met | met — fail-first stated |
| 12 | Plan-time fit to the usage windows | beaten | `window-fit.md`; §6 keeps a fallback |
| 13 | Live usage throttle | missing | met — §6 live gate, the budget file |
| 14 | Reconcile against origin and CI | beaten | beaten |
| 15 | Escalation ladder | beaten | beaten |
| 16 | Durability — commit per piece, identity check, smallest return | beaten | beaten |
| 17 | Inter-agent messaging, self-claiming tasks | out of scope | out of scope — hub and spoke, because reconcile needs one controller |
| 18 | Waiting on long jobs without polling | missing | met — unit-brief-template.md |

**Margin held on 2026-12-23** (no page read that day claims one of these). Margin 1, the plan-time
window fit, moved to pacewright with the split. The rest stay here:

2. Reconcile credits a row only on green remote CI, re-derives gate figures from raw counts, and
   checks the test total against a baseline expectation.
3. An identity check covers the push and every later API step, and the row records the controller
   split.
4. A `reversal` field is required for every landed non-git change.
5. Shared content is enumerated before a document set is split across parallel writers.
6. The skill degrades cleanly on a surface with no tools (README.md — Surface support).

**Owed:** the margin cases (evals/test-cases.md, Cases 18–22) have one simulated run each; see
evals/RESULTS.md for what that run can and cannot prove. A live run is still owed.

Injection check, 2026-12-23: the Claude Code docs pages open with a note that points agents to a
search endpoint; it was not followed, and no other page addressed an agent reader. No incumbent's
text is copied here; practices are restated in this skill's own words.

## Prior-art read — ideas only

Both repos were read on 2026-09-28 for ideas only; no text was copied (the pack's policy for
MIT prior art is the same as for unlicensed prior art: restate, never paste).

- **orchestrate-skill (MIT).** Already matched here: the ledger, the scope fence, fail-first,
  worktrees, resume by git. Taken as ideas: the hunk-to-item reviewer (now §7 and tier-routing.md).
  Candidates, not applied: a merge-tree dry run plus a suite re-run on the integration branch when
  several writers stack on one branch; fence-bounce and round counts in the `actual` cell.
- **deliver (MIT).** Already matched: a state file (the ledger), explicit tools per unit (the
  brief's tools field), short returns (the brief's return shape). Candidates, not applied: a carry
  list for open items between waves; a token target per unit checked against `actual`; risk tags
  that the unit answers in its commit; a Decisions section in the commit body; a confirm pass only
  after a blocking finding. A two-reviewer check is worth its cost only on high-risk units.

## Surface sources

The surface table in README.md is sourced from these pages, fetched 2026-09-28 as raw Markdown
where the host serves it:

- https://code.claude.com/docs/en/skills
- https://code.claude.com/docs/en/sub-agents
- https://code.claude.com/docs/en/hooks
- https://code.claude.com/docs/en/statusline
- https://code.claude.com/docs/en/agent-sdk/overview
- https://code.claude.com/docs/en/agent-sdk/subagents
- https://code.claude.com/docs/en/agent-sdk/skills
- https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview
- https://support.claude.com/en/articles/12512180-use-skills-in-claude

## Lineup source

| Source | Checked | Used for |
|---|---|---|
| [Models overview](https://platform.claude.com/docs/en/models/overview) (raw `.md`) | 2026-12-23 | `references/tier-routing.md` — the model-name row and Fable 5.2's API default effort |
| [Model configuration](https://code.claude.com/docs/en/model-config) and [Subagents](https://code.claude.com/docs/en/sub-agents) | 2026-12-23 | `references/tier-routing.md` — the Claude Code default efforts, what the aliases resolve to, the order in which effort binds |
| GitHub REST [billing usage](https://docs.github.com/en/rest/billing/usage) and [rate limit](https://docs.github.com/en/rest/rate-limit/rate-limit) | 2026-12-23 | `references/meters.md` — the endpoint paths |

## Internal sources

| Source | Applies to | Key guidance |
|---|---|---|
| The user's lessons page from one large multi-agent rebuild (`handbook/lessons-2026-08-17-rebuild.md`, a private repo) | §5 Durability contract, §6 Wave execution, §7 Escalation, §9 Anti-patterns; `references/anti-patterns.md` | Each lesson names a concrete failure from a real run: one tier for all work, a commit lost at the end, two writers on one repo, a read-only pass that wrote, a result that overflowed context, self-reports that did not match reality. This skill is the enforcement for the fan-out lessons. |
| `revenantworks-foundation-promptwright` — `references/model-snapshot.md` | §4 Tier; `references/tier-routing.md` | The four tiers, the effort-before-tier ladder and the living-table rule. **A one-time copy made 2026-09-14; independent since.** `dispatchwright refresh` re-verifies this skill's copy against the provider's models page, never against promptwright. |
| `revenantworks-foundation-rigwright` — the layer-placement stack | §1 Scope and seams | Which layer (CLAUDE.md, a hook, a permission rule) makes the trigger fire is rigwright's call, quoted rather than re-argued. |
| `revenantworks-foundation-agentwright` and the pack router file — the attended-vs-unattended line | §1 Scope and seams | A same-session fan-out is in scope here; anything unattended is agentwright's, whole. |
| The task-observer log (observation ids cited in the body and references) | Every rule that names an observation | The ids are provenance, not names. The incident behind each rule is in `references/doctrine-cases.md`. |

## Unsourced by design

The numeric caps in §6 (six concurrent units, two nesting levels, a twelve-unit split line) and
the durability mechanics in §5 (a local commit per piece, controller-batched pushes, the ledger
checkpoints) are doctrine authored from the user's runs, not drawn from a published orchestration
standard. They are declared here so the gap is visible rather than implied.

## Unit review and decision map (added 2026-10-08)

Ideas only, written in this skill's own words; no text copied. Not re-fetched for this change.

- The two-stage review, spec conformance before quality — obra/superpowers
  `subagent-driven-development` (incumbent **S** above).
- The worktree per writer and the hunk-mapped fresh reviewer were already here — Casey-Stewart/
  orchestrate-skill (incumbent **O** above).
- The decision map — an owner-approved idea list (2026-10-08); no outside text.

## From pacewright (folded in 2026-12-29)

### Parity register (read 2026-12-24; 90-day cadence)

The incumbents that do part of this skill's job, and where it stands against each. Every
README and docs page below was read on the stamp date; none was installed or run. Re-check them
before claiming a capability no incumbent has.

| Incumbent | Licence / state | Covers | Verdict |
|---|---|---|---|
| **B** [pmcbride/claude-cost-control](https://github.com/pmcbride/claude-cost-control) | Public repo, no licence file; last push 2026-09-17 | PreToolUse hooks on agent and Workflow launches escalate at 70/80/90/94% of the 5-hour window, blocking new spawns and Workflow launches at 80%, with a watchdog for background sessions; reads the native rate-limit fields; fails open on stale state | The live-gate incumbent. Its bands informed the slow and stop bands (§3). It has no plan-time fit, no weekly pacing, no modes and no reconcile of readings against spend |
| [boyand/cc-budget](https://github.com/boyand/cc-budget) | MIT; v1.3.0 | A pacing marker for the 5-hour, 7-day and Fable windows; run-out time, share per day; learns how many dollars move the weekly limit by 1% and prices each prompt with it; warns only | Idea source for the PACE line against the weekly window. It has a calibration of its own, read after the prompt. No fit, no throttle, no leak check |
| [leaflessbranch/cc-pacekeeper](https://github.com/leaflessbranch/cc-pacekeeper) | MIT; v0.11.1 | Live meters handed to Claude by hooks; a budget contract per subagent; a dispatch advisory; checkpoint plus wake cron at 85% of the block; cross-session awareness; weekly model-family nudge | The nearest rival (found 2026-10-01). No plan-time fit, no modes, no reconcile of readings against spend, no model admission |
| [Gui-Gou/claude-statusline-burnrate](https://github.com/Gui-Gou/claude-statusline-burnrate) | MIT; v2.0.0 | Statusline weekly-limit math that counts waking hours | A display; idea source for a burn-rate line |
| [Claude Code agent teams](https://code.claude.com/docs/en/agent-teams) | First-party, experimental | Per-teammate model; teammates inherit the lead's effort | Context only: a runtime with no usage pacing of its own. A fan-out on it still reads the budget decision file |
| [`session-report`](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/session-report), official plugin | First-party | A script over the local transcripts: tokens by project, skill and subagent type, cache breaks, the costliest prompts, as an HTML report | `spend` uses it when installed (accounting.md). It has no tie to a ledger and no pacing |
| [`receipts`](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/receipts), official plugin | First-party | A personal impact report for a manager or a self-review | Not a rival: it reports what the usage achieved, not where it went |
| [`/usage`](https://code.claude.com/docs/en/costs.md) | First-party docs | Plan bars, recommendations, and the share per skill, subagent, plugin and MCP server over 24 hours or 7 days, from local history | `spend` reads it first. Percentages only, one machine, no per-prompt list |
| [The wait at a usage limit](https://code.claude.com/docs/en/interactive-mode.md) | First-party docs; v2.1.234 or later | An open session continues by itself after the reset; on by default, not for a reset over 24 hours away, stops after three in a row | The live gate (§3) sets no second wake and reads the meter first. The wait itself reads no weekly pace |
| [Claude Code statusline](https://code.claude.com/docs/en/statusline.md) | First-party docs | The statusline command receives the 5-hour and weekly windows. The docs name no per-model window; cc-budget's README reports one for Fable, missing when Claude Code answers from cached usage | The only source of the meter file (`~/.claude/usage-windows.json`); where it is installed is rigwright's placement |

**Margin held on 2026-12-24** (against the pages above): a plan-time fit of planned units into the
5-hour and weekly windows before anything launches (a learned rate alone is not ours); spend modes
that share one base and differ only in their throttle; a reconcile of each meter reading against
known spend, with a brake on unexplained points; model admission by a measured baseline; and
every plan number held as data in one profile.

**Owed:** none of these margins has a passing run yet (evals/RESULTS.md). A margin claim becomes
evidence only when its case is run.

Injection check, 2026-12-24: the Claude Code docs open with a note that points agents to their
search API; it was not followed, and no other page addressed an agent. No text is copied here; practices are restated in this skill's own words.

### Internal sources

The doctrine comes from the task-observer log of one owner's long multi-agent runs. The
observation ids are provenance, not names.

| Observations | Applies to |
|---|---|
| #0156 | §3 live gate |
| #0171, #0175, #0176, #0180 | §3 and `references/modes.md` — the shared base, pace, turbo, overnight, reset-eve |
| #0184 | `references/accounting.md` — model baselines |
| #0185 | `references/accounting.md` — CI minutes |
| #0186 | §4 and `references/accounting.md` — the UBA |
| #0187 | §6 and `references/accounting.md` — the overlay, first-run calibration, the dashboard |
| #0188 | `references/accounting.md` — portfolio shares |
| #0189 | §1 and §5 — the split and the data-file seam |

`references/window-fit.md` was first written inside dispatchwright at 1.3.0 (2026-09-17) and moved
here at 1.0.0; its history is in dispatchwright's CHANGELOG.

**Unsourced by design.** The mode thresholds (PACE + 3, + 10, + 15), the 0.8 unit-fit factor,
the 15-minute freshness line and the UBA trigger levels are policy authored from those runs, not
drawn from a published standard. The plan-profile figures are the provider's and are re-verified
by `dispatchwright refresh`.
