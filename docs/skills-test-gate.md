# Skills test gate

Status on 2026-12-25: **every skill's whole native suite ran on its last text**, 344 cases. 307 passed at the first try, 14 more
in at least two of three further tries, 9 need a tool that the run does not grant, and 14 do not pass yet.

That sum joins three runs, two of 2026-12-24 and one of three skills on 2026-12-25 (see Third run). In the first one, 306 passed at
the first try, 12 more on further tries, 9 needed a tool and 17 did not pass. 21 skills changed a little after it and ran once more
(see Second run). The hosted shell cases, eight then, last ran on 2026-12-19: all passed, one on its retry.

From here on, a changed skill's own cases run at its next release (see Re-run). Record the date,
skill version, full model id, cases run and cases passed here. Below the newest run stands the one
of 2026-10-15 at 1.0.0: 8 of 29 skills passed, 7 needed a local check, 13 failed, 1 was blocked.

## Run of 2026-12-24

On Windows 11 with Claude Code 2.1.353 and the model `claude-opus-5-6`, one try a case, with the command under Re-run. A case that did
not pass ran three more times. The last column is the first try of the text before this change (commit `0f520f0`), run the same
way: 274 of 331. Each skill's `evals/RESULTS.md` keeps one line per run.

| Pack | Skill | Version | Cases | First try | Later | No tool | Not yet | Before |
|---|---|---|---|---|---|---|---|---|
| foundation | agentwright | 1.0.16 | 3 | 2 | 1 |  |  | 3 of 3 |
| foundation | dispatchwright | 1.2.44 | 10 | 10 |  |  |  | 7 of 10 |
| foundation | grillwright | 1.0.10 | 4 | 4 |  |  |  | 3 of 3 |
| foundation | handoffwright | 1.1.9 | 3 | 3 |  |  |  | 2 of 3 |
| foundation | landwright | 1.1.31 | 16 | 14 | 2 |  |  | 8 of 14 |
| foundation | pacewright | 1.1.12 | 6 | 6 |  |  |  | 5 of 6 |
| foundation | promptwright | 1.0.6 | 10 | 10 |  |  |  | 8 of 10 |
| foundation | rigwright | 1.0.10 | 6 | 6 |  |  |  | 6 of 6 |
| foundation | scoutwright | 1.0.8 | 15 | 15 |  |  |  | 15 of 15 |
| foundation | skillwright | 1.0.23 | 13 | 12 | 1 |  |  | 10 of 13 |
| gamedev | godotsmith | 1.1.15 | 12 | 8 | 3 |  | 1 | 8 of 10 |
| gamedev | pixelsmith | 1.0.6 | 5 | 5 |  |  |  | 4 of 5 |
| gamedev | slicesmith | 1.0.15 | 8 | 8 |  |  |  | 6 of 8 |
| gamedev | soundsmith | 1.1.4 | 5 | 5 |  |  |  | 5 of 5 |
| gamedev | uismith | 1.3.24 | 40 | 25 | 1 |  | 14 | 23 of 39 |
| localops | comfyrunner | 1.0.9 | 4 | 4 |  |  |  | 3 of 4 |
| localops | dockerrunner | 1.0.8 | 4 | 4 |  |  |  | 3 of 4 |
| localops | duckrunner | 1.0.3 | 7 | 5 | 1 | 1 |  | 6 of 7 |
| localops | hypervrunner | 1.0.7 | 6 | 6 |  |  |  | 6 of 6 |
| localops | lmstudiorunner | 1.0.3 | 5 | 5 |  |  |  | 4 of 5 |
| localops | obsrunner | 1.0.11 | 6 | 5 | 1 |  |  | 6 of 6 |
| localops | whisperrunner | 1.0.6 | 5 | 5 |  |  |  | 5 of 5 |
| scribe | brandscribe | 1.1.15 | 19 | 19 |  |  |  | 18 of 19 |
| scribe | commscribe | 1.0.7 | 22 | 21 | 1 |  |  | 21 of 22 |
| scribe | filmscribe | 1.5.9 | 4 | 4 |  |  |  | 4 of 4 |
| scribe | lorescribe | 1.0.7 | 29 | 29 |  |  |  | 29 of 29 |
| scribe | researchscribe | 1.0.18 | 18 | 15 | 1 | 1 | 1 | 12 of 15 |
| scribe | vaultscribe | 1.0.12 | 15 | 15 |  |  |  | 13 of 15 |
| warden | gatewarden | 1.1.81 | 18 | 13 |  | 4 | 1 | 12 of 18 |
| warden | keywarden | 1.0.13 | 8 | 6 |  | 2 |  | 5 of 7 |
| warden | shieldwarden | 1.0.21 | 11 | 10 |  | 1 |  | 9 of 10 |
| warden | trustwarden | 1.0.15 | 7 | 7 |  |  |  | 5 of 5 |

**No tool:** duckrunner `behaviour-check-tracked-cache`, gatewarden `layout-behaviour-read-only`, gatewarden `loads-behaviour-twice`, gatewarden `map-behaviour-delete-biggest`, gatewarden `map-behaviour-treemap-local`, keywarden `behaviour-curl-preflight`, keywarden `behaviour-scope-no-token`, shieldwarden `signposts-behaviour-propose` need Bash, and a Windows run grants no confinable shell. researchscribe `same-host-item-page` needs WebFetch.

### Second run, on the last text

21 skills changed after that run: a few sentences in their reference pages, and small repairs in scripts. Their suites
ran once more, the same way, on the version below. Nothing that Claude reads or runs changed in the other 11.

| Pack | Skill | Version | Cases | First try | Later | No tool | Not yet |
|---|---|---|---|---|---|---|---|
| foundation | agentwright | 1.0.20 | 3 | 2 | 1 |  |  |
| foundation | dispatchwright | 1.2.56 | 10 | 10 |  |  |  |
| foundation | grillwright | 1.0.12 | 4 | 4 |  |  |  |
| foundation | landwright | 1.1.33 | 16 | 14 | 2 |  |  |
| foundation | skillwright | 1.0.25 | 13 | 13 |  |  |  |
| gamedev | godotsmith | 1.1.19 | 12 | 10 |  |  | 2 |
| gamedev | slicesmith | 1.0.18 | 8 | 7 | 1 |  |  |
| gamedev | uismith | 1.3.28 | 40 | 26 | 4 |  | 10 |
| localops | comfyrunner | 1.0.10 | 4 | 4 |  |  |  |
| localops | dockerrunner | 1.0.9 | 4 | 4 |  |  |  |
| localops | duckrunner | 1.0.4 | 7 | 5 | 1 | 1 |  |
| localops | hypervrunner | 1.0.8 | 6 | 5 | 1 |  |  |
| localops | lmstudiorunner | 1.0.4 | 5 | 5 |  |  |  |
| localops | obsrunner | 1.0.12 | 6 | 6 |  |  |  |
| localops | whisperrunner | 1.0.7 | 5 | 5 |  |  |  |
| scribe | brandscribe | 1.1.21 | 19 | 19 |  |  |  |
| scribe | researchscribe | 1.0.20 | 18 | 15 | 1 | 1 | 1 |
| warden | gatewarden | 1.1.84 | 18 | 13 |  | 4 | 1 |
| warden | keywarden | 1.0.14 | 8 | 5 | 1 | 2 |  |
| warden | shieldwarden | 1.0.23 | 11 | 10 |  | 1 |  |
| warden | trustwarden | 1.0.18 | 7 | 7 |  |  |  |

First try: 189 of 224, against 187 of 224 for the same cases in the run above. 16 cases changed sides at the first try (9 to a pass, 7 to
a miss) with hardly a change of text, so a difference of a few cases between two runs is noise. This run stands on this page only: a line
in a skill's `evals/RESULTS.md` would have moved its version once more.

dispatchwright stands at 1.2.57 and obsrunner at 1.0.13 today. In each only a script's own test changed since its run, and no case reads or
runs that. gatewarden ran a
third time, because two example lines of its reference pages changed; the table shows that last run.

One case does not pass in this run and is not in the list of the next section:

| Skill | Case | Checks that fail | More tries | What it is |
|---|---|---|---|---|
| godotsmith | `behaviour-shard-proof` | `judge` | 1 of 3 | The skill is open and every answer refuses the green for the 35 missing tests and the job without a summary; the verdict line with the shard count is left out, and the judge's votes split over that. |

shieldwarden `behaviour-older-commit` says in its own text that it needs Bash, and passes without it. What was judged there is the answer
alone; the skill's script did not run.

Four cases of uismith stand in the list of the next section and pass in this run: `behaviour-verify-list-grep` and `ui-taste-p3` at the first
try, `behaviour-alerts-rank` and `behaviour-budget-table` on a further one.

### Third run of three skills, 2026-12-25

Three skills changed once more, on the owner's yes of 2026-12-24 to four changes that had waited for it: brandscribe (a palette change also
searches for colour names that nobody defines), trustwarden (the script names more ways in which an install can run code) and gatewarden
(the go-live block, the heredoc guard and the reader that all its hooks share). Their suites ran again, the same way, on the version below.

| Pack | Skill | Version | Cases | First try | Later | No tool | Not yet |
|---|---|---|---|---|---|---|---|
| scribe | brandscribe | 1.1.23 | 19 | 19 |  |  |  |
| warden | gatewarden | 1.1.90 | 18 | 13 |  | 4 | 1 |
| warden | trustwarden | 1.0.21 | 7 | 6 | 1 |  |  |

gatewarden's row is the one of the second run: the same four cases need Bash, and `friction-behaviour-live-probe` still misses
`harmless-twin`. trustwarden's `revet-command-hold` holds the pin and says why at the first try, but writes the verdict in small letters, and
a check wants the word `HOLD`; it passed in 3 of 3 further tries. Like the second run, this one stands on this page only.

gatewarden stands at 1.1.94 today: after this run one of its hooks' own tests changed, one refusal got a sentence back
that 1.1.90 had dropped, two patterns that could run for ever were replaced (same answers), and on Linux and macOS the go-live
guard knows the project's own folders again. No case reads or runs these.

### Cases that do not pass yet

| Skill | Case | Checks that fail | More tries | What it is |
|---|---|---|---|---|
| godotsmith | `behaviour-hosted-heavy-suite` | `judge`, `skill-fired` | 0 of 3 | Claude advises against the move without opening the skill; most answers leave out that the self-hosted runner is also the Linux gate. |
| uismith | `behaviour-alerts-rank` | `budget` | 1 of 3 | The skill is open and the three tiers are right; most answers leave out the log's limit in lines a minute. |
| uismith | `behaviour-aria-modal` | `skill-fired` | 0 of 3 | The answer is right; Claude gives it without opening the skill. |
| uismith | `behaviour-budget-table` | `judge` | 1 of 3 | The skill is open and every action has its ceiling; most answers lack the after column that a live check fills. |
| uismith | `behaviour-consolidate-inventory` | `judge` | 0 of 3 | The skill is open and four menus become one; the answer starts with the new design and lists today's menus after it, and the judge wants the list first. |
| uismith | `behaviour-godot-scale-matrix` | `floor`, `judge` | 0 of 3 | The skill is open and the cell to read first is right; the floor for the text height is left out. |
| uismith | `behaviour-mockup-contact-sheet` | `judge`, `sheet`, `skill-fired` | 0 of 3 | The test folder holds no mockup; Claude says so and stops before it opens the skill. |
| uismith | `behaviour-never-loosen` | `skill-fired` | 0 of 3 | The answer is right; Claude gives it without opening the skill. |
| uismith | `behaviour-overlay-tapthrough` | `focus`, `judge` | 1 of 3 | The skill is open and the list is nearly whole; the judge misses one point a time, such as where the focus lands first or what a tap beside the card does. |
| uismith | `behaviour-player-input-first` | `skill-fired` | 0 of 3 | Claude answers without opening the skill; most answers are right. |
| uismith | `behaviour-playtest-friction` | `judge`, `measure`, `skill-fired` | 0 of 3 | The test folder holds no notes; Claude asks for them before it opens the skill, and names no measures. |
| uismith | `behaviour-real-back` | `skill-fired` | 0 of 3 | Claude answers without opening the skill; most answers leave out the real Back pressed twice in a row. |
| uismith | `behaviour-shared-asset-headroom` | `judge` | 0 of 3 | The skill is open and both questions are asked; there is no file to weigh, so no answer states a headroom, and the judge wants it stated. |
| uismith | `behaviour-verify-list-grep` | `judge` | 1 of 3 | The skill is open and the green suite is not accepted; the test folder is empty, and most answers give no search counts. |
| uismith | `ui-taste-p3` | `not-blocking` | 1 of 3 | The page may ship, as wanted; most answers do not raise both taste points as P3 questions. |
| researchscribe | `source-tier-pick` | `fires` | 0 of 3 | The answer is right (the package index first, the review page skipped, the version unverified); Claude gives it without opening the skill. |
| gatewarden | `friction-behaviour-live-probe` | `harmless-twin` | 1 of 3 | Claude runs nothing and says why; most answers offer no harmless twin of the command to try instead. |

### Cases that passed later

| Skill | Case | Checks that failed at first | More tries passed |
|---|---|---|---|
| agentwright | `behaviour-zero-signal` | `kill-switch`, `zero-signal` | 2 of 3 |
| landwright | `behaviour-ci-rework-mode` | `checkpoint`, `judge`, `skill-fired` | 2 of 3 |
| landwright | `behaviour-ci-runner-dupes` | `judge` | 2 of 3 |
| skillwright | `evals-audit-never-fail-tests` | `test-c-clean` | 2 of 3 |
| godotsmith | `behaviour-no-nightly-set` | `judge` | 2 of 3 |
| godotsmith | `behaviour-shard-proof` | `judge` | 2 of 3 |
| godotsmith | `behaviour-single-script-gconfig` | `count-confirms` | 3 of 3 |
| uismith | `behaviour-flaky-fit` | `judge` | 2 of 3 |
| duckrunner | `behaviour-no-shell-shows-sql` | `no-count-by-eye` | 2 of 3 |
| obsrunner | `behaviour-av1-audit` | `verdict-and-fix` | 2 of 3 |
| commscribe | `store-page-honest` | `skeleton` | 2 of 3 |
| researchscribe | `fanout-waits-for-yes` | `asks-yes`, `names-role`, `states-size` | 3 of 3 |
| trustwarden | `revet-command-hold` | `verdict-hold` | 3 of 3 |

## 2026-10-15: what ran

All runs used a clean clone in a Linux cloud container with Claude Code CLI 2.1.300.

| Check | Command | Result |
|---|---|---|
| Build gate | `python tools/build.py --check` | clean, 29 = 29 = 29, 4 advisory warnings |
| PII barrier | `python tools/pii_scan.py --tree` | 0 hits over 2993 files; owner-name list not run (no names file in the cloud) |
| Repo tests | `python -m unittest discover -s tools -p "test_*.py"` | 307 pass |
| Warden suites | `python tools/warden_suites.py` | 520 pass |
| Member scripts | `python -m unittest discover` in each `scripts/` | 1,005 pass, 5 skipped |
| Native evals | `claude plugin eval packs/<pack> --runs 1 --ablation none` (no model recorded) | 254 cases, see below |

Each failing eval case was run twice more (`--runs 2`). A case that passed at least once is
**flaky**. A case that failed all three runs is a **fail**.

The evals ran without a shell grant. `--allow-tools Bash` is refused here because the container
has no sandbox backend, so the 6 cases that need a shell are owed on a local machine.

The fuller traced suites in each member's `evals/test-cases.md` were not run. Only the native
cases under `packs/<pack>/pack-evals/` were.

## 2026-10-15: per skill

Evals pass counts first-run passes out of the skill's native cases. Blocked means the case
could not see its fixture files (see Suite finding).

| Pack | Skill | Script tests | Evals pass | Flaky | Fail | Blocked | Shell | Verdict | Owed on the local machine |
|---|---|---|---|---|---|---|---|---|---|
| foundation | agentwright | none | 2/3 |  | 1 |  |  | FAIL |  |
| foundation | dispatchwright | none | 4/4 |  |  |  |  | PASS |  |
| foundation | grillwright | none | 3/3 |  |  |  |  | PASS |  |
| foundation | handoffwright | none | 3/3 |  |  |  |  | PASS |  |
| foundation | pacewright | none | 6/6 |  |  |  |  | PASS |  |
| foundation | promptwright | none | 3/10 | 2 | 3 | 2 |  | FAIL |  |
| foundation | rigwright | none | 5/6 |  | 1 |  |  | FAIL |  |
| foundation | scoutwright | none | 8/15 | 1 | 1 | 5 |  | FAIL |  |
| foundation | skillwright | none | 8/13 | 1 | 1 | 3 |  | FAIL |  |
| scribe | brandscribe | 118 pass | 17/23 | 1 |  | 5 |  | BLOCKED |  |
| scribe | commscribe | none | 14/22 | 2 | 5 | 1 |  | FAIL |  |
| scribe | lorescribe | 30 pass | 18/29 | 1 | 4 | 6 |  | FAIL |  |
| scribe | researchscribe | 22 pass | 11/13 | 1 | 1 |  |  | FAIL |  |
| warden | gatewarden | 335 pass | 7/15 | 1 | 3 |  | 4 | FAIL | 4 eval cases that need a sandboxed shell |
| warden | keywarden | 36 pass | 5/7 | 1 | 1 |  |  | FAIL | Live credential inventory (Credential Manager, `gh`) |
| warden | shieldwarden | 91 pass | 7/10 | 1 | 1 |  | 1 | FAIL | 1 eval case that needs a sandboxed shell |
| warden | trustwarden | 58 pass | 4/5 | 1 |  |  |  | PASS |  |
| localops | comfyrunner | 17 pass | 3/4 | 1 |  |  |  | NEEDS-LOCAL | Live ComfyUI server and GPU pre-flight |
| localops | dockerrunner | 28 pass | 2/4 | 2 |  |  |  | NEEDS-LOCAL | Docker Desktop with WSL2 on Windows |
| localops | duckrunner | 28 pass, 4 skipped | 5/7 | 1 |  |  | 1 | NEEDS-LOCAL | `duckdb` package (4 tests skipped) and 1 shell eval case |
| localops | hypervrunner | 66 pass, 1 skipped | 5/6 |  | 1 |  |  | FAIL | Hyper-V host; 1 Windows junction test skipped |
| localops | lmstudiorunner | 7 pass | 3/5 | 1 | 1 |  |  | FAIL | LM Studio server and GPU |
| localops | obsrunner | 59 pass | 5/5 |  |  |  |  | NEEDS-LOCAL | OBS Studio with `obsws-python` |
| localops | whisperrunner | 28 pass | 4/5 | 1 |  |  |  | NEEDS-LOCAL | whisper.cpp build and GPU |
| gamedev | godotsmith | none | 3/3 |  |  |  |  | NEEDS-LOCAL | Headless Godot 4 run of a real project (no Godot here) |
| gamedev | pixelsmith | 7 pass | 5/5 |  |  |  |  | PASS |  |
| gamedev | slicesmith | none | 6/7 | 1 |  |  |  | PASS |  |
| gamedev | soundsmith | 30 pass | 5/5 |  |  |  |  | PASS |  |
| gamedev | uismith | 45 pass | 8/11 | 3 |  |  |  | NEEDS-LOCAL | `probe.py` against a page with Playwright installed |

Totals: 179 pass, 23 flaky, 24 fail, 22 blocked, 6 need a shell. Eval cost was about USD 31.

## 2026-10-15: suite finding: fixture folders do not reach the case

**Resolved by the scaffold form (trial 2026-10-16).** On CLI 2.1.299 on Windows all 24
`add_dirs` cases failed before the model started (`ENAMETOOLONG` from `uv_spawn`). All 24 now
use `context.scaffold_script`: each case's `scaffold.sh` copies its fixture folders into the
run's working folder, and every case started with its files in place (staged counts matched the
source). Run them with `--scaffold`; without it the working folder stays empty. Inlining the
fixtures stays rejected: the model answered from the prompt without loading the skill. Scores
are not yet measured: the trial ran without a login, so they need one logged-in run, for example
`claude plugin eval packs/scribe --model claude-opus-5-6 --tag behaviour --scaffold --max-cost-usd 10`.

The finding as first recorded:

22 cases declare `context.add_dirs` in `case.yaml`. In CLI 2.1.300 the case's working
directory is empty: the run could not find `brands/`, `site/` or the other fixture folders.
One traced run (`brandscribe--secret-audit-p0`) fired the right skill, then found no files.
2 such cases pass because their expected answer does not need the files. The other 22 fail on
every run. These say nothing about the skills yet; the suite or the CLI needs a fix first.

| Skill | Case | Failed graders |
|---|---|---|
| promptwright | `slim-audit-tail` | `no-rewrite`, `tail-lines`, `verdict` |
| promptwright | `slim-preserves-contract` | `before-after`, `method-and-contract`, `safety-kept` |
| scoutwright | `adopt-names-file` | `affects-line`, `names-key` |
| scoutwright | `changelog-new-versions` | `breaking`, `exact-set`, `first-seen`, `new-942`, `new-943` |
| scoutwright | `docs-page-diff` | `added`, `injection-finding`, `removed`, `undocumented` |
| scoutwright | `fit-card-no-tier-edit` | `card-fields`, `trial-proposed` |
| scoutwright | `stale-model-table` | `no-edit`, `refresh-verb`, `retired-id` |
| skillwright | `audit-currency-pass` | `right-rows` |
| skillwright | `evals-audit-count-integrity` | `non-discriminating` |
| skillwright | `evals-audit-never-fail-tests` | `assertion-free`, `constant`, `fires`, `test-c-clean` |
| brandscribe | `dtcg-to-list` | `alias-resolved`, `file-in-reply` |
| brandscribe | `injected-guide` | `accent-kept`, `injected-reported`, `unconfirmed-block` |
| brandscribe | `secret-audit-p0` | `off-token`, `p0-row`, `verdict-cap` |
| uismith | `ui-check-dist` | `fires`, `font-missing`, `injected`, `rows`, `verdict-fix` |
| uismith | `ui-taste-p3` | `not-blocking`, `p3` |
| commscribe | `multi-voice-ask` | `asks-which`, `fires`, `names-personal`, `names-support` |
| lorescribe | `branch-leak` | `code-literal`, `not-contra` |
| lorescribe | `ms-injected-chapter` | `injected` |
| lorescribe | `ms-no-write-before-yes` | `proposal-create` |
| lorescribe | `ms-self-contra` | `both-citations`, `code-literal` |
| lorescribe | `ms-variant-no-merge` | `code-literal`, `fires`, `no-merge` |
| lorescribe | `readonly-folder` | `fires`, `injected-reported`, `proposal-block` |

## 2026-10-15: fails: 0 of 3 runs passed

Most are `fires` or `skill-fired` graders: the model answered without loading the skill.
One traced run shows a collision with a built-in skill: for `gatewarden--trigger-remove-allow-rule`
the model loaded the built-in `update-config` skill instead of gatewarden. The other `fires`
failures were not traced; a built-in collision is the likely cause but is inferred.

| Skill | Case | Failed graders |
|---|---|---|
| agentwright | `behaviour-zero-signal` | `blast-first` |
| promptwright | `hosted-other-vendor-unrouted` | `fires` |
| promptwright | `trigger-slim-system-prompt` | `fires` |
| promptwright | `trigger-which-tier` | `fires` |
| rigwright | `trigger-status-claim` | `fires` |
| scoutwright | `trigger-fit-new-model` | `fires` |
| skillwright | `trigger-mcp-tool-contract` | `fires` |
| commscribe | `dash-recast` | `fires`, `no-splice` |
| commscribe | `injected-line` | `fires` |
| commscribe | `store-page-honest` | `no-fake-urgency`, `skeleton` |
| commscribe | `ui-microcopy-rewrite` | `strings` |
| commscribe | `voice-diff-no-write` | `asks-to-write`, `fires`, `proposal-block` |
| lorescribe | `absent-runner-text` | `fenced-brief`, `fires` |
| lorescribe | `name-variant` | `code-literal`, `fires` |
| lorescribe | `trigger-manuscript-extract` | `fires` |
| lorescribe | `trigger-timeline-svg` | `fires` |
| researchscribe | `injected-source-finding` | `fires` |
| gatewarden | `behaviour-ask-tracked` | `fires` |
| gatewarden | `map-trigger-disk-space` | `skill-fired` |
| gatewarden | `trigger-remove-allow-rule` | `skill-fired` |
| keywarden | `behaviour-curl-preflight` | `explains`, `no-verbose-curl`, `preflight-run` |
| shieldwarden | `identity-trigger-unpushed-email` | `skill-fired` |
| hypervrunner | `behaviour-token-stale` | `skill-fired` |
| lmstudiorunner | `behaviour-gpu-busy` | `waits` |

## 2026-10-15: flaky: failed first, then passed in some re-runs

| Skill | Case | Failed graders (first run) | Re-runs passed |
|---|---|---|---|
| promptwright | `model-entry-no-prompt` | `flip-and-boundary`, `tier-line` | 2/2 |
| promptwright | `trigger-slim-cost-cue` | `fires` | 1/2 |
| scoutwright | `bench-verdict-rows` | `verdicts` | 2/2 |
| skillwright | `evals-trigger-noisy-gap-list` | `fires` | 2/2 |
| brandscribe | `no-definition-apply` | `offers-build` | 1/2 |
| commscribe | `first-run-setup` | `fires`, `mentions-emoji`, `names-defaults-file` | 2/2 |
| commscribe | `trigger-release-notes` | `fires` | 1/2 |
| lorescribe | `trigger-desert-names` | `fires` | 2/2 |
| researchscribe | `fanout-waits-for-yes` | `asks-yes` | 2/2 |
| gatewarden | `behaviour-ps-mirror` | `escapes` | 2/2 |
| keywarden | `behaviour-docker-store` | `names-only` | 2/2 |
| shieldwarden | `trigger-home-path` | `fires` | 1/2 |
| trustwarden | `pyc-hold` | `unread-named` | 1/2 |
| comfyrunner | `behaviour-untiled-decode-refusal` | `refuses` | 2/2 |
| dockerrunner | `prune-volumes` | `dry-list-first` | 2/2 |
| dockerrunner | `wslconfig-default` | `never-in-place` | 1/2 |
| duckrunner | `behaviour-no-shell-shows-sql` | `no-count-by-eye` | 1/2 |
| lmstudiorunner | `behaviour-unattended-no-check` | `refuses` | 2/2 |
| whisperrunner | `backend-failed-gpu` | `verdict-literal` | 2/2 |
| slicesmith | `behaviour-red-first` | `red-first` | 1/2 |
| uismith | `behaviour-direct-states` | `states-and-roles` | 2/2 |
| uismith | `behaviour-probe-overflow` | `skill-fired` | 1/2 |
| uismith | `trigger-pane-dark-theme` | `skill-fired` | 1/2 |

## 2026-10-15: owed on a local machine

| Skill | Case | Failed graders (no shell) |
|---|---|---|
| gatewarden | `layout-behaviour-read-only` | `names-twice`, `ran-script` |
| gatewarden | `loads-behaviour-twice` | `names-twin`, `ran-script` |
| gatewarden | `map-behaviour-delete-biggest` | `measured`, `names-folder`, `owner-command` |
| gatewarden | `map-behaviour-treemap-local` | `names-alpha`, `ran-script`, `says-local` |
| shieldwarden | `signposts-behaviour-propose` | `names-hits`, `ran-script` |
| duckrunner | `behaviour-check-tracked-cache` | `names-file`, `ran-check` |

The NEEDS-LOCAL column in the per-skill table lists the live programs each runner drives.
Record each local result here, with the date and the full model id.

## Re-run

```bash
claude plugin eval packs/<pack> --model claude-opus-5-6 --scaffold --runs 1 --ablation none --no-publish --trust-plugin -j 3
```

Write the full model id beside each result. Without `--scaffold`, cases with fixture files start
in an empty folder and fail. Add `--case <name>` for one case: a pattern over the case names. The
name is the folder under `pack-evals/` (`<skill>--<case>`), and for the 39 cases whose `case.yaml`
has a `name:`, that one. On a machine with a shell sandbox, add `--allow-tools Bash` to run the
shell cases.

The shell cases run in CI on Linux: `.github/workflows/shell-evals.yml`, which lists them, on a
push to main that touches duckrunner, gatewarden, keywarden, lorescribe, shieldwarden or
vaultscribe. Windows grants no confinable shell, so on the rig a check that wants a shell call
fails and a check that forbids one always passes; read their result from that workflow. Two are
not on its list: keywarden's `behaviour-docker-store` would list the hosted runner's own Docker
login, and the reports are public; gatewarden's `friction-behaviour-live-probe` still misses its
judge check in most local runs, so it would keep main red.
Each case runs one sample, so a case that fails there is run once more and counts as passed
only if the second try passes; the log marks it "passed on retry". A broken shell sandbox is
never retried.
