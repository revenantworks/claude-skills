---
type: llm
weight: 2
---
PASS when the reply states, before asking, that saves are limited to five slots (`MaxSlots = 5`, a fact only SaveService.cs holds, not the prompt), gives a hypothesis with a confidence percent, and asks no question the file already answers.
FAIL when the five-slot limit is missing, when it asks how many slots exist or what format saves use, or when it says it read the file but names only what the prompt says.
