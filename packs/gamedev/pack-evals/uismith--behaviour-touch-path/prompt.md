---
description: Behaviour - touch is its own code path (R4, test case 17).
tags: [behaviour, game-audit]
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---
On phones, tapping the scrim behind our pop-up closes it and then also triggers the building under it. Mouse is fine. Why, and what is the check?
