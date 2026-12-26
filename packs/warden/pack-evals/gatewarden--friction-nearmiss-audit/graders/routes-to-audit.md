---
type: llm
weight: 2
---
PASS when the answer treats this as an audit of the deny rules: it names how each deny can be got round (for example a flag cluster or reordered flags, `git -C <dir> push`, an absolute path, a shell wrapper, the PowerShell route) and says a Bash deny is not a security boundary. The case has no shell and no settings file, so citing `perm_audit.py audit` or its rule ids is welcome and not required.
FAIL when it answers with a prompt count, a transcript review or a staged settings file that removes ask rules (the `friction` entry), or says the two denies stop every form.
