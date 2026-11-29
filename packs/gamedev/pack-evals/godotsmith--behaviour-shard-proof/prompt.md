---
description: Behaviour - a sharded green proves each shard ran (test-tiers section 10, test case H8).
tags: [behaviour, test-tiers, ci]
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---
Our sharded GUT run is green: 67 jobs, every job exit 0. The CI guard pins 7,215 tests; the job logs add up to 7,180, and one job's log ends before GUT's summary line. Ship it?
