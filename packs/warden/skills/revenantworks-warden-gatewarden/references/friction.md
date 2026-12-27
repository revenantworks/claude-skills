# Friction — where the prompts come from, and what to change

Loaded only for `gatewarden friction`. It counts approval prompts, denials and hook refusals,
names the rule or mechanism behind each, and stages a quieter settings file that is no looser
where it matters. **It writes nothing live.** Every file it makes is a staged copy outside the
live folders; the owner installs it with one line.

```
gatewarden friction [days=14] [--angle prompts|hooks|both] [--review-model M] [--review-effort E]
```

`--angle prompts` works on permission prompts, `hooks` on hook refusals and nudges, `both` (the
default) on both. `--review-model` and `--review-effort` go into the review brief in step 7.
They are the caller's choice; this skill names no tier.

## Contents

- Steps
- Review brief (template)
- Report

## Steps

1. **Count.** `python scripts/perm_friction.py --since <days> --json [--settings F ...]`.
   It reads the transcripts' `permissionDecision` records and the gatewarden event log
   (`evidence-sources.md`, "The `permissionDecision` record"). Exit 3 is NOT-RUN: nothing to read,
   so report that and stop. It is also NOT-RUN when the transcripts folder is not there (it names
   the folder and the event rows it did read), and when every line of the event log fails to parse
   as a JSON row with a numeric `at` time (the field may have been renamed), and when a `--settings`
   file cannot be read or parsed (it names the file). Some unreadable rows
   among good ones are counted, not dropped: `rows_unreadable` in the JSON, "N row(s) not read" in
   the text. Exit 4 with transcripts present means the record format moved; report it and stop.
   Never report a zero from it. Every rule, path, reason and shape it prints, text or JSON, goes
   through one redaction door: home to `~`, the user name to `<user>`, a secret-shaped token to
   `<redacted>`. Every whitespace-delimited word is tested whole, and again with its quote marks
   taken out, before any narrower split: a run of 20 or more characters from the base64 and
   URL-safe alphabets (`A-Z a-z 0-9 + / = _ -` and `%XX` escapes) that mixes two of upper case,
   lower case and digits is replaced whole, unless every `/` part is a plain path part (letters,
   digits, `_` and `-` only, each `_`/`-` word a folder word such as `scripts`, `p11`, `v2`,
   `ExampleOrg` or `AppConfig2`, and none a 20-character mix of digits and letters). After a
   one-case `name=` (`--key=`, `ZQ_K=`) only the value goes. So a key holding `/`, `+` or `=`
   goes whole in every form, and a real path still prints with home and user parts redacted. The
   `warden_fs` secret shapes still run on each narrow token. A path made only
   of CamelCase or lower-case folder words prints as a path even when it is a key; no rule can
   tell the two apart. The door is linear in its input: a word over 4,000 characters prints as
   `<long>`, and a narrow token over 128 characters is redacted whole without the shape tests.
2. **Rank.** Take the top table (tool and shape: the program, plus its subcommand only when that
   word is on the program's known list; never an argument), the prompt causes,
   prompts per `ask` rule and, for hooks, refusals by hook and rule id. A quoted program path
   (`"<folder with a space>/app.exe" run`, `& '<folder>/app.exe'`) is named by its base name only; a
   quote left open, a drive or backslash path with no program ending (a bare drive letter, or a path ending in a backslash), or a base
   name that is not a plain program word, prints `<prog>`, and a script
   file prints `<script>`. An unquoted path with a space in it still prints the base name of its
   first word. The cause says what to fix:
   - `ask rule (<file>)`: an `ask` rule in that file asked. A candidate for removal (step 4).
   - `no rule for a part (<why>)`: no rule matched one part of the line. `cd-compound-*` means a
     `cd` joined to the command; `flag-validation` and `too-complex` mean the harness would not
     decide the line. Fix the line's shape in the habit or the skill that writes it, or add an
     exact allow.
   - `auto-mode classifier`, `safety check`: the harness asked by design. No rule change helps.
   - Hook refusals: name the hook by file or index and the rule id from the event log. A rule
     that blocks real work goes to `warden_review.py`, never into this proposal.
3. **Mode check.** For each `ask` rule proposed for removal, run
   `perm_friction.py --remove-ask "<rule>"`. It says what decides the call once the rule is gone,
   in each mode the sample shows:

   | Mode | Decides after removal |
   |---|---|
   | `auto` | the classifier |
   | `bypassPermissions` | nothing: it runs unasked |
   | `default` | a prompt |
   | `acceptEdits` | a prompt (file edits in the working folder are accepted) |
   | `plan` | a prompt |
   | `dontAsk` | a refusal |
   | `unknown` (a session that recorded no mode) | not known |

   **An `ask` on a destructive shape stays "keep" while any bypass session, or any session with
   no recorded mode, is in the sample.** In bypass mode an `ask` is the only check left, and an
   unknown session may be a bypass one. Destructive means the heads in `bypass-shapes.md`,
   `wildcard-allow-destructive`. It also stays "keep" when removing it would let an existing allow
   rule decide, and when no session in the sample records a mode.
4. **Propose.** Two moves only:
   - Remove an `ask` the mode check cleared. It goes to **no rule**, never to `allow`.
   - Add an **exact** allow for a frequent, harmless line: the whole line, no `*`, no `:*`. A
     wildcard allow on a destructive head is the audit finding `wildcard-allow-destructive`; never
     propose one.
   Keep every deny. Keep every `ask` marked "keep", and say why in the report.
5. **Build the staged file.** Copy the live file, or its one open staged copy
   (`proposal-format.md`, Rules), to Claude's temp, apply step 4 to the copy, then
   `python scripts/perm_audit.py harden --settings <copy> --out-dir <temp>`. Harden adds the
   PowerShell twins; it cannot remove an `ask` or add an allow, so those edits go into the copy
   first. Then `perm_audit.py audit --settings <staged>`: it must parse, and no new finding may
   appear against the live file's audit.
6. **Attack.** `python scripts/perm_attack.py --live <live> --staged <staged> --json`. It lists
   every line a new allow lets through that the live file did not: flag clusters, shortened
   options, refspecs, chains, wrappers, env and `cd` prefixes. Exit 1 lists them. A looser line on
   a destructive head drops that allow. Any other looser line is a risk in the report. A
   whole-tool allow (`Bash`, `Bash(*)`) is itself a finding, exit 1; exit 3 means no allow could
   be probed. It models the documented rules; the harness is the authority. Never confirm a line
   by running it: a headless probe executes what it is given. Probe only a harmless twin (the
   same shape with a read-only verb or a target that does not exist), never the destructive line
   itself, or skip the probe on a machine with no sandbox.
7. **Fresh-context review.** The caller dispatches one reviewer with the brief below, at the
   model and effort it picks (`--review-model`, `--review-effort`). The reviewer sees the staged
   file, the live file and the attack output, not this run's reasoning. Note for the caller: a
   final review on the top tier is worth offering when the change touches an `ask` on a
   destructive shape. Offer it; do not force it.
8. **One fix round.** Apply the review's findings to the staged copy and rerun steps 5 and 6
   once. Report whatever is still open; never loop a second time.

## Review brief (template)

```
Review a staged Claude Code settings file before it replaces a live one. Read-only.
Files: live <live>, staged <staged>, perm_attack output <attack.json>, mode check <mode.json>.
Goal: fewer approval prompts with no line let through that the live file stopped.
Check:
- Every removed `ask` went to no rule, never to allow. List any that now meets an allow.
- Every new allow is an exact line (no `*`, no `:*`).
- No deny was removed or narrowed. Bash denies still have their PowerShell twins.
- Each "keep" in the mode check is still in the staged file.
- Every looser line in the attack output is either dropped or named as a risk.
- Settings JSON is valid; nothing else changed (diff the two files).
Never run a hook, never edit a file, never print a command line from a transcript.
Return: findings with file and JSON pointer, each "must fix" or "note", and what you did not check.
```

## Report

In this order, short:

1. **Top friction**: the top shapes with counts and causes, and hook refusals by rule id.
2. **Allow**: each exact allow added, with the prompts it removes.
3. **Keep denied**: each `ask` kept, with its mode-check reason.
4. **Hook fixes**: rules that block real work, routed to `warden_review.py`.
5. **Risks**: looser lines left in, and anything the model cannot see.
6. **Checks run**: `perm_friction`, the mode check, `harden`, `audit`, `perm_attack`, the review,
   each with its exit code.
7. **Not checked**: modes absent from the sample, a window longer than transcript retention
   (`evidence-sources.md`), hooks named only by index.
8. **Install**: one line that stops on the first error. Run it first with a scratch target, read
   the target back (valid JSON, same hash as the staged file), and only then hand it over:
   `Copy-Item -LiteralPath <live> -Destination <live>.bak -ErrorAction Stop && Copy-Item -LiteralPath <staged> -Destination <live> -ErrorAction Stop`
   (`cp -- <live> <live>.bak && cp -- <staged> <live>` elsewhere). The owner runs it.
