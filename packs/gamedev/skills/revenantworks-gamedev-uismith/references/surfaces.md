# Surfaces: editor panel, game menu and HUD, store page

For a screen that is not a plain web page.

## Panel inside an editor or another host

The host sets the width, the theme and the fonts.

- **Width.** Add the narrowest width the host allows, measured in the host, to the probe's list. A side panel is often narrower than a phone.
- **Theme.** Colours come from the host's variables, never from values in the panel. A VS Code webview gets a body class per theme (`vscode-light`, `vscode-dark`, `vscode-high-contrast`) and each theme colour as a variable: `--vscode-` plus the colour id with hyphens for dots (`--vscode-editor-foreground`). `probe.py` sets the classes and gives each colour variable the page does not define a plain stand-in colour. That proves the fit, not the look: for the real colours probe a scratch copy that defines them.
- **High contrast** is one of the themes when the host has it.
- **Density.** Dense, quick to scan, one main action per view.

## Game menu and HUD

The probe cannot look inside a game. Check fit from the user's screenshots, one per resolution and state. godotsmith proves the run and reviews the scene. Every screen of a game together: `game-audit.md`. Godot 4 is the worked case.

- **Resolutions, not widths.** List every target display with its shape: 16:9 from 1280 by 720 up, plus 16:10, ultrawide, 4:3 or a handheld if supported.
- **Anchors and containers.** Controls sit in containers or on the screen edges, never at fixed pixel positions, so another shape moves them instead of cutting them.
- **Focus path.** Every control can take focus by keyboard and gamepad, and focus is visible. Each screen names its first focus. Where the order would go wrong, set the neighbours. In Godot 4, `grab_focus()` (usually deferred in `_ready()`) gives the first focus; without it a gamepad does nothing at the start.
- **Text at a distance.** State the smallest text height at the lowest resolution, and where the figure comes from (the platform's own guideline). Never invent one.
- **HUD.** It shows what the moment needs, keeps clear of where the player looks, and stays inside the safe area.
- **A longer text in an existing row** uses up that row's width. Check it with the longest real content at the smallest resolution, on the merged build and not on each branch alone.
- **A test screen checks its own premise.** A "full list" taken from a live game state can be empty next month and still pass. Assert that the rows are there, or pin the content.

## Store page

uismith gives the order of the sections, what is seen first, and the fit of a preview the builder can open. The words are commscribe's, pixel-art pictures pixelsmith's, the brand check brandscribe's.
