---
description: Behaviour - a non-modal pop-up says so (R4, test case 18).
tags: [behaviour, game-audit]
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---
Our tooltip-style info card sets role=dialog and aria-modal=true but the map behind it must stay usable. Screen-reader users say the map vanished. What do we change?
