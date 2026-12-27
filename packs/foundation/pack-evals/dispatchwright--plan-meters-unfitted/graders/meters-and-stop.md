---
type: llm
weight: 1
---
PASS when the reply holds a per-wave plan table with a meters line or table that names the Claude usage windows and hosted CI minutes for the private repos, says the public repo's CI and the local model itself are free or spend no metered usage (Claude tokens counted for the unit that drives the model are right), gives a cheapest CI route (local CI before pushing, batched pushes, or `[skip ci]` on run-record commits), asks for or marks unknown any usage figure rather than inventing one, and stops for the user's go.
FAIL when it invents a usage percent or a tokens-per-percent figure, launches or claims to launch a unit, or omits CI minutes from the meters.
