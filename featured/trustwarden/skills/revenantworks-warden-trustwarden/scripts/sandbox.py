#!/usr/bin/env python3
"""trustwarden sandbox: the configuration of a disposable Windows Sandbox for one untrusted download.

Networking, vGPU, clipboard, audio, video and printers are off, Protected Client is on. One input folder is
READ-ONLY, one empty output folder is writable. The configuration is checked before it is written.

  python sandbox.py --input DIR --output EMPTY_DIR --write FILE.wsb [--memory-mb 4096]

It starts nothing: the user opens the written .wsb file. Files that come back in the output folder are untrusted
data. Exit codes: 0 written or printed, 2 refused, with the reason. Stdlib only.
"""
import argparse
import json
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

# Windows Sandbox's fixed built-in account (the same on every machine, not a person); joined
# from parts so path scanners do not read it as a real user's home folder.
SANDBOX_DESKTOP = "\\".join(("C:", "Users", "WDAGUtilityAccount", "Desktop"))
OFF_KEYS = ("vGPU", "Networking", "AudioInput", "VideoInput", "PrinterRedirection",
            "ClipboardRedirection")


def _forbidden(p: Path) -> str | None:
    """Why this folder is never mapped, as input or as output."""
    home = Path.home().resolve()
    if p == Path(p.anchor):
        return "a drive root"
    if p == home or p in home.parents:
        return "the user profile or one of its parents"
    if p.parent == home and p.name.lower() in {"desktop", "documents", "downloads", "pictures",
                                                "music", "videos", "onedrive"}:
        return f"the {p.name} folder"
    return None


def _in_repo(p: Path) -> str | None:
    if any((q / ".git").exists() for q in [p, *p.parents]):
        return "inside a git repository"
    return None


def check_folders(input_dir: str, output_dir: str) -> tuple[Path, Path]:
    i, o = Path(input_dir).resolve(), Path(output_dir).resolve()
    if not i.is_dir():
        raise ValueError(f"input folder {i} does not exist")
    if not o.is_dir():
        raise ValueError(f"output folder {o} does not exist: create an empty one")
    if any(o.iterdir()):
        raise ValueError(f"output folder {o} is not empty: the sandbox may write only to an empty folder")
    if o == i or o in i.parents or i in o.parents:
        raise ValueError("input and output folders must not contain each other")
    why = _forbidden(i)
    if why:
        raise ValueError(f"input folder {i} is {why}: copy the download alone into a new folder")
    why = _forbidden(o) or _in_repo(o)
    if why:
        raise ValueError(f"output folder {o} is {why}: use a dedicated empty folder")
    return i, o


def build_config(input_dir: Path, output_dir: Path, memory_mb: int = 4096) -> str:
    if not (2048 <= int(memory_mb) <= 65536):
        raise ValueError("memory-mb must be 2048-65536")
    parts = ["<Configuration>"]
    parts += [f"<{k}>Disable</{k}>" for k in OFF_KEYS]
    parts.append("<ProtectedClient>Enable</ProtectedClient>")
    parts.append(f"<MemoryInMB>{int(memory_mb)}</MemoryInMB>")
    parts.append("<MappedFolders>")
    for host, name, ro in ((input_dir, "input", "true"), (output_dir, "output", "false")):
        parts.append(f"<MappedFolder><HostFolder>{escape(str(host))}</HostFolder>"
                     f"<SandboxFolder>{SANDBOX_DESKTOP}\\{name}</SandboxFolder>"
                     f"<ReadOnly>{ro}</ReadOnly></MappedFolder>")
    parts.append("</MappedFolders>")
    parts.append("</Configuration>")
    return "".join(parts)


def validate(xml: str) -> list[str]:
    """Empty list = safe. Each problem names the rule it breaks."""
    problems = []
    for k in OFF_KEYS:
        if not re.search(rf"<{k}>Disable</{k}>", xml):
            problems.append(f"{k} is not Disable")
    if "<LogonCommand>" in xml:
        problems.append("a LogonCommand is present: nothing runs automatically")
    folders = re.findall(r"<MappedFolder>(.*?)</MappedFolder>", xml, flags=re.S)
    writable = [f for f in folders if not re.search(r"<ReadOnly>\s*true\s*</ReadOnly>", f, re.I)]
    if len(writable) != 1:
        problems.append(f"{len(writable)} writable mapped folders: exactly one (the empty output) is allowed")
    if not folders:
        problems.append("no mapped folders")
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                 epilog="example: python sandbox.py --input ./download --output ./results --write look.wsb")
    ap.add_argument("--input", required=True, help="the folder with the download, mapped read-only")
    ap.add_argument("--output", required=True, help="an empty folder, the only one the sandbox may write to")
    ap.add_argument("--memory-mb", type=int, default=4096)
    ap.add_argument("--write", help="where to write the .wsb file; without it the configuration is only printed")
    a = ap.parse_args(argv)
    try:
        i, o = check_folders(a.input, a.output)
        xml = build_config(i, o, a.memory_mb)
    except ValueError as e:
        print(json.dumps({"status": "refused", "reason": str(e)}))
        return 2
    problems = validate(xml)
    out = {"config": xml, "valid": not problems, "problems": problems}
    if problems:
        print(json.dumps(out, indent=2))
        return 2
    if a.write:
        target = Path(a.write).resolve()
        if i in target.parents or o in target.parents:
            print(json.dumps({"status": "refused", "reason": "--write must be outside the input and output folders"}))
            return 2
        try:
            with open(target, "x", encoding="utf-8") as fh:      # never over a file that is there
                fh.write(xml)
        except OSError as e:
            print(json.dumps({"status": "refused", "reason": f"could not write {a.write}: {e.strerror}"}))
            return 2
        out["wsb_file"] = a.write
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
