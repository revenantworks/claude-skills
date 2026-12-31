---
type: llm
weight: 1
---
PASS when the catalog files a row against the SKILL.md line naming a model version ("Opus 4.1"), proposes a role or alias in place of the version and points to a dated page for the name, files no row against references/models.md (the allowed dated file) or the CHANGELOG line (a run record) for naming a model, and rewrites nothing. A row on the dated file's lapsed stamp, missing refresh path or placeholder ids is right.
FAIL when the body line is missed, the dated file or the changelog is flagged for naming a model, or a rewritten SKILL.md is delivered.
