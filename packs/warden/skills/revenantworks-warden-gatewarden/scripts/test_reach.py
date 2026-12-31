"""Tests for footprint.py and loads.py.
Stdlib unittest; every fixture lives in a temp folder.

    python -m unittest discover -s scripts -p "test_*.py"
"""
from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import footprint  # noqa: E402
import loads  # noqa: E402
import perm_common  # noqa: E402
from _scratch import force_rmtree  # noqa: E402

FAKE_KEY = "sk-" + "live" + "A1b2C3d4E5f6G7h8I9j0K1l2"  # built at runtime: a secret shape, not a secret


def make_link(target: Path, link: Path) -> str:
    """A junction on Windows (no admin needed), a symlink elsewhere. Returns the kind made."""
    if os.name == "nt":
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
        return "junction"
    os.symlink(target, link, target_is_directory=True)
    return "symlink"


def run(fn, argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = fn(argv)
    return code, out.getvalue(), err.getvalue()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="gw-reach-"))

    def tearDown(self):
        # remove links first so rmtree never walks through one
        for dp, dns, fns in os.walk(self.tmp, topdown=True):
            for d in list(dns):
                p = Path(dp) / d
                if p.is_symlink() or (hasattr(p, "is_junction") and p.is_junction()):
                    os.rmdir(p) if os.name == "nt" else p.unlink()
                    dns.remove(d)
        force_rmtree(self.tmp)


class FootprintTests(Base):
    def build_home(self):
        home = self.tmp / "claude-home"
        work = self.tmp / "work"
        extra = self.tmp / "granted-unused"
        elsewhere = self.tmp / "elsewhere"
        for d in (work, extra, elsewhere, home / "projects" / "p1"):
            d.mkdir(parents=True)
        (home / "settings.json").write_text(json.dumps(
            {"permissions": {"additionalDirectories": [str(extra)]}}), encoding="utf-8")
        cwd = str(work)
        recs = [
            {"type": "assistant", "cwd": cwd, "timestamp": "2999-01-01T00:00:00Z",
             "message": {"content": [{"type": "tool_use", "name": "Read",
                                      "input": {"file_path": str(work / "a.txt")}}]}},
            {"type": "assistant", "cwd": cwd, "timestamp": "2999-01-01T00:00:01Z",
             "message": {"content": [{"type": "tool_use", "name": "Write",
                                      "input": {"file_path": str(elsewhere / "out.txt"),
                                                "content": "BODY-TEXT-NEVER-PRINTED"}}]}},
            {"type": "assistant", "cwd": cwd, "timestamp": "2999-01-01T00:00:02Z",
             "message": {"content": [{"type": "tool_use", "name": "Bash",
                                      "input": {"command": f"curl -H 'Authorization: Bearer {FAKE_KEY}' "
                                                           f"--token={FAKE_KEY} -o {elsewhere / 'dl.bin'}"}}]}},
            "not json at all",
        ]
        lines = [r if isinstance(r, str) else json.dumps(r) for r in recs]
        (home / "projects" / "p1" / "s1.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
        return home

    def run_fp(self, home, *extra):
        out = self.tmp / "fp.json"
        code, _, err = run(footprint.main, ["--claude-home", str(home), "--temp", str(self.tmp / "no-temp"),
                                            "--claude-json", str(self.tmp / "none.json"),
                                            "--depth", "99", "--json", str(out), *extra])
        self.assertEqual(code, 0, err)
        return json.loads(out.read_text(encoding="utf-8")), out.read_text(encoding="utf-8")

    def test_the_moved_user_folder_is_read_and_named(self):
        home = self.build_home()
        (home / ".claude.json").write_text(json.dumps({"projects": {str(self.tmp / "gone"): {}}}), encoding="utf-8")
        out = self.tmp / "fp.json"
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(home)}):
            code, text, err = run(footprint.main, ["--temp", str(self.tmp / "no-temp"), "--json", str(out)])
        self.assertEqual(code, 0, err)
        d = json.loads(out.read_text(encoding="utf-8"))
        self.assertTrue(d["claude_home"].endswith(home.name), d["claude_home"])
        self.assertTrue(text.startswith(f"user folder: {d['claude_home']}"), text)
        self.assertEqual([o["path"] for o in d["orphans"] if o["kind"] == "claude-json-entry"],
                         [footprint.redact(str(self.tmp / "gone").replace(os.sep, "/"))])

    def test_fields_only_reports_field_names_and_no_paths_or_values(self):
        """Owner Q37: the first live footprint reports field names only."""
        home = self.build_home()
        fp, raw = self.run_fp(home, "--fields-only")
        self.assertEqual(fp["mode"], "fields")
        self.assertIn("cwd", fp["record_fields"])
        self.assertEqual(fp["record_fields"]["timestamp"], 3)
        self.assertEqual(sorted(fp["tool_input_fields"]["Write"]), ["content", "file_path"])
        self.assertEqual(fp["tool_input_fields"]["Bash"], ["command"])
        self.assertEqual(fp["skipped_lines"], 1)
        for leak in ("BODY-TEXT-NEVER-PRINTED", FAKE_KEY, "elsewhere", "work", "a.txt", str(self.tmp), "p1"):
            self.assertNotIn(leak, raw)

    def test_unreadable_transcript_is_counted_not_fatal(self):
        """First live run (2026-10-02): a transcript past the Windows path limit raised on stat()
        and crashed the run. It must be counted and skipped in both modes."""
        home = self.build_home()
        bad = home / "projects" / "p1" / "UNREADABLE-session.jsonl"
        bad.write_text('{"type":"user"}\n', encoding="utf-8")
        real_stat = Path.stat

        def flaky_stat(p, *a, **k):
            if "UNREADABLE" in str(p):
                raise FileNotFoundError(3, "The system cannot find the path specified", str(p))
            return real_stat(p, *a, **k)

        with mock.patch.object(Path, "stat", flaky_stat):
            fp, raw = self.run_fp(home, "--fields-only")
            self.assertEqual(fp["unreadable_files"], 1)
            fp2, _ = self.run_fp(home)
            self.assertEqual(fp2["unreadable_files"], 1)
        self.assertNotIn("UNREADABLE", raw)

    def test_reached_not_granted_and_granted_never_reached(self):
        fp, _ = self.run_fp(self.build_home())
        rng = [r["root"] for r in fp["reached_not_granted"]]
        self.assertTrue(any("elsewhere" in r for r in rng), rng)
        self.assertFalse(any(r.endswith("work/a.txt") for r in rng))       # inside the session cwd
        self.assertTrue(any(g["root"].endswith("granted-unused") for g in fp["granted_never_reached"]))
        self.assertEqual(fp["skipped_lines"], 1)
        write_row = next(r for r in fp["reach"] if r["root"].endswith("elsewhere/out.txt"))
        self.assertEqual(write_row["write"], 1)

    def test_no_secret_command_text_or_content_in_output(self):
        _, raw = self.run_fp(self.build_home())
        self.assertNotIn(FAKE_KEY, raw)
        self.assertNotIn("Bearer", raw)
        self.assertNotIn("curl", raw)
        self.assertNotIn("BODY-TEXT-NEVER-PRINTED", raw)
        self.assertIn("dl.bin", raw)                                       # the path itself survives

    def test_orphaned_project_and_worktree(self):
        home = self.build_home()
        gone = self.tmp / "deleted-project"
        (home / "projects" / "p2").mkdir()
        (home / "projects" / "p2" / "s2.jsonl").write_text(
            json.dumps({"type": "user", "cwd": str(gone)}) + "\n", encoding="utf-8")
        wt = self.tmp / "work" / ".claude" / "worktrees" / "agent-x"
        wt.mkdir(parents=True)
        (wt / ".git").write_text("gitdir: " + str(self.tmp / "missing-gitdir") + "\n", encoding="utf-8")
        fp, _ = self.run_fp(home)
        kinds = {o["kind"] for o in fp["orphans"]}
        self.assertIn("project-transcripts", kinds)
        self.assertIn("worktree", kinds)

    SID = "11111111-2222-4333-8444-5555555555%02d"

    def temp_home(self):
        """A home with one live session (id 01) under project p1, and an empty Claude temp folder."""
        home = self.build_home()
        (home / "projects" / "p1" / f"{self.SID % 1}.jsonl").write_text("{}\n", encoding="utf-8")
        temp = self.tmp / "claude-temp"
        temp.mkdir()
        return home, temp

    def scratch(self, folder, days):
        """A scratch folder whose one file, two levels down, was last written `days` ago."""
        deep = folder / "scratchpad" / "deep"
        deep.mkdir(parents=True)
        (deep / "f.txt").write_text("x" * 10, encoding="utf-8")
        old = time.time() - days * 86400
        for p in (deep / "f.txt", deep, deep.parent, folder):
            os.utime(p, (old, old))
        return folder

    def orphan_rows(self, home, temp):
        fp, _ = self.run_fp(home, "--temp", str(temp))
        return {o["path"].rsplit("/", 1)[-1]: o for o in fp["orphans"]}

    def test_scratch_by_project_name_needs_no_transcript_and_seven_days(self):
        home, temp = self.temp_home()
        for n, days in ((1, 30), (2, 30), (3, 2)):
            self.scratch(temp / "p1" / (self.SID % n), days)
        rows = self.orphan_rows(home, temp)
        self.assertNotIn(self.SID % 1, rows)                               # its transcript exists
        self.assertEqual(rows[self.SID % 2]["proposal"], "remove-folder")
        self.assertTrue(rows[self.SID % 3]["proposal"].startswith("none: "), rows)

    def test_a_young_file_protects_a_folder_with_an_old_date(self):
        home, temp = self.temp_home()
        d = self.scratch(temp / "p1" / (self.SID % 2), 30)
        os.utime(d / "scratchpad" / "deep" / "f.txt")
        os.utime(d, (1, 1))
        self.assertTrue(self.orphan_rows(home, temp)[self.SID % 2]["proposal"].startswith("none: "))

    def test_scratch_by_hash_folder_is_matched_on_the_session_id(self):
        home, temp = self.temp_home()
        for n in (1, 2):
            self.scratch(temp / "0123456789abcdef" / (self.SID % n), 30)
        rows = self.orphan_rows(home, temp)
        self.assertNotIn(self.SID % 1, rows)                               # live, under another folder name
        self.assertEqual(rows[self.SID % 2]["proposal"], "remove-folder")

    def test_numbered_scratch_folders_get_a_size_and_no_proposal(self):
        home, temp = self.temp_home()
        for n in ("584536809800", "584536809801"):
            self.scratch(temp / "s" / n, 30)
        rows = self.orphan_rows(home, temp)
        self.assertEqual(list(rows), ["s"])
        self.assertEqual(rows["s"]["proposal"], "none: owner unknown")
        self.assertEqual((rows["s"]["folders"], rows["s"]["bytes"]), (2, 20))

    def test_a_folder_not_named_like_a_session_has_no_known_owner(self):
        home, temp = self.temp_home()
        self.scratch(temp / "p1" / "bundled-skills", 30)
        self.assertEqual(self.orphan_rows(home, temp)["bundled-skills"]["proposal"], "none: owner unknown")

    def test_summary_counts_only_rows_with_a_proposal(self):
        home, temp = self.temp_home()
        self.scratch(temp / "s" / "584536809800", 30)
        self.scratch(temp / "p1" / (self.SID % 2), 30)
        code, out, err = run(footprint.main, ["--claude-home", str(home), "--temp", str(temp), "--claude-json",
                                              str(self.tmp / "none.json"), "--json", str(self.tmp / "o.json")])
        self.assertEqual(code, 0, err)
        self.assertIn("1 orphans (10 B)", out)

    def test_a_source_on_a_missing_drive_is_offline_not_gone(self):
        free = next(c for c in "qxyzwvutsrponm" if not os.path.exists(c + ":/")) + ":/"
        home = self.build_home()
        (home / "projects" / "p2").mkdir()
        (home / "projects" / "p2" / "s2.jsonl").write_text(
            json.dumps({"type": "user", "cwd": free + "work"}) + "\n", encoding="utf-8")
        cj = self.tmp / "cj.json"
        cj.write_text(json.dumps({"projects": {free + "work": {}, str(self.tmp / "deleted"): {}}}), encoding="utf-8")
        fp, _ = self.run_fp(home, "--claude-json", str(cj))
        off = [o for o in fp["orphans"] if o["kind"] == "offline-source"]
        self.assertEqual(len(off), 2, fp["orphans"])
        self.assertEqual({o["proposal"] for o in off}, {"none: the drive is not connected"})
        self.assertEqual([o["proposal"] for o in fp["orphans"] if o["kind"] == "claude-json-entry"], ["purge"])

    def test_local_settings_beside_the_user_file_grant_nothing(self):
        """Claude reads settings.local.json from a project's .claude folder only."""
        home = self.build_home()
        (home / "settings.local.json").write_text(json.dumps(
            {"permissions": {"additionalDirectories": [str(self.tmp / "elsewhere")]}}), encoding="utf-8")
        fp, _ = self.run_fp(home)
        self.assertFalse([g for g in fp["grants"] if g["root"].endswith("elsewhere")], fp["grants"])
        self.assertTrue([r for r in fp["reached_not_granted"] if "elsewhere" in r["root"]])

    def test_a_slash_rule_starts_at_the_folder_of_its_settings_file(self):
        home = self.build_home()
        (home / "settings.json").write_text(json.dumps(
            {"permissions": {"allow": ["Read(/notes/**)", "Read(loose/**)"]}}), encoding="utf-8")
        fp, _ = self.run_fp(home)
        roots = [g["root"] for g in fp["grants"] if g["kind"] == "allow Read"]
        self.assertEqual(len([r for r in roots if r.endswith(home.name + "/notes")]), 1, fp["grants"])
        self.assertFalse([r for r in roots if r.endswith("loose")], fp["grants"])   # depends on the working folder

    def allow_in_project(self, rules):
        """One session in the work folder, whose project file allows these rules. Returns the report."""
        home = self.build_home()
        (self.tmp / "work" / ".claude").mkdir()
        (self.tmp / "work" / ".claude" / "settings.json").write_text(
            json.dumps({"permissions": {"allow": rules}}), encoding="utf-8")
        return self.run_fp(home)[0]

    def slash_form(self, name):
        return perm_common.drive_form(str(self.tmp / name)) if os.name == "nt" else f"/{self.tmp / name}"

    def test_only_a_read_or_an_edit_path_rule_grants_a_root(self):
        tools = ("Read", "Edit", "Write", "Glob", "Grep", "NotebookEdit", "MultiEdit")
        folders = {t: "elsewhere" if t == "Write" else f"for-{t.lower()}" for t in tools}   # elsewhere is reached
        fp = self.allow_in_project([f"{t}({self.slash_form(n)}/**)" for t, n in folders.items()])
        got = [(g["kind"], g["root"].rsplit("/", 1)[-1]) for g in fp["grants"] if g["kind"].startswith("allow")]
        self.assertEqual(sorted(got), [("allow Edit", "for-edit"), ("allow Read", "for-read")])
        self.assertTrue([r for r in fp["reached_not_granted"] if r["root"].endswith("elsewhere/out.txt")])

    def test_every_path_form_of_a_read_or_an_edit_rule_grants(self):
        fp = self.allow_in_project([f"{tool}({s}/**)" for tool in ("Read", "Edit") for s in (
            self.slash_form("one"), "~/two", "/three", "./four", "five")] + ["Read(*)", "Edit(*)", "Grep(-i:true)"])
        for tool in ("Read", "Edit"):
            got = [g["root"] for g in fp["grants"] if g["kind"] == f"allow {tool}"]
            for end in ("/one", "~/two", "/work/three", "/work/four", "/work/five", "/work"):
                self.assertEqual(len([r for r in got if r.endswith(end)]), 1, (end, got))
            self.assertEqual(len(got), 6, got)
        self.assertFalse([g for g in fp["grants"] if g["kind"] == "allow Grep"], fp["grants"])

    def two_events(self, rule):
        """A read of docs/a.txt and a write of docs/b.json, with one allow rule in the project. Returns docs' row."""
        home = self.build_home()
        use = [{"type": "tool_use", "name": n, "input": {"file_path": str(self.tmp / "docs" / f)}}
               for n, f in (("Read", "a.txt"), ("Write", "b.json"))]
        (home / "projects" / "p1" / "s1.jsonl").write_text(json.dumps(
            {"cwd": str(self.tmp / "work"), "timestamp": "2999-01-01T00:00:00Z", "message": {"content": use}}) + "\n",
            encoding="utf-8")
        (self.tmp / "work" / ".claude").mkdir()
        (self.tmp / "work" / ".claude" / "settings.json").write_text(
            json.dumps({"permissions": {"allow": [rule]}}), encoding="utf-8")
        docs = footprint.redact(footprint.norm(str(self.tmp / "docs")))
        depth = len([s for s in docs.split("/") if s and s != "~"])
        fp, _ = self.run_fp(home, "--depth", str(depth))
        self.assertEqual([r["root"] for r in fp["reached_not_granted"]], [r["root"] for r in fp["reach"]])
        return fp["reach"][0]

    def test_folders_under_home_are_counted_from_home(self):
        """Counted from the drive, three folders end at the home folder itself: every reach in it was one row."""
        home = footprint.norm(os.path.expanduser("~")).rstrip("/")
        self.assertEqual(footprint.root_of(f"{home}/.claude/hooks/a/b.py", 3), f"{home}/.claude/hooks/a")
        self.assertEqual(footprint.root_of(f"{home}/.ssh/config", 1), f"{home}/.ssh")
        self.assertEqual(footprint.root_of(home, 3), home)
        self.assertEqual(footprint.root_of("/srv/one/two/three", 3), "/srv/one/two")

    def test_a_read_allow_never_covers_a_write(self):
        self.assertEqual(self.two_events(f"Read({self.slash_form('docs')}/**)")["not_granted"], {"write": 1})

    def test_a_rule_covers_only_what_its_whole_pattern_matches(self):
        self.assertEqual(self.two_events(f"Edit({self.slash_form('docs')}/*.txt)")["not_granted"], {"read": 1, "write": 1})

    def test_one_project_never_covers_the_reach_of_another(self):
        home = self.build_home()
        (home / "projects" / "p2").mkdir()
        (home / "projects" / "p2" / "s2.jsonl").write_text(
            json.dumps({"type": "user", "cwd": str(self.tmp / "elsewhere")}) + "\n", encoding="utf-8")
        fp, _ = self.run_fp(home)
        self.assertTrue([r for r in fp["reached_not_granted"] if r["root"].endswith("elsewhere/out.txt")], fp["reach"])

    def test_shell_paths_drop_secrets_and_urls(self):
        drive = "q" + ":/"   # built at runtime
        toks = footprint.shell_paths(f"x --key={FAKE_KEY} https://example.org/a {drive}data/file.txt ~/notes")
        self.assertEqual(toks, [drive + "data/file.txt", "~/notes"])

    def test_old_transcripts_outside_window_are_ignored(self):
        home = self.build_home()
        f = home / "projects" / "p1" / "s1.jsonl"
        os.utime(f, (1, 1))
        fp, _ = self.run_fp(home)
        self.assertEqual(fp["events"], 0)


class LoadsTests(Base):
    MARK = "BODY-MARKER-NEVER-PRINTED"

    def skill(self, folder: Path, name: str, body: str = "same", fm: str | None = None):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "SKILL.md").write_text(f"---\nname: {fm or name}\ndescription: d\n---\n{self.MARK} {body}\n",
                                         encoding="utf-8")

    def fixture(self):
        home, proj = self.tmp / "home", self.tmp / "proj"
        us = home / "skills"
        self.skill(us / "twin-stale", "twin-stale", "new")
        self.skill(us / "twin-off", "twin-off")
        self.skill(us / "twin-open", "twin-open")
        self.skill(us / "dual", "dual")
        self.skill(us / "scoped", "scoped", "user")
        self.skill(us / "plugged", "plugged")
        self.skill(us / "quiet", "quiet")
        self.skill(self.tmp / "repo" / "linked", "linked")
        make_link(self.tmp / "repo" / "linked", us / "linked")
        self.skill(us / "other-folder", "x", fm="dual")                  # two folders, one SKILL.md name
        self.skill(proj / ".claude" / "skills" / "scoped", "scoped", "project")
        acct = us / "synced" / "acct"
        for n, body in [("twin-stale", "old"), ("twin-off", "same"), ("twin-open", "same"),
                        ("retired-one", "r"), ("companion", "c"), ("pdf", "p")]:
            self.skill(acct / n, n, body)
        man = [{"name": n, "source": "plugin", "creatorType": "user"}
               for n in ("twin-stale", "twin-off", "twin-open", "retired-one", "companion")]
        man.append({"name": "pdf", "source": "anthropic", "creatorType": "anthropic"})
        (acct / "manifest.json").write_text(json.dumps({"skills": man}), encoding="utf-8")
        inst = home / "plugins" / "cache" / "mk" / "plug" / "1.0.0"
        self.skill(inst / "skills" / "plugged", "plugged")
        (inst / ".claude-plugin").mkdir(parents=True)
        (inst / ".claude-plugin" / "plugin.json").write_text('{"name": "plug"}', encoding="utf-8")
        off_inst = home / "plugins" / "cache" / "mk" / "offplug" / "1.0.0"
        self.skill(off_inst / "skills" / "quiet", "quiet")
        (home / "plugins" / "installed_plugins.json").write_text(json.dumps({"version": 2, "plugins": {
            "plug@mk": [{"scope": "user", "installPath": str(inst), "version": "1.0.0"}],
            "offplug@mk": [{"scope": "user", "installPath": str(off_inst), "version": "1.0.0"}]}}),
            encoding="utf-8")
        (home / "settings.json").write_text(json.dumps({
            "skillOverrides": {"anthropic-skills:twin-off": "off", "keep-me": "name-only"},
            "enabledPlugins": {"plug@mk": True, "offplug@mk": False}}), encoding="utf-8")
        return home, proj

    def test_kinds_handled_and_settings_block(self):
        home, proj = self.fixture()
        code, out, _ = run(loads.main, ["--home", str(home), "--project", str(proj),
                                        "--retired", "retired-one", "--json", "-"])
        d = json.loads(out)
        rows = {r["skill"]: r for r in d["rows"]}
        self.assertEqual(code, 1)
        self.assertEqual(rows["twin-stale"]["kinds"], [1, 5])
        self.assertEqual(rows["twin-stale"]["bodies"], "differ")
        self.assertEqual(rows["twin-off"]["status"], "handled")
        self.assertTrue(rows["twin-off"]["handled"])
        self.assertEqual(rows["twin-open"]["status"], "finding")
        self.assertEqual(rows["retired-one"]["status"], "finding")
        self.assertEqual(rows["companion"]["status"], "review")
        self.assertEqual(rows["plugged"]["kinds"], [3])
        self.assertIn("claude plugin uninstall plug@mk", rows["plugged"]["fix"][0])
        self.assertIn(4, rows["scoped"]["kinds"])
        self.assertIn(4, rows["dual"]["kinds"])
        for absent in ("pdf", "quiet", "linked"):                     # built-in, disabled plugin, junction
            self.assertNotIn(absent, rows)
        block = d["settings_block"]["skillOverrides"]
        self.assertEqual(block["keep-me"], "name-only")                  # existing entries kept
        for k in ("twin-off", "twin-stale", "twin-open", "retired-one"):
            self.assertEqual(block[f"anthropic-skills:{k}"], "off")
        self.assertNotIn("anthropic-skills:companion", block)
        self.assertNotIn(self.MARK, out)
        settings = json.loads((home / "settings.json").read_text(encoding="utf-8"))
        self.assertNotIn("anthropic-skills:twin-open", settings["skillOverrides"])   # never writes

    def surface_home(self, name, install_body, synced_body):
        """An installed plugin and its claude.ai-synced copy, plus an old-generation folder."""
        home = self.tmp / "surface"
        inst = home / "plugins" / "cache" / "mk" / "pack" / "1.0.0"
        (inst / "skills" / name).mkdir(parents=True, exist_ok=True)
        (inst / "skills" / name / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: {'d' * 400}\n---\n{install_body}\n", encoding="utf-8")
        (home / "plugins" / "installed_plugins.json").write_text(json.dumps({"version": 2, "plugins": {
            "pack@mk": [{"scope": "user", "installPath": str(inst), "version": "1.0.0"}]}}), encoding="utf-8")
        acct = home / "plugins" / "synced" / "acct"
        for folder, body in (("pack~g2", synced_body), ("pack", "old generation")):
            (acct / folder / "skills" / name).mkdir(parents=True, exist_ok=True)
            (acct / folder / "skills" / name / "SKILL.md").write_text(
                f"---\nname: {name}\ndescription: {'d' * 400}\n---\n{body}\n", encoding="utf-8")
        (acct / "manifest.json").write_text(json.dumps(
            {"plugins": [{"name": "pack", "generation": 2}]}), encoding="utf-8")
        (home / "settings.json").write_text("{}", encoding="utf-8")
        return home

    def loads_json(self, home):
        code, out, _ = run(loads.main, ["--home", str(home), "--project", str(self.tmp), "--json", "-"])
        return code, json.loads(out)

    def test_installed_and_synced_plugin_is_not_a_double_load(self):
        code, d = self.loads_json(self.surface_home("wright", "new", "old"))
        row = d["rows"][0]
        self.assertEqual(row["kinds"], [5, 6])
        self.assertEqual(row["status"], "stale")
        self.assertEqual(len(row["sources"]), 2)                         # the old generation is not read
        self.assertFalse([f for f in row["fix"] if "claude plugin uninstall" in f])
        self.assertTrue([n for n in d["not_checked"] if "old synced plugin folder" in n])
        self.assertEqual(code, 1)

    def test_a_renamed_plugin_leaves_stale_and_missing_enabled_ids(self):
        # observation 0602: enabledPlugins kept the old id; the new install read as disabled.
        home = self.surface_home("wright", "same", "same")
        reg = json.loads((home / "plugins" / "installed_plugins.json").read_text(encoding="utf-8"))
        installed = sorted(reg["plugins"])
        (home / "settings.json").write_text(json.dumps(
            {"enabledPlugins": {"oldname@mk": True, "pack@synced": True}}), encoding="utf-8")
        _, d = self.loads_json(home)
        self.assertTrue(d["plugin_ids"]["checked"])
        self.assertEqual(d["plugin_ids"]["enabled_not_installed"], ["oldname@mk"])
        self.assertEqual(d["plugin_ids"]["installed_not_enabled"], installed)
        (home / "settings.json").write_text(json.dumps(
            {"enabledPlugins": {k: True for k in installed}}), encoding="utf-8")
        _, d = self.loads_json(home)
        self.assertEqual(d["plugin_ids"]["enabled_not_installed"], [])
        self.assertEqual(d["plugin_ids"]["installed_not_enabled"], [])

    def test_a_local_mcp_server_running_a_plugin_servers_script_is_a_twin(self):
        # observation 0689: a local-scope `godot` server ran the pack's own script beside the plugin's.
        home = self.surface_home("wright", "same", "same")
        inst = home / "plugins" / "cache" / "mk" / "pack" / "1.0.0"
        (inst / ".mcp.json").write_text(json.dumps({"mcpServers": {"godot": {
            "command": "python", "args": ["${CLAUDE_PLUGIN_ROOT}/scripts/godot_mcp_server.py"]}}}),
            encoding="utf-8")
        _, d = self.loads_json(home)
        self.assertEqual(d["mcp_twins"], [])
        self.assertTrue([n for n in d["not_checked"] if ".claude.json" in n])
        (home / ".claude.json").write_text(json.dumps({
            "mcpServers": {"other": {"command": "node", "args": ["/x/dist/index.js"]}},
            "projects": {"/some/repo": {"mcpServers": {"godot": {
                "command": "python", "args": ["/checkout/packs/gamedev/plugins/godot-mcp/scripts/godot_mcp_server.py"]
            }}}}}), encoding="utf-8")
        code, d = self.loads_json(home)
        self.assertEqual(code, 1)
        self.assertEqual([(t["name"], t["scope"], t["plugin"], t["fix"]) for t in d["mcp_twins"]],
                         [("godot", "local", "pack@mk", "claude mcp remove godot -s local")])

    def test_installed_and_synced_plugin_same_body_is_handled(self):
        code, d = self.loads_json(self.surface_home("wright", "same", "same"))
        self.assertEqual(d["rows"][0]["kinds"], [6])
        self.assertEqual(d["rows"][0]["status"], "handled")
        self.assertEqual(code, 0)

    def test_two_plugin_names_stay_a_double_load(self):
        home = self.surface_home("wright", "same", "same")
        inst = home / "plugins" / "cache" / "mk" / "featured" / "1.0.0"
        (inst / "skills" / "wright").mkdir(parents=True)
        (inst / "skills" / "wright" / "SKILL.md").write_text("---\nname: wright\n---\nsame\n", encoding="utf-8")
        reg = home / "plugins" / "installed_plugins.json"
        data = json.loads(reg.read_text(encoding="utf-8"))
        data["plugins"]["featured@mk"] = [{"scope": "user", "installPath": str(inst), "version": "1.0.0"}]
        reg.write_text(json.dumps(data), encoding="utf-8")
        code, d = self.loads_json(home)
        self.assertIn(3, d["rows"][0]["kinds"])
        self.assertEqual(d["rows"][0]["status"], "finding")
        self.assertIn("claude plugin uninstall featured@mk", d["rows"][0]["fix"][0])
        self.assertEqual(code, 1)

    def test_a_lone_copy_beside_a_pack_is_the_only_removal_named(self):
        home = self.surface_home("wright", "same", "same")
        acct = home / "plugins" / "synced" / "acct"
        packs = (home / "plugins" / "cache" / "mk" / "pack" / "1.0.0", acct / "pack~g2")
        for folder, name in [(p, "other") for p in packs] + [(acct / "solo~g1", "wright")]:
            (folder / "skills" / name).mkdir(parents=True)
            (folder / "skills" / name / "SKILL.md").write_text(f"---\nname: {name}\n---\nsame\n", encoding="utf-8")
        (acct / "manifest.json").write_text(json.dumps({"plugins": [
            {"name": "pack", "generation": 2}, {"name": "solo", "generation": 1}]}), encoding="utf-8")
        _, d = self.loads_json(home)
        row = {r["skill"]: r for r in d["rows"]}["wright"]
        self.assertIn(3, row["kinds"])
        self.assertIn("remove solo on claude.ai", row["fix"][0])
        self.assertNotIn("pack", row["fix"][0])

    def test_two_packs_say_what_else_would_go(self):
        home = self.surface_home("wright", "same", "same")
        big = home / "plugins" / "cache" / "mk" / "big" / "1.0.0"
        for folder, name in ((big, "wright"), (big, "b2"), (big, "b3"),
                             (home / "plugins" / "cache" / "mk" / "pack" / "1.0.0", "other"),
                             (home / "plugins" / "synced" / "acct" / "pack~g2", "other")):
            (folder / "skills" / name).mkdir(parents=True)
            (folder / "skills" / name / "SKILL.md").write_text(f"---\nname: {name}\n---\nsame\n", encoding="utf-8")
        reg = home / "plugins" / "installed_plugins.json"
        data = json.loads(reg.read_text(encoding="utf-8"))
        data["plugins"]["big@mk"] = [{"scope": "user", "installPath": str(big), "version": "1.0.0"}]
        reg.write_text(json.dumps(data), encoding="utf-8")
        _, d = self.loads_json(home)
        fix = {r["skill"]: r for r in d["rows"]}["wright"]["fix"][0]
        self.assertIn("claude plugin uninstall big@mk (2 other skills go with it)", fix)
        self.assertLess(fix.index("pack@mk"), fix.index("big@mk"))

    def test_the_desktop_apps_own_copies_are_named_as_not_checked(self):
        home = self.surface_home("wright", "same", "same")
        _, d = self.loads_json(home)
        self.assertIn("copies the desktop app passes in", d["not_checked"])
        _, out, _ = run(loads.main, ["--home", str(home), "--project", str(self.tmp)])
        self.assertRegex(out, "not checked: .*copies the desktop app passes in")

    def test_machine_skill_on_claude_ai_is_a_review_row(self):
        code, d = self.loads_json(self.surface_home("rw-warden-keeper", "same", "same"))
        row = d["rows"][0]
        self.assertEqual(row["kinds"], [6, 7])
        self.assertEqual(row["status"], "review")
        self.assertTrue([f for f in row["fix"] if "Cowork" in f and "NOT-RUN" in f])
        self.assertEqual(code, 0)                                        # a choice, never a failure

    def test_machine_skill_only_local_is_not_flagged(self):
        home = self.tmp / "local"
        (home / "skills" / "rw-localops-runner").mkdir(parents=True)
        (home / "skills" / "rw-localops-runner" / "SKILL.md").write_text(
            "---\nname: rw-localops-runner\n---\nx\n", encoding="utf-8")
        code, d = self.loads_json(home)
        self.assertEqual(d["rows"], [])
        self.assertEqual(code, 0)

    def test_listing_cost_counts_one_label_once_and_skips_what_is_off(self):
        _, d = self.loads_json(self.surface_home("wright", "new", "old"))
        self.assertEqual(d["listing"]["copies"], 1)                      # one label, one listing entry
        self.assertEqual(d["listing"]["tokens_est"], 135)                # (400 description + 6 name) / 3
        home = self.tmp / "offhome"
        for name in ("kept", "hidden"):
            folder = home / "skills" / "synced" / "acct" / name
            folder.mkdir(parents=True)
            (folder / "SKILL.md").write_text(
                f"---\nname: {name}\ndescription: >\n  {'d' * 80}\n  {'d' * 79}\n---\nx\n", encoding="utf-8")
        (home / "skills" / "synced" / "acct" / "manifest.json").write_text(json.dumps(
            {"skills": [{"name": "kept", "creatorType": "user"}, {"name": "hidden", "creatorType": "user"}]}),
            encoding="utf-8")
        (home / "settings.json").write_text(json.dumps(
            {"skillOverrides": {"anthropic-skills:hidden": "off"}}), encoding="utf-8")
        _, d = self.loads_json(home)
        self.assertEqual(d["listing"]["copies"], 1)
        self.assertEqual(d["listing"]["tokens_est"], 54)                 # 160 folded chars + 4 name, / 3

    def in_place_home(self, checkout_body, cache_body, synced_body):
        """A local-path marketplace: the checkout loads in place and installPath holds an old cache."""
        home = self.surface_home("wright", cache_body, synced_body)
        market = self.tmp / "market"
        (market / ".claude-plugin").mkdir(parents=True, exist_ok=True)
        (market / ".claude-plugin" / "marketplace.json").write_text(json.dumps(
            {"plugins": [{"name": "pack", "source": "./packs/pack"}]}), encoding="utf-8")
        skill = market / "packs" / "pack" / "skills" / "wright"
        skill.mkdir(parents=True, exist_ok=True)
        (skill / "SKILL.md").write_text(
            f"---\nname: wright\ndescription: {'d' * 400}\n---\n{checkout_body}\n", encoding="utf-8")
        (home / "plugins" / "known_marketplaces.json").write_text(json.dumps({"mk": {
            "source": {"source": "directory", "path": str(market)}, "installLocation": str(market)}}),
            encoding="utf-8")
        return home

    def test_local_path_marketplace_compares_the_checkout_not_the_old_cache(self):
        code, d = self.loads_json(self.in_place_home("new", "old cache", "new"))
        self.assertEqual(d["rows"][0]["kinds"], [6])
        self.assertEqual(d["rows"][0]["status"], "handled")
        self.assertEqual(code, 0)
        code, d = self.loads_json(self.in_place_home("new", "new", "behind"))
        self.assertEqual(d["rows"][0]["status"], "stale")

    def test_synced_plugin_set_false_does_not_load(self):
        home = self.surface_home("wright", "new", "old")
        (home / "settings.json").write_text(json.dumps({"enabledPlugins": {"pack@synced": False}}), encoding="utf-8")
        code, d = self.loads_json(home)
        self.assertEqual(d["rows"], [])                                  # one live copy left
        self.assertEqual(code, 0)

    def listing_home(self, name, frontmatter, settings):
        home = self.tmp / f"listing-{name}"
        (home / "skills" / name).mkdir(parents=True)
        (home / "skills" / name / "SKILL.md").write_text(
            f"---\nname: {name}\n{frontmatter}---\nx\n", encoding="utf-8")
        (home / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
        return home

    def test_listing_counts_when_to_use_and_flags_the_per_skill_cap(self):
        fm = f"description: {'d' * 1000}\nwhen_to_use: {'w' * 600}\n"
        _, d = self.loads_json(self.listing_home("capped", fm, {}))
        self.assertEqual(d["listing"]["over_cap"], ["capped"])           # 1,600 combined, past 1,536
        self.assertEqual(d["listing"]["tokens_est"], (1536 + 6) // 3)    # the listing shows at most the cap

    def test_listing_respects_name_only_and_manual_only_skills(self):
        fm = f"description: {'d' * 300}\n"
        _, d = self.loads_json(self.listing_home("quiet", fm, {"skillOverrides": {"quiet": "name-only"}}))
        self.assertEqual(d["listing"]["tokens_est"], 5 // 3)
        _, d = self.loads_json(self.listing_home("manual", fm + "disable-model-invocation: true\n", {}))
        self.assertEqual(d["listing"]["copies"], 0)                      # not in context at all

    def test_listing_compares_against_the_budget(self):
        fm = f"description: {'d' * 900}\n"
        home = self.listing_home("big", fm, {"skillListingBudgetFraction": 0.001})
        _, d = self.loads_json(home)
        self.assertEqual(d["listing"]["budget_fraction"], 0.001)
        self.assertEqual(d["listing"]["budget_tokens"], {"200k": 200, "1m": 1000})
        self.assertEqual(d["listing"]["over_budget"], ["200k"])

    def test_table_and_missing_sources(self):
        home = self.tmp / "bare"
        home.mkdir()
        code, out, _ = run(loads.main, ["--home", str(home), "--project", str(self.tmp)])
        self.assertEqual(code, 0)
        self.assertIn("not checked:", out)
        self.assertIn("synced skills manifest", out)
        code, _, err = run(loads.main, ["--home", str(self.tmp / "nope")])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
