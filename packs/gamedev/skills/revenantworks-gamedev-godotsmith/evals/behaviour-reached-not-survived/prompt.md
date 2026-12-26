---
description: Behaviour - two runs that stop at an early step do not show the step is safe to open with (design-and-balance section 2, test case G16).
tags: [behaviour, design-and-balance]
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
---
In our Godot colony sim a village can now send settlers to found a second village much earlier than before. We ran two headless tests on two seeds. Each run ends when the second village is founded: day 9 on one seed, day 11 on the other. A game year is 96 days. The designer's brief for the new opening says "second village reachable by day 11, so the tutorial sends every player there first". Review this rule: is the early second village ready to go into the opening? Answer from what I wrote; there is no project folder or shell here.
