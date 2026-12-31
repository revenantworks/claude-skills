# Changelog — revenantworks-warden-gatewarden

## [2.0.0] — 2026-12-31

Written again for five AI tools (Claude Code, Codex, Antigravity, Grok Build, LM Studio), and shorter. Its test cases ran again with one model in Claude Code.

- With no file tool, you get the whole settings file in one block and the command that copies it into place.
- `harden --add-hooks` needs `--hooks` and wires only the hooks you name. Before, it wired all of them.
- **Removed:** seven hooks (`hyperv_lock`, `golive_block`, `heredoc_guard`, `compact_gate`, `launch_throttle`, `warden_digest`, `follow_sweep`) and the `sed -i` rule. Copies you installed stay and keep running until you remove their settings entry and the file; `install_hooks.py --check` names them.
- **Removed:** `map`, `status`, `drift`, `layout`, `capreview` and `refresh` as entries. `cap_review.py` stays, and `audit` now shows a rule in two files, a hook wired twice and the hooks of plugins.
- `footprint` counts folders inside the home folder from `~`: before, all of them were one row on Windows.
- `footprint` holds each session to its own project's grants, and a `Read` rule no longer covers a write.
- `warden_review.py` has `report`, `set` and `reset`.
- The pages say that the push gate only logs until you run `warden_review.py set push_gate guard`.
- The skill says what it can do for Codex, Antigravity and Grok Build: rules read by hand, the push check and the CI stamp as plain commands.
- Every script and hook has `--help` with an example, and a folder that is no git repository gives one line.

## Before 2.0.0

The entries up to 1.1.94 are in the repo's history, at the tag of the last 1.x release of the warden pack.
