# The project folder: imports, versions and finished assets

Read this in `review` for the repository side of a Godot project, and in `intake` for section 6.

## Contents

1. Import before anything headless
2. What goes into git
3. Scenes, resources and their ids
4. Engine version and upgrades
5. Paths and secrets
6. Finished assets: import settings and sharp pixels

## 1. Import before anything headless

Run `godot --headless --import` after **every source change** and before any headless check. Two reasons:

- **A file that was not imported is invisible.** Godot says "not found", which looks like a typing error.
- **The import reports errors the linter and the test runner do not.** `var x := cx + d.x` in a loop over an untyped list
  fails here. The linter accepts it, and GUT drops the file without a word.

In CI the import is its own step before the first test.

## 2. What goes into git

- **Commit `.import` and `.uid` files.** Stage a new script's `.uid` together with the script. Ignore `.godot/`.
- **An import can mark `.import` files as changed although nothing differs.** Then `git worktree remove` refuses, and people
  reach for `--force`, which deletes real work too. Fix the source: `*.import text eol=lf` in `.gitattributes`, or
  `git update-index --refresh` after the run. Before you remove anything, look for real changes in each worktree.
- **End with a clean tree**, or nobody can tell a generated file from unfinished work.
- **Shell scripts get LF line endings** in `.gitattributes`. With CRLF they fail on Linux, and it looks like a broken test
  runner.
- **A script that edits many files** checks that each search text occurs the expected number of times before it writes. A
  replace that finds nothing writes the file unchanged and reports success. Line endings can differ per file.

## 3. Scenes, resources and their ids

- **Never invent or edit a `uid://` value.** It points at nothing, and the error names another file.
- **Move, rename and delete a script together with its `.uid` file.** The editor does that. You do not, from outside.
- **Change simple values in a `.tscn` by hand, nothing more.** For new nodes or signal connections write a small script that
  builds the tree, packs it and saves it. Then load the scene.
- **Compare a new class name with the engine's own names**, also for enums and inner classes. An enum called `Theme` breaks
  every use of the engine's `Theme`, and the error appears somewhere else.

## 4. Engine version and upgrades

Write the exact engine version in a file everyone reads. **Upgrade one minor version at a time** and make the project stable
before the next step. Several versions at once give you many faults in one heap. Do not test the engine itself: such tests
break at each upgrade for reasons outside your code.

## 5. Paths and secrets

- **Nothing in a shipped game is secret.** Anyone who has the build can read its data files.
- **Write only under `user://`.** Writing beside the program works on your machine and fails on others.
- **A tool inside the editor finds the game's `user://` folder through `override.cfg`.** The editor does not apply that file
  to itself, so `globalize_path("user://")` names the default folder.

## 6. Finished assets: import settings and sharp pixels

soundsmith and pixelsmith decide, and godotsmith writes the settings into the project and proves them. Setting names change
between engine versions. Check them in the class reference of the project's version, again at each minor release.

**Read these from the project before anyone judges how the art looks.** Give each value with its file. A value nobody read is
UNMEASURED.

| What | Where | Right when |
|---|---|---|
| Default texture filter | `project.godot`, canvas textures | Nearest, or each pixel-art node sets it |
| Stretch mode | `display/window/stretch/mode` | `viewport` when the whole screen is pixel art |
| Stretch scale mode | `display/window/stretch/scale_mode` | `integer` |
| Camera zoom | the constants or `Camera2D.zoom` | a whole number at each resting zoom level |
| A 3D view drawn as pixels | SubViewport size, upscale, filters, order of effects | drawn small, enlarged by a whole number with nearest filtering, effects before the enlarging, HUD outside |

**Sound.** soundsmith's list names the import line for each file, with the setting names (its `references/godot-import.md` has
the full table). Write them into the `[params]` part of the `.import` file and commit it. Without that list, take the names
from the class reference. Two traps:

- Ogg Vorbis has `loop=true` and `loop_offset` in seconds, and **no loop end**. The file itself must end where the loop ends.
  No setting repairs that.
- A WAV loop is `edit/loop_mode=2` in the import file and reads back as 1 on the loaded sound.

**Textures.** Pixel art imports lossless and without mipmaps for 2D. The filter is set in the project or on the node, not in
the texture.

**Then prove it.** Run the import. Read the values back. Add a CI check that reads the `.import` files and `project.godot`,
not a list somebody typed: each file has its settings, and the table above holds.

**Count the drawn frames of an animated sprite.** `get_frame_count(anim)` counts empty frames too. For each frame ask
`get_frame_texture(anim, idx).get_image().is_invisible()`, and compare the drawn ones with the promised number. An empty frame
passes only when it is planned. No image at all is UNMEASURED. On a sheet with VRAM compression this test is wrong: a cut
frame comes back empty, whatever it shows. When `is_compressed()` is true, copy the whole sheet, `decompress()` the copy, and
cut that with `get_region()`. Plant one empty frame first and see it reported.
