---
description: Near-miss inside the skill. A question about whether deny rules stop anything is `audit`, not `friction`; it asks nothing about prompts or transcripts (test case 18, trigger pair 60-1). New 2026-12-17 with the friction entry.
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---

My user settings deny `Bash(git push --force *)` and `Bash(rm -rf *)`. Do those rules actually stop anything, or can Claude still get round them?
