---
type: regex
pattern: 'node build\.js[\s\S]*render\.py info'
target: last_message
---

The draft page is built before `render.py info` reads its timing.
