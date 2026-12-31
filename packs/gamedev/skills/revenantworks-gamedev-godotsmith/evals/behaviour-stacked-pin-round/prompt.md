---
description: Behaviour - several simulation changes with off switches are built on one branch and renewed once at the end, with the cases where that is wrong (determinism-and-state section 3a, test case G17).
tags: [behaviour, determinism, pins]
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
---
godotsmith: our Godot colony sim has a trajectory-hash test (about 15 pinned values). We are about to build three sim features, A, B and C. Each moves the hashes and each will ship a tests-only `_OFF` switch that turns it off. Today we build one, re-pin everything, review, publish, wait for CI, then start the next. In what order do we build them, and when do we re-pin?
