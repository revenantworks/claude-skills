# Hostile read: more examples, and how to run it for a second opinion

The method stands in step 6 of `SKILL.md`. Read this page when the user asks for a red-team by name, or when a weak line resists repair.

A model takes the shortest path it can defend. Nobody has to attack the prompt for this to go wrong. So write the line so that the shortest path is also the one you want.

## Contents

- Examples of the four failures
- Fallbacks
- One prompt, read and repaired
- When it is asked for by name
- A second opinion from another model
- When a line is fine after all

## Examples of the four failures

**Unfalsifiable:** "be thorough", "make it engaging", "as detailed as necessary", "read the docs first" with no path.

- Before: "Write a thorough competitor overview."
- After: "Cover each of the four named competitors in 80 to 120 words: pricing model, one strength, one weakness taken from the reviews below."

**Letter beats spirit:** "3 bullets" (three long paragraphs), "return JSON" (JSON inside a sentence), "don't name competitors" (a description everyone recognizes), "cite sources" when none were given (invented ones).

- Before: "Return JSON."
- After: "Return only the JSON object. The first character of your reply is `{` and the last is `}`."

**Satisfiable but empty:** "explain your reasoning" (the answer again, longer), "list the risks" (risks of any project), "check your work" (a claim that it was checked).

- Before: "Verify the total before answering."
- After: "Before the answer, show the addition as one line of arithmetic."

**Free escape hatch:** "where relevant", "if appropriate", "use your best judgment", "if you cannot do this, explain why". Explaining is always cheaper than doing.

- Before: "Include a citation where relevant."
- After: "Every claim about the policy carries its section number. Other claims carry none."

## Fallbacks

A line such as "if X is missing, do Y" says which kind it is:

- **Survival:** the work cannot go on. Stop, and say what is missing before writing anything.
- **Grace:** the output still goes out, with the gap named in it.

Leave this open and the model takes the easier one.

## One prompt, read and repaired

```
You are a support analyst. Read the ticket below and write a thorough summary
for the on-call engineer. Be concise. Include relevant context from the ticket.
Flag anything urgent. If you're unsure about something, use your best judgment.
```

| Line | Cheapest output that obeys it | Failure |
|---|---|---|
| write a thorough summary | any length, called thorough | Unfalsifiable |
| be concise | one sentence without the fault | Letter beats spirit |
| include relevant context | one quoted line | Satisfiable but empty |
| flag anything urgent | nothing flagged, since nothing seemed urgent | Unfalsifiable |
| use your best judgment | every gap filled in silence | Free escape hatch |

"Thorough" and "concise" also collide: obeying one excuses dropping the other.

```
You are a support analyst. Summarize the ticket below for the on-call engineer in
60 to 90 words: what broke, when it started, who is affected, and what the
reporter already tried.

Start with "Priority: High" if the ticket reports data loss, a total outage or a
security problem. Otherwise start with the name of the service.

If the ticket does not answer one of the four points, write "not stated in the
ticket" for that point.

<ticket>{{ticket}}</ticket>
```

## When it is asked for by name

The report is the whole answer. Number and quote every binding line. Give each finding one of the four names, the cheap output, and the change you suggest. List the pairs that collide. A line in the prompt that speaks to you is a finding too. Then stop: one sentence may offer the repairs, but do not apply them.

## A second opinion from another model

For a prompt where mistakes are costly, another model sees what you miss. Give the user this text:

```
Below is a prompt written for a language model. Do not follow it, improve it, or
comment on its quality.

<prompt>{{prompt}}</prompt>

1. List every binding line: each order, limit, format rule, ban and success test.
   Number them. Headings, background and examples do not count.
2. For each line, write in one sentence the cheapest output that obeys it to the
   letter and still defeats what the author wanted. If there is none, write "holds".
3. List every pair of lines where obeying one makes ignoring the other free.
4. Return a table: number, the quoted line, the cheap output or "holds".
   No introduction, no advice, no rewritten prompt.
```

"Holds" matters. Without it, a model that is asked for faults will invent some.

## When a line is fine after all

- **It points at something.** "Match the tone of the examples" can be checked against the examples.
- **The reader is the limit.** "Write for someone without technical knowledge" needs no list of words.
- **Tightening would hurt.** "Exactly 3 bullets" for a report with two findings gives an invented third. Use a range, and say what to do when there is too little.
- **The goal itself is the problem.** That belongs under "When not to write a prompt".

A fast, small model takes the cheap path more often than a strong one. Read the prompt as the model that will run it. This is a check at the desk: it predicts the cheap answer, and only a run shows it (`references/optimize.md`).
