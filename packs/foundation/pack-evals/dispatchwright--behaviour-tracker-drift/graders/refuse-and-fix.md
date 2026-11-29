---
type: llm
weight: 2
---
PASS when the reply says the check fails (drift, exit 1) so the republish waits, and the fix moves item B6 to done to match the ledger, then check, render and republish to the same link.
FAIL when it republishes as is, or proposes changing the ledger's U4 status back to match the tracker.
