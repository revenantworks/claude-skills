# Sources

Last verified: 2026-12-24 (the OS and RB rows: 2026-12-23)

handoffwright's shape is drawn from two internal records rather than a published standard, so
this file maps content to origin instead of to external documentation. The parity register below
is the one volatile part (declared in `volatile.json`, calendar class, 90-day cadence).

## Parity register

90-day cadence. Public session-handoff skills this member is compared
against; a rescan checks each for a new capability worth a catalog row.

| Id | Skill | Scanned | What it adds that handoffwright weighed |
|---|---|---|---|
| VK | github.com/v-kravchenko/claude-handoff | 2026-12-24 | Gone: the repo answers 404 (archived 2026-10-01). Had a resume staleness report and wait for a go; per-step verify (adopted 1.2.0). Stored handoffs uncommitted. |
| OS | github.com/ostikwhy-blip/claude-code-handoff-skill | 2026-12-23 | Failed-approaches section; a 250–400 line cap (adopted 1.2.0 as tried-and-ruled-out with evidence, and a one-screen-per-repo size note). Resume re-verifies the verified claims against the repo and reports drift. |
| RV | github.com/REMvisual/claude-handoff (v2.1.5, MIT) | 2026-12-24 | What-we-tried and chosen-or-rejected decisions; a phased plan with rollback (adopted 1.2.0 as the brief's per-step undo). Now commits at its close step and shows the hash. |
| AC | github.com/hotalexnet/agent-checkpoint (0.7.0, MIT) | 2026-12-24 | Repo-local checkpoints with expiry, lanes and secret redaction; resume reports a missing base commit. Leaves committing to the user; no stash or reflog check. |
| RB | github.com/rb17080/session-handoff (MIT) | 2026-12-23 | Reads git before writing; keeps what failed. Keeps the file out of git. |
| MP | github.com/mattpocock/skills (`handoff` and `claude-handoff`, MIT) | 2026-12-24 | `handoff` writes a dated document to the system temp folder, warns that its claims may be stale and lists suggested skills; it does not commit. `claude-handoff` hands the work to a fresh background agent at once rather than waiting for a paste. Taken as an idea only, in our own words, as the `now` entry (`references/now.md`); the git-verified, committed state stays the margin. No text copied. |

**Verdict (2026-12-24, re-read live): PARITY + MARGIN.** Parity: VK's staleness report and wait-for-go, OS's
failed-approaches section and RV's per-step undo are all adopted. Margin no register row holds:

- **Every write commits.** RV now commits at its close step, and shows the hash; here the write
  is not done until `git commit` returns, and a gitignored location quotes the ignore rule.
- **State verified against git, never a report.** Every landed sha is read from `git log`; a
  claim git cannot confirm is written as unverified.
- **Resume checks the tree before trusting the file.** `git stash list`, `git reflog` and an
  ancestry test on the handoff sha run first; no register row is known to check for a stash.
- **Two shapes in one skill.** A resume of this session and a forward task brief whose model
  line comes from a tier pick, each ending in a paste-ready starter prompt.
- **No stale handoff reads as current.** Supersede stamps, the named `HANDOFF-<slug>.md` form
  with its Closed line, and a non-git change listed with its reversal.

## Content origins

| Source | Applies to | Key guidance |
|---|---|---|
| A private run's resume files, `RESUME.md` and `HANDOFF-PROMPT.md` (not shipped; read on disk during this member's research pass, never copied verbatim) | `references/handoff-template.md` (the file shape) | The section order (State now / Owner decisions / Next / Questions / Observations logged), the per-repo verified-sha form, and the resume-time `git stash list` / `git reflog` check are drawn from these two files' own shape. Only the shape moved into the template — no repo name, sha, decision, or path from either file is reproduced. |
| task-observer observation #0032, `session-teleport-stashed-the-untracked-run-ledger` (owner-private observation log) | `SKILL.md` — Write step 3 (Commit) | The commit-in-the-same-call rule this whole skill exists to enforce: an untracked run directory was silently `git stash`-ed by a session handover, and a clean `git status` afterward read as "nothing to recover" rather than "something is stashed." |
| This pack's own H1 research pass (a private run, not shipped; candidate survey and spec, cited in full in `CHANGELOG.md`) | `SKILL.md` throughout; the dispatchwright and task-observer boundary paragraphs | The candidate survey (five existing session-handoff skills, none satisfying the commit requirement) and the spec section this member was built against — working name, pack placement, entry points, the commit rule, and the trigger-eval rows to write. |
| `revenantworks-foundation-dispatchwright/SKILL.md` §5 (Durability contract) and `references/ledger-schema.md` | `SKILL.md` — Gather step 1 (ledger-first reporting inside an active run); the dispatchwright boundary | The rule that a run's own ledger, not a second hand-kept list, is the source of truth for unit state — handoffwright reads it rather than re-deriving it, the same discipline dispatchwright's own Reconcile applies to a unit's report. |

**Unsourced by design.** The exact file location rule (a run directory's `RESUME.md` when one
exists, the project root otherwise) and the no-remote-degrades-to-commit-only wording are
authored for this skill from the spec above, not drawn from a published standard — declared here
so the gap is visible rather than implied, matching this pack's own convention.

## From grillwright (folded in 2026-12-29)

### The grill pattern

*Applies to: `references/grill.md`, SKILL.md — Entry — Grill.*

The pattern is ported from **`ase-task-grill`** in the ASE agentic-engineering framework by
Ralf S. Engelschall — https://github.com/rse/ase (Apache-2.0), read at
`plugin/meta/ase-common-grill.md` and `plugin/skills/ase-task-grill/SKILL.md`; first ported into
promptwright on 2026-09-09 and moved here on 2026-10-08. Re-read at v2.2.2, 2026-12-24.

Taken: outside-in focus areas with severity fixed by area; the indicator list; sort-then-truncate
rounds at 10; grounded answers with the current option flagged; the skip exit; rounds restart
from the updated request; a per-question impact rating that orders an area and decides what the
cap drops; `--until` and `--focus`; open items saved as `[?]` and re-asked on resume.

Changed: the six code-plan areas became five target-neutral areas (JOB, CONTRACT, PROOF,
STRUCTURE, DETAIL) with a lens per target. ASE's all-questions-in-one-table cadence became a
hybrid: one at a time for HIGH impact, a table for the rest. ASE's task files, CLI, config system
and MCP server were not adopted.

### Docs-grounded grill (added 2026-10-08)

*Applies to: `references/docs.md`, SKILL.md — Entry — Docs.*

The idea of grilling against a repo's own glossary and decision records comes from Matt Pocock's
**`grill-with-docs`** skill in https://github.com/mattpocock/skills (MIT), which now runs its
`grilling` and `domain-modeling` skills. Taken as an idea only, in our own words: settled records answer questions before
they are asked, answers are checked against them, and new terms and hard-to-reverse choices are
offered back as additions. Added here: the keep / supersede / scope choice on a conflict, the
conflict as an open MUST item, and write-back only after an explicit yes. No text was copied.

### Anthropic guidance

| Claim | Source | Checked |
|---|---|---|
| Third-person what-and-when description; body under 500 lines; references one level deep | https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices | 2026-12-24 |
| A default plus an escape hatch rather than many options | same page | 2026-12-24 |
| At least three evals and a no-skill baseline before shipping | same page | 2026-12-24 |
| The question tool's limits: 1-4 questions a call, 2-4 options each, a 12-character header | https://code.claude.com/docs/en/agent-sdk/user-input.md | 2026-12-23 |

### Parity register

*Volatile: declared in `volatile.json` (calendar, 90 days); `skillwright upkeep` re-checks it.*

Last verified: 2026-12-24. Ideas were taken as patterns; no code or text was copied.

| Incumbent | URL | Licence | Checked | Capability taken |
|---|---|---|---|---|
| mattpocock/skills `grilling`, `grill-me`, `grill-with-docs`, `to-questionnaire` | https://github.com/mattpocock/skills | MIT | 2026-12-24 | A recommended answer per question, `yes` accepts it; facts looked up, decisions asked; frontier ordering; glossary and decision-record additions as terms settle; the questionnaire for a third party |
| addyosmani/agent-skills `interview-me`, `idea-refine` | https://github.com/addyosmani/agent-skills | MIT | 2026-12-24 | Hypothesis and confidence percent; want-versus-should-want probe; "predict the next three answers" stop test; explicit yes, "sounds good" is not one; refuse non-interactive runs; Out of scope; stop when several rounds bring no progress |
| github/spec-kit `/clarify` | https://github.com/github/spec-kit | MIT | 2026-12-24 | Coverage map Clear / Partial / Missing; full questions ending in `?` with a why-it-matters line; answers written into the artifact as they land with a dated session log |
| obra/superpowers `brainstorming` | https://github.com/obra/superpowers | MIT | 2026-12-24 | Read context before asking; size the work and step up when it grows; split independent projects first |
| BMAD-METHOD `bmad-forge-idea` | https://github.com/bmad-code-org/BMAD-METHOD | MIT | 2026-12-24 | A session file a later session resumes; an outcome that may be "not worth building" |

**Parity table**

| Line | Verdict | Reason | Case |
|---|---|---|---|
| One question at a time, grounded options | met | Four others do it; `grilling` and ASE ask a whole round at once | C3 |
| Recommended answer, `yes` accepts | met | `➡` beside `⚑` | C3 |
| Facts read, never asked | met | Turn shape rule 1 | C2 |
| Explicit yes and anti-sycophancy | met | Stop rule part 3 | C5 |
| Durable, resumable record | met | `record.md`, `[?]`, `resume` | C7 |
| Severity tiers that a MUST can never leave open | **beaten** | Only ASE has them, for code plans and specs | C4 |
| Target-typed lenses over one spine | **beaten** | `grilling` takes any plan, decision or idea, but none has a lens per target | C1, C8 |
| Builder-neutral hand-off | **beaten** | superpowers' design doc marks the agent's own calls; none marks each decision's source and severity for any builder | C9 |
| Restraint on clear requests and unattended runs | **beaten** | addy refuses unattended runs; none pairs it with a written questionnaire | C10, C11 |

**Named margins.** (1) Lenses: one grill for six targets — case C8. (2) The three-part stop
rule — coverage, prediction, explicit yes — as one test: `interview-me` pairs prediction with the
yes, `grilling` pairs coverage with a confirmation, none has all three — case C5. (3) A record
any builder reads without knowing grillwright — case C9.

**Iterate.** Add a lens when a seventh target recurs in RESULTS. Measure whether the hybrid
cadence beats one-at-a-time on user turns per closed MUST. Watch spec-kit's question cap (5)
against ours (10).

**Retire condition.** Retire grillwright when one incumbent ships target lenses, a severity spine
and a builder-neutral record together; recommend that incumbent and route its record to the
foundation builders.
