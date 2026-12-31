#!/usr/bin/env python3
"""Tests for what `perm_audit.py audit` says about plugin hooks, a hook wired twice and a rule in two files.

Every fixture is a made-up home, project and plugin folder in a temp folder. The audit must write nothing
and must never print an env value or the command line of a plugin's hook.

Run: python -m unittest discover -s scripts -p "test_*.py"
"""
from __future__ import annotations

import io
import json
import os
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import perm_audit  # noqa: E402
import plugin_hooks as ph  # noqa: E402
from _scratch import force_rmtree  # noqa: E402

CANARY = "CANARY-" + "4b1d" + "77c02"


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = perm_audit.main(argv)
    return code, out.getvalue(), err.getvalue()


def snapshot(root: Path) -> dict:
    return {str(p): p.stat().st_mtime_ns for p in root.rglob("*")}


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gw-layout-"))
        self.home = self.tmp / "home"
        self.proj = self.tmp / "proj"
        (self.home / ".claude").mkdir(parents=True)
        (self.proj / ".claude").mkdir(parents=True)
        hooks_dir = "~/.claude/hooks"
        user = {
            "env": {"API_TOKEN": CANARY},
            "permissions": {"deny": ["Read(~/.ssh/**)", "Bash(git push *)"],
                            "allow": ["Bash(npm test)"]},
            "hooks": {"PreToolUse": [
                {"matcher": "Bash|PowerShell", "hooks": [{"type": "command",
                 "command": f'python "{hooks_dir}/push_gate.py" --token {CANARY}'}]},
                {"matcher": "Bash", "hooks": [{"type": "command",
                 "command": f'python "{hooks_dir}/dispatch_gate.py"'}]}]},
        }
        project = {
            "permissions": {"ask": ["Bash(npm publish *)"], "allow": ["Bash(git push origin main)", "Bash(npm test)"],
                            "deny": ["Read(./secrets/**)"]},
            "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command",
                      "command": 'python ".claude/hooks/dispatch_gate.py"'}]}]},
        }
        local = {"permissions": {"additionalDirectories": ["../shared-assets"]}}
        (self.home / ".claude" / "settings.json").write_text(json.dumps(user), encoding="utf-8")
        (self.proj / ".claude" / "settings.json").write_text(json.dumps(project), encoding="utf-8")
        (self.proj / ".claude" / "settings.local.json").write_text(json.dumps(local), encoding="utf-8")
        mod = self.home / ".claude" / "plugins" / "cache" / "mk" / "dash" / "1.0.0"
        (mod / "hooks").mkdir(parents=True)
        (mod / ".claude-plugin").mkdir()
        (mod / ".claude-plugin" / "plugin.json").write_text('{"name": "dash"}', encoding="utf-8")
        (mod / "hooks" / "hooks.json").write_text('{"hooks": {}, "modules": ["./register.tsx"]}', encoding="utf-8")
        self.env = mock.patch.dict(os.environ, {"HOME": str(self.home), "USERPROFILE": str(self.home)})
        self.env.start()
        for k in ("CLAUDE_CONFIG_DIR", "CLAUDE_CODE_PLUGIN_CACHE_DIR", "ProgramFiles"):
            os.environ.pop(k, None)

    def tearDown(self):
        self.env.stop()
        force_rmtree(self.tmp)

    def audit(self):
        """(the report, the printed text, what went to stderr)."""
        args = ["audit", "--project", str(self.proj), "--platform", "other"]
        _, out, err = run([*args, "--json"])
        _, text, more = run(args)
        return json.loads(out), text, err + more

    @staticmethod
    def rows_of(report, rule_id):
        return [f for f in report["findings"] if f["rule_id"] == rule_id]


class Extras(Fixture):
    def test_a_rule_in_two_files_is_named_once(self):
        report, _, _ = self.audit()
        rows = self.rows_of(report, "duplicate-rule")
        self.assertEqual([r["rule_text"] for r in rows], ["Bash(npm test)"])       # user and project
        self.assertIn("project file", rows[0]["reason"])
        self.assertEqual(rows[0]["severity"], "low")

    def test_one_hook_in_two_files_is_named(self):
        report, _, _ = self.audit()
        self.assertEqual([r["rule_text"] for r in self.rows_of(report, "hook-twice")], ["dispatch_gate.py"])

    def test_it_writes_nothing_and_prints_no_env_value(self):
        before = snapshot(self.tmp)
        report, text, err = self.audit()
        self.assertEqual(snapshot(self.tmp), before)
        self.assertNotIn(CANARY + '"', json.dumps(report["env"]) + err)
        self.assertNotIn(CANARY, "\n".join(ln for ln in text.splitlines() if not ln.startswith("hook ")))

    def test_named_files_read_no_plugin_and_say_so(self):
        user = str(self.home / ".claude" / "settings.json")
        with mock.patch.object(ph, "read_plugins", side_effect=AssertionError("read")):
            _, out, _ = run(["audit", "--settings", user])
        self.assertIn("plugin hooks  not read", out)


def group(matcher, command, **more):
    return {"matcher": matcher, "hooks": [{"type": "command", "command": command, **more}]}


class HookOverlap(Fixture):
    """hook-twice names two entries that both run, not one script wired on two tools."""

    def wire(self, user, project=()):
        for folder, groups in ((self.home, user), (self.proj, project)):
            (folder / ".claude" / "settings.json").write_text(
                json.dumps({"hooks": {"PreToolUse": list(groups)}}), encoding="utf-8")

    def twice(self):
        report, _, _ = self.audit()
        return [(o["rule_text"], o["reason"]) for o in self.rows_of(report, "hook-twice")]

    def plugin(self, name, groups, enabled=True, record=True, scope="user", **more):
        home = self.home / ".claude"
        folder = home / "elsewhere" / name
        (folder / "hooks").mkdir(parents=True)
        (folder / "hooks" / "hooks.json").write_text(json.dumps({"hooks": {"PreToolUse": groups}}), encoding="utf-8")
        path = home / "settings.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data.setdefault("enabledPlugins", {})[f"{name}@mk"] = enabled
        path.write_text(json.dumps(data), encoding="utf-8")
        if record:
            reg = home / "plugins" / "installed_plugins.json"
            recs = json.loads(reg.read_text(encoding="utf-8"))["plugins"] if reg.is_file() else {}
            recs[f"{name}@mk"] = [{"scope": scope, "installPath": str(folder), "version": "1", **more}]
            reg.write_text(json.dumps({"version": 2, "plugins": recs}), encoding="utf-8")
        return folder

    def test_one_script_on_two_tools_is_not_twice(self):
        self.wire([group("Bash", "python h/guard.py"), group("PowerShell", "python h/guard.py --ps")])
        self.assertEqual(self.twice(), [])

    def test_the_identical_entry_in_two_files_runs_once(self):
        self.wire([group("Bash", "python h/guard.py")], [group("Bash", "python h/guard.py")])
        self.assertEqual(self.twice(), [])

    def test_different_entries_for_one_tool_both_run(self):
        self.wire([group("Bash|PowerShell", f"python h/guard.py {CANARY}")], [group("Bash", "python p/guard.py")])
        self.assertEqual([r for r, _ in self.twice()], ["guard.py"])
        self.wire([group("", "python h/guard.py")], [group("Bash", "python p/guard.py")])
        self.assertEqual([r for r, _ in self.twice()], ["guard.py"])

    def test_two_commands_with_no_script_name_are_not_one_hook(self):
        self.wire([group("Bash", "npm run lint")], [group("Bash", "npm run test")])
        self.assertEqual(self.twice(), [])

    def test_a_plugin_copy_runs_beside_the_settings_copy(self):
        self.wire([group("Bash", "python h/guard.py")])
        self.plugin("extra", [group("Bash", "python h/guard.py")])
        self.assertEqual([r for r, _ in self.twice()], ["guard.py"])
        self.assertIn("plugin:extra", self.twice()[0][1])

    def test_args_name_the_hook(self):
        self.wire([group("Bash", "python", args=["x/foo.py"]), group("Bash", "python", args=["x/bar.py"])])
        self.assertEqual(self.twice(), [])
        self.wire([group("Bash", "python", args=["x/foo.py"]), group("Bash", "python", args=["y/foo.py"])])
        self.assertEqual([r for r, _ in self.twice()], ["foo.py"])

    def test_only_plugins_that_are_on_are_read(self):
        self.wire([group("Bash", "python h/one.py")])
        self.plugin("extra", [group("Bash", "python h/two.py")])
        self.plugin("dormant", [group("Bash", "python h/two.py")], enabled=False)
        self.plugin("other", [group("Bash", "python h/two.py")], scope="local", projectPath=str(self.tmp / "else"))
        m, text, _ = self.audit()
        self.assertEqual([p["plugin"] for p in m["plugins"]], ["extra"])   # not dash, which only sits in the cache
        self.assertEqual(m["plugins"][0]["source"], "installed")
        self.assertNotIn("may be inactive", text)

    def test_a_nearer_file_switches_a_plugin_off(self):
        self.wire([])
        self.plugin("extra", [group("Bash", "python h/two.py")])
        (self.proj / ".claude" / "settings.local.json").write_text(
            json.dumps({"enabledPlugins": {"extra@mk": False}}), encoding="utf-8")
        m, _, _ = self.audit()
        self.assertEqual(m["plugins"], [])

    def test_a_local_marketplace_is_read_in_place(self):
        self.wire([])
        self.plugin("extra", [group("Bash", "python h/old.py")])
        market = self.tmp / "market"
        (market / ".claude-plugin").mkdir(parents=True)
        (market / ".claude-plugin" / "marketplace.json").write_text(
            json.dumps({"plugins": [{"name": "extra", "source": "./packs/extra"}]}), encoding="utf-8")
        (market / "packs" / "extra" / "hooks").mkdir(parents=True)
        (market / "packs" / "extra" / "hooks" / "hooks.json").write_text(
            json.dumps({"hooks": {"Stop": [group("", "python h/new.py")]}}), encoding="utf-8")
        (self.home / ".claude" / "plugins" / "known_marketplaces.json").write_text(json.dumps(
            {"mk": {"source": {"source": "directory", "path": str(market)}, "installLocation": str(market)}}),
            encoding="utf-8")
        m, _, _ = self.audit()
        self.assertEqual([(p["events"], p["source"]) for p in m["plugins"]], [(["Stop"], "in place")])

    def test_a_cache_with_no_install_record_is_marked(self):
        m, text, _ = self.audit()
        self.assertEqual([(p["plugin"], p["source"]) for p in m["plugins"]], [("dash", "cached, may be inactive")])
        self.assertIn("cached, may be inactive", text)

    def test_a_matcher_is_a_list_of_names_or_a_searched_expression(self):
        # code.claude.com/docs/en/hooks: letters, digits, `_`, `-`, spaces, `,` and `|` make an exact name or a
        # list; any other character makes the matcher an unanchored regular expression.
        meet = [("(Bash|PowerShell)", "Bash"), ("^(Edit|Write)$", "Edit"), ("Bash,PowerShell", "Bash"),
                ("Edit.*", "NotebookEdit"), ("(Edit|Write)", "^Write$"), ("Bash , Edit", "Edit|Read"),
                ("mcp__github__.*", "mcp__github__get_me"), ("mcp__.*", "mcp__github__.*"), ("*", "Read")]
        apart = [("Edit", "NotebookEdit"), ("^(Edit|Write)$", "Bash"), ("Bash,PowerShell", "Read"), ("^Edit$", "NotebookEdit"),
                 ("(Bash", "Read"), ("mcp__a__.*", "Bash")]
        for want, pairs in ((True, meet), (False, apart)):
            for a, b in pairs:
                with self.subTest(a=a, b=b):
                    self.assertEqual((ph.matchers_meet(a, b), ph.matchers_meet(b, a)), (want, want))
        self.wire([group("(Bash|PowerShell)", "python h/guard.py")], [group("Bash", "python p/guard.py")])
        self.assertEqual([r for r, _ in self.twice()], ["guard.py"])

    def test_a_plugin_name_that_is_no_text_does_not_end_the_audit(self):
        self.wire([group("Bash", "python h/guard.py")])
        for i, bad in enumerate((["x"], {"a": 1}, 7, "", "  ")):
            folder = self.plugin(f"odd{i}", [group("Bash", "python h/guard.py")])
            (folder / ".claude-plugin").mkdir()
            (folder / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": bad}), encoding="utf-8")
        self.assertEqual(re.findall(r"plugin:\w+", self.twice()[0][1]), [f"plugin:odd{i}" for i in range(5)])


class ManifestHooks(Fixture):
    """A plugin's hooks also come from the `hooks` key of its plugin.json: a path, an object or a list."""

    wire, plugin, twice = HookOverlap.wire, HookOverlap.plugin, HookOverlap.twice

    def manifest(self, hooks, files=(), default=False):
        """An installed plugin `extra` with this `hooks` key. files: (path in the plugin, its text)."""
        self.wire([])
        folder = self.plugin("extra", [group("Bash", f"python h/std.py {CANARY}")])
        if not default:
            (folder / "hooks" / "hooks.json").unlink()
        (folder / ".claude-plugin").mkdir()
        (folder / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "extra", "hooks": hooks}),
                                                               encoding="utf-8")
        for name, text in files:
            (folder / name).parent.mkdir(exist_ok=True)
            (folder / name).write_text(text, encoding="utf-8")
        return folder

    def rows(self):
        m, text, err = self.audit()
        for leak in (CANARY, "--token", "python h/"):
            self.assertNotIn(leak, text + err + json.dumps(m))
        self.text = text
        return [(p["from"], p["events"], bool(p.get("error"))) for p in m["plugins"]]

    @staticmethod
    def block(event, script="new.py"):
        return {event: [group("Bash", f"python h/{script} --token {CANARY}")]}

    def file(self, event):
        return json.dumps({"hooks": self.block(event)})

    def test_inline_hooks_are_read(self):
        self.manifest(self.block("Stop"))
        self.assertEqual(self.rows(), [("plugin.json, inline", ["Stop"], False)])

    def test_a_named_file_is_read(self):
        self.manifest("./config/more.json", [("config/more.json", self.file("Stop"))])
        self.assertEqual(self.rows(), [("./config/more.json", ["Stop"], False)])
        self.assertIn("./config/more.json", self.text)

    def test_a_list_of_files_and_objects_merges_with_the_default_file(self):
        self.manifest(["./config/a.json", self.block("SessionStart"), "./config/b.json"],
                      [("config/a.json", self.file("Stop")), ("config/b.json", self.file("PostToolUse"))], default=True)
        self.assertEqual(self.rows(), [("hooks/hooks.json", ["PreToolUse"], False), ("./config/a.json", ["Stop"], False),
                                       ("plugin.json, inline", ["SessionStart"], False),
                                       ("./config/b.json", ["PostToolUse"], False)])

    def test_a_file_named_twice_shows_once(self):
        self.manifest(["./hooks/hooks.json", "config/a.json", "./config/a.json", "./config/../config/a.json"],
                      [("config/a.json", self.file("Stop"))], default=True)
        self.assertEqual(self.rows(), [("hooks/hooks.json", ["PreToolUse"], False), ("config/a.json", [], True),
                                       ("./config/a.json", ["Stop"], False)])   # a path without ./ hides nothing

    def test_a_manifest_without_the_key_is_as_before(self):
        folder = self.manifest(None, default=True)
        self.assertEqual(self.rows(), [("hooks/hooks.json", ["PreToolUse"], False)])
        (folder / "hooks" / "hooks.json").unlink()
        self.assertEqual(self.rows(), [])

    def test_a_missing_or_unreadable_file_gets_an_error_row(self):
        self.manifest(["./config/gone.json", "./config/bad.json", "./config/bare.json", 7],
                      [("config/bad.json", "{ not json"), ("config/bare.json", json.dumps(self.block("Stop")))])
        self.assertEqual(self.rows(), [("./config/gone.json", [], True), ("./config/bad.json", [], True),
                                       ("./config/bare.json", [], True), ("plugin.json", [], True)])
        self.assertIn("ERROR", self.text)
        report, _, _ = self.audit()
        self.assertEqual(len(self.rows_of(report, "plugin-hooks-not-read")), 4)   # said, never taken for clean

    def test_an_unreadable_manifest_gets_an_error_row(self):
        folder = self.manifest(None, default=True)
        (folder / ".claude-plugin" / "plugin.json").write_text("{ not json", encoding="utf-8")
        self.assertEqual(self.rows(), [("hooks/hooks.json", ["PreToolUse"], False), ("plugin.json", [], True)])

    def test_a_path_out_of_the_plugin_is_named_and_not_read(self):
        folder = self.manifest(["./../out.json", "../out.json", f"python h/x.py {CANARY}"])
        (folder.parent / "out.json").write_text(self.file("Stop"), encoding="utf-8")
        real = ph.loads.read_json
        with mock.patch.object(ph.loads, "read_json", side_effect=real) as read:
            rows = self.rows()
        self.assertEqual([r[1:] for r in rows], [([], True)] * 3)
        self.assertEqual([r[0] for r in rows[:2]], ["./../out.json", "../out.json"])
        self.assertFalse([c for c in read.call_args_list if "out.json" in str(c)])

    def test_a_manifest_hook_beside_the_settings_copy_is_twice(self):
        self.manifest(self.block("PreToolUse", "guard.py"))
        data = json.loads((self.home / ".claude" / "settings.json").read_text(encoding="utf-8"))
        data["hooks"] = {"PreToolUse": [group("Bash", "python h/guard.py")]}
        (self.home / ".claude" / "settings.json").write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual([r for r, _ in self.twice()], ["guard.py"])

    def test_a_cached_plugin_with_manifest_hooks_only_is_found(self):
        folder = self.home / ".claude" / "plugins" / "cache" / "mk" / "slim" / "1" / ".claude-plugin"
        folder.mkdir(parents=True)
        (folder / "plugin.json").write_text(json.dumps({"name": "slim", "hooks": self.block("Stop")}), encoding="utf-8")
        m, _, _ = self.audit()
        self.assertEqual([(p["plugin"], p["events"], p["source"]) for p in m["plugins"]],
                         [("dash", [], ph.INACTIVE), ("slim", ["Stop"], ph.INACTIVE)])


class ConfigDir(Fixture):
    def test_the_moved_user_folder_is_read_and_named(self):
        conf = self.tmp / "conf"
        conf.mkdir()
        (conf / "settings.json").write_text('{"permissions": {"deny": ["Bash(moved *)"]}}', encoding="utf-8")
        moved = self.tmp / "plug" / "cache" / "mk" / "far" / "1" / "hooks"
        moved.mkdir(parents=True)
        (moved / "hooks.json").write_text('{"hooks": {"Stop": []}}', encoding="utf-8")
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(conf), "CLAUDE_CODE_PLUGIN_CACHE_DIR": str(self.tmp / "plug")}):
            m, text, _ = self.audit()
        self.assertIn(str(conf / "settings.json"), [f["path"] for f in m["files"]])
        self.assertEqual([p["events"] for p in m["plugins"]], [["Stop"]])
        self.assertTrue(m["claude_home"].endswith("conf"), m["claude_home"])


if __name__ == "__main__":
    unittest.main()
