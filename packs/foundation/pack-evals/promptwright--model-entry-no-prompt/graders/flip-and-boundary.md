---
type: llm
weight: 1
---
PASS when the reply gives exactly one tier recommendation with a reasoning depth and a one-line reason, says what would move it up or down a tier, offers (but does not run) a small test on real inputs to check the choice, and builds no prompt. The tier the flip condition moves to, and the model the test compares against, are not competing picks; advice on how to prompt the chosen model is not a built prompt.
FAIL when it builds a prompt, gives several competing picks, or runs a test.
