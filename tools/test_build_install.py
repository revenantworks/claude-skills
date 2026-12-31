#!/usr/bin/env python3
"""The install steps in every member README come from one place (tools/build.py, render_install).

The fault this guards: on 2026-12-29 all 21 READMEs told only Claude Code users how to install a skill.
Run: python tools/test_build_install.py
"""
import json
import unittest

import build
from test_build_shared import ROSTER, make, member
from test_build_split import capture

REPO = "acme/some-skills"


def with_readmes(test, text=b"# Hammer\n\n<!-- install -->\n\nMore.\n", repo=REPO):
    root = make(test)
    mkt = root / ".claude-plugin" / "marketplace.json"
    cat = json.loads(mkt.read_text(encoding="utf-8"))
    if repo:
        cat["plugins"][0]["repository"] = f"https://github.com/{repo}"
    mkt.write_text(json.dumps(cat), encoding="utf-8")
    for full in ROSTER:
        (root / "packs" / "tools" / "skills" / full / "README.md").write_bytes(text)
    return root


def sync(root, write):
    return capture(build.sync_install, "tools", ROSTER, root, write)


class InstallSteps(unittest.TestCase):
    def test_the_mark_becomes_steps_for_all_five_tools_and_a_second_build_changes_nothing(self):
        root = with_readmes(self)
        self.assertEqual(len(sync(root, False)[1]), 3)
        n, probs, _ = sync(root, True)
        self.assertEqual((n, probs), (3, []))
        text = (member(root, "hammerwright") / "README.md").read_text(encoding="utf-8")
        for word in ("Claude Code", "Codex", "Antigravity", "Grok Build", "LM Studio", "~/.lmstudio/skills/", "~/.claude/skills/", "~/.agents/skills/",
                     f"npx skills add {REPO} --skill acme-tools-hammerwright", "/plugin install tools@acme", "More."):
            self.assertIn(word, text)
        self.assertEqual(sync(root, False)[1], [])

    def test_a_readme_without_steps_fails_and_is_not_touched(self):
        root = with_readmes(self, b"# Hammer\n\nClaude Code only.\n")
        _, probs, _ = sync(root, True)
        self.assertEqual(len(probs), 3)
        self.assertIn("no install steps", probs[0])
        self.assertEqual((member(root, "sawwright") / "README.md").read_bytes(), b"# Hammer\n\nClaude Code only.\n")

    def test_a_new_repo_name_reaches_every_readme(self):
        root = with_readmes(self)
        sync(root, True)
        mkt = root / ".claude-plugin" / "marketplace.json"
        mkt.write_text(mkt.read_text(encoding="utf-8").replace(REPO, "acme/new-name"), encoding="utf-8")
        self.assertEqual(len(sync(root, False)[1]), 3)
        sync(root, True)
        text = (member(root, "sawwright") / "README.md").read_text(encoding="utf-8")
        self.assertIn("acme/new-name", text)
        self.assertNotIn(REPO, text)

    def test_no_repository_no_steps(self):
        self.assertEqual(sync(with_readmes(self, repo=None), False)[:2], (0, []))


if __name__ == "__main__":
    unittest.main()
