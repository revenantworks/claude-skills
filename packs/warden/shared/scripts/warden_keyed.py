#!/usr/bin/env python3
"""warden_keyed.py: the warden pack's one door for keyed masks (stdlib only).

A keyed mask stands in for a private value, such as a file name or a found secret, without
letting anyone test a guess at it: without the key, hashing a guess gives a different answer.

    ALGORITHM          the name every report stores beside a mask
    mask(key, value)   HMAC-SHA-256 of value under key, as hex, cut to n characters
    install_key()      this install's 256-bit key, made on first use from the OS random source

The key lives in ~/.warden/keyed.key (WARDEN_KEYED_KEY names another file), outside every repo.
It is never printed. When the file can't be read or written, the run gets a fresh random key in
memory: names still hide the value, they just differ from run to run.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from pathlib import Path

ALGORITHM = "hmac-sha256"
ENV_KEY_FILE = "WARDEN_KEYED_KEY"
KEY_BYTES = 32


def key_path() -> Path:
    env = os.environ.get(ENV_KEY_FILE)
    return Path(env).expanduser() if env else Path.home() / ".warden" / "keyed.key"


def install_key(path: Path | None = None) -> bytes:
    """This install's key. Reads the key file, or makes it once; falls back to a per-run key."""
    path = path or key_path()
    try:
        raw = bytes.fromhex(path.read_text(encoding="ascii").strip())
        if len(raw) >= KEY_BYTES:
            return raw
    except (OSError, ValueError):
        pass
    key = secrets.token_bytes(KEY_BYTES)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="ascii") as fh:
            fh.write(key.hex())
    except FileExistsError:
        try:  # another run made it first: use theirs
            raw = bytes.fromhex(path.read_text(encoding="ascii").strip())
            if len(raw) >= KEY_BYTES:
                return raw
        except (OSError, ValueError):
            pass
    except OSError:
        pass
    return key


def mask(key: bytes | str, value: str, n: int = 12) -> str:
    """HMAC-SHA-256 of value under key, first n hex characters."""
    k = key.encode("utf-8") if isinstance(key, str) else key
    return hmac.new(k, value.encode("utf-8", "replace"), hashlib.sha256).hexdigest()[:n]
