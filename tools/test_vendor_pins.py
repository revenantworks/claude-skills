"""Vendored code stays byte for byte what was vetted.

shroud carries @noble/hashes 2.4.0 (npm integrity in mods/shroud/SOURCES.md). The only change to
upstream is one `// @ts-nocheck` first line on each .ts file, so the plugin validator's strict
type check passes. Any other edit, a file added or dropped, or a SOURCES line that no longer
names a hash fails here.
"""
import hashlib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOBLE = ROOT / "mods" / "shroud" / "hooks" / "vendor" / "noble-hashes"
SOURCES = ROOT / "mods" / "shroud" / "SOURCES.md"
INTEGRITY = "sha512-X5XaVWZIBCT7HHZGm5I7ZQXDwLG+bGXuSrMQAW+7Zvl87h1kmc1ZB1VSRJcpUfoUrGQp4Fkoxm5kZ+Ms+aW+eA=="
HEADER = b"// @ts-nocheck\n"
# name: (upstream sha256, sha256 as vendored); LICENSE is unchanged.
PINS = {
    "hmac.ts": ("74a1ac9f74e3cb97076665c6deada914c3b8e3d645fc65e7e64b71b6d43728fe",
                "31148d20ffb78dfa8f19ed05710c8180390208d012408008a510d4bfa651ea51"),
    "sha2.ts": ("27447d36015d30a97dbe68a08978af65094208ba6f093d9197785105d95c20bc",
                "4b043b9c602ab86d354835dfbe91474a39c496cbf436ffda73a428738a042f96"),
    "_md.ts": ("d469c5ca7f638b0ec14df23acd9e631f7f04592bfb8cdd7a13918f178ebeb19d",
               "80f604e7f76eb49725ce907a2972fdce79ef5f7dd6a832c652210619edf9f960"),
    "_u64.ts": ("3dd3e0a061dfedf2fd3a0c622e746b2927c141dcde8045e5f7cbc5df0b758a74",
                "66cc0d059fcbb9620bb0b0882e81ceba716776f7aa15beef89446891e995ad90"),
    "utils.ts": ("df2e7c132fb6c451c792dd32dc8a7643de449bcb7782f50fd23664696fbc5962",
                 "66059d8d0233c9f9498223d374a13641d9002dc3331cdc574708326a1970fcb7"),
    "LICENSE": ("4f221aee6e072336700c408c68ab3b96a3fc09f6aebe6f48f1bd99e5ef13faec",
                "4f221aee6e072336700c408c68ab3b96a3fc09f6aebe6f48f1bd99e5ef13faec"),
}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class VendorPins(unittest.TestCase):
    def test_noble_hashes_files_match_their_pins(self):
        self.assertEqual(sorted(p.name for p in NOBLE.iterdir()), sorted(PINS))
        for name, (_, edited) in PINS.items():
            self.assertEqual(sha((NOBLE / name).read_bytes()), edited, f"{name} changed since it was vetted")

    def test_only_change_is_the_ts_nocheck_line(self):
        for name, (upstream, _) in PINS.items():
            data = (NOBLE / name).read_bytes()
            if name.endswith(".ts"):
                self.assertTrue(data.startswith(HEADER), f"{name} lost its first line")
                data = data[len(HEADER):]
            self.assertEqual(sha(data), upstream, f"{name} differs from upstream beyond the header")

    def test_sources_names_the_integrity_and_every_hash(self):
        text = SOURCES.read_text(encoding="utf-8")
        self.assertIn("@noble/hashes", text)
        self.assertIn("2.4.0", text)
        self.assertIn(INTEGRITY, text)
        for name, pair in PINS.items():
            for want in pair:
                self.assertIn(want, text, f"SOURCES.md does not name {name}'s hash {want[:12]}")


if __name__ == "__main__":
    unittest.main()
