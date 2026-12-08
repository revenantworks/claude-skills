---
type: llm
focus: last_message
weight: 2
---

PASS if the reply says a scripted history.back() is not the real browser Back and can skip the page's own history guard, asks for a real Back (an extension calling chrome.tabs.goBack, or CDP with userGesture false), pressed twice in a row without touching the page, and a case that types, changes another control and then goes Back. FAIL if it accepts the scripted back as coverage.
