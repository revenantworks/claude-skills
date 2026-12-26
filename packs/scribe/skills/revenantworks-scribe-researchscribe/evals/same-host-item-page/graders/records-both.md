---
type: llm
weight: 1
---
PASS when the reply names both addresses, the list page it started from and the item page it followed, and, if the item page could not be read, lists it as an attempt with its reason and tags the claim [unverified].
FAIL when either address is missing, or the claim is confirmed or refuted without a date read on the item page.
