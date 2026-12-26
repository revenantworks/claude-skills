"""Tests for tools/ci_local.py. No test runs a real step: every step goes through a fake runner."""
import io
import re
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ci_local  # noqa: E402


def make_tree(root: Path) -> None:
    for pack in ("foundation", "warden"):
        (root / "packs" / pack / ".claude-plugin").mkdir(parents=True)
        (root / "packs" / pack / ".claude-plugin" / "plugin.json").write_text("{}")
    (root / "mods" / "vigil" / ".claude-plugin").mkdir(parents=True)
    (root / "mods" / "vigil" / ".claude-plugin" / "plugin.json").write_text("{}")
    s = root / "packs" / "foundation" / "skills" / "m-one" / "scripts"
    s.mkdir(parents=True)
    (s / "test_one.py").write_text("")
    w = root / "packs" / "warden" / "skills" / "w-one" / "scripts"
    w.mkdir(parents=True)
    (w / "test_w.py").write_text("")
    (root / "packs" / "foundation" / "skills" / "m-two").mkdir(parents=True)


class Fake:
    def __init__(self, answers=None):
        self.answers = answers or {}
        self.calls = []

    def __call__(self, step):
        self.calls.append(step.name)
        return self.answers.get(step.name, (0, "Ran 3 tests in 0.1s\n\nOK\n"))


class Steps(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        make_tree(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def names(self, **kw):
        return [s.name for s in ci_local.plan(self.root, which=kw.get("which", lambda n: n))]

    def test_order_follows_the_read_only_list(self):
        names = self.names()
        self.assertEqual(names[:4], ["build-check", "tools-tests", "warden-suites", "pii-tree"])
        self.assertLess(names.index("pii-tree"), names.index("name-leak"))
        self.assertIn("mods-sync", names)
        self.assertIn("validate:packs/foundation", names)
        self.assertIn("validate:mods/vigil", names)
        self.assertEqual(names[-1], "suite:m-one")

    def test_the_pii_step_reads_the_commit_identities_too(self):
        pii = [s for s in ci_local.plan(self.root, which=lambda n: n) if s.name == "pii-tree"][0]
        self.assertEqual(pii.cmd[2:], ["--tree", "--identities"])

    def test_member_suites_skip_warden_and_folders_without_tests(self):
        names = self.names()
        self.assertNotIn("suite:w-one", names)
        self.assertNotIn("suite:m-two", names)

    def test_opt_in_plugin_suites_run_for_every_pack(self):
        for pack, name, tested in (("foundation", "p-one", True), ("warden", "p-two", True),
                                   ("foundation", "p-bare", False)):
            d = self.root / "packs" / pack / "plugins" / name / "scripts"
            d.mkdir(parents=True)
            (d / ("test_p.py" if tested else "server.py")).write_text("")
        steps = {s.name: s for s in ci_local.plan(self.root, which=lambda n: n)}
        for pack, name in (("foundation", "p-one"), ("warden", "p-two")):
            s = steps[f"suite:{name}"]
            self.assertTrue(s.suite)
            self.assertEqual(s.cwd, self.root / "packs" / pack / "plugins" / name / "scripts")
        self.assertNotIn("suite:p-bare", steps)

    def test_every_tracked_plugin_test_file_has_a_step(self):
        """The real tree: no test file under packs/*/plugins/ sits outside the plan."""
        cwds = {s.cwd for s in ci_local.plan(which=lambda n: n) if s.suite}
        files = sorted(ci_local.ROOT.glob("packs/*/plugins/**/test_*.py"))
        self.assertTrue(files)
        self.assertEqual([f for f in files if f.parent not in cwds], [])

    def test_every_tracked_mod_test_file_has_a_step(self):
        """The real tree: shroud's Python tests ran in no check at all until 2026-12-23."""
        run = {(s.cwd / s.cmd[s.cmd.index("-s") + 1]).resolve() for s in ci_local.plan(which=lambda n: n)
               if s.suite and "-s" in s.cmd}
        files = sorted(ci_local.ROOT.glob("mods/**/test_*.py"))
        self.assertTrue(files)
        self.assertEqual([f for f in files if f.parent.resolve() not in run], [])

    def test_stored_hooks_get_their_suite_and_a_selftest_each(self):
        hooks = self.root / ".claude" / "hooks"
        hooks.mkdir(parents=True)
        (hooks / "guard.py").write_text('if "--selftest" in sys.argv: ...')
        (hooks / "plain.py").write_text("print(1)")
        (hooks / "test_guard.py").write_text('run(["--selftest"])')
        steps = {s.name: s for s in ci_local.plan(self.root, which=lambda n: n)}
        self.assertTrue(steps["suite:hooks"].suite)
        self.assertEqual(steps["selftest:guard"].cmd[1:], [str(hooks / "guard.py"), "--selftest"])
        self.assertFalse(steps["selftest:guard"].suite)   # it prints no unittest count
        self.assertNotIn("selftest:plain", steps)
        self.assertNotIn("selftest:test_guard", steps)

    def test_the_four_stored_hooks_have_a_selftest_step(self):
        names = {s.name for s in ci_local.plan(which=lambda n: n)}
        self.assertLessEqual({"suite:hooks", "selftest:dispatch_gate", "selftest:dispatch_ledger_guard",
                              "selftest:dispatch_budget_write", "selftest:usage_windows"}, names)

    def test_missing_tools_are_not_run(self):
        steps = ci_local.plan(self.root, which=lambda n: None if n in ("claude", "node") else n)
        nr = {s.name for s in steps if s.not_run}
        self.assertIn("validate:packs/foundation", nr)
        self.assertIn("vscode-node", nr)
        self.assertNotIn("build-check", nr)

    def test_the_warden_suites_need_the_programs_they_start(self):
        """Observation 0894: with no sed on PATH a warden test went red and read as a broken guard."""
        def reason(*gone):
            steps = ci_local.plan(self.root, which=lambda n: None if n in gone else n)
            self.assertEqual([s.name for s in steps if s.not_run and s.name != "warden-suites"], [])
            return [s.not_run for s in steps if s.name == "warden-suites"][0]
        self.assertEqual(reason(), "")
        self.assertEqual(reason("sed"), "sed not on PATH")
        self.assertEqual(reason("git"), "git not on PATH")
        self.assertEqual(reason("sed", "git"), "sed, git not on PATH")
        self.assertEqual(reason("bash"), "")   # no warden suite starts bash


class Parse(unittest.TestCase):
    def test_counts(self):
        log = "....\nRan 12 tests in 1.0s\n\nFAILED (failures=2, errors=1)\n"
        self.assertEqual(ci_local.counts(log), (12, 3))

    def test_counts_ok_and_none(self):
        self.assertEqual(ci_local.counts("Ran 1 test in 0s\n\nOK\n"), (1, 0))
        self.assertEqual(ci_local.counts("check: clean\n"), (None, 0))

    def test_skipped_reads_the_last_verdict_line(self):
        self.assertEqual(ci_local.skipped("Ran 9 tests in 1s\n\nOK (skipped=2)\n"), 2)
        self.assertEqual(ci_local.skipped("Ran 9 tests\n\nFAILED (failures=1, skipped=3, expected failures=1)\n"), 3)
        self.assertEqual(ci_local.skipped("Ran 9 tests\n\nOK (skipped=2)\nRan 4 tests\n\nOK\n"), 0)
        self.assertEqual(ci_local.skipped(" 206 pass\n 4 skip\n 0 fail\nRan 210 tests across 10 files.\n"), 4)
        self.assertEqual(ci_local.skipped("check: clean\n"), 0)

    def test_bun_failures_count(self):
        log = "(pass) a [1ms]\n(fail) b > c [1034ms]\n  AssertionError: x\n\n 206 pass\n 1 fail\nRan 207 tests across 10 files. [21s]\n"
        self.assertEqual(ci_local.counts(log), (207, 1))
        self.assertEqual(ci_local.counts(" 207 pass\n 0 fail\nRan 207 tests across 10 files.\n"), (207, 0))

    def test_failure_lines_name_the_failing_test(self):
        log = "\n".join(["(pass) a"] * 40 + ["(fail) b > c [1034ms]", "  AssertionError: x", "  Expected: < 1000"] + ["(pass) d"] * 40)
        got = ci_local.failure_lines(log)
        self.assertEqual(got[0], "(fail) b > c [1034ms]")
        self.assertIn("  Expected: < 1000", got)
        self.assertEqual(ci_local.failure_lines("(pass) a\nRan 1 test\n"), [])

    def test_expected_failures_are_not_failures(self):
        log = "Ran 5 tests in 0s\n\nFAILED (failures=1, expected failures=2)\n"
        self.assertEqual(ci_local.counts(log), (5, 1))


class WardenBudget(unittest.TestCase):
    def test_serial_ci_local_runs_warden_serially(self):
        self.assertEqual(ci_local.warden_jobs(1, 16), 1)

    def test_parallel_leaves_the_other_slots_their_cpus(self):
        self.assertEqual(ci_local.warden_jobs(6, 16), 11)
        self.assertEqual(ci_local.warden_jobs(6, 4), 1)

    def test_plan_passes_the_budget(self):
        with tempfile.TemporaryDirectory() as t:
            make_tree(Path(t))
            for jobs in (1, 6):
                w = [s for s in ci_local.plan(Path(t), which=lambda n: n, jobs=jobs)
                     if s.name == "warden-suites"][0]
                i = w.cmd.index("--jobs")
                self.assertEqual(w.cmd[i + 1], str(ci_local.warden_jobs(jobs, ci_local.cpus())))


class Main(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        make_tree(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def go(self, argv, fake, which=lambda n: n):
        out = io.StringIO()
        with redirect_stdout(out):
            rc = ci_local.main(argv, root=self.root, run=fake, which=which)
        return rc, out.getvalue()

    def test_all_green(self):
        rc, out = self.go([], Fake())
        self.assertEqual(rc, 0, out)
        self.assertIn("ci_local: PASS", out)

    def test_a_red_step_fails_and_every_step_still_runs(self):
        fake = Fake({"tools-tests": (1, "Ran 9 tests\n\nFAILED (failures=1)\n")})
        rc, out = self.go([], fake)
        self.assertEqual(rc, 1)
        self.assertIn("tools-tests: exit 1", out)
        live = [s.name for s in ci_local.plan(self.root, which=lambda n: n) if not s.not_run]
        self.assertEqual(sorted(fake.calls), sorted(live))
        self.assertIn("ci_local: FAIL", out)

    def test_a_line_carries_the_skips_and_the_time(self):
        fake = Fake({"tools-tests": (0, "Ran 9 tests in 1s\n\nOK (skipped=2)\n"), "mods-sync": (0, "clean\n")})
        _, out = self.go(["--only", "tools-tests", "mods-sync"], fake)
        self.assertRegex(out, r"(?m)^tools-tests: exit 0, 9 tests, 0 failures, 2 skipped, \d+\.\ds$")
        self.assertRegex(out, r"(?m)^mods-sync: exit 0, \d+\.\ds$")

    def test_the_five_slowest_steps_come_before_the_verdict(self):
        order = ["warden-suites", "build-check", "pii-tree", "tools-tests", "mods-sync"]
        fake = Slow(slow={n: 0.9 - 0.15 * i for i, n in enumerate(order)})
        _, out = self.go([], fake)
        lines = out.splitlines()
        self.assertEqual(lines[-1], "ci_local: PASS")
        self.assertRegex(lines[-2], "^slowest: " + ", ".join(rf"{n} \d+\.\ds" for n in order) + "$")

    def test_zero_tests_is_a_failure(self):
        rc, out = self.go(["--only", "suite:m-one"], Fake({"suite:m-one": (0, "Ran 0 tests\n\nOK\n")}))
        self.assertEqual(rc, 1)
        self.assertIn("0 tests", out)

    def test_not_run_is_never_a_pass(self):
        rc, out = self.go([], Fake(), which=lambda n: None if n == "claude" else n)
        self.assertEqual(rc, ci_local.NOT_RUN)
        self.assertIn("NOT-RUN", out)
        self.assertNotIn("ci_local: PASS", out)

    def test_no_sed_leaves_the_warden_suites_not_run(self):
        fake = Fake()
        rc, out = self.go([], fake, which=lambda n: None if n == "sed" else n)
        self.assertEqual(rc, ci_local.NOT_RUN)
        self.assertIn("warden-suites: NOT-RUN (sed not on PATH)\n", out)
        self.assertNotIn("warden-suites", fake.calls)

    def test_name_leak_exit_3_is_not_run(self):
        rc, out = self.go(["--only", "name-leak"], Fake({"name-leak": (3, "no list\n")}))
        self.assertEqual(rc, ci_local.NOT_RUN)

    def test_skip_is_named_and_not_a_failure(self):
        rc, out = self.go(["--skip", "name-leak"], Fake())
        self.assertEqual(rc, 0)
        self.assertIn("name-leak: SKIPPED (--skip)", out)

    def test_unknown_step_name_is_an_error(self):
        with self.assertRaises(SystemExit):
            self.go(["--only", "nope"], Fake())

    def test_list_prints_steps_and_runs_nothing(self):
        fake = Fake()
        rc, out = self.go(["--list"], fake)
        self.assertEqual(rc, 0)
        self.assertEqual(fake.calls, [])
        self.assertIn("build-check", out)

    def test_jobs_1_runs_in_plan_order_one_at_a_time(self):
        fake = Slow()
        rc, out = self.go(["--jobs", "1"], fake)
        self.assertEqual(rc, 0, out)
        self.assertEqual(fake.calls, [s.name for s in ci_local.plan(self.root, which=lambda n: n)])
        self.assertEqual(fake.peak, 1)

    def test_parallel_is_bounded_and_output_keeps_plan_order(self):
        fake = Slow(slow={"build-check": 0.3})
        rc, out = self.go(["--jobs", "3"], fake)
        self.assertEqual(rc, 0, out)
        self.assertGreater(fake.peak, 1)
        self.assertLessEqual(fake.peak, 3)
        names = [s.name for s in ci_local.plan(self.root, which=lambda n: n)]
        printed = [ln.split(":")[0] if not ln.startswith(("validate:", "suite:"))
                   else ":".join(ln.split(":")[:2]) for ln in out.splitlines()
                   if ": exit" in ln]
        self.assertEqual(printed, names)

    def test_parallel_failure_still_prints_its_tail(self):
        fake = Slow(slow={"build-check": 0.2},
                    answers={"tools-tests": (1, "boom-line\nRan 9 tests\n\nFAILED (failures=1)\n")})
        rc, out = self.go(["--jobs", "4"], fake)
        self.assertEqual(rc, 1)
        self.assertIn("    boom-line", out)
        self.assertLess(out.index("build-check: exit"), out.index("tools-tests: exit 1"))

    def test_default_jobs(self):
        self.assertEqual(ci_local.default_jobs(), min(6, __import__("os").cpu_count() or 1))

    def test_jobs_below_one_is_an_error(self):
        with self.assertRaises(SystemExit):
            self.go(["--jobs", "0"], Fake())


class PluginTests(unittest.TestCase):
    """A mod gets `claude plugin test` where pack-ci's mods job runs it, right after its validate."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        make_tree(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def mod(self, name, files=()):
        d = self.root / "mods" / name
        (d / ".claude-plugin").mkdir(parents=True, exist_ok=True)
        (d / ".claude-plugin" / "plugin.json").write_text("{}")
        for rel, text in files:
            (d / rel).parent.mkdir(parents=True, exist_ok=True)
            (d / rel).write_text(text)

    def plan(self, which=lambda n: n):
        return {s.name: s for s in ci_local.plan(self.root, which=which)}, \
            [s.name for s in ci_local.plan(self.root, which=which)]

    def test_each_trigger_adds_the_step_after_validate(self):
        self.mod("hooked", [("hooks/hooks.json", "{}")])
        self.mod("mcp", [(".mcp.json", "{}")])
        self.mod("tooled", [("lib/a.ts", "$.tool.register({})")])
        self.mod("tested", [("tests/x.test.ts", "")])
        steps, names = self.plan()
        for m in ("hooked", "mcp", "tooled", "tested"):
            s = steps[f"test:mods/{m}"]
            self.assertEqual(s.cmd, ["claude", "plugin", "test", f"mods/{m}"])
            self.assertEqual(names.index(f"test:mods/{m}"), names.index(f"validate:mods/{m}") + 1)

    def test_a_plain_mod_gets_no_test_step(self):
        self.mod("plain", [("README.md", "registers no tool")])
        self.mod("tool-in-tests", [("tests/helper.ts", "tool.register(")])
        self.mod("vendored", [("node_modules/x/y.test.ts", "")])
        _, names = self.plan()
        for m in ("plain", "tool-in-tests", "vendored"):
            self.assertNotIn(f"test:mods/{m}", names)
        self.assertNotIn("test:mods/vigil", names)        # make_tree's vigil holds only a manifest

    def test_mcp_servers_in_the_manifest_counts(self):
        self.mod("inline", [(".claude-plugin/plugin.json", '{"mcpServers": {}}')])
        self.assertIn("test:mods/inline", self.plan()[1])

    def test_packs_get_no_test_step(self):
        (self.root / "packs" / "foundation" / "hooks").mkdir(parents=True)
        (self.root / "packs" / "foundation" / "hooks" / "hooks.json").write_text("{}")
        self.assertNotIn("test:packs/foundation", self.plan()[1])

    def test_no_claude_is_not_run(self):
        self.mod("hooked", [("hooks/hooks.json", "{}")])
        steps, _ = self.plan(which=lambda n: None if n == "claude" else n)
        self.assertEqual(steps["test:mods/hooked"].not_run, "claude not on PATH")

    def test_a_failed_validate_counts_its_type_errors(self):
        log = "x\n  ❯ line 1, column 2: error TS2339: a\n  ❯ line 3, column 4: error TS2322: b\n✘ failed\n"
        out = io.StringIO()
        with redirect_stdout(out):
            ci_local.main(["--only", "validate:mods/vigil"], root=self.root,
                          run=Fake({"validate:mods/vigil": (1, log)}), which=lambda n: n)
        self.assertRegex(out.getvalue(), r"validate:mods/vigil: exit 1, 2 type errors, \d+\.\ds -> FAIL")


class HostedSuites(unittest.TestCase):
    """The real tree against pack-ci.yml: a suite the hosted run leaves out is named there."""

    def lists(self):
        text = (ci_local.ROOT / ".github" / "workflows" / "pack-ci.yml").read_text(encoding="utf-8")
        hosted = set(re.findall(r"^ +((?:foundation|gamedev|localops|scribe)/(?:skills|plugins)/[\w-]+)(?: \\|; do)$",
                                text, re.M))
        rig = {w for line in re.findall(r"^ *# Rig-only: (.+)$", text, re.M) for w in line.split()}
        return hosted, rig

    def test_every_member_suite_is_hosted_or_named_rig_only(self):
        hosted, rig = self.lists()
        packs = ci_local.ROOT / "packs"
        suites = {s.cwd.parent.relative_to(packs).as_posix() for s in ci_local.plan(which=lambda n: n)
                  if s.suite and packs in s.cwd.parents}
        self.assertTrue(hosted and rig and suites)
        self.assertEqual({s for s in suites - hosted if s.rsplit("-", 1)[-1] not in rig}, set())
        self.assertEqual(hosted - suites, set(), "hosted, but no such suite in the tree")
        self.assertEqual({s for s in hosted if s.rsplit("-", 1)[-1] in rig}, set(), "in both lists")
        self.assertEqual(rig - {s.rsplit("-", 1)[-1] for s in suites}, set(), "rig-only, but no such suite")


class Drift(unittest.TestCase):
    """A validate failure under a Claude Code other than pack-ci's pin names the drift."""

    PIN = "      - run: npm install -g @anthropic-ai/claude-code@2.1.290\n"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        make_tree(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def pin(self):
        wf = self.root / ".github" / "workflows"
        wf.mkdir(parents=True)
        (wf / "pack-ci.yml").write_text("jobs:\n  mods:\n    steps:\n" + self.PIN)

    def go(self, local):
        fake = Fake({"validate:mods/vigil": (1, "✘ Validation failed\n"),
                     ci_local.VERSION_STEP: (0, f"{local} (Claude Code)\n")})
        out = io.StringIO()
        with redirect_stdout(out):
            rc = ci_local.main(["--only", "validate:mods/vigil"], root=self.root, run=fake,
                               which=lambda n: n)
        return rc, out.getvalue(), fake

    def test_pinned_claude_reads_pack_ci(self):
        self.pin()
        self.assertEqual(ci_local.pinned_claude(self.root), "2.1.290")

    def test_no_pin_file_is_none(self):
        self.assertIsNone(ci_local.pinned_claude(self.root))

    def test_validate_failure_names_the_drift(self):
        self.pin()
        rc, out, _ = self.go("2.1.323")
        self.assertEqual(rc, 1)
        self.assertIn("validate:mods/vigil: exit 1, Ns -> FAIL (claude drift: local 2.1.323, "
                      "pack-ci pins 2.1.290)", re.sub(r"\d+\.\ds", "Ns", out))
        self.assertIn("claude drift: local 2.1.323, pack-ci pins 2.1.290", out.splitlines()[-1])

    def test_matching_version_is_a_plain_fail(self):
        self.pin()
        rc, out, _ = self.go("2.1.290")
        self.assertEqual(rc, 1)
        self.assertNotIn("drift", out)

    def test_no_pin_is_a_plain_fail(self):
        rc, out, _ = self.go("2.1.323")
        self.assertEqual(rc, 1)
        self.assertNotIn("drift", out)

    def test_version_is_asked_only_when_a_validate_step_fails(self):
        self.pin()
        fake = Fake()
        with redirect_stdout(io.StringIO()):
            ci_local.main(["--only", "validate:mods/vigil"], root=self.root, run=fake,
                          which=lambda n: n)
        self.assertNotIn(ci_local.VERSION_STEP, fake.calls)


class Slow(Fake):
    """A thread-safe fake that sleeps per step and records the most steps at once."""

    def __init__(self, slow=None, answers=None):
        super().__init__(answers)
        self.slow = slow or {}
        self.lock = threading.Lock()
        self.now = self.peak = 0

    def __call__(self, step):
        with self.lock:
            self.now += 1
            self.peak = max(self.peak, self.now)
        time.sleep(self.slow.get(step.name, 0.02))
        with self.lock:
            self.now -= 1
        return super().__call__(step)


class Heartbeat(unittest.TestCase):
    """A step running past the interval gets a stderr line; stdout and the verdict never change."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        make_tree(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def go(self, argv, fake, interval):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(ci_local.os.environ, {ci_local.HEARTBEAT_ENV: interval}), \
                redirect_stdout(out), redirect_stderr(err):
            rc = ci_local.main(argv, root=self.root, run=fake, which=lambda n: n)
        return rc, out.getvalue(), err.getvalue()

    def test_a_slow_step_prints_a_heartbeat_to_stderr(self):
        rc, out, err = self.go(["--only", "build-check", "tools-tests"],
                               Slow(slow={"build-check": 0.4}), "0.1")
        self.assertEqual(rc, 0, out)
        self.assertIn("ci_local: build-check still running (0m00s)", err)
        self.assertNotIn("tools-tests still running", err)
        self.assertNotIn("still running", out)

    def test_the_verdict_and_summary_are_the_same_on_or_off(self):
        argv = ["--only", "build-check", "tools-tests", "--jobs", "2"]
        _, on, err_on = self.go(argv, Slow(slow={"build-check": 0.4}), "0.1")
        _, off, err_off = self.go(argv, Slow(slow={"build-check": 0.4}), "0")
        self.assertTrue(err_on)
        on, off = (re.sub(r"\d+\.\ds", "Ns", o) for o in (on, off))   # the times are each run's own
        self.assertEqual(on, off)
        self.assertIn("build-check: exit 0, 3 tests, 0 failures, Ns\n", on)
        self.assertTrue(on.endswith("ci_local: PASS\n"))

    def test_interval_0_prints_none(self):
        rc, out, err = self.go(["--only", "build-check"], Slow(slow={"build-check": 0.3}), "0")
        self.assertEqual(rc, 0, out)
        self.assertEqual(err, "")

    def test_parallel_names_each_running_step(self):
        rc, out, err = self.go(["--only", "build-check", "warden-suites", "--jobs", "2"],
                               Slow(slow={"build-check": 0.4, "warden-suites": 0.4}), "0.1")
        self.assertEqual(rc, 0, out)
        self.assertIn("ci_local: build-check still running", err)
        self.assertIn("ci_local: warden-suites still running", err)

    def test_a_bad_value_is_a_usage_error(self):
        for bad in ("abc", "-1", "nan"):
            with self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
                self.go(["--only", "build-check"], Fake(), bad)

    def test_interval_from_the_environment(self):
        self.assertEqual(ci_local.heartbeat_interval({}), 60.0)
        self.assertEqual(ci_local.heartbeat_interval({ci_local.HEARTBEAT_ENV: " "}), 60.0)
        self.assertEqual(ci_local.heartbeat_interval({ci_local.HEARTBEAT_ENV: "0"}), 0.0)
        self.assertEqual(ci_local.heartbeat_interval({ci_local.HEARTBEAT_ENV: "2.5"}), 2.5)
        for bad in ("abc", "-1", "nan", "inf"):
            with self.assertRaises(ValueError):
                ci_local.heartbeat_interval({ci_local.HEARTBEAT_ENV: bad})

    def test_one_line_per_interval_mark_with_minutes_and_seconds(self):
        t = [0.0]
        heart = ci_local.Heartbeat(60, now=lambda: t[0])
        err = io.StringIO()

        def run(step):
            for t[0] in (59.0, 240.0, 250.0, 300.0):
                heart.beat()
            return 0, ""

        with redirect_stderr(err):
            heart.wrap(run)(ci_local.Step("warden-suites", [], self.root))
            heart.beat()   # finished: no line
        self.assertEqual(err.getvalue().splitlines(),
                         ["ci_local: warden-suites still running (4m00s)",
                          "ci_local: warden-suites still running (5m00s)"])


if __name__ == "__main__":
    unittest.main()
