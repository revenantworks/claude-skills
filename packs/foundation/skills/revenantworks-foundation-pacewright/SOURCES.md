# Sources — revenantworks-foundation-pacewright

Last verified: 2026-12-24 (the parity register below; upkeep reads this stamp, 90-day cadence).

## Parity register (read 2026-12-24; 90-day cadence)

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

## Internal sources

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
by `pacewright refresh`.
