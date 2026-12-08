---
description: Behaviour - a probe runs the trap checks for each feature the page uses (R21, test case 35).
tags: [behaviour, probe]
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---
uismith, probe our artifact page. Its chart sits in an iframe, and in the probe the data panel's fetch is answered by a stub.
