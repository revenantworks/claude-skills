# Install the hooks (Claude Code, the user runs each step)

Read this when the user wants a hook installed or removed. gatewarden installs nothing. Give the steps one at
a time, each with its check. `<skill>` is this skill's folder. Python 3 must be on PATH. The commands are for
PowerShell; on macOS and Linux use `cp` for `Copy-Item`, and forward slashes everywhere.

Pick the hooks first (`hooks.md`, "Summary"): `push_gate`, `call_cap`, `outbound_text_guard`, `work_guard`.
Each works alone. Install only the ones the user names.

## 1. Copy the files

```powershell
python "<skill>/scripts/install_hooks.py"
```

It copies the hook files to `~/.claude/hooks/gatewarden/`, saves each file it replaces under `.backup/`, and
checks the result. It never writes a settings file. It needs a clean git checkout on `main`
(`--allow-branch` otherwise). With no git checkout, copy the folder by hand:

```powershell
New-Item -ItemType Directory -Force "$HOME/.claude/hooks/gatewarden" | Out-Null; Copy-Item "<skill>/scripts/hooks/*.py" "$HOME/.claude/hooks/gatewarden/"
```

**Check:** `python "<skill>/scripts/install_hooks.py" --check` reads `same` for each of the seven files:
`call_cap.py`, `ci_stamp.py`, `hooklib.py`, `outbound_text_guard.py`, `push_gate.py`, `warden_review.py`,
`work_guard.py`. Two answers need care:

- **`rig newer`**: the installed file holds an edit that is in no version of the source. The install stops.
  Move the edit into the source, or pass `--force-older` to save it and overwrite it.
- **`extra`**: a file this version does not ship, such as a hook of an older version. It stays, and it still
  runs while your settings name it. Remove its settings entry first, then the file.

## 2. Try each hook with one line

Nothing is wired yet. Each line feeds one made-up event to a hook; the comment is the exit code to expect.

```powershell
$h = "$HOME/.claude/hooks/gatewarden"
'{"tool_name":"Bash","tool_input":{"command":"git status"},"cwd":"."}' | python "$h/push_gate.py"; $LASTEXITCODE             # 0
'{"tool_name":"Bash","tool_input":{"command":"git push --mirror origin"},"cwd":"."}' | python "$h/push_gate.py"; $LASTEXITCODE  # 2
'{"tool_name":"Read","tool_input":{},"agent_id":"t1","agent_type":"none"}' | python "$h/call_cap.py"; $LASTEXITCODE         # 0
'{"tool_name":"Bash","tool_input":{"command":"git reset --hard"},"cwd":"."}' | python "$h/work_guard.py"; $LASTEXITCODE      # 2
'{"tool_name":"Bash","tool_input":{"command":"git commit -m \"no reset --hard\""},"cwd":"."}' | python "$h/work_guard.py"; $LASTEXITCODE  # 0
```

Another code means stop here. Nothing is changed yet.

## 3. Build the settings file

```powershell
Copy-Item "$HOME/.claude/settings.json" "$HOME/.claude/settings.json.bak-gatewarden"
python "<skill>/scripts/perm_audit.py" harden --settings "$HOME/.claude/settings.json" --add-hooks "$HOME/.claude/hooks/gatewarden" --hooks push_gate,work_guard
```

`--hooks` takes the names the user picked. It writes `settings.hardened.json` beside the live file, keeps
every entry you have, and adds the deny `Edit(~/.claude/hooks/**)`. On Windows it also adds the PowerShell
twin of each Bash deny. An older entry of the same hook that runs on fewer tools is widened, and the output
gives its old matcher in case you kept it narrow on purpose.

**Check:** the output lists each change, `JSON parse: ok` and one copy line.

## 4. Put it in place

Run the one copy line that step 3 printed.

**Check:** start a new session and run `/hooks`; the entries show, with the tools they run on. For `work_guard`,
ask the AI tool to run `git stash` in a test repository with two worktrees: it must be refused. Never try
`push_gate` with a real push: a hook that is wired wrong lets it through. Step 2 shows that it refuses.

## 5. Turn it up

- **push_gate only logs at first**, apart from its hard rules. When the log looks right:
  `python "$HOME/.claude/hooks/gatewarden/warden_review.py" set push_gate guard`
- **call_cap** needs caps, and `set call_cap guard` (`hooks.md`, "call_cap").
- **outbound_text_guard** is off until `~/.warden/wordlist.txt` holds your names, one per line.

## 6. Take it all back

```powershell
Copy-Item "$HOME/.claude/settings.json.bak-gatewarden" "$HOME/.claude/settings.json"
Remove-Item -Recurse "$HOME/.claude/hooks/gatewarden", "$HOME/.claude/gatewarden" -Confirm
```

The backup undoes every settings change made since step 3, not only the hooks. Files under a repository's
`.git/gatewarden/` do nothing without the hook.
