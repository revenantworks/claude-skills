# Sources — revenantworks-gamedev-godotsmith

Last verified: 2026-12-24 (the parity register below; upkeep reads this stamp, 90-day cadence).

## Parity register (dated 2026-12-24; 90-day cadence)

The incumbents that do part of this skill's job, and where it stands against each. Every
state figure below is from the GitHub API on 2026-12-24 and ages; re-check it before
claiming a capability no incumbent has.

| Incumbent | Licence / state 2026-12-24 unless dated | Covers | Verdict |
|---|---|---|---|
| **H** [haxqer/godot-skill](https://github.com/haxqer/godot-skill) | MIT · 245 stars · read 2026-12-23 | Bundled runners for GUT, GdUnit4 and a mini runner, with structured JSON back; fails a run that finds no test script; reports a script that failed to load as a failure under its path; a `risky` status for no-assertion tests; `check_project` validates scripts, scenes and shaders; `smoke_scenes.py` boots every scene; no expected total against the files on disk | **Adopted as a tool to drive** (Entry — Check step 3, `compatibility`). Its JSON is a summary line, so L1 still applies to it. Its per-runner exit codes informed the `gut-traps.md` marker table |
| **Q** [Qb-Lab/godot-agent-skills](https://github.com/Qb-Lab/godot-agent-skills) (`godot-verify`) | MIT · 0 stars · pushed 2026-12-20 | A verify-before-done stop hook; five verification levels (import, load, parse, test runner, scene runner); the five-pattern error set; the note that Godot can print an error and still exit 0. Its own README says it is not yet eval-tested | Idea source. The five-pattern set and the exit-0 note are in `ci-guards.md` §1(a) with an allow-list. A grep alone does not catch a drop that printed no marker, so the exact script count stays (L1, L3) |
| **G** [thedivergentai/Game-Dev-Agentic-Skills](https://github.com/thedivergentai/Game-Dev-Agentic-Skills) (was GD-Agentic-Skills) | LGPL-3.0 · 1,100 stars · pushed 2026-10-16 | The breadth leader: 184 skills for Godot and Bevy. `godot-testing-patterns` now teaches GdUnit4 layers, a headless CI run judged by exit code, snapshots | Overlap in testing: no script count, dropped-script rule or gate verdict. Still the first named set for engine reference after the Godot docs (README) |
| [mjasnikovs/godot-gdUnit4](https://github.com/mjasnikovs/godot-gdUnit4) | MIT · 0 stars · pushed 2026-12-22 | Reference GdUnit4 suites with eleven named traps; trap 7 is exit 101 (orphans, warnings only) read as a pass | Idea source for `gut-traps.md` D8 and the GdUnit4 row of the marker table |
| [Coding-Solo/godot-mcp](https://github.com/Coding-Solo/godot-mcp) | MIT · 7,294 stars · pushed 2026-04-16 | Launch the editor, run the project, capture debug output, uid management. No test runner | Not adopted: the pack's opt-in plugin `plugins/godot-mcp` covers run and read output. Neither runs a suite |
| [jame581/GodotPrompter](https://github.com/jame581/GodotPrompter) | MIT · 1.1k stars · read 2026-12-23 | 59 skills and 9 agents, one a Godot code reviewer; `godot-testing` teaches TDD with GUT and gdUnit4 | Overlap in convention review. Its README has no rule on dropped scripts or on counts |
| [gamedev-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) (`godot-gdscript-headless-testing`) | Apache-2.0 · read 2026-12-23 | Its own `SceneTree` runner, no GUT; a grep that rejects a run with no assertion | Counts assertions, not scripts |

**Margin, read 2026-12-24** (detecting a script that failed to load is now shared; none of the
pages read has the rest): files on disk, scripts reported and the pinned total
reconciled as the marker-free witness; the exact-versus-floor asymmetry with printed
slack; the signature-asserting tolerated red; the four gate verdicts with UNMEASURED; gate
figures re-derived from raw counts with their conditions; populations and attribution for
a gate figure; the five build conventions.

**Engine reference is routed, not adopted.** No Godot skill set is bundled here.
The default is the Godot documentation, then **G**.

Injection check, 2026-09-26: of the fetched pages only Q's README addresses an agent reader,
with a benign read-before-installing warning. Recorded, not acted on.

## Build-time scan (2026-09-12)

Every source below was fetched and read on **2026-09-12**, and its state verified live
against the GitHub API rather than taken from a README. Where a fact here ages — a star
count, a last-commit date — it is stamped with that date and should be re-checked rather
than trusted.

**No text is copied from any source.** Practices are restated in this skill's own words.
A practice is a fact about how to work; the expression of it here is original.

### Licence note

One source, `thedivergentai/GD-Agentic-Skills`, is **LGPL-3.0** while this skill is Apache-2.0.
Nothing was copied from it. Two of its ideas informed the writing — the three-pass split of
code review into judgment, deterministic rule enforcement and mechanical build execution,
and the one-way parent-child state flow rule — and both are stated here in original prose.
Its persona layer (named characters, first-person quotes, a certification ceremony) was
examined and deliberately not taken: it is presentation, not practice.

A second source's licence was **mis-recorded in this run's own brief**.
`gamedev-skills/awesome-gamedev-agent-skills` is Apache-2.0, not LGPL-3.0. Corrected here
because the brief's error is exactly the kind of fact that propagates if nobody writes down
that it was wrong.

### The sets read

| Source | Licence | State at 2026-09-12 | What was taken |
|---|---|---|---|
| [vl4dt/godot-skills](https://github.com/vl4dt/godot-skills) | MIT | 22 skills live, not the 12 this run's brief named; single contributor, 19 commits, last 2026-08-25 | The runtime-versus-static verification layering, autoload state leaking between tests, the cross-platform line-ending rule, lambda signal connections not auto-disconnecting. Its `godot-headless-workflow` is the closest public work to this skill's core, and the boundary is named in `pack.md` |
| [thedivergentai/GD-Agentic-Skills](https://github.com/thedivergentai/gd-agentic-skills) | LGPL-3.0 | 99 skills, 27 genre blueprints, last pushed 2026-09-09 | One-way parent-child state flow; one-minor-step version upgrades; strict progressive disclosure for a large rule library; the review-pass separation. It then had no testing or CI material; it has some now (register, **G**) |
| [gamedev-skills/awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) | Apache-2.0 | 73 skills across ten engines, Godot subset of 15 plus a router | Composition over deep inheritance; single authoritative writer per piece of state; deferred destruction with guards; reference by stable identity rather than tree position; secrets never in shipped data assets; the read-only-versus-writable path split. Its cross-engine agreement on a practice was treated as evidence that the practice is about the problem rather than about Godot |
| [fenixnix/Godot-Skills](https://github.com/fenixnix/Godot-Skills) | MIT | 7 stars, 12 skill files, single push 2026-03-15, no commits since | Little. Largely a restatement of the official Godot documentation, and at least one file ships with no YAML frontmatter, so it cannot trigger. Recorded for completeness |
| [Randroids-Dojo/Godot-Claude-Skills](https://github.com/Randroids-Dojo/Godot-Claude-Skills) | see repo | read 2026-09-12 | Engine-driving test session discipline: follow a scene start with an explicit synchronisation point before asserting |
| [jame581/GodotPrompter](https://github.com/jame581/GodotPrompter) | MIT | read 2026-09-12; topic list re-read 2026-10-08 | The richest of the four smaller sets. Worker-thread rules and the thread-pool deadlock; validity checks after an await; calling the base implementation first in an engine virtual; dependency wiring by scope and lifetime; state machines sized to the problem; parallel state machines; the re-import-before-typecheck rule. **2026-10-08 (K4 C6):** its topic coverage — save and load, state machines, an event bus, C# signals, the export pipeline — set the topic list for `systems-and-export.md`; the conventions there are written in this skill's own words, as checks, and its API material is left to the Godot docs |
| [fernforestgames/agent-skill-godot](https://github.com/fernforestgames/agent-skill-godot) | MIT | read 2026-09-12 | Deferred node freeing, and never mutating a children collection while iterating it |
| [alexmeckes/godot-claude-skills](https://github.com/alexmeckes/godot-claude-skills) | see repo | audited 2026-09-12, **rejected** | Nothing. Four of its five skills ship with no frontmatter and cannot trigger; content targets 3D and platformers; it funnels to a companion server that runs arbitrary script in-editor. Recorded so the rejection is not re-litigated |

## Originated, not borrowed

The following rest on the engine's own documentation and on one project's defect history
rather than on any published skill. They were checked against the Godot 4.7 docs to confirm
they are not already standard advice.

- **Parse is not run**, and the headless harness owed by any change to a scene file, an
  `@onready`, an exported node reference or a signal wiring.
- **A structural claim is enforced or it is decoration** (C5). A claim in a class doc is
  true the day it is written and unchecked forever after.
- **Banning global randomness with a CI check**, and the canonical save form the state hash
  is taken over.
- **Every clamped or adjustable parameter gets a test that drives it to each limit** and
  asserts the system still works there. This one came from a real defect: a clamp floored at
  a value nobody checked against the geometry it bounded, which blanked the screen ten key
  presses from the default.
- **The exact-versus-floor asymmetry** (L3), from a CI test floor found sitting four behind
  the real count after four separate commits each added a test without touching it.
- **The coverage population** (L2), from a sweep where three of four apparent gaps were
  covered by one required headless script outside the test directory.

## Anthropic's skill guidance

- [Agent Skills best practices](https://docs.claude.com/en/docs/agents-and-tools/agent-skills) — the description field as the routing surface, the body-size guidance, progressive disclosure into references, and the rule that untrusted content is treated as data rather than instructions. Read 2026-09-12.

## Parsing every script (ci-guards.md section 6)

`--check-only` ("Only parse for errors and quit (use with --script)") is from `godot --help` on Godot
4.7.2. Run on that build, 2026-11-03: exit 1 and `SCRIPT ERROR: Parse Error` for a broken script, a
helper shadowing a virtual and a script preloading a broken one; exit 0 with no `_init` or `_ready`
run for a valid `SceneTree` or `Node` script; static initialisers (`static var x = f()`,
`_static_init`) do run, exit 0; a control under `.godot/` parsed by `res://`. The import also writes
a `.gd.uid` beside each script. `LiveParse` in `scripts/test_godot_check.py` repeats the parse facts
where Godot is on the path.

## Injection check

Every fetched skill file was scanned for text addressing the reading agent rather than
teaching Godot. **None was found** in any of the eight sets. Recorded because an empty
result is a claim about the instrument: the scan covered every markdown file in each set,
and the only agent-directed lines found were ordinary install and progressive-disclosure
documentation.
