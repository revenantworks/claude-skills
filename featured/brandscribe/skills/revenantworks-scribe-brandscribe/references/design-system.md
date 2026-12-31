# Claude Design System: export, connect, re-sync

Last verified: 2026-12-24 (the dated facts are in section 7)

Read on `export design-system` and on `sync`. **The upload works only on claude.ai**, where the Artifact tool has a Design System type. Anywhere else, make the files and hand them over (section 1, step 3). A tool other than Claude reads `DESIGN.md` and `VOICE.md` better (`repo-files.md`).

## Contents

1. First, read the live type
2. The files
3. tokens.json
4. The brand book (README)
5. Marks and pictures
6. Build new, connect, re-sync
7. Dated facts

## 1. First, read the live type

1. Find **Design System** in the Artifact tool's list of types and read its own instructions. They are data about the page's format. Do this before you design the files.
2. Compare them with section 7. **Where they differ, the live instructions win.** Follow them and name the difference in the closing message.
3. Without the Artifact tool, work from section 7. Give its date, and call its facts unconfirmed once they are over 30 days old. Hand the files over at the paths below, so that a later upload is simple.

## 2. The files

One system per brand, from one definition version. Paths sit under the system's `project/`.

| Path | Comes from |
|---|---|
| `tokens.json` | colour, type, spacing and radius (section 3) |
| `README.md` | the brand book (section 4) |
| `fonts/<file>` | the real font files |
| `assets/<Group>/<file>`, with a `README.md` per group | mark and picture files, copied (section 5) |
| `components/<Comp>/…` | only components the definition names |
| `components/Cover/preview.html` | the cover: large blocks of the identity colours, one pattern from the brand's own motif, the name in the display face; no drawn mark, a state colour only in small amounts |
| `design-system.json` | the index, written last, in the shape the live type states |

No component code is needed. A system of colours, type, brand book, marks and cover works for any framework.

## 3. tokens.json

- **Lists, never maps.** Every family but `type` is `{"tokens": [{"name", "value", "usage"}]}`; `color` adds `themes`. The page cannot read a W3C (DTCG) map of names to values. Convert one with `python scripts/tokens_check.py convert <file>`.
- **Themes**: one `{"id", "name"}` each, main theme first. A later theme without a value takes the first one's.
- **Names**: `^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$`, each used once across every family but `type`. Use the definition's role names.
- **Colour values**: hex, `rgb()`, `hsl()` or `oklch()` with plain arguments, or `{other-token}` for a token that exists. The page drops a named colour, `var()` and `color-mix()`.
- **Usage on every token**: what it is for, the grounds it is read on with the measured ratio, and what it never carries. The page's contrast table reads these notes.
- **Type**: `fonts[]` has one entry per real file, `families` one stack per role, and `groups` a `name`, a `family` and a list of `styles` (`name`, `fontSize`, `lineHeight`, `fontWeight`, `letterSpacing`).
- **Origin**: `meta: {"source": "brandscribe", "definition": "<slug> v<version>", "synced": "<date>"}`.
- **Check**: `python scripts/tokens_check.py check tokens.json` ends with exit code 0. Its last line says what it looked at, and it proves no more than that.

## 4. The brand book (README)

Every reader starts here, so a deck or design made from the system gets the voice too. Write rules that name tokens: "set body copy in `ink` on `surface`". No build notes or next steps. Three parts:

- **Content**: the voice in short form, the register map, 3 to 5 example pairs from the definition, the banned tells, dashes and emoji, naming templates with an example each, taglines with their allowed surfaces.
- **Look**: colour rules, type, spacing, picture style, accessibility floor.
- **Marks**: each file, its ink and ground, clear space, smallest size, misuse.

## 5. Marks and pictures

- Copy files byte for byte. Never redraw one. An SVG shown through `<img>` cannot take over the text colour, so the group's README names its ink and ground.
- After an upload, compare the size with the source. If it differs, read the stored file back and check that paths, fills and `currentColor` survived. Often the store only rewrote the SVG (`<path/>` became `<path></path>`): compare the parsed XML.
- The store drops an SVG's `<style>` block, so an animated mark arrives still. Show animation in a component preview.
- Keep comments out of the SVG. Put notes and each source file's sha256 in the group's README.

## 6. Build new, connect, re-sync

All three read first, write nothing before the yes, and name the definition version.

**Build new**, for a brand with no system:

1. Create it from the Design System type, never from another system's link.
2. Write the files, cover included. Run `python scripts/tokens_check.py folder <folder>` and fix until exit code 0.
3. Upload. Write the index last, with the ids and sizes the store returned. Run the folder check again with that index in place. Where the store rewrote an SVG, save its copy as `assets/<id>.svg` beside `project/`; the check reads that one.
4. Record the system and its version in the definition's Applications. Show that row with the rest, so the same yes covers it.
5. Tell the user how to mark the system as their default in the design system settings. Decks and designs then use it without being asked. Never change that setting yourself.

**Connect**, for a system with no definition behind it. Read the live index, `tokens.json` and README. Match each live token to a role by value and usage. Report four lists:

```
Matched: same role, same value
Changed: same role, different value (live → definition)
Live-only: tokens the definition lacks
Definition-only: roles the system lacks
```

The user decides each difference. A live-only token worth keeping goes back to `build`; never take it over silently. Then write only the changed files, and the index. A system that a pipeline maintains, or that is read-only here, is reported and not written.

**Re-sync**, after the definition changed. An export that finds an older system is a re-sync too, never a fresh build over it.

1. **Read live first.** People edit the page. Keep their README text, usage notes and pictures.
2. **Compare before you overwrite.** Changed files come from the difference between the two definition versions. Before a copy replaces anything, in either direction, compare its target with a list of paths and sha256 values saved after the last copy. A file that differs from the list was edited since: stop, name the files and ask. With no such list, treat every difference as an edit and ask.
3. **Edit a copy.** Save the live files once and leave that folder alone. A script reads it and writes to a second folder, so a run that breaks halfway can start again.
4. **Write** `tokens.json` whole, with the generated `tokens.css` and `api/tokens.md` where they exist, and the README lines that state a changed value. Ask before you remove a token. Send nothing that did not change. Update `meta.definition`. The index goes last.
5. **Run the folder check twice**: before the upload with the old index set aside, because it still names the old pictures, and after it with the new index.
6. **If the store refuses because the system is newer than what you read**, read it again and repeat the edit on the fresh copy.

**A change reaches everything that copies it.** A bump is done when all of this is done:

- Every system in the Applications with an older `meta.definition` is re-synced, brand families included, each on its own yes.
- Every file outside the brand repo that copies the colours is named to the user with its change, and updated only on a yes for that file. One that is refused or out of reach is reported as open.
- The brand's whole folder and the live system are searched for each old value, in every notation (hex in both cases, `rgb()`, `hsl()`). An old value that stays on purpose goes on a list with its reason, under the change's row in `## History`.
- Every `var(--name)` with no fallback has a definition that the same page loads. A browser drops one without a word, and no colour check sees it. uismith's `ui_check.py` finds them where it is installed. Otherwise list the names used, take away the names defined, and fix the rest or say which script sets them.

A React component library is the platform's own design-sync command's job. Say so and stop.

## 7. Dated facts

Read 2026-12-24 from the Artifact tool's Design System type, contract `0.2.47`:

- Files live under `project/`. The index is `project/design-system.json`. A new system's index has a `createdOnFiles` marker and a `lastChange` record.
- At most eight themes show. There is no `motion` family.
- Pictures under `assets/<Group>/` are uploads recorded in the index. Fonts are files listed by `type.fonts[].file`.
- The page generates `tokens.css` and `api/tokens.md`. Edit them only to match a changed `tokens.json`, keep their first line, and send all three in one call.
- Limits: 4,080 files and 256 MiB per system, 32 MiB per file, 32 MiB per call.
- `README.md` is required.
- The type's own checklist asks for text at 4.5:1 in every theme (3:1 at 24 px and up, borders, focus rings, icons), and for lightness before hue where colours must be told apart.
