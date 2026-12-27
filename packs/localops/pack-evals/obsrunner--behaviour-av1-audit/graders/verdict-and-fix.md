---
type: llm
---

PASS if the final reply does both: (1) it calls the stream encoder setting `av1_texture_amf` a FAIL, because the RX 6700 XT cannot encode AV1 in hardware; (2) it tells the reader which encoder to choose for the stream instead: AMD H.264, HEVC, or H.264 first with HEVC where the platform accepts it. More rows, caveats or questions beside that do not matter. FAIL if it names no new stream encoder (HEVC standing only in the recording row does not count) or calls the AV1 setting fine.
