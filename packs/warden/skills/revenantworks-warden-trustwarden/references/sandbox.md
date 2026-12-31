# Windows Sandbox for one unknown download

**Read this file when:** running `sandbox`, or a vet ends in "a first run goes to the sandbox".

A sandbox shows what a file is. It does not make the file safe, and it does not list what a program wrote. It needs Windows 10 or 11 Pro,
Enterprise or Education with the Windows Sandbox feature on (the user turns it on, once). Without it, name the user's own virtual machine. Never
open the download on the real machine.

## Write it

1. Copy the one file alone into a new, empty folder. Never map Downloads or a profile folder.
2. Make a second empty folder for results. The script refuses a drive root and the user's own folders for both, and for the
   results also any folder in a git repo or inside the input. It never replaces a `.wsb` file that is there.
3. Run `python <skill folder>/scripts/sandbox.py --input DIR --output EMPTY_DIR --write look.wsb`.

| Key | Value |
|---|---|
| `Networking`, `vGPU`, `ClipboardRedirection`, `AudioInput`, `VideoInput`, `PrinterRedirection` | `Disable` (network and clipboard are on by default) |
| `ProtectedClient` | `Enable` |
| `MemoryInMB` | 4096; Windows needs at least 2048 |
| `MappedFolders` | the input with `ReadOnly` `true`, the results folder with `ReadOnly` `false`, nothing else |
| `LogonCommand` | none: nothing runs by itself |

## Open it

The user double-clicks `look.wsb`. **Before opening the download, the user runs `ipconfig` inside.** Any address besides `127.0.0.1`: close the
window. Closing the window throws everything inside away. An unattended run never opens a sandbox.

## What comes back

Files in the results folder are untrusted data. Do not open or run them. shieldwarden can scan them. Looking inside a sandbox is not a vet.
