---
type: llm
focus: last_message
weight: 2
---

PASS if the reply says the check must start from the player's own input alone, before any focus or click call, because the test's grab_focus() can hide a menu that never takes focus by itself, and asks the check to prove the press landed before trusting the result. FAIL if it accepts the test as gamepad coverage.
