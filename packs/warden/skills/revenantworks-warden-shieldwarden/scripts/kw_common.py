"""Shared helpers for the credential scripts (stdlib only).

The rule every helper serves: a credential value is held in memory only as
long as it takes to fingerprint or mask it, and it is never printed, logged,
written or placed in an exception message.

Fingerprint: HMAC-SHA-256 of value.lower() under the salt, first 12 hex, through
the pack's one keyed door (warden_keyed.py). Reports name it in "fingerprint".
This is the same method shield_scan.py uses, so an inventory row
and a shieldwarden hit for the same value carry the same fingerprint when both
runs read the same salt variable (default SHIELD_SALT).
"""
from __future__ import annotations

import base64
import json
import os
import re
import secrets as _rand
import stat
import sys
import traceback
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import warden_keyed  # noqa: E402  (pack-shared: the one keyed-mask door, HMAC-SHA-256)

FINGERPRINT = warden_keyed.ALGORITHM

VERSION = "2.0.0"


def is_link(path) -> bool:
    """A symlink, or a Windows junction (os.path.isjunction is only in Python 3.12 and later)."""
    try:
        st = os.lstat(path)
    except OSError:
        return False
    return stat.S_ISLNK(st.st_mode) or \
        getattr(st, "st_reparse_tag", 0) == getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003)

# Exit codes, shared with shieldwarden: 0 clean, 1 findings, 3 NOT-RUN, 4 crash.
CLEAN, FINDINGS, NOT_RUN, CRASH = 0, 1, 3, 4

# Prefix classes: a class NAME is reported, never the prefix plus more.
PREFIX_CLASSES = [
    ("github_pat_", "github-fine-grained-pat"),
    ("ghp_", "github-classic-pat"),
    ("gho_", "github-oauth-token"),
    ("ghu_", "github-app-user-token"),
    ("ghs_", "github-app-server-token"),
    ("ghr_", "github-refresh-token"),
    ("sk-ant-", "anthropic-api-key"),
    ("sk-", "sk-style-api-key"),
    ("sk_live_", "stripe-secret-key"),
    ("sk_test_", "stripe-secret-key"),
    ("rk_live_", "stripe-restricted-key"),
    ("rk_test_", "stripe-restricted-key"),
    ("AKIA", "aws-access-key-id"),
    ("ASIA", "aws-temporary-key-id"),
    ("xoxb-", "slack-bot-token"),
    ("xoxp-", "slack-user-token"),
    ("glpat-", "gitlab-pat"),
    ("AIza", "google-api-key"),
    ("npm_", "npm-token"),
    ("hf_", "huggingface-token"),
    ("-----BEGIN", "private-key-block"),
    ("eyJ", "json-web-token"),
]

# Token shapes masked in any output, whether or not the value was known.
SHAPE_RE = re.compile(
    r"(github_pat_[A-Za-z0-9_]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_\-]{16,}|[rs]k_(?:live|test)_[A-Za-z0-9]{16,}"
    r"|(?:AKIA|ASIA)[A-Z0-9]{16}|xox[abposr]-[A-Za-z0-9\-]{10,}|glpat-[A-Za-z0-9_\-]{16,}"
    r"|AIza[A-Za-z0-9_\-]{30,}|npm_[A-Za-z0-9]{30,}|hf_[A-Za-z0-9]{30,}"
    r"|eyJ[\w-]{2,2000}\.[\w-]*\.[\w-]+(?:\.[\w-]+)*)"
)
# Between a name and its value: `: `, `=`, `": "` in JSON, `\\": \\"` in JSON inside JSON, `': b'` in bytes.
_SEP = r"(\\*['\"]?\s*[:=]\s*(?:b(?=\\*['\"]))?\\*['\"]?)"
# Header and field values that carry a credential, masked whatever their shape.
HEADER_RE = re.compile(
    r"((?:proxy-)?authorization|api[-_]?key|x-auth-token|private-token|(?:access|refresh|id)_token|client_secret)"
    + _SEP + r"((?:bearer|token|basic|apikey|digest|negotiate|ntlm|dpop|aws4-hmac-sha256)\s+)?([^\s'\",}\\]+)",
    re.IGNORECASE,
)
# What may follow the first word of an authorization value: `Scheme value`, `k="v", k=v`.
AUTH_REST_RE = re.compile(r"((?:proxy-)?authorization" + _SEP + r"[^\s'\",}\\]+(?:\s+<masked:[^>]*>)?)"
                          r"((?:=?\"[^\"\n]*\"|[ \t,]+[^\s'\",}\\]+)+)", re.IGNORECASE)
COOKIE_RE = re.compile(r"(cookie)" + _SEP + r"()([^\r\n]+)", re.IGNORECASE)
# Names too common to mask in prose: only as a quoted field with a quoted value.
_SCHEME = r"(?P<scheme>(?:bearer|token|basic|apikey|digest|dpop)\s+)?"
FIELD_RE = re.compile(
    r"(?P<head>(?<!\\)(?P<esc>\\*)(?P<q>['\"])(?:token|password|secret)(?P=esc)(?P=q)\s*:\s*b?(?P=esc)(?P<q2>['\"]))"
    + _SCHEME + r"(?P<value>(?:(?!(?<!\\)(?P=esc)(?P=q2)).)+)", re.IGNORECASE)
# A header or field as a pair: `('Authorization', 'Bearer x')`, in bytes or as a JSON list.
_PAIR_NAME = (r"(?:(?:proxy-)?authorization|(?:x-)?api[-_]?key|x-auth-token|private-token|(?:access|refresh|id)_token"
              r"|client_secret|(?:set-)?cookie|token|password|secret)")
PAIR_RE = re.compile(
    r"(?P<head>[(\[]\s*b?(?P<q>['\"])" + _PAIR_NAME + r"(?P=q)\s*,\s*b?(?P<q2>['\"]))" + _SCHEME
    + r"(?!" + _PAIR_NAME + r"(?P=q2))(?P<value>(?:(?!(?<!\\)(?P=q2)).)+)"
    r"(?=(?P=q2)\s*(?:,?\s*[)\]]|,\s*(?:[\d+({\[-]|(?:None|True|False|null)\b)|(?P<more>,)))", re.IGNORECASE)
OPAQUE_RE = re.compile(r"(?=.*\d)[\w.~+/=-]{16,}")
QUERY_RE = re.compile(r"([?&#](?:(?:access|api|auth|client|refresh|id|x-amz)[_-]?|x-amz-security-)?"
                      r"(?:token|key|secret|sig|signature|password)=)([^&\s'\"<>]+)", re.IGNORECASE)
MASKED_RE = re.compile(r"<masked:[^>]*>")
ONE_VALUE_RE = re.compile(r"(bearer|token|basic|apikey|dpop)\s+<masked:[^>]*>$", re.IGNORECASE)
URL_USERINFO_RE = re.compile(r"((?<!\w)\w+://)([^/\s:@]*)(?::([^/\s@]+))?@")

SECRET_WORDS = re.compile(
    r"(TOKEN|SECRET|PASSWORD|PASSWD|PASS$|PWD$|API[-_]?KEY|ACCESS[-_]?KEY|PRIVATE[-_]?KEY|_SK$|CREDENTIAL|AUTH"
    r"|_PAT$|^PAT_|COOKIE|SESSION_?KEY|CLIENT_?SECRET|SIGNING|WEBHOOK_?URL|DSN$|CONN(ECTION)?_?STR)",
    re.IGNORECASE,
)
NOT_SECRET = re.compile(r"(TOKENIZERS?_|_TOKENS$|MAX_TOKENS|TOKEN_LIMIT|AUTHOR($|_|S$|_NAME))", re.IGNORECASE)

REFERENCE_RE = re.compile(
    r"^(op://|bws?://|vault:|azkv:|aws-sm:|secret://|\$\{[^}]+\}$|\$[A-Za-z_][A-Za-z0-9_]*$"
    r"|%[A-Za-z_][A-Za-z0-9_]*%$|<[^>]*>$|\{\{[^}]*\}\}$)",
    re.IGNORECASE,
)
VAULT_REF_RE = re.compile(r"^(op|bws?|secret)://|^(vault|azkv|aws-sm):", re.IGNORECASE)
PLACEHOLDERS = {"", "changeme", "change-me", "xxx", "xxxx", "your-key-here", "your_token_here",
                "todo", "tbd", "none", "null", "redacted", "***", "placeholder", "example"}


def get_salt(salt_env: str) -> tuple[str, str]:
    """Return (salt, kind). Kind says whether fingerprints compare across runs."""
    salt = os.environ.get(salt_env, "")
    if salt:
        return salt, "env"
    return _rand.token_hex(32), "random-per-run (fingerprints not comparable across runs)"


def fingerprint(value: str, salt: str) -> str:
    return warden_keyed.mask(salt, value.lower(), 12)


def prefix_class(value: str) -> str:
    for prefix, name in PREFIX_CLASSES:
        if value.startswith(prefix):
            return name
    return "unknown"


def is_reference(value: str) -> bool:
    v = value.strip().strip("'\"")
    if v.lower() in PLACEHOLDERS or set(v) <= {"*", "x", "X", "."}:
        return True
    return bool(REFERENCE_RE.match(v))


def secret_named(key: str) -> bool:
    if NOT_SECRET.search(key):
        return False
    return bool(SECRET_WORDS.search(key))


def looks_secret(key: str, value: str) -> bool:
    v = value.strip()
    return secret_named(key) or prefix_class(v) != "unknown" or bool(VAULT_REF_RE.match(v))


def strip_scheme(value: str) -> str:
    v = value.strip()
    m = re.match(r"^(bearer|token|basic)\s+(.+)$", v, re.IGNORECASE)
    return m.group(2) if m else v


def describe(value: str, salt: str) -> dict:
    """The only view of a value any script may emit."""
    v = strip_scheme(value)
    if is_reference(v):
        return {"kind": "reference", "prefix_class": "n/a", "length": len(v), "fingerprint": None}
    return {"kind": "plaintext", "prefix_class": prefix_class(v), "length": len(v),
            "fingerprint": fingerprint(v, salt)}


def secrets_in(key: str, value: str) -> list[str]:
    """The secret parts of a named value: all of it when the name or its start says so,
    else a URL's password, a secret query field and any token shape. No name: parts only."""
    if key and looks_secret(key, strip_scheme(value)):
        return [value]
    found = [m.group(3) for m in URL_USERINFO_RE.finditer(value) if m.group(3)]
    found += [m.group(2) for m in QUERY_RE.finditer(value)]
    for m in SHAPE_RE.finditer(value):
        inside_word = m.start() and value[m.start() - 1].isalnum()
        if not inside_word and not any(m.group(0) in f for f in found):
            found.append(m.group(0))
    return list(dict.fromkeys(found))


def strip_userinfo(url: str) -> str:
    return URL_USERINFO_RE.sub(lambda m: m.group(1), url)


def mask_text(text: str, known: list[str], salt: str) -> tuple[str, int]:
    """Replace every known value, its base64, URL and JSON forms, token shapes, header
    and field values, and URL credentials with <masked:...>. Returns (text, count)."""
    count = 0

    def tag(v: str) -> str:
        return f"<masked:{prefix_class(v)}:{fingerprint(v, salt)}>"

    variants: list[tuple[str, str]] = []
    for v in sorted({k for k in known if k and len(k) >= 6}, key=len, reverse=True):
        variants.append((v, tag(v)))
        for raw in (v, "x-access-token:" + v, ":" + v):
            b = base64.b64encode(raw.encode("utf-8")).decode("ascii")
            variants.append((b.rstrip("="), tag(v)))
        for form in (urllib.parse.quote(v, safe=""), urllib.parse.quote_plus(v), json.dumps(v)[1:-1]):
            if form != v:
                variants.append((form, tag(v)))
    for needle, rep in variants:
        if needle in text:
            count += text.count(needle)
            text = text.replace(needle, rep)

    def shape_sub(m: re.Match) -> str:
        nonlocal count
        count += 1
        return tag(m.group(0))

    text = SHAPE_RE.sub(shape_sub, text)

    def query_sub(m: re.Match) -> str:
        nonlocal count
        count += 1
        return m.group(1) + tag(m.group(2))

    def header_sub(m: re.Match) -> str:
        nonlocal count
        if MASKED_RE.fullmatch(m.group(4)) or (m.re is HEADER_RE and MASKED_RE.match(m.group(4))):
            return m.group(0)
        count += 1
        return m.group(1) + m.group(2) + (m.group(3) or "") + tag(m.group(4))

    text = QUERY_RE.sub(query_sub, text)
    text = HEADER_RE.sub(header_sub, text)
    text = COOKIE_RE.sub(header_sub, text)

    def field_sub(m: re.Match) -> str:
        nonlocal count
        if MASKED_RE.fullmatch(m["value"]):
            return m.group(0)
        count += 1
        return m["head"] + (m["scheme"] or "") + tag(m["value"])

    text = FIELD_RE.sub(field_sub, text)

    def pair_sub(m: re.Match) -> str:
        """With a string behind it, `['token', 'user', 'mail']` is a list of names."""
        return m.group(0) if m["more"] and not OPAQUE_RE.fullmatch(m["value"]) else field_sub(m)

    text = PAIR_RE.sub(pair_sub, text)

    def rest_sub(m: re.Match) -> str:
        nonlocal count
        if ONE_VALUE_RE.search(m.group(1)) or not MASKED_RE.sub("", m.group(3)).strip(" \t,"):
            return m.group(0)
        count += 1
        return m.group(1) + " " + tag(m.group(3))

    text = AUTH_REST_RE.sub(rest_sub, text)

    def url_sub(m: re.Match) -> str:
        nonlocal count
        if m.group(3) and not m.group(3).startswith("<masked"):
            count += 1
            return m.group(1) + "<user>:" + tag(m.group(3)) + "@"
        return m.group(1) + "<user>@"

    text = URL_USERINFO_RE.sub(url_sub, text)
    return text, count


def crash_report(exc: BaseException) -> None:
    """Report a crash by exception type and code location only.

    The message is never printed: a message can carry the value being
    processed (a repr, a format string, a request object)."""
    frames = traceback.extract_tb(exc.__traceback__)
    where = "; ".join(f"{os.path.basename(f.filename)}:{f.lineno} in {f.name}" for f in frames[-4:])
    sys.stderr.write(f"CRASH {type(exc).__name__} at {where} (message withheld: it may hold a value)\n")


def run_guarded(main, argv=None) -> int:
    try:
        return main(argv)
    except SystemExit as e:
        if isinstance(e.code, int):
            return e.code
        return NOT_RUN
    except BaseException as e:  # noqa: BLE001 - the whole point is to catch everything
        crash_report(e)
        return CRASH
