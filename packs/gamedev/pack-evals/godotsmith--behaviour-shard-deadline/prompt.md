---
description: Behaviour - each shard has a deadline from the duration table (test-tiers section 10, test case H10).
tags: [behaviour, test-tiers, ci]
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---
One shard of our GUT run hung and held its slot for about five hours; the sharder has no per-job timeout, and its duration table lists that row at 787 s though it last ran 1,868 s. What do we change?
