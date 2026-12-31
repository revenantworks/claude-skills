# Changelog — revenantworks-gamedev-uismith

## [2.0.0] — 2026-12-31

Written again for five AI tools (Claude Code, Codex, Antigravity, Grok Build, LM Studio), and shorter. Its test cases ran again with one model in Claude Code.

- A brief is a brief: "just write it" no longer produces page code.
- The table of states always has a row for long content. A redesign starts with the list of today's menus.
- The description also reacts to pop-ups, touch, the Back button, UI scale, flaky layout tests and playtest notes.
- The rule about the weight of a shared script left the skill.
- One rule for tap targets: 24 px is the floor, 44 px is the size for touch.
- `audit` on one page is part of `critique`. `audit` on a whole game stays.
- The probe page is shorter and holds the checks for iframes, stand-in data and saved data. The game audit and the interaction checks are one page. The page about one company's page kit and the lessons list are gone.
- `ui_check.py` no longer says CLEAN when a folder holds no HTML or CSS, or when the waiver file is missing: it ends with one line and exit 2.
- `ui_check.py` finds lines addressed to ChatGPT, Codex, Gemini or Grok as well as Claude.
- `probe.py` tells you to install only Chromium, and a wrong `--out` ends in one plain line. Both scripts show examples in `--help`.
- `probe.py` compares a dark page with its light colours at the same width, and a `--view` that changes nothing on the screen is NOT-RUN.
- `probe.py` measures a VS Code page that uses only `--vscode-*` variables in every theme, with stand-in colours. A font list passes when a later font in it is installed; a declared font that did not load still fails.
- The skill asks before it runs a project's build command.

## Before 2.0.0

The entries up to 1.3.28 are in the repo's history, at the tag of the last 1.x release of the gamedev pack.
