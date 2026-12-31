# Optimize: test a prompt and improve it by results

Read this for Entry — Optimize, and for a set of checks and test inputs for a prompt where mistakes are costly.

Your own opinion of a prompt is not a test. Here the prompt runs on real cases, and one case is held back, to catch a prompt that only fits the cases it was tuned on. No script or package is needed. Give each run a fresh start (a sub-agent or a new chat) if your tool can, and say if it could not. Play an agent prompt out in text: describe each tool call and make none.

## Contents

- Checks and test inputs
- 1. Agree on the test
- 2. Pick the cases
- 3. Run the prompt as it is
- 4. Find the cause
- 5. Try two or three changes
- 6. Choose, then test the held-back case
- 7. When to stop
- 8. What to hand over
- Letting a tool do it

## Checks and test inputs

First write down what good output is: content, format, length, hard rules.

- **Can a program check it?** Then use that: valid JSON, all fields there, under 200 words, no email address in it. One check, one name, such as `no_personal_data`.
- **Does it need judgment?** Tone, clarity, usefulness: a small table with what to look at and when it passes.

| What | How to check | Passes when |
|---|---|---|
| Plain words | mark each technical term | there are none |
| Covers the three points | look for each | all three are there |

Test inputs: a normal one, one at the edge (very long, very short, odd format), an empty or useless one, and an injection attempt if the prompt reads outside text. A few different ones beat many alike. Keep them with the prompt, and run them again after every change.

## 1. Agree on the test

In three lines: what the prompt must produce, what makes one case pass (something you can see, never "looks good"), and the budget in rounds and rough tokens.

## 2. Pick the cases

Take 3 to 8. The user's own come first, then normal ones, one at the edge, one hostile. Mark **one as held back** before anything runs. No change is made with it in view, it never helps to pick a winner, and it is not edited later.

## 3. Run the prompt as it is

Twice per case, without the held-back one. Note pass or fail, and the reason for each fail in a line.

The difference between the two runs is **noise**. If both runs agree on every case, the noise is 0 and one run per case is enough from here. If any case differs, run every case three times, for this prompt and for each change. Compare average passes per run. The noise is then the gap between the best and the worst run, and at least one pass.

## 4. Find the cause

Group the fails by cause, not by case: no limit on format, a line with two readings, missing source material, the wrong model, a line that fails the hostile read. Point to the line. Start with the biggest group.

## 5. Try two or three changes

Each a different idea, on the same cases:

- **the smallest edit** that addresses the cause,
- **another structure** for the same content,
- **examples** aimed at the cause.

## 6. Choose, then test the held-back case

The winner has the most passes and leads the old prompt by more than the noise. If none does, say **"no measurable difference"**, keep the old prompt, and add that a smaller gain needs more cases. In a tie the shorter prompt wins.

Then run the winner and the old prompt once each on the held-back case. If only the winner fails, it is **overfit**: say so and keep the old prompt. If both fail, say that too. Do not tune on the held-back case.

One line per round:

```
Round N — cause: ... · smallest edit 4/5 · structure 5/5 · examples 3/5 · winner: structure · held back: pass
```

## 7. When to stop

At the first of these: everything passes · a round gains no more than the noise · a change repairs one case and breaks another, twice in a row · the winner fails the held-back case · the budget is used up.

## 8. What to hand over

The winning prompt with its `Changed` lines, then:

```
**Measured**  N/M → P/M passed (R runs per case; held back: pass or fail)
```

Then the rounds, why you stopped, and that a handful of cases shows a direction and no proof.

## Letting a tool do it

If your tool has its own way to test prompts, name that first (in Claude Code: `/claude-api build-eval`, `/claude-api hillclimb` and, for an old prompt in a repo, `/claude-api prompt-audit`). Otherwise promptfoo runs cases with checks, and GEPA with DSPy searches for better wording. Follow the tool's own guide. Do not install or start one unasked.
