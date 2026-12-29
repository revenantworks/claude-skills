"""A native eval grader names a skill that exists.

When a skill folds into another, its graders move with it. A grader that still waits for the old name can
never pass, and a "stays quiet" grader can never fail. Found on 2026-12-29 in seventeen moved graders.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FULL = re.compile(r"revenantworks-(?:foundation|scribe|localops|warden|gamedev)-[a-z]+")


def dead_targets(root: Path) -> list[str]:
    alive = {d.name for d in root.glob("packs/*/skills/*") if (d / "SKILL.md").is_file()}
    dead = []
    for f in sorted(root.glob("packs/*/skills/*/evals/*/graders/*.md")):
        for line in f.read_text(encoding="utf-8").split("\n"):
            if line.startswith("input_match:"):
                dead += [f"{f.relative_to(root).as_posix()}: {n}" for n in FULL.findall(line) if n not in alive]
    return dead


class EvalTargets(unittest.TestCase):
    def test_every_grader_names_a_living_skill(self):
        self.assertEqual(dead_targets(ROOT), [])

    def test_a_retired_name_is_caught(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            g = Path(d) / "packs/warden/skills/revenantworks-warden-gatewarden/evals/case/graders"
            g.mkdir(parents=True)
            (g.parents[2] / "SKILL.md").write_text("x", encoding="utf-8")
            (g / "fires.md").write_text("input_match: revenantworks-warden-keywarden\n", encoding="utf-8")
            self.assertEqual(len(dead_targets(Path(d))), 1)


if __name__ == "__main__":
    unittest.main()
