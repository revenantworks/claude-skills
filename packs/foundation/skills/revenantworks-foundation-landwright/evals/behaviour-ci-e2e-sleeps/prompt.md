---
description: Behaviour - a slow e2e runs in parallel and waits on conditions (ci-speed C14, C15, test case 27).
tags: [behaviour, ci]
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---
Our browser e2e suite is 56 % of the stamp: one browser, six combos in series, a fixed 150 ms sleep after each press. Cut it.
