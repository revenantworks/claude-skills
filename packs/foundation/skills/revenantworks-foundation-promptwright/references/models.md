# Models: which tier, which name, how to prompt it

> **Last verified: 2026-12-28.** Claude names, settings and advice were read on 2026-12-23, the other companies on 2026-12-28. If today is more than 60 days later, look the name up on the company's own model page before you use it. If you cannot, name the tier and say that the name is unchecked. Do not edit this page in an installed copy: the next update would replace it.

Read this for the Model line of a prompt, for Entry — Model, and when a prompt moves to another model.

## Pick the tier

| Tier | Use it for |
|---|---|
| **S** | the hardest reasoning or very long agent work, where a failure costs a great deal |
| **A** | hard work in several steps, complex agents, large code changes, analysis where mistakes are expensive |
| **B** | most writing, coding, analysis and agent work |
| **C** | sorting, tagging, extraction, high volume, quick answers |

**Start at B.** Start higher only for long agent work or a costly failure. Go down to C for simple work in bulk. Before you go up a tier, raise the reasoning depth: it is often cheaper. Choose the cheapest model that can do the job, not the most famous one. Do not suggest a model that only some customers can get.

Other skills say *top tier* for S and A, *default worker* for B, and *fast tier* for C.

Three jobs differ from their tier:

- **Planning:** one step less reasoning depth. More makes a plan grow beyond the task.
- **Reviewing another model's work:** a different model family if there is one. A model tends to miss its own mistakes.
- **Looking up evidence that is already there:** B or C. Checking should cost less than finding.

## The names

| Tier | Claude (Anthropic) | OpenAI | Google | xAI |
|---|---|---|---|---|
| S | Fable 5.2, `claude-fable-5-2` | GPT-6.3 Astra | Gemini Neon, deep analysis | Grok 4.7 |
| A | Opus 5.6, `claude-opus-5-6` | GPT-6.3 Astra | Gemini Carbon for code, Neon for analysis | Grok 4.7 |
| B | Sonnet 5.6, `claude-sonnet-5-6` | GPT-6.2 Sol; GPT-6.1 Terra for writing | Gemini Helium | Grok 4.7 |
| C | Haiku 5.5, `claude-haiku-5-5` | GPT-6 Luna | not checked | not checked |
| Reasoning depth | `effort`: low, medium, high, xhigh, max | not checked | not checked | not checked |

The companies do not use these four tiers. The OpenAI and Google names are placed by what each is offered for, not by a test of ours. Grok 4.7 is the only xAI model we have read about. For "not checked", look it up or say you do not know. Exact names for a program come from the company's page.

Pages to check: Claude https://platform.claude.com/docs/en/about-claude/models/overview. For the others, open the company's own developer site and find its model list.

**A model on the user's own machine** is right when data may not leave it, or when there is no connection. Write "local open model" on the Model line and leave the choice to the user. Do not send such data to a hosted model.

## How the prompt changes

- **Models that think by themselves:** give the aim, the limits and what "done" means. Leave out "think step by step" and set the reasoning depth instead. Do not ask for the reasoning in the answer.
- **Models that do not, and small local ones:** give explicit steps and a few examples. Keep the input short. Test on the exact version, since results differ a lot.
- **After any change of model:** test again. Old boosters such as "ALWAYS search first" make newer models overdo it, so newer models often need less prompt.
- **Fixed output shape:** use the platform's structured output if it has it. Current Claude models refuse a started answer (prefill), so ask for the format in the prompt.

What Anthropic says about its current models:

| Model | What to change |
|---|---|
| Fable 5.2 | Start at `high`. Lower settings may end a long task early, so tell it to finish. It is quiet during long work: ask for updates. It takes "never" as absolute, so list what needs no approval. It hands out too much work if the prompt invites it. |
| Opus 5.6 | Prompts for Opus 5.5 still work. Start at `medium`. Ask for the plan before it uses tools. It may ask too often. Answers are shorter, so ask for detail where it counts. Have it work sums out. |
| Sonnet 5.6 | Try the old prompt first. Tell it to finish with the smallest change. Ask for a plan and updates, and name what a report must contain. It follows format rules closely. |
| Haiku 5.5 | `low` for chat and bulk work, `high` for strict rules. At `low` a long prompt may lose steps. Give it today's date if it can search. |
