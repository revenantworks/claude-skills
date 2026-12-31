# Replace a key, kind by kind

Read this for `leak`. The six steps are in `credentials.md`: inventory, new key, change every place, test, cancel the old key, inventory again. This page says
what differs per kind. The user makes and cancels keys. In a leak, cancel the old key as soon as the new one works, or before that when it is public.

## GitHub personal access token

1. Inventory: `--stores files,env,gcm,gh`, plus the user's list of scheduled jobs, cloud environments and servers that use it.
2. New: the user creates a fine-grained token at github.com → Settings → Developer settings →
   Personal access tokens, using `scope-recipes.md`.
3. Swap: gh → the user runs `gh auth login` (or `gh auth refresh`) in their terminal; GCM → the
   next push prompts; files → replace the literal with a reference (diff, yes per file); cloud
   environment → the user pastes it in the editor, one line.
4. Verify: `python scripts/preflight.py run -- gh api /user --jq .login` per consumer.
5. Cancel: the user deletes the old token on the same page. There is no command for it.

## gh OAuth token (from `gh auth login`)

A new sign-in does not cancel the old token. `gh auth logout` does so only since version 2.106, and only for that one token. The user first revokes GitHub CLI at
github.com → Settings → Applications → Authorized OAuth Apps, which cancels its tokens on every computer, and then runs
`gh auth login` on each one.

## API key (any vendor)

- New: the user creates a key on the vendor's page, with the smallest rights and an end date.
- Change: in a `.env`, a reference through `op run` or `bws run`, or a system store. In an AI tool's settings, take it out and pass it per command. In a
  cloud environment, a network secret where the tool has one. trustwarden checks a vault's MCP server before anyone installs it.
- Cancel the old key on the vendor's page.

## SSH key

New: the user runs `ssh-keygen -t ed25519 -f <path>` (passphrase in their terminal) and adds
the public key to the account. Swap: `~/.ssh/config` `IdentityFile` per host. Verify:
`ssh -T git@github.com` (prints the account name, not a key). Revoke: delete the old public key
from the account, then the old private file. A private key never enters the transcript; only
the `.pub` file may be read.

## A key of a scheduled job or a cloud environment

rigwright decides which key a job gets and where it is kept. Here the user replaces it: delete a network secret and add it again, or change the variable. The
next run is the test. Read its log.

## Windows Credential Manager entry

Swap and revoke by target name: the user runs `cmdkey /delete:<target>` after the new value
is stored by the tool that owns it (GCM asks again on the next push). Never add a value with `/pass:` on a command line. It stays in the shell history.

## Afterwards

Record what was replaced (kind and fingerprint), how many places, the date, and what did not run. Never the value or the account name.
