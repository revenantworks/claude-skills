# Voice profile

Read on `build` (the voice group) and on `export voice`. The stored voice belongs to the brand and lives in its definition or in the `voice.md` beside it. Using it for one message is commscribe's job. So is learning from a user's edits: `commscribe voice diff` proposes the change, and an approved one enters here through `build`.

## The eight fields, in order

1. **Name**: the brand name, often with a kind of surface.
2. **Register map**: one row per surface. A surface that is not in the map takes the nearest row, and the audit says which.

   | Surface | Formality | Energy | Depth | Note |
   |---|---|---|---|---|
   | `<surface>` | 1 casual to 5 formal | 1 calm to 5 lively | 1 headline to 5 full detail | what changes here |

3. **Cadence**: sentence and paragraph length, how lists and headings are used.
4. **Lexicon**: words to use (product names in their exact form) and words to avoid, with the replacement.
5. **Sign-off**: closings and taglines, each with the surfaces it may appear on.
6. **Allowed surfaces**: where this voice speaks, and where it must not.
7. **Example pairs**: see below.
8. **Banned tells**: see below, plus the prefs for dashes and emoji.

Each field names its source. A field the guide left open is a `STUB` row.

## Example pairs

Three to five pairs, each `Before` (plain or off-voice) → `After` (in voice) → `why` (the dial or word rule it shows).

- Take each `After` from the brand's own approved copy where there is some, quoted exactly with its source. Mark a pair made in conversation `interview`.
- Cover at least two surfaces.
- No pair states a fact that is not true of the brand.

## Banned tells

Offer these six; the user keeps or drops each. Every entry says what to write instead.

1. **Inflation**: "pivotal", "game-changing", "testament to", "in today's fast-paced".
2. **Filler and hedges**: "it's worth noting", "arguably", "in order to", stacked qualifiers.
3. **Formula shapes**: groups of three by reflex, "not just X but Y", a last line that repeats the paragraph.
4. **Chat leftovers**: "Great question", "I hope this helps", "Certainly!", closing offers.
5. **Em dashes**: avoided by default; `prefs.dashes` decides.
6. **Emoji**: avoided by default; `prefs.emoji` decides.

Add the brand's own: words its market overuses, a rival's slogan shape.

## Where it goes

- **As a block in chat**: the eight fields in order, headed `<slug> v<version>`, for a project's instructions or a prompt.
- **As `VOICE.md` in a repo**: shape in `repo-files.md`.
- **Inside a design system**: in the README's content part (`design-system.md`).
