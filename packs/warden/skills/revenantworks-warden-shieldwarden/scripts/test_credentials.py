"""Tests for the credential scripts: the canary gate.

Run: python -m unittest discover -s <member>/scripts -p "test_*.py"

Every secret here is an invented canary built at run time from pieces, so no
token-shaped literal sits in the repo. The gate for every script is the same:
the canary's bytes never appear in stdout, stderr or any JSON the script
writes, on the success path, on a failing command, and on a crash.
"""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import kw_common  # noqa: E402
import cred_inventory  # noqa: E402
import preflight  # noqa: E402
import scope_check  # noqa: E402

PY = sys.executable


def canary(tag: str, prefix: str = "ghp_") -> str:
    return prefix + "CANARY" + tag + "q7" * 14


GH = canary("gh")
FG = canary("fg", "github_pat_")
SK = canary("sk", "sk-")
GENERIC = "CANARYgeneric" + "z9" * 10


def run(args, env=None, cwd=None):
    full_env = dict(os.environ)
    full_env.pop("GH_DEBUG", None)
    if env:
        full_env.update(env)
    proc = subprocess.run([PY] + [str(a) for a in args], capture_output=True, text=True,
                          env=full_env, cwd=cwd, timeout=60)
    return proc.returncode, proc.stdout, proc.stderr


class CanaryMixin:
    canaries = (GH, FG, SK, GENERIC)

    def assertNoCanary(self, *texts):
        for text in texts:
            for c in self.canaries:
                self.assertNotIn(c, text)
                self.assertNotIn(c.lower(), text)
                self.assertNotIn("CANARY", text.upper().replace("<MASKED", ""))


# --------------------------------------------------------------------- common
class MaskShapeTests(CanaryMixin, unittest.TestCase):
    """Forms a crash, a debug log or an HTTP client prints a credential in."""

    def assertMasked(self, text, known=()):
        out, count = kw_common.mask_text(text, list(known), "s")
        self.assertNoCanary(out)
        self.assertGreater(count, 0)
        return out

    def test_header_dict_and_json(self):
        g = GENERIC
        for text in (repr({"Authorization": "Bearer " + g}), json.dumps({"Authorization": "Bearer " + g}),
                     repr({"x-api-key": g}), json.dumps({"api_key": g}),
                     json.dumps(json.dumps({"authorization": "Bearer " + g})),
                     json.dumps({"access_token": g, "expires_in": 3600})):
            with self.subTest(form=text.replace(g, "<value>")):
                self.assertMasked(text)
        out = self.assertMasked(json.dumps({"api_key": g, "status": 401}))
        self.assertIn('"status": 401', out)

    def test_token_password_and_secret_fields(self):
        g = GENERIC
        for name in ("token", "password", "secret"):
            for text in (json.dumps({name: g}), json.dumps({name: g}, indent=2), repr({name: g}),
                         repr({name.encode(): g.encode()}), json.dumps(json.dumps({name: g})),
                         json.dumps({name: 'a"b ' + g}), repr({name: "it's " + g}), '{"%s": "%s' % (name, g)):
                with self.subTest(form=text.replace(g, "<value>")):
                    self.assertMasked(text)
        out = self.assertMasked(json.dumps({"token": "Bearer " + g, "id": 7}))
        self.assertIn(kw_common.fingerprint(g, "s"), out)
        self.assertIn('"id": 7', out)
        self.assertEqual(kw_common.mask_text(out, [], "s"), (out, 0))

    def test_header_pairs_and_bytes(self):
        g = GENERIC
        for pair in (("Authorization", "Bearer " + g), ("proxy-authorization", "Basic " + g), ("X-Api-Key", g),
                     ("Cookie", "sid=" + g), ("private-token", g), ("password", g)):
            data = tuple(p.encode() for p in pair)
            for text in (repr(pair), repr([("Host", "a"), pair]), repr(data), repr([data]), json.dumps([pair]),
                         repr({data[0]: data[1]})):
                with self.subTest(form=text.replace(g, "<value>")):
                    self.assertMasked(text)
        out = self.assertMasked(repr([(b"authorization", b"Bearer " + g.encode()), (b"host", b"a")]))
        self.assertIn(kw_common.fingerprint(g, "s"), out)
        self.assertIn("(b'host', b'a')", out)

    def test_fields_and_lists_without_a_secret_stay(self):
        for text in ('{"token": 123, "secret": null, "password": ""}', '{"max_tokens": "4096", "token_type": "bearer"}',
                     "['token', 'password', 'secret']", "('token', 'password')", "('Host', 'example.com')",
                     '{"tokens": "12", "secretary": "x"}', "the token: none was sent"):
            with self.subTest(text=text):
                self.assertEqual(kw_common.mask_text(text, [], "s"), (text, 0))

    def test_authorization_schemes(self):
        g = GENERIC
        for value in ("Bearer " + g, "ApiKey " + g, "Splunk " + g, g, g + " failed",
                      'Digest username="u", response="' + g + '"',
                      "AWS4-HMAC-SHA256 Credential=x/y, SignedHeaders=host, Signature=" + g):
            with self.subTest(form=value.replace(g, "<value>")):
                self.assertMasked("> Authorization: " + value + "\n< 401")

    def test_words_after_a_bearer_value_stay(self):
        out = self.assertMasked("Authorization: Bearer " + GENERIC + " refused with 401")
        self.assertIn(" refused with 401", out)

    def test_url_password_without_a_user(self):
        self.assertMasked("redis://:" + GENERIC + "@cache.example.com:6379/0")

    def test_version_matches_the_skill(self):
        from pathlib import Path
        skill = Path(__file__).resolve().parent.parent / "SKILL.md"
        self.assertIn('version: "%s"' % kw_common.VERSION, skill.read_text(encoding="utf-8"))

    def test_large_output_is_masked_in_time(self):
        import time
        start = time.monotonic()
        for text in ("eyJ" * 40000, "authorization: " + "a, " * 40000, "cookie" * 20000, "?token" * 20000,
                     "\\" * 60000, '"token": "' * 12000, "('token', '" * 12000, '"token": "' + "\\" * 60000,
                     '("token", "' + "\\\"" * 30000, "['token'," + " " * 60000):
            kw_common.mask_text(text, [], "s")
        self.assertLess(time.monotonic() - start, 5)

    def test_a_named_value_with_a_third_item(self):
        for text in (f"('token', '{GENERIC}', 3)", f"['api_key', '{GENERIC}', None, 'x']", f"(b'password', b'{GENERIC}', {{}})",
                     f"('token',\n '{GENERIC}',\n 3)", f"('token', '{GENERIC}', 'x')"):
            with self.subTest(text=text.replace(GENERIC, "<value>")):
                self.assertMasked(text)
        for text in ("('token', 'secret', 'password')", "['token', 'user', 'mail']", "get('token', 'no name', kind)", "('name', 'plain', 3)", "('token', 3, 'plain')", "f('token', kind, 3)"):
            with self.subTest(text=text):
                self.assertEqual(kw_common.mask_text(text, [], "s")[0], text)

    def test_same_fingerprint_in_a_header_and_alone(self):
        out = self.assertMasked("{'Authorization': 'Bearer " + GENERIC + "'}")
        self.assertIn(kw_common.fingerprint(GENERIC, "s"), out)

    def test_every_pair_of_a_cookie(self):
        out = self.assertMasked("Cookie: theme=dark; sid=" + GENERIC + "; x=1\nHost: a")
        self.assertIn("\nHost: a", out)
        self.assertMasked("Cookie: " + GH + "; sid=" + GENERIC)

    def test_token_in_a_query(self):
        for name in ("token", "access_token", "api_key", "sig", "client_secret", "X-Amz-Signature"):
            with self.subTest(name=name):
                out = self.assertMasked(f"GET https://h/p?a=1&{name}={GENERIC}&page=2")
                self.assertIn("&page=2", out)

    def test_jwt(self):
        self.assertMasked("got eyJhbGci." + GENERIC + "." + GENERIC)

    def test_known_value_escaped_for_a_url_or_json(self):
        import urllib.parse
        value = 'pa/ss"w\\ord+' + "CANARY"
        for form in (urllib.parse.quote(value, safe=""), urllib.parse.quote_plus(value), json.dumps(value)):
            self.assertMasked("sent " + form, [value])

    def test_plain_output_is_left_alone(self):
        text = "200 OK\nContent-Type: text/html\n3 tokens used; see /api?page=2&sort=key\n"
        self.assertEqual(kw_common.mask_text(text, [], "s"), (text, 0))


class CommonTests(unittest.TestCase):
    def test_fingerprint_matches_shieldwarden_method(self):
        import hashlib
        import hmac
        expect = hmac.new(b"salt", GH.lower().encode(), hashlib.sha256).hexdigest()[:12]
        self.assertEqual(kw_common.fingerprint(GH, "salt"), expect)
        self.assertEqual(kw_common.FINGERPRINT, "hmac-sha256")
        # the old unkeyed form no longer matches
        self.assertNotEqual(kw_common.fingerprint(GH, "salt"),
                            hashlib.sha256(("salt" + GH.lower()).encode()).hexdigest()[:12])

    def test_prefix_classes(self):
        self.assertEqual(kw_common.prefix_class(GH), "github-classic-pat")
        self.assertEqual(kw_common.prefix_class(FG), "github-fine-grained-pat")
        self.assertEqual(kw_common.prefix_class("plainvalue123"), "unknown")

    def test_reference_values_are_not_plaintext(self):
        for v in ("op://vault/item/field", "${GH_TOKEN}", "$GH_TOKEN", "", "<your-token>",
                  "%GH_TOKEN%", "bws://x", "changeme"):
            self.assertTrue(kw_common.is_reference(v), v)
        self.assertFalse(kw_common.is_reference(GH))

    def test_secret_named(self):
        for k in ("GH_TOKEN", "OPENAI_API_KEY", "db_password", "Authorization", "CLIENT_SECRET"):
            self.assertTrue(kw_common.secret_named(k), k)
        for k in ("LOG_LEVEL", "PATH", "TOKENIZERS_PARALLELISM"):
            self.assertFalse(kw_common.secret_named(k), k)

    def test_mask_text_hides_values_and_shapes(self):
        text = f"401 for {GH} and Authorization: Bearer {GENERIC} and {SK}"
        out, n = kw_common.mask_text(text, [GENERIC], "salt")
        self.assertNotIn(GH, out)
        self.assertNotIn(GENERIC, out)
        self.assertNotIn(SK, out)
        self.assertIn("<masked", out)
        self.assertGreaterEqual(n, 3)


# ---------------------------------------------------------------- inventory
class InventoryTests(CanaryMixin, unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        repo = self.root / "repo"
        (repo / ".claude").mkdir(parents=True)
        (repo / ".env").write_text(f"GH_TOKEN={GH}\nLOG_LEVEL=debug\nOP_REF=op://vault/item/token\n",
                                   encoding="utf-8")
        (repo / ".claude" / "settings.json").write_text(
            json.dumps({"env": {"OPENAI_API_KEY": SK, "MAX_THINKING": "1"}}), encoding="utf-8")
        (repo / ".mcp.json").write_text(json.dumps({"mcpServers": {"tracker": {
            "command": "npx", "env": {"TRACKER_TOKEN": FG},
            "headers": {"Authorization": "Bearer " + GENERIC}}}}), encoding="utf-8")
        self.home = self.root / "home"
        self.home.mkdir()
        self.env = {"SHIELD_SALT": "fixture-salt", "GH_CONFIG_DIR": str(self.root / "ghcfg"),
                    "GIT_CONFIG_GLOBAL": str(self.root / "gitconfig"), "GIT_CONFIG_NOSYSTEM": "1"}

    def tearDown(self):
        self.tmp.cleanup()

    def inventory(self, *extra, env=None):
        e = dict(self.env)
        if env:
            e.update(env)
        return run([HERE / "cred_inventory.py", "--root", self.root / "repo", "--home", self.home,
                    *extra], env=e)

    def test_three_file_rows_and_no_canary(self):
        code, out, err = self.inventory("--stores", "files")
        self.assertNoCanary(out, err)
        self.assertEqual(code, 1, err)
        doc = json.loads(out)
        targets = sorted(r["target"] for r in doc["rows"] if r["plaintext_risk"])
        self.assertEqual(targets, ["Authorization", "GH_TOKEN", "OPENAI_API_KEY", "TRACKER_TOKEN"])
        ref = [r for r in doc["rows"] if r["target"] == "OP_REF"]
        self.assertEqual(ref[0]["kind"], "reference")
        self.assertFalse(ref[0]["plaintext_risk"])
        self.assertFalse(any(r["target"] in ("LOG_LEVEL", "MAX_THINKING") for r in doc["rows"]))
        mcp = [r for r in doc["rows"] if r["target"] == "TRACKER_TOKEN"][0]
        self.assertIn("tracker", mcp["consumer"])
        self.assertEqual(mcp["prefix_class"], "github-fine-grained-pat")
        self.assertEqual(len(mcp["fingerprint"]), 12)

    def in_process(self):
        inv = cred_inventory.Inventory("s")
        cred_inventory.scan_files(inv, [self.root / "repo"], 6)
        return inv

    def test_a_linked_key_file_is_not_read_and_said_so(self):
        with unittest.mock.patch.object(kw_common, "is_link", lambda p: Path(p).name in (".env", "notes.txt")):
            inv = self.in_process()
        self.assertEqual([(Path(r["file"]).name, r["reason"]) for r in inv.not_read],
                         [(".env", "a link; links are not followed")])
        self.assertFalse([r for r in inv.rows if r["location"].endswith(".env")])

    def test_a_folder_that_cannot_be_listed_is_never_clean(self):
        real = os.scandir

        def locked(p):
            if Path(p).name == ".claude":
                raise PermissionError(13, "no", str(p))
            return real(p)
        with unittest.mock.patch.object(os, "scandir", locked):
            inv = self.in_process()
        self.assertEqual([r["reason"] for r in inv.not_read], ["folder unreadable (PermissionError)"])

    def test_same_value_in_two_places_is_linked(self):
        (self.root / "repo" / "sub").mkdir()
        (self.root / "repo" / "sub" / ".env.local").write_text(f"OTHER_TOKEN={GH}\n", encoding="utf-8")
        code, out, err = self.inventory("--stores", "files")
        self.assertNoCanary(out, err)
        rows = [r for r in json.loads(out)["rows"] if r["target"] in ("GH_TOKEN", "OTHER_TOKEN")]
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["fingerprint"], rows[1]["fingerprint"])
        self.assertTrue(all(len(r["seen_at"]) == 1 for r in rows))

    def test_unparseable_json_with_canary_is_not_read_and_not_echoed(self):
        (self.root / "repo" / ".mcp.json").write_text('{"mcpServers": {"x": {"env": {"K": "' + GH + '"',
                                                       encoding="utf-8")
        code, out, err = self.inventory("--stores", "files")
        self.assertNoCanary(out, err)
        doc = json.loads(out)
        self.assertTrue(any(n["file"].endswith(".mcp.json") for n in doc["not_read"]))

    def only(self, name, data):
        """One file in an otherwise empty repo; returns (exit code, report, all text)."""
        bare = self.root / "bare"
        bare.mkdir(exist_ok=True)
        (bare / name).write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        code, out, err = run([HERE / "cred_inventory.py", "--root", bare, "--home", self.home,
                              "--stores", "files"], env=self.env)
        self.assertNoCanary(out, err)
        return code, json.loads(out)

    def server(self, **spec):
        code, doc = self.only(".mcp.json", json.dumps({"mcpServers": {"tracker": spec}}))
        return code, [(r["target"], r["kind"]) for r in doc["rows"]], doc

    def test_an_unread_file_is_never_a_clean_exit(self):
        code, doc = self.only(".mcp.json", '{"mcpServers": {"x": {"env": {"K": "' + GH + '"')
        self.assertEqual((doc["rows"], len(doc["not_read"]), code), ([], 1, 3))
        code, doc = self.only(".mcp.json", '{"mcpServers": {}}')
        self.assertEqual((doc["not_read"], code), ([], 0))

    def tool(self, rel, text):
        """One file of an AI tool in an otherwise empty folder; returns (exit code, targets, report)."""
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / rel
            path.parent.mkdir(parents=True)
            path.write_text(text, encoding="utf-8")
            code, out, err = run([HERE / "cred_inventory.py", "--root", td, "--home", self.home, "--stores", "files"],
                                 env=self.env)
        self.assertNoCanary(out, err)
        doc = json.loads(out)
        return code, sorted(r["target"] for r in doc["rows"] if r["plaintext_risk"]), doc

    def test_sign_in_and_config_files_of_other_ai_tools(self):
        tokens = json.dumps({"auth_mode": "chatgpt", "tokens": {"access_token": GENERIC, "token_type": "Bearer"}})
        toml = ('model = "x"\npreferred_auth_method = "apikey"\n[mcp_servers.tracker]\ncommand = "npx"\n'
                'args = ["--api-key", "%s"]\nbearer_token_env_var = "TRACKER_TOKEN_NAME"\n' % GENERIC)
        for rel, text, want in ((".codex/auth.json", tokens, ["access_token"]),
                                (".codex/config.toml", toml, ["api-key"]),
                                (".gemini/oauth_creds.json", json.dumps({"refresh_token": GENERIC}), ["refresh_token"]),
                                (".gemini/settings.json", json.dumps({"mcpServers": {"t": {"env": {"T_TOKEN": GH}}}}),
                                 ["T_TOKEN"]),
                                (".grok/config.json", json.dumps({"apiKey": GENERIC}), ["apiKey"]),
                                (".claude/.credentials.json", json.dumps({"o": {"accessToken": GENERIC}}), ["accessToken"])):
            with self.subTest(file=rel):
                code, targets, _ = self.tool(rel, text)
                self.assertEqual((code, targets), (1, want))

    def test_an_ai_tool_file_it_cannot_judge_is_never_clean(self):
        for rel, text in ((".codex/auth.db", "x"), (".grok/credentials", GENERIC), (".codex/config.toml", "not = = toml"),
                          (".gemini/oauth_creds.json", "{")):
            with self.subTest(file=rel):
                code, targets, doc = self.tool(rel, text)
                self.assertEqual((code, targets, len(doc["not_read"])), (3, [], 1))

    def test_an_ai_tool_folder_without_a_secret_is_clean(self):
        for rel, text in ((".codex/config.toml", 'model = "x"\n[mcp_servers.a]\ncommand = "npx"\nargs = ["-y", "a"]\n'),
                          (".agents/skills/a/SKILL.md", "text"), (".codex/skills/a/data.json", "{")):
            with self.subTest(file=rel):
                self.assertEqual(self.tool(rel, text)[:2], (0, []))

    def test_token_in_server_args(self):
        for args in (["--api-key", GENERIC], ["--api-key=" + GENERIC], ["-e", "GH_TOKEN=" + GENERIC],
                     ["--header", "Authorization: Bearer " + GENERIC], ["--header", "X-Api-Key: " + GENERIC],
                     ["serve", GH], ["https://mcp.example.test/sse?api_key=" + GENERIC]):
            with self.subTest(form=args[0].split("=")[0]):
                code, rows, doc = self.server(command="npx", args=args)
                self.assertEqual((len(rows), code), (1, 1), rows)
                self.assertEqual(rows[0][1], "plaintext")
                self.assertEqual(doc["rows"][0]["fingerprint"],
                                 kw_common.fingerprint(GH if GH in args else GENERIC, "fixture-salt"))

    def test_token_in_a_server_url_or_key_header(self):
        for spec in ({"url": "https://mcp.example.test/sse?token=" + GENERIC},
                     {"url": "https://someone:" + GENERIC + "@mcp.example.test/"},
                     {"url": "https://mcp.example.test", "headers": {"X-Api-Key": GENERIC}}):
            with self.subTest(form=sorted(spec)):
                code, rows, _ = self.server(**spec)
                self.assertEqual((len(rows), code), (1, 1), rows)

    def test_ordinary_server_words_give_no_row(self):
        code, rows, _ = self.server(
            command="npx", url="https://mcp.example.test/sse?page=2",
            args=["-y", "@scope/risk-management-service-name", "--auth-type", "oauth", "--no-auth",
                  "server.js", "--token-file", "a/b.txt", "--author", "x", "--port=8080",
                  "http://localhost:8080/path"])
        self.assertEqual((rows, code), ([], 0))
        code, rows, _ = self.server(command="npx", args=["--api-key", "${TRACKER_KEY}"])
        self.assertEqual((rows, code), ([("api-key", "reference")], 0))

    def test_env_value_with_a_secret_inside(self):
        stripe = "sk" + "_live_" + "CANARYq7q7q7q7q7q7q7"
        for line, value in (("DATABASE_URL=postgres://app:" + GENERIC + "@db.example.test/x", GENERIC),
                            ("STRIPE_SK=" + stripe, stripe), ("PAY=" + stripe, stripe),
                            ("HOOK=https://h.example.test/?sig=" + GENERIC, GENERIC)):
            with self.subTest(line=line.split("=")[0]):
                code, doc = self.only(".env", line + "\n")
                self.assertEqual((len(doc["rows"]), code), (1, 1), doc)
                self.assertEqual(doc["rows"][0]["fingerprint"], kw_common.fingerprint(value, "fixture-salt"))
        code, doc = self.only(".env", "BASE_URL=https://example.test/a?page=2\nTASK=risk-management-service-one\n")
        self.assertEqual((doc["rows"], code), ([], 0))

    def test_env_file_encodings(self):
        text = "GH_TOKEN=" + GH + "\n"
        for name, data in (("utf-16-le", b"\xff\xfe" + text.encode("utf-16-le")),
                           ("utf-16-be", b"\xfe\xff" + text.encode("utf-16-be")),
                           ("utf-8 with a mark", b"\xef\xbb\xbf" + text.encode())):
            with self.subTest(encoding=name):
                code, doc = self.only(".env", data)
                self.assertEqual(([r["target"] for r in doc["rows"]], code), (["GH_TOKEN"], 1))
        code, doc = self.only(".env", text.encode("utf-16-le"))
        self.assertEqual((len(doc["not_read"]), code), (1, 3))

    def test_process_env_store(self):
        code, out, err = self.inventory("--stores", "env", env={"KW_FIXTURE_API_KEY": GENERIC})
        self.assertNoCanary(out, err)
        rows = [r for r in json.loads(out)["rows"] if r["target"] == "KW_FIXTURE_API_KEY"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["store"], "process-env")

    def test_gh_plaintext_hosts_file(self):
        cfg = self.root / "ghcfg"
        cfg.mkdir()
        (cfg / "hosts.yml").write_text(f"github.com:\n    oauth_token: {GH}\n    user: someone\n",
                                       encoding="utf-8")
        code, out, err = self.inventory("--stores", "gh")
        self.assertNoCanary(out, err)
        rows = json.loads(out)["rows"]
        self.assertEqual(rows[0]["store"], "gh")
        self.assertTrue(rows[0]["plaintext_risk"])
        self.assertNotIn("someone", out)

    def test_gh_keyring_is_not_a_finding(self):
        cfg = self.root / "ghcfg"
        cfg.mkdir()
        (cfg / "hosts.yml").write_text("github.com:\n    user: someone\n    git_protocol: https\n",
                                       encoding="utf-8")
        code, out, err = self.inventory("--stores", "gh")
        self.assertEqual(code, 0, err)
        rows = json.loads(out)["rows"]
        self.assertEqual(rows[0]["kind"], "keyring (value not read)")

    def test_gcm_store_helper_and_git_credentials(self):
        (self.root / "gitconfig").write_text("[credential]\n\thelper = store\n", encoding="utf-8")
        (self.home / ".git-credentials").write_text(f"https://someone:{GH}@github.com\n", encoding="utf-8")
        code, out, err = self.inventory("--stores", "gcm")
        self.assertNoCanary(out, err)
        self.assertNotIn("someone", out)
        doc = json.loads(out)
        if doc["stores"]["gcm"] != "RUN":
            self.skipTest("git not on PATH: " + doc["stores"]["gcm"])
        self.assertEqual(code, 1)
        self.assertTrue(any(r["target"] == "https://github.com" and r["plaintext_risk"] for r in doc["rows"]))
        self.assertTrue(any(r["target"] == "credential.helper" and r["plaintext_risk"] for r in doc["rows"]))

    def test_wincred_from_captured_listing(self):
        listing = self.root / "cmdkey.txt"
        listing.write_text("\nCurrently stored credentials:\n\n    Target: LegacyGeneric:target=git:https://someone@github.com\n"
                           "    Type: Generic \n    User: someone\n    Local machine persistence\n\n"
                           "    Target: Domain:target=fileserver\n    Type: Domain Password\n    User: someone\n",
                           encoding="utf-8")
        code, out, err = self.inventory("--stores", "wincred", "--cmdkey-file", listing)
        self.assertNotIn("someone", out)
        rows = json.loads(out)["rows"]
        self.assertEqual(len(rows), 2)
        self.assertIsNone(rows[0]["fingerprint"])
        self.assertTrue(rows[0]["user_present"])

    def test_not_run_store_is_never_clean(self):
        code, out, err = self.inventory("--stores", "wincred", "--cmdkey-file", self.root / "missing.txt")
        doc = json.loads(out)
        self.assertTrue(doc["stores"]["wincred"].startswith("NOT-RUN"))
        self.assertEqual(code, 3)

    def test_crash_does_not_echo_the_value(self):
        def boom(value, salt):
            raise RuntimeError("could not hash " + value)
        orig = kw_common.fingerprint
        kw_common.fingerprint = boom
        cred_inventory.kw_common.fingerprint = boom
        out, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
                    unittest.mock.patch.dict(os.environ, self.env):
                code = cred_inventory.safe_main(["--root", str(self.root / "repo"), "--home", str(self.home),
                                                 "--stores", "files"])
        finally:
            kw_common.fingerprint = orig
            cred_inventory.kw_common.fingerprint = orig
        self.assertEqual(code, 4)
        self.assertNoCanary(out.getvalue(), err.getvalue())
        self.assertIn("RuntimeError", err.getvalue())


# ------------------------------------------------------------------- docker
class DockerStoreTests(CanaryMixin, unittest.TestCase):
    """Docker's config.json and its credential helper: server names and fingerprints only."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cfg = self.root / "dockercfg"
        self.cfg.mkdir()
        self.env = {"SHIELD_SALT": "fixture-salt", "DOCKER_CONFIG": str(self.cfg)}

    def tearDown(self):
        self.tmp.cleanup()

    def write_config(self, doc):
        (self.cfg / "config.json").write_text(json.dumps(doc), encoding="utf-8")

    def inventory(self, *extra, env=None):
        e = dict(self.env)
        if env:
            e.update(env)
        return run([HERE / "cred_inventory.py", "--home", self.root, "--stores", "docker", *extra], env=e)

    def test_inline_auth_is_plaintext_and_never_echoed(self):
        import base64
        blob = base64.b64encode(("someone:" + GH).encode()).decode()
        self.write_config({"auths": {"https://someone@registry.example.test": {"auth": blob},
                                     "ghcr.example.test": {"identitytoken": SK}}})
        code, out, err = self.inventory()
        self.assertNoCanary(out, err)
        self.assertNotIn(blob, out + err)
        self.assertNotIn("someone", out + err)
        self.assertEqual(code, 1, err)
        doc = json.loads(out)
        self.assertEqual(doc["stores"]["docker"], "RUN")
        risky = sorted(r["target"] for r in doc["rows"] if r["plaintext_risk"])
        self.assertEqual(risky, ["ghcr.example.test", "https://registry.example.test"])
        self.assertTrue(all(len(r["fingerprint"]) == 12 for r in doc["rows"] if r["plaintext_risk"]))

    def test_helpers_are_not_findings(self):
        self.write_config({"credsStore": "desktop", "credHelpers": {"gcr.example.test": "gcloud"},
                           "auths": {"https://index.docker.io/v1/": {}}})
        code, out, err = self.inventory()
        self.assertEqual(code, 0, err)
        rows = json.loads(out)["rows"]
        kinds = {r["target"]: r["kind"] for r in rows}
        self.assertEqual(kinds["credsStore"], "helper desktop")
        self.assertEqual(kinds["gcr.example.test"], "helper gcloud")
        self.assertEqual(kinds["https://index.docker.io/v1/"], "in helper desktop (value not read)")
        self.assertTrue(all(r["fingerprint"] is None for r in rows))

    def test_no_store_and_empty_auths_names_the_plaintext_default(self):
        self.write_config({"auths": {}})
        code, out, err = self.inventory()
        rows = json.loads(out)["rows"]
        self.assertEqual(rows[0]["target"], "credsStore")
        self.assertEqual(rows[0]["kind"], "helper none set")
        self.assertEqual(code, 0, err)

    def test_saved_helper_listing_keeps_server_names_only(self):
        self.write_config({"credsStore": "desktop"})
        listing = self.root / "docker-list.json"
        listing.write_text(json.dumps({"https://index.docker.io/v1/": "someone",
                                       "https://someone@registry.example.test": "someone"}),
                           encoding="utf-8")
        code, out, err = self.inventory("--docker-list-file", listing)
        self.assertNotIn("someone", out + err)
        rows = [r for r in json.loads(out)["rows"] if r["location"] == "docker-credential-desktop list"]
        self.assertEqual(sorted(r["target"] for r in rows),
                         ["https://index.docker.io/v1/", "https://registry.example.test"])
        self.assertTrue(all(r["user_present"] and r["fingerprint"] is None for r in rows))

    def test_unparseable_config_and_listing_are_not_echoed(self):
        (self.cfg / "config.json").write_text('{"auths": {"r": {"auth": "' + GH + '"', encoding="utf-8")
        listing = self.root / "bad-list.json"
        listing.write_text('{"' + GH, encoding="utf-8")
        code, out, err = self.inventory("--docker-list-file", listing)
        self.assertNoCanary(out, err)
        doc = json.loads(out)
        self.assertTrue(any(n["file"].endswith("config.json") for n in doc["not_read"]))
        self.assertTrue(doc["stores"]["docker"].startswith("NOT-RUN"))
        self.assertEqual(code, 3)

    def test_missing_config_is_not_run(self):
        code, out, err = self.inventory(env={"DOCKER_CONFIG": str(self.root / "missing")})
        self.assertTrue(json.loads(out)["stores"]["docker"].startswith("NOT-RUN"))
        self.assertEqual(code, 3)

    def test_live_listing_runs_list_and_nothing_else(self):
        self.write_config({"credsStore": "fixture"})
        calls = []

        def fake_run(argv, **kw):
            calls.append(list(argv))
            return subprocess.CompletedProcess(argv, 0, json.dumps({"registry.example.test": "someone"}), "")

        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
                unittest.mock.patch.dict(os.environ, self.env), \
                unittest.mock.patch.object(cred_inventory.shutil, "which",
                                           side_effect=lambda n: "fake/" + n if n.startswith("docker-credential-") else None), \
                unittest.mock.patch.object(cred_inventory.subprocess, "run", side_effect=fake_run):
            code = cred_inventory.main(["--home", str(self.root), "--stores", "docker", "--docker-list"])
        self.assertEqual(calls, [["fake/docker-credential-fixture", "list"]])
        self.assertNotIn("someone", out.getvalue() + err.getvalue())
        self.assertEqual(code, 0)
        self.assertIn("registry.example.test", out.getvalue())

    def test_live_listing_is_opt_in(self):
        self.write_config({"credsStore": "fixture"})
        with unittest.mock.patch.dict(os.environ, self.env), \
                unittest.mock.patch.object(cred_inventory.subprocess, "run",
                                           side_effect=AssertionError("ran a helper")), \
                contextlib.redirect_stdout(io.StringIO()):
            code = cred_inventory.main(["--home", str(self.root), "--stores", "docker"])
        self.assertEqual(code, 0)


# ---------------------------------------------------------------- preflight
class PreflightCheckTests(CanaryMixin, unittest.TestCase):
    def check(self, command):
        code, out, err = run([HERE / "preflight.py", "check", "--command", command])
        self.assertNoCanary(out, err)
        return code, json.loads(out)

    def rules(self, command):
        return {f["rule"] for f in self.check(command)[1]["findings"]}

    def hits(self, command):
        doc = preflight.check(command, "s")
        self.assertNoCanary(json.dumps(doc))
        return {f["rule"] for f in doc["findings"]}

    def test_curl_verbose_with_auth_header(self):
        code, doc = self.check('curl -v -H "Authorization: Bearer $GH_TOKEN" https://api.github.com/user')
        self.assertEqual(code, 1)
        self.assertIn("curl-verbose-auth", {f["rule"] for f in doc["findings"]})
        self.assertTrue(all(f["safe_rewrite"] for f in doc["findings"]))

    def test_echoing_shapes(self):
        self.assertIn("git-credential-fill", self.rules("printf 'host=github.com\\n' | git credential fill"))
        self.assertIn("gh-auth-token", self.rules("gh auth token"))
        self.assertIn("gh-show-token", self.rules("gh auth status --show-token"))
        self.assertIn("echo-secret-var", self.rules("echo $OPENAI_API_KEY"))
        self.assertIn("echo-secret-var", self.rules("Write-Output $env:GH_TOKEN"))
        self.assertIn("env-dump", self.rules("printenv"))
        self.assertIn("read-secret-file", self.rules("cat .env"))
        self.assertIn("read-secret-file", self.rules("Get-Content $HOME/.git-credentials"))

    def test_vault_reads_that_print(self):
        self.assertIn("vault-read-prints", self.rules("op read op://vault/item/credential"))
        self.assertIn("vault-read-prints", self.rules("op item get Example --reveal"))
        self.assertIn("vault-read-prints", self.rules("bw get password example"))
        self.assertNotIn("vault-read-prints", self.rules("op run --env-file .env.tpl -- npm test"))
        self.assertIn("vault-read-prints", self.rules("op run --no-masking --env-file .env.tpl -- npm test"))

    def test_script_with_secret_var_needs_masked_run(self):
        self.assertIn("unknown-failure-path", self.rules("python verify_key.py --key $OPENAI_API_KEY"))

    def test_literal_secret_is_fingerprinted_not_echoed(self):
        code, doc = self.check(f"curl -H 'Authorization: token {GH}' https://api.github.com/user")
        self.assertIn("literal-secret", {f["rule"] for f in doc["findings"]})
        self.assertEqual(doc["literal_secrets"][0]["prefix_class"], "github-classic-pat")

    def test_safe_command(self):
        code, doc = self.check("git status")
        self.assertEqual(code, 0)
        self.assertEqual(doc["verdict"], "NO-KNOWN-SHAPE")

    def test_printenv_of_a_secret_name(self):
        self.assertIn("echo-secret-var", self.hits("printenv GH_TOKEN"))
        self.assertIn("echo-secret-var", self.hits("$env:GH_TOKEN"))
        self.assertEqual(self.hits("printenv PATH"), set())

    def test_search_verbs_on_a_secret_file(self):
        for command in (
                "grep TOKEN .env", "sed -n 1,20p .env", "awk 1 .env", "rg KEY .env",
                "git grep -h KEY -- .env.local", "cut -d= -f2 .env", "cut -d= -f2 < .env",
                "findstr /i token .env", 'findstr /c:"api key" .env', "jq . .mcp.json",
                "Select-String TOKEN .env", "Select-String -Path .env -Pattern TOKEN",
                "sls -Pattern KEY -Path .env", "grep -e TOKEN .env", "grep -A 3 TOKEN .env",
                "rg KEY -g .env", "grep TOKEN .env*", "cat x.txt; grep KEY app/.env|sort",
                'bash -c "grep TOKEN .env"', 'echo "$(grep TOKEN .env)"',
                "grep key ~/.aws/credentials", "cat .env;ls"):
            with self.subTest(command=command):
                self.assertIn("read-secret-file", self.hits(command))

    def test_search_verbs_leave_ordinary_searches_alone(self):
        for command in (
                "grep credentials README.md", "rg credentials src", "jq '.data.key' x.json",
                "grep -rn .env src", "grep '\\.env' .gitignore", "rg -e .env docs",
                "grep -q TOKEN .env", "grep -c TOKEN .env", "rg -l KEY .env",
                "jq '.mcpServers | keys' .mcp.json", "sed -i 's/a/b/' .env",
                "grep TOKEN .env.example", "awk '{print $1}' notes.txt", "grep x src > .env",
                "grep credentials credentials"):
            with self.subTest(command=command):
                self.assertNotIn("read-secret-file", self.hits(command))
        self.assertIn("read-secret-file", self.hits("cat credentials"))

    def test_claude_and_docker_config_files(self):
        for name in (".mcp.json", ".claude/settings.json", ".claude\\settings.local.json",
                     "~/.claude" + ".json", "~/.docker/" + "config.json"):
            with self.subTest(name=name):
                self.assertIn("read-secret-file", self.hits("cat " + name))
        self.assertEqual(self.hits("cat tsconfig.json"), set())
        self.assertEqual(self.hits("cat app/config.json"), set())

    def test_sign_in_and_config_files_of_other_ai_tools(self):
        for name in ("~/.codex/auth.json", ".codex\\config.toml", "~/.gemini/oauth_creds.json", ".gemini/settings.json",
                     "~/.gemini/tool/mcp_config.json", "~/.grok/config.json", "oauth_creds.json",
                     "~/.claude/.credentials.json"):
            with self.subTest(name=name):
                self.assertIn("read-secret-file", self.hits("cat " + name))
                self.assertIn("read-secret-file", self.hits("jq . " + name))
        self.assertEqual(self.hits("cat .codex/skills/a/SKILL.md"), set())
        self.assertEqual(self.hits("cat .gemini/GEMINI.md"), set())

    def test_environment_reads_in_a_script(self):
        for command in (
                "python -c \"import os; print(os.environ['X_TOKEN'])\"",
                "python -c \"import os; print(os.environ.get('X_TOKEN'))\"",
                "python -c \"import os; print(os.getenv('X_TOKEN'))\"",
                "python -c \"import os; print(dict(os.environ))\"",
                'node -e "console.log(process.env.X_TOKEN)"',
                'node -e "console.log(process.env)"',
                "pwsh -c \"[Environment]::GetEnvironmentVariable('X_TOKEN')\"",
                "[Environment]::GetEnvironmentVariables()"):
            with self.subTest(command=command):
                self.assertIn("env-read-in-script", self.hits(command))

    def test_environment_reads_that_print_no_value(self):
        for command in (
                "python -c \"import os;print(bool(os.environ.get('GH_TOKEN')))\"",
                'python -c "import os;print(sorted(os.environ))"',
                "python -c \"import os;print('GH_TOKEN' in os.environ)\"",
                "python -c \"import os;print(os.environ['PATH'])\"",
                'node -e "console.log(!!process.env.X_TOKEN)"',
                'node -e "console.log(process.env.NODE_ENV)"'):
            with self.subTest(command=command):
                self.assertEqual(self.hits(command), set())

    def test_environment_values_behind_a_names_only_word(self):
        for command in (
                'python -c "import os;print(list(os.environ.values()))"',
                'python -c "import os;print(sorted(os.environ.items()))"',
                "python -c \"import os;print(list(os.environ['X_TOKEN']))\"",
                "python -c \"import os;print(sorted(os.environ.get('X_TOKEN')))\"",
                'python -c "import os;[print(k,v) for k,v in os.environ.items()]"',
                'python -c "import os;print([v for v in os.environ.values()])"',
                "python -c \"import os;env = os.environ['X_TOKEN'];print(env)\"",
                'node -e "console.log({env: process.env})"',
                'node -e "console.log(JSON.stringify({env: process.env}))"',
                "python -c \"from os import environ; print(environ['X_TOKEN'])\"",
                'python -c "from os import environ; print(dict(environ))"',
                "python -c \"from os import path, environ as e; print(e['X_TOKEN'])\"",
                "python -c \"from os import getenv; print(getenv('X_TOKEN'))\"",
                "python -c \"import os as o; print(o.environ['X_TOKEN'])\""):
            with self.subTest(command=command):
                self.assertIn("env-read-in-script", self.hits(command))
        for command in (
                'python -c "import os;print(sorted(os.environ.keys()))"',
                'python -c "import os;print(list(os.environ), len(os.environ))"',
                'python -c "import os;print([k for k in os.environ])"',
                'python -c "from os import environ; print(sorted(environ))"',
                "python -c \"from os import environ; print(bool(environ.get('X_TOKEN')))\"",
                'python -c "environ = 3; print(environ)"',
                'node -e "console.log(Object.keys(process.env))"',
                "node -e \"require('child_process').spawn('make', [], {env: process.env})\"",
                "python -c \"import os, subprocess;subprocess.run(['make'], env=os.environ)\"",
                "python -c \"import os, subprocess;env = os.environ.copy();subprocess.run(['make'], env=env)\""):
            with self.subTest(command=command):
                self.assertEqual(self.hits(command), set())

    def test_a_code_search_for_an_environment_read(self):
        for command in (
                'grep -rn "os.environ" src', "grep -rn 'process.env' src", 'rg "os\\.environ" src/app.py | head',
                "git grep -n os.getenv", "cd app && rg process.env.X_TOKEN", 'rg --type py "os.environ"'):
            with self.subTest(command=command):
                self.assertEqual(self.hits(command), set())
        read = "python -c 'import os; print(os.environ)'"
        for command in (
                'grep -rn "os.environ" src; ' + read, "rg -e x f | " + read, 'grep x "$(' + read + ')"',
                "grep x (" + read + ")", 'git grep -O"' + read + '" x', 'rg --pre "' + read + '" x',
                "grep -h os.environ x.txt | python", "grep x f # don't\n" + read + " # don't",
                'python -c "import os; rg = os.environ; print(rg)"',
                "python - <<END\nimport os\nrg = os.environ\nprint(rg)\nEND"):
            with self.subTest(command=command):
                self.assertIn("env-read-in-script", self.hits(command))

    def test_cloud_commands_that_print(self):
        for command in (
                "gcloud auth print-access-token", "gcloud auth application-default print-access-token",
                "az account get-access-token", "aws configure export-credentials",
                "kubectl get secret x -o yaml", "kubectl -n a get secrets x -ojson"):
            with self.subTest(command=command):
                self.assertIn("cloud-token-print", self.hits(command))
        for command in ("kubectl get secret", "kubectl get secret x -o name", "gcloud auth list",
                        "aws configure list"):
            with self.subTest(command=command):
                self.assertEqual(self.hits(command), set())

    def assertRule(self, rule, flagged, quiet):
        for command in flagged:
            with self.subTest(command=command):
                self.assertIn(rule, self.hits(command))
        for command in quiet:
            with self.subTest(command=command):
                self.assertEqual(self.hits(command), set())

    def test_kubectl_output_with_an_equals_sign(self):
        self.assertRule("cloud-token-print", ("kubectl get secret x -o=yaml", "kubectl get secrets -o='json'"),
                        ("kubectl get secret", "kubectl get secret x -o=name"))

    def test_printenv_of_any_secret_name(self):
        self.assertRule("echo-secret-var", ("printenv GITHUB_PAT", "printenv PATH DB_CONN_STR", "printenv -0 X_SK"),
                        ("printenv PATH", "printenv -0 PATH HOME", "man printenv"))

    def test_git_shows_the_lines_of_a_secret_file(self):
        self.assertRule("read-secret-file",
                        ("git diff -- .env", "git diff .env", "git -C app diff HEAD~1 -- .env.local", "git log -p -- .env",
                         "git log --patch .env", "git show HEAD:.env", "git show main:.env", "git show main -- app/.env",
                         "git log -5 -u -- .env", "git --no-pager diff main -- .env.local", "git diff --stat -p .env",
                         "git log -L 1,5:.env", "bash -c 'git diff .env'"),
                        ("git diff -- src/env.py", "git log -- .env", "git log --oneline .env", "git diff --stat -- .env",
                         "git diff --name-only .env", "git show main:app.py > .env", "git log -p -- .env.example", "git show HEAD", "git diff"))

    def test_more_verbs_that_print_a_secret_file(self):
        self.assertRule("read-secret-file",
                        ("sort .env", "tac .env", "base64 .env", "base64 -w 0 .env", "od -c .env", "uniq .env",
                         "sort -k 2 .env", "uniq --count .env", "od -A x -t x1 app/.env"),
                        ("sort names.txt", "sort -o .env names.txt", "sort --output .env names.txt", "base64 logo.png", "uniq words.txt", "sort .env.example",
                         "od -c data.bin"))

    def test_find_that_prints_a_secret_file(self):
        self.assertRule("read-secret-file",
                        ("find . -name .env -exec cat {} +", "find . -name '.env*' -exec cat {} \\;",
                         "find . -type f -iname '*.pem' -execdir head -5 {} \\;", "find . -name .env -exec grep KEY {} +",
                         "find . -name '*.env' -exec cat {} +", "find . -path '*/.env' -exec sh -c 'cat {}' \\;"),
                        ("find . -name .env", "find . -name .env -exec ls -l {} +", "find . -name '*.md' -exec cat {} +",
                         "find . -name .env -exec grep -l KEY {} +"))

    def test_cloud_secret_stores_that_print(self):
        self.assertRule("cloud-token-print",
                        ("aws secretsmanager get-secret-value --secret-id x",
                         "aws --region r secretsmanager batch-get-secret-value --secret-id-list x",
                         "aws ecr get-login-password", "aws ecr get-login-password --region r | cat",
                         "aws ecr get-login-password | tee p.txt | docker login -u AWS --password-stdin h",
                         "aws ecr get-login-password | docker login -u AWS --password-stdin h; aws ecr get-login-password",
                         "az keyvault secret show --name x --vault-name v", "heroku config", "heroku config -a app",
                         "heroku config:get X -a app",
                         "aws --debug ecr get-login-password | docker login -u AWS --password-stdin h"),
                        ("aws ecr get-login-password --region r | docker login --username AWS --password-stdin h",
                         "aws secretsmanager list-secrets", "aws secretsmanager describe-secret --secret-id x",
                         "az keyvault secret list --vault-name v", "heroku config:unset X", "heroku apps"))
        self.assertRule("vault-read-prints", ("vault kv get secret/app", "vault kv get -field=x secret/app"),
                        ("vault kv list secret", "vault kv metadata get secret/app", "vault status"))

    def test_opaque_literal_in_a_header_or_assignment(self):
        for command in (
                f"curl -s -H 'Authorization: Bearer {GENERIC}' https://api.example.com",
                f"curl -s -H 'X-Api-Key: {GENERIC}' https://api.example.com",
                f"$env:GH_TOKEN = '{GENERIC}'", f"export DEPLOY_TOKEN={GENERIC}"):
            with self.subTest(command=command.replace(GENERIC, "<value>")):
                self.assertIn("literal-secret", self.hits(command))
        for command in (
                'curl -s -H "Authorization: Bearer $GH_TOKEN" https://api.example.com',
                'curl -s -H "Authorization: Bearer YOUR_ACCESS_TOKEN_HERE" https://api.example.com',
                "curl -s -H 'Authorization: Bearer <token-from-step-2>' https://api.example.com",
                "export TOKEN_FILE=/run/secrets/deploy_token_2"):
            with self.subTest(command=command):
                self.assertNotIn("literal-secret", self.hits(command))

    def test_a_long_command_is_read_in_time(self):
        import time
        for shape in ("aws ecr describe-images\n", "aws secretsmanager describe-secret --secret-id x\n",
                      "aws ecr describe-images \\\n", "aws ecr ", "aws secretsmanager ", "aws --debug ", "aws ", "gcloud ",
                      "kubectl get secret ", "echo ", "echo $A_KEY_", "cat x", "print(", "curl -v -u ", "op inject ",
                      "gh auth status ", "GIT_X HTTPIE ", "$env:A_KEY", "find -name .env -exec ", "find -name .env ",
                      "-exec cat {} + ", "{env=os.environ", "[k for k in os.environ] ", "os as x ", "print(os.environ[a", "git -C a ",
                      "from os import environ as e\n", "bool(os.environ) "):
            for command in (shape * (30000 // len(shape)), "find -name .env " + shape * (30000 // len(shape))):
                start = time.monotonic()
                preflight.check(command, "s")
                self.assertLess(time.monotonic() - start, 3, shape)

    def test_words_far_apart_are_still_one_command(self):
        far = " --filter x" * 9000
        self.assertRule("cloud-token-print",
                        (f"aws ecr{far} get-login-password", f"aws secretsmanager{far} get-secret-value --secret-id x",
                         f"aws --debug{far} ecr get-login-password | docker login --password-stdin h",
                         f"kubectl get secret x{far} -o yaml", "aws ecr \\\n  get-login-password"),
                        (f"aws ecr{far} describe-images\ngit log", "aws ecr describe-images; echo get-login-password"))
        self.assertRule("curl-verbose-auth", (f"curl -v{far} -u a:b h",), ("curl -v h\ncurl -u a:b h",))
        self.assertRule("vault-read-prints", ("op inject -i a\nop inject -i a -o b", f"op item get x{far} --reveal"),
                        (f"op inject -i a{far} -o b",))

    def test_every_import_of_the_environment(self):
        self.assertRule("env-read-in-script",
                        ("python -c \"from os import path; from os import environ; print(environ['X_TOKEN'])\"",
                         "python -c \"from os import path\nfrom os import getenv as g; print(g('X_TOKEN'))\"",
                         "python -c \"from os import environ; from os import getenv; print(environ['X_TOKEN'])\""),
                        ("python -c \"from os import path; from os import environ; print(bool(environ.get('X_TOKEN')))\"",
                         "python -c \"from os import path; from os import sep; print(sep)\"",
                         "python -c \"from os import path; from os import environ; print(sorted(environ))\""))


class PreflightRunTests(CanaryMixin, unittest.TestCase):
    def masked(self, script, env):
        return run([HERE / "preflight.py", "run", "--", PY, "-c", script],
                   env=dict(env, SHIELD_SALT="fixture-salt"))

    def test_failing_command_output_is_masked(self):
        script = ("import os,sys; t=os.environ['KW_FIXTURE_TOKEN']; "
                  "sys.stderr.write('401 Unauthorized for token '+t+'\\n'); sys.exit(1)")
        code, out, err = self.masked(script, {"KW_FIXTURE_TOKEN": GENERIC})
        self.assertNoCanary(out, err)
        self.assertEqual(code, 1)
        self.assertIn("<masked", err)

    def test_traceback_repr_is_masked(self):
        script = ("import os; t=os.environ['KW_FIXTURE_API_KEY']; "
                  "raise RuntimeError(repr({'Authorization': 'Bearer '+t}))")
        code, out, err = self.masked(script, {"KW_FIXTURE_API_KEY": GENERIC})
        self.assertNoCanary(out, err)
        self.assertNotEqual(code, 0)
        self.assertIn("RuntimeError", err)

    def test_token_shape_not_in_env_is_masked(self):
        code, out, err = self.masked(f"print('leaked {GH}')", {})
        self.assertNoCanary(out, err)
        self.assertEqual(code, 0)

    def test_output_the_console_cannot_encode(self):
        code, out, err = self.masked("import sys; sys.stdout.buffer.write(b'ok \\xe2\\x9c\\x93 end')",
                                     {"PYTHONIOENCODING": "cp1252"})
        self.assertNotIn("CRASH", err)
        self.assertEqual(code, 0)
        self.assertIn("ok \\u2713 end", out)

    def test_missing_program_is_not_run(self):
        code, out, err = run([HERE / "preflight.py", "run", "--", "kw-no-such-program-xyz"])
        self.assertEqual(code, 3)


# --------------------------------------------------------------- scope check
FAKE_GH = r'''
import sys
mode = sys.argv[1]
token = sys.argv[2]
if mode == "ok-classic":
    print("HTTP/2.0 200 OK")
    print("X-Oauth-Scopes: repo, admin:org, delete_repo")
    print("X-Accepted-Oauth-Scopes: ")
    print("X-Debug-Echo: " + token)
    print("")
    print('{"login": "someone", "token": "' + token + '"}')
    sys.exit(0)
if mode == "ok-fine":
    print("HTTP/2.0 200 OK")
    print("Github-Authentication-Token-Expiration: 2027-01-01 00:00:00 UTC")
    print("X-Accepted-Github-Permissions: metadata=read")
    print("")
    print('{"login": "someone"}')
    sys.exit(0)
sys.stderr.write("gh: Bad credentials (HTTP 401) for " + token + "\n")
sys.exit(1)
'''


class ScopeCheckTests(CanaryMixin, unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fake = Path(self.tmp.name) / "fake_gh.py"
        self.fake.write_text(FAKE_GH, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def scope(self, mode):
        code, out, err = run([HERE / "scope_check.py", "--gh", f"{PY}|{self.fake}|{mode}|{GH}"])
        self.assertNoCanary(out, err)
        self.assertNotIn("someone", out + err)
        return code, out, err

    def test_classic_scopes_reported_and_flagged(self):
        code, out, err = self.scope("ok-classic")
        doc = json.loads(out)
        self.assertEqual(doc["token_kind"], "classic")
        self.assertEqual(doc["scopes"], ["repo", "admin:org", "delete_repo"])
        self.assertIn("delete_repo", doc["broad_scopes"])
        self.assertEqual(code, 1)

    def test_fine_grained_detected(self):
        code, out, err = self.scope("ok-fine")
        doc = json.loads(out)
        self.assertEqual(doc["token_kind"], "fine-grained")
        self.assertEqual(code, 0)

    def test_failure_is_masked(self):
        code, out, err = self.scope("fail")
        doc = json.loads(out)
        self.assertEqual(doc["status"], "FAILED")
        self.assertEqual(code, 3)


import unittest.mock  # noqa: E402  (used in InventoryTests)

if __name__ == "__main__":
    unittest.main()
