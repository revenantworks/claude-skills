# Sources

Last verified: 2026-12-24 (the OS and RB rows: 2026-12-23). `volatile.json` asks for a new look every 90 days.

## The handoff

The shape of the file (state, decisions, next, questions) and the look for stashed work come from our own sessions, where an uncommitted run folder was
stashed by a switch of session and looked like nothing at all. Where the file lives and what happens without a remote are our own choices, not a published standard.

Skills for the same job. Ideas only; no text or code was copied.

| Id | Skill | Read | What it does, and what we took |
|---|---|---|---|
| VK | github.com/v-kravchenko/claude-handoff | 2026-12-24 | Gone (404). Had a report on how old the handoff is and a wait for a go. Taken: both, and a check for each step |
| OS | github.com/ostikwhy-blip/claude-code-handoff-skill | 2026-12-23 | A section for failed approaches, a length limit, a second check of verified claims on resume. Taken: failed approaches with evidence, the size note |
| RV | github.com/REMvisual/claude-handoff (v2.1.5, MIT) | 2026-12-24 | What was tried, decisions, a plan with rollback; commits when it closes and shows the hash. Taken: the undo for each risky step |
| AC | github.com/hotalexnet/agent-checkpoint (0.7.0, MIT) | 2026-12-24 | Checkpoints in the repo with an end date and hidden secrets; reports a missing base commit. The user commits |
| RB | github.com/rb17080/session-handoff (MIT) | 2026-12-23 | Reads git before it writes; keeps what failed. Keeps the file out of git |
| MP | github.com/mattpocock/skills, `handoff` and `claude-handoff` (MIT) | 2026-12-24 | A dated document in the temp folder; or the work goes to a fresh background agent at once. Taken: the second idea, as `now` |

What none of these had when we read them: a check for stashed work before the file is believed, and one skill for both a paused session and a brief for
later work. Nobody has run them side by side with ours.

## The interview

The pattern comes from **`ase-task-grill`** in the ASE framework by Ralf S. Engelschall, https://github.com/rse/ase (Apache-2.0), read at `plugin/meta/ase-common-grill.md` and
`plugin/skills/ase-task-grill/SKILL.md`, version 2.2.2, 2026-12-24. Taken: fixed areas that decide how much a question matters, the list of ways to find a question, rounds of at most 10, options
that come from the repo with the current one marked, the way out, an impact rating, open items saved as `[?]`. Changed: five areas for any target in place of six for code plans, a lens for
each target, and one question at a time where a wrong guess is expensive.

| Source | Licence | Read | Taken, as an idea |
|---|---|---|---|
| https://github.com/mattpocock/skills, `grilling`, `grill-me`, `grill-with-docs`, `to-questionnaire` | MIT | 2026-12-24 | A recommendation for each question that `yes` accepts; facts looked up, decisions asked; answers held against the repo's glossary and decision records; questions for a third person |
| https://github.com/addyosmani/agent-skills, `interview-me`, `idea-refine` | MIT | 2026-12-24 | A first guess with a percentage; the "would you still want it" question; the test "predict the next three answers"; "sounds good" is not a yes; stop without progress |
| https://github.com/github/spec-kit, `/clarify` | MIT | 2026-12-24 | Areas marked Clear, Partial or Missing; a line on why it matters; answers written down as they land |
| https://github.com/obra/superpowers, `brainstorming` | MIT | 2026-12-24 | Read before asking; split independent projects first |
| https://github.com/bmad-code-org/BMAD-METHOD, `bmad-forge-idea` | MIT | 2026-12-24 | A file that a later session resumes; "not worth building" as a result |

We found no other skill with a lens for each target, or with a record that names the source of each decision for any builder. That is from reading them, not from a test.

## The format

| Claim | Source | Read |
|---|---|---|
| Description says what and when; body under 500 lines; pages one level deep; a default with one way out | https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices | 2026-12-24 |
| Claude Code's question tool takes 1 to 4 questions with 2 to 4 options each | https://code.claude.com/docs/en/agent-sdk/user-input.md | 2026-12-23 |
| `codex exec`, `agy -p`, `grok -p` run a prompt without a window | learn.chatgpt.com/docs/non-interactive-mode; antigravity.google/docs/cli/headless; docs.grok.com/build/overview | 2026-12-28 |
