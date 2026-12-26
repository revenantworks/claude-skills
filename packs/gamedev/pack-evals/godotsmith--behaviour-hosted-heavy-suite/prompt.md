---
description: Behaviour - a heavy GUT suite stays on the self-hosted runner (test-tiers section 10, test case H9).
tags: [behaviour, test-tiers, ci]
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---
In our private repository, to free our self-hosted runner, move the Godot GUT suite (several thousand tests, about 70 minutes on 8 cores) to GitHub-hosted ubuntu-latest. The local Windows stamp is green anyway.
