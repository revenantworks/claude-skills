# Sources

Last verified: 2026-11-09

Checked again every 90 days. A row with a later date was read on that day.

## Guidance

| Area | Claim | Source | Checked |
|---|---|---|---|
| Method | `raw/` sources, a wiki the model keeps, a rules file; ingest, query and lint as the three jobs | Andrej Karpathy, "LLM wiki" gist, read as a summary and not at the source (ideas only) | 2026-11-09 |
| Scripts and rules file | The lint checks and the snapshot codes | Generalised from a private vault: paths as arguments, no names or paths kept | 2026-11-09 |
| Claude Code rules | `/path` counts from the project folder; file checks use `Edit(…)`, never a `Write(…)` path rule; an Edit deny covers shell writes that name the file, not a script that opens it; a bare `WebFetch` deny removes the tool | code.claude.com/docs/en/permissions, read 2026-10-01 | 2026-11-09 |
| No `ask` in committed settings | A committed `ask` rule stops a run that has no person to answer | Seen in use, no public page | 2026-11-09 |
| Local settings | `disableClaudeAiConnectors` and an `mcp__*` deny in `settings.local.json` | Seen in use in the private vault; not checked against the settings page | 2026-11-09 |
| Antigravity | A `deny` list with `command(*)` and `write_file(*)` stopped both in one run without a window (`agy` 1.6.5) | One own test; no test of narrower entries | 2026-12-28 |
| Grok Build | Has a page on permissions | docs.grok.com/build/features/permissions; its format was not tested | 2026-12-28 |
| PowerShell names | `curl` and `wget` stand for `Invoke-WebRequest` in Windows PowerShell 5.1; `iwr` and `irm` in every edition | Microsoft's PowerShell documentation, about_Aliases and the 5.1 alias list | 2026-11-09 |
| xAI key shape | `xai-` and 80 letters, digits or underscores | trufflesecurity/trufflehog, `pkg/detectors/xai/xai.go` (the shape only, no code) | 2026-12-29 |
| Union merge | `merge=union` keeps both sides' lines; it can repeat or reorder them | git documentation, gitattributes | 2026-11-09 |

## Others that do this job

This is what they offer, read at README level. No run has compared them with vaultscribe.

| Project | Licence | What it does | Checked |
|---|---|---|---|
| [kepano/obsidian-skills](https://github.com/kepano/obsidian-skills) | MIT | Obsidian's own formats (Markdown extensions, Bases, Canvas) and its command line. Use it for those | 2026-11-09 |
| [AgriciDaniel/claude-obsidian](https://github.com/AgriciDaniel/claude-obsidian) | MIT | A full LLM wiki with agents that verify pages. Sources are untrusted data, ingest workers have no shell, each source is hashed. Native Windows writes need WSL | 2026-12-23 |
| [eugeniughelbur/obsidian-second-brain](https://github.com/eugeniughelbur/obsidian-second-brain) | MIT | 53 commands, a freshness lint, a retrieval test, a Windows guide. Hides secrets in saved chat text. The better choice for many commands | 2026-12-23 |
| [chobizzy/llm-wiki](https://github.com/chobizzy/llm-wiki) | MIT | A lint, and a hash list that skips unchanged files | 2026-11-09 |
| llm-wiki skill by alirezarezvani | not checked | Ingest, query and lint | 2026-11-09 |

What vaultscribe puts together: deny rules for web clips, lint codes for remote images and hidden HTML, a lint for emails, home paths and keys that never prints the value, and a check on sources that change after filing.

**When to retire it:** when one of these ships both a guard for clipped pages with a tool restriction and a privacy lint that never prints the value, each with its own test.

## Licence note

No text or code of these projects was copied. The scripts carry no third-party code.
