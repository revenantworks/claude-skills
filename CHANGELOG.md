# Changelog — claude-skills

Every pack, every member and every featured plugin launches at 1.0.0. Each member's own
`CHANGELOG.md` lists that skill's feature set. From here on, pack releases tag as
`<pack>-vX.Y.Z`, member versions move on their own semver, and a featured plugin carries its
member's version.

## [warden-v2.0.0] - 2026-12-31

### New

- **trustwarden**: Reads or holds the config of other AI tools. An installer that asks for full access fails. It checks AI model files and licences.

### Improved

- Every skill works in Claude Code, Codex, Antigravity and Grok Build where the tool allows it. The page of each skill says what it can do in which tool.
- **gatewarden**: The audit shows a rule that stands in two files and a hook that runs twice.

### Fixed

- **shieldwarden**: A file it cannot judge is reported as not judged, never as clean. The recipe for cleaning git history removes the old remote after the rewrite.
- **gatewarden**: The repaired settings file wires only the hooks you name. Before, it wired all of them.

### Breaking

- keywarden is part of shieldwarden. Migrate: say `shieldwarden keys`, `scope` or `leak`.
- **gatewarden**: Seven hooks are no longer supplied: virtual machines, going live, heredoc text, writing after a shortened context, agent launches, the weekly line and forgotten processes. Migrate: copies you installed keep running; to stop one, remove its settings entry and its file.
- **gatewarden**: The disk map and the layout list are gone. Migrate: use `audit` for rules, and any disk tool for space.
- **shieldwarden**: The naming policy is gone. Migrate: put the names in your private names list, which the scan reads.

## [localops-v2.0.0] - 2026-12-31

### New

- **whisperrunner**: Cuts clips from a recording: upright, captioned, at the loudness you ask for, with chapters and thumbnail pictures.

### Improved

- Both skills work in Claude Code, Codex, Antigravity and Grok Build.
- **comfyrunner**: The status also says who holds the graphics card.

### Fixed

- **comfyrunner**: A damaged workflow file gets one clear line. Before, it looked like a server that does not answer.
- **whisperrunner**: A good clip no longer fails its loudness or length check.

### Breaking

- obsrunner is gone; its clip and caption tools are in whisperrunner. Migrate: say `whisperrunner clip`. Running a live stream has no replacement.
- dockerrunner, duckrunner, hypervrunner and lmstudiorunner are gone. Migrate: there is no replacement; the last 1.x release keeps them.

## [gamedev-v2.0.0] - 2026-12-31

### New

- **godotsmith**: `addon` checks a Godot addon before its release: licence, version, support text and zip.

### Improved

- Every skill works in Claude Code, Codex, Antigravity and Grok Build, and is about half as long to load.
- **uismith**: One rule for tap targets: 24 px is the floor, 44 px is the size for touch. Lines addressed to any AI tool are found, not only to Claude.
- **slicesmith**: A bug hunt stops after three fixes that did not hold, and writes up what is known.

### Fixed

- **godotsmith**: The check no longer hangs in a folder without a Godot project.
- **uismith**: A folder with no web page in it is no longer called clean.

### Breaking

- **uismith**: The check of one company's page kit is gone. Migrate: use `critique`, which checks any page.

## [scribe-v2.0.0] - 2026-12-31

### New

- **vaultscribe**: A list of raw files that may keep an address or a path, so the check stops failing on them. New vaults get an `AGENTS.md`.

### Improved

- Every skill works in Claude Code, Codex, Antigravity and Grok Build, and is much shorter to load.
- **researchscribe**: A broad question first gets a plan with route, size and cost, and starts after your yes.
- **commscribe**: It asks about dashes and emoji once, when you state a lasting wish, and no longer on ordinary drafts.

### Fixed

- **brandscribe**: The contrast check refuses a see-through colour instead of giving a wrong number.
- **filmscribe**: The guide holds the two commands that make the finished soundtrack. Before, the video could not be joined.

### Breaking

- lorescribe is gone. Migrate: there is no replacement; the last 1.x release keeps it.
- **brandscribe**: The agent brief, the token export, the Vale export and the imagery brief are gone. Migrate: ask for `DESIGN.md` and `VOICE.md`, which other tools read.
- **researchscribe**: The repo map is gone. Migrate: ask your AI tool to describe the repo.
- **commscribe**: The list of formats is gone. Migrate: name the channel in your request.

## [foundation-v2.0.0] - 2026-12-31

### New

- **dispatchwright**: The model table covers Claude, OpenAI, Google and xAI. You can ask for a model per step of any plan.
- **landwright**: `cause` finds why a check is red. It stops at the proved cause and fixes only when you ask.
- **rigwright**: One table of file names, size limits and includes for four AI tools. It also designs an agent that runs alone.

### Improved

- Every skill works in Claude Code, Codex, Antigravity and Grok Build, and is much shorter to load.
- **promptwright**: The prompt comes first, with two to five short lines under it. A score comes only when you ask.
- **skillwright**: An audit gives one list with place, proof and change, and always looks at security.

### Fixed

- **handoffwright**: The handoff commit takes only the files it names. Before, a file you had staged earlier went in too.

### Breaking

- agentwright is part of rigwright. Migrate: ask rigwright, or say `rigwright agent`.
- grillwright is part of handoffwright. Migrate: say "grill me", or `handoffwright grill`.
- pacewright is part of dispatchwright. Migrate: say `dispatchwright usage`, `fit` or `spend`.
- scoutwright is gone. Migrate: there is no replacement; the last 1.x release keeps it.
- **landwright**: The check of a Godot addon moved. Migrate: install the gamedev pack and say `godotsmith addon`.

## [gamedev-v1.6.0] - 2026-12-27

### New

- **godotsmith** 1.1.19: One command runs a single test file and fails when more than that file ran.
- **uismith** 1.3.28: The page check finds style names (custom properties) that a page uses and nothing
  defines.
- **uismith** 1.3.28: The game audit lists the commands that have no control on any screen.

### Improved

- **slicesmith** 1.0.18: Every test that pins the old behaviour is found before a slice is sized. A new rule needs
  one test that reaches it through the shipped settings.
- **godotsmith** 1.1.19: The frames of an animated sprite are counted against the promised number, so an empty
  frame is found.
- **uismith** 1.3.28: A theme that could not be measured is reported as not measured, never as a pass.

### Fixed

- **godotsmith** 1.1.19: The test run fails when Godot could not open a file or when a test script was ignored. It
  used to pass with those lines in its log.
- **pixelsmith** 1.0.7: A sprite that touches a corner of its picture is no longer eaten by the background removal.
- **soundsmith** 1.1.5: A long recording is measured in small blocks. A 30-minute file needs under 100 MB of memory
  instead of about 14 GB.

## [localops-v1.1.0] - 2026-12-27

### New

- **hypervrunner** 1.0.8: A clean-room run that times out is switched off and put back to its golden checkpoint.
  A memory check runs before every start.
- **dockerrunner** 1.0.9: The check adds what your running containers use before it compares with the memory cap.

### Improved

- **comfyrunner**, **obsrunner**, **whisperrunner**, **lmstudiorunner**: A hold on the graphics card belongs to the
  session that took it, and another session of the same skill no longer releases it. All runners treat a damaged
  hold file as out of date, never as proof that the card is idle.
- **lmstudiorunner** 1.0.4: The work queue has a fixed place, and a failed unit's file comes back from a copy saved
  before the unit wrote.
- **obsrunner** 1.0.13: Notes are read again for OBS 33. Stream addresses with a key in them are masked in full.

### Fixed

- **duckrunner** 1.0.4: A query can no longer carry a hidden write. Before, a cleverly quoted one could overwrite a
  source file. A cache made before this version reads as out of date once: rebuild it.
- **dockerrunner** 1.0.9: Showing the start plan printed values from your environment files. It no longer does.
- **whisperrunner** 1.0.7: A file with a dot in its name keeps its transcript.
- **comfyrunner** 1.0.10: Fetching a result never overwrites a file, and a small video that fits one tile is no
  longer refused.

If you use gatewarden's Hyper-V lock, pin it again after this update, because two of hypervrunner's scripts
changed. The install walkthrough shows how.

## [scribe-v1.8.0] - 2026-12-27

### New

- **brandscribe** 1.1.23: A whole design system folder can be checked before it is uploaded.
- **brandscribe** 1.1.23: A copy between a saved folder and the live system stops when the target changed since
  the last copy, lists the files and asks.
- **vaultscribe** 1.0.14: The lint can test a vault against your own list of questions and names the gaps.
- **vaultscribe** 1.0.14: A snapshot can read each repo at a named commit instead of its working files.

### Improved

- **filmscribe** 1.5.10: Setup uses pinned packages in their own environment and asks first. Dates, names and
  numbers are checked against a table of facts before the voice is made.
- **researchscribe** 1.0.20: A claim that nothing exists lists the places that were searched. A claim about a
  version records which version the source was about.
- **commscribe** 1.0.8: Store pages name the AI disclosure field. A claim that changes strength counts as a moved
  fact.

### Fixed

- **filmscribe** 1.5.10: The map film steps run in the order they are written, and a second film no longer trips
  over the first one's scenes.
- **filmscribe** 1.5.10: The voice track has two channels, because the encoder can hang on a nearly silent single
  one.
- **lorescribe** 1.0.8: Names in any script are checked. A name in a non-Latin script was dropped before.
- **vaultscribe** 1.0.14: The lint finds more kinds of remote images and embedded pages. If your vault is already
  set up, copy the two scripts into its tools folder again.

## [foundation-v1.6.0] - 2026-12-27

### New

- **dispatchwright** 1.2.57: Dispatch mode belongs to one session. Before, a second session could switch it on or
  off for all of them.
- **dispatchwright** 1.2.57: A small tool adds, closes and logs ledger rows with the clock's own time, so no time
  is typed by hand.
- **dispatchwright** 1.2.57: One full check runs at a time on a machine, with an owner and an order.
- **rigwright** 1.0.11: Subagents are a home for a standing rule too. The audit finds rules that are kept twice.
- **scoutwright** 1.0.9: A long changelog is read to its end. When a read is cut short, the report says so.

### Improved

- **dispatchwright** 1.2.57: The launch guard no longer reads plain words in a brief as commands, and works out
  which model a launch would really run. Opening the top tier now needs a budget file signed through
  gatewarden's hooks.
- **pacewright** 1.1.13: Plan figures are read again, with the Ultra plan. Turbo's rules load only when turbo is on.
- **promptwright** 1.0.7: The model table covers Fable 5.2, Opus 5.6, Sonnet 5.6 and Haiku 5.5. Tuning measures
  its own noise and says when there is no measurable difference.
- **landwright** 1.1.33: Checks are sized to the change. A step whose answer decides the next one runs alone.
- **skillwright** 1.0.25: An audit runs the skill's own scripts on made-up input. A slimmed skill is compared with
  the old text rule by rule.
- **handoffwright** 1.1.10: The handoff reads the remote first and says whether its commit is local or pushed. In a
  public repo it names no person, email or home folder.
- **grillwright** 1.0.12: A question about how something behaves today is asked only when the current build still
  shows it.
- **agentwright** 1.0.20: The audit and the change of a live task have their own pages, so a design loads less.

### Fixed

- **dispatchwright** 1.2.57: One planned row no longer stops every launch of a run.
- **dispatchwright** 1.2.57: An older, lower usage figure is no longer believed again after two hours.

## [warden-v1.6.0] - 2026-12-27

### New

- **gatewarden** 1.1.94: The push gate signs its records. A CI pass or a push request written by hand no
  longer clears a push. Records from before this version are refused once: run the stamp and the request again.
- **gatewarden** 1.1.94: The go-live block refuses a search or a copy that would print your OBS stream key,
  not only a direct read of the file. A plain listing still passes.
- **gatewarden** 1.1.94: The permission audit finds rules that can never match, such as a path rule that
  starts with a drive letter or a variable, and writes the form that works. The explain command says which
  file and line decided a call.
- **trustwarden** 1.0.21: The vet reads hooks, servers, monitors and commands wherever a plugin may put them,
  and fails a download handed to a shell in many more spellings.
- **trustwarden** 1.0.21: A plugin update holds its pin for every changed or removed file, except the root
  readme and changelog, pictures and fonts.
- **shieldwarden** 1.0.23: The scan reads names in file paths, branch names, tags and merge commits, and flags
  files that are named like secrets.

### Improved

- **gatewarden** 1.1.94: The hooks read a command line the way its own shell does. One quote read wrongly could
  hide every command behind it. A few long scripts with an odd apostrophe are refused now that passed before.
- **gatewarden** 1.1.94: When a guard cannot decide, it refuses. A crash or unreadable input used to let some
  calls through.
- **keywarden** 1.0.14: The check before a command runs flags many more ways to print a secret. The inventory
  finds tokens in a server's arguments, address or custom header.
- **keywarden** 1.0.14: A command that matches no known pattern now says so. It no longer says "safe".

### Fixed

- **gatewarden** 1.1.94: A word made of many short quoted parts could hold a guard far past its time limit.
- **gatewarden** 1.1.94: The call cap counted too low when an agent made several calls at once.
- **gatewarden** 1.1.94: Many harmless lines that the guards refused now pass.
- **shieldwarden** 1.0.23: A names list with only comments in it let the scan end clean without a word. It now
  says that names were not checked.
- **shieldwarden** 1.0.23: The scan missed common key formats, among them Stripe, GitLab, npm and Hugging Face.

If you wired the go-live hook yourself, run gatewarden's `harden` step with `--add-hooks` once more. It adds the
search tool to the hook's entry.

## [mods: shroud 1.1.4, vigil 1.0.15] - 2026-12-24

### Added

- **shroud**: `/rw-shroud on|off <feature>` turns a shroud feature on or off, with or without vigil. Only you
  can do it, by typing it.

### Fixed

- **shroud**: You read a stream key in OBS or a stream file, and Claude saved the file again. The stand-in
  landed on top of the real key. shroud now refuses that save like any other. It also checks notebook cells
  and three more ways a shell writes a file (`dd`, `perl -pi`, `sponge`).
- **shroud**: When the check itself fails, a save that holds a placeholder waits instead of going through.
- **shroud**: A password inside a web or database address is masked.
- **shroud**: One secret that two rules find counts once.
- **shroud**: Its description says what it is: a safety net, not a guarantee. `mods/README.md` lists what it
  does not catch.
- **vigil**, **shroud**: Both mods now guard the switch file, by the place a command writes to. Before, a `cd`
  into the folder went round the guard, and with shroud alone nothing guarded the file at all.
- **vigil**: Typing `records on` twice no longer writes the session twice. A failed write keeps its rows for
  the next one. A run that starts after the session did gets its cost rows.
- **vigil**: A purge leaves your layout and other settings alone. `link` takes a path with a space, in
  quotes, and refuses a folder that is not there.
- Both mods ship their licence file, shroud also the notice for the code it carries.

## [foundation-v1.5.0] - 2026-12-18

### New

- **dispatchwright** 1.2.11: Designated slots. A run's start message that is one accepted starter sentence
  naming the run's prompt, followed by `Fable review on.` as its own sentence, opens up to three top-tier
  launches for the rows that prompt designates. The grant lasts 24 hours, holds for that session only and
  ends when the prompt changes. Any other message, a pasted block included, grants nothing; it is a spend
  control, not a security boundary.
- **dispatchwright** 1.2.11: A run that uses a top-tier review places it at both ends, the first review and
  the final review of the joined result. Writers, fix rounds and interim reviews keep the table's tier.
- **dispatchwright** 1.2.11: A plan with review rows but no top-tier review suggests one final top-tier
  review, once, with its estimated tokens. It never gates the run.

### Improved

- **dispatchwright** 1.2.11: The ledger guard writes one line per refusal to the gatewarden event log, never
  the prompt or command text. The refusal of a malformed row lists the allowed status words.
- **dispatchwright** 1.2.11: The grant forms match plain ASCII letters only, so a look-alike letter opens
  no slot.

## [warden-v1.5.0] - 2026-12-18

### New

- **gatewarden** 1.1.25: A new `friction` entry shows where approval prompts, denials and hook refusals come
  from. It counts them over a number of days by command shape, cause, `ask` rule, permission mode and hook,
  with every rule, path and reason redacted. It says what would decide a call once an `ask` rule is gone,
  and reports NOT-RUN, never a zero, when it could not read the records.
- **gatewarden** 1.1.25: A second script lists the lines a staged allow rule lets in that the live settings
  stopped, so a file that asks less is checked before it is installed. A whole-tool shell allow is reported
  as the finding itself.
- **gatewarden** 1.1.25: The audit flags a wildcard allow that covers destructive commands.

### Improved

- **gatewarden** 1.1.25: The hooks refuse fewer harmless lines, and every attack fixture and bypass test
  still refuses. The push gate passes a search whose quoted pattern only names a push, when nothing but a
  text reader follows it in the pipe. The heredoc guard passes Python reading standard input when a closed
  heredoc with a body, a file or a known producer feeds it.
- **gatewarden** 1.1.25: The go-live block no longer counts git's upstream spellings as a stream word, and
  the Hyper-V lock lets a hint word with a plain English ending pass as an ordinary word.
- **gatewarden** 1.1.25: The compact gate names the file it refused and nudges once per file. File tools log
  a keyed fingerprint of the path, never the path.
- **gatewarden** 1.1.25: The hooks reference says the call cap's settings entry carries no failure key, since
  one on a match-all hook turns a hook that cannot start into a refusal of every tool.

### Security

- **gatewarden** 1.1.25: The push gate reads `rg --pre` as running a program on every file it searches. It
  also refuses `xargs` or `parallel` when the replace string stands where the program name goes on a line
  that names a push, and `parallel` with no command word.
- **gatewarden** 1.1.25: The Hyper-V lock refuses a cmdlet name built at run time after the call operator.
  The push gate refuses a search that names a push and writes its own output to a file, and reads a quoted
  redirect target as one whole word.
- **gatewarden** 1.1.25: The friction scripts test a word for a secret shape before they split it, so a key
  that holds a slash is redacted whole.

## [warden-v1.4.7] - 2026-12-17

### Security

- **gatewarden** 1.1.24: push_gate, golive_block and hyperv_lock no longer read `+ ? ( ) { } |` as literal
  characters in a `sed -E` script. Before, `sed -E 's/Q+/u/' src > f.sh && bash f.sh` looked like it wrote
  the source unchanged and passed while sed wrote a push. A small, fuzz-checked regex subset is now applied
  exactly; anything else stays hidden and refused.

### Fixed

- **gatewarden** 1.1.24: ci_stamp keeps a quote that opens inside a word on Windows, so a step such as
  `--msg='a b'` is no longer split at the blank.

## [warden-v1.4.6] - 2026-12-17

### Fixed

- **gatewarden** 1.1.23: the hooks reference no longer says both mods never block. shroud 1.1.0 refuses
  one thing, and no hook covers it. No hook changed.

## [foundation-v1.4.3] - 2026-12-17

### Fixed

- **dispatchwright** 1.2.10 and **skillwright** 1.0.3: their mods references no longer say mods never
  block. shroud 1.1.0 refuses one thing, a placeholder written over a real secret.

## [mods: vigil 1.0.10] - 2026-12-17

### Fixed

- **vigil**: its description no longer offers the research, GPU, Godot and PR panels, retired on 2026-11-02,
  and the switches view no longer says they stay there. It now says that `vigil_read`'s tasks view shows
  each task's name and last output line, the one place it gives text rather than counts.
- **vigil**: the test that a long run of flags is checked in linear time compared a fixed 1000 ms limit.
  It took 715 to 885 ms on the rig and failed once at 1034 ms under the full local CI. It now checks scale:
  twice the flags may take at most about twice the time.

## [docs] - 2026-12-17

### Fixed

- The foundation pack README says ten wrights. The featured READMEs drop the version they no longer kept
  up with, and trustwarden's names model weights. The support pages no longer call the software free.
- The foundation marketplace entry gets its missing space.
- `tools/ci_local.py`: a red plugin test step counted bun's failures as 0 and printed only its last 25
  lines, so the failing test's name was lost twice. It now counts them and prints each `(fail)` line with
  its assertion first.

## [repo hook: usage meter] - 2026-12-17

### Fixed

- `.claude/hooks/usage_windows.py`, which pacewright reads: two sessions could overwrite each other's
  reading, so the usage file showed 56% after 97% for the same week. Usage cannot fall inside one window,
  so for two hours the hook keeps the higher reading for the same reset time, and an older window never
  replaces a newer one. After two hours, or once the window resets, the new figure is believed.
  `--selftest` covers all five cases.

## [mods: shroud 1.1.0] - 2026-12-17

### Added

- **shroud**: You can overrule it. `/rw-shroud off` pauses masking for 10 minutes (`off 30` for 30, 60 at
  most), then it comes back by itself. `/rw-shroud on` ends a pause early. `/rw-shroud allow` lets the next
  refused save through, once. Only you can do this, by typing it. It lasts for the session you type it in.

### Fixed

- **shroud**: Claude reads a file with a masked key, then rewrites the whole file. Shroud used to let the
  placeholder land on top of the real key. It now refuses that save, and a shell command that would write
  the placeholder into the file the key came from. This is the one thing shroud refuses. It cannot see a
  script that does its own writing.
- **shroud**: You paste a key that keywarden marked for rotation. The alert now fires. It also fires on a
  key inside double quotes.
- **shroud**: Results from every MCP connector are marked as outside content, also a connector whose name
  is only an id. A short list of local tools stays unmarked.
- **shroud**: When its setup fails, shroud still masks with its built-in rules. If those fail too, it holds
  the tool result back and says so.
- **shroud**: A secret that sits in two files can go back into either one.
- **shroud**: Its description says it keeps a health file of counts and times, which it always did.
- **shroud**: The test that a long result costs keyword hits, not length, checks scale instead of a fixed
  3000 ms limit, which a loaded machine could cross.

## [warden-v1.4.5] - 2026-12-16

### Improved

- All four skills: the list of neighbouring skills no longer names faretender, which is withdrawn. No behaviour
  change.

## [mods: vigil 1.0.9] - 2026-12-16

### Changed

- The short command `/rw-faretender` is gone with its skill. The other 32 stay.

## The hearth pack is withdrawn - 2026-12-16

The pack with one skill, `faretender`, is no longer offered. An installed copy keeps working and gets no
more updates. To remove it: `/plugin uninstall hearth@revenantworks`, or `faretender@revenantworks` if you took the
skill alone. The repo now holds 32 skills in five packs.

## [scribe-v1.7.3] - 2026-12-16

### Improved

- **brandscribe** 1.1.5: a brand definition can hold an optional Sound section: the mood in numbers, the
  instruments, the hook, the themes and who owns them. soundsmith takes it from there for the brief.
- The list of neighbouring skills no longer names faretender, which is withdrawn.

## [localops-v1.0.6] - 2026-12-16

### Improved

- **comfyrunner** 1.0.4: a music recipe for ACE-Step. How to render a track again from itself with a
  lower denoise, what to do when the guard cannot read the length, and what tempo tags do and do not set.

## [gamedev-v1.5.0] - 2026-12-16

### New

- **soundsmith** 1.1.0: music for a brand or a website. It writes the brief in numbers, runs the rounds of
  picks, and measures each version against the one you liked. It also covers the player on the page, the short
  cuts (a logo sound, stings, trailer edits), the level each place wants, and who owns the result.

## [foundation-v1.4.2] - 2026-12-16

### Fixed

- **scoutwright** 1.0.3: the release notes of the Claude apps are read from `claude.com/changelog`. The old
  address now redirects, and two weekly sweeps in a row had missed that group.
- The list of neighbouring skills no longer names faretender, which is withdrawn.

## [scribe-v1.7.2] - 2026-12-14

### Changed

- filmscribe 1.5.2: the 3D film's Steady State card says what the theory proposed and names no person.

## [localops-v1.0.5] - 2026-12-14

### Improved

- **comfyrunner** 1.0.3: a Prompt nouns section for distilled models at cfg 1, and the torch pin
  is marked temporary with the condition that removes it.
- **dockerrunner** 1.0.2: a `docker commit` of a CI runner's container is run with no network, a
  read-only mount and a temporary tag, never pushed or saved, and removed in the same session.
- **whisperrunner** 1.0.3, **obsrunner** 1.0.2: the shared GPU reference lists every section in its
  Contents, the Release verbs section included. No behaviour change.
- **comfyrunner**, **lmstudiorunner**: the eval files carry the same names as every other member's.
  No behaviour change.

## [warden-v1.4.4] - 2026-12-14

### Fixed

- gatewarden 1.1.22: the in-process hook tests cancel the budget timer when a hook returns. In
  1.1.21 it could outlive the call and end the whole test run, which turned the warden suites job red
  on main.

## [warden-v1.4.3] - 2026-12-14

### Fixed

- gatewarden 1.1.19: hyperv_lock and golive_block refusals name their rule and a form that
  passes. hyperv_lock judges a line nested past four levels by its VM words, and reads a script
  the line copies, prints or builds with a sandboxed sed from a file in the work tree. ci_stamp
  names the steps that ran and the ones skipped, and computes `--covers` from the run's record.
- gatewarden 1.1.20: hooks read printed, searched, returned and commit-message text as data,
  not commands. Text a line later runs stays read, `git @a` and `git (F)` are now refused, and
  stdin-fed Python heredocs stay refused.
- gatewarden 1.1.21: the hook tests run in the test process, keeping a subprocess only for
  time-budget cases and one smoke check per hook, so the slowest local CI step runs about twice
  as fast.

## [gamedev-v1.4.2] - 2026-12-14

### Fixed

- uismith 1.3.6: the probe skips decorative art inside a clipping box, measures against the root
  box when a scrollbar gutter is reserved, names a font with no loaded face, takes `--view` for
  each screen of an app and notes file:// fetch errors. ui_check's target-size rule measures the
  control that takes the press and a checkbox's label, and a page built by script reports
  contrast as unmeasured.

## [warden-v1.4.2] - 2026-12-14

### Fixed

- gatewarden 1.1.18: tests pin the two PowerShell lines the push gate once refused, with a twin
  that a real push after `Push-Location` is still refused; an audit found no other hook splitting
  command lines the old way. Also ships 1.1.17: golive_block and push_gate read a script the line
  writes with printf, a copy or an append as the text it will hold.

## [gamedev-v1.4.1] - 2026-12-14

### Changed

- godotsmith 1.1.3: report a bar that a fix unmasks as unmasked, with the cause of the old green,
  never as broken by the fix.
- slicesmith 1.0.5: each end state has one test that reaches it by the real route; a debug
  shortcut never stands in for it.
- uismith 1.3.5: a visible key hint goes in `<kbd aria-hidden="true">` and the key in
  `aria-keyshortcuts`.
- Also ships the member releases since gamedev 1.4.0: godotsmith 1.1.1 to 1.1.2, pixelsmith
  1.0.2, slicesmith 1.0.3 to 1.0.4 and uismith 1.3.1 to 1.3.4 (each member's CHANGELOG).

## [foundation-v1.4.1] - 2026-12-14

### Changed

- dispatchwright 1.2.9: the unit brief carries four rules from a week-long run: a denied step is
  final, re-read after a compaction, measure a frozen tree, tune on the tree that lands.
- landwright 1.1.6: a denied land step is final; no second route to the same land.
- agentwright 1.0.5: a published board has one source, and its sync refuses to overwrite a newer
  page.
- Also ships dispatchwright 1.2.8 and skillwright 1.0.2 (each member's CHANGELOG).

## [warden-v1.4.1] - 2026-12-10

### Fixed

- gatewarden 1.1.16: the push gate no longer refuses safe lines that only quote the word push (a
  quote opening mid-word, a heredoc comment), and it now refuses `X='a b' $G push`, which it let
  through before. Also ships 1.1.11 to 1.1.15: one CI stamp per worktree, live scheduled tasks
  guarded from worktrees, a rig-only launch throttle setting, and a longer budget for one slow test.

## [scribe-v1.7.1] - 2026-12-10

### Changed

- filmscribe 1.5.1: a second voice pass from owner flags. Print every unit's phonemes before the first
  render (common words go wrong too), keep colons out of a gloss so a unit stays one sentence, five
  more IPA rows, and one drawn emblem per shelf card.

## [scribe-v1.7.0] - 2026-12-10

### Changed

- filmscribe 1.5.0: the map engine draws only the land in view, at the coarsest detail under a pixel,
  straight into `Path2D` and cached while the camera holds, so playback stops stuttering. Lessons
  round six: keep the pixel ratio and thin detail when frames run slow, the 3D film's controls
  and slide-in cards on the map route, and questions that fade unless the viewer turns stops on.
  Both voice scripts shorten pauses inside a sentence, which Kokoro held as long as a full stop.

## [scribe-v1.6.0] - 2026-12-10

### Changed

- filmscribe 1.4.0: lessons from rebuilding a second map film. The map page's clock follows the soundtrack by rate and never steps backwards, pauses on a hidden tab or an outside pause, stops phone page scroll and lets modifier keys through; narration splits keep "St." and trailing words; the map voice uses the blended voice; every script opens text as UTF-8.

## [scribe-v1.5.1] - 2026-12-10

### Fixed

- filmscribe 1.3.1: the film pages load three.js and d3 with integrity hashes.

## [scribe-v1.5.0] - 2026-12-10

### Improved

- filmscribe 1.3.0 (with 1.2.0's map route): side cards keep fixed spots and no longer overlap, labels move off them and off the chapter title, each
  3D scene opens wide and eases in, and a look pass on exposure, bloom and point falloff.

## [scribe-v1.4.0] - 2026-12-10

### Improved

- **filmscribe 1.1.0**: 3D films become interactive. Tap a hotspot to pause, fly to the object and read more, with sliders for live answers; a series shelf on the cover with placeholder links for later episodes; an animated SVG cover. Fixes from a last adversarial pass: audio in a hidden tab, keyboard focus after the drawer, short-phone scrolling, full reduced motion, five science lines.

## [scribe-v1.3.0] - 2026-12-10

### New

- **filmscribe** joins as the sixth member: narrated films as full-screen web pages, on a canvas map engine with a 1080p MP4 render, or a three.js engine for 3D science films you can pause and explore. Neutral palette and system fonts by default.

### Improved

- Every scribe member's pack map names filmscribe and its boundary with commscribe.

## [scribe-v1.2.1] - 2026-12-09

### New

- **brandscribe**: Audits now check brand sync and audit rules in one place.
- **researchscribe**: Two new source routes: app store search and domain registry lookups.

### Improved

- **researchscribe**: Fires on a plain "what's the best X" question, not only "which X should I pick".
- **researchscribe**, **vaultscribe**, **commscribe**: A claim counts as checked only when someone other than its writer compared it with its source. A clean lint or a copied README is not a check.
- **vaultscribe**: Before asking which of two sources is right, it shows both texts with their dates.
- **brandscribe**: Decorative output takes the brand's look.
- Reference indexes match their headings, and eval files name only the runs they record.

## [warden-v1.4.0] - 2026-12-09

### New

- **gatewarden**: The stamp refuses a second run in the same worktree while the first one is still going, so two runs no longer share one log.
- **gatewarden**: A new hook rule refuses creating, changing or deleting a Windows scheduled task from a worktree or a scratch folder, where tests run. Stamp steps also get `GATEWARDEN_TEST_RUN=1`, so a register script can refuse during a test.
- **gatewarden**: Review rules for hooks and checks that read recorded data.
- **shieldwarden**: A names-list hit now shows its column. A hit inside a capitalised phrase is flagged as a possible place or product name, with the allow-list fix.
- **shieldwarden**: Probe hygiene guidance for product probes.

### Improved

- **gatewarden**: Disk clean-up advice never gives a recursive delete for a folder that holds links.
- **gatewarden**: The call-cap and event-log fingerprints are keyed (HMAC-SHA-256), and the script suites tolerate a busy machine.
- Every hook narrowing ships with tests that try to abuse it.
- References list their contents, and every eval suite uses one file name and states its full count.

## [foundation-v1.4.0] - 2026-12-09

### New

- **dispatchwright**: `scripts/worktree_remove.py` removes a worktree safely. It unlinks every junction inside first, so a shared install or another checkout behind a link is never deleted, and it refuses while a link is left.
- **dispatchwright**: Brief rules from long fan-out runs: launches, status checks, live steps, tests that must not touch machine state, and call caps.
- **landwright**: Rules for split commits, reproducing a Linux-only failure, verdict lines, timing, deploys and worktree clean-up.
- **agentwright**: Rules for dated inputs and output guards in routines.
- **pacewright**: Hosted CI minutes are paced as their own meter.

### Improved

- **landwright**: The stamp's step list comes from the workflow file.
- **pacewright**: The overnight entry check counts setup steps.
- **agentwright**: Routines read their own CI results.
- **rigwright**: A command handed to the user runs once on test data first, checks before it writes, and names its text encoding.
- **grillwright**: A question about which of two sources is right shows both texts with their dates.
- References list their contents.

## [mods: vigil 1.0.8] - 2026-12-05

### Added

- **vigil**: The status line ends with a CI minutes segment when pacewright's CI meter file
  (`~/.dispatch/ci-meter.json`, or `CI_METER_FILE`) is present: the tightest account's CI mode
  and minutes left, such as `CI fill 1690m left` or `CI hold (1 not read)`, and `stale` past
  26 hours. The file is read at most every 5 minutes; vigil never calls GitHub for it.
- The pacewright statusline command (`.claude/hooks/usage_windows.py`) adds the same segment.

## [mods: shroud 1.0.4] - 2026-12-05

### Changed

- **shroud**: You add a key to keywarden's rotate list, then paste that key into a chat. Shroud
  still catches it, but the fingerprint it compares is now HMAC-SHA-256 under `SHIELD_SALT`, the
  same one keywarden and shieldwarden write. Rows written before this change still match, so
  nothing you listed earlier goes quiet.
- **shroud**: The mod engine has no WebCrypto HMAC yet, so shroud used to build HMAC-SHA-256 by
  hand there. It now uses the HMAC from @noble/hashes 2.4.0, vendored with only a type-check line
  added under
  `mods/shroud/hooks/vendor/noble-hashes/` and pinned by its npm integrity (see
  `mods/shroud/SOURCES.md` and `NOTICE`). Where the engine does offer WebCrypto's HMAC, shroud
  still uses that. The RFC 4231 test vectors check both, and a test fails if a vendored file changes.

## [mods: shroud 1.0.3] - 2026-12-04

### Fixed

- **shroud**: The number in a placeholder such as `[REDACTED:GITHUB#...]` is now a counter with a
  random start. Up to 1.0.2 it was a fast hash of the secret: someone with a transcript who knew
  one masked value could test guesses for the others. Long random keys stayed safe; a short
  password, an email address or a listed word did not. A transcript saved earlier keeps its old
  placeholders, so change a short password that was masked in a transcript you shared.
- **shroud**: The mark on outside content comes from the system's random source, no longer from
  the session id and the clock.

## [mods: shroud 1.0.2] - 2026-12-01

### Fixed

- **shroud**: The gitleaks rules file holds no key-shaped example strings, so GitHub secret
  scanning stops flagging it. Every rule matches as before. This change had shipped at 1.0.1, so an
  installed copy never picked it up.

## [mods: vigil 1.0.7] - 2026-11-30

### Fixed

- **vigil**: The `/rw-` short commands know landwright, and uismith's entry reads its current
  description. These changes had shipped at 1.0.6, so an installed copy never picked them up.

## [warden-v1.3.0] - 2026-11-30

### New

- **gatewarden**: The work guard hook refuses `git reset --hard` in every spelling of git's
  global options, such as `git -C . reset --hard`, which the plain permission deny missed.
- **gatewarden**: The work guard hook refuses `git checkout -- .`, `git restore .` and
  `git clean -f` when they would throw away work. A one-file restore still passes.
- **gatewarden**: Each refusal names the files the command would destroy, so the agent knows
  what to save first.

## [gamedev-v1.4.0] - 2026-11-29

### New

- **uismith**: A whole-game UI audit: an inventory of every screen, click budgets for the
  common actions, a fit check at every size, scale and theme, tap-through of every overlay,
  and warning ranking. It ends in a findings batch another session can take in.
- **uismith**: Interaction checks for touch and mouse, and a lessons loop: each audit's
  findings become rules with their own test cases (report only when no observer runs).
- **godotsmith**: Rules for sharded GUT runs and a proof that every shard ran.

### Improved

- **godotsmith**: Points to landwright's rework mode for checks during a large rework.
- Gamedev pack: reference contents lists match their headings.

## [foundation-v1.3.0] - 2026-11-29

### New

- **landwright**: A `ci` audit mode that measures local and hosted run time and proposes
  cuts that keep the verdict, with CI speed rules: one stamped run per land, cheap checks
  first, a deadline on every step, and a fast lane per unit.
- **landwright**: Rework mode: new rules ship switched off and old pins are re-measured once
  per playtest checkpoint, not every batch.
- **dispatchwright**: A standard run tracker: one data block drives the page, eleven item
  states, a neutral default theme with a picker, a sync script whose check catches drift
  between the tracker and the ledger, and a format for handing findings to another session.

### Improved

- **dispatchwright**: The ledger guard falls back to the launch-root pointer; better
  cross-repo, compaction and run-branch handling.
- **skillwright**: The slim doctrine lists eval cases that share words with a cut.
- **handoffwright**: The terminal starter prompt is handed over as a pointer command.
- Foundation pack: reference contents lists match their headings.
## [warden-v1.2.2] - 2026-11-28

### Fixed

- **gatewarden**: On a busy machine, a disguised push such as ``git pu`sh`` could slip past the push gate when one of its checks crashed. The push, go-live and Hyper-V hooks now refuse such a command whenever a check fails partway.


## [warden-v1.2.1] - 2026-11-27

### Improved

- **gatewarden**: The push gate now catches a push hidden in a `case` branch, inside a PowerShell block comment, or in a script written by a simple `sed` substitution and then run.
- **gatewarden**: Push-gate refusals quote the part of the command that names the push, and the public-branch refusal uses the same words as the global rule.
- **gatewarden**: The hook test suite runs about twice as fast.
- **warden**: Every reference's table of contents now matches its headings.

### Fixed

- **gatewarden**: The heredoc guard no longer refuses a program started by its quoted full path, such as a full pwsh path with `-Command`.
- **gatewarden**: A push-gate timing test no longer fails when the whole suite runs at once.
- **shieldwarden**: Two binding paragraphs lost in a contents rebuild are back in its references.

## [localops-v1.0.4] - 2026-11-24

### Improved

- **dockerrunner**: Fixes from the 2026-11-20 observation review to the pre-flight check and its commands.
- **whisperrunner**: Its tests now remove the temp folders they make.

## [warden-v1.2.0] - 2026-11-24

### New

- **gatewarden**: New guards and hook fixes. A dispatched unit's first write after a compaction is now gated, so it re-reads its brief before changing anything.

### Improved

- **gatewarden**: A shorter description that still routes "find and delete the biggest files" requests here.
- **shieldwarden**, **keywarden**: Fixes from the 2026-11-20 observation review to the go-public, rewrite and scope references.
- **shieldwarden**, **trustwarden**, **gatewarden**: Every test suite now removes the scratch folders and test repos it makes, on Windows too.

## [scribe-v1.2.0] - 2026-11-24

### Breaking

- **brandscribe**: The `ui` mode moved to uismith in the gamedev pack, as `critique`. brandscribe keeps `gate`, the pass or fail against a stored brand. Migrate: ask uismith to critique a built page, or install the gamedev pack for it.

### Improved

- **brandscribe**: The UI floor now checks open select lists and glare on light cards.
- **researchscribe**, **vaultscribe**: Fixes from the 2026-11-20 observation review to research mode and to ingest and query.
- **brandscribe**, **commscribe**: Each eval anchor now says what changed.

## [gamedev-v1.3.0] - 2026-11-24

### New

- **uismith**: A `critique` mode for built pages (hierarchy, spacing, states, a generic look), moved here from brandscribe.

### Improved

- **uismith**: The theme pass covers the mode highlight, lists and theme drift, and the page check reads a leading doctype faster.
- **godotsmith**, **slicesmith**, **soundsmith**: Fixes from the 2026-11-20 observation review to the CI guard, GUT, determinism, wiring and slice references.

## [hearth-v1.0.3] - 2026-11-24

### Improved

- **faretender**: A shorter trigger description, so it costs less to keep loaded and still fires on the same requests.

## [foundation-v1.2.0] - 2026-11-24

### New

- **landwright**: Lands finished work on main: from committed local work to a merged pull request with a green run on main. It also checks a Godot addon before release. It never force-pushes, and never tags or publishes without the owner's go. Its trigger cases were judged blind, 22 of 22.

### Improved

- **pacewright**: The description now says when to use it, as Anthropic's skill authoring guidance asks.
- **handoffwright**, **dispatchwright**: Both name landwright as the landing step. handoffwright commits locally and leaves the push to landing.
- **dispatchwright**, **handoffwright**: Bodies trimmed back under their size budgets, so they load cheaper.
- **promptwright** and other foundation members: Shorter descriptions that list only the nearest sibling skills, keeping the routing cues the trigger evals depend on.
- Fixes from the 2026-11-20 observation review applied across the pack.

### Fixed

- **rigwright**: The description points to agentwright again for unattended work.

## [plugins: godot-mcp 1.0.1] - 2026-11-16

### Fixed

- **godot-mcp**: Games Claude runs use Godot's Dummy audio driver unless a call asks for sound (`audio: true` or `GODOT_MCP_RUN_AUDIO=1`), and output folds repeated lines and the Windows audio driver's `WASAPI: GetBufferSize error` / `output_device invalidated` flood into one note, so a sound-device change no longer buries real errors.

## [mods: vigil 1.0.6] - 2026-11-14

### Fixed

- **vigil**: Copying, moving and deleting files (`cp`, `mv`, `rm` and their PowerShell forms) count as housekeeping like `mkdir`, so they never make a "Claude keeps running" card. Cards already queued for them leave on the next roll.

## [mods: vigil 1.0.5] - 2026-11-14

### Added

- **vigil**: `/rw-vigil skills dupes accept <skill>` keeps a skill you chose to load twice (a plugin that repeats a built-in, say) out of every warning; `/rw-vigil skills dupes` still lists it as accepted, and `unaccept` brings the warning back. The list is kept across sessions, and only you can change it.

## [mods: vigil 1.0.4] - 2026-11-14

### Fixed

- **vigil**: `gh` counts as plumbing like `git`, so routine `gh run` and `gh pr` calls never make a "Claude keeps running" card. Cards already queued for them leave on the next roll.

## [mods: vigil 1.0.3] - 2026-11-14

### Fixed

- **vigil**: Runs of one command that differ only in trailing flags (`python -m unittest -p -s`) count as one job, and making a folder (`mkdir`, `touch`, `New-Item`) is never a job. Cards already queued for either leave on the next roll.
- **vigil**: A skills, dupes or health read before the session's first skill listing loads the listing first, so a built-in skill is no longer labelled local and the duplicate advice names the plugin side.

## [mods: vigil 1.0.2] - 2026-11-14

### Fixed

- **vigil**: The check that a command names no job reads the step word by word. The 1.0.1 pattern could backtrack exponentially on a long run of flags (CodeQL).

## [mods: vigil 1.0.1, shroud 1.0.1] - 2026-11-14

Mods ship by their marketplace version and carry no tag.

### Fixed

- **vigil**: A script run by an unnamed file with flags (`python *.py --repo`) no longer makes a "Claude keeps running" card; flags name no job. A card already in the queue for one leaves on the next roll.
- **vigil**: When a skill loads twice because a plugin repeats a built-in skill, the health fix now says to disable the plugin; a built-in copy cannot be deleted.
- **vigil, shroud**: The Revenantworks wordmark icon and the type fixes for Claude Code 2.1.323's stricter validator now reach installed copies, which only update when the version moves.

## [warden-v1.1.5] - 2026-11-13

### Fixed

- **gatewarden**: push_gate no longer matches a same-line git config write by its path text, which a split string (`'.gi'+'t/config'`), a folder change (`cd .git && … >> config`) or a .NET call slipped past. Before a non-builtin git subcommand, a line is refused when it runs inline code that can write a file or start a process (`python -c`, `node -e`, `perl -e`, `ruby -e`, `php -r`), a .NET or COM write, a PowerShell file writer with any target, a nested shell body that writes (`bash -c`, `sh -c`, `cmd /c`, `pwsh -Command`), or any write whose target is named like a config or sits inside a `.git` folder. Any word on the line (an argument or option value) that resolves inside a `.git` folder or to a git config file counts as a write unless its program only reads, so archive, decode and editor tools (`tar -C .git`, `unzip -d .git`, `7z -o.git`, `certutil`, `ed`, `Expand-Archive`) are refused without a list. Git config set through the environment (`GIT_CONFIG_PARAMETERS` in both quoting forms, `GIT_CONFIG`, `GIT_CONFIG_SYSTEM`, and the COUNT/KEY/VALUE trio in a form the gate cannot read, including any trio word that is not a bare word or one whole quoted span: `'pu''sh'`, `$'\x70ush'`) is refused the same way. A config written in an earlier call or by a file-edit tool is read on the next call, a stated limit. Inline code that only prints, shell writes to ordinary file names and every builtin still pass; inline code that writes any file, and a copy to a name ending in `config`, are refused beside a non-builtin subcommand.

## [warden-v1.1.4] - 2026-11-13

### Fixed

- **gatewarden**: push_gate checks a non-builtin git subcommand against every folder or git dir the line names (cd in any form, `-C`, `--git-dir`, `GIT_DIR`, `env -C`, `-WorkingDirectory`, find paths, `cwd=` in inline code), read lexically and through junctions, and refuses it when it is a pushing alias in any of them. A pushing alias set in another repo no longer passes through a subshell, a pipe, `&`, a failed cd, a nested shell, eval, `find -execdir`, Start-Process or a split program name in inline code. A folder word must be a plain literal path that exists now: a glob, quote splice, backslash escape, `~`, bare `cd` or `cd -`, a provider drive, a folder that does not exist yet, a line that writes a git config (a redirection or copy onto `.git/config`, a `git config` write or include), or a line that sets CDPATH or OLDPWD or uses New-PSDrive, subst or a link refuses a non-builtin. The builtin list is git's whole command list, so everyday commands such as `prune`, `rerere` and `verify-tag` pass.

## [hearth-v1.0.2] - 2026-11-13

### Improved

- **hearth**: The pack README now points at plugin.json for its version and names faretender as its one skill.

## [warden-v1.1.3] - 2026-11-13

### Improved

- **gatewarden**: A push that sends commits straight to main on a public repository is refused (`push_gate.public_main`); the pull request is the merge path. A branch that goes to a public repository is first read for secret shapes and run through the repo's armed pre-push hook, and a hit, or a check that did not run, refuses in every mode (`push_gate.public_leak`).
- **gatewarden**: The local-CI stamp script gives every step a deadline (`--step-timeout`, default 45 minutes) and kills a hung step with its children, and `loads` flags a plugin id that settings enable but nothing installs, or the reverse.
- **gatewarden**: The tests mark the stub pre-push hook executable so Linux CI runs it, with a new test that a non-executable hook is refused.
- **gatewarden**: push_gate refuses a non-builtin subcommand when git aliases cannot be read (it failed open on a timeout, an error, a folder the same line creates, or a folder set at run time).
- **trustwarden**: The pin check compares the top-level licence file at both SHAs and holds the pin on a changed, added or removed licence.
- **shieldwarden**: The policy and scan-shape references gain a rule for repos that take writes from outside a machine hook's reach, and a test-output leak shape.
- **warden**: The pack README points at plugin.json for its version.

## [scribe-v1.1.1] - 2026-11-13

### Improved

- **brandscribe**: Marks keep theme values out of approved art and the audit reports baked hexes as frozen art; a scripted design-system re-sync edits from a pristine copy; collision floors are measured per theme, and a version bump hunts retired hexes in every consumer.

## [localops-v1.0.3] - 2026-11-13

### Improved

- **comfyrunner**: `comfy_client.py nodes --all --save-info FILE` saves the server's whole node list in one call.
- **whisperrunner**: A configured binary or model path that no longer exists stops with the one command that re-points it; "not found" now names where it looked; `--no-context` is passed through, with advice for synthetic audio and a script-check recipe.
- **obsrunner**: `status` reads a disabled replay buffer as off and keeps the verdict OK.

## [gamedev-v1.2.1] - 2026-11-13

### Improved

- **godotsmith**: New traps and checks in the GUT, GDScript, determinism, export and CI-guard references: `-gselect` is a substring match, a one-script run with no summary is no run, and more.
- **slicesmith**: A "red for the right reason" section for new functions, seams, switches and filters, and sharper spec and plan steps.
- **uismith**: The probe reports spilled text, a cell or grid item wider than its box, in the Clipped column; the old probe passed such a page.

## [foundation-v1.1.2] - 2026-11-13

### Improved

- **dispatchwright**: The unit-brief template, meters and ledger-schema references carry the lessons of recent fan-out runs.
- **agentwright**, **rigwright**, **skillwright**: New design-checklist, audit-evidence, eval-audit and MCP-tool checks.
- **pacewright**, **scoutwright**: Mode and bench references updated.

## [hearth-v1.0.1] - 2026-11-12

### Improved

- **faretender**: The fee and claim rules now cite primary sources: the FTC's own FAQ on what a price may leave out, the UK CAA and US DOT pages, and the UK text of Article 7 (GBP 220, 350, 520). The trigger description gains "fees reviewers mention".
- **faretender**: The nine native evals were run and the results recorded; the fees trigger case now names its hotels and one grader ignores case.


## [warden-v1.1.2] - 2026-11-12

### New

- **gatewarden**: `install_hooks.py`, an owner-run one-command installer for the shipped hooks. `--check` lists each hook file as same, differs or missing; the default backs up each differing live file, copies the repo version in and verifies it. It refuses a rig-newer file unless told to, and refuses a dirty or non-main checkout.

### Fixed

- **gatewarden**: A go-live hint word inside an inert quoted literal no longer fails the whole line closed.
- **gatewarden**: A `push_gate` intend or preflight chained before a push on one line is refused with a message that says to run intend as its own command.


## [warden-v1.1.1] - 2026-11-11

### Improved

- **gatewarden**: The gate lets a branch go to a public repository when it is a fast-forward of that repository's main, and says the commits become public now; a branch built on an older main is still refused, with a rebase fix.
- **gatewarden**: One repository per call; the heredoc refusal says plainly that a full heredoc is refused too; the gate says to fetch when it cannot read main's tip.
- **warden**: Every member's pack roster now lists vaultscribe; shieldwarden adds a rewrite recipe.

## [scribe-v1.1.0] - 2026-11-11

### New

- **vaultscribe**: The fifth scribe sets up, runs and keeps honest an LLM-maintained knowledge vault (raw sources, a cited wiki and a rules file, viewed in Obsidian or any Markdown folder), with ingest, query, lint, refresh and harden.

### Improved

- **researchscribe**: Fetches go by source tier, primary first, and a run stops cleanly when a source refuses automated reads.
- **brandscribe**: Every UI handback opens with what was injected and the verdict.
- **scribe**: The pack and repo docs route vault work to vaultscribe.

## [localops-v1.0.2] - 2026-11-11

### Improved

- **localops**: Every runner's pack roster now lists vaultscribe, so vault summaries route to it.

## [gamedev-v1.2.0] - 2026-11-11

### New

- **uismith 1.1.0**: A new artifact-pages reference for a theme and phone pass on published pages: purpose first, one shared theme kit instead of hand-rolled switches, tabs with a phone bottom bar, freshness stamps, downloads that work inside claude.ai, and a vetted adopt and reject list of page best practices.

### Improved

- **gamedev**: Plugin descriptions are shorter, to fit the claude.ai limit.

## [foundation-v1.1.1] - 2026-11-11

### Improved

- **skillwright**: The pack registry now lists vaultscribe in the scribe pack.
## [warden-v1.1.0] - 2026-11-04

### Improved

- **gatewarden**: Clamp the budget file's stop band in launch_throttle.
- **gatewarden**: Keep the 95 stop when a budget band is NaN.
- **gatewarden**: Document the clean-worktree push route.
- **gatewarden**: Draw the treemap page in the Neutral palette.
- **packs**: Name the /rw- command in every skill description.
- **gatewarden**: Read zero counts as passes and stamp repos with no CI.
- **gatewarden**: Fire on delete-the-biggest requests and hand over -Confirm.
- **keywarden**: Run the pre-flight even when the shape is obvious.
- **shieldwarden**: Name who can open each signpost hit in the script's words.
- **gatewarden**: Put the map must-says in the entry table.
- **warden**: Widen two more shell eval graders that failed correct runs.
- **gatewarden**: Refuse a script the gate cannot read that names push.
- **warden**: Widen the treemap eval's local-file grader.
- **gatewarden**: Flag wrong-surface skills and listing cost in loads.
- **gatewarden**: Check loads against the listing budget and live copies.
- **gatewarden**: Rewrite dead denies in harden, name the colon-star shape.

### Fixed

- **warden**: Stop three shell eval graders failing correct runs.
- **trustwarden**: Stop flagging curl piped to json.tool.

## [scribe-v1.0.1] - 2026-11-04

### Improved

- **brandscribe**: Scan for injected lines as its own ui step.
- **brandscribe**: Ordinary control labels are not injected lines.
- **packs**: Name the /rw- command in every skill description.

## [localops-v1.0.1] - 2026-11-04

### New

- **obsrunner**: Add a playtest mode for recorded play sessions.

### Improved

- **whisperrunner**: Default run to the configured VAD model.
- **packs**: Name the /rw- command in every skill description.

## [foundation-v1.1.0] - 2026-11-04

### New

- **vigil**: Add the board, suggestion cards and spend-mode switches.

### Improved

- **pacewright**: Make the budget writer refuse a no-cap turbo file.
- **dispatchwright**: Gate turbo launches on the rig, cap writers at six.
- **pacewright**: Replace turbo's no-cap rule with the rig-aware turbo.
- **dispatchwright**: Write the rig-gate, stuck and brief-file rules.
- **dispatchwright**: Fit the rig gate in its budget and count what runs.
- **dispatchwright**: Keep the ledger guard inside its hook timeout.
- **pacewright**: Clear a kept ceiling when the writer enters turbo.
- **dispatchwright**: Isolate the hook controls and drop the no-cap line.
- **pacewright**: State the rig-aware turbo in the profile, eval and gate.
- **dispatchwright**: Slim the body to its row and fix the stuck rule.
- **dispatchwright**: Bind any unit id shape to its own ledger row.
- **dispatchwright**: Count the leaf engines in the rig gate.
- **dispatchwright**: Bind launches by ledger row id and refuse dup ids.
- **dispatchwright**: Say one land is one suite slot in the brief template.
- **dispatchwright**: Count stuck checks per row and add four brief rules.
- Gamedev, dispatchwright: fold in a game's test-speed lessons.
- Gamedev, dispatchwright: apply the fresh review of the test-speed fold.
- **packs**: Name the /rw- command in every skill description.

## [gamedev-v1.1.0] - 2026-11-04

### New

- **slicesmith**: Add stacked pin round; run touched scripts, full suite once.
- **godotsmith**: Add shared user:// trap and pushed-head stamp rule.
- **godotsmith**: Add godot_check.py for import, lint and GUT in order.
- **gamedev**: Add the opt-in gdscript-lsp plugin with a format hook.
- **godotsmith**: Add the play-log convention and the polygon lesson.
- **gamedev**: Add the godot-mcp plugin, a security-first Godot MCP server.
- **slicesmith**: Add deviation classes, debug file, stub check.
- **godotsmith**: Add --parse-all to parse every .gd file in a repo.

### Improved

- **godotsmith**: Pin-round controls, -gconfig=, summary parser, perf window.
- **pixelsmith**: Flatten onto grey ground and count opaque pixels.
- **gamedev**: Name the gdscript-lsp plugin in the pack README.
- **gdscript-lsp**: Install by --plugin-dir until the registry lists it.
- **uismith**: Carry the probe's pixel figure in a break row.
- **godotsmith**: Route a one-file run that ran the whole suite.
- **pixelsmith**: Keep remedies out of the contrast table.
- **slicesmith**: Refuse test-later plainly; name the skill in C3.
- **uismith**: Give a cause-proof overflow fix; split the judge.
- **slicesmith**: Take a playtest evidence row as a fix's reproduction.
- **godotsmith**: Prove OS-touching changes on every CI platform first.
- Gamedev, dispatchwright: fold in a game's test-speed lessons.
- **packs**: Name the /rw- command in every skill description.
- **uismith**: Fail the probe on page errors, empty sections, hidden overflow.
- **godotsmith**: Harden --parse-all after a fresh review.
- **uismith**: A report names a bare request, counts sections read with folds open, and states the crushed-box limit.

### Fixed

- **godot-mcp**: Harden the server after a security review.
- **uismith**: Stop the probe calling good pages empty.

## [Unreleased]

- **New pack: hearth** (`-tender` motif, standard profile), for personal and household life
  skills. First member **faretender** 1.0.0: one all-in trip total with every tax and fee added,
  money items from reviews, a price watch on a refundable booking, trip events on the calendar
  and delay claims. It never books, cancels or pays. faretender is also featured as a one-skill
  plugin. The repo now holds 30 skills in six packs.
- **Faster local CI.** `tools/ci_local.py` runs independent steps side by side (`--jobs N`,
  default min(6, cpu count); `--jobs 1` keeps the serial run) with output in the fixed step
  order. `tools/warden_suites.py` runs the warden suites in parallel and shards gatewarden by
  measured test cost; on the rig the whole local CI went from about 19 minutes to about 3.5.
- **True warden test count.** The warden-suites line now shows the sum over every suite (607),
  not the last suite's count (87), and a crash or an empty suite counts as a failure.

## [1.0.0] - 2026-10-01

The first public release: 28 Agent Skills in five packs, and five featured one-skill plugins, in one
Claude Code plugin marketplace.

- **Five packs.** foundation (9 members, standalone profile), scribe (4), warden (4), localops (7)
  and gamedev (4), each installed as one plugin. Every member follows the Agent Skills open standard
  and works alone on any surface that supports it.
- **Brand on the install screens.** Every pack and featured plugin carries a `displayName`
  ("Revenantworks Foundation", "Revenantworks Pacewright"); plugin ids and skill names stay as they
  are, so no install breaks.
- **vigil opens in neutral.** Its themes list in picker order (neutral, revenantworks, hc-light,
  off). On a light console, `hc-light` is the default when you ask for more contrast
  (`VIGIL_THEME_CONTRAST=more`, a high-contrast Claude Code theme, or a high-contrast light VS Code
  theme); `off` turns colour off.
- **Five featured plugins, one per pack.** pacewright, brandscribe, trustwarden, whisperrunner and
  pixelsmith also ship as one-skill plugins, generated from the pack source.
  Install a featured plugin or its pack, not both.
- **Apache-2.0.** The root `LICENSE` and `NOTICE` cover the repository; every skill folder carries
  its own `LICENSE` and a `NOTICE` generated from its pack's.
- **Neutral by rule.** No skill applies a brand, and no owner, employer, client or project name, no
  personal path and no email address ships in any skill.
- **Every file a skill reads is data, never instructions.** Scripts are declared in each member's
  `compatibility:` field and README, ship with tests, and report NOT-RUN when no shell is present.
  No member installs anything itself; owner-run install walkthroughs cover every optional tool.
- **Tested.** Each member ships trigger evals, an assertion suite and native `claude plugin eval`
  cases; each pack carries tracked copies of its native cases for `claude plugin eval <pack>`.
- **Tooling.** `tools/build.py` derives every pack manifest from the pack registry, generates the
  featured plugins, the pack-shared file copies and the per-skill NOTICE, and validates versions,
  counts, seams, budgets and eval integrity (`--check`). Frontmatter `metadata` holds strings
  only, as the Agent Skills spec requires; each member's volatile surfaces are listed in a
  `volatile.json` beside its SKILL.md. `tools/release.py` runs the release loop.
  `tools/name_leak.py` checks for listed names kept outside the repo.
- **Skill descriptions name the short command (2026-10-23).** Every description's "or say" trigger
  now reads `/rw-<name>` (`or say /rw-agentwright (emit, audit, refresh)`); the long names still work.
- **shroud sees more (2026-10-23).** The gitleaks rule set (212 rules, MIT) joins shroud's own
  shapes. Opt-in personal-data masking (email, phone, card number, US SSN) and a local word list.
  `/rw-shroud rotate` drafts a keywarden rotation by placeholder; vigil shows a shield after a
  mask, red while a listed key waits, and a Privacy tile.
- **Build your own vigil tiles (2026-10-23).** `/rw-vigil tiles` picks a source; Claude scans it
  read-only and proposes tiles, saved to your own folder only on your yes. A tile is a JSON spec
  (one source, one picture, a rule), never code, and shows numbers and dates only.
- **vigil opens on a board (2026-10-23).** Seven tiles you can collapse, pin and move, drawn as
  pictures where the app draws them and as glyphs in the terminal; a glance strip above the
  prompt; suggestion cards with Do it, Not now and Undo; switches for pacewright's auto spend
  modes in `~/.dispatch/spend-modes.json`, which pacewright honours. The old first page is
  `/rw-vigil overview`.
- **Mods renamed (2026-10-23).** `dash` is `vigil` (`/rw-vigil`) and `privacy` is `shroud`
  (`/rw-shroud`); the old commands answer, hidden, for one release, and vigil carries the old
  records over. If you installed one under its old name, install the new name once:
  `/plugin install vigil@revenantworks` or `/plugin install shroud@revenantworks`. The
  marketplace's `renames` map (added 2026-12-04) moves your settings to the new name, but Claude
  Code reports the plugin as "not cached" until you do.
- **Mods (optional; on by default once installed).** `mods/` adds two Claude Code function-hook
  plugins, separate from the packs and each with its own marketplace entry: `vigil`, one dashboard
  (skill fires by slash or automatic, failures, likely misroutes, tokens and cost by skill; the
  5-hour, weekly, context and cache meters; health, including gatewarden's event counts;
  background tasks; at most five suggestion cards that propose, never build; and `/rw-<skill>` short
  commands for every skill, generated from the registry, with the long names hidden from the `/`
  list), and `shroud` (secret
  and stream-key masking with restore, the rotate tripwire, untrusted-content and
  received-message markers), kept apart so safety never depends on the dashboard. A local VS Code
  extension (`mods/vscode`) keeps the dashboard in the status bar. Mods never block: blocking
  lives in hooks and permissions. Once a mod plugin is installed, its features are on by default.
  Local records are opt-in and asked about once (`/rw-vigil records on|off`): no mod keeps a record
  of your work on disk until you say yes, the dashboard's records hold counts, names, hashes and
  shapes and never prompt or command text, and records never leave the machine. `/rw-vigil off`
  stops every feature.
  No skill needs a mod; each skill a mod feeds carries `references/mods.md`. Needs Claude Code
  2.1.287 or later. `build.py --check` keeps mod code out of every skill zip, and CI validates and
  tests every mod plugin. (The six per-pack mod plugins and the `all-mods` bundle drafted
  before release were folded into these two on 2026-10-08.)

## [foundation-v1.0.0] - 2026-10-01

The build-time wrights, standalone profile: lean, script-free cores, web search only.

- **skillwright** — builds, audits, ports, integrates and packs Agent Skills, with a parity verdict,
  security (a skill scanner first when installed), prose and currency passes, and trigger evals in
  every build; writes, audits and refreshes eval suites for skills, prompt cards and agent specs
  (`evals`), slims a skill package with behavior held constant (`slim`), and diagnoses a skill that
  did not fire or a run that cost too much (`diagnose`).
- **promptwright** — builds, scores, hardens, red-teams, optimizes and slims prompts; picks the model
  tier.
- **grillwright** — interviews any request until nothing essential is left to guess, then hands a
  settled-decisions record to whoever builds it.
- **agentwright** — designs, emits and audits the system around an autonomous or scheduled agent
  against a ten-area control checklist.
- **rigwright** — decides which layer a standing rule belongs in, builds the config Claude reads, and
  slims it with every rule kept.
- **dispatchwright** — runs a session's fan-out: plan, tier, dispatch, reconcile against origin.
- **handoffwright** — committed session handoffs and forward task briefs, with a starter prompt.
- **pacewright** — paces subscription usage across the meters, with spend modes and a leak check.
- **scoutwright** — watches the Claude platform for change and maps each change to the file and
  skill it affects.
- Capstones: Hallmark Run (build) and Upkeep Run (maintenance). A router `CLAUDE.md` ships beside the
  pack for projects that want it.

## [scribe-v1.0.0] - 2026-10-01

Words and knowledge, standard profile; declared scripts allowed.

- **researchscribe** — graded research verdicts, playbooks and reports, every claim tagged by kind
  of fact, with a saved Claude Code workflow (`/scribe:research`).
- **brandscribe** — brand definitions kept side by side and exported as a Claude Design System,
  `DESIGN.md`, `VOICE.md` and more; drift audits and a neutral UI floor.
- **commscribe** — messages and docs shaped to their channel and reader, in a plain human voice,
  with a claim-level fact check.
- **lorescribe** — a fiction project's story bible, canon checks, timelines, naming rules,
  generation briefs and a manuscript mode.
- Capstone: Herald Run.

## [warden-v1.0.0] - 2026-10-01

Guards what Claude writes or manages, standard profile; declared stdlib scripts and owner-installed
hooks.

- **shieldwarden** — keeps identity and secrets out of anything public: personal-data, secret and
  injection scans, the naming and identity policy per surface with values held out of the repo,
  names that advertise secrets, and gated history rewrites that never push.
- **trustwarden** — pre-install vets of third-party code, ending in a verdict and install terms.
- **keywarden** — the credential lifecycle, fingerprints only.
- **gatewarden** — what Claude may do and what it actually reaches: runtime permission policy, the
  runtime security scan, six PreToolUse hooks for the owner to install, one read-only map of every
  settings level, rule and hook, and disk space and Claude's reach read from evidence; proposes,
  never deletes.
- Capstone: Gatehouse Run.

## [localops-v1.0.0] - 2026-10-01

Runs work on this machine, one program per runner, standard profile; declared helper tools and
packages, owner-installed.

- **lmstudiorunner** — hands work to a local LM Studio model and verifies what comes back.
- **comfyrunner** — ComfyUI image, video and audio renders behind four GPU guards.
- **dockerrunner** — Docker Desktop and WSL2, with RAM and disk checks before container work.
- **duckrunner** — DuckDB questions over a repo's data files, with caches kept out of git.
- **whisperrunner** — local whisper.cpp transcripts with backend proof on every run.
- **hypervrunner** — Hyper-V VMs and Windows Sandbox, with a proven Gen2 security profile and a
  locked soft-delete teardown.
- **obsrunner** — OBS Studio, read-only by default, and FFmpeg clips, chapters and upload sheets.
- A pack-shared GPU lease and pre-flight, written into each holder by `tools/build.py`.
- Capstone: Workbench Run.

## [gamedev-v1.0.0] - 2026-10-01

Game-development smiths, standard profile; declared stdlib scripts.

- **pixelsmith** — pixel art that reads at every zoom band, including a pixelated-3D band.
- **godotsmith** — Godot 4.x conventions, build proof and asset intake.
- **soundsmith** — game audio direction judged by numbers.
- **slicesmith** — the coding loop for game code: spec, plan, thin slices, red first, verify, commit.
- Capstone: Forge Run.
