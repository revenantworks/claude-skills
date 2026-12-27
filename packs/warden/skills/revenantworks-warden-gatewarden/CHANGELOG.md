# Changelog — revenantworks-warden-gatewarden

## [1.1.94] — 2026-12-27

- hooks: on Linux and macOS the go-live guard no longer refuses a search of a project's own obs-studio folder; it compared a path that starts with a slash with one that had lost it. Windows is unchanged

## [1.1.93] — 2026-12-27

- hooks: a word of many short quoted or bracketed parts can no longer hold a hook past its time budget; two patterns tried every split of it (CodeQL). What each hook allows and refuses is unchanged

## [1.1.92] — 2026-12-25

- hooks: a long text that outlasts the time budget is told again that one plain command was not judged and may run once more (0970); since 1.1.90 it was only told to shorten the command

## [1.1.91] — 2026-12-25

- The test of a text that outlasts the time budget takes a hook's own refusal as well. A hook that ends its own check before the clock's thread speaks refuses in its own words, which a busy machine showed for the go-live block and a pipe into a shell; the test then asks the same line with the full budget and wants the refusal there too. Test only: no hook changed.

## [1.1.90] — 2026-12-25

- Two forms that 1.1.85 names as read were read only in part, and are read whole now: a backslash at the end of a line inside a text that PowerShell runs (`iex '…'`, a script block), and an escaped string (`$'…'`) that a shell is handed, at every level and by the outbound guard as well.
- A heredoc's end word may hold any character, as in bash. A comment starts and ends where bash or PowerShell says, also right behind a bracket and at a lone carriage return; a `#` in a pattern (`[[ $x =~ ^(#|a) ]]`) is no comment.
- Where the reader is not sure of a line, the guards read it a second time by plain quote counting and refuse what either reading shows.
- The outbound guard has the 20-second time budget of the other guards. A text that outlasts the budget is refused when it runs something that was not read (`eval`, a decode call, a pipe into a shell), or, in the heredoc guard, when it follows a file with no end. The refusal says that a shorter command or a script file helps.

## [1.1.89] — 2026-12-25

- The harmless forms that 1.1.87 let pass now pass in their plain spelling only. `python <(echo '…')` wants each word of the `echo` in quotes and no option but `-n`. `timeout 60 tail -f x` wants a call that cannot run it again: no loop, no `watch`, no script that starts another.
- Neither form passes in a call that can give a name on it another meaning: a function of that name, an alias, `source`, `eval`, a changed `PATH`.
- `python -W <(echo x) y.py` passes again: the option takes the substitution for its value, and a script follows.

## [1.1.88] — 2026-12-25

- The go-live block goes by the folder now, not by the spelling of the search. It refuses any read of OBS's own folder that is not plainly harmless: a search, a wildcard, a link, a program or inline code that is given the folder, a copy or an archive of it. **So a backup of the whole OBS folder that Claude is asked for is refused; one you make yourself is not.** From a folder above it (the home folder, AppData) it refuses a read that goes down to the key file.
- 1.1.86 missed the folder behind PowerShell's `-Path` or in a variable. It also refused harmless lines, such as `docker ps | rg web` in the home folder. Both are right now, and the refusal says what passes.
- An option between the noun and the verb of `obs-cmd` or `obs-cli` no longer hides the verb either.
- `perm_audit.py harden` knows a hook of ours by the whole file name of the script it runs, so a hook of yours with a like name keeps its matcher. If it widens an entry that you had narrowed, its note gives the old matcher.

## [1.1.87] — 2026-12-24

- Three harmless forms pass the heredoc guard: `timeout 60 tail -f x` (a plain number up to an hour, no option), a comment on the command line that names a follow, and in Bash `python <(echo 'print(1)')` with one `echo` of literal words. The other guards read that program as they read `python -c`.
- `python -W <(echo x)` is refused: there the substitution is only an option's value, and Python waits for a program.
- The hooks page says that a hook on `Bash` also gets the commands of the Monitor tool (Claude Code 2.1.314 and later), and names the shell `dash` again where a rename had put another word.

## [1.1.86] — 2026-12-24

- The go-live block refuses a search that prints the stream key: the Grep tool's content mode, `grep -r`, `rg`, `findstr /s`, `Select-String`, or a file listing whose files are then read, on an OBS profile folder or a folder above it. A plain listing, a file filter that cannot match the key file, and OBS's own source code pass.
- An option in front of the start verb of `obs-cmd` or `obs-cli` no longer hides it.
- The hook runs on the `Grep` tool too. **If you wired it before,** run `perm_audit.py harden --add-hooks` once more: it adds the missing tool name to the entry.

## [1.1.85] — 2026-12-24

- The hooks read a line the way its own shell does. One quote read wrongly hid every command behind it, from all six command guards. Six kinds of lines did that: a `#` in quoted text taken for a comment; lines joined that the shell keeps apart (a comment or a PowerShell line that ends in a backslash); an odd quote that is only text (`echo it\'s`, an apostrophe in a heredoc); a heredoc mark in quoted text; quotes with escapes inside a quoted string (`bash -c "echo \"a\"; …"`, `bash -c $'…'`); and a program that reaches its interpreter in another way than `-c '…'`.
- A line that plain quote counting splits at other places than its shell is read both ways, and a guard refuses what either way shows. A few long scripts with an odd apostrophe in a comment are refused now where they passed before; the same script without the apostrophe was refused all along.
- The hooks page says what is still not read, and that a change to this reader is judged against bash and PowerShell's own parser.

## [1.1.84] — 2026-12-24

- the drive examples name no folder, as the repo's local-path test asks

## [1.1.83] — 2026-12-24

- hooks: a check that ran past its time budget says that a plain command was not judged and may run once more, not only to split a line that has nothing to split (0970)

## [1.1.82] — 2026-12-24

- Evals: the runs of the native suite stand in `evals/RESULTS.md`, one line a run, with the version, the CLI and the full model id. No text of the skill changes. A sentence that said nothing had run is gone.

## [1.1.81] — 2026-12-24

- work in a clone of another repo keeps that repo's denies; one live file has one staged copy

## [1.1.80] — 2026-12-24

- The hooks find the script behind a launcher with its own options, a redirection, a bracket, a reserved word or `+=`, and refuse a download handed to a shell through a process substitution, `<<<` or `iex`. A block of several readers piped into a shell is refused: write `cat a.sh b.sh | bash`. A script whose name only comes at run time (`echo x.sh | xargs bash`), or that stands behind a quoted value with an operator in it, stays unread.
- The go-live block refuses a stream that ffmpeg or gst-launch sends to an address.
- The work guard refuses a line that holds the words of a guarded shape when its check crashes or runs out of time; it passed before.
- The outbound guard follows names through variables, joined short flags and a file the same line overwrites.
- The push gate reads an SSH host alias as the GitHub repo behind it, so the rules for public branches apply there.
- `explain` says ALLOW only for a line it read in full; `layout` reads hook matchers and plugin names as Claude Code does; `map` takes a size cap that YAML reads as text.
- `audit` names a path rule as dead that starts with a variable (`%APPDATA%/…`, `$HOME/…`), and `harden` writes the live form.
- The Hyper-V lock keeps a refused call's arguments out of its log, and long lines of brackets or dots are read in one pass.
- The hooks page says how a change to the way a line is read is judged: old and new hooks side by side, on real lines.
- The description is 169 characters shorter; SKILL.md and both hook pages name every rule that refuses in every mode.

## [1.1.79] — 2026-12-24

- the push gate and the CI stamp have their own page, references/push-gate.md, and both hook pages drop the build history

## [1.1.78] — 2026-12-24

- A push test run names every line that failed.

## [1.1.77] — 2026-12-24

- A byte that is not UTF-8 in the event no longer opens a hook, and private names with accents match.

## [1.1.76] — 2026-12-24

- The sed test is skipped where GNU sed cannot run.

## [1.1.75] — 2026-12-24

- a version print of a large python or node executable is not an unread script

## [1.1.74] — 2026-12-24

- the go-live hook passes background ffmpeg measurements and a version print

## [1.1.73] — 2026-12-24

- the push gate passes a PowerShell foreach that only reads files

## [1.1.72] — 2026-12-24

- push_gate preflight refuses a merge commit, a secret shape or a push over --max before the CI starts; --dry does only that part

## [1.1.71] — 2026-12-23

- ci_stamp writes the command's output to its log as it comes, not block by block, and closes each step with a line naming its exit code and seconds; two reference lines follow the forced copy and the mod check

## [1.1.70] — 2026-12-23

- Tests: a loaded machine cannot kill a hook run in the test process, and a hook past its budget fails its own case by name.

## [1.1.69] — 2026-12-23

Two limits written down in `references/hooks.md`; no behaviour change.

- Endless commands the heredoc guard does not refuse.
- Why the hooks' state folder does not follow `CLAUDE_CONFIG_DIR`, and what moves it.

## [1.1.68] — 2026-12-23

The installer copies every hook file or none.

- One live file edited on the rig now stops `install_hooks.py` before the first copy (exit 2). It used
  to skip that file and install the rest, which could leave new hooks on an old `hooklib.py`.

## [1.1.67] — 2026-12-23

No environment variable switches a hook off.

- `RW_MOD_<ID>=1` stood six hooks down, hard rules included, for a mod that never shipped. The check
  is gone; a leftover value changes nothing.

## [1.1.66] — 2026-12-23

The push gate, the work guard and the heredoc guard see the command behind an assignment whose value
holds a command.

- In `x=$(rm y) ./run.sh` and `x=$(rm y) git reset --hard` the words of the value were read as the
  command, so what follows them went unchecked. Both are now read (`hooklib.after_values`).

## [1.1.65] — 2026-12-23

The push gate and the work guard refuse two harmless lines fewer.

- `bash <script>` passes when the script holds a lone `case` pattern such as `/*)`; a `/*` that can run,
  and a push behind the pattern, stay refused.
- `gh pr merge --help` beside `gh pr checks` passes; any merge with another argument stays refused.

## [1.1.64] — 2026-12-23

The Hyper-V lock no longer refuses three harmless kinds of line and says what triggered it.

- A script that lists disk files on one line and deletes a named text file on another passes; a delete
  of a variable, a glob, a folder or a disk stays refused (0392, 0884).
- A lone `.` among the arguments of a reading program is no dot-source, and `&&` inside a quoted awk
  program is no run-time command.
- The refusal of a command built at run time quotes the call.

## [1.1.63] — 2026-12-23

- joins the hook fixes and the page fixes of the audit; the live-probe case brings the folder it looks at

## [1.1.62] — 2026-12-23

Instructions, counts and the parity register match what the skill ships.

- `hooks` and `capreview` read sections of `hooks.md`, not the whole file.
- The compatibility line names `perm_friction` and `perm_attack` and says that `refresh` reads the web.
- The list of hard rules, the list of what `harden` changes, the count of hook files and the exit codes
  of `cap_review` are complete.
- `loads.md` gives the fix for a skill that arrives in a claude.ai plugin (`<name>@synced`).
- `friction.md` has a contents list; private log numbers are gone from the reference pages.
- `SOURCES.md` lists AgentShield, claude-permissions-audit, ccperm and the native commands.
- A PowerShell deny written `*words:*` no longer counts as a twin; it can match nothing.

## [1.1.61] — 2026-12-23

The two dated rule pages were read again, and `footprint` counts a user-level `/path` grant.

- Security: a `/path` rule starts where its settings file is stored, so a user-level
  `Read(/secrets/**)` protects no project folder. `evidence-sources.md` said otherwise.
- `footprint` lists a `/path` allow rule of the user file under the Claude folder; it was left out.
- The native cleanup command is `claude purge` (before 2.1.288: `claude project purge`).
- `rule-grammar.md`: hook matcher characters, MCP parameter rules, `xargs`, `Grep(path)`, UNC reads,
  drive letters, and what runs before a folder is trusted.
- Desktop and Cowork transcripts stay at any age unless their own setting is set.

## [1.1.60] — 2026-12-23

`audit` finds path rules that start with a drive letter, and `explain` says where the deciding rule stands.

- Security: a `Read`, `Edit` or `Write` rule on `C:/...` matches nothing. `audit` reports it as
  `dead-tool-rule` with the `//c/...` form, and `harden` writes that form for a deny.
- `audit` and `harden` accept a wider PowerShell deny as the twin of a Bash deny.
- `explain` prints the path and line of the deciding rule, marks a file of the launch folder and says
  when a bare file name matches at any depth.
- `explain` runs a probe only where a sandbox runs, and is run on a command before it is offered.

## [1.1.38] — 2026-12-23

- The push gate no longer refuses a read-only xargs line for its quoted search pattern
  (`find … -not -path '*/__pycache__/*' | xargs -0 cat`). Only `*` or a relative `<folder>/*` that the line
  writes in quotes everywhere passes, and not on a line that also runs a shell; the rest stays refused.
- `git subtree push` is refused: it sends a commit it makes at run time, so its range cannot be read.
- `hooks.md`: the gate's limits name three push routes it does not read, and four stale lines are right.

## [1.1.37] — 2026-12-23

- The work guard now reads what runs inside `$(...)`, `<(...)` and backticks, and a heredoc body piped on
  to a shell (`cat <<EOF | bash`). A `<<` inside quotes or a comment no longer hides the lines after it.
- A forced switch that names no path (`git checkout -f`, `git switch -f`, `--discard-changes`),
  `git read-tree --reset -u`, `git restore ':(top)*'` and `git checkout <commit> -- .` over staged work are
  refused when the tree has changes; `git reset --merge` is refused like `--hard`.
- `git worktree add`, `remove` and `move` drop the branch record of the folder they name, so a commit in a
  worktree made again at the same path passes.

## [1.1.36] — 2026-12-23

`outbound_text_guard` reads every file a `gh` line sends and stops refusing plain reads.

- Security: the body file is found with a quoted path, `-Ffile`, `/v/…` paths, after a `cd`, and through `$PWD` or a literal variable; `--input`, `@file` fields, `< file`, gist files and a `cat` or `Get-Content` that feeds the call are read too. A file argument that cannot be read refuses the call unless the same line writes it in plain sight.
- Security: `gh` counts by a quoted name, a full path or with flags before the verb, and `new`, `close`, `merge`, `reopen`, `gist create|edit`, `repo create|edit` and `release upload` count as writers. So do the MCP tools `merge_pull_request`, `delete_file`, `create_branch` and `sub_issue_write`.
- A `gh api` read, a `cd` into a folder named like an entry and an `echo` beside the call are no longer refused.

## [1.1.35] — 2026-12-23

The call cap counts calls made at the same time, and the launch throttle judges each meter alone.

- Security: `call_cap` undercounted when a subagent made several calls at once, so a unit could run
  past its cap. Each call now adds one byte to the agent's file, and the size is the count.
- An end line counts every hook refusal in the transcript, also when the text says `command hook N`.
- Count files untouched for a week are removed when a subagent ends.
- Security: a figure `launch_throttle` cannot read no longer hides the other window; the note names
  it. A window whose reset time has passed is not enforced.

## [1.1.34] — 2026-12-23

`loads` no longer offers to uninstall a whole pack to clear one spare copy of a skill.

- When one copy is alone in its plugin, that is the only removal named. When both plugins carry
  other skills, each removal says how many go with it, the smaller loss first.
- The report says that the copies the desktop app passes in are not checked.

## [1.1.33] — 2026-12-23

Three false answers from `map` and `drift` are gone.

- `drift` on two single files with different names compares them, not their names, and a Windows
  line ending at a 64 KB edge no longer reads as drift.
- `drive_rules` gives `checked_depth` and lists under `partial` each rule that a deeper folder could
  still break. A rule with a missing or unreadable key is an error (exit 4) that names the rule.
- A WizTree import leaves out a neighbour folder whose name starts like the scanned one.

## [1.1.32] — 2026-12-23

The report scripts follow a moved user folder, and `layout` reports only hooks that really run twice.

- `audit`, `friction`, `layout` and `footprint` read `CLAUDE_CONFIG_DIR` when it is set, and each
  names the user folder it read.
- `layout` no longer calls one script wired on Bash and on PowerShell a double, nor the identical
  entry in two settings files (that runs once). It does report two different entries for one tool
  and a plugin's own copy beside a settings hook.
- `layout` reads the hooks of the plugins that are on, from their install record or in place for a
  local marketplace. With no record it lists the cache and marks each row `cached, may be inactive`.
- `layout` names a hook written as `command` plus `args` by its script.

## [1.1.31] — 2026-12-23

Security: `explain` and `audit` match rules the way the permissions page describes, and stop where they cannot.

- Matching: `~/`, `//c/`, `/path` (from the settings file's own project), a bare name at any depth, `*` inside one segment, MCP server and tool globs, exact `domain:` hosts, `:*` as a word prefix, PowerShell aliases, and a `Read` deny on Edit and Write. Many of these printed "default" for a call a deny blocks.
- Commands inside `$(...)`, backticks, subshells, loops and PowerShell blocks are decided on their own.
- `explain` exits 3 and names the rule when a form it does not model (`Agent(model:...)`, a `!` carve-out, `C:/...`) could decide the call.
- A settings file that is missing or is not valid JSON stops `explain` with exit 3; `audit` stops on a missing `--settings` path.
- `harden` on Windows moves a tracked `ask` to `deny` before it writes the PowerShell twins, so the moved rule gets one.
- A token in a hook command, a hook url, a hook argument or a rule no longer reaches the output of `audit`, `harden` or `explain`.
- `audit` reads a hook's `args` with its `command`.

## [1.1.30] — 2026-12-23

Security: `footprint.py` no longer proposes a folder a live session may own.

- Scratch folders: all three temp layouts are read. `<project>/<session>` and `<16 hex>/<session>` are matched on the session id against the transcripts of every project; `s/<number>` names no session, so it is one row with its size and no proposal. A folder with a file younger than 7 days, or one that cannot be read, is never proposed (before, every folder in the two newer layouts was).
- A transcript or `.claude.json` entry whose drive, share or mounted disk is not connected is an `offline-source` row with no proposal, not a purge.
- A `settings.local.json` beside the user settings file no longer counts as a grant: Claude reads that name from a project folder only.
- The summary line counts and sums only rows that carry a proposal.
- Text: `reach.md`, `evidence-sources.md`, `proposal-format.md` say the same; `mods.md` names the one thing shroud refuses.

## [1.1.29] — 2026-12-18

Security: the two R16 guards always end in a decision, and the names list closes three gaps (review S8-06, part of S8-07).

- `heredoc_guard.py` refuses (exit 2, one-line reason) when it cannot decide: a missing or broken `hooklib` at import, a crash before or outside its check, and a crash with no stdin hit (before, the last allowed and the others ended in exit 1, which lets the call run).
- `outbound_text_guard.py` ends in exit 0 or 2 on every path. A missing or broken `hooklib` no longer ends in exit 1: the guard reads the event itself, refuses an outward writer and allows every other tool (the R16 split). Where even the tool cannot be told (a crash before the event was read, or in the writer test), the call is refused.
- `outbound_text_guard.py`: a list that `WARDEN_NAMES_FILE` names but that is empty or holds only comments refuses outward writers, the same as a missing one. A byte order mark at the start of the list is stripped, so the first entry matches. With the variable unset the guard stays off, as before.
- `outbound_text_guard.py` checks the whole list as one compiled pattern (a prefix tree of the entries; the same whole-word, any-case rule). A 5,000-entry list over a 1 MB command now takes about 0.2 s (53 to 66 s before).
- Tests: new `CannotDecideTests` in `scripts/test_hooks_fail_closed.py` (no hooklib, a broken hooklib, crashes mid-check, a crash before the event is read) and `NamesListStateTests` in `scripts/test_outbound_text_guard.py` (empty, comment-only and blank lists, a BOM, many entries keeping the whole-word rule, a 5,000-entry list under 5 s). No existing assert changed.

## [1.1.28] — 2026-12-18

Security: two guards fail closed instead of open (red-team R16).

- `heredoc_guard.py` refuses input it cannot read: an event that is not a JSON object, or a shell call with no command string. One-line reason, rule `heredoc_guard.input`, hard. Before, such input was allowed. The raw-text stdin refusal keeps its own reason and runs first.
- `outbound_text_guard.py` keeps its off switch: with `WARDEN_NAMES_FILE` unset and no `~/.warden/wordlist.txt` it allows with the "not checked" warning, as before. A list that `WARDEN_NAMES_FILE` names but that is missing or unreadable now refuses outward writers (`gh` text commands and GitHub MCP writers) and allows every other tool. An unreadable event that reads like a writer, and a crash, take the same split, so a crash never blocks every tool. The crash path decides "outward writer" without hooklib.
- Changed asserts (named by the fix brief): `test_hooks.py` `test_unreadable_event_is_matched_as_raw_text` now expects a refusal for unreadable input; `test_outbound_text_guard.py` `test_missing_list_allows_with_a_warning` now expects a writer refused for a missing configured list and a non-writer allowed.
- Tests: new `scripts/test_hooks_fail_closed.py` (unreadable inputs, missing and unreadable configured lists, the unset off switch, crashes through a harness, and a timing check: each guard refuses input at the 256 KB cap well inside its registered 30 s timeout).

## [1.1.27] — 2026-12-18

Security: the push gate's stamps are signed (red-team R6).

- `ci_stamp.py` (CI pass) and `push_gate.py intend` (push intent) were plain JSON, so any process that could write a file could name the push's head and clear the gate with no CI run. Both now sign through hooklib's one keyed door: HMAC-SHA-256 under the install's `hooks.key`, over every field in canonical form (sorted keys, compact, ASCII) plus the file's kind. The stored file names its format and algorithm (`stamp_format`, `mac_alg`).
- The gate (`check_push`, and `preflight` reading its stamp back) checks the signature in constant time before it trusts any field. No signature, a changed field, another key, or no key file counts as no stamp: the existing no-intent or no-CI refusal fires and says to run the command again. Force, range, head-mismatch and no-intent refusals are unchanged.
- No key: install makes no key; the first hook or writer run makes it. A gate with no key file to check against refuses (fails closed).
- Upgrade note: stamps and intents written before this version are unsigned and are refused after it. Run the stamp and intend commands again.
- Known limit: a process that runs as the user can call the stamp writer or read the key. The signature stops a plain file write, not code.
- Tests: new `scripts/test_hooks_stamp_sign.py` (unsigned stamp and intent, a field changed after signing, a dropped signature, another key, no key, the writer's own stamp for its exact head only, preflight, and the neighbouring refusals). The test writers now use the gate's scratch state folder, so tests never use the install's own key.

## [1.1.26] — 2026-12-18

Public-repo hygiene: no account name in a shipped file.

- `references/friction.md` and `scripts/test_perm_friction.py` named an account handle as an example folder word; both now use the neutral `ExampleOrg` (the test still checks that a mixed-case letters-only folder word in a real path prints unredacted). New `scripts/test_no_account_name.py` counts that handle over the member tree (2 before, 0 after) and holds it only in joined parts.

## [1.1.25] — 2026-12-17

Permission review 2026-12-17, lane A: narrower false refusals; every attack fixture and bypass test still refuses.

- heredoc_guard.stdin: `python -` fed by a closed heredoc with a body passes, as do a pipe from a known producer (fix round, below), a `<` file and a `<<<` here-string (owner 2026-12-17; replaces the 2026-11-04 "full heredoc stays refused" limit). No feed, `< /dev/null`, an empty or unclosed heredoc, a pipe from an unfed `cat` or `tee`, and a bare `python3 <<'EOF'` (the REPL branch) stay refused, and the raw-text fallback still refuses every shape. The refusal now says what counts as a feed. New `scripts/test_hooks_heredoc_fed.py`.
- heredoc_guard (backslash rule): a quoted delimiter (`<<'EOF'`, `<<"EOF"`) that the shell itself reads keeps the body byte for byte and passes; inside an outer string or another heredoc's body it is refused as before.
- push_gate: the quoted pattern of `grep`, `egrep`, `fgrep`, `rg` or `Select-String` is text when every flag is known, no variable stands where a flag could, the line gives no input, nothing is written to a runnable file (observation 0850) and, since the fix round below, only a text reader follows it in the pipe. A script argument and a run-time program name that hold the words stay refused on purpose.
- golive_block and hyperv_lock: the hint words read on a line built at run time keep a word edge. `stream` no longer counts inside git's upstream spellings (narrowed to the exact ones in fix round YA, below; 102 refusals of `--set-upstream` and `@{upstream}` in the review); `snapshot` and `checkpoint` count at the start of a word or after `vm` or `system`, ending the word or followed by `s`. Every go-live request, stream-key route, Hyper-V destroy cmdlet, disk file and WMI name is still refused.
- compact_gate: the refusal's second line names the file (`file: <path>`, home shown as `~`). File tools now log a keyed fingerprint of the normalised path (`hooklib.event_fingerprint`), never the path; it was blank, so one nudge silenced every file. Nudge is once per file.
- call_cap: docstring and references/hooks.md say the settings entry carries no `onFailure` key, as perm_audit's `harden --add-hooks` writes it; an `onFailure: block` on matcher `*` turns a hook that cannot start into a refusal of every tool.
- scripts/test_hooks_word_edges.py (new, 14 tests): the word edges both ways, the compact-gate file name, and the file-tool fingerprint.
- New entry `friction` (where approval prompts, denials and hook refusals come from, and a staged settings file that asks less). `scripts/perm_friction.py` counts them over N days by tool shape (the program, plus its subcommand only when that word is on the program's known list), cause, `ask` rule, permission mode and hook, every printed rule, path and reason redacted; a session that recorded no mode counts as `unknown`, and a hook attachment named by inline command text prints as `<inline>`. `--remove-ask RULE` says what decides once that `ask` is gone, per mode in the sample; an `ask` on a destructive shape stays "keep" while a bypass or unknown-mode session is in it. Exit 3 NOT-RUN; exit 4 when transcripts hold no known record shape or no `permissionDecision` record, never a zero. `scripts/perm_attack.py` lists the lines a staged allow lets in that the live file stopped, reports a whole-tool shell allow as itself the finding (exit 1), exits 3 when no allow could be probed, and says to probe only a harmless twin of a line. New audit rule `wildcard-allow-destructive`. New `references/friction.md` (steps, review brief, install line); `evidence-sources.md` documents the `permissionDecision` record; `bypass-shapes.md` and the `explain` entry now say to probe only a harmless twin, never the destructive line. New `scripts/test_perm_friction.py` (16 tests) and `scripts/test_perm_attack.py` (14); `test_perm_audit.py` gains the new rule's tests.
- push_gate, W2 follow-up: `xargs` or GNU `parallel` whose replace string (`-I R`, `-i`, `--replace`, BSD `-J R`, parallel's `{}` and kin) stands in the program name or a word before the verb, on a line that names push, is refused as a run-time program name is, and so is `parallel` with no command word (it runs its input lines). `rg --pre X` is read as running X on every file it searches: a shell, a run-time name on a line that names push, or a script on disk whose code names push is refused, and `rg --pre` no longer counts as a plain printer. New `scripts/test_hooks_push_words.py` (44 tests).
- Fix round after the cold review (RA): heredoc_guard.stdin counts a pipe as feeding `python -` only from a known producer with its own input in view: a printer (`echo`, `printf`, `Write-Output`), a reader that names only files (`cat`, `type`, `Get-Content`), or a filter (`sed`, `head`, `grep`, `tee` and kin) fed by a `<` file, a closed heredoc with a body, a `<<<` word or a fed producer up the chain. Any other program, a group, a subshell or a variable as the command word is not a feed, so `python gen.py | python -` and `git show HEAD:x.py | python /dev/stdin` are refused again. push_gate blanks a searcher's pattern only when what follows it in the pipe only reads text (`head`, `tail`, `wc`, `sort`, `uniq`, `cut`, `tr`, `cat`, `less`, `more`, `column`, `nl`, `Select-Object`, `Sort-Object`, `Measure-Object`, `Out-String`, `Format-Table`, `Format-List`), with no flag that writes or runs; a search whose pattern names `git push`, piped into anything else, is refused with the program named.
- Fix round after the final review (YA, F1): push_gate never counts a writer as a text reader. A searcher whose pattern names a push, piped into `tee`, `Out-File`, `Set-Content`, `Add-Content`, `Tee-Object`, `sponge`, `dd of=`, or into a reader whose output goes to a file (`| head -1 >> .bashrc`, `| sort > x`), is refused again, as on 1.1.24; a reader's copy onto a stream (`2>&1`) or to `/dev/null`, `$null` or `nul` still passes, and so does a search redirected on its own (`grep ... > hits.txt`). The RA pass-tests for `tee -a notes.txt`, `Out-File` and `Set-Content` flip back to refusals. New `scripts/test_hooks_still_refused.py`: the reviewers' refused lines, one sub-test each, grouped per hook.
- Fix round YA: hyperv_lock's `snapshot` and `checkpoint` hint words count anywhere in a word again, a left join included, so on a line built at run time `-restoresnapshot`, `restorecheckpoint`, `-deletecheckpoints`, `vmrun deletesnapshot`, `DestroySnapshotTree`, `websnapshots` and a backslash path ending in `\Snapshots` are refused again. Only a lower-case English ending glued on the right (`-ing`, `-ting`, `-er`, `-ers`) keeps the word out, so `checkpointing.md` and `autocheckpointer.log` still pass; `mysnapshot_cache` and `.pysnapshots` flip back to refusals.
- Fix round YA: golive_block's `stream` hint counts anywhere in a word again; only git's exact upstream spellings are blanked first (`--set-upstream`, `--set-upstream-to`, `@{upstream}`, `@{u}`, `upstream/<branch>`, a remote named `upstream` as a whole word). On a line built at run time `warmupstream.py`, `setupstream.py`, `shutdownstream.js`, `downStreamer.js`, `client.start_upstream`, `UPSTREAM.js` and `--upstream` are refused again; the W3 pass-test `git diff downstream/main` flips back to a refusal.
- Fix round YA: heredoc_guard.stdin no longer counts as a feed a pipe from `write` or `awk`/`gawk`, a printer of `$input`, a reader of a Windows device (`COM1`, `LPT1`, `PRN`, `AUX`, with or without an extension), or a stdin taken from another descriptor or closed (`<&3`, `<&-`, `<>`), on the Python call or up the pipe; `python - < COM1` is refused too. Each passed after the RA round and was refused on 1.1.24. The refusal no longer says "no pipe" when a pipe is there: it names the producer rule (a `<` file, a closed heredoc with a body, a `<<<` word, or a pipe from a known producer with its own input in view).
- Fix round YA2 (verifier ZA): perm_friction names a quoted program path by its base name only; a quote left open or a base name that is not a plain program word prints `<prog>`, a script file `<script>`, so no folder word leaks into a shape. Every perm_attack line, text or JSON, goes through perm_friction's one redaction door. perm_friction says NOT-RUN (exit 3) when the transcripts folder is not there or when no event row can be read (no JSON, or no numeric `at` time); some unreadable rows among good ones show as `rows_unreadable` and "N row(s) not read". perm_attack says NOT-RUN (exit 3) and names the file when an `--also` file cannot be read. `test_perm_friction.py` 16 to 21 tests (`test_events_alone_are_data` now passes a transcripts folder, since a missing one is NOT-RUN), `test_perm_attack.py` 13 to 15.
- Fix round YA2: push_gate counts bash `>&word`, `1>&word`, `&>word` and `&>>word` after a text reader as output to the file `word`, so a search whose pattern names a push, piped into `head >&.bashrc` and kin, is refused again (ZA N01, N02, N03, N13, N16). A stream copy (`2>&1`, `>&2`), a close (`>&-`) and a null target still pass. `test_hooks_push_words.py` 48 to 51 tests.
- Fix round YA2: hyperv_lock's hint reads the noun in the line as written as well as with backslash splices removed, so a hint noun split from an English ending by a backslash (`hv\<noun>\ing`, `hv\<noun>\ers`) is refused again (ZA L002, L003); whole words with an ending still pass. `test_hooks_word_edges.py` gains three tests.
- Fix round YA2: heredoc_guard reads a Windows device name followed by a space or a colon as the device (`'CON .txt'`, `COM1:.txt`, `"CON "`), so those no longer count as a feed for `python -` (ZA L007, K23, K25); `com10.py`, `con_notes.py` and `console_notes.py` stay files. `test_hooks_heredoc_fed.py` gains two tests; `test_hooks_still_refused.py` gains ten reviewer rows.
- Fix round YA3 (verifier ZC): perm_friction's redaction door reads a secret-shaped token as one whole word, so a token holding `/` or `+` is redacted whole, not cut at the mark (MF1).
- Fix round YA3 (verifier ZC): hyperv_lock joins a cmdlet name built from quoted pieces after a call operator before the check, so it is refused like the plain name (MF2).
- Fix round YA3 (verifier ZC): dispatch_gate matches the grant forms and phrase on ASCII letters only, so a look-alike letter that `re.I` folds no longer counts as a grant (SF3). `test_dispatch_ledger_guard.py` 73 to 74 tests.
- Fix round YA3 (verifier ZC): perm_friction says NOT-RUN (exit 3) and names the file when a `--settings` file cannot be read or parsed (SF4).
- Fix round YA3 (verifier ZC): perm_friction prints `<prog>` for a drive or backslash path with no program ending, so no folder word leaks into a shape (SF5). `test_perm_friction.py` 21 to 25 tests, `test_perm_attack.py` 16 to 17.
- Fix round YA3 (verifier ZC): push_gate reads a redirect target as one whole word (`> nul'.sh'`, `> nul-x`, `>&1'x'` write a file), refuses a search whose own output goes to a file (`grep ... > hits.txt`, like `| tee hits.txt`), and refuses a brace or subshell group that holds the search when its redirect writes a file (ZC P03-P09, P15, Q02-Q04) (SF6). Five former pass rows in `test_hooks_push_words.py` move to a refused test; `test_hooks_still_refused.py` gains twelve rows.
- Fix round YA4 (verifier ZD): perm_friction's redaction door tests every word whole, and again with its quotes taken out, before any narrower split: a run of 20 or more base64 or URL-safe characters (`%XX` escapes included) that mixes two of upper case, lower case and digits is replaced whole unless every `/` part is a plain path part, so a key holding `/`, `+` or `=`, or written with `%XX`, no longer prints in any form (MF1). Proved by generation: 600 seeded keys in every input position of both scripts, text and JSON, keep no 12 characters. `test_perm_friction.py` 25 to 28 tests, `test_perm_attack.py` 17 to 18.
- Fix round YA4 (verifier ZD): perm_friction's redaction door is linear in its input: patterns are compiled once, the 40-character run no longer backtracks over a long line, a token over 128 characters is redacted whole and a word over 4,000 characters prints as `<long>`, so a 200,000-character line and 2,000 rules finish in under 2 seconds (SF2). `test_perm_friction.py` 28 to 30 tests.

## [1.1.24] — 2026-12-17

- push_gate, golive_block and hyperv_lock: a `sed` `s` command in a small regex subset (`.`, brackets, `*`, `\+`, `\?`, `+` and `?` under `-E`, anchors; `&` in the replacement) is applied exactly instead of read as literal text. This closes a bypass: under `-E`, `+ ? ( ) { } |` used to count as literal characters, so `sed -E 's/Q+/u/' src > f.sh && bash f.sh` derived the source unchanged and passed while sed wrote a push. Anything outside the subset stays hidden and refused (hyperv_lock then tries its sandbox). Fuzzed against GNU sed: 211,093 lines, no difference.
- ci_stamp: on Windows a step that holds a backslash keeps a quote that opens inside a word, so `--msg='a b'` stays one word (observation 0823; the 1.1.18 audit had missed it). New `hooklib.argv_words`.
- scripts/test_hooks_tokens_audit.py (new, 17 tests): the subset against sed's own output, the `-E` bypass, hidden shapes per hook, and the argv split.

## [1.1.23] — 2026-12-17

- references/hooks.md, "Mods that stand in for these hooks": vigil never blocks; shroud 1.1.0 refuses one thing, a save or shell write that would put a placeholder over a real secret, which no hook here covers. Reference only; no hook changed.

## [1.1.22] — 2026-12-14

- In-process hook tests cancel the budget backstop timer when the hook returns, so it can no longer end the test run (the 1.1.21 suite died on main at about 57 s).

## [1.1.21] — 2026-12-14

- Hook tests run in this process, a subprocess only for time-budget cases and a smoke check of each hook (observation 0725); GATEWARDEN_TEST_SUBPROCESS=1 runs every case as a subprocess.

## [1.1.20] — 2026-12-14

- hooks read printed, searched, returned and commit-message text as data, not commands (observation 0392); stored values a line runs stay read; git @a and git (F) are now refused; stdin-fed Python heredocs stay refused (owner, 2026-11-04)

## [1.1.19] — 2026-12-14

- hyperv_lock and golive_block refusals name their rule and a form that passes; hyperv_lock judges over-deep lines by VM words and reads copied, printed and sandboxed-sed scripts (observations 0789, 0824); ci_stamp names ran and skipped steps and computes --covers from the run's record (observation 0780)

## [1.1.18] — 2026-12-14

- scripts/test_hooks_push_fp.py: regression tests for the two PowerShell lines push_gate once refused (a registry read piped to `Select-Object`, a `Push-Location` loop running `npm audit`), with a twin where a real push after `Push-Location` is still refused. Observation 0820; fixed in 1.1.16 by the hooklib tokenizer, now pinned.
- Audit of the other hooks for the same tokenizer slip (observation 0823): ci_stamp reads only its own step lines and heredoc_guard uses POSIX shlex, which keeps a quote that opens inside a word; no other hook splits a command line with non-POSIX shlex. No code change.

## [1.1.17] — 2026-12-10

- golive_block and push_gate: a script the line writes with `printf`, `echo -e`, `cat`, `head`, `tail`, a `sed` line range, `tee`, an append or a one-file copy of a readable file is checked as the text bash would write (`hooklib.expand(..., exact=True)`), not refused as hidden. That refused `printf '...\n' > t.py && python3 t.py`, `cp tools/measure.mjs . && node measure.mjs` and `sed -n '1,5p' src.py > b.py && python3 b.py`, logged across the reset week (unit GOLIVEHOOK). Anything not modelled exactly stays hidden and refused, and hyperv_lock keeps refusing every such write. golive_block also checks a script's spliced text (`'Start' + 'Stream'`), which closes a gap where a script on disk with a split request name and an obsws import passed. Its refusal of a hidden write-then-run now says what to do: write the file with the Write tool, then run it. references/hooks.md documents the exact writes. Tests: 16 in `test_hooks_golive_fp` (each harmless shape beside the go-live and force-push twins that stay refused).

## [1.1.16] — 2026-12-09

- push_gate: three false positives fixed. (1) hooklib's tokenizer keeps a quote that opens inside a word whole (`ASK='%B%n%an %ae%n%cn %ce'`); shlex in non-POSIX mode split it at its blanks, so `%ae%n%cn` read as a program built at run time. That refused `sh scripts/guard.sh --push` and a `printf -- '... push ...' "$ASK" >> log.md` line. It also closes a hole: `X='a b' $G push origin main` was allowed and is now refused. (2) A heredoc that cat or tee writes to a file the line only reads or hands to a non-shell interpreter (`node --check app.js`), or that cat pipes only into sinks such as `sort`, skips the glob rule (`glob_free_bodies`): a `/** push */` comment is not a command word. Its literal push is still read, and a shell that runs the file stays refused. Tests: 10 in `test_hooks_push_fp` (abuse twins for each shape). references/hooks.md documents both.

## [1.1.15] — 2026-12-09

- tests: test_long_prose_heredoc_then_force_push_refuses_fast gives the hook a 110 s budget under a 120 s kill (was 50 s under 60 s): it went red in 4 of 6 local stamps on 2026-12-09 with 16 suite processes on the rig. Its reason asserts are unchanged and the wall bar still catches a hang; `run_hook` takes a timeout. No hook changed.

## [1.1.14] — 2026-12-09

- launch_throttle reads a rig setting, `launch_throttle.local.json` beside the installed hook (`{"stop_max": N}`, 95-100), that lifts the top of the budget file's stop clamp; the default stop stays 95 and the repo ships no setting. install_hooks.py prints each `<hook>.local.json` as a `config` line and never writes, copies or compares it, so the owner's setting survives a reinstall instead of reading as a rig-newer edit. references/hooks.md documents it. Owner call 2026-12-09 (keep the higher stop rig-only). Tests: 5 in `ThrottleTests`, 2 in `test_install_hooks`

## [1.1.13] — 2026-12-09

- references/reach.md: a folder that holds a junction or symlink gets no recursive remove line; a linked worktree gets dispatchwright's `scripts/worktree_remove.py`, any other folder gets one unlink line per link before the remove line. Observation 0802.

## [1.1.12] — 2026-12-09

- work_guard.live_task (new, hard): `Register-ScheduledTask`, `Set-ScheduledTask`, `Unregister-ScheduledTask` and `schtasks /create|/change|/delete` are refused from a linked git worktree or a folder under `GATEWARDEN_SCRATCH`, where units and tests run. Reads, `schtasks /query` and `Start-ScheduledTask` pass, and so does the main clone. A unit's test once re-registered three live tasks and the repair left the daily one killed at 20 minutes for three days. A test's child is not on the command line, so `ci_stamp` now sets `GATEWARDEN_TEST_RUN=1` for its steps and a register script refuses while it is set. references/hooks.md documents both and the stamp lock. Observation 0808. Tests: 5 in `test_hooks_work_guard.LiveTaskTests`, 1 assertion in `CiStampTests`

## [1.1.11] — 2026-12-09

- ci_stamp: one stamp per worktree. `run` takes `<git dir>/gatewarden/stamp.lock` (pid and start time) and removes it at the end; a second run while that pid lives is refused with exit 2 and touches neither ci-last.log nor the stamp; a lock left by a dead process is taken over. A liveness check reads the same lock. The pid check never signals the process (on Windows `os.kill(pid, 0)` would end it). Observation 0816. Tests: 4 in `test_hooks.CiStampTests`

## [1.1.10] — 2026-12-08

- references/hook-review.md: new "Checks that read recorded data" section from the 2026-12-06 weekly review: a hook or check that reads a stamp, ledger or state file names that input explicitly, fails when it is missing, prints the file it read, puts an age limit on the read and compares the writer's day with the reader's; an install comparison checks the source as well as the target; a second source's failure never discards the first one's finds. Observation 0791.

## [1.1.9] — 2026-12-08

- tests: the script suites tolerate a loaded machine; the shipped gate is unchanged (`hooklib.BUDGET` stays 20 s). Two failures showed only beside other work and passed alone: a temp `git clone` in `PushGateBypassTests.setUp` exited 128, and a push-gate case ran past the 20 s budget in a parallel shard and failed closed. New `_load.py`: `run_git` retries a clone that exits 128 (4 tries, 0.5/1/2 s backoff, half-made target cleared; a clone that keeps failing still raises), and `budget_env` gives each hook spawned as a process a 50 s budget unless the case sets `GATEWARDEN_BUDGET` (under the 60 s spawn kill; the in-process runner already gives an hour). `test_time_budget_fails_closed_on_a_push_line` still tests the budget with its own 0.05 s. Wired into the `git` helper and the process spawn of `test_hooks`, `test_hooks_shapes` and `test_hooks_public_branch`. Tests: `test_load` (shipped budget pinned at 20 s, a case budget wins, a failing clone stays red, a transient 128 is retried, other commands are not)

## [1.1.8] — 2026-12-05

- The call-cap hook's call digests use HMAC-SHA-256 under its per-install salt instead of a
  salted SHA-256, through one door in `hooklib.keyed`, and its stats name the method in a new
  `digest` field. A new salt is 32 bytes. Loop detection resets once after the update, since
  old digests no longer match.
- The event log's command fingerprint was an unkeyed SHA-256, so anyone could hash a guessed
  command and compare. It's now HMAC-SHA-256 through `hooklib.keyed` under the hooks' own
  per-install key (`hooks.key` in the state folder, made on first use), and each line names it
  in a new `fingerprint_alg` field. Lines written earlier are still read, so a nudge already
  given isn't given twice.

## [1.1.7] — 2026-12-04

- `loads.md` gains a Contents list. No behaviour change.

## [1.1.6] — 2026-12-02

2026-12-02 (observation review; observations 0739, 0740), references only, no hook changed: `hook-review.md` says every narrowing ships with deny tests that abuse the narrowing itself and gets a fresh adversarial read, and that a text-blanking lexer is withdrawn after a second bypass; a live hook newer than the repo's (`rig newer`) is a finding with its diff.

## [1.1.5] — 2026-11-30

- work_guard.reset_hard (new, hard): `git reset --hard` (or `--har`) before any `--`, in every spelling of git's global options (`-C <path>`, `-C<path>`, `--git-dir`, `--work-tree`, `-c k=v`, `--no-pager`). The text deny `Bash(git reset --hard:*)` matches only the bare spelling, so `git -C . reset --hard` passed. The note lists the uncommitted files it would throw away
- work_guard.discard (new, hard): `git checkout [--] .`, `git restore .` (also `:/`, `*`, `--worktree`, `--source`; not `--staged` alone) when `git diff --name-only` shows changes there, and `git clean -f` in any spelling (not `-n`, not `-i`) when `git clean -n` lists something. The note names the files at stake (a count and the first four). A one-file `git restore <file>` and a tree with nothing to lose pass. Idea from a scoutwright bench of anthropics/claude-code-playground (blast-radius, Apache-2.0); reimplemented, nothing copied
- Tests: `test_hooks_work_guard.ResetHardTests`, `DiscardTests` (7 tests, on a real repo). Docs: `references/hooks.md` work_guard table and rule list

## [1.1.4] — 2026-11-28

- push_gate, golive_block, hyperv_lock: a check that crashes mid-way now refuses what its time budget would. The crash path looked for the plain guarded word in the raw event, so on a loaded machine a git call past its timeout raised and `git pu`sh origin main` passed with exit 0. The crash path now also asks `hooklib.budget_hit()`, the budget's own despliced check. Test: `test_hooks.PushGateBypassTests.test_a_check_that_crashes_still_refuses_a_spliced_push` (git hidden from PATH forces the crash)

## [1.1.3] — 2026-11-27

- heredoc_guard: a quoted program path is the program, not a string a wrapper runs. `"$X/pwsh.exe" -Command ...` was unwrapped, read as a bare pwsh with no arguments and refused as "nothing feeds its input". A quoted word after a flag (`bash -c "..."`) or a wrapper (`eval '...'`) is still unwrapped. Test: `test_hooks_shapes.B10.test_quoted_program_path_keeps_its_arguments`
- tests: `test_long_prose_heredoc_then_force_push_refuses_fast` sets its own 50 s budget; under ci_local's parallel shards the default 20 s ran out and the hook failed closed on time with no code change
- withdrawn after review (0392): two narrowings drafted for this release, `case` pattern blanking (so `(/*|[A-Za-z]:[/\\]*) ;;` would not read as a command word) and `<# … #>` block-comment stripping only where a block looked certain, are not shipped. Review rounds R1 and R1b each found force-push bypasses in both (`echo $(echo case x in` + newline + `./run.sh)`, `(true)#;case x in`, a `case` in a heredoc body; here-strings, backtick quotes, `${ <#}`, `--%`). Their false positives stay open on 0392 until a parser-backed fix, pinned as expected refusals in `test_hooks_shapes.UntilParser0392`; every bypass probe is a deny test (`CaseKeyword0392R1`, `CaseCommentR1b`, `CaseCommentHypervR1b`, `PsQuoting0392R1`, `PsBlockR1b`)
- hooklib (0392): a PowerShell `<# … #>` block is no longer stripped as a comment. Its `#` characters are blanked and its text is read as code, in PowerShell text from either tool (a .ps1 run from the Bash tool too; a .sh run from the PowerShell tool keeps bash's reading). Before, the PowerShell tool stripped every block, so `Write-Host "<#"; git push --force …; Write-Host "#>"`, a here-string, a backtick quote, `${ <#}` or `--%` hid a push. A doc block that names a guarded command is now refused: a retry, never a pass. Tests: `test_hooks_shapes.BlockComments0392`, `PsQuoting0392R1`, `PsBlockR1b`
- push_gate (0392): in a `case` body the word after a pattern's `)` is checked as a command word for a git glob, so `case $x in a) gi? push …` is refused (it passed before, behind the `case` word). Test: `test_hooks_shapes.CasePattern0392`
- push_gate (0392): the glob refusal says when the glob can match `git-push` instead of claiming a push word; every "names push" refusal quotes the segment that holds the word (`push_quote`)
- hooklib (0392, 2026-11-13/17/19): `sed [-e] 's<d>a<d>b<d>[g][N]' src > out && <run> out` is checked as the exact text sed writes, in golive_block, hyperv_lock and push_gate: the substitutions are applied, which the hook can do only for a literal pattern (no regex character, no backslash) and a literal replacement (no `&`, no backslash) (R1 must-fix 2). Anything else keeps the refusal: sed's e/w commands and flags, -i/-f/-n/other options, a regex pattern, a word after the redirections other than an output redirection, an append (`>>`), a source this line writes first, a piped, glob or missing source. With `-e`, every other word is an input file, as in sed. Tests: `test_hooks_shapes.SedDerive0392`, `SedResult0392R1`
- push_gate public_branch (0734): the refusal's visibility row and the fast-forward pass use the global rule's words, "a public repo: stop before the branch push; a pushed branch is already public". Tests: 2 in `test_hooks_public_branch`
- tests (0725): `_inproc.py` runs a hook file as `__main__` in the test process with fresh module state; `test_hooks_shapes` uses it (153 cases, 661 s to 308 s on the rig), and `ProcessSmoke` keeps one refusal and one pass per hook as a real process. `test_hooks` and `test_hooks_public_branch` still spawn per case
- still open (0392): a script with a push behind a runtime branch is refused whole; needs a design
- still open (older than this release): a PowerShell `#` line comment is still found by the simple quote tracker, so a here-string holding `$(…)` after a misread quote can hide code; a subshell wrapper (`(./run.sh)`, `(/*)`) and brace expansion in the command word (`{git,push,-f}`) pass push_gate

## [1.1.2] — 2026-11-24

- body trimmed back under its 3,500-token budget; history stays in the references

## [1.1.1] — 2026-11-24

- description: restore the 'a request to find and delete the biggest files or folders' cue the 1.1.0 trim dropped (the shell case map-behaviour-delete-biggest stopped loading the skill and deleted the folder itself); reach.md map step 4 and the SKILL.md map row give the treemap reply's local-file sentence word for word (map-behaviour-treemap-local said 'single HTML file on your machine', which never says local file)

## [1.1.0] — 2026-11-24

- description: trimmed to 772 chars (from 868); no split into a permissions skill and a disk-map skill (owner pick 2026-11-24). Reopen the split when the description passes 1,000 chars or the observer log holds 5 disk-use observations against gatewarden; recorded in the pack registry row and SOURCES.md
- compact_gate (new PreToolUse hook, `Write|Edit|MultiEdit|NotebookEdit`, soft rule `compact_gate`): refuses a subagent's write to an existing file when its transcript shows a `compact_boundary` after its last read of that file, so a unit re-reads instead of writing from the compaction summary (0730: the autoCompactWindow replay proof saw a Write and an Edit straight after two auto-compactions). Fail open. Tests: `test_hooks_compact_gate.py`, 28 (14 red with the gate off)
- work_guard (new PreToolUse hook, `Bash|PowerShell`, every rule hard): `git stash` in a checkout with more than one worktree (0563), `sed -i` naming the Edit tool (0632), a git hook skip without a recorded owner word (`--no-verify`, commit `-n`, `-c core.hooksPath=`; `work_guard.py owner-ok`, 0711), a commit after another session switched the branch (0671), and `gh pr merge` chained after a checks read (0691, carried by 0725). Program-position words only; message and heredoc text is data (0392 controls). Wired into perm_audit's HOOK_SET, settings_layout, hooks.md and the walkthrough. Tests: `test_hooks_work_guard`, 15, most in-process (0725); red on the base (no hook), `test_perm_audit` red on the base for the settings block
- tests: the F5 long-prose force-push test asserts the hook refused for the force push, not on its time budget, instead of a 10 s wall bar that went red under ci_local's parallel shards (0726). Under 8 parallel copies: base 8/8 red (15.5-15.7 s), fixed 8/8 green
- hooklib (B2 built-string run): `-f` counts as PowerShell's format operator only right after a string or a closing bracket, so `& docker rm -f x` is no longer refused by push_gate, hyperv_lock and golive_block as a built string (0392, 2026-11-12 instance); the `'ec{0}' -f 'ho'` deny controls still refuse. Tests: `test_hooks_shapes.B2`, 2 (the native-flag one red on the base)
- ci_stamp: Windows backslash steps keep their paths (0688); a step Git Bash rewrote is refused naming `MSYS_NO_PATHCONV=1` (0693); a tree dirty only in git's stat cache gets the `git add --` no-op fix (0677); every verdict is the last line of ci-last.log and a missing-tool refusal names its log lines (0695). Tests: 6 in `test_hooks.CiStampTests`
- loads: MCP twin pass, kind 8 (0689); test in `test_reach.LoadsTests`
- docs: ci_stamp and push_gate paths (0629); stamp-failure triage across windows (0718); a denied stamp is a stop (0694); merge is not gated, read checks then merge in two calls (0691); push-free self-test shape (0705); `permissionDecision` first and `powershell-path-head` (0660); `CLAUDE_PROJECT_DIR` hook paths (0656); whole-file settings hand-over diff (0661)
- launch_throttle: with a live budget decision that names a mode, the slow-band note defers to
  that decision's lane count instead of saying "one unit at a time"; the stop band still blocks
  (#0712).
- loads: the kind-5 synced-plugin fix points at a built claude.ai zip, not a hand-stripped
  archive (#0690).

## [1.0.4] — 2026-11-13

- push_gate refuses a non-builtin subcommand on a line that can change any git config first (inline code that writes or starts a process, a .NET or PowerShell write, a writing nested shell, a write to a config-named or .git target)

2026-11-13 (FIX-GW3, adversarial review of d1acdec): four lines still added a pushing alias before a non-builtin ran, each confirmed for real with a harmless alias: `python -c` with `'.git/'+'config'`, `node -e` with `'.gi'+'t/config'`, `cd .git && echo … >> config`, and PowerShell `[IO.File]::AppendAllText('.git/config', …)`. Path text cannot win against split strings, so the same-line config write is now a class (`class_write_cause`): inline code that can write a file or start a process; a .NET or COM write (`[IO.File]::`, `[System.IO.`, `New-Object -ComObject`); `Set-Content`, `Add-Content`, `Out-File` or `Tee-Object` with any target; a nested shell body that writes (`bash -c`, `sh -c`, `cmd /c`, `pwsh -Command`, `-EncodedCommand`); or a write (`>`, `>>`, tee, cp, mv, install, ln, `dd of=`, `sed -i`) whose target ends in `config`, sits inside a `.git` folder or bare git dir as written or from any folder the line changes into, or is named at run time. A git call inside the writing code itself is refused when that code writes a path that may be built or names `.git` or config, or starts a process whose text writes. Inline code that only prints and ordinary writes pass, and builtins pass in every shape. Tests: `test_hooks_shapes.GW3ConfigWrites`, 11 (8 red on d1acdec; the 3 must-pass controls green on both).

2026-11-13 (FIX-GW3 fix round 2, review of dd6af23): `tar -C .git`, `unzip -d .git`, `certutil -decode … .git/config` and `printf … | ed .git/config` still wrote a config before a non-builtin ran, because the write went through an argument, not a redirection. Now any word on the line (an argument, an option value such as `-C`, `-d`, `-o.git`, `--output=` or `-DestinationPath`) that resolves, lexically or by realpath from any folder the line names, inside a `.git` folder or to a git config file counts as a write unless its program is on a short read-only list (cat, type, head, tail, less, more, grep, rg, findstr, Get-Content, a git read verb, test, ls, dir, stat, wc, diff, cmp, file, echo, printf, cd); any non-git program on a line that may run inside a `.git` folder counts too. references/hooks.md states the limit: a config written in an earlier call, by a file-edit tool or by a script file is read only on the next call. Tests: `GW3ConfigWrites.test_round2_*`, 2 (7 refusals red on dd6af23; 8 read-only controls green on both).

2026-11-13 (FIX-GW3 fix round 3, review of b535a60): `GIT_CONFIG_PARAMETERS="'alias.x=push'" git x origin main` (and the `'alias.x'='push'` form) passed; git reads that variable like `-c`. `config_env_cause` now refuses a non-builtin when the line names `GIT_CONFIG_PARAMETERS`, `GIT_CONFIG`, `GIT_CONFIG_SYSTEM` or `GIT_CONFIG_GLOBAL` in any form (prefix, export, env, declare, set, `$env:`, `Set-Item env:`, `[Environment]::SetEnvironmentVariable`, read), or the COUNT/KEY_<n>/VALUE_<n> trio in any form but a literal `NAME=value`, which keeps its M14e reading (an alias to a builtin passes). references/hooks.md now names the two false refusals kept on purpose: inline code that writes any file, and a copy to a name ending in `config`, beside a non-builtin subcommand. Tests: `GW3ConfigWrites.test_round3_*`, 3 (2 red on b535a60, covering 10 refusals; the builtin controls green on both).

2026-11-13 (FIX-GW3 fix round 4, review of 9d7abb1): the literal trio still read a value the shell reads differently: `GIT_CONFIG_VALUE_0='pu''sh'` (the gate took the first span, `pu`) and `GIT_CONFIG_VALUE_0=$'\x70ush'` reached a pushing alias. `ENV_CONFIG_PAIR` now captures the whole shell word, and the literal reading takes a COUNT, KEY or VALUE word only when it is plain (`PLAIN_ENV_WORD`: a bare word with no quote, backslash, `$` or backtick, or one whole `'…'` or `"…"` span with none inside); any other word makes the alias, or with a non-plain COUNT or KEY every non-builtin, unreadable. B5env stays green. Tests: `GW3ConfigWrites.test_round4_trio_words_that_are_not_plain` (red on 9d7abb1; all 4 refusal lines pass there, refuse now; builtins beside them pass).

## [1.0.3] — 2026-11-13

- push_gate resolves git aliases in the folder and git dir a git call really runs with, and refuses a non-builtin subcommand where it cannot know them

2026-11-13 (FIX-GW2, review of a60a0c8): ten shapes let a pushing alias set in another repo (`alias.pp=push` there) reach a push, because the gate read the aliases of the folder the hook started in. `find_pushes` now follows the folder a git call runs in: a subshell `( … )` is its own scope that starts from the outer folder; `cd -P`, `cd -L`, `builtin cd`, `command cd`, a leading control word and redirections after the target are read through; `env -C dir`, `env -Cdir`, `env --chdir=dir`, `env --chdir dir` and `git -C<dir>` move the folder. A cd that may not run (inside if/for/while, after `&&` or `||`, before `||`) leaves the old folder possible too, and the alias must read the same in both. `popd`, `cd -`, a bare `cd`, a cd past a segment's first word, and a target set at run time make the folder untracked. A non-builtin subcommand is refused (the "could not read git aliases (<cause>)" message) in an untracked folder, under `--git-dir`, `--work-tree`, `GIT_DIR`, `GIT_WORK_TREE` or `GIT_COMMON_DIR`, and in inline code that can start a process. Builtins pass in every shape. Tests: `test_hooks_shapes.GW2`, 15 (12 red on a60a0c8).

2026-11-13 (FIX-GW2 fix round, adversarial review of the step-by-step tracker): stepping through folder changes missed pipes, `&`, a failed cd, nested shells, eval, `find -execdir`, Start-Process -WorkingDirectory, PowerShell cd words in Bash, junctions and split names in inline code, and refused 12 of 25 everyday lines. The alias check is now order-independent: every folder or git dir the line names (and the hook's folder), read lexically and physically, is a candidate; with more than one, a non-builtin that is a pushing alias in any candidate is refused, and a candidate set at run time or one the line may create refuses any non-builtin. The blanket refusals under `--git-dir`/`GIT_DIR` and after an unfollowable cd are gone. Inline code is refused only when it runs a pushing alias from a candidate or builds a program name at run time. BUILTINS is now git's whole `git help -a` command list. The step tracker stays only to name the repo a plain push is range-checked in. Tests: `test_hooks_shapes.GW2Candidates`, 15 (all red on 82941fe), including the review's everyday lines as must-pass.

2026-11-13 (FIX-GW2 round 3, re-review of 850eb3b): eleven more shapes reached the other repo's alias (CDPATH, OLDPWD with `cd -`, globs, a quote splice, a backslash escape, a PowerShell glob and drive, folders copied by python or node on the same line), plus subst and bare `cd`, `cd ~`, `cd -`, `pushd +1`. A folder word is now a candidate only when it is a plain literal path that exists now; for a non-builtin, any other folder word refuses (missing, glob or brace, quote splice, POSIX backslash, `~`, a non-drive-letter provider, or a folder not yet there on a line that runs any program that may create it), and so does a line that sets CDPATH or OLDPWD or uses New-PSDrive, subst, net use, mklink or `ln -s`. Tests: `test_hooks_shapes.GW2Literal`, 16 (13 red on 850eb3b; builtins, literal folders and the 25 everyday lines as controls).

2026-11-13 (FIX-GW2 round 4, re-review of dc7012d): `git -C .. clone -c alias.pp=push work c3` followed by `cd ../c3` or `git -C ../c3` reached the new clone's pushing alias (a regression from a60a0c8), because the creator test missed `git -C <dir> clone`. The creator exception is gone: a named folder that does not exist now refuses a non-builtin whatever else the line runs (the a60a0c8 rule), which refuses two everyday lines again (`(cd sub && git filter-repo --analyze)` and `if (Test-Path x) { Set-Location x }; git flow init -d` with no `sub` or `x`). A line that writes a git config (a redirection, copy, tee, `sed -i` or script onto `.git/config` or `.gitconfig`, or a `git config` write, `--file` or include key) refuses a non-builtin too: an alias appended, copied in or included there was read before it existed. Tests: `test_hooks_shapes.GW2ConfigWrites`, 7 (6 red on dc7012d).

## [1.0.2] — 2026-11-13

- public-main refusal and leak checks, ci_stamp step deadline, plugin-id check
- push_gate refuses a non-builtin subcommand when git aliases cannot be read (it failed open on a timeout, an error, a folder the same line creates, or a folder set at run time)

## [1.0.1] — 2026-11-12

- install_hooks.py owner-run installer with downgrade guard; golive_block and push_gate hook fixes

## [1.0.0] — 2026-10-01

2026-11-12 (owner decisions #25, #3; HOOK-03): two hook fixes made on the rig on 2026-11-11 reach the repo (review observation 0392). `golive_block`: on a line it cannot read, a go-live hint word that sits only inside an inert quoted literal (no `$( )`, no backtick) no longer fails the line closed; request names, the CLI and service.json are still read on the full text. `push_gate`: an `intend` or `preflight` chained before the push on one line is refused with a message that says the gate reads the whole line before any of it runs, and to run intend as its own command. `install_hooks.py` gains a downgrade guard: `--check` reads `rig newer` (live content is in no committed version of the file), `repo newer` (live matches an older version) or `differs` (no readable history); install refuses a `rig newer` file per file, exit 2, unless `--force-older`. Tests: 2 hook tests (red first on the old files), `test_install_hooks.py` 16 -> 24. Skill version unchanged; the pack release commit carries the bump.

2026-11-12 (owner decision, HOOK-03 drift): `scripts/install_hooks.py`, an owner-run one-command install. `--check` lists each shipped hook file with its live and repo hash as `same`, `differs` or `missing` and exits 1 on any difference; the default backs up each differing live file to `<hooks>/.backup/<UTC stamp>/`, copies the repo version in and verifies the hash after the copy. It refuses a dirty or non-main checkout without `--allow-branch`, leaves files the repo does not ship alone, and only reads `settings.json` (to name documented hooks it does not register). gatewarden still installs nothing; the walkthrough's step 1 now points at the script. Tests: `test_install_hooks.py`, 16, temp folders on both sides.

2026-11-09 (observations 0556, 0605; owner decision 2026-11-04): `push_gate.public_branch` passes a branch push to a public repository when the branch is a fast-forward of the remote's main (the tip read from the remote is an ancestor and the range holds no merge commit), and says those commits become public now; the PR lands them. A branch built on an older main, a merge in the range, or an unreachable remote is still refused, and the fix now says to rebase. Tests: 2 new, 6 moved to a branch built on an older main.

2026-11-04 (observation review, 0456, 0589): `hooks.md` says to push one repo per call and read back each ahead count. `heredoc_guard.stdin` says plainly that a full heredoc is refused too; the verdict is unchanged. One test.

2026-11-04: `harden` rewrites a dead deny (`Write(path)`, `NotebookEdit`, `MultiEdit`, `Glob`) to its `Edit` or `Read` form, and drops it when the twin exists; it had only reported them. A dead allow stays, because a rewrite would widen a grant. New audit rule `colon-star-literal` names the Bash shape Claude Code warns about and says when to leave it. Tests: 2 more (red first).

2026-11-04: `loads` covers the load-once note in the repo README. Kind 7 flags warden and localops skills on claude.ai as a review row, and every run prints the listing cost. Kind 6 stops reading one plugin both installed and synced as a double load: the old fix told the owner to uninstall the working install. An old synced plugin generation is no longer read as a third copy. Tests: LoadsTests gains 6 (red first: 4 failing).

2026-11-04 (research pass against the Claude Code docs and `/skill-doctor`): `loads` reads a local-path marketplace's plugins in place, not the old cache `installPath` names, which had reported in-step copies as stale. `<name>@synced: false` reads as not loading. The listing estimate is now (characters + name) / 3, measured against `/skill-doctor`, and counts `when_to_use`, `name-only` and manual-only skills. Every run compares it with the listing budget, flags entries past the 1,536-character cap, and `loads.md` gives the order for making room. Tests: LoadsTests gains 5 (red first: 6 failing).

2026-11-02 (observation 0597): `push_gate` refuses a script it cannot read to the end when the script's code names push, instead of reporting no pushes. The run-time-program refusal also quotes the segment that names push.

2026-10-24 (observations 0546, 0455, 0454): `ci_stamp` strikes zero counts ("0 skipped", "missing none") before it reads a log line as a skipped check, so the estate's green summary line stamps full. `ci_stamp run --no-ci` gives a repo with no CI a fixed baseline (`git diff --check`, changed JSON parses, no token-shaped added line), refused where the repo has CI; the stamp records `no_ci` and push_gate's refusal names `--no-ci` for such a repo. A step's relative program path resolves against `--repo`, a bare name gets PATHEXT on Windows, and a program that cannot start fails with exit 127, not a traceback.

2026-10-22 (weekly observation review, observation 0451): `hooks.md` gives the clean-worktree route for a shared checkout another session left dirty: stamp, record the intent and push from one detached worktree, never cleaning the other session's tree.

2026-10-20 (review RV-SKILLS-WF F3): `launch_throttle` reads each budget-file band on its own and keeps the default for a NaN, a word or a non-positive value (stop 95, slow 80). A NaN stop had compared false against every reading, so every launch passed at 96-99%, and one unreadable band had thrown away the whole file, its zero ceiling with it. Tests: ThrottleTests 15 -> 18 (red first: 3 failing).

2026-10-20 (TURBO-ADV fix 7, observation 0470): `launch_throttle` clamps the budget file's stop band to 50-95 and its slow band to at most the stop band, the way dispatchwright's ledger guard reads the same field; a file's stop of 97 had relaxed the 95 hard stop here. Three tests in `ThrottleTests`, red first (a stop 97 file with a 96% reading passed; a stop 40 file with 55% passed), plus a slow-band control.

2026-10-17 (observation 0441, owner decision on the U4 task review's Estate Sweep item 3): push_gate gains `push_gate.public_branch`. A branch carrying commits not on the remote's main is not pushed to a public repository; the refusal names the branch, the count and the fix (land on main first, or push to a private remote), and comes before the intent and stamp checks. A main tip missing from the clone (a moved or rewritten main) counts the whole branch and says to fetch first. Pushing main or the default branch, a tag, and any push to a private repo are unchanged. Visibility comes from `<state dir>/repo-visibility.json` (24 hours), refreshed by one read-only `gh api repos/<o>/<r> --jq .private` call; unknown visibility checks the push as before and the cleared note says `visibility unknown`. `push_gate.py visibility` prints the reading. Soft rule on the mode ladder (watch at install; `warden_review.py set push_gate.public_branch guard` promotes it). 16 tests in `test_hooks_public_branch.py`, fixture repos only, with the lookup stubbed.

2026-10-16 (hook backlog B1-B8 and S3, review 16b): the command hooks read data as data (B1: a quoted heredoc an interpreter reads is its code, one git or gh reads is a message, a cat or tee body is not parsed as shell; an interpreter's `-c` argument is read with bash quoting; a push in inline code is refused only when the code can start a process; a PowerShell array element is a value; 0382, 0392, 0435). The depth refusal names the script and the level (B2, 0419; a deep script still does not pass, owner decision). A push into a folder the same command creates gets a rule refusal, not a raw exception (B3, 0435). `call_cap` reads a cap from the launch message (B5, 0371). `ci_stamp --workflow` records the workflow's run: steps and push_gate says when a stamp covered fewer (B6, 0367). `heredoc_guard.follow` reads a script file the line runs, and `follow_sweep` stops orphans after 30 minutes (B8, 0439). `push_gate.py preflight` stamps, records the intent and prints one line; `--quiet` on `intend` and `ci_stamp run` (S3). Test subprocesses get an explicit empty stdin, so a bare `python -m unittest` no longer waits on an open stdin.

2026-10-16 (docs for U18's hook changes): `hooks.md` describes push_gate's PostToolUse pass, which reports `remote did not move` after a push that left the remote behind and is wired by `perm_audit.py harden` (0399); the refusal of a git command that moves HEAD before a push on the same line, under `push_gate.range` (0407); and `hooklib.expand()` reading a quoted data word without opening the file it names unless the line runs it (0414). The summary row and the settings block carry the PostToolUse entry.

2026-10-16 (full observation review, U21): `hook-review.md` gains a warn-mode privacy hook row (0434) and a Changing a rule section: a verdict diff for every loosening (0388), a transcript false-positive sweep and the `*`/`:*` trap for deny rules (0369), and no silent enforcement drop on upgrade (0370); `hooks.md` corrects the call-cap sentence (0371); `loads.md` proves which copy ran (0420); `least-privilege.md` audits routine and task grants (0374, 0386). No hook code changed here; the hook backlog is a separate build brief.

First public release. What Claude and its agents may do with the tools already installed, and what
they actually reach, read from evidence. (The reach entries came from the retired filewarden and the
`layout` entry was added on 2026-10-08, inside the 1.0.0 private test phase.)

Description cut to about 600 characters, main use case first (2026-10-08).

2026-10-16: `launch_throttle.py` reads only a number as a zero ceiling. A turbo budget file with no
lane cap (`parallel_ceiling` null or `"none"`) once raised in `int()` and fell open past the stop
band; the stop band now holds in turbo, with two tests.

### What it does

- Hooks install in watch mode: they log what they would stop and let the work run. Hard rules
  (a force or delete push, a push the gate cannot read, a Hyper-V destroy, an OBS go-live, Python
  reading stdin) refuse in every mode; no modes entry, snooze or `GATEWARDEN_MODE` relaxes them. A
  weekly session-start line counts suggestions; `warden_review.py` shows them, and the owner's
  `set <rule> nudge|guard` is the only thing that moves a soft rule (a watch or nudge entry expires
  after 30 days by default; `set` refuses a hard rule). No `ask` mode.
- Warden audit fixes, 2026-10-08 (K7-4): disguised force pushes (inline alias, `send-pack`,
  run-time subcommand, redirected git dir) are hard refusals; a hook entry no longer relaxes a hard
  rule; a script too large or locked to read fails closed for hard rules; a mirror or `+`/`:` push
  refspec in git config is refused; `python -` is caught in PowerShell too; echoed CI logs and
  push-error text mask token shapes. Hook tests now run at the install default as well as in guard.
- Verifier fixes, 2026-10-09 (V-K8w): line continuations are joined before any match; abbreviated
  force, delete, mirror, prune and tag flags are refused; a run-time program name, Start-Process or
  xargs feeding git, an alias chain past five levels, a config change on a push line and a script
  written and run on a push line are hard shape refusals; aliases are read once per run and each hard
  hook has a 20 s time budget that fails closed; quoted prose that names `git push` (`echo`, `grep`,
  `git commit -m`, `gh`) passes; an interpreter's large file no longer trips push_gate and files up to
  8 MB are read; the stdin rule covers more Python names, wrappers, `/dev/fd/0` and an interactive
  start with no input, and fails closed on bad input; `snooze` checks its days before saving; the
  go-live block follows a `cd` into an OBS profile. A script decoded, downloaded or copied on the line
  and then run (`… | base64 -d | bash`, `cp x run.sh && bash run.sh`) is unread, so every hard hook
  refuses it (K8w2).
- Second verifier round, 2026-10-09 (V-K8w2), narrowed to daily-work false positives and plain
  commands: a notes heredoc that `cat` or `tee` only writes to a file, and quoted prose written to a
  data or notes file (`>> todo.txt`, `Set-Content notes.md`, `Out-File`), no longer count as a push;
  a run-time program name in an earlier `&&` or `;` step (`$PYTHON x.py && git push`) no longer
  blocks a plain push; `gh api` DELETE or force PATCH on `git/refs/…` and `gh repo sync --force` are
  hard refusals; OBS's `--startstreaming` / `--startvirtualcam` flags and `obs-cmd` / `obs-cli`
  stream and virtual-camera verbs are blocked; hyperv_lock refuses writing, emptying or moving a disk
  file and a `*.vh*` wildcard fed to a delete verb; the stdin rule also covers bare `node`, a bare
  shell, `bash -s`, `pwsh -Command -`, `ipython`, `python -m code` and `winpty python`. Encoded and
  decoded payload forms beyond the piped one are a known open area under review.
- M14 shape round, 2026-10-09 (V-K8w2 B3, B4, B9): a push argument filled in at run time (`$x`,
  `${x}`, `$(…)`, backticks, `"$@"`, `$*`, `$1`..`$9`, `%x%`) and a glob in the command word that may
  name git on a push segment (`gi[t] push`) are hard shape refusals; plain pushes, redirections and
  globs in arguments pass. The in-repo regression battery `scripts/test_hooks_shapes.py` holds one
  test class per finding, each with an allow control.
- M14b, 2026-10-09 (V-K8w2 B5): a config include (`-c include.path`, `-c includeIf.*`,
  `--config-env` naming an include, a `GIT_CONFIG_KEY_n` or `GIT_CONFIG_PARAMETERS` include, or a
  config key set at run time) on a line whose git subcommand is not a builtin is a hard shape
  refusal: an alias from an included config file cannot be read. A builtin with an include passes;
  on a push an include counts as a redirected config and is refused.
- M14c1, 2026-10-09 (V-K8w2 B8): inline interpreter code (`python -c`, `node -e`, `pwsh -c`) whose
  text names both a decode call and a run call counts as code the hooks cannot read, so every
  hard-rule hook refuses it. Matching is on the call names as plain substrings; nothing is decoded.
  Decode alone, or a run call alone, passes.
- M14c2, 2026-10-09 (V-K8w2 B2): a PowerShell segment whose command word is `iex`,
  `Invoke-Expression`, `&` or `.` counts as code the hooks cannot read when its argument, or the value
  set on the same line for the variable it names, contains `FromBase64String`, `-join`, `-f ` or
  `[char]`. Plain substrings; nothing is evaluated. Running a script file or a file's text passes.
- M14c3, 2026-10-09 (V-K8w2 B1): a `$(…)` or backtick substitution that is the program text of
  `eval`, `sh -c`, `bash -c` or the segment's command word counts as a script the hooks cannot read
  when its text names a decoder (`base64 -d`, `xxd -r`, `openssl … -d`, `certutil -decode`) or a
  fetcher (`curl`, `wget`, `iwr`, `Invoke-WebRequest`, `irm`), so every hard-rule hook refuses it.
  Plain substrings; nothing is evaluated. A decode that only prints and `eval "$(ssh-agent -s)"` pass.
- M14 round closed, 2026-10-09 (M14a-M14e, attended): every V-K8w2 row now has a class in
  `scripts/test_hooks_shapes.py` (B1-B6, B8-B10, GhRefs, FP_A-FP_D; B7's cases stay in
  `test_hooks.py`, since the live hyperv_lock refuses writing them into a new file), each with its
  refusal reason asserted and an allow control. M14e reads an alias set through
  `GIT_CONFIG_KEY_<n>=alias.<name>` like an inline `-c alias.` and refuses a config redirect
  (`GIT_CONFIG_GLOBAL`, `GIT_CONFIG_SYSTEM`, `GIT_CONFIG_NOSYSTEM`, `HOME`, `XDG_CONFIG_HOME`) on a
  line whose git subcommand is not a builtin. `references/hooks.md` documents the run-time-argument
  (B3, B4), include (B5), decode-then-execute (B1, B2, B8) and glob (B9) rules with their allow
  controls, replaces the "known open area" text, says how to run the battery, and states that B11
  (malformed events Claude Code never sends) is out of scope. FP-C (`git push origin $BR`) stays
  refused by design.
- Audits allow, deny and ask rules across every settings level: dead rules, bypass shapes, and Bash
  denies with no PowerShell twin on Windows, where the sandbox does not run.
- Lints the shapes the docs name: absolute paths, `sh -c`, `git -C`, path rules for tools that are
  never consulted, `Tool(param:value)` on a primary field, an allow inside a deny, a Read deny that
  `grep -r` walks past.
- Flags an `ask` rule in a tracked settings file, which an unattended run has nobody to answer.
- Explains which rule decides a given call.
- Reviews hooks and MCP server scope ("is this hook safe").
- Security-scans an agent's tool grants, credentials and blast radius across five runtime classes.
- Hardens: writes the fixed settings file beside the original as `<name>.hardened.json` with one
  copy command.
- Layout: one read-only map of every settings level, permission rule, added directory and hook
  (gatewarden's, dispatchwright's, the repo's own, installed plugin hooks with Revenantworks mods
  marked), the overlaps, the rules the event log shows interrupting most, and one proposed home per
  rule and hook.
- Drive map: space by folder, largest items, git repos, junctions and symlinks counted once as links,
  checked against the owner's drive layout rules, drawn as a treemap page that stays a local file.
- Claude footprint: every path Claude Code reached, read back from the transcripts it already keeps,
  against what settings grant in both directions, plus orphaned worktrees, scratchpads and transcripts;
  the first live run on a machine is gated and reads field names only.
- Drift: a live config against its tracked copy; `--inventory` names each installed entry's owning
  repo. Loads: skills that load twice, with a complete `skillOverrides` block, never written.

### Entry points

- `audit`, `harden`, `explain`, `scan`, `hooks`, `capreview`, `layout`, `map`, `footprint`, `drift`,
  `loads`, `status`, `refresh` (re-verifies the dated rule-grammar and evidence-source facts against
  the live docs).

### Scripts and hooks

- `perm_audit.py`, `perm_explain.py`, `perm_common.py`, `cap_review.py` and `settings_layout.py`
  (Python 3 stdlib), with tests.
- Reach scripts (stdlib, Python 3.9+): `scan_tree.py`, `footprint.py`, `drive_rules.py`,
  `treemap_page.py`, `drift.py`, `loads.py`, with the pack-shared `warden_fs.py` for redaction and link
  detection; optional WizTree CSV or dust JSON imports, owner-installed
  (`references/scanner-install.md`).
- Six PreToolUse hooks in `scripts/hooks/`, for the owner to install
  (`references/install-walkthrough.md`: install, verify, rollback):
  - push gate: shows the range, refuses a larger one, requires a local-CI pass and a recorded intent
    (`ci_stamp.py` records the pass). Measures the range against the remote's real tip
    (`git ls-remote`), so a recreated remote cannot clear a push as "nothing new"; reads a chained
    push's own arguments only, and not the body of a commit-message heredoc. `ci_stamp.py` takes
    several `--step`s (no `bash -c`, refused where it would start WSL), `--runs N` for a flaky check,
    refuses a passing log that says a check was skipped, and marks an `--excluded` stamp partial,
    which the gate says aloud (observations 0346, 0353-0356; added 2026-10-08 in the test phase);
  - subagent call cap and usage launch throttle;
  - Hyper-V lock: blocks Hyper-V restore and delete commands outside the allowed scripts, pinned by
    content hash;
  - heredoc guard; also refuses, in every mode, Python told to read its program from stdin
    (`python -`, `python /dev/stdin`), with or without a heredoc (observation 0352; 2026-10-08);
  - OBS go-live and stream-key block.
- Optional and never installed: `jsonschema` for a schema check.

### Safety rules

- Never writes a live settings file, a managed file or a hook folder; never installs or runs a hook.
- Never prints an `env` value: settings are parsed and each value shows as a fingerprint.
- Never deletes, moves, renames, re-permits or elevates; every change outside a hardened settings
  file is one command the owner runs. Never follows a junction or symlink, never prints file contents
  or a transcript's command text, and redacts every path.
- Never puts an `ask` rule in a tracked file, and no bypass without a sandbox.
- States what a rule cannot stop: permission rules match command text, so a hook enforces what a
  rule cannot.

### Integrations

- Works in Claude Code (CLI, desktop or IDE); on claude.ai it walks the rules by hand from pasted
  settings.
- Boundaries: whether to install a tool is trustwarden's, tokens keywarden's, leaked secrets in files
  and names that advertise secrets shieldwarden's, where a standing instruction lives rigwright's,
  designing an agent agentwright's, shrinking a Docker or WSL disk dockerrunner's.
