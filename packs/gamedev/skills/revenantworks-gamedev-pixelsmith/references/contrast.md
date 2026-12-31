# Contrast: terrain against unit

For a unit that vanishes against the ground, and for any choice of palette. It gives the one number the laws rest on: the value gap between an asset and the ground it sits on.

## The method

1. Take each colour as R, G, B on 0–255. Multiply engine colours on 0.0–1.0 by 255 first.
2. Value = (0.30 R + 0.59 G + 0.11 B) / 2.55, on 0–100.
3. Gap = |value(asset) − value(terrain)|.
4. **Pass at 25 or more, at every band.** A gap of 15 to 24 is marginal: it passes at near only, and only with a one-pixel outline in the opposite value, because the outline is gone at mid. Under 15 fails everywhere.
5. **Second opinion near a line.** When a gap lands within 5 of 25 or of 15, also compute CIELAB L* for both colours: linearise each 0–1 channel (c ≤ 0.04045: c / 12.92; else ((c + 0.055) / 1.055)^2.4), Y = 0.2126 R + 0.7152 G + 0.0722 B, L* = 116 f(Y) − 16 with f(Y) = Y^(1/3) above (6/29)^3, else Y / (3 (6/29)^2) + 4/29. Compare the L* gap to the same lines. If the two verdicts differ, the stricter one rules, and both numbers are printed.

Use the asset's **dominant** colour, the one covering most of its pixels, not its highlight. A highlight is a few pixels and vanishes at mid.

Hue is checked second, only among assets that already clear the value gap: two owners' colours differ in hue by at least 60 degrees and hold the same value within 5.

## The contrast table

Every asset class against every terrain type. Run it again when any colour changes.

```
| Asset (dominant) | value | Terrain A (value) gap | Terrain B (value) gap | … | Result |
|---|---|---|---|---|---|
| hut | 33 | hills 50 → 17 | forest 37 → 4 | | FAIL (forest) |
```

A row's result is that of its worst cell. A cell holds the gap and PASS, MARGINAL or FAIL, never a fix. The first fix
you name is the first one below that clears every terrain, so an outline never comes before a value shift.

## The fix ladder

Cheapest first, in the same order as the look test's findings.

1. **Move the asset's value** to a reserved end of the ladder: 70 or more and at least 25 above the lightest terrain it sits on (buildings and most units), or 15 or less and at least 25 below the darkest. With terrain inside 25–60, a value of 85 or more clears every terrain. Leave the terrain where it is: moving it moves everything.
2. **Outline** of one pixel in the opposite value, when the gap is 15–24 on one terrain and the asset is seen at near only.
3. **Split the class** into two variants with different values, chosen by the terrain below. Only when the game's terrain runs wider than 25–60 and no single value clears it all. The rule set states it as an exception to law 1.

Never fix contrast with more saturation. A saturated colour at the same value vanishes just the same in grayscale, and at mid.

## Two worked cases

| # | Asset | Terrain | Gap | Fix | After |
|---|---|---|---|---|---|
| 1 | Hut, dark brown (0.45, 0.30, 0.15), value 33 | Hills (0.55, 0.50, 0.40), value 50; forest (0.25, 0.45, 0.25), value 37 | 17 on hills, 4 on forest: FAIL | Value shift to light sand (0.92, 0.80, 0.52), value 80 | 30 and 44: PASS at every band |
| 2 | Warrior #d8d0b0, value 81, with white highlights over half the body | Hills #807860, value 47 | 34: PASS, but the block looks speckled at mid (M2) | Highlight cut to a tenth of the sprite | even block; nothing redrawn |

Case 1 is the usual mistake: the brown was chosen because a hut is brown. In grayscale, hut and forest were the same grey. Case 2 is invented.
