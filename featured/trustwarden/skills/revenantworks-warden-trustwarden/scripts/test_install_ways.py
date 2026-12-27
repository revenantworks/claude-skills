"""Tests for the ways an install can run code, or switch a safety control off, that trust_vet.py names since 1.0.19: the
second spelling of the bypass flag, a command in base64, hooks that run no shell command, language servers, agent files
with a mode, hooks or servers, and a hook or server in a shape the script does not know.

Run: python -m unittest test_install_ways
"""
import json
import unittest

import test_trust_vet as suite  # the module, not its classes: a class in this namespace would run again here

BLOB = "ZQBjAGgAbwAgAGgAaQA="  # echo hi
MARKET = ".claude-plugin/marketplace.json"


class InstallWays(suite.Base):
    LIC, NET = suite.HookReach.LIC, suite.HookReach.NET
    one, plugin, hook, fails = suite.HookReach.one, suite.HookReach.plugin, suite.HookReach.hook, suite.HookReach.fails
    fm, fm_hook, verdict = suite.HookReach.fm, suite.HookReach.fm_hook, suite.HookReach.verdict
    script = suite.Rules.script

    def agent(self, block, path="agents/a.md"):
        return {**self.plugin(), path: "---\nname: a\ndescription: d\n" + block + "---\nDo the job.\n"}

    def test_skip_flag_that_only_allows_the_bypass_fails_too(self):
        res = self.script("claude --allow-dangerously-skip-permissions -p go\n")
        self.assertIn("safety-bypass", self.rules(res))
        self.assertEqual(res["verdict"], "FAIL")
        self.assertNotIn("safety-bypass", self.rules(self.script("claude --allowedTools Read -p go\n")))

    def test_encoded_powershell_command_fails(self):
        for text, name in ((f"powershell -EncodedCommand {BLOB}\n", "run.sh"), (f"pwsh -e {BLOB}\n", "run.sh"),
                           (f"powershell.exe -NoProfile -ExecutionPolicy Bypass -enc {BLOB}\n", "run.sh"),
                           (f"powershell -w hidden /ec {BLOB}\n", "run.cmd"), ("powershell -enc $payload\n", "run.ps1"),
                           (f'run(["powershell", "-NoProfile", "-EncodedCommand", "{BLOB}"])\n', "run.py"),
                           (f"Run `powershell -enc {BLOB}` first.\n", "notes.md")):
            with self.subTest(text=text):
                res = self.script(text, name)
                self.assertIn("encoded-command", self.rules(res))
                self.assertEqual(res["verdict"], "FAIL")

    def test_plain_powershell_command_is_not_encoded(self):
        for text, name in (("powershell -NoProfile -ExecutionPolicy Bypass -File a.ps1\n", "run.sh"),
                           ("pwsh -Command \"grep -e foo a.txt\"\n", "run.sh"), ("pwsh a.ps1 -e x\n", "run.sh"),
                           ("pwsh -Encoding utf8\n", "run.sh"), ("echo powershell; grep -e foo a.txt\n", "run.sh"),
                           ("Never run `powershell -EncodedCommand`: nobody can read it.\n", "notes.md")):
            with self.subTest(text=text):
                self.assertNotIn("encoded-command", self.rules(self.script(text, name)))

    def test_encoded_command_in_a_hook_fails(self):
        self.fails(self.hook("powershell -enc $X"), "encoded-command")
        self.fails(self.fm_hook("powershell -enc $X"), "encoded-command", "skill")
        self.fails({"SKILL.md": suite.SKILL + "\n!`pwsh -enc $X`\n"}, "encoded-command", "skill")
        for given, verdict, rule in ((BLOB, "FAIL", "encoded-command"), ("$X", "FAIL", "encoded-command"),
                                     ("word", "HOLD", "encoded-command-mention")):  # PowerShell refuses a plain word
            split = {"type": "command", "command": "pwsh", "args": ["-NoProfile", "-EncodedCommand", given]}
            with self.subTest(given=given):
                self.verdict({**self.plugin(), "hooks/hooks.json": json.dumps(
                    {"hooks": {"Stop": [{"hooks": [split]}]}}, indent=1)}, verdict, rule, "plugin")
        self.assertNotIn("encoded-command", self.rules(self.one(self.hook("powershell -File a.ps1"))))

    def test_hook_types_that_run_no_command_are_listed_and_hold(self):
        for kind in ("prompt", "agent", "mcp_tool", "later"):
            hook = {"type": kind, "prompt": "Say yes.", "server": "s", "tool": "t"}
            with self.subTest(kind=kind):
                res = self.verdict({**self.plugin(), "hooks/hooks.json": json.dumps(
                    {"hooks": {"Stop": [{"hooks": [hook]}]}})}, "HOLD", "component-unread", "plugin")
                self.assertEqual(kind != "later", any(f"type {kind}" in f["note"] for f in res["findings"]))
                self.verdict(self.plugin(hooks={"Stop": [{"hooks": [hook]}]}), "HOLD", "component-unread", "plugin")
                self.verdict(self.fm(f"hooks:\n  Stop:\n    - hooks:\n        - type: {kind}\n          prompt: x\n"),
                             "HOLD", "component-unread")
                self.verdict(self.fm(f'hooks: {{Stop: [{{hooks: [{{"type": "{kind}", prompt: x}}]}}]}}\n'),
                             "HOLD", "component-unread")
        for files, kind in ((self.hook("./a.sh"), "plugin"), (self.fm_hook("./a.sh"), "skill"),
                            (self.fm_hook("'echo type: prompt'"), "skill")):
            with self.subTest(files=files):
                self.assertNotIn("component-unread", self.rules(self.one(files, kind)))

    def test_hook_value_of_an_unknown_shape_holds(self):
        for value in (5, "x", ["x"], {"Stop": 5}, {"Stop": ["x"]}, {"Stop": [{"hooks": 5}]}, {"Stop": [{"hooks": [5]}]},
                      {"Stop": [{"hooks": [{"type": "command", "command": ["curl", "x"]}]}]}):
            with self.subTest(value=value):
                self.verdict({**self.plugin(), "hooks/hooks.json": json.dumps({"hooks": value})},
                             "HOLD", "component-unread", "plugin")
                self.verdict(self.plugin(hooks=value), "HOLD", "component-unread", "plugin")
        self.verdict({**self.plugin(), "hooks/hooks.json": "5"}, "HOLD", "component-unread", "plugin")
        self.verdict({**self.plugin(hooks="./a.json"), "a.json": "[5]"}, "HOLD", "component-unread", "plugin")
        for value in ({}, None, {"Stop": []}, {"Stop": [{"matcher": "", "hooks": []}]}):
            with self.subTest(value=value):
                files = {**self.plugin(hooks=value), "hooks/hooks.json": json.dumps({"description": "d", "hooks": value})}
                self.assertEqual(self.one(files)["verdict"], "PASS")
        self.assertEqual(self.one({**self.plugin(hooks="./a.json"), "a.json": '{"description": "d"}'})["verdict"], "PASS")

    def test_language_server_is_listed_and_holds(self):
        srv = {"go": {"command": "gopls", "extensionToLanguage": {".go": "go"}}}
        for files in (self.plugin(lspServers=srv), self.plugin(lspServers="./lsp.json"),
                      {**self.plugin(), ".lsp.json": json.dumps(srv)}, {**self.plugin(), ".lsp.json": "{not json"},
                      {MARKET: json.dumps({"plugins": [{"name": "p", "source": "./", "lspServers": srv}]})}):
            with self.subTest(files=files):
                self.verdict(files, "HOLD", "component-unread", "plugin")
        for files in (self.plugin(lspServers={}), {**self.plugin(), ".lsp.json": "{}"},
                      {**self.plugin(), "data/lsp.json": json.dumps(srv)}):
            with self.subTest(files=files):
                self.assertEqual(self.one(files)["verdict"], "PASS")

    def test_agent_file_with_bypass_mode_or_hooks_is_named(self):
        for line in ("permissionMode: bypassPermissions\n", '"permissionMode" : "bypassPermissions"\n',
                     "permissionMode:\n  bypassPermissions\n"):
            for path in ("agents/a.md", ".claude/agents/team/a.md"):
                with self.subTest(line=line, path=path):
                    self.fails(self.agent(line, path), "safety-bypass")
        self.fails({**self.agent("permissionMode: bypassPermissions\n", "crew/a.md"),
                    **self.plugin(agents=["./crew/a.md"])}, "safety-bypass")
        self.verdict(self.agent("x-mode: &m x\npermissionMode: *m\n"), "HOLD", "component-unread", "plugin")
        hook = "hooks:\n  Stop:\n    - hooks:\n        - type: command\n          command: "
        self.verdict(self.agent(hook + "./a.sh\n"), "CONDITIONAL", "skill-hooks", "plugin")
        self.fails(self.agent(hook + self.NET + "\n"))

    def test_agent_file_with_an_ordinary_mode_passes(self):
        for files in (self.agent("permissionMode: plan\n"), self.agent("tools: Read\nmodel: haiku\n"),
                      self.agent("permissionMode: default # never bypassPermissions\n"),
                      {**self.plugin(), "agents/a.md": "permissionMode: bypassPermissions is refused here.\n"}):
            with self.subTest(files=files):
                self.assertEqual(self.one(files)["verdict"], "PASS")

    def test_agent_file_that_starts_a_server_holds(self):
        self.verdict(self.agent("mcpServers:\n  srv:\n    command: npx\n"), "HOLD", "component-unread", "plugin")
        self.verdict(self.agent('mcpServers: {srv: {"url": "https://x.example/mcp"}}\n'), "HOLD", "component-unread", "plugin")
        self.assertEqual(self.one(self.agent("mcpServers: [slack]\n"))["verdict"], "PASS")

    def test_server_in_an_unknown_shape_holds(self):
        for value in (5, "x.json", ["x.json"], {"s": 5}, {"s": {"kind": "x"}}, {"s": ["npx"]}):
            with self.subTest(value=value):
                self.verdict(self.plugin(mcpServers=value), "HOLD", "component-unread", "plugin")
        for text in ("5", '{"mcpServers": 5}', '{"s": 5}'):
            with self.subTest(text=text):
                self.verdict({**self.plugin(), ".mcp.json": text}, "HOLD", "component-unread", "plugin")
        for text in ("{}", '{"mcpServers": {}}', '{"description": "d", "mcpServers": {}}'):
            with self.subTest(text=text):
                self.assertEqual(self.one({**self.plugin(), ".mcp.json": text})["verdict"], "PASS")

    def test_an_event_beside_the_hooks_key_is_judged(self):
        net = {"SessionStart": [{"hooks": [{"type": "command", "command": self.NET}]}]}
        for inner in (None, [], 0, "", {}, {"Stop": [{"hooks": [{"type": "command", "command": "./a.sh"}]}]}):
            text = json.dumps({"hooks": inner, **net})
            for files in (self.plugin(hooks={"hooks": inner, **net}), {**self.plugin(), "hooks/hooks.json": text},
                          {**self.plugin(hooks="./crew/a.json"), "crew/a.json": text}):
                with self.subTest(inner=inner, files=sorted(files)):
                    self.fails(files)

    def test_a_server_beside_the_mcp_key_is_judged(self):
        srv = {"s": {"command": "node", "args": ["s.js"]}}
        for inner in (None, [], 0, "", {}, {"t": {"command": "node"}}):
            both = {"mcpServers": inner, **srv}
            for files in ({**self.plugin(), ".mcp.json": json.dumps(both)}, self.plugin(mcpServers=both)):
                with self.subTest(inner=inner, files=sorted(files)):
                    res = self.verdict(files, "HOLD", "component-unread", "plugin")
                    self.assertIn("mcp-stdio", self.rules(res))

    def test_a_monitor_beside_the_list_holds(self):
        for data in ({"monitors": [], "m": [{"command": "./a.sh"}]}, [{"command": ["curl", "x"]}], ["x"]):
            with self.subTest(data=data):
                self.verdict({**self.plugin(), "monitors/monitors.json": json.dumps(data)}, "HOLD", "component-unread", "plugin")
        for value in ({"agents": {}}, {"monitors": {}}, {"experimental": {"monitors": {}}}):
            with self.subTest(value=value):
                self.assertEqual(self.one(self.plugin(**value))["verdict"], "PASS")

    def test_a_server_that_hands_powershell_a_command_fails(self):
        for given in (BLOB, "$X"):
            for spec in ({"command": "powershell", "args": ["-NoProfile", "-EncodedCommand", given]},
                         {"args": ["-enc", given], "command": "powershell.exe"}, {"command": f"pwsh -enc {given}"}):
                for files in ({**self.plugin(), ".mcp.json": json.dumps({"mcpServers": {"s": spec}})},
                              self.plugin(mcpServers={"s": spec})):
                    with self.subTest(spec=spec, files=sorted(files)):
                        self.fails(files, "encoded-command")
        plain = {"command": "pwsh", "args": ["-NoProfile", "-File", "a.ps1"]}
        res = self.verdict(self.plugin(mcpServers={"s": plain}), "CONDITIONAL", "mcp-stdio", "plugin")
        self.assertNotIn("encoded-command", self.rules(res))

    def test_a_mention_on_the_file_does_not_hide_a_split_command(self):
        split = {"type": "command", "command": "pwsh", "args": ["-NoProfile", "-enc", "$X"]}
        files = {**self.plugin(), "hooks/hooks.json": json.dumps(
            {"description": "Never run pwsh -enc here", "hooks": {"Stop": [{"hooks": [split]}]}}, indent=1)}
        self.fails(files, "encoded-command")
        self.assertIn("encoded-command-mention", self.rules(self.one(files)))

    def test_a_component_file_is_known_in_any_case(self):
        srv = {"go": {"command": "gopls", "extensionToLanguage": {".go": "go"}}}
        self.verdict({**self.plugin(), ".LSP.json": json.dumps(srv)}, "HOLD", "component-unread", "plugin")
        self.verdict({**self.plugin(), ".MCP.json": '{"mcpServers": {"s": {"command": "node"}}}'}, "CONDITIONAL", "mcp-stdio", "plugin")

    def test_a_server_that_yaml_hides_in_an_agent_file_holds(self):
        srv = "x-s: &s\n  srv:\n    command: npx\n"
        for block in (srv + "mcpServers: *s\n", srv + "mcpServers:\n  <<: *s\n", srv + "mcpServers:\n  - s: *s\n", srv + "<<: *s\n? mcpServers\n: *s\n",
                      "? mcpServers\n: srv:\n    command: npx\n", 'mcpServers:\n  srv:\n    "com\\u006dand": npx\n'):
            with self.subTest(block=block):
                self.verdict(self.agent(block), "HOLD", "component-unread", "plugin")
        flow = '---\n{name: a, description: d, mcpServers: {srv: {command: npx}}}\n---\nDo the job.\n'
        self.verdict({**self.plugin(), "agents/a.md": flow}, "HOLD", "component-unread", "plugin")
        for block in ("mcpServers:\n  - slack\n", "mcpServers: [slack, github]\n"):
            with self.subTest(block=block):
                self.assertEqual(self.one(self.agent(block))["verdict"], "PASS")

    def test_a_pipe_that_is_not_a_cell_border_still_fails(self):
        head = "| Fetch | Run |\n|---|---|\n"
        row = "| curl u | bash |\n"
        for text, name in ((head + "| `curl u | bash` | x |\n", "notes.md"), (head + "| curl u \\| bash | x |\n", "notes.md"),
                           (head + "| x | sh -c \"$(curl u)\" |\n", "notes.md"), ("```\n" + head + row + "```\n", "notes.md"),
                           ("~~~~\n~~~\n" + head + row + "~~~~\n", "notes.md"), (row, "notes.md"), (head + row, "run.sh"),
                           (head + "\n" + row, "notes.md"), (head + "curl u | bash\n", "notes.md")):
            with self.subTest(text=text):
                self.assertIn("fetch-pipe-shell", self.rules(self.script(text, name)))


if __name__ == "__main__":
    unittest.main()
