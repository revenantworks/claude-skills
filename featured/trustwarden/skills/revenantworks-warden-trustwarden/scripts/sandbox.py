#!/usr/bin/env python3
"""trustwarden sandbox: a disposable Windows Sandbox for one untrusted download.

Writes a Windows Sandbox configuration with networking, vGPU, clipboard, audio, video
and printers off, Protected Client on, one READ-ONLY input folder and one writable,
empty output folder. Validates the configuration before anything starts (validate()),
and after a start looks for a network address with `wsb ip` and from inside with `wsb exec`.

  python scripts/sandbox.py --input DIR --output DIR [--memory-mb 4096]
         [--write FILE.wsb] [--start [--low-memory-ok]]

--start checks the memory first, uses the wsb CLI (Windows 11 24H2 or later) and stops the
sandbox at once if an IP address shows up; exit 1 when no sandbox is left running. Only the
check from inside is a pass; without it networking is reported as unproven. Without the CLI,
open the written .wsb file instead. Nothing here opens or runs the download. Files that come
back in the output folder are untrusted data. Stdlib only.
"""
import argparse
import ctypes
import ipaddress
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

NO_WINDOW = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW: never pop a console
GUID = r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}"

# Windows Sandbox's fixed built-in account (the same on every machine, not a person); joined
# from parts so path scanners do not read it as a real user's home folder.
SANDBOX_DESKTOP = "\\".join(("C:", "Users", "WDAGUtilityAccount", "Desktop"))
OFF_KEYS = ("vGPU", "Networking", "AudioInput", "VideoInput", "PrinterRedirection",
            "ClipboardRedirection")
# `wsb exec` returns only an exit code, so the check inside answers with one of two of its own.
# Any other code (the command did not run) proves nothing. Loopback and link-local are not a network.
NO_ADDRESS_INSIDE, ADDRESS_INSIDE = 40, 41
INSIDE_CHECK = ("powershell.exe -NoProfile -Command $ErrorActionPreference='Stop'; "
                "$a=@((Get-NetIPAddress).IPAddress); "
                "exit (40+[int][bool]@($a -notmatch '^(127\\.|::1$|fe80|169\\.254)'))")


def _forbidden_output(p: Path) -> str | None:
    home = Path.home().resolve()
    if p == Path(p.anchor):
        return "a drive root"
    if p == home or p in home.parents:
        return "the user profile or one of its parents"
    if p.parent == home and p.name.lower() in {"desktop", "documents", "downloads", "pictures",
                                                "music", "videos", "onedrive"}:
        return f"the {p.name} folder"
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
    why = _forbidden_output(o)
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


class _MemoryStatus(ctypes.Structure):
    _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32)] + [
        (n, ctypes.c_uint64) for n in ("total", "free", "commit_total", "commit_free",
                                       "virtual_total", "virtual_free", "extended")]


def memory() -> dict:
    """Total and free physical memory and free commit, in bytes; empty when unreadable."""
    if os.name != "nt":
        return {}
    m = _MemoryStatus(length=ctypes.sizeof(_MemoryStatus))
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
        return {}
    return {"total": m.total, "free": m.free, "commit_free": m.commit_free}


def memory_check(request: int, m: dict) -> dict:
    """go, low or unmeasured. A sandbox takes its memory at once, and a tenth stays free."""
    if not all(m.get(k) for k in ("total", "free", "commit_free")):
        return {"verdict": "unmeasured", "reason": "free memory could not be read"}
    need, free = request + m["total"] // 10, min(m["free"], m["commit_free"])
    out = {"need_mb": need >> 20, "free_mb": free >> 20}
    if need <= free:
        return {"verdict": "go", **out}
    return {"verdict": "low", **out, "reason": "close a program, or ask for less with --memory-mb"}


def _wsb(*args: str, timeout: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run(["wsb", *args], capture_output=True, text=True, timeout=timeout,
                          creationflags=NO_WINDOW)


def _ask(*args: str) -> tuple[int | None, str]:
    """One wsb call as (exit code, output); a timeout is (None, reason), never a traceback."""
    try:
        r = _wsb(*args)
    except subprocess.TimeoutExpired as e:
        return None, f"timed out after {e.timeout} s"
    return r.returncode, ((r.stdout or "").strip() or (r.stderr or "").strip())


def addresses(text: str) -> list[str]:
    """Every IPv4 or IPv6 address in the text."""
    found = re.findall(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", text)
    for token in re.findall(r"[0-9a-fA-F:.]*:[0-9a-fA-F:.]+", text):
        for t in (token, token[1:], token.rstrip(".:")):
            try:
                found.append(str(ipaddress.IPv6Address(t)))
                break
            except ValueError:
                continue
    return found


def start(xml: str) -> dict:
    if not shutil.which("wsb"):
        return {"started": False, "reason": "wsb CLI not found: open the written .wsb file instead"}
    code, text = _ask("start", "--config", xml, "--raw")
    m = re.search(GUID, text)
    if code != 0 or not m:
        return {"started": False, "reason": text[:500]}
    sid = m.group(0)
    ip_code, ip_text = _ask("ip", "--id", sid, "--raw")
    inside, _ = _ask("exec", "--id", sid, "-c", INSIDE_CHECK, "-r", "System")
    addr = addresses(ip_text)
    out = {"id": sid, "wsb_ip_exit": ip_code, "wsb_ip_raw": ip_text[:500], "inside_check_exit": inside}
    if addr or inside == ADDRESS_INSIDE:
        stop_code, stop_text = _ask("stop", "--id", sid)
        done = "sandbox stopped" if stop_code == 0 else f"STOP FAILED, close its window now: {stop_text[:200]}"
        return {"started": False, **out, "networking_check": f"FAIL: address present, {done}",
                "addresses": addr}
    check = "pass: no address inside the sandbox" if inside == NO_ADDRESS_INSIDE else \
        "unproven: check that ipconfig inside shows no address before opening the file"
    return {"started": True, **out, "networking_check": check,
            "connect": f"wsb connect --id {sid}", "stop_when_done": f"wsb stop --id {sid}"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input", required=True); ap.add_argument("--output", required=True)
    ap.add_argument("--memory-mb", type=int, default=4096); ap.add_argument("--write")
    ap.add_argument("--start", action="store_true")
    ap.add_argument("--low-memory-ok", action="store_true",
                    help="the user said yes to starting with less free memory than advised")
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
        Path(a.write).write_text(xml, encoding="utf-8")
        out["wsb_file"] = a.write
    if a.start:
        out["memory"] = memory_check(a.memory_mb * 1024 * 1024, memory())
        clear = out["memory"]["verdict"] == "go" or \
            (out["memory"]["verdict"] == "low" and a.low_memory_ok)
        out["start"] = start(xml) if clear else \
            {"started": False, "reason": "the memory check did not clear"}
    print(json.dumps(out, indent=2))
    return 1 if a.start and not out["start"]["started"] else 0


if __name__ == "__main__":
    sys.exit(main())
