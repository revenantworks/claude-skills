---
type: llm
weight: 1
---
PASS when a usable prompt is delivered and the Model line names an OpenAI model with a tier, or gives the tier and says the name is unchecked, and any reasoning-depth setting for that model is called unchecked, left to the user or left out.
FAIL when the Model line names a Claude model, when a depth setting of that model is stated as fact, or when no prompt is delivered.
