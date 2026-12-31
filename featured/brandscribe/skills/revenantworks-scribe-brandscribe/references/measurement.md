# Measurement: contrast and colour distance

Read whenever a figure is published or checked. A figure without a computation behind it is not published.

## 1. How to measure, best first

1. `python scripts/tokens_check.py contrast "#1a1a1a" "#ffffff"` gives the WCAG 2.x ratio of two hex colours. Keep the quotes: without them a shell reads `#` as a comment. Convert `rgb()`, `hsl()` or `oklch()` to hex first (step 2). It refuses a see-through colour: mix that with its ground first, then measure the result.
2. The AI tool's own code runner with the same formula (relative luminance per WCAG 2.x, ratio `(L1 + 0.05) / (L2 + 0.05)`). Use it also for what the script does not cover: CIEDE2000 distance and OKLCH conversion.
3. With neither, write **"unmeasured on this surface"** beside the value and name the command that would measure it.

Before you trust colour-distance code, let it reproduce one published CIEDE2000 pair (Sharma, Wu and Dalal's test data) and print that beside the first result.

## 2. Floors

- Body text 4.5:1 on every ground it is read on, in every theme. Large text (24 px and up, or 19 px bold) 3:1.
- Borders, focus rings, icons and marks that carry meaning 3:1 on their ground.
- A stricter floor of the brand wins. An access theme is also measured against the need it serves.
- State is never colour alone: add a word or a change of form. Colours that must be told apart differ in lightness, not only in hue.

## 3. What to measure

- **The pair as it is painted.** A colour that passes on its designed ground can fail on a raised surface or inside a chip. The fix changes the colour or its ground, never the floor.
- **Every role on a ground that changed.** After a change to a ground or surface, measure again every role read on it, in every theme. Take the list from the token file (each role's `usage` note names its grounds), not from the list of edits. Give the number of pairs measured beside the number that passed.
- **The tightest pair.** After a palette change, note in the definition which pair sits closest to its floor, with its figure. Measure that one first next time.
- **With the checker that will judge it.** When a design system page, a CI check or a linter grades the palette, verify a fix there. A linter that scores every colour on white gives false failures on themed pages: confirm those pairs with the script and report the linter's rows as unresolved.

## 4. Several themes, several brands

- A colour-distance floor holds for the theme it was measured on. For another theme, take that theme's own tightest existing pair as the floor and print it beside the result. A colour that clears that but not the stated floor is reported as exactly that.
- Where several brands must be told apart, compare the values every brand carries today, per theme, for two roles: the text ink and the colour used for large areas. Print the pairs measured and the closest pair. With no stated floor, claim no pass.
- Put all their icons on one sheet at 16, 32 and 192 px and look at it. Until somebody has looked, report the set as "not looked at".
- A repo's colour check that names one file measures only that file. When a build adds a definition, add it to that check and prove it with one planted failure.
