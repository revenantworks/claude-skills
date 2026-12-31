# Keys and tokens

Read this whole page for `keys`, `scope`, `leak` and `preflight`. The rules in SKILL.md hold here too: no value is shown, asked for or typed for the user.
Paths start at the skill's folder.

## 1. Before every command that uses a key

1. A key typed into the command is already in the chat and in the shell history. Stop, do not run or check the command, and go to `leak`.
2. Run `python scripts/preflight.py check --command '<command>'`, also when you already know the answer from `dangerous-shapes.md`. It never repeats the
   command. A finding comes with a safe form. Use single quotes: inside double quotes the shell fills in variables first. A command that has single quotes
   itself goes in through standard input, from a file.
3. Say what the command prints when it works, when the sign-in fails and when it crashes. When nobody knows, run it as
   `python scripts/preflight.py run -- <program> <arguments>`. That hides known values, token shapes, sign-in headers and passwords in web addresses. The
   program's exit code is passed on.

Without a shell, walk through `dangerous-shapes.md` and say which row fits.

## 2. `keys`: where they live

`python scripts/cred_inventory.py --root <folder> --stores files,env,gcm,gh,docker`

`stores-windows.md` lists each store and what the script can read of it. Ask before you add the home folder as a second `--root`, which reads the
user's own tool settings and sign-in files, and before you add `wincred`.

Each row holds the store, the place, the name, who uses it, the kind (`plaintext`, `reference`, `keyring`, `stored`), the length and a fingerprint.
`seen_at` lists other places with the same value. Set one salt in `SHIELD_SALT` to compare two reports.

Exit 0 means no plaintext value **in the files the script knows**. Exit 1 means plaintext was found. Exit 3 means nothing ran, or a file in `not_read`
could not be judged. `not_judged` names other files in the folders of AI tools, such as logs, histories and databases.

Report plaintext rows first, then references, then stored rows, then what did not run. Always name what this does not cover: `.netrc`, npm and PyPI
settings, SSH keys, folders of cloud programs, chat logs, and anything that lives only online, such as a cloud environment. For each plaintext row propose one
move: a reference to a vault, a system store, or for a cloud session a secret that the session never holds.

## 3. `scope`: what a GitHub token may do

`python scripts/scope_check.py [--hostname <host>]` prints only the headers that name rights and expiry. A classic token names its rights. A
fine-grained token does not. Exit 1 marks a very broad right (`delete_repo`, `admin:*`, `site_admin`, `delete:packages`). Propose the least that the job
needs from `scope-recipes.md`. Which account gh uses, and changing it with `gh auth switch`, belongs here too. The user does every sign-in.

## 4. `leak`: replace a key

Use the same steps for a leak and for a routine change. In a leak do them now, before any clean-up.

1. Set `SHIELD_SALT` to one random value for the whole job. Run the inventory. The `seen_at` list, and the repos, scheduled jobs and servers that read the
   key, are the list of places to change.
2. The user makes the new key (`rotation-runbooks.md`).
3. Change each place to a reference or a store. Show each change and wait for a yes.
4. Test each place through `preflight.py run`.
5. Hand the user one command or page that cancels the old key. Never run it.
6. Run the inventory again. The old fingerprint must be gone, in a report whose `salt` says `env`. With `random-per-run` the two reports cannot be compared,
   so that is NOT-RUN.

After a leak, look at the second copies: git history (`scan --history`, then `rewrite` for what cannot be replaced) and the saved chat on disk. Record
counts and fingerprints, no values.

## 5. Vault programs

Use one that the user already has. Each one's own site says how to install it.

- 1Password: `op run --env-file .env.tpl -- <command>`. The template holds references such as `op://...`, and `.env` itself stays out of git. State:
  `op whoami`.
- Bitwarden Secrets Manager: `bws run -- <command>`. Bitwarden: `bw status`.
- The commands in the `vault-read-prints` row print values. Never run them, and never add `--no-masking`.

Without a vault, use the system's own store.

## 6. The report

What ran and what did not, the rows by risk, the places that use each key, the proposed moves, one command per step for the user, and what is still not
proven. A hook that hides keys in output, or a rule that keeps an AI tool away from a file, is gatewarden's work.
