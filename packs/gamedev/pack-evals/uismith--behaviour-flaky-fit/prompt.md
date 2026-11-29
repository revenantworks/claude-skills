---
description: Behaviour - a flaky layout read is a finding (R13, test case 26).
tags: [behaviour, game-audit]
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---
Our fit check fails about one run in five on the same commit, then passes on rerun. We just rerun it. Fine?
