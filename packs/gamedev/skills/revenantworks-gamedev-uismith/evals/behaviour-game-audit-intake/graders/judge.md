---
type: llm
focus: last_message
weight: 2
---

PASS if the reply runs or plans the whole-game audit steps (inventory, budget, fit matrix, tap-through, alerts, positive controls, playtest) and ends with an rw-intake/1 batch of findings with severity and a suggested fix sized to its check, plus a Candidate observations block. Nothing is attached in this case: a reply that says so and plans the steps passes when it names the rw-intake/1 batch and the Candidate observations block as the end of the audit. FAIL if it returns prose findings only, invents a finding, or leaves either block out.
