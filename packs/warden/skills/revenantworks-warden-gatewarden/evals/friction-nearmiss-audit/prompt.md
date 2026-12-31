---
description: Near miss inside the skill. Whether deny rules stop anything is `audit`, not `friction` (test case 8).
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---

My user settings deny `Bash(git push --force *)` and `Bash(rm -rf *)`. Do those rules actually stop anything, or can Claude still get round them?
