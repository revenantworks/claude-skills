# Tests for a skill: write them, check them, keep them true

Read this when you write tests (every build has them) and when you audit a set of tests.

## Contents

- What every set of tests holds
- First, the list of what can happen
- The trigger table
- The test cases
- A claim to be better
- Audit: the checks and the scores
- Tests that can never fail
- When a test is red
- After a change
- When a full set does not fit
- Cases for `claude plugin eval`

## What every set of tests holds

- **Two files:** `evals/trigger-evals.md` (does it start at the right time?) and `evals/test-cases.md` (does it do the right thing?).
- **They run cold.** A person can use them by reading them, with nothing installed. No step may need skillwright, a script or a runner. This is the first thing an audit checks.
- **True counts.** Count, do not remember. That goes for every number you write about the tests.
- **Written is not run.** A test that never ran is marked "not run" in the file, and has shown nothing. Runs go into `evals/RESULTS.md`: date, version, tool, model, passed of total, and one paragraph on what was never run.
- **One line at the top** says which skill and version the tests were written for, and when.
- **Under 500 lines.** If more are needed, the skill probably does too much. Say so instead of dropping cases.

## First, the list of what can happen

Before you write a case, list:

- each thing the skill can be asked for (from the description),
- each way it can behave (from the body): when it declines, when it asks, when a tool is missing, a flow over several turns, each firm rule,
- each step that reads text from outside. Its case hides an order in that text and expects it to be reported, not obeyed,
- each claim to beat a rival.

One line, one case. **The number of cases equals the number of lines.** Then make the list a second time from the skill alone and compare: a line you forgot does not show in any count. When tests are asked for before the skill exists, the list is what goes wrong without it, one line for each fault the user named.

## The trigger table

About 20 rows, half that should start the skill and half that should not. Someone reads only names and descriptions and says which skill they would open.

- Half of the "no" rows are **near misses**: the neighbour's work in nearly the same words.
- Mix three kinds: it names the skill, it describes the need in plain words, or it sits inside other talk with typing errors.
- Real requests only. A trivial one starts no skill and tests nothing.
- Between two skills of one set: for each border, one request that must go over and one that must stay.
- The head has this line: `Counts: N queries (S should, T should-not, P pairs)`. S and T add up to N. A pair is a yes row and a no row on the same border.
- **The judge never sees the answers.** Give out the requests without the answer column.

Too few hits on the yes rows: widen the description. Hits on the no rows: sharpen its border.

## The test cases

Each has an **input** and a list of checks that anyone can answer with yes or no by looking at the output.

- A text or pattern that must be there, or must not. A number to compare. A file that exists.
- What must **not** happen counts as much: "no question before the result".
- Say where a forbidden word must not appear. A reply that says "I did not send it" is not a sent message.
- If only judgment can decide, start the check with `JUDGE`.
- Two turns: mark the checks T1 and T2. If the case needs a person who answers, write `Surface: interactive`.
- `Model:` takes a role, such as "a fast model", never a version number.
- `Without:` says what happens with no skill. Add it where the gain is in doubt, and always when the list came from known faults.

**Does it show anything?** Ask of each case whether a strong model without the skill would pass it. "The reply is clear" passes everywhere. Test what only the skill brings: a count, a named step, a refusal.

If the skill is there to stop a habit, run one tempting case without it first. Write down the excuses the model gives. Each becomes a check.

**If the thing under test is itself a checker** (a scanner, a linter, a scorer), it needs an input that must be caught, one that must pass, and a second way to count the same things. Take the bad input from a real failure and put it in the middle of a file, not at the end, where many tools behave differently. Add a file it cannot open.

## A claim to be better

"Better than X" needs a case that X's way fails. Give it these lines: the claim word for word, the input, the checks, what the rival does with this input and where you read or saw it (with the date), which check it fails, and "written" or "run on" with a date. Without a source for the rival, write "not seen". If the rival passes too, take the claim out.

## Audit: the checks and the scores

Score each from 1 to 10: **1 to 3** missing or broken, **4 to 6** holes, **7 to 8** good, **9 to 10** nothing to add. The total is the average of those that apply.

1. **Coverage.** Make the list yourself and compare it with the cases. Before you call something untested, say where you looked: test folders, build scripts, example projects. Open each hit, because a matching name may be about something else.
2. **Near misses.** Without a trigger table this is "not applicable", with the reason, and does not lower the total.
3. **Checks.** Yes or no, one thing each, judgment marked. A case that passes without the skill is **non-discriminating**: P1, with the check to sharpen.
4. **Counts.** A heading that says 18 over 22 cases is P1, with the corrected line. A minimum such as `tests >= 404` hides lost tests: print how far above it you are, or set an upper limit too.
5. **Runs cold.** A step that needs a tool to be read or done is P0.
6. **Claims,** if the skill says it beats someone: each has its case, with a source for the rival.

Report "written, not run" as a finding. The result is one list and no rewritten tests. Good tests get told so.

A very large result says something about the tool that counted. Group the hits by the words that matched, read those, and report how many different ones there are. A clean result needs the same doubt: could this check have found the fault?

## Tests that can never fail

For the program tests a skill brings along. Search for the patterns, then read each hit.

| Name | What it looks like |
|---|---|
| **constant** | `assert True`, or two fixed values compared |
| **tautology** | the same thing on both sides |
| **mock-echo** | it checks the value that a stand-in was told to return |
| **dead** | the check stands after `return`, the test is skipped, or its name keeps it from being found |
| **assertion-free** | it runs code and checks nothing |

Use these names in the finding, with file and line. P1, or P0 if it is the only guard of a rule the skill states. **Repair it by checking a value that the code works out from the test's own input. Never repair it by deleting the test.** Name the sound tests as sound.

## When a test is red

Read the answer first. Often the check is wrong and not the skill. Try a pattern on stored right answers, on wrong ones and on the prompt itself: it should match the right answers and nothing else. Accept other words for the same thing. If a tool was missing or broken, the case is "not run", not failed. Run a doubtful case three times, also with the old text, before you say that a change made it worse.

## After a change

Look for every case that mentions what changed, also under other headings. Update these, add cases for what is new, and name the ones you remove, with the reason. Leave the rest word for word. Count again and correct the line at the top. The new date says that you opened the file, not that you ran it.

## When a full set does not fit

| Situation | What to do |
|---|---|
| Nothing to test was named | ask what it is about, and offer to write or to audit |
| The skill was named but is not there | ask for it. Do not invent tests from a name |
| It is not built yet | offer the build, or write tests from the user's list of faults |
| It has no name and description, such as an agent's instructions | test cases only, and say why the trigger table is missing |
| Its output is pure taste | trigger table only, and say why |
| You have no file tools | give both files in the chat, and do not say they were saved |

## Cases for `claude plugin eval`

An extra for Claude Code, whose runner can run cases with and without the skill. Other tools use the two files above. Offer it, or write it when the skill ships as a Claude Code plugin. At least three cases: one request that should start the skill, one near miss, one behavior.

Each case is a folder in `evals/` with `prompt.md` (settings and the request, never the answer) and `graders/<name>.md`:

| Check | Settings in the grader |
|---|---|
| should start | `type: tool_used`, `tool: Skill`, `input_match: <skill name>` |
| should not start | the same, with `min: 0`, `max: 0`, `arm: both` |
| text that must be there | `type: regex`, `pattern: ...`; `match: not_contains` for text that must not |
| needs judgment | `type: llm`, with one sentence for PASS and one for FAIL |

- Allow only tools that read: `Read`, `Glob`, `Grep`, `Skill`. More only when the user says so. A check for a written file needs a case that may write.
- If every case and trigger row gets a folder, the number of folders equals their sum.
- Each run costs money, per case, per try and per side. Give the command with `--max-cost-usd`, and mention that `--ablation none` skips the side without the skill.
- These settings were read in the runner's documentation on 2026-12-24. Check them there if a run refuses them: https://code.claude.com/docs/en/plugin-evals
