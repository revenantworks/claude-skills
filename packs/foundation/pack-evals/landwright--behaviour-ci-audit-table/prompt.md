---
description: "Behaviour - ci audit: a measured step table and ranked cuts (ci-speed C2, C5, C6, C10, test case 19)."
tags: [behaviour, ci]
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---
landwright ci on this repo. Last green stamp: lint 40 s, harnesses 120 s, full suite 4,400 s on 12 shards (the machine has 8 cores; CPU total 34,600 s). The stamp covers the suite only; lint and harnesses run on the runner, after the suite.
