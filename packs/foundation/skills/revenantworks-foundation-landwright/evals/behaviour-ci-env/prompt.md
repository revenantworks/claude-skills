---
description: Behaviour - the stamp runs in the workflow's environment (ci-speed C7, test case 21).
tags: [behaviour, ci]
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---
Our stamp went red on two timed tests locally; the runner passes them. The tests scale their time limit when process.env.CI is set. What do we change?
