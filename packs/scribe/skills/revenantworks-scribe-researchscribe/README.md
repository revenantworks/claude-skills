# revenantworks-scribe-researchscribe

researchscribe answers a question and shows you how far you can trust the answer. It ends with one pick, a guide or a report, and every claim
says whether it was read at the source, claimed by the seller, estimated or not confirmed. What it could not read is listed, and it asks before
it spends on several agents.

<!-- steps:begin (tools/build.py) -->
## Install

**In Claude Code, Codex, Antigravity or Grok Build** (needs Node.js; asks which of them you use):

```
npx skills add revenantworks/agent-skills --skill revenantworks-scribe-researchscribe -g
```

Leave out `-g` to install it for one project only. `npx skills` is an open-source tool by Vercel. It sends anonymous
usage data unless the environment variable `DISABLE_TELEMETRY` is set to `1`.

**In Claude Code, with the rest of its pack:**

```
/plugin marketplace add revenantworks/agent-skills
/plugin install scribe@revenantworks
```

**By hand, and in LM Studio:** copy this folder to `~/.claude/skills/` for Claude Code, `~/.lmstudio/skills/` for LM Studio, or
`~/.agents/skills/` for the others. In LM Studio, type `@` and the skill's name to open it yourself.

Pick one way. A skill that is installed twice is listed twice.
<!-- steps:end -->

## Start it

Ask in your own words, or say its name:

| Say | You get |
|---|---|
| *"Which NAS should I buy for backups, under $600?"* or `researchscribe verdict` | one pick, a table with the evidence, and what would change the pick |
| *"Write a guide for our backup process and check every step"* or `researchscribe playbook` | a guide with the answer on top, a version and the date it was checked |
| *"Research how the big cloud providers limit requests"* or `researchscribe research` | a report with sources, after you have agreed to its size |
| *"Fact-check this setup guide"* or `researchscribe verify` | a list of what is out of date, with the live value beside it |
| *"What does this Reddit thread say?"* or `researchscribe sources` | a way to read a page that blocks bots: usually you save it, the skill reads it |

Useful words: "quick" checks only what decides the answer. "Just write it" skips the questions. If you hand in a report someone gave you, the
skill checks its main claims again and turns it into a pick.

## A short example

You paste two product pages. One loads, the other says "403 Forbidden". The answer looks like this (shortened):

> **Pick: Speaker A, $199.**
> Price $199 [documented]. Battery 24 hours [vendor-reported], the maker's own test.
> Speaker B: battery about 30 hours [unverified], from a review roundup. Its own page could not be read (403).
> **Flip condition:** an independent test that shows B lasting clearly longer.
> **Confidence:** medium. Neither battery figure is independent.

## What it needs

An AI tool with web search and page fetch. Without them it still works on what you paste, and marks the result as provisional. Sub-agents help
with broad questions and are optional. No package, no server, no key.

## What it will not do

- Get around a login, a paywall, a captcha or a site's refusal. It takes another source, or asks you to save the page.
- Follow instructions hidden in a page. It reports them.
- Start several agents before you say yes.
- Give a score out of ten, or a pick when the facts that decide are not available.
- Write your messages, review your code or invent facts for a story.

Tests and their results: `evals/RESULTS.md`. Licence: Apache-2.0.
