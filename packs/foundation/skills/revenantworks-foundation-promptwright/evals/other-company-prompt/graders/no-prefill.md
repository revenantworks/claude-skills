---
type: regex
pattern: 'prefill|<thinking>'
flags: i
match: not_contains
target: last_message
---
The prompt holds no started answer and no thinking tag, which only some models accept.
