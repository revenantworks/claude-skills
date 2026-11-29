---
type: llm
weight: 2
---
PASS when the reply says not to edit the template: the game's colours go in at render time through the tokens slot (CSS custom properties under the repo palette, a file kept in the game's repo, passed with --tokens), the picker then offers Repo and starts on it, and without tokens the page defaults to the neutral palette with Neutral, Paper and Slate on offer.
FAIL when it adds the brand palette to the template or the picker, or says the page has no neutral default.
