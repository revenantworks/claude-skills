#!/usr/bin/env python3
"""hyperv_lock.py: PreToolUse hook (matcher Bash|PowerShell|Write|Edit|MultiEdit|NotebookEdit)
that blocks Hyper-V restore and remove commands Claude runs itself, outside the one
hypervrunner script allowed to run each.

Five classes, case-insensitive, anywhere in a command (a compound line, `python -c`,
`powershell -Command`) and in a script file Claude writes or edits:
  restore      Restore-VMSnapshot / Restore-VMCheckpoint
  remove       Remove-VM, Remove-VMSnapshot / Remove-VMCheckpoint, Remove-VHD
  disk-delete  deleting a .vhd, .vhdx, .avhd or .avhdx file (Remove-Item, rm, del, erase,
               os.remove, unlink, rmtree)
  wmi          Msvm_VirtualSystemSnapshotService, ApplySnapshot, DestroySnapshot, DestroySystem
  disk-write   overwriting, emptying or moving a disk file named in the verb's own arguments
               (Set-Content, Add-Content, Out-File, Clear-Content, a `>` redirect, truncate, Move-Item,
               mv, Rename-Item; shutil.move, os.replace in code), and a wildcard extension such as
               `*.vh*` given to a delete verb or piped into one (V-K8w2 B7). Deleting a whole folder
               that holds disks stays a stated limit.

Allowed (owner decision 2026-10-02):
  - hypervrunner's `scripts/teardown.py` is the only caller of remove and disk-delete
    (controlled soft delete: two locks, plan sha256, quarantine, purge). Claude may run
    its plan, execute, list, purge --due, purge-command and protect (it may also hold disk-write
    text: it quarantines disks); `purge --entry` is
    the owner's command and is blocked here. Only teardown.py may hold remove or
    disk-delete text; no hypervrunner file may hold the wmi class.
  - `scripts/cleanroom.py` runs the one restore (its own GUID-checked test VM);
    `scripts/vmctl.py` prints the restore as an owner command. Only these two may hold
    restore text.
  - A call of those scripts passes when its arguments carry no restore, remove or wmi
    text (a disk path in an argument is fine).
  - Read-only searches (grep, rg, findstr, Select-String, git grep) that only name a cmdlet,
    and everything else, including Checkpoint-VM and Get-VMSnapshot.
  - Writing gatewarden's hook-test batteries, any `test_hooks*.py` directly in gatewarden's
    `scripts/` folder (hooklib.hook_test_file, observation 0375): their fixtures are data. Running
    one as a script is still checked like any other code file.

Pinned scripts (owner brief HV2): a Python call of teardown.py, cleanroom.py or vmctl.py
inside a hypervrunner scripts folder runs only when the file at that path matches the sha256
the owner pinned. Pins live beside this hook in `hyperv_lock.pins.json`
(`GATEWARDEN_HYPERV_PINS` moves it); the owner writes them with
`python hyperv_lock.py --pin <hypervrunner>/scripts` and re-pins after each hypervrunner
update. No pin file, an unreadable script or a changed script blocks the call. Claude may
not run `--pin` or write the pin file. A `cd` / `Set-Location` earlier on the same line
moves the folder a relative script path is read from.

Fail mode: closed for anything that names a blocked class or a pinned script; open
otherwise. Limits, stated plainly: this binds the commands Claude runs, not the owner's;
admin rights and Hyper-V Administrators membership let the owner run any of these in their
own terminal. The pin covers Python calls of the three scripts. The hooks folder and the pin file
are protected by the deny `Edit(~/.claude/hooks/**)` that `perm_audit.py harden --add-hooks` writes
(owner HV2), not by this hook. Every command is unwrapped first (hooklib.expand: splices, string
concatenation, shell wrappers, -EncodedCommand, script files and piped scripts); a name built from
variables at run time passes unless the line names a VM, disk, snapshot or checkpoint beside a
remove or restore verb.

Fewer false refusals (observations 0789 and 0824, 2026-12-14):
  - Every refusal names its rule (`rule hyperv_lock.<name>`) and one form that passes.
  - Nesting past hooklib.MAX_DEPTH is judged on its words: a deep line, and every script it reaches
    by name, that names no VM, disk, snapshot, checkpoint, Hyper-V cmdlet or Msvm_ class passes;
    one that names any of them, or reaches a script the lock cannot read, is refused (rule depth).
  - Exact writes: printf, echo, cat, head, tail, a line-address sed and a one-file copy are worked
    out and their text checked as the script (unit GOLIVEHOOK). A sed with a regular expression
    that reads one file under the work tree (git root, else the folder) is run with `sed --sandbox`
    to get the text it writes, so the script it builds is judged on its content; a sed that cannot
    run sandboxed (no GNU sed, an `e`, `w` or `r` command) stays an unread script and is refused.
  - Still refused unread, whatever the words: a script over 8 MB, one the hook cannot open, and a
    script decoded, downloaded or printed by another program on the same line (K7-4-03, K8w2).
"""
from __future__ import annotations

import datetime
import fnmatch
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hooklib as hl  # noqa: E402

RESTORE = re.compile(r"(?i)(?<![\w-])(?:hyper-v\\)?restore-vm(?:snapshot|checkpoint)")
REMOVE = re.compile(r"(?i)(?<![\w-])(?:hyper-v\\)?(?:remove-vm(?:snapshot|checkpoint)|remove-vm(?![\w-])"
                    r"|remove-vhd(?![\w-]))")
WMI = re.compile(r"(?i)msvm_virtualsystemsnapshotservice|\bapplysnapshot\b|\bdestroysnapshot\b|\bdestroysystem\b")
EXT = r"\.a?vhdx?\b"
DISK = re.compile(r"(?i)" + EXT)
# V-K8w2 B7: verbs that overwrite, empty or move a disk file named after them, a `>` redirect into one,
# code that moves or rewrites one, and a wildcard extension that can match one.
WRITE_PROGS = {"set-content", "sc", "add-content", "ac", "out-file", "clear-content", "clc", "clear-item", "cli",
               "move-item", "mi", "mv", "move", "rename-item", "rni", "ren", "truncate"}
VALUE_ARGS = {"-value", "-inputobject", "-encoding", "-filter", "-include", "-exclude"}
PIPE_TARGETS = {"remove-item", "ri", "rm", "del", "erase", "unlink", "shred", "clear-content", "clc", "clear-item",
                "cli", "move-item", "mi", "mv", "move", "rename-item", "rni", "ren", "truncate"}
PIPE_RUNNERS = {"xargs", "foreach-object", "%", "foreach", "parallel"}
REDIR_DISK = re.compile(r"(?i)(?<![<>&\d-])\d*>>?\|?\s*['\"]?[^\s;|&<>()'\"]*" + EXT)
WRITE_CODE = re.compile(r"(?i)shutil\.move|os\.rename|os\.replace|\.truncate\(|\[io\.file\]::(?:move|writeall\w*"
                        r"|create|replace)")
GLOB_EXT = re.compile(r"\.([A-Za-z*?\[\]]{1,8})(?![\w*?\[\]])")
DISK_EXTS = ("vhd", "vhdx", "avhd", "avhdx")


def disk_glob(text: str) -> bool:
    """A wildcard extension that can match a disk file (`*.vh*`, `*.vh*x`, `*.?vhd`)."""
    for m in GLOB_EXT.finditer(text):
        pat = m.group(1).lower()
        if re.search(r"[*?\[]", pat) and ("v" in pat or "hd" in pat) and \
                any(fnmatch.fnmatchcase(e, pat) for e in DISK_EXTS):
            return True
    return False


def disk_named(text: str) -> bool:
    return bool(DISK.search(text)) or disk_glob(text)


def disk_write(seg: str) -> bool:
    """True when the segment overwrites, empties or moves a disk file (V-K8w2 B7). The file must sit in the
    verb's own arguments: `Get-VHD x | Out-File report.txt` writes the report, not the disk."""
    if REDIR_DISK.search(seg):
        return True
    toks = hl.tokens(seg)
    for k, t in enumerate(toks):
        if hl.prog(t) not in WRITE_PROGS:
            continue
        skip = False
        for a in toks[k + 1:]:
            if skip:
                skip = False
            elif a.lower() in VALUE_ARGS:
                skip = True
            elif disk_named(hl.unquote(a)):
                return True
    return False


def pipe_reason(segs: list[str]) -> bool:
    """A pipeline that lists disk files and feeds them to a delete, move or clear verb (V-K8w2 B7):
    `Get-ChildItem *.vh*x | Remove-Item`, `ls *.<disk> | xargs rm`. Searches neither list nor feed."""
    named = False
    for seg in segs:
        if SEARCH.search(seg):
            continue
        progs = [hl.prog(t) for t in hl.tokens(seg)]
        if named and progs and (progs[0] in PIPE_TARGETS or progs[0] in PIPE_RUNNERS and
                                (DELETE.search(seg) or any(p in PIPE_TARGETS for p in progs[1:]))):
            return True
        named = named or disk_named(seg)
    return False
DELETE = re.compile(r"(?i)(?<![\w-])(?:remove-item|ri|rm|rmdir|rd|del|erase|unlink|shred)(?![\w-])"
                    r"|os\.remove|os\.unlink|shutil\.rmtree|\.unlink\(|\[io\.file\]::delete")
SEARCH = re.compile(r"(?i)^\s*(?:grep|egrep|rg|findstr|select-string|sls|git\s+grep|git\s+log)\b")
HV_SCRIPT = re.compile(r"(?i)revenantworks-localops-hypervrunner[\\/]+scripts[\\/]+(teardown|cleanroom|vmctl)\.py$")
# What each hypervrunner script may hold (write check) and run (command check).
MAY_HOLD = {"teardown": {"remove", "disk-delete", "disk-write"}, "cleanroom": {"restore"}, "vmctl": {"restore"}}
MAY_CALL = {"teardown", "cleanroom"}
CALL = re.compile(r"""(?ix)^\s*(?:&\s*)?(?:"[^"]*[\\/])?(?:[^\s"]*[\\/])?
    (?:python(?:3(?:\.\d+)?)?w?|py)(?:\.exe)?"?\s+(?:-\S+\s+)*
    (?:"(?P<q>[^"]+)"|'(?P<s>[^']+)'|(?P<b>\S+))(?P<rest>.*)$""")
OWNER_PURGE = re.compile(r"(?i)teardown\.py\b.*?(?<![\w-])purge(?![\w-])")
DUE = re.compile(r"(?i)(?<![\w-])--due(?![\w-])")
ENTRY = re.compile(r"(?i)(?<![\w-])--entry(?![\w-])")
DOC_EXT = re.compile(r"(?i)\.(md|markdown)$")
HINT_VERB = re.compile(r"(?i)\b(?:remove|restore|destroy|apply|delete|del|erase|unlink|rm)")
# Permission review 2026-12-17 (H1, 103 refusals) narrowed `snapshot` and `checkpoint` to a word edge; the
# final review (F1, fix round YA) proved a left edge cannot tell a file name from a VM verb: `-restoresnapshot`,
# `vmrun deletesnapshot`, `DestroySnapshotTree`, `websnapshots` and `hv\Snapshots` (its backslash spliced out)
# all join on the left. So any left join counts again, as before H1. Only a lower-case English ending glued on
# the right keeps the word out (`checkpointing`, `snapshotting`, `autocheckpointer`): it names no VM action.
SNAP_WORD = r"(?:snapshot|checkpoint)(?-i:(?!(?:t?ing|ers?)(?![A-Za-z])))"
HINT_NOUN = re.compile(r"(?i)(?:vm\b|vhd|" + SNAP_WORD + ")")
PINNED = ("teardown", "cleanroom", "vmctl")
PIN_FILE = "hyperv_lock.pins.json"
PIN_NAME = re.compile(r"(?i)hyperv_lock\.pins\b")
PIN_CMD = re.compile(r"(?i)hyperv_lock\.py\b.*?(?<![\w-])--pin(?![\w-])")
CD = re.compile(r"""(?i)^\s*(?:cd|chdir|pushd|set-location|sl)\s+(?:-path\s+)?(?:"([^"]+)"|'([^']+)'|(\S+))\s*$""")
SCRIPT_EXT = re.compile(r"(?i)\.(ps1|psm1|psd1|bat|cmd|py|sh|vbs|js)$")

# Observation 0789 (2026-12-14): every refusal names the rule that matched (`rule hyperv_lock.<name>`) and
# one form that passes, so a unit that hit it on a script with nothing to do with Hyper-V knows what to change.
OWNER_FIX = "Hand the owner the teardown or owner-command line."
WRITE_FIRST = "Write the script with the Write tool first, then run the file in its own call."
CMD_BODY = ("Removing a VM goes through hypervrunner's teardown.py (plan, sha256, the owner's OK); a restore is "
            "the owner's (vmctl.py owner-command --op restore). What passes: Get-VM, Get-VMSnapshot, Checkpoint-VM, "
            "a search that only names a cmdlet, and teardown.py plan, list or purge --due.")
REASON = f"hyperv lock: Hyper-V restore and remove commands are not Claude's to run. {CMD_BODY} {OWNER_FIX}"
PIN_OWNER_REASON = ("hyperv lock: the script pins are the owner's (rule hyperv_lock.pins). Writing or changing "
                    "hyperv_lock.pins.json, or running `hyperv_lock.py --pin`, is an owner step. What passes: "
                    "reading the pin file. Hand the owner the command from gatewarden's install walkthrough.")
PURGE_REASON = ("hyperv lock: `teardown.py purge --entry` is the owner's command (rule hyperv_lock.purge). "
                "What passes: `teardown.py purge --due` (the owner's purge_after_days). Print the owner's line "
                "with `teardown.py purge-command --entry <GUID>` and hand it over.")


def class_reason(found: set[str], read: str, extra: str = "") -> str:
    """A refusal for a Hyper-V command the lock read: what it read and which rule (observation 0789)."""
    return (f"hyperv lock: `{hl.clip(read, 60)}` matches rule hyperv_lock.{'+'.join(sorted(found))}{extra}; "
            f"Hyper-V restore and remove commands are not Claude's to run. {CMD_BODY} {OWNER_FIX}")


def unread_reason(why: str, cmd: str, rule: str = "unread") -> str:
    """A refusal for text the lock could not read (observation 0789): what, the rule, what passes."""
    fix = WRITE_FIRST
    if why.startswith("a script over"):
        fix = "Split the script into files under 8 MB, then run them."
    elif why.startswith("a script the hook cannot open"):
        fix = "Close what holds the file open, then run it again."
    named = vm_word(cmd)
    line = (f" The line names `{named}`." if named else
            " Nothing on the line was matched as a Hyper-V command, but the lock cannot rule one out.")
    return (f"hyperv lock: {why} (rule hyperv_lock.{rule}): the lock cannot read it, so it cannot check that "
            f"no Hyper-V remove or restore runs.{line} What passes: a script file on disk the lock can read, run "
            f"by name. {fix}")


def pins_path() -> str:
    return os.environ.get("GATEWARDEN_HYPERV_PINS") or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), PIN_FILE)


def sha256_of(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_pins() -> dict | None:
    try:
        with open(pins_path(), encoding="utf-8") as f:
            files = json.load(f).get("files")
        return files if isinstance(files, dict) else None
    except Exception:
        return None


def resolve(path: str, cwd: str) -> str:
    path = os.path.expanduser(path.strip())
    m = re.match(r"^/([a-zA-Z])(/.*)?$", path)
    if os.name == "nt" and m:  # Git Bash style: a one-letter root folder becomes that drive
        path = m.group(1).upper() + ":" + (m.group(2) or "/")
    return os.path.normpath(os.path.join(cwd or os.getcwd(), path))


def pin_reason(target: str, cwd: str) -> str | None:
    """None when `target` is not a pinned hypervrunner script or matches its pin."""
    full = resolve(target, cwd)
    script = own_script(target) or own_script(full.replace("\\", "/"))
    if script not in PINNED:
        return None
    name = script + ".py"
    fix = ("What passes: the pinned script at the path the owner pinned. Hand the owner the pin command: "
           "python <hooks dir>/hyperv_lock.py --pin <hypervrunner>/scripts")
    pins = load_pins()
    if not pins or not pins.get(name):
        return f"hyperv lock: hypervrunner's {name} is not pinned (rule hyperv_lock.pin), so Claude may not run it. {fix}"
    try:
        found = sha256_of(full)
    except OSError:
        return f"hyperv lock: cannot read {name} at that path to check its pin (rule hyperv_lock.pin). {fix}"
    if found != str(pins[name]).lower():
        return (f"hyperv lock: {name} at that path does not match its pinned sha256 (pinned "
                f"{str(pins[name])[:12]}, found {found[:12]}; rule hyperv_lock.pin). Only the pinned hypervrunner "
                f"script may run; if the owner updated hypervrunner, the owner re-pins. {fix}")
    return None


def pin(scripts_dir: str) -> int:
    """Owner step: write one sha256 per pinned script into the pin file."""
    files = {}
    for s in PINNED:
        p = os.path.join(scripts_dir, s + ".py")
        if not os.path.isfile(p):
            sys.stderr.write(f"hyperv_lock --pin: {p} not found; nothing written\n")
            return 1
        files[s + ".py"] = sha256_of(p)
    data = {"pinned": datetime.date.today().isoformat(), "source": os.path.abspath(scripts_dir),
            "files": files}
    with open(pins_path(), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    for k, v in files.items():
        print(f"{k}  {v}")
    print(f"wrote {pins_path()}")
    return 0


def classes(text: str) -> set[str]:
    found = set()
    if RESTORE.search(text):
        found.add("restore")
    if REMOVE.search(text):
        found.add("remove")
    if WMI.search(text):
        found.add("wmi")
    if disk_named(text) and DELETE.search(text):
        found.add("disk-delete")
    if DISK.search(text) and WRITE_CODE.search(text):
        found.add("disk-write")
    return found


def dangerous(text: str) -> bool:
    return bool(classes(text))


def own_script(path: str) -> str | None:
    m = HV_SCRIPT.search(path.strip())
    return m.group(1).lower() if m else None


# A file of several lines that lists disks on one line and deletes a named text file on another (observations
# 0392, 0884) is no disk delete. That is decided only when every delete in the text is a whole line that names
# its files out: no variable, glob, folder, list or pipe, no line continuation, nothing left open above it, and
# no rename or link anywhere that could give a disk one of those names. Anything else keeps the refusal.
MOVES = re.compile(r"(?i)(?<![\w-])(?:mv|mi|move|ren|rni|ln|cpi|cp|copy)(?![\w-])|rename|\b(?:move|copy)-item|os\.replace"
                   r"|shutil\.|\.replace\(|link(?!\()|junction|(?<![\w-])subst(?![\w-])")
LIT_PATH = r"""(?:'[^'"$`%*?\[\]{}()~,;|&<>\n]+\.\w+'|"[^'"$`%*?\[\]{}()~,;|&<>\n]+\.\w+"|[^\s'"$`%*?\[\]{}()~,;|&<>=-][^\s'"$`%*?\[\]{}()~,;|&<>=]*\.\w+)"""
SHELL_DELETE = re.compile(r"(?i)^\s*(?:remove-item|ri|rm|del|erase|unlink)(?=\s)(?:\s+(?:-f|-force|/f|/q|-path|-literalpath"
                          r"|-erroraction\s+(?:silentlycontinue|stop|ignore)|" + LIT_PATH + r"))*\s+" + LIT_PATH +
                          r"(?:\s+(?:-force|-erroraction\s+(?:silentlycontinue|stop|ignore)))*\s*;?\s*$")
CODE_NAME = r"""(?:r?'[^'"\\{}\n]+\.\w+'|r?"[^'"\\{}\n]+\.\w+"|r'[^'"{}\n]+\.\w+'|r"[^'"{}\n]+\.\w+")"""
CODE_DELETE = re.compile(r"^\s*(?:os\.(?:remove|unlink)\(\s*" + CODE_NAME + r"\s*\)|(?:pathlib\.)?Path\(\s*" + CODE_NAME +
                         r"\s*\)\.unlink\((?:missing_ok=True)?\))\s*;?\s*$")


def named_deletes_only(text: str) -> bool:
    """True when every delete in a text of several lines is a line of its own that names files, none a disk."""
    lines = text.replace("\r", "").split("\n")
    if len(lines) < 2 or MOVES.search(text) or any(ln.rstrip().endswith(("\\", "`", "^")) for ln in lines):
        return False
    whole, seen = len(DELETE.findall(hl.despliced(text))), 0
    above, last = dict.fromkeys("()[]'\"", 0), ""  # of the lines above: the marks counted, the last one with text
    for ln in lines:
        hits = max(len(DELETE.findall(ln)), len(DELETE.findall(hl.despliced(ln))))
        if hits:
            if not (SHELL_DELETE.match(ln) or CODE_DELETE.match(ln)) or disk_named(ln) or disk_named(hl.despliced(ln)):
                return False
            if above["("] != above[")"] or above["["] != above["]"] or above["'"] % 2 or above['"'] % 2 \
                    or last.endswith(("|", ",", "=")):
                return False
            seen += hits
        for mark in above:
            above[mark] += ln.count(mark)
        last = ln.rstrip() or last
    return whole <= seen


def all_classes(text: str) -> set[str]:
    """Classes in the text as written and with quote, escape and concat splices removed."""
    found = classes(text) | classes(hl.despliced(text))
    if "disk-delete" in found and named_deletes_only(text):
        found.discard("disk-delete")
    return found


def segment_reason(seg: str, cwd: str = "") -> str | None:
    flat = hl.despliced(seg)
    if OWNER_PURGE.search(flat) and (ENTRY.search(flat) or not DUE.search(flat)):
        return PURGE_REASON
    if (PIN_CMD.search(flat) or PIN_NAME.search(flat)) and not SEARCH.search(seg):
        return PIN_OWNER_REASON
    m = CALL.match(seg)
    target = (m.group("q") or m.group("s") or m.group("b") or "") if m else ""
    if m:
        r = pin_reason(target, cwd)
        if r:
            return r
    found = all_classes(seg)
    if disk_write(seg) or disk_write(hl.despliced(seg)):
        found.add("disk-write")
    if not found or SEARCH.search(seg):
        return None
    if m:
        script = own_script(target)
        if script in MAY_CALL and not (all_classes(m.group("rest")) - {"disk-delete", "disk-write"}):
            return None
    return class_reason(found, seg)


def view_reason(cmd: str, cwd: str = "") -> str | None:
    pipe: list[str] = []
    for seg, sep in hl.split_ops(cmd):
        c = CD.match(seg)
        if c:
            cwd = resolve(c.group(1) or c.group(2) or c.group(3), cwd)
            pipe = []
            continue
        r = segment_reason(seg, cwd)
        if r:
            return r
        pipe.append(seg)
        if sep != "|":
            if len(pipe) > 1 and pipe_reason(pipe):
                return class_reason({"disk-pipeline"}, " | ".join(pipe),
                                    " (a pipeline feeds disk files to a delete, move or clear verb)")
            pipe = []
    return None


def hint_view(cmd: str) -> str:
    """The line with stored and printed text blanked (observation 0392): a commit message, a printed or
    searched quoted word, a returned string or a literal array element (hooklib.prose_view). The lock's
    class checks still read the full text."""
    ps = hl.is_powershell()
    return "\n".join(hl.prose_view(hl.data_view(t, ps, ("message",)), ps) for t in dict.fromkeys([cmd, *hl.readings(cmd)]))


def hinted(cmd: str) -> bool:
    """A verb and a noun anywhere, or a dangerous form. The noun is read in the despliced text and in the
    line as written (YA2, verifier ZA L002, L003): splicing drops a backslash between letters, so the
    folder `hv\\<checkpoint>\\ing` read as the English word `<checkpoint>ing` and slipped past SNAP_WORD."""
    flat = hl.despliced(cmd)
    return bool(HINT_VERB.search(flat) and (HINT_NOUN.search(flat) or HINT_NOUN.search(cmd))) \
        or dangerous(flat)


# A Hyper-V word: the module, a *-VM* cmdlet, the services and WMI classes, the hypervisor boot switch, a
# disk file, a VM, snapshot or checkpoint (observation 0384); the last two anywhere but before a lower-case
# English ending (SNAP_WORD).
HV_WORD = re.compile(r"(?i)hyper-?v|(?<![\w-])\w+-vm\w*|\bvmms\b|vmcompute|vmwp|msvm_|hypervisor|bcdedit|"
                     + EXT + r"|\bvms?\b|" + SNAP_WORD)


def hyperv_words(text: str) -> bool:
    flat = hl.despliced(text)
    return bool(all_classes(text) or hinted(text) or HV_WORD.search(text) or HV_WORD.search(flat))


# Observation 0789 (2026-12-14): the words that make a line the lock could not read fully a Hyper-V risk. A VM,
# disk, snapshot or checkpoint noun, a Hyper-V cmdlet (`*-VM*`, `*-VHD*`), the module, its services and WMI
# classes, or a blocked class itself. The loose verb-and-noun hint (`hinted`) is not used here: "rm" in
# "format" and "vm" in "llvm" refused a release rehearsal and a long build script.
VM_WORD = re.compile(HV_WORD.pattern + r"|(?<![\w-])\w+-vhd\w*|\bvhdx?\b", re.I)
# A script file a text names: read when the text sits past the nesting limit (observation 0789).
SCRIPT_NAME = re.compile(r"""[^\s'"`;|&<>(){}=,]+\.(?:ps1|psm1|psd1|sh|bash|zsh|bat|cmd|py|pyw|js|mjs|cjs|ts|pl|rb|php)\b""",
                         re.I)
DEEP_FILES = 64  # files followed past the nesting limit before the lock stops and refuses


def vm_word(text: str) -> str:
    """The first Hyper-V word in the text, as written or despliced, or "" (observation 0789)."""
    found = all_classes(text)
    if found:
        return first_hit(text) or sorted(found)[0]
    for t in (text, hl.despliced(text)):
        m = VM_WORD.search(t)
        if m:
            return m.group(0)
    return ""


def deep_word(cmd: str, ex: "hl.Expanded", cwd: str) -> str:
    """For a line nested past MAX_DEPTH (observation 0789): the Hyper-V word in anything the line shows or
    the lock read, the unparsed deep text, and the script files that text names (followed, up to DEEP_FILES).
    Returns the word, a why-not-read reason prefixed with "unread:", or "" when none of it names Hyper-V."""
    texts = [cmd, *(t for t, _ in ex.shells), *(b for b, _ in ex.code), *ex.big, *hl.FILES_READ,
             *(t for t, _ in ex.deep)]
    queue = list(ex.deep)
    seen: set[str] = set()
    while queue:
        text, where = queue.pop()
        for m in SCRIPT_NAME.finditer(text):
            name = re.sub(r"^(?:\$\{?\w+\}?|%\w+%)[\\/]", "", hl.unquote(m.group(0)))
            for base in dict.fromkeys(b for b in (where, cwd) if b):
                path = hl.resolve(name, base)
                key = os.path.normcase(os.path.abspath(path))
                if key in seen:
                    continue
                seen.add(key)
                if len(seen) > DEEP_FILES:
                    return "unread:more script files past the nesting limit than the lock follows"
                body, why = hl.read_script(path)
                if why:
                    return "unread:" + why
                if body is not None:
                    texts.append(body)
                    queue.append((body, os.path.dirname(path)))
    for t in texts:
        w = vm_word(t)
        if w:
            return w
    return ""


SED_WORD = re.compile(r"(?<![\w./-])sed(?:\.exe)?(?![\w-])")


def work_tree(cwd: str) -> str:
    """The git work tree the event runs in, else its folder: where a sed source may sit (observation 0824)."""
    base = cwd or os.getcwd()
    try:
        return hl.run_git(base, "rev-parse", "--show-toplevel") or base
    except Exception:
        return base


def command_reason(cmd: str, cwd: str = "") -> str | None:
    """Check every shell text and code body the command runs (hooklib.expand)."""
    if len(cmd) > hl.BIG:  # V-K8w F8: a regex scan, never a word-by-word parse
        found = all_classes(cmd)
        if found:
            return class_reason(found, cmd, " (a command over 256 KB, read as raw text)")
        return None
    # Exact writes (unit GOLIVEHOOK, observation 0789): printf, echo, cat, head, tail, a line-address sed and
    # a one-file copy are worked out and checked as the script. A sed with a regular expression from a file
    # under the work tree is run with --sandbox for its text (observation 0824). Text past the nesting limit is
    # judged on its words below instead of refused unread (observation 0789).
    ex = hl.Expanded()
    ex.exact = True
    ex.deep_soft = True
    if SED_WORD.search(cmd):
        ex.sandbox_sed = work_tree(cwd)
    try:
        hl.expand(cmd, cwd, out=ex)
    except hl.Unparseable as exc:
        if exc.hard or hinted(hint_view(cmd)):
            return unread_reason(f"this line has {exc}", cmd, "unparseable")
        return None
    # Observation 0384: a script under the Claude scratch root that the line rewrites in place with a
    # visible literal transform and then runs (hooklib.scratch_rewrites) counts as read, not hidden, when
    # neither its current text nor the line carries a Hyper-V word. Every other write-then-run stays
    # refused: a download, a decode or a program's output (HiddenScriptTests).
    hl.settle_rewrites(ex, cmd, cwd, lambda text: not hyperv_words(cmd + "\n" + text))
    unread = ex.unread + ex.unread_code
    if unread:  # a script on disk the lock could not read: fail closed (K7-4-03, V-K8w FP2)
        return unread_reason(unread[0], cmd)
    for text in ex.big:  # a script over 256 KB: its text is matched, not parsed
        found = all_classes(text)
        if found:
            return class_reason(found, first_hit(text) or "a script over 256 KB", " (a script over 256 KB holds it)")
    for text, where in ex.shells:
        r = view_reason(text, where or cwd)
        if r:
            return r
    for body, path in ex.code:
        bad = all_classes(body) - MAY_HOLD.get(own_script(path.replace("\\", "/")) or "", set())
        if bad:
            return class_reason(bad, first_hit(body) or os.path.basename(path) or "inline code",
                                " (the code it runs holds it)")
    if ex.deep:
        w = deep_word(cmd, ex, cwd)
        if w.startswith("unread:"):
            return unread_reason(w[len("unread:"):], cmd, "depth")
        if w:
            return (f"hyperv lock: this line nests scripts or shells more than {hl.MAX_DEPTH} levels deep, past what "
                    f"the lock parses, and it or a script it reaches names `{hl.clip(w, 40)}` (rule hyperv_lock.depth). "
                    "What passes: a deep script that names no VM, disk, snapshot, checkpoint or Hyper-V cmdlet, or "
                    "one within four levels. Run the inner script in a call of its own, so the lock reads it whole.")
    # The event log cuts a reason at "read from:": what the call holds is shown, never logged.
    if ex.opaque and hinted(hint_view(cmd)):
        return ("hyperv lock: a command known only at run time, on a line that names a VM, disk, snapshot or "
                f"checkpoint (rule hyperv_lock.runtime), so the lock cannot read what runs, read from: {ex.opaque[0]}. "
                f"What passes: the same command written out plainly. {WRITE_FIRST}")
    named, call = built_name_hint(cmd, ex)
    if named:
        return ("hyperv lock: a command name built at run time (rule hyperv_lock.runtime-name), so the lock cannot "
                f"rule out a Hyper-V remove or restore, read from: `{hl.clip(call, 40)}`, on a line that reads "
                f"`{hl.clip(named, 40)}` once its string pieces are joined. What passes: the same command written "
                f"out plainly. {WRITE_FIRST}")
    return None


# Fix unit YA3 (verifier ZC n_hv L008, L012; n_hv2 L003, L005, L006): a PowerShell call operator (`&`, a `.`
# dot-source, `iex`, `Invoke-Expression`, `Invoke-Command -ScriptBlock`) whose command name is built at run time:
# a double-quoted string holding `$(...)` or `$var`, a parenthesised expression, a `[type]::` call, a variable,
# or a quoted string followed by a method call or an operator. A remove cmdlet whose noun was split by an empty
# `$('')` or `$($null)` sub-expression ran past the lock: the splice left `$()` between the halves, so no hint
# word showed.
RT_CALL = re.compile(r"""(?ix)
    (?:(?<![\w&>|])&(?!&)|(?:^|(?<=[;|{(\s]))\.(?=\s)|(?<![\w-])(?:iex|invoke-expression)(?![\w-])
       |(?<![\w-])invoke-command(?![\w-])[^;|\n]*?\s-s(?:criptblock|c|cr|cri|crip|cript)?(?![\w-]))
    \s*(?=[($\[{]|"[^"\n]*\$|'[^'\n]*'\s*(?:\.\w|-f\b|-c?replace\b|-join\b|\+))""")
# A remove or restore verb glued to `-VM` or `-VHD` and any rest of a name: the rest may be rewritten at run
# time (a `.Replace(` on the noun), so the shape is enough on such a line.
DOT_READER = re.compile(r"(?i)\s*(?:(?:find|e?grep|fgrep|rg|diff|ls|wc|du|cat|head|tail|sort|tree)(?=\s)"
                        r"|(?:python3?|py)\s+[^\s'\"$-][^\s'\"$]*\.py(?=\s))")


def rt_call(text: str) -> str:
    """The first call of a run-time name (RT_CALL) as the text writes it, or "". A lone `.` among the arguments
    of a reading program (`grep -rn x . $D`, `python check.py . "$D"`) is the current folder; a `.` at the start
    of a command, or behind any word not listed or a quote, is a dot-source."""
    start, done, reader, quoted = 0, 0, None, False  # the command a dot stands in, the text read so far
    for m in RT_CALL.finditer(text):
        a = m.start()
        if text[a] == ".":
            cut = max(text.rfind(c, done, a) for c in ";|&(){}`\r\n") + 1
            if cut:
                start, reader, quoted = cut, None, False
            quoted = quoted or any(text.find(q, max(start, done), a) >= 0 for q in "'\"")
            if reader is None:
                reader = bool(DOT_READER.match(text, start, a))
            done = a
            if reader and not quoted and text[a - 1].isspace():
                continue
        rest = re.split(r"[;|&\n]", text[a + 1:a + 40])[0]
        return f"{text[a]} {rest.strip()}" if text[a] in ".&" else (text[a] + rest).strip()
    return ""


RT_CMDLET = re.compile(r"(?i)\b(?:remove|restore)-(?:vm|vhd)\w*")
RT_METHOD = re.compile(r"(?i)\.(?:replace|insert|remove|substring|tolower\w*|toupper\w*|trim\w*|padleft|padright"
                       r"|join|concat|format|reverse)(?=\s*\()")


def joined_view(text: str) -> str:
    """The text with variables, sub-expression marks, `[type]::` calls, string method names, format and replace
    operators, quotes, commas and `+` removed, so string pieces join: a `[string]::Concat(` of two quoted halves
    of a cmdlet, or a double-quoted cmdlet split by `$($null)`, reads as the whole cmdlet. Only ever an extra
    view: a hint found here refuses; nothing found here makes a line pass."""
    t = re.sub(r"""(['"])\s*[,+]\s*(['"])""", "", text)
    t = re.sub(r"\$\{[^}\n]*\}|\$(?!\()[\w:]+", "", t)
    t = re.sub(r"\[[\w.]+\]\s*::\s*\w+", " ", t)
    t = RT_METHOD.sub(" ", t)
    t = re.sub(r"(?i)\s-(?:f|c?replace|i?replace|join)(?![\w-])", " ", t)
    return re.sub(r"[$()'\"`,+\[\]]", "", t)


def built_name_hint(cmd: str, ex: "hl.Expanded") -> tuple[str, str]:
    """(hint, call) on a line that runs a command name built at run time (rt_call, or a run-time command the
    expander marked opaque): the hint text, read as written and with its string pieces joined (joined_view),
    and the call that triggered the check. ("", "") when none."""
    texts = [cmd, *(t for t, _ in ex.shells)]
    call = next(filter(None, map(rt_call, texts)), "") or next(iter(ex.opaque), "")
    if not call:
        return "", ""
    for t in texts:
        v = hint_view(t)
        for c in (v, joined_view(v), joined_view(hl.despliced(v))):
            m = RT_CMDLET.search(c)
            if m and HINT_VERB.search(c):
                return m.group(0), call
            if hinted(c):
                w = HINT_NOUN.search(c) or HINT_NOUN.search(hl.despliced(c)) or HINT_VERB.search(c)
                return (w.group(0) if w else c.strip()), call
    return "", ""


def first_hit(text: str) -> str:
    """The text of the first blocked-class match, for the refusal (observation 0789)."""
    for r in (RESTORE, REMOVE, WMI):
        m = r.search(text) or r.search(hl.despliced(text))
        if m:
            return m.group(0)
    m = DISK.search(text)
    if m:
        a = max(0, m.start() - 40)
        return text[a:m.end()].strip()
    return ""


def write_reason(path: str, body: str) -> str | None:
    if PIN_NAME.search(os.path.basename(path.replace("\\", "/"))):
        return PIN_OWNER_REASON
    if not path or DOC_EXT.search(path):
        return None
    if hl.hook_test_file(path):  # gatewarden's hook-test batteries hold fixtures as data (observation 0375)
        return None
    script = own_script(path.replace("\\", "/"))
    if not SCRIPT_EXT.search(path) and "revenantworks-localops-hypervrunner" in path.replace("\\", "/"):
        return None  # hypervrunner's own data and docs; its scripts are held to MAY_HOLD below
    bad = all_classes(body) - MAY_HOLD.get(script or "", set())
    if not bad:
        return None
    names = "+".join(sorted(bad))
    return (f"hyperv lock: this file would hold a Hyper-V {', '.join(sorted(bad))} command (rule hyperv_lock.write-"
            f"{names}), and writing it into a file Claude can run is the same command. What passes: a Markdown (.md) "
            f"note that names the cmdlet, or the hypervrunner script allowed to hold it. {OWNER_FIX}")


def main() -> None:
    ev, raw = hl.read_event()
    cmd = hl.command_of(ev) if ev else ""
    hl.start_budget("hyperv_lock", "hyperv lock: Hyper-V restore and remove commands are not Claude's to run (rule "
                    "hyperv_lock.budget).", lambda: dangerous(cmd or raw) or hinted(cmd or raw)
                    or any(dangerous(t) for t in hl.FILES_READ))
    try:
        if ev is None:
            raise ValueError("unreadable hook input")
        tool = ev.get("tool_name")
        ti = ev.get("tool_input") or {}
        if tool in hl.SHELL_TOOLS:
            r = command_reason(hl.command_of(ev), str(ev.get("cwd") or ""))
            if r:
                hl.block(r, rule="hyperv_lock", hard=True)
        elif tool in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
            path = str(ti.get("file_path") or ti.get("notebook_path") or "")
            body = " ".join(str(ti.get(k) or "") for k in ("content", "new_string", "new_source"))
            for e in ti.get("edits") or []:
                body += " " + str((e or {}).get("new_string") or "")
            r = write_reason(path, body)
            if r:
                hl.block(r, rule="hyperv_lock", hard=True)
        hl.allow()
    except SystemExit:
        raise
    except Exception:
        if dangerous(raw or "") or hl.budget_hit():
            hl.block("hyperv lock: the hook input could not be read and it names a Hyper-V command (rule "
                     "hyperv_lock.input), so the call is refused to be safe. Run the command again as one plain "
                     "tool call.", rule="hyperv_lock", hard=True)
        hl.allow()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--pin":
        sys.exit(pin(sys.argv[2]))
    main()
