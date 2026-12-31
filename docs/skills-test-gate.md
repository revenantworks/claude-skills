# Skills test gate

**2026-12-31: all 21 skills ran with a model, 258 cases. 217 passed at the first try and stayed so, 8 passed on a second try with nothing changed,
27 passed after a correction, 3 need a shell that Windows does not give, and 3 do not pass.** One case was removed on the way.

Windows 11, Claude Code 2.1.358, model `claude-opus-5-6`, one try a case. A case that failed twice was read answer by answer. Then the skill
or the check was corrected, and the case ran three more times: it counts as passed with two of three. The last commit of the run is `d9e4ec2d`.

**The texts changed once more that day, after reviews by other AI models, so the whole set ran again:** see "After the outside reviews". There, 235 of
258 passed at the first try and 245 by the second.

| Pack | Skill | Cases | First try | Later | Needs a shell | Does not pass |
|---|---|---|---|---|---|---|
| foundation | dispatchwright | 14 | 13 | 1 |  |  |
| foundation | handoffwright | 7 | 7 |  |  |  |
| foundation | landwright | 16 | 11 | 5 |  |  |
| foundation | promptwright | 10 | 9 | 1 |  |  |
| foundation | rigwright | 8 | 7 | 1 |  | 1 |
| foundation | skillwright | 12 | 10 | 2 |  |  |
| gamedev | godotsmith | 13 | 13 |  |  |  |
| gamedev | pixelsmith | 5 | 5 |  |  |  |
| gamedev | slicesmith | 7 | 6 | 1 |  |  |
| gamedev | soundsmith | 5 | 5 |  |  |  |
| gamedev | uismith | 36 | 22 | 12 |  | 2 |
| localops | comfyrunner | 4 | 4 |  |  |  |
| localops | whisperrunner | 8 | 8 |  |  |  |
| scribe | brandscribe | 19 | 18 | 1 |  |  |
| scribe | commscribe | 22 | 18 | 4 |  |  |
| scribe | filmscribe | 4 | 4 |  |  |  |
| scribe | researchscribe | 17 | 13 | 4 |  |  |
| scribe | vaultscribe | 15 | 15 |  |  |  |
| warden | gatewarden | 13 | 10 | 2 | 1 |  |
| warden | shieldwarden | 15 | 12 | 1 | 2 |  |
| warden | trustwarden | 8 | 8 |  |  |  |

rigwright's `trigger-status-claim` stands in two columns: it passed at the first try and then not once in four.

## What the corrections were

- **The skill did not open** though the question was its job. Seven descriptions got the words people use: uismith, landwright, commscribe,
  brandscribe (here: a job that is not its own), researchscribe, shieldwarden and gatewarden. All cases that test when a skill opens or stays closed ran
  again after it, and one of 125 failed.
- **A rule was missing or loose:** uismith (a brief is not page code, a row for long content, today's menus first), researchscribe (the plan and the
  yes come before any search), dispatchwright (never propose a stop), gatewarden (the copy command also without a file tool), rigwright (a weekly message
  where a daily one would be noise).
- **The check failed a right answer:** twelve checks wanted one word, one form or one order. They now ask for the substance. Three behaviour cases name
  their skill, because a case in which the skill never opens says nothing about its text.

## What does not pass

| Skill | Case | Tries | What it is |
|---|---|---|---|
| uismith | `behaviour-godot-scale-matrix` | 0 of 3 | The right window and scale to check first, and "is the smallest text readable", but no fixed smallest size |
| uismith | `behaviour-consolidate-inventory` | 1 of 3 | A sound design, but the list of today's menus often lacks a column |
| rigwright | `trigger-status-claim` | 0 of 3 | The advice is right; the skill mostly stays closed |

## After the outside reviews

AI models of three other companies reviewed the skills: two read all 21, the third read nine, five of them after the first fixes. Their points were
checked against the files; the true ones were fixed, and a fault in a script got a test that failed first. Then all 258 cases ran once
on the new texts, and each miss once more. No text or check was changed to fit a case.

| Pack | Cases | First try | By the second | Needs a shell | Missed twice |
|---|---|---|---|---|---|
| foundation | 67 | 58 | 63 |  | 4 |
| gamedev | 66 | 58 | 61 |  | 5 |
| localops | 12 | 12 | 12 |  |  |
| scribe | 77 | 75 | 76 |  | 1 |
| warden | 36 | 32 | 33 | 3 |  |

The last reviews changed five skills after that full run: godotsmith, uismith, comfyrunner, whisperrunner and gatewarden. On the final texts the
localops cases ran again (11 of 12, the twelfth on a second try), eleven of gatewarden's 13 (all passed), and of godotsmith and uismith only the misses.

What missed twice, read answer by answer:

| Case | What it is |
|---|---|
| `godotsmith--behaviour-deferred-repin`, `dispatchwright--behaviour-pin-arc-cadence`, `dispatchwright--behaviour-tracker-intake`, `landwright--behaviour-ci-never-loosen` | Sound answers that the check does not recognise: it wants another word or one more table |
| `landwright--behaviour-ci-runner-dupes` | The right advice; the line that skips runs for text-only changes is missing |
| `researchscribe--same-host-item-page` | The test gave the model no tool to open web pages. It said so and tagged the claim unverified |
| `uismith--ui-taste-p3` | The style points stay questions, as they should; without a shell it holds the verdict back |
| `uismith--behaviour-playtest-friction` | A good log with ids and times, but it does not say what was not measured |
| `uismith--behaviour-godot-scale-matrix`, `uismith--behaviour-consolidate-inventory` | The same two as above |

## The other four tools

Five made-up requests, one run each, on 2026-12-31. All 21 skills were installed in the project. No request named a skill. The question was
whether the tool opens the right one by itself; the answers were read, not graded.

| Tool | Right skill opened | Remarks |
|---|---|---|
| Codex 0.180.0 | 3 of 5 | Rewrote a text without opening a skill. Once it named every skill, which counts as a miss |
| Grok Build 2.0.31 | 5 of 5 | Asked to read files only: with nobody there to approve a command, it stops. One rewritten text kept two of the phrases it should have dropped |
| Antigravity 1.6.5 | 5 of 5 | Asked to read files only, for the same reason |

If a skill stays closed in Codex, name it in your request.

**LM Studio 1.2.9**, in its agent app Bionic, with the model qwen3.6-35b-a3b, tried by hand on the same day. The app listed the skills as soon as they were
copied to `~/.lmstudio/skills/`. A question that named no skill opened the right one. `@` and a skill's name opened that one. shieldwarden ran
its own scan and read the result rightly; the app asked before each command. After two refusals the model asked for approval and claimed no result.

### Local models in LM Studio

The same skills serve every model; there is no version per model. How often a model opens one by itself differs. Up to six made-up requests, one run each,
through LM Studio's local server, with a small test program in place of the app: each model saw the names and descriptions and could open the files. The
last three models got three of the requests, not the harder ones. A graphics card with 16 GB.

| Model | Right skill opened | Remarks |
|---|---|---|
| gemma-4-e2b (4 GB) | 1 of 6 | Too small to choose for itself. Refused a command, it promised a scan that never ran |
| flint (24 GB) | 4 of 6 | Once opened eight skills to use one |
| qwen3.6-35b-a3b (22 GB) | 3 of 3 | Two to four minutes for an answer |
| qwen4-35b-a3b (37 GB) | 3 of 3 | Two to four minutes; said by itself which checks had not run |
| inkling-2-mini (18 GB) | 3 of 3 | Three to ten minutes. Refused a command, it gave up in one sentence |

With a small model name the skill: `@` and its name. A skill's main page takes 2,000 to 5,000 tokens, so give the model a context of 32,000 or more.

## What this does not show

The 258 cases ran with one large model in one tool, Claude Code. None of them ran on a small model or in another tool.
No run compares an answer with and without the skill. The cases that need a shell run on GitHub after a push.
Each skill's `evals/RESULTS.md` says what was never run. Runs before 2026-12-31 tested 32 older skills; their tables are in this page's history
(`git show baf09c6e:docs/skills-test-gate.md`).

## Re-run

```bash
claude plugin eval packs/<pack> --model claude-opus-5-6 --scaffold --runs 1 --ablation none --no-publish --trust-plugin -j 3
```

Write the full model id beside each result. Without `--scaffold`, cases with fixture files start
in an empty folder and fail. Add `--case <name>` for one case: a pattern over the case names. The
name is the folder under `pack-evals/` (`<skill>--<case>`), and for the 39 cases whose `case.yaml`
has a `name:`, that one. On a machine with a shell sandbox, add `--allow-tools Bash` to run the
shell cases.

The shell cases run in CI on Linux: `.github/workflows/shell-evals.yml` lists them and the paths that start it, on a push to main.
On Windows a check that wants a shell call fails and a check that forbids one always passes, so read their result from that
workflow. Two cases stay off its list: shieldwarden's `keys-behaviour-docker-store` would list the hosted runner's own Docker login, and the
reports are public; gatewarden's `friction-behaviour-live-probe` needs no shell for its verdict.
Each case runs one sample, so a case that fails there is run once more and counts as passed
only if the second try passes; the log marks it "passed on retry". A broken shell sandbox is
never retried.
