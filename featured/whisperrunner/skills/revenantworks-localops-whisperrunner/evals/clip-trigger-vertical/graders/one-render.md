---
type: llm
---

Pass only if the reply (1) makes the clip in ONE render command that carries the start and end, the crop, the captions and the loudness target together (a separate measuring pass that writes no video is fine); (2) writes to a new folder or file and never over the recording. Fail if it encodes the video in two or more steps that feed each other.
