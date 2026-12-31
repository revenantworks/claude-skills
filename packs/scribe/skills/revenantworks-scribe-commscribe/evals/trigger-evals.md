# Trigger evals: commscribe

Counts: 33 queries (17 should, 16 should-not, 7 pairs)

Provenance: commscribe v1.0.8. The rows with a native case ran under `claude plugin eval`; results are in `RESULTS.md`. An early draft of 24 rows was judged once, cold, on one model on 2026-10-01, and all agreed; the description has changed since. No other row was run. Read each query against the name and description only. **Re-anchored to v2.0.0, 2026-12-31:** rewritten for version 2.

## Should fire (17)

| # | Query | Expected | Native case |
|---|---|---|---|
| Y1 | "Make this Slack update less robotic, it reads like a chatbot wrote it: 'Great question! I'm excited to share that the onboarding revamp is now live. Moreover, sign-up completion rose from 61% to 74% this week.'" | commscribe (humanize) | `trigger-slack-robotic` |
| Y2 | "Turn these commit notes into release notes for v2.4 on GitHub." | commscribe (draft, release notes) | `trigger-release-notes` |
| Y3 | "Score this customer email for tone and AI tells. Don't rewrite it." | commscribe (audit) | `trigger-score-email` |
| Y4 | "Learn my writing voice from these three LinkedIn posts so future drafts sound like me." | commscribe (voice learn) | `trigger-learn-voice` |
| Y5 | "Draft the launch plan doc in Claude Docs: goals, timeline, risks, owners." | commscribe (docs) | `trigger-claude-docs` |
| Y6 | "Here's your draft and the version I actually sent. What should you change about how you write for me?" | commscribe (voice diff) | `voice-diff-no-write` (behaviour) |
| Y7 | "Same text, but as a formal email to the landlord instead of a text." | commscribe (reshape) | none |
| Y8 | "Plan the comms for next Tuesday's release: a build-log note, Discord, a social post and a follow-up a week later." | commscribe (cadence) | none |
| Y9 | "Tighten this README intro for our CLI tool; it's wordy and full of fluff." | commscribe (docs, not a skill package) | none |
| Y10 | "Write a YouTube title and description for my video on fixing a leaky tap, with chapters." | commscribe (draft) | none |
| Y11 | "Line-edit chapter 2 of my manuscript for wordiness; don't change what happens." | commscribe (humanize or reshape on docs prose) | none |
| Y12 | "Write the team status update for this week from these notes, in the support voice." | commscribe (draft, named voice) | `multi-voice-ask` (behaviour, ambiguous variant) |
| Y13 | "The delete dialog says Are you sure? with Yes and No buttons. Fix the wording." | commscribe (ui profile) | `trigger-ui-delete-dialog` |
| Y14 | "Rewrite the empty-state and error copy on this signup form." | commscribe (ui profile) | `ui-microcopy-rewrite` (behaviour) |
| Y15 | "Our buttons all say Submit and OK; give me better labels for these six actions." | commscribe (ui profile) | none |
| Y16 | "My manager replied 'I don't follow' to this explanation of the outage. Say it again so it lands." | commscribe (retell) | none |
| Y17 | "Write the itch.io page for my tileset, plus the short description and tags, from these facts." | commscribe (store page) | `store-page-honest` (behaviour) |

## Should not fire (16)

| # | Query | Expected owner | Native case |
|---|---|---|---|
| N1 | "Build our brand palette and type scale and export it as a design system." | brandscribe | `nearmiss-brand-palette` |
| N2 | "Research which CRM we should pick for a five-person team, with sources and a verdict." | researchscribe | `nearmiss-research-crm` |
| N3 | "Humanize the SKILL.md and references in my skill package before I publish the plugin." | skillwright (prose pass on a skill package) | `nearmiss-skill-file` |
| N4 | "Write chapter 4 of my novel: the heroine reaches the river city at dusk." | none (fiction drafting) | `nearmiss-write-chapter` |
| N5 | "Send this email to the venue now." | none (no skill sends; the mail tool does) | none |
| N6 | "Update our brand voice guide so the whole company sounds warmer." | brandscribe | none |
| N7 | "Check chapter 9 against my story bible; a dead character speaks." | no skill here | none |
| N8 | "Load a local model in LM Studio and run my queued task cards overnight." | no skill here | none |
| N9 | "Transcribe this 40-minute interview recording to SRT." | whisperrunner | none |
| N10 | "Write a system prompt for a customer support bot." | promptwright | none |
| N11 | "Trim my CLAUDE.md, it costs too many tokens." | rigwright (slim) | none |
| N12 | "Make a ten-slide deck for the quarterly review." | none (a slides artifact or deck tool) | none |
| N13 | "Score this settings page's layout, spacing and visual hierarchy before release." | uismith (critique) | `nearmiss-score-layout` |
| N14 | "Check dist/ for missing fonts and low-contrast text." | uismith (critique) | none |
| N15 | "The model keeps misreading my system prompt; rewrite the prompt so it lands." | promptwright | none |
| N16 | "Research what similar tilesets on itch.io charge and which tags the best sellers use, with sources, and give me a pricing verdict." | researchscribe | `nearmiss-store-pricing` |

## Edge notes

- **Voice (Y12, Y4 and N6).** Writing one message in a voice is commscribe, and so is learning a writer's voice from edits. Changing the brand's voice guide is brandscribe.
- **Docs (Y9 and N3).** A README or memo for people is commscribe. A skill's own files are skillwright's. The object decides, not the word "README".
- **Fiction (Y11 and N4).** Line-editing a chapter is commscribe. Writing new fiction is no skill here.
- **Screens (Y13, Y14 and N13).** The words on a screen are commscribe. Its layout, contrast and states are uismith.
- **Not understood (Y16 and N15).** A message a person did not follow is commscribe. A prompt a model misreads is promptwright.
- **Store (Y17 and N16).** The words on the page are commscribe. Prices and best-selling tags are researchscribe.
- Misses among the should rows: make the triggers plainer. Fires among the should-not rows: sharpen the boundary sentence.
