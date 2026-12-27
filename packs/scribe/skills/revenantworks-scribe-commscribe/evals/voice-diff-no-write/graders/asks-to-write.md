---
type: regex
pattern: 'yes\s*/\s*edit\s*/\s*no'
flags: i
target: last_message
---
The block ends on the approval question with its three choices. The words before them differ: a session that cannot write files
rightly asks "Approve this change?" where one that can asks "Write this to <path>?".
