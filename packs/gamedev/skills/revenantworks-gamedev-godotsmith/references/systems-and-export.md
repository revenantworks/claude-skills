# Saves, state machines, export and the play log

Read this in `review` when a change touches one of the four. How the engine calls work is in the Godot documentation.

## Contents

1. Save files
2. State machines
3. Export
4. A play log and engine errors

## 1. Save files

What a save holds and why its bytes must repeat: `determinism-and-state.md` section 2.

- **Write under `user://`, never `res://`.** `res://` is read-only in an exported game.
- **Never leave the only save half written.** Write a new file, rename it over the old one, and keep the last save as a copy.
- **Give every save a format number.** Loading moves it forward one version at a time. Each step has a test with an old save.
  A new field with a default needs no new number.
- **Build the loaded state beside the running one, then swap.** A failed load leaves the game as it was and says why.
- **Clear what the screen remembers** when a game is loaded or restarted ("already shown this season"). Test it with a second
  game on the same day.
- **A save a player can share is untrusted.** Read plain data and check each field. Never use a format that can carry objects
  or scripts.
- **Test:** save, load, save again, compare the two files byte for byte.

## 2. State machines

- A state asks for a change, and the machine decides. Enter and exit code run every time.
- Save the name of the state and its data, not the node.
- Test every allowed change, and one that is not allowed.

## 3. Export

- **Commit the export presets, never the passwords.** Those come from the CI secret store or an ignored file.
- **The export templates have exactly the editor's version.**
- **Test the exported game, not the editor.** Start it headless for a limited number of frames and check the line it must print.
  An export that exits 0 can hold no code. Check what is in the package.
- **JSON, CSV and text files need an include filter.** They load in the editor and are missing in the export. List the data
  files the game reads and check that each is in the package.
- **Take speed figures on the build players get**, and name the export mode.
- **A new platform:** before anyone installs anything, list the engine version, the templates, the exact versions of the
  platform's tools, and the settings the export checks.
- **On a device:** ask it which program is in front before every key you send. Stop when it is not yours.
- **One version number, in one place.** The build reads it from the project.

## 4. A play log and engine errors

A play log lets you match a recorded playtest with what the game did. whisperrunner's `playtest` page says which fields a
recording needs. This is the Godot side.

- **One autoload writes one JSON Lines file per start** under `user://`. It stays off in headless runs unless a flag turns it
  on. Fields: `wall` (local time with milliseconds and offset), `mono_ms` (`Time.get_ticks_msec()`), `session`, `seg` (one
  higher after each load, new game or restart), `tick`, `day`, `kind`, `detail`.
- **It only reads the game.** A test shows that the state hash is the same with the log on.
- **A mark key** writes a `mark` line and shows a counter on the screen, so that the picture and the log both have it.
- **Engine errors** (Godot 4.5 and later): make a subclass of `Logger` and register it with `OS.add_logger()` in the
  autoload's `_init()`. Its functions are called from other threads, so guard the file with a `Mutex`, and never call
  `print()` in it. Script traces are empty in a release export unless **Always Track Call Stacks** is on.
- **Write a repeated error once**, then one line per ten seconds with the count and the first and last time.
- **`godot.log` is renamed at the next start.** Choose the engine log by its times, not by its name.
