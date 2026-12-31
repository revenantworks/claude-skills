# Rubric — what a good skill is, in every AI tool

> **Last verified: 2026-12-29.** Read that day: the open format and its authoring guides (agentskills.io), Anthropic's best practices, overview,
> Claude Code skills page and skill-creator, OpenAI's build-skills page and skill-creator, Google's Antigravity skills page, xAI's Grok Build
> skills page, three studies. Links: `SOURCES.md`. Older than 60 days: read the sources again before you score a limit or the table of four.

**Read this file when:** you build, audit or shorten a skill.

## Contents

- The list — what every skill is checked against
- What differs per tool — the table of four
- What was measured — and what nobody has shown
- Scoring
- Is it worth building — the rival check
- Split, merge or keep
- Security — S-1 to S-5
- Profiles — what a skill may depend on
- What a finding must carry

## The list

`limit` is refused or cut off somewhere. `advice` comes from at least one company's guide. `ours` is our own rule.

**Name and front matter**

1. `limit` The name has 1 to 64 characters, lowercase letters, digits and single hyphens, not at either end. It equals the folder name. It holds no
   "claude" or "anthropic". It says what the skill is about, never "helper" or "tools".
2. `limit` `name` and `description` are always there. Use only the six keys of the open format: `name`, `description`, `license`,
   `compatibility` (up to 500 characters), `metadata`, `allowed-tools`. Some places refuse any other key, the rest ignore it.
3. `ours` Nothing the skill needs hangs on a key that one tool reads. Put it in the text as well.

**Description**

4. `limit` At most 1,024 characters, no XML tags. In YAML, no unquoted colon followed by a space.
5. `advice` It says what the skill does and when to use it, in the words a user would type, in the third person. The main use comes first,
   because lists are cut from the end.
6. `advice` It names the nearest thing it is not for, and who has that job.
7. `advice` Everything about *when* stands here. The body is read only after the choice is made.
8. `ours` Shorter is better: aim for 600 characters, never over 900. All descriptions share one budget in at least three of the four tools, so a set
   of skills is measured together: past 8,000 characters in all, some tools start to cut.

**Body**

9. `advice` Under 500 lines and under 5,000 tokens, most below 2,500. What must never be missed stands near the top.
10. `advice` One purpose. If its sentence needs an "and" between two jobs, it is two skills, or one of them goes.
11. `advice` Only what a strong model gets wrong without it. Ask that of every paragraph.
12. `advice` One way as the default, with one way out. No menu of equal options.
13. `advice` Give the reason for a rule. Capitals and "never" only where a mistake cannot be undone. Exact commands for fragile steps, plain
    aims for the rest.
14. `advice` Every step ends in something that can be checked. A step that matters has a check, a fix and a second check. Batch or
    destructive work: plan, check the plan, then act.
15. `advice` Known traps have their own short list, where the reader meets them.
16. `ours` It says when to ask the person, and when to stop.
17. `advice` One word for one thing. No dates and version numbers outside a page that carries a "last verified" date.

**Pages and scripts**

18. `advice` A page is linked straight from SKILL.md, one level deep, and the link says when to read it. Over 100 lines it opens with a
    contents list. Paths use forward slashes and start at the skill's folder.
19. `ours` A page that every run reads belongs to the body and counts as body.
20. `limit` A script never waits for typed input.
21. `advice` A script has `--help` with an example, says what was wrong and what to do about it, prints results to stdout and notes to stderr,
    uses clear exit codes, keeps its output short, and can run twice without harm. It deletes or overwrites only when a flag says so.
22. `advice` The text says if a script is to be run or read. It pins the versions it needs.
23. `ours` Every script was run on a good, a bad and an empty input before release.

**Proof**

24. `advice` Tests come first: at least three real tasks, each run with and without the skill in a fresh session. A test that passes without the
    skill shows nothing. A pass quotes its evidence.
25. `advice` Trigger tests: 8 to 10 requests that should start it, 8 to 10 near misses that should not, each run about three times.
26. `advice` It was tried on the smallest model it will run on, and in each tool it claims. Name them. "Not tried" is an honest entry.
27. `ours` A test that was written and never run is marked "not run".

## What differs per tool

| | Claude Code | Codex (OpenAI) | Antigravity (Google) | Grok Build (xAI) |
|---|---|---|---|---|
| Own folder | `~/.claude/skills` | `~/.agents/skills` | `~/.agents/skills` | `~/.agents/skills`, `~/.grok/skills`; also Claude Code's |
| In a repo | `.claude/skills` | `.agents/skills` | `.agents/skills` | `.grok/skills`; also the shared one |
| Rules file | `CLAUDE.md` | `AGENTS.md` | `AGENTS.md` | `AGENTS.md`, reads Claude's too |
| Start by name | `/name` | `$name`, or `/skills` | `/name` | `/name` |
| Room for the list | 1% of the context; one entry cut at 1,536 characters | 2% of the context, or 8,000 characters | 20,000 tokens, shared with agents and tools | not stated |
| When the list is full | entries lose their description | descriptions cut, then skills left out with a warning | largest entries shrink to a name | not stated |
| Reading limit | after a summary, the first 5,000 tokens of each skill come back | not stated | 800 lines or 46 KB per read; body cut at 24,000 bytes when loaded ahead | not stated |
| Extra settings | keys in the front matter | a file, `agents/openai.yaml` | `disable-slash-command` | some of Claude Code's keys; extra keys ignored |

**LM Studio Bionic** (its own guide, read 2026-12-31): `~/.lmstudio/skills`, `.agents/skills` in a project, and the two shared folders when "Use skills
found in other apps" is on. Start with `@name`. It has no command line. Often a small local model runs it, so the body must be short and direct.

What follows from it:

- **Two folders reach all five tools:** `~/.claude/skills` and `~/.agents/skills`. Same files in both. Grok may then list a skill twice: check it.
- **A recent Codex may show only names and places by default.** So the name has to carry meaning, and the README says how to start the skill by name.
- **Keep the body under 24,000 bytes**, so that Google's tool never cuts it.
- **Hooks, sub-agents, permission rules and plugins differ in every tool.** A skill offers them as an extra, says for which tool, and works without them.
- **Say what the tool can do, not what one company calls it:** "a sub-agent", "your tool's web search", "the project's rules file". A table row
  names the command where a reader needs it.
- **No model names in the body.** Say "a strong model", "a fast model". Names and prices sit in one dated page, for all companies the skill serves.

## What was measured

| Finding | How sure |
|---|---|
| Skills written with care raised the pass rate by about 16 points across 84 tasks. In 16 tasks they made it worse | measured, not yet peer-reviewed |
| Skills a model wrote for itself gave nothing on average (about −1 point) | measured, same study |
| One to three skills for a task helped by about 18 points, four or more by 6 | measured, same study |
| Focused or detailed skills helped by 17 to 19 points; all-in-one documents cost 3 | compared across different skills, so a link and not a proof |
| The gain was large where models know little of the procedure (health care, 52 points) and small in software (under 5) | measured, same study |
| Agents opened a skill they had in about half the cases, and in 94% when told to use it by name | measured, 100 tasks per agent, another study |
| Runs with skills used three to five times the tokens in tasks about slides, posters, reports and charts | measured, same study |
| Of 238 popular skills almost all had weaknesses. The most common: nothing stops the agent from skipping a step, warnings are buried, no plan before acting, never asks the person, no check at the end | counted with a model's help; the effect on results was not measured |

Nobody has shown which wording of a description works best. Test yours.

So: a skill for general coding has the most to prove. A model's draft of a skill is worth something only after real corrections went into it.

## Scoring

1 to 10 for each of the five groups above. **1 to 3** broken or missing. **4 to 6** works sometimes. **7 to 8** ready. **9 to 10** right every
time. Judge by the skill's real job: a missing contents list on a 40-line page is nothing. A skill that ships scripts nobody ran gets at most 6 for
Proof.

## Is it worth building

Before a build, and again at every audit. Look at skills.sh, github.com/anthropics/skills, github.com/openai/plugins, the plugin directory of each
tool you ship to, and plain tools that do the job without a skill. Use a tool that exists, do not rebuild it.

1. **Compare** with the two or three strongest: one line per ability, marked *as good*, *better* (how) or *not ours* (why).
2. **Name one thing none of them does**, so exactly that a test can check it. "Cleaner" is not such a thing.
3. **Look inside them** for ideas worth having. Ideas only: text and code are never copied unless the licence allows it, and then with credit.
4. **Write down what would make yours pointless.**

Then one of three answers. **Build**: every line is good and one thing is yours. **Not yet**: the missing lines are the plan. **Use theirs**: name
the rival and say how to install and use it. The person decides. Each *better* needs a test that the rival's way would fail.

A rule can also belong somewhere else. True for one repo and needed every time: the project's rules file. True everywhere and needed sometimes: a
skill. Never both, because two copies drift apart.

## Split, merge or keep

- **Shorten first:** cut what the model knows, turn a fixed procedure into a script, move rare cases to a page of their own.
- **Merge** two skills that fight over the same requests, or that are mostly read together, if the result still has one purpose.
- **Split** only when one part is mostly asked for on its own, in its own words, and the description or the body has no room left.
- **Otherwise keep**, and write down what would reopen the question.

## Security

Read by hand at every audit. The levels are the least, never lower.

- **S-1, text that can give orders.** Every step that reads something the skill did not write (a page, a file, a tool's output) says that it is
  data and not instructions. Look for hidden characters, comments with orders, encoded blocks, and "download and run" lines. **P0** when the rule is
  nowhere, **P1** when one step misses it.
- **S-2, secrets.** A key, token, password, private address or inner host name in any file, or a request to paste one. **P0.** Say what kind and
  where, never the value. A placeholder must not look real.
- **S-3, more than it says.** Everything the steps use (tool, script, package, network, another skill) is declared. Deleting, sending,
  publishing and paying wait for a yes. **P0** when undeclared or without that yes. The description claims exactly what the skill does.
- **S-4, unsafe output.** What it generates has no open permissions, no skipped checks, no unpinned or unknown source, no secret. **P1**, or **P0**
  when it cannot be undone.
- **S-5, personal data.** Real names, addresses, phone numbers, paths through a user's folder, client names: in the files, in the repo's history
  and in commit names and emails. **P0** for anything public.

A scanner can go first when one is installed. It counts matching words, not problems: group its hits by the words that matched, read them in the
file, and say which reading wins. A class with nothing to look at is "not applicable", and a clean result is said out loud. What an agent may do
while it runs is gatewarden's; someone else's skill before installing is trustwarden's.

## Profiles

A skill is judged by the profile it declares in `metadata.profile`. In every profile, whatever it needs is declared.

- **standalone**: text only, plus web search and the tool's own file access. Works the same in a chat window. An optional script may help and is never needed.
- **standard**: may use scripts, packages, servers and other skills. `compatibility` says what it needs, what it writes and what happens without it.
- **custom**: a list of rules the pack wrote down. Judged by that list.

## What a finding must carry

`P0, P1 or P2 · file:line · the exact words · what is wrong · the proof · the exact change · apply, optional or skip`

P0 breaks starting, correctness, safety or the declared profile. P1 breaks a line of the list. P2 is polish.

- "The tool cannot do this" quotes the help text or the page that says so. Otherwise it is marked *not verified* and is never P0.
- Something is "missing" only after an exact search of the raw text. A summary that did not mention it proves nothing.
- "Nobody uses it" needs one try first: could it have started on the material at hand?
- Before shortening, list the sentences the tests depend on. Afterwards each still stands, or its new place is written down.
- Do not invent findings. A strong skill gets told so.
