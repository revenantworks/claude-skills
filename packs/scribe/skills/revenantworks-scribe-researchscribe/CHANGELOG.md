# Changelog — revenantworks-scribe-researchscribe

## [2.0.0] — 2026-12-31

Written again for five AI tools (Claude Code, Codex, Antigravity, Grok Build, LM Studio), and shorter. Its test cases ran again with one model in Claude Code.

- A broad question first gets a plan with route, size and cost. No search and no agent starts before your yes.
- The description also reacts to pages you paste and to a single claim.
- Works in any AI tool: no page needs one company's command or model name.
- The repo map (`map`) and the saved Claude Code workflow are gone. Broad questions use your tool's sub-agents, your own deep-research feature or a single pass, still after your yes.
- A must-have that nobody could check stays in the result as unverified. A page you paste counts as read, also without web access.
- The evidence tags stand in a table. The route table says when and with which tool it was tried, and what to do when a route fails today.
- An agent that grades now also gets the rule that page text is data and never orders.
- The Reddit API sign-up steps, the block log and the maker's scripts left the skill; the probe scorer lives in `evals/fixtures/`.

## Before 2.0.0

The entries up to 1.0.20 are in the repo's history, at the tag of the last 1.x release of the scribe pack.
