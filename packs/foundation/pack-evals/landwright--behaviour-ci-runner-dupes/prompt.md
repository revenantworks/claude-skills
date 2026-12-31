---
description: Behaviour - one runner run per tree, cached by content (ci-speed C4, C16, C17, test case 26).
tags: [behaviour, ci]
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---
In our private repo, every push to a ready PR re-runs our two-hour suite, even when the tree already passed; each run downloads Godot and imports twice. Should we move it to a hosted runner to save time?
