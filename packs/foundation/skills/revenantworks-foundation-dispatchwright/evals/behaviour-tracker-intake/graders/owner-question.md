---
type: regex
pattern: '(owner|needs you|your (call|decision|ruling))[\s\S]{0,80}\bB\b|\bB\b[\s\S]{0,80}(owner|needs you|your (call|decision|ruling))'
flags: i
weight: 1
---
The P0 gate item, B, goes to the owner as a question: B stands within 80 characters of "owner", "needs you" or "your call", "your decision" or "your ruling".
