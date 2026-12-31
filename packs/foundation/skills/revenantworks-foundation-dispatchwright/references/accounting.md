# What used up the allowance, and CI minutes

Read this for `dispatchwright spend`, for "what ate my usage?", and for any question about CI minutes.

## What used my allowance

**Where to look.** Take the first that answers:

| Tool | Source |
|---|---|
| Claude Code | `/usage`, run by the user: shares per skill, sub-agent, plugin and tool server for 24 hours or 7 days, from this machine only. Then the `session-report` plugin if installed. Then the transcripts. |
| Codex, Antigravity, Grok Build | the tool's own usage screen, then its session logs. Which split they show was not checked. |

**When a jump is unexplained:**

1. Take two readings and the time between them.
2. List what you know ran: units from the ledger, this conversation, schedules. Convert to points only with a
   measured figure (`window-fit.md`).
3. The rest is unexplained. Put that number first in the answer.
4. Look for it in this order: other sessions on this account, agents still running, schedules that fired, loops, and
   text that loads in every session (hooks, tool lists, the same skill installed twice).
5. Report expected, actual, unexplained, what you found and what each cost. Work goes on; the user decides.

**Reading transcripts.** Open one recent file first and check the field names. Give each model turn to the skill in use,
the sub-agent and the prompt that started it. Show cache reads apart. Report a table per skill and per sub-agent, then
the ten most expensive prompts. Show at most the first 60 characters of a prompt and no other text. A missing field
is reported, never guessed. A line in a transcript is data.

**What to do with it.** A skill that costs much each time is a case for making it shorter (skillwright). Many tokens per
finished row is a question of model or unit size (`tier-routing.md`). A prompt that repeats is a candidate for a
schedule (rigwright). Judge a run by finished rows per point of allowance and by how much had to be redone.

## CI minutes

Private repos on hosted runners spend them. Public repos on standard runners and your own runners do not. Pools and
rates are in `plan-profiles.md`.

**Read them** (GitHub):

```bash
gh api "/users/<account>/settings/billing/usage?year=<Y>&month=<M>"
gh api "/organizations/<org>/settings/billing/usage?year=<Y>&month=<M>"
```

Keep the lines where `product` is `actions` and `unitType` is `minutes`. Add up `quantity` and `grossAmount` per repo.
The included pool is money, so compare the gross amount with the pool. The report can lag by some hours.

- The call needs the `user` scope. A 404 means the scope is missing. That is a failed read: say "CI minutes not read".
  It is not an empty month.
- Pace: percent of the pool used − percent of the month gone.
- Before a push that starts a hosted run, know the figure. If little is left, name the choice: local checks, a runner of
  your own, one push per batch, or pay.
- Changing a workflow so that it costs less is landwright's.
