---
description: Behaviour - Back is tested with the real browser Back (R19, test case 33).
tags: [behaviour, probe]
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---
Our single-page settings screen warns before leaving with unsaved changes. Our Playwright test calls history.back() and the warning shows. Is Back covered?
