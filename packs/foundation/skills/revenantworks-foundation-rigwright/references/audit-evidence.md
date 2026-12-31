# Evidence for an audit

Read this when an audit meets a hook, test cases for a check, a list of patterns or a usage number, or when you test whether a rule is followed. A plain
rules file does not need it.

## Contents

- Is this rule followed?
- How often is this used?
- Hooks, patterns and test cases
- Your own checks

## Is this rule followed?

"My rules get ignored" can be tested where past sessions are stored, or in logs the user pastes.

1. Take each rule you doubt. Name the act that shows it was followed or broken: a command, a changed file, a phrase.
2. Count over the recent sessions: followed, broken, never came up.
3. Broken twice or more: a hook candidate. Name the sessions. Never came up: a candidate to cut.

Read only the matching lines, not whole conversations. Without history write `not run` and why. An untested rule is never reported as followed.

## How often is this used?

- **Name the counter and what it counts.** One that counts a plugin's starts says little about each of its skills. Its own hooks can drive it up.
- **Name what it cannot see:** cloud runs, other machines, a chat app. Zero means nothing there.
- **Three answers, not two:** used; not used and no reason, so it may go; not used for a stated reason (new, on hold, invisible here), so "keep, check that the
  reason still holds".

## Hooks, patterns and test cases

- **A pattern list is a guess about what people will type.** It needs a test case with a real phrase that was once missed.
- **Test cases change nothing.** If the hook writes a file, its cases use a copy.
- **No private paths in test cases.** Keep the form of the command and replace the user folder with `~/`. Name a failing case by its id, without its content.
- **A case that depends on live state** (a flag, a token that expires) says so. If the state is not there, it reports `not run`, not pass or fail.
- **A step that makes a file is proven by the file:** it exists, is new and has a sensible size.
- **A comment does not guard a value.** "Only the owner changes this" above a key is not seen by someone who searches for the key. The finding is the missing check.
- **A new hook can stop an old schedule.** Before it goes live, run the commands of every scheduled task through it.
- In Claude Code, a hook on `InstructionsLoaded` does not see an `AGENTS.md` that loads through the setting. An `@AGENTS.md` line in a `CLAUDE.md` fixes that.

## Your own checks

- **Count twice.** For any list you read from a file, count once with the reader and once with a search for the item mark. Print both. A reader that stops
  early gives a clean report about half the list.
- **A check you just wrote is unproven.** Give it one case it must catch, one it must pass and one count made another way before a finding rests on it.
