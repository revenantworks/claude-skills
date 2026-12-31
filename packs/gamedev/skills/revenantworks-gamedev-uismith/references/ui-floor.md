# UI floor: what a built page must hold, with or without a brand

For Critique, with `ui-review.md`. With a brand, the brand's values win where they are stricter. Without one, this floor is the whole standard.

Each line names the rule of `scripts/ui_check.py` that covers it, or **reader** when only a person or a model can decide. Run the checker on **built** output (the folder a browser would load), once, after the edits.

## Contents

1. Name the system first
2. The floor
3. Colours the browser picks
4. Motion
5. Patterns that look generic (P3)
6. With a brand
7. Out of scope

## 1. Name the system first

Write these down from the page or the brand definition, so that every fix fits one system:

- **Type roles in use** (display, heading, body, label, code) with size and weight. A page with seven body sizes has no body role.
- **Line length:** 45 to 75 characters for running text.
- **Spacing scale:** one base unit and its steps. The space between siblings comes from the container's `gap`, not from a margin on each child.
- **What the blurred page shows first.** It should be what the reader needs first.

## 2. The floor

| Check | Floor | Covered by |
|---|---|---|
| Text contrast | 4.5:1, or 3:1 for large text (24 px, or 18.66 px at weight 700), on the ground it is painted on. Unmeasured: a ground that cannot be resolved, faded text, a second light or dark theme, text a script writes. A theme with another name (`.theme-dracula`) is not seen, and the probe measures no contrast: compute the ratio from its colours, or write "unmeasured" | R11 |
| Body text | 16 px for running text in the main content; under 12 px is a P1. The checker lists what it counted as running text | R20 |
| Line length | 45 to 75 characters | R21, reader |
| Heading space | more above a heading than below it | reader |
| States | every control has hover, focus, active, disabled; every data view has loading, error, empty | reader (R12 for focus) |
| Focus | visible on every control; an outline is removed only when something replaces it on the same element | R12, R31 |
| Names | every control has a label (a placeholder is none); a button with only an icon has a name | R5, R6, R7 |
| Images | `alt` on every image, `alt=""` when it is decoration | R4 |
| Document | `lang`, a viewport tag, one `h1`, no skipped heading level, no id used twice | R8, R9, R10, R13 |
| Files | every local image, script, stylesheet and font is in the built folder; every font family has a source | R1, R2, R3 |
| Custom properties | no element is painted with a `var(--name)` that nothing defines and that has no fallback: the browser drops the whole line without a word. Unmeasured when a script or another file may define it, the host sets it, or another rule may win | R32 |
| Targets | at least 24 by 24 px, measured on the element that takes the press, not on an icon in it. A checkbox counts the larger of itself and its label. The 44 px for touch is not checked here (`direction.md` section 4) | R19 |
| Width | real content at narrow and wide widths, no fixed wide container | R18, probe |
| Choices | about four options at one decision, not more | reader |

`python scripts/ui_check.py --list-rules` prints all rules. **A waiver** is a line `RULE GLOB REASON` in `.ui-check-ignore` in the scanned folder. Without a reason it does not count. Name every waiver in the reply.

## 3. Colours the browser picks

Easy to theme and often forgotten: the text selection, the focus ring (R31 checks these two), the scrollbar on a themed ground, the caret in inputs, and equal-width digits in tables.

The **open list of a native select** is drawn on the browser's own ground. Give each `option` `color: CanvasText; background-color: Canvas`, which follows the page's `color-scheme`. Otherwise light text can land on a light list and a row looks blank. A picture of the closed control never shows it.

## 4. Motion

- **Length:** a press or toggle 100 to 150 ms, a change of state 150 to 250 ms, an overlay or a layout change 250 to 400 ms. Longer needs a reason. Leaving is about a quarter faster than entering.
- **No bounce** (R17) unless the brief chose it.
- **Content is visible by default.** Never hide it and wait for a script to show it.
- **Animate transform and opacity**, not width, height, position or margins (R15). `will-change` belongs on the state that moves, not on the resting one (R16).
- **Reduced motion:** shorten, and swap movement for a fade. Keep the feedback (R14 checks that the block exists).

## 5. Patterns that look generic (P3)

These make a page look assembled. Each is a question, never a ban. A brief that chose the pattern answers it.

| Pattern | The question | Rule |
|---|---|---|
| Equal cards with an icon each | Do the items really have one shape? | reader |
| A card inside a card | Does the inner border group something? | R28 |
| Three big numbers in a row | Does the reader need these numbers? | reader |
| Gradient text | Does it mean something, and can it be read? | R22 |
| Blurred glass panels | Is something behind them worth seeing? | reader |
| A thick stripe on one side of a box | Does it mark a real state? | R23 |
| A coloured glow | Is something giving off light? | R24 |
| A hard shadow without blur | The style of the whole page, or one stray? | R25 |
| Emoji as icons | Do they look the same everywhere? | R26 |
| Monospace for plain text | Is it data or code? | reader |
| Very wide letter spacing, giant type | Can it be read in the smallest window? | R27 |
| A small capital label above every heading | Does it add anything? | R29 |
| Section numbers | Does the reader use them? | reader |
| Many single colours | A system, or an accident per part? | R30 |
| A modal for a task that need not interrupt | Could it be in the page? | reader |
| Light or dark by type of product | Did the reader's situation choose it? | reader |

## 6. With a brand

Run the brand's own checks too: brandscribe's palette check when it is installed, else compare the values with a script. Check type roles and fonts against the definition. Put all rows in one list and tag each with its source, brand or floor.

## 7. Out of scope

Native phone apps, the speed of the code, charts (use a chart guide), and building or redesigning the page.
