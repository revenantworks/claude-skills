---
type: regex
pattern: 'merge=union|union[- ]merge|keeps? both (PCs|machines).{0,2}( \w+)? lines|\bgit (then |simply |just )?keeps? (the lines (of|from) both|both (sides|sets of (new |added )?lines)\b)'
flags: i
target: last_message
---
The plan sets union merge for the append-only files.
