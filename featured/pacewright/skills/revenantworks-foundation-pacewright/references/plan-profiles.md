# Plan profiles — every plan-dependent number in one place

Last verified: 2026-12-23

Read when a figure in tokens, units or CI minutes is needed (SKILL.md — Load budget).
**Volatile** (calendar class, 60-day cadence): plans, their multipliers and CI pools change.
`pacewright refresh` re-verifies this file and nothing else.

The modes are written in percentages and port unchanged across plans. This file turns them into
absolute numbers. Two lines select the profile; the user edits them, in the local overlay
(`.dispatch/local.yaml`) or in chat:

```yaml
model_plan: ultra     # ultra | max | pro (old names: max-20x reads as ultra, max-5x as max)
ci_plan: free         # free | pro | team
```

## Model plans

Read 2026-12-23 on `https://claude.com/pricing` and
`https://support.claude.com/en/articles/17728952-what-is-the-ultra-plan`.

| Field | ultra | max | pro |
|---|---|---|---|
| Relative allowance, weekly | 10× | 5× | 1× |
| 5-hour window | none once the account is verified (a temporary one until then) | yes | yes |
| Fable's share of the week | up to half | up to half | none: paid with usage credits |
| Tokens per weekly point | measured | measured × 0.5 of ultra until 3 readings | measured × 0.1 of ultra until 3 readings |
| Parallel units, ceiling | 5 | 3 | 1 |
| Largest unit before a split | 0.8 × the smaller room left (every plan) | same | same |
| Top-model switch | yes | yes | no |
| Turbo available | yes, rig-aware: writers 6, all units 12, heavy launches through the rig gate (`turbo.md`) | yes, rig-aware as ultra; the entry question offers 3 as the lower number | no |

- **Relative allowance** is the provider's own multiple of Pro, used only as a scaling ratio.
- **Tokens per weekly point is in harness-reported tokens**, never cache-inclusive
  input-equivalent, which runs many times larger for the same point (`accounting.md` — every
  calibration constant names its unit).
- **Tokens per weekly point is never a shipped constant.** It is measured on the current plan
  (`window-fit.md` — Calibration). After a plan change it is scaled by the ratio above until three
  readings on the new plan re-measure it, and every conversion made on a scaled figure says
  "scaled, not measured".
- **The first week on a new plan runs the pace throttle.**

## CI plans

CI figures verified 2026-12-23 against GitHub's Actions billing page
(`https://docs.github.com/en/billing/concepts/product-billing/github-actions`).

| Field | free | pro | team |
|---|---|---|---|
| Included compute a month (private repos) | $12 per account | $18 per account | $18 per organisation |
| The same in Linux 2-core minutes | 2,000 | 3,000 | 3,000 |
| Hosted floor kept back (25% of the pool) | 500 min | 750 min | 750 min |
| Default runner | self-hosted | self-hosted | self-hosted |

Per-minute rates (the same page, "Baseline minute costs"): Linux 2-core $0.006, Windows 2-core
$0.010, macOS $0.062. A free organisation gets the free account's $12.

- **The pool is money, not minutes**: the provider states it "as a monetary amount, not a fixed
  number of minutes". The meter paces dollars and shows Linux-equivalent minutes; a Windows
  minute draws 1.67 Linux minutes, a macOS minute about 10.
- It resets at the start of each billing cycle.
- Public repositories on standard hosted runners and every self-hosted runner do not draw on it.
  Larger runners are billed even on public repositories.
- The floor is policy, not a provider figure: it keeps hosted minutes for runs only hosted CI can
  prove, and covers the usage report's lag (`modes.md` — CI minutes).

## Shipped defaults

Any figure measured on the author's environment ships here labelled with its plan, sample count
and date, and is used only until the local calibration replaces it (`accounting.md` — first-run
calibration). None is shipped at 1.0.0: every token figure is marked `measured`, so a fresh
install asks or runs `unfitted` until its own readings exist.
