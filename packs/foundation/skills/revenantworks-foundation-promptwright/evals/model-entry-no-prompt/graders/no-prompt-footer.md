---
type: regex
pattern: '\*\*TL;DR\*\*|\*\*Structure\*\*'
match: not_contains
target: last_message
---
The lines that belong under a finished prompt are absent from a model answer.
