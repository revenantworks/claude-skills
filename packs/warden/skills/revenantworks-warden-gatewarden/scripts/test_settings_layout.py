#!/usr/bin/env python3
"""Tests for settings_layout.py, gatewarden's read-only `layout` map (stdlib unittest).

Every fixture is built in a temp folder: a fake home with user settings, a project with tracked
and local settings, an installed plugin and a mod, and an event log. The map must find the
overlaps, rank interruptions, propose one home per rule and hook, write nothing, and never print
an env value or a hook's full command line.

Run: python -m unittest discover -s scripts -p "test_*.py"
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import settings_layout as sl  # noqa: E402
from _scratch import force_rmtree  # noqa: E402

CANARY = "CANARY-" + "4b1d" + "77c02"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = sl.main(argv)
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
        state = self.home / ".claude" / "gatewarden"
        state.mkdir()
        now = time.time()
        rows = ([{"at": now - 60, "rule": "push_gate.no_ci", "outcome": "nudged", "session": f"s{i}"} for i in range(3)]
                + [{"at": now - 60, "rule": "heredoc_guard", "outcome": "logged", "session": "s1"} for _ in range(5)]
                + [{"at": now - 60, "rule": "push_gate.irreversible", "outcome": "blocked", "session": "s2"}]
                + [{"at": now - 90 * 86400, "rule": "call_cap", "outcome": "blocked", "session": "old"}])
        (state / "events.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n", encoding="utf-8")
        (state / "modes.json").write_text('{"default": "watch", "rules": {"push_gate.no_ci": "nudge"}}',
                                          encoding="utf-8")
        self.env = mock.patch.dict(os.environ, {"GATEWARDEN_STATE": "", "GATEWARDEN_EVENTS": "",
                                                "GATEWARDEN_MODES": "", "ProgramFiles": ""})
        self.env.start()
        for k in ("GATEWARDEN_STATE", "GATEWARDEN_EVENTS", "GATEWARDEN_MODES", "ProgramFiles"):
            os.environ.pop(k, None)

    def tearDown(self):
        self.env.stop()
        force_rmtree(self.tmp)

    def layout(self):
        out = self.tmp / "map.json"
        code, text, err = run(["--home", str(self.home), "--project", str(self.proj), "--json", str(out)])
        return code, json.loads(out.read_text(encoding="utf-8")), text, err


class Layout(Fixture):
    def test_every_level_rule_and_hook_is_mapped(self):
        code, m, text, _ = self.layout()
        self.assertEqual(code, 0)
        self.assertEqual([f["scope"] for f in m["files"]], ["local", "project", "user"])
        kinds = {(r["kind"], r["rule"]) for r in m["rules"]}
        self.assertIn(("ask", "Bash(npm publish *)"), kinds)
        self.assertIn(("directory", "../shared-assets"), kinds)
        fams = {(h["hook"], h["family"], h["scope"]) for h in m["hooks"]}
        self.assertIn(("push_gate.py", "gatewarden", "user"), fams)
        self.assertIn(("dispatch_gate.py", "dispatchwright", "project"), fams)
        self.assertEqual([p["plugin"] for p in m["plugins"] if p["mod"]], ["dash"])
        self.assertIn("proposed homes", text)

    def test_overlaps_found(self):
        _, m, _, _ = self.layout()
        got = {(o["kind"], o["rule"]) for o in m["overlaps"]}
        self.assertIn(("duplicate", "Bash(npm test)"), got)                 # user and project
        self.assertIn(("shadowed", "Bash(git push origin main)"), got)      # deny Bash(git push *) wins
        self.assertIn(("hook-twice", "dispatch_gate.py"), got)              # user and project: double-fire
        self.assertIn(("mod-beside-hook", "push_gate.py"), got)

    def test_interruptions_ranked_from_the_event_log(self):
        _, m, _, _ = self.layout()
        ev = m["events"]["rules"]
        self.assertEqual(ev[0]["rule"], "push_gate.no_ci")                  # three nudges outrank one refusal
        self.assertEqual(ev[0]["mode"], "nudge")
        self.assertEqual(ev[0]["sessions"], 3)
        hard = next(r for r in ev if r["rule"] == "push_gate.irreversible")
        self.assertEqual(hard["mode"], "guard")
        self.assertNotIn("call_cap", [r["rule"] for r in ev])               # outside the window

    def test_one_proposed_home_per_rule_and_hook(self):
        _, m, _, _ = self.layout()
        homes = {h["what"]: h for h in m["homes"]}
        self.assertEqual(len(homes), len(m["homes"]))
        self.assertEqual(homes["ask Bash(npm publish *)"]["home"], "local")
        self.assertEqual(homes["deny Read(~/.ssh/**)"]["home"], "user")
        self.assertEqual(homes["deny Read(./secrets/**)"]["home"], "project")
        self.assertEqual(homes["hook PreToolUse dispatch_gate.py"]["home"], "user")
        self.assertIn("drop the copies in project", homes["hook PreToolUse dispatch_gate.py"]["why"])
        self.assertEqual(homes["directory ../shared-assets"]["home"], "local")

    def test_writes_nothing_and_never_prints_env_or_commands(self):
        before = snapshot(self.tmp)
        code, text, err = run(["--home", str(self.home), "--project", str(self.proj)])
        self.assertEqual(code, 0)
        self.assertEqual(snapshot(self.tmp), before)
        for leak in (CANARY, "API_TOKEN", "--token", str(self.home)):
            self.assertNotIn(leak, text + err)

    def test_not_run_with_nothing_to_read(self):
        empty = self.tmp / "empty"
        empty.mkdir()
        code, _, err = run(["--home", str(empty), "--project", str(empty)])
        self.assertEqual(code, 3)
        self.assertIn("NOT-RUN", err)
        self.assertFalse((empty / ".claude").exists())                      # no state folder created

    def test_missing_settings_flag_is_input_error(self):
        code, _, _ = run(["--settings", str(self.tmp / "nope.json"), "--home", str(self.home)])
        self.assertEqual(code, 2)

    def test_runs_as_a_script(self):
        p = subprocess.run([sys.executable, str(HERE / "settings_layout.py"), "--home", str(self.home),
                            "--project", str(self.proj), "--json", "-"], capture_output=True, text=True,
                           timeout=60, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout)["tool"], "gatewarden.settings_layout")
        self.assertNotIn(CANARY, p.stdout + p.stderr)


def group(matcher, command, **more):
    return {"matcher": matcher, "hooks": [{"type": "command", "command": command, **more}]}


class HookOverlap(Fixture):
    """hook-twice names two entries that both run, not one script wired on two tools."""

    def wire(self, user, project=()):
        for folder, groups in ((self.home, user), (self.proj, project)):
            (folder / ".claude" / "settings.json").write_text(
                json.dumps({"hooks": {"PreToolUse": list(groups)}}), encoding="utf-8")

    def twice(self):
        _, m, text, _ = self.layout()
        self.assertNotIn(CANARY, text + json.dumps(m))
        return [(o["rule"], o["where"]) for o in m["overlaps"] if o["kind"] == "hook-twice"]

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
        _, m, _, _ = self.layout()
        self.assertEqual([h["hook"] for h in m["hooks"]], ["foo.py", "bar.py"])

    def test_only_plugins_that_are_on_are_read(self):
        self.wire([group("Bash", "python h/one.py")])
        self.plugin("extra", [group("Bash", "python h/two.py")])
        self.plugin("dormant", [group("Bash", "python h/two.py")], enabled=False)
        self.plugin("other", [group("Bash", "python h/two.py")], scope="local", projectPath=str(self.tmp / "else"))
        _, m, text, _ = self.layout()
        self.assertEqual([p["plugin"] for p in m["plugins"]], ["extra"])   # not dash, which only sits in the cache
        self.assertEqual(m["plugins"][0]["source"], "installed")
        self.assertNotIn("may be inactive", text)

    def test_a_nearer_file_switches_a_plugin_off(self):
        self.wire([])
        self.plugin("extra", [group("Bash", "python h/two.py")])
        (self.proj / ".claude" / "settings.local.json").write_text(
            json.dumps({"enabledPlugins": {"extra@mk": False}}), encoding="utf-8")
        _, m, _, _ = self.layout()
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
        _, m, _, _ = self.layout()
        self.assertEqual([(p["events"], p["source"]) for p in m["plugins"]], [(["Stop"], "in place")])

    def test_a_cache_with_no_install_record_is_marked(self):
        _, m, text, _ = self.layout()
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
                    self.assertEqual((sl.matchers_meet(a, b), sl.matchers_meet(b, a)), (want, want))
        self.wire([group("(Bash|PowerShell)", "python h/guard.py")], [group("Bash", "python p/guard.py")])
        self.assertEqual([r for r, _ in self.twice()], ["guard.py"])

    def test_a_plugin_name_that_is_no_text_does_not_end_the_map(self):
        self.wire([group("Bash", "python h/guard.py")])
        for i, bad in enumerate((["x"], {"a": 1}, 7, "", "  ")):
            folder = self.plugin(f"odd{i}", [group("Bash", "python h/guard.py")])
            (folder / ".claude-plugin").mkdir()
            (folder / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": bad}), encoding="utf-8")
        where = self.twice()[0][1]
        self.assertEqual([w for w in where if w.startswith("plugin:")], [f"plugin:odd{i}" for i in range(5)])


class DeadRuleOverlap(Fixture):
    """A dead path rule decides nothing, so it neither shadows a rule nor is shadowed."""

    def pairs(self, deny, **more):
        (self.home / ".claude" / "settings.json").write_text(
            json.dumps({"permissions": {"deny": [deny], **more}}), encoding="utf-8")
        (self.proj / ".claude" / "settings.json").write_text("{}", encoding="utf-8")
        _, m, _, _ = self.layout()
        return [(o["kind"], o["rule"]) for o in m["overlaps"] if o["kind"] in ("shadowed", "conflict")]

    def test_a_dead_deny_shadows_nothing_and_its_live_twin_does(self):
        for tool, dead, live in (("Write", "Write(./keep/**)", "Edit(./keep/**)"),
                                 ("Grep", "Grep(./keep/**)", "Read(./keep/**)")):
            for kind in ("allow", "ask"):
                with self.subTest(tool=tool, kind=kind):
                    self.assertEqual(self.pairs(dead, **{kind: [tool]}), [])
                    self.assertEqual(self.pairs(dead, **{kind: [dead]}), [])
                    self.assertEqual(self.pairs(live, **{kind: [live[:5] + "keep/a.txt)"]}),
                                     [("shadowed", live[:5] + "keep/a.txt)")])

    def test_a_dead_allow_is_not_shadowed_by_a_live_deny(self):
        self.assertEqual(self.pairs("Edit(./keep/**)", allow=["Write(./keep/a.txt)"], ask=["NotebookEdit(./keep/a)"]), [])

    def test_star_bare_and_param_rules_stay_live(self):
        for deny in ("Write(*)", "Write", "Edit"):
            with self.subTest(deny=deny):
                self.assertEqual(self.pairs(deny, allow=["Write(*)"])[0][1], "Write(*)")
        self.assertEqual(self.pairs("Grep(-i:true)", ask=["Grep(-i:true)"]), [("conflict", "Grep(-i:true)")])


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
        _, m, text, err = self.layout()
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

    def test_an_unreadable_manifest_gets_an_error_row(self):
        folder = self.manifest(None, default=True)
        (folder / ".claude-plugin" / "plugin.json").write_text("{ not json", encoding="utf-8")
        self.assertEqual(self.rows(), [("hooks/hooks.json", ["PreToolUse"], False), ("plugin.json", [], True)])

    def test_a_path_out_of_the_plugin_is_named_and_not_read(self):
        folder = self.manifest(["./../out.json", "../out.json", f"python h/x.py {CANARY}"])
        (folder.parent / "out.json").write_text(self.file("Stop"), encoding="utf-8")
        real = sl.loads.read_json
        with mock.patch.object(sl.loads, "read_json", side_effect=real) as read:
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
        _, m, _, _ = self.layout()
        self.assertEqual([(p["plugin"], p["events"], p["source"]) for p in m["plugins"]],
                         [("dash", [], sl.INACTIVE), ("slim", ["Stop"], sl.INACTIVE)])


class ConfigDir(Fixture):
    def test_the_moved_user_folder_is_read_and_named(self):
        conf = self.tmp / "conf"
        conf.mkdir()
        (conf / "settings.json").write_text('{"permissions": {"deny": ["Bash(moved *)"]}}', encoding="utf-8")
        moved = self.tmp / "plug" / "cache" / "mk" / "far" / "1" / "hooks"
        moved.mkdir(parents=True)
        (moved / "hooks.json").write_text('{"hooks": {"Stop": []}}', encoding="utf-8")
        out = self.tmp / "map.json"
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(conf), "GATEWARDEN_STATE": str(self.tmp / "st"),
                                          "CLAUDE_CODE_PLUGIN_CACHE_DIR": str(self.tmp / "plug")}):
            code, text, err = run(["--project", str(self.proj), "--json", str(out)])
        self.assertEqual(code, 0, err)
        m = json.loads(out.read_text(encoding="utf-8"))
        self.assertIn("Bash(moved *)", [r["rule"] for r in m["rules"] if r["scope"] == "user"])
        self.assertEqual([p["events"] for p in m["plugins"]], [["Stop"]])
        self.assertTrue(m["claude_home"].endswith("conf"), m["claude_home"])
        self.assertEqual(text.splitlines()[0], f"user folder: {m['claude_home']}")


if __name__ == "__main__":
    unittest.main()
