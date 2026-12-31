# Fit: will the plan fit before the reset?

Read this for `dispatchwright fit` and to fill the `window` column of a plan. The fit is information. A plan that does
not fit may still run; the user decides.

## Estimate each unit

`est. tokens` always says what it rests on:

- `median of N rows`: actual tokens of finished rows of the same class;
- `user`: a figure the user gave;
- `unestimated`: no basis. Ask for one.

A row that starts N agents counts N times. `est. wall` comes from measured rows too; without them write `—`.

## From percent to tokens

Providers do not publish how many tokens a percent holds. Only two sources count:

- **measured:** the tokens of a finished wave divided by the change in percent over that wave, with no reset in
  between. Use the median of the last ten. With one measurement, write "one data point";
- **given:** the user's own figure.

With neither, every row reads `unfitted`. Never derive a figure from a plan's price, a context size or memory. Use the
tool's own token count, and never mix it with a count that includes cache reads. Measurements are kept in
`~/.dispatch/usage-calibration.json`, one point per wave: run, wave, tokens, percent, date.

## Fit

1. Room in a limit = (100 − used) × tokens per percent × 0.85. The 15% margin stands in the caption.
2. Walk the units in plan order and add up. Test the total against every limit the plan has.
3. Mark each unit with the first window it fits: `this 5-hour window`, `next 5-hour window at HH:MM`, `next week`.
   Without a 5-hour limit, write `this week`. The count starts again at a full window.
4. Split only between units, and keep the plan's order.
5. A unit larger than a whole window reads `too large`. Cut it into smaller units before you ask for the go.
6. A unit that needs hosted CI minutes the month no longer has reads `waits for CI minutes`.

## Show it

```text
Run 2026-01-12-docs · margin 15% · 5-hour 30% used, resets 14:00 · week 60% used, resets Tue 09:00
measured: 5-hour 3 points, week 2 points

| unit | class      | model            | effort | est. tokens             | est. wall | window                      |
|------|------------|------------------|--------|-------------------------|-----------|-----------------------------|
| U1   | mechanical | <small model>    | low    | 100k (median of 4 rows) | 2 min     | this 5-hour window          |
| U2   | structured | <everyday model> | medium | 900k (user)             | 23 min    | this 5-hour window          |
| U3   | judgment   | <hard model>     | high   | 1.5M (user)             | 50 min    | next 5-hour window at 14:00 |

Meters: week 60%, this plan about 13 points · CI minutes: none, local checks · GitHub API: a few calls
U1 and U2 fit now. U3 fits after 14:00. Start U1 and U2 now and U3 at the reset, or all three?
```

Then stop for the user's go. If the user says "go" for rows with no measured fit, write `unfitted (user go)` and start
with the smallest.

A unit added later is fitted against a new reading. Name it in one line, and ask only when it no longer fits.

## After each wave

Write the actual tokens beside the estimates. Add one measured point per limit, if the percent went up and no reset
came between.
