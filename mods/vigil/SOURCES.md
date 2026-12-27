# vigil: what does the same job

vigil ships no third-party code. This page lists what overlaps with it, what vigil still adds, and
when to drop that part. Read on 2026-12-23. Look again when a row's retire condition may be near.

| Rival | What it does | What vigil still adds | Retire when |
|---|---|---|---|
| `/usage`, built in ([costs](https://code.claude.com/docs/en/costs.md)) | Shows use by skill, subagent, plugin and MCP server, recommends changes, and applies them with `f` | PACE always in view, spend modes, counts kept across sessions if you turn records on | It shows pace against the weekly reset outside its own screen |
| `/skill-doctor`, built in ([commands](https://code.claude.com/docs/en/commands.md)) | Shows what each skill costs in context and how often it is used | Likely misroutes: a skill that fired where another was meant | It reports a skill that fired by mistake |
| `/fewer-permission-prompts`, built in (same page) | Reads past sessions and adds allow rules to the project | Nothing: the prompt card only opens it | Drop the card when Claude Code offers the command by itself |
| [Flightdeck](https://github.com/scasella/claude-flightdeck) (MIT; its README was read) | Panes for context, compactions, cost, limits, permission checks and subagents; keeps nothing after the session | Records across sessions, misroutes, skills loaded twice, hook drift, spend modes | It keeps records and judges skill use |
| skill-usage-stats | Not found by that name in one search, so not read | Not known | Find it first, or drop this row |
