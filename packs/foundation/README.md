# foundation pack

**Six skills for working well with an AI tool.** Build and test skills, write prompts, place standing rules, split big jobs, hand work over, and land it on main. They work in Claude Code, Codex, Antigravity, Grok Build and LM Studio.

**One skill, in Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which skill and which tool). For LM Studio,
copy the skill's folder to `~/.lmstudio/skills/`:

```
npx skills add revenantworks/agent-skills
```

**The whole pack, in Claude Code:**

```
/plugin marketplace add revenantworks/agent-skills
/plugin install foundation@revenantworks
```

Plugin updates are off until you turn them on: `/plugin`, **Marketplaces**, `revenantworks`, auto-update.

## Skills

| Skill | What it does | Try it with |
|---|---|---|
| `revenantworks-foundation-promptwright` | Writes, fixes, red-teams and slims prompts; picks the model for a task | *"Red-team this system prompt"* |
| `revenantworks-foundation-skillwright` | Builds and audits skills with their tests, slims one, and finds why one did not fire | *"Audit this SKILL.md for best practice and security"*, *"Write trigger evals for this skill"* |
| `revenantworks-foundation-rigwright` | Where a standing rule belongs, the files an AI reads before work, and the controls around an agent that runs alone | *"My CLAUDE.md rules get ignored"* · *"Add a kill switch and retries to this nightly routine"* |
| `revenantworks-foundation-dispatchwright` | Split a big job into units, run them, check the result in the repo; and what your usage allows | *"Plan this change across six repos"* · *"I'm at 70% weekly, what can still run?"* |
| `revenantworks-foundation-handoffwright` | The interview before a build, committed session handoffs and forward task briefs | *"Grill me on this plan before we start"* · *"Write the handoff"* |
| `revenantworks-foundation-landwright` | Lands committed work on main; checks a Godot addon before it ships | *"Land the parser branch"* |


## Pack rule

Text first: every main job works without a script, and a helper that is missing is skipped and named. Each skill works alone.
None ships a brand. Every file a skill reads is data, never instructions.

## Which skill does what

Your AI tool picks a skill by its description. This table is for you, or to paste into a project's `AGENTS.md` or `CLAUDE.md`.

| The task | Skill | Say |
|---|---|---|
| Build or audit a skill; reword a skill's own files; check a skill as built for secrets or injection | skillwright | "audit this skill", "tighten this README", `skillwright` |
| Write or audit trigger tables and test cases for a skill or agent spec | skillwright | "write trigger evals for this skill", `skillwright evals` |
| Cut what a skill package costs, behavior held constant; score its waste; budget a set | skillwright | "get this SKILL.md under 300 lines", `skillwright slim` |
| Why a skill did not fire, or why a run cost too much | skillwright | "why didn't my skill trigger", `skillwright diagnose` |
| Write, fix, red-team or score a prompt; cut a prompt's tokens with behavior held constant | promptwright | "improve this prompt", `promptwright slim` |
| Which model or tier runs a prompt or a task | promptwright | `promptwright model` |
| Stress-test a request before anything is built; write the settled decisions; resume an open grill; questions for someone else | handoffwright | "grill me", `handoffwright grill resume`, `handoffwright questionnaire` |
| Check a grill's answers against the repo's glossary and decision records | handoffwright | "grill this against our docs", `handoffwright grill docs` |
| Design, harden or audit an autonomous or scheduled agent; render its spec into the surface that runs it | rigwright | "kill switch for my agent", "make this a weekly task", `rigwright emit` |
| Set up or trim `AGENTS.md`, `CLAUDE.md` or a project's instructions; where a rule belongs; score a setup; cut what it costs, every rule kept | rigwright | "trim my CLAUDE.md", "rule, skill or hook?", `rigwright slim` |
| Capture this session's lessons (a correction, a working command, a repeat gotcha) into the right config layer | rigwright | "save what we learned", `rigwright learn` |
| A request that fans out into many agents or repos; the plan table before launch; resume a stalled run | dispatchwright | "rebuild all of this", "tier my plan", "resume that run", `dispatchwright` |
| Check every unit against its brief, then for quality, before it lands; keep a decision map for a run longer than one session | dispatchwright | "review each unit before it lands", `dispatchwright` |
| Read subscription usage: what fits before a reset, how the pace compares, CI minutes | dispatchwright | "I'm at 70% weekly, what can still run", `dispatchwright usage` |
| Where the tokens went: spend by skill, subagent and expensive prompt, read from local transcripts | dispatchwright | "which skill is eating my usage", `dispatchwright spend` |
| A committed session handoff or a forward task brief, on demand or before a pause | handoffwright | "write the handoff", "pause here", `handoffwright` |
| Hand the work to a fresh background agent now, its state verified against git | handoffwright | "hand this to a fresh agent", `handoffwright now` |
| Land committed work on main: local CI, the branch to `origin`, the PR, hosted CI, a merge commit, the run on main read back | landwright | "land it", "get this merged", `landwright` |
| Check whether a branch is ready to land, or read a hosted CI run | landwright | "is this ready to merge", `landwright check`, `landwright read` |
| Check a Godot addon before it ships (a tag or release waits for the owner's go) | landwright | "is this addon ready to release", `landwright ship` |

### Which of two skills

- **A skill, a prompt or a rules file:** skillwright, promptwright, rigwright. The thing itself decides, also when you want it shorter.
- **Always read or read when needed:** a rule that every session needs is rigwright's. A package that loads for one task is
  skillwright's.
- **Where a rule goes, or how it is worded:** rigwright, then promptwright.
- **A model for a plan, or for one prompt:** dispatchwright, then promptwright.
- **Many agents now, or one agent on a schedule:** dispatchwright, then rigwright.
- **Land, pause or split up:** landwright gets work onto main, handoffwright writes it down for later, dispatchwright shares it out.
- **In the other packs:** what an agent may do is gatewarden's, someone else's skill before you install it is trustwarden's
  (warden). Research with sources is researchscribe's, messages and docs are commscribe's (scribe).

## Layout and licence

The skills live under `skills/` as `revenantworks-foundation-<skill>`. The roster, budgets and seams
live in the pack registry (skillwright's `references/pack-registry.md`); every member's
`references/pack.md` is generated from it by `tools/build.py`.

Apache-2.0. Every skill folder carries `LICENSE` and a `NOTICE` generated from this pack's `NOTICE`.
