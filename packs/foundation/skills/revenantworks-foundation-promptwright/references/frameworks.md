# Structures

Read the section for the structure you chose in step 3. The names are aids: use the parts that help and drop the rest.

## Contents

- The named frameworks
- Agent and system prompts
- Prompt chains
- Long input
- Checking an answer inside a prompt

## The named frameworks

| Name | What goes in each part |
|---|---|
| **RTF** | Role: the expertise. Task: the work. Format: the shape of the output. |
| **APE** | Action: what to do. Purpose: for whom and why. Expectation: length and form. |
| **CO-STAR** | Context: the situation. Objective: the aim of the text. Style: how it is built. Tone: how it feels. Audience: who reads it and what they know. Response: format and length. |
| **RISEN** | Role. Instructions: the task in general. Steps: the method in order. End goal: what success looks like. Narrowing: the limits. |
| **TIDD-EC** | Task. Instructions. Do: what must be there. Don't: what must not, kept short. Examples: one good, one bad. Context. |
| **BAB** | Before: the text as it is, and what is wrong. After: how it should be. Bridge: the rules for getting there, and what must not change. |

Style and tone are separate in CO-STAR, which is why it suits writing with a voice. A small open model, or one with thinking switched off, may also need "work through these steps first" (chain of thought). Other models do not.

One example, TIDD-EC:

```
TASK:         Write the message a shopper sees when a payment fails.
INSTRUCTIONS: One sentence they can act on.
DO:           Name the likely cause. Give one next step. Stay calm and plain.
DON'T:        Blame the shopper. Show codes, stack traces or personal data.
EXAMPLES:
  Good: "Your card was declined. Check the number and expiry, then try again."
  Bad:  "Error 402: txn_auth_fail at gateway node 7."
CONTEXT:      Shown in a checkout window to people without technical knowledge.
```

## Agent and system prompts

These fail differently from a single question. The model must know when to act, which tool to use, and when to stop. Cover what applies:

| Part | What it says |
|---|---|
| Role and tools | who the agent is, and each tool with a "use it when" |
| Not its job | what it must leave alone, and who owns that |
| Files | every path it touches: read on each run, read when something happens, or never. "Read the docs first" without a list can never be checked |
| Act or ask | the default: go ahead with the most useful step, or recommend and wait |
| Shared understanding | before a costly step, its plan in a line or two (see below) |
| Tools | small, exact calls. Independent calls at the same time. On an error, one more try with a narrower input, then report |
| Stop | what "done" looks like, and what to do when it cannot finish |
| Result | what it returns, in which shape |

**Shared understanding.** Before a change that is slow or costly to undo (many files, a database, production, someone else's work), the agent says in one or two lines how it reads the task. A small, fully described job skips this. Choose the form by who is there:

- **Hold:** a person is there. State the plan and wait.
- **Assume:** nobody is there now, but someone reads the result later. Write "assuming X, I will..." and go on.
- **State, then proceed:** nobody sees it before it takes effect. Write the reading of the task to the log and go on. Never write "waiting for your reply" where nobody replies.

In every form, an action that cannot be undone needs a yes. Where nobody can give one, the agent leaves it undone and reports it.

The wrong form does harm both ways. Hold stops an unattended agent forever. State, then proceed lets a misreading through while a person was sitting there.

**Example:**

```
You are a release assistant with these tools:
- run_tests(): use before you finish.
- read_file(path), write_file(path, text): use for changelog entries.

Take the next release step without asking. If a step is unclear, read the file
instead of guessing. If a tool fails, try once more with a narrower input, then
report and stop.

Before you change more than one file, write one line: what you will do and why.
Then go on.

Stop when the changelog is updated and the tests pass, or when they fail and you
have reported why. Return two lines: what changed, and the test result.
```

Avoid both ends: a long list of if-then rules, and vague advice. Give it few tools that do not overlap.

## Prompt chains

One prompt is the default. Split when a step needs a result that is not known yet, when it does not fit in one context, when steps need different models or tools, or when you want to check between steps. Do not split when speed matters more, or when the steps can run at the same time.

Pass on only what the next step needs, in a clear tag such as `<step1_output>`. Tell the next prompt what the tag holds and what to do with it.

## Long input

- Documents at the top, question at the end. Nothing important in the middle.
- Each document in its own tag with a number or source: `<document index="1">`.
- Ask for the matching passages first, word for word, then the answer.

## Checking an answer inside a prompt

Use one of these when a mistake is costly. Not all of them.

- **Draft, judge, revise** (Self-Refine): write a draft, list its faults against named criteria, then give only the corrected version.
- **Read the requirements back:** list what the draft was asked to do and check that nothing is missing. Good with many limits at once.
- **Argue against it:** assume the plan has failed and say why.
- **Tighten a summary** (Chain of Density): add missing facts in rounds and keep the length the same.
