# Changelog — revenantworks-warden-trustwarden

## [1.0.21] — 2026-12-25

- a test's made-up folder names no drive, as the repo's local-path test asks

## [1.0.20] — 2026-12-24

- the script sees an encoded PowerShell command in its usual spellings, and a hook or a server that stands beside the key it should stand under
- those spellings are: the option further along the line or on a continued line, behind a redirect or a quoted value, broken by carets, joined from strings, or split over an argument list; an install script, a workflow action and a server entry count too. An option past the point where the reading stops holds
- a hook or a server file is known in any letter case, and an agent file that hides its servers behind a YAML alias, merge or flow map holds
- harmless text passes again: a sentence that names the option, a container image or a release called powershell, an empty `agents` or `monitors` object

## [1.0.19] — 2026-12-24

- the script names seven more ways in which an install can run code or lose a safety control: an encoded PowerShell command (`encoded-command` fails; a line that only names the option holds under `encoded-command-mention`); the second spelling of the flag that skips the permission prompts; a hook of type prompt, agent or mcp_tool; a language server; an agent file's hooks, servers and permission mode; a hook or a server in a shape the script does not know
- before this version the script passed over all of these without a word

## [1.0.18] — 2026-12-24

- the list of what the script does not judge says what the line rules still read; the workflow folder of a plugin has its source row, and two rows name their page

## [1.0.17] — 2026-12-24

- the reading list names the plugin parts the script passes over: hooks of type prompt, agent and mcp_tool, agent files, workflow scripts, language servers, an encoded PowerShell command

## [1.0.16] — 2026-12-24

- Evals: the runs of the native suite stand in `evals/RESULTS.md`, one line a run, with the version, the CLI and the full model id. No text of the skill changes. A sentence that said nothing had run is gone.

## [1.0.15] — 2026-12-24

- Fixed: a workflow counts as read only when zizmor read it. Files behind a `.gitignore`, a file
  zizmor cannot parse, and findings the candidate silenced by its own config or ignore comment no
  longer pass. Needs zizmor 1.25.0 or later.
- A Hugging Face card with licence `other` now shows its licence name and link. It stays a HOLD,
  and non-commercial wording in either is a no.
- Install terms: `/plugin install` no longer asks, so the vet comes before the command.

## [1.0.14] — 2026-12-24

- Fixed: pinact's exit 2, a reference it cannot pin by itself, now counts as a hit. Before, the
  run was read as a crash.
- Sources, install terms, scanner matrix and model weights read again. Exact commands and exit
  codes for fickling, modelscan and picklescan replace "docs not read".
- Pins moved to snyk-agent-scan 0.7.5 and Scorecard v5.7.0. pinact's `--check` changes no file.

## [1.0.13] — 2026-12-23

- a download into a shell behind brackets, timeout, nice, command or busybox fails; a long hook line is vetted in time; an escaped character in a skill hook holds

## [1.0.12] — 2026-12-23

- three should-fire rows and one native case: a hook someone sent, a checkpoint's licence, a safetensors file

## [1.0.11] — 2026-12-23

- the eval page gives the script test count that the runner prints

## [1.0.10] — 2026-12-23

- a download run by any common shell, behind a wrapper, or through a variable fails
- one long line is vetted in linear time: a 400 KB line takes under a second
- a download saved to a file and then run is named as the reader's job

## [1.0.9] — 2026-12-23

- a skill's hooks are read however the key is quoted or spaced; a form the script cannot follow holds
- a filter word inside a hook command no longer hides the rest of that command
- a monitors or marketplace file that does not parse, or has the wrong shape, holds
- a hook script in a folder with a space in its name is read
- a hook script that imports a network module under another name fails

## [1.0.8] — 2026-12-23

- the unused mods page is gone

## [1.0.7] — 2026-12-23

- new rule `mod-present`: a plugin that loads a hooks module holds until its files are read
- the inventory step names monitors and mods, which `claude plugin details` does not list
- a sandbox first run is no longer said to list what the program wrote

## [1.0.6] — 2026-12-23

- a skillspector scan counts as a reader only when its report says it was complete; the vet passes
  `--fail-on-incomplete` when the installed version has it, and an exit 1 from a gap is named as one
- the coverage margin now says what is left of it: one ledger across every reader and every kind

## [1.0.5] — 2026-12-23

- `fetch-pipe-shell` knows the other ways to run a download: `sudo bash`, `<( )`, `sh -c` or `eval`
  with `$( )`, `iex`, `DownloadString`, and a command split over lines
- `safety-bypass` reads `--permission-mode bypassPermissions`; `hidden-text` reads Unicode tag
  characters, but not the three flag emoji that need them

## [1.0.4] — 2026-12-23

- `revet` holds the pin for every changed or removed file, except the root readme and changelog,
  pictures and fonts; a command, agent, lockfile or extensionless script no longer moves it unread
- new eval case: an update that changes only a command file

## [1.0.3] — 2026-12-23

- `trust_vet.py` reads hooks, monitors, servers and commands wherever a plugin may put them: a path
  or an array in `plugin.json`, a marketplace entry, a `.mcp.json` with no outer key
- a hook or load-time command that runs a bundled script which calls the network now fails, as do
  a fenced load-time block, a raw socket and a fetch-and-run (`npx -y`)
- a named hook or server file that cannot be read holds, and so does a `.git` folder below the root

## [1.0.2] — 2026-11-24

- tests remove their scratch folders

## [1.0.1] — 2026-11-13

- trust_vet compares the licence file at both SHAs

## [1.0.0] — 2026-10-01

2026-11-03 (false positive found vetting two travel skills): `fetch-pipe-shell` no longer fires on a download piped to `python3 -m json.tool`, which prints the response and runs none of it; a download piped to `python3` alone still fails. Two tests added.

First public release. Vets third-party skills, plugins, MCP servers and GitHub Actions before they
are installed, and ends with a verdict and the terms to install under, never a bare score.

Description cut to about 600 characters, main use case first (2026-10-08).

2026-10-16 (observation 0428): a model-weights kind. Pickle and torch files are parsed opcode by
opcode, never loaded, and every import is named against a tensor, numpy and collections
allow-list (FAIL for `os`, `subprocess`, `eval` and the like; HOLD for the unknown, the
unresolved, TorchScript code and trailing bytes); safetensors and GGUF read as non-executable
after a header check. fickling, modelscan or picklescan, run by hand, is the second reader for
weights. In a git checkout each row says whether it is tracked, and an untracked `.pyc` compiled
from a tracked source is GENERATED, out of the verdict. A new `licence` mode reads the Civitai and
Hugging Face fields and the upstream text for one weight and holds when they disagree.
New `references/model-weights.md`. 28 tests.

2026-10-16 (observation 0445): scanner discovery looks on PATH, then in the Python user Scripts
folder (`pip install --user`), and names that folder when the scanner was found there; the
install walkthrough gives the pip form, the PATH line, and says `python -m zizmor` is not a check.
One test.

### What it does

- Clones the candidate to scratch at one commit SHA and inventories every file with the readers that
  read it; an unread executable, bytecode, archive or oversized file means the verdict cannot be
  PASS. A scanner that takes the path runs from an empty temp folder, never from the clone or the
  folder beside it (2026-10-09).
- Drives skillspector, zizmor, pinact, OpenSSF Scorecard (Docker, on demand) and cisco
  skill-scanner when present; snyk agent-scan is opt-in only.
- Reads what scanners do not look for: a skill line that runs a shell command at load time, what an
  installer writes (a global `CLAUDE.md` block, hooks, git hooks), whether a claimed feature is
  released or only an open pull request, the licence before any idea is folded in, and the terms of
  a data route before it is adopted.
- Lockfile checks: dependencies with no lockfile, entries resolved outside the registry, missing
  integrity hashes, unpinned requirements. A look-alike of a popular skill whose install count
  outruns its history is HOLD. Sentry's skill-scanner counts as an optional second reader for skills.
- Network calls in code are two separate finding classes: external hosts, and localhost or loopback
  calls (internal, vet further for onward leakage).
- Verdicts: PASS (every file read by two readers that agree, no finding left), CONDITIONAL (safe on
  stated terms, one per finding; the ceiling when no second scanner agrees or code makes a network
  call), HOLD (not decidable yet), FAIL (do not install).
- Terms tied to Claude Code's own controls: the SHA pin, auto-update off, a read-only copy for
  skills, and the exact rules gatewarden should add (`deniedMcpServers`,
  `disableSkillShellExecution`, deny rules for `bin/` tools).

### Entry points

- `vet <url, path or plugin@marketplace>`, `revet <path> --from <SHA> --to <SHA>` (drift since the
  pin; changes nothing), `terms`, `refresh` (restamps the scanner matrix and install terms).

### Scripts

- `scripts/trust_vet.py` (Python 3 stdlib): vet and revet, JSON verdict.
- `scripts/test_trust_vet.py`: 56 cases over invented fixtures; no scanner is installed or run by
  the tests.

### Safety rules

- Never installs, enables or runs the candidate, starts its MCP servers or runs its hooks.
- Never installs a scanner; a missing one is reported NOT-RUN (`references/install-walkthrough.md`
  holds the owner's steps).
- Never sends candidate content to a remote scanner or an LLM analyzer without a yes.
- Never writes a settings file, a marketplace file or a hook; it names the rules and gatewarden
  writes them. An unknown author's binary goes to a sandbox (hypervrunner), never the host.
- Network only to clone the candidate and read its GitHub metadata.

### Integrations

- Runtime permissions are gatewarden's, secrets in the code shieldwarden's, building or auditing
  your own skills skillwright's.
- Also ships as a featured one-skill plugin; install the pack or the featured plugin, not both.
