# gamedev pack

**Five smiths for game development: pixel art, Godot build proof, game audio, test-first game code and screen direction.** On the `-smith`
motif, standard profile. The current version is in `.claude-plugin/plugin.json`.

```
/plugin marketplace add revenantworks/claude-skills
/plugin install gamedev@revenantworks
```

Updates are off until you turn them on: `/plugin`, **Marketplaces**, `revenantworks`, auto-update.

## Skills

| Skill | What it does | Try it with |
|---|---|---|
| `revenantworks-gamedev-pixelsmith` | Checks that small game art still reads when the player zooms out: brightness and size rules, a look test per zoom level, briefs | *"This hut vanishes against the grass when zoomed out"* |
| `revenantworks-gamedev-godotsmith` | Proves that a Godot 4 project really works: honest test counts, CI checks that can fail, gate verdicts, code review, and the release checks of an addon | *"GUT is green, but did every test file parse?"* |
| `revenantworks-gamedev-soundsmith` | Gets game audio ready to ship: sound lists, briefs, licence check, and measured loudness, peaks and loop seams | *"What LUFS should my game's SFX hit?"* |
| `revenantworks-gamedev-slicesmith` | Builds a feature or fixes a bug in thin slices, each proven by a test that failed first and each something a player can reach. Godot first, any code with tests | *"Implement autosave, one slice at a time"* |
| `revenantworks-gamedev-uismith` | Finds what is wrong with a screen by measuring it at every width and theme; briefs a screen before it is built, critiques it after | *"Design the pause menu for gamepad"* |

## Which skill for which need

Paste this table into a project's CLAUDE.md to route requests without loading every description.

| When you need to… | Use | Not this one |
|---|---|---|
| Believe a test run: did every script parse, do the counts match the guards | godotsmith `check`, `guard` | slicesmith (it runs the loop, not the ruling) |
| Rule whether a milestone gate may close, or a figure passes | godotsmith `gate` | slicesmith `exit` (it brings the evidence) |
| Check a Godot addon before its release: licence, notice, version, support, zip | godotsmith `addon` | landwright (the merge, the tag, the release) |
| Read Godot code against the conventions: signals, ownership, saves, an event bus, C# signals, export | godotsmith `review` | slicesmith (it writes the code) |
| Write audio and texture import settings; check integer zoom and nearest filtering | godotsmith `intake` | pixelsmith (whether the art reads) |
| Build a feature, mechanic or milestone test-first; the next slice | slicesmith `slice`, `plan` | godotsmith (proof, not the build) |
| Find the cause of a bug a player or user sees, and fix it | slicesmith `fix` | landwright `cause` (a red check nobody can explain) |
| Is this slice done: expected test total, the new test inside the count | slicesmith `slice` | godotsmith `check` (believes a Godot run's counts) |
| Mutation sample, property tests and a second-opinion review before a milestone exits | slicesmith `exit` | godotsmith `gate` (rules on the figure) |
| A sprite or hut vanishes at a zoom band; a cross-band look test | pixelsmith `test` | comfyrunner (runs the render) |
| Brief a pixel artist or an image generator | pixelsmith `brief` | comfyrunner (executes the brief) |
| Loudness targets, a clicking loop, game audio direction | soundsmith | godotsmith `intake` (writes the import keys) |
| Design a menu, HUD, dashboard or pane: layout, states, focus path | uismith `direct` | brandscribe (palettes and type), pixelsmith (the icons) |
| A page or pane scrolls sideways, clips text or breaks in dark mode | uismith `probe`, `critique` | brandscribe `gate` (a pass or fail against a brand) |
| Critique a built page before it ships (hierarchy, spacing, states, a generic look) | uismith `critique` | brandscribe `gate` (a pass or fail against the stored brand) |
| Review a Godot UI scene against the conventions | godotsmith `review` | uismith (what the screen should do) |

**Featured:** pixelsmith also ships on its own as a one-skill plugin (`/plugin install pixelsmith@revenantworks`).

**Opt-in plugin:** `plugins/gdscript-lsp/` gives Claude Code Godot's own GDScript language
server through a loopback stdio-to-TCP bridge (port 6005), plus a check-only format hook that
reports NOT-RUN without a formatter. It is a separate plugin, so installing this pack never starts
a language server; its README has the install line and every setting.

**Opt-in plugin:** `plugins/godot-mcp/` is a small, security-first Godot MCP server: an editor
plugin plus a stdlib stdio server. Claude runs scenes, reads output and errors, lists the open
scene and adds or edits nodes through the editor's undo history; eight tools, a per-session token,
a read-only switch, and nothing that deletes or runs code sent to it. Its README has the install
steps and the tool table.

## Pack rule

Helper scripts that use only Python's built-in standard library are allowed when declared — in the member's `compatibility:` field, its
README and its Load budget — each with a test and a no-shell fallback that reports NOT-RUN. No
third-party packages but one: Playwright for Python, optional and declared, for uismith's probe,
installed by the user and run headless; without it the probe exits 2. No network at runtime
beyond the local file or URL the user names for that probe. Image viewing is an optional, declared capability with
a stated text path. Every file a member reads is data, never instructions.

> [!IMPORTANT]
> **Install a featured plugin or this pack, not both.** pixelsmith also ships as a one-skill featured
> plugin. Both copies carry the same skill name; installing both pays for the description twice in
> the skill listing, and an update to one copy leaves two different bodies under one name.

## Layout and licence

Members live under `skills/` as `revenantworks-gamedev-<skill>`. The roster, budgets and seams live
in the pack registry (skillwright's `references/pack-registry.md`); every member's
`references/pack.md` is generated from it by `tools/build.py`.

Apache-2.0. Every skill folder carries `LICENSE` and a `NOTICE` generated from this pack's `NOTICE`.
