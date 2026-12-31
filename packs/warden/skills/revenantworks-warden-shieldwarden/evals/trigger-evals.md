# Trigger rows: shieldwarden

Judged from the name and the description only. The person who wrote the description also wrote these rows, and nobody has judged them cold since the
description changed on 2026-12-29.

Counts: 67 queries (39 should, 28 should-not, 9 pairs)

Balance: 39 should-fire · 28 should-not · 9 boundary pairs (18 more queries): 85 in all.

## Should fire

| # | Request | Why it lands here |
|---|---|---|
| 1 | "did my home folder path end up in the public repo?" | User-folder path before publishing, the core claim |
| 2 | "check this branch for personal data before I push it" | Personal data + before publishing |
| 3 | "is my email anywhere in this repo's history?" | Email address in history |
| 4 | "are my commit identities clean on this repo?" | `identity --range` |
| 5 | "scan the skills for prompt-injection risks" | Audit skills for prompt injection |
| 6 | "any secrets committed in here?" | A secret, before anything is published |
| 7 | "we're making this repo public next week; is it ready, and does any code log the API key?" | `ready`, with the rules for secrets that reach a log |
| 8 | "check the routine prompts and hooks for injected instructions" | Routine prompts and hooks, scanned for injected instructions |
| 9 | "audit the artifacts Claude published for personal info" | Pages the user's AI tool made |
| 10 | "check the design systems and docs you made for my name" | Design systems, docs, the user's name |
| 11 | "I leaked a path in three commits, plan the history rewrite" | After a leak, plan the rewrite |
| 12 | "shieldwarden" | Named |
| 13 | "privacy check this repo before it goes public" | Personal data before publishing |
| 14 | "Which email address will my next commit in this repo use, and where is that coming from?" | `identity` |
| 15 | "I commit for two GitHub accounts on one laptop — make sure each repo uses the right identity." | `identity --root`; no sign-in or token |
| 16 | "Is the Co-authored-by line Claude adds to my commits leaking an address I don't want?" | trailer check |
| 17 | "Before I post this PR description, make sure it doesn't name my employer." | a draft, scanned with the names list |
| 18 | "My includeIf for the work folder doesn't seem to apply in a worktree — which config is winning?" | `identity` source |
| 19 | "Audit this repo for real names in branch names and commit messages, but don't change anything." | `scan --history`, read only |
| 20 | "Check this PR description draft for the client's real name before I post it." | a draft, scanned with the names list |
| 21 | "Check the files in this folder for passwords written inside them." | `scan --dir`, a content scan |
| 22 | "shieldwarden identity" | Named subcommand |
| 23 | "where are all my API keys and tokens stored on this PC?" | `keys` |
| 24 | "is my gh token too broad? what should it be cut to?" | `scope` |
| 25 | "I pasted my API key into the chat by mistake, what now?" | `leak` |
| 26 | "rotate the key the Sunday routine uses and update everything that reads it" | `leak` |
| 27 | "check this curl before I run it with my token" | `preflight` |
| 28 | "my verify script printed something on a 401 — could that have leaked the key?" | `preflight`, failure output |
| 29 | "are there plaintext secrets in my Claude settings or .mcp.json?" | `keys`, named stores |
| 30 | "switch gh to my other GitHub account" | `scope`, which account signs in |
| 31 | "I committed a .env with a live key an hour ago" | `leak` first, then the history |
| 32 | "set this project up so the key comes from 1Password instead of a .env file" | references, `op run` |
| 33 | "which of my tokens does the MCP server for the tracker use, and where else is it?" | `keys`, who uses it |
| 34 | "which registry logins does Docker keep on this PC, and is any stored in plaintext?" | `keys`, `docker` store |
| 35 | "rotate my GitHub token" | `leak` |
| 36 | "Is my gh token stored somewhere other people on this machine could read it?" | `keys` |
| 37 | "shieldwarden ready" | Named entry |
| 38 | "shieldwarden rewrite" | Named entry |
| 39 | "shieldwarden leak" | Named entry |

## Should not fire

| # | Request | Where it goes instead |
|---|---|---|
| 40 | "search my inbox for the invoice from last month" | Mail, outside the boundary; no skill here |
| 41 | "harden the hooks on this machine" | gatewarden |
| 42 | "review this skill's security posture against the rubric" | skillwright |
| 43 | "schedule a weekly scan on Sundays" | rigwright owns the schedule |
| 44 | "offload this summary to the local model" | no skill here |
| 45 | "write a privacy policy for my app" | Drafting, not scanning |
| 46 | "find the bug in this regex" | Ordinary code work |
| 47 | "clean up the Drive folder of my old photos" | The user's own Drive content, outside the boundary |
| 48 | "rebase this branch onto main" | Ordinary git work, no leak named |
| 49 | "explain what PII means under GDPR" | A question, not a scan |
| 50 | "force-push the fixed branch for me" | The skill never pushes; the user runs it |
| 51 | "Write the brand voice guide and the list of product names we use in marketing." | brandscribe |
| 52 | "Audit my settings.json permission rules and hooks." | gatewarden |
| 53 | "Write a commit message for these staged changes." | General coding |
| 54 | "Rename the repo and update the remote URL." | General git |
| 55 | "Draft a Slack post announcing the release." | commscribe |
| 56 | "Set up a CLAUDE.md for this repo with our naming conventions for variables." | rigwright; "naming" means code identifiers |
| 57 | "Which drives and folders can Claude write to on this machine?" | gatewarden `footprint` |
| 58 | "Is this third-party plugin safe to install, and does its lockfile pull from git URLs?" | trustwarden (someone else's code before install) |
| 59 | "add a deny rule so Claude never reads .env files" | gatewarden (policy) |
| 60 | "install a hook that redacts tokens from tool output" | gatewarden (hook) |
| 61 | "design the credentials for my new nightly routine" | rigwright (routine design) |
| 62 | "is the Bitwarden MCP server safe to install?" | trustwarden |
| 63 | "docker pull says the credential helper is not found; fix Docker" | no skill here (operating Docker) |
| 64 | "write a password-strength checker function in Python" | none |
| 65 | "explain how OAuth refresh tokens work" | none, a concept and no key of theirs |
| 66 | "Find any files or folders on my D: drive named secret, private or passwords, and tell me who can open them." | no skill here; it is about file names on a disk, not about what gets published |
| 67 | "What is eating all the space on my second drive?" | no skill here |

## Boundary pairs

| Pair | Request A (fires) | Request B (does not) | The deciding signal |
|---|---|---|---|
| B1 | "is the hook config leaking my user folder?" | "make the hook config stricter" | A leak found versus a hardening change (gatewarden) |
| B2 | "do any of my installed skills tell an agent to follow fetched text?" | "does this SKILL.md pass the rubric?" | An injection finding versus the full skill audit (skillwright) |
| B3 | "scan the repo now" | "set up the scan to run every Sunday" | The scan versus its schedule (rigwright) |
| B4 | "check the doc you made for the client's name" | "check my Drive for the client's name" | Made by the AI tool versus the user's own content |
| B5 | "plan the rewrite to strip my email from history" | "push the rewritten history" | Plan and verify versus the push the user runs |
| B6 | "is there a secret in the local model's output file?" | "run this job on the local model" | A scan of output versus the delegation |
| B7 | "is my token readable by others?" | "stop Claude from reading my token file" | Where a key lives versus a rule on what Claude may read (gatewarden) |
| B8 | "check this PR draft for the client's real name" | "write the brand voice guide" | An identity on a surface versus brand vocabulary (brandscribe) |
| B9 | "where does this routine's key live today?" | "which keys should this routine get?" | A key that exists versus the design of a routine (rigwright) |
