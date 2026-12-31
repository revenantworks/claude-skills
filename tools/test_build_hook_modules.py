#!/usr/bin/env python3
"""Hook-module code never sits inside a skill or a featured plugin, so it cannot reach a claude.ai
zip (owner 2026-10-06), and every pack carries its display name.

Run: python3 -m unittest discover -s tools -p "test_*.py"
Stdlib only; every fixture lives in a temp directory.
"""
import json
import tempfile
import unittest
from pathlib import Path

import build


class HookModules(unittest.TestCase):
    def check(self, rel, text="x"):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / rel
            f.parent.mkdir(parents=True)
            f.write_text(text, encoding="utf-8")
            build.problems.clear()
            self.addCleanup(build.problems.clear)
            build.check_no_hook_modules(Path(tmp))
            return list(build.problems)

    def test_a_module_file_inside_a_skill_or_a_featured_plugin_fails(self):
        for rel in ("packs/p/skills/m/hooks/a.ts", "packs/p/skills/m/a.tsx", "featured/f/hooks/a.mts"):
            self.assertEqual(len(self.check(rel)), 1, rel)

    def test_a_wired_module_fails_and_plain_shell_hooks_pass(self):
        self.assertEqual(len(self.check("packs/p/skills/m/hooks/hooks.json", json.dumps({"modules": ["./a"]}))), 1)
        self.assertEqual(self.check("packs/p/skills/m/hooks/hooks.json", json.dumps({"hooks": {}})), [])

    def test_code_beside_the_skills_is_not_a_skill(self):
        self.assertEqual(self.check("packs/p/plugins/x/a.ts"), [])


class DisplayName(unittest.TestCase):
    """displayName (build plan phase 2): install screens show the brand; plugin ids stay."""
    def test_form(self):
        self.assertEqual(build.display_name("foundation"), "Revenantworks Foundation")
        self.assertEqual(build.display_name("pacewright"), "Revenantworks Pacewright")

    def test_every_pack_and_its_entry_carry_it(self):
        cat = json.loads((build.ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        for entry in cat["plugins"]:
            if not entry["source"].startswith(("./packs/", "./featured/")):
                continue
            pj = json.loads((build.ROOT / entry["source"] / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
            self.assertEqual(pj.get("displayName"), build.display_name(entry["name"]), entry["name"])
            self.assertEqual(entry.get("displayName"), pj.get("displayName"), entry["name"])


if __name__ == "__main__":
    unittest.main()
