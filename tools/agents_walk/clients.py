"""The five real harnesses: a made-up home for each, as its owner would have it, and how a person starts it in a terminal.

Nobody signs in. Each one talks to the stand-in of model.py with a made-up key.
"""
import json, re

URL = "http://127.0.0.1:9911"
TASK = "Put the invoice from Downloads into a new folder Taxes in Documents, and note it."


def put(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


class Client:
    """`file` is what Settings changes, and `rules` what it changes for the harness' own permission, if there is any."""
    rules, env, more = None, {}, []
    # How many bridges it leaves behind when its window is closed.
    leaves = 0

    def __init__(self, home, work):
        self.home, self.work = home, work
        self.prepare()
        self.before = {p: p.read_bytes() for p in (self.file, self.rules) if p}

    def words(self, task):
        return [self.program, *self.more, task]

    def is_back(self, path, now):
        """The person has this file back as it was before we came."""
        return now == self.before[path]

    def opens(self, text):
        """What its model has to do to see a picture that the harness only named: a tool and its arguments, or nothing."""
        return None

    def call(self, tool, arguments, names):
        """How its model asks for a tool of Platelet: what the harness offered it, or else what the harness tells it to write."""
        return next((n for n in names if n.endswith(tool)), self.tool.format(tool)), arguments


class Claude(Client):
    title, program, tool = "Claude Code", "claude", "mcp__platelet__{}"
    env = {"ANTHROPIC_BASE_URL": URL, "ANTHROPIC_API_KEY": "none", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"}

    def is_back(self, path, now):
        """It writes its own file again and again."""
        if path != self.file:
            return now == self.before[path]
        was, now = json.loads(self.before[path]), json.loads(now)
        return now["mcpServers"] == was["mcpServers"] and all(now["projects"][str(self.work)][k] == v for k, v in was["projects"][str(self.work)].items())

    def prepare(self):
        self.file, self.rules = self.home / ".claude.json", self.home / ".claude/settings.json"
        put(self.file, json.dumps({"numStartups": 3, "hasCompletedOnboarding": True, "theme": "dark", "mcpServers": {"docs": {"command": "false"}},
                                   "customApiKeyResponses": {"approved": ["none"], "rejected": []},
                                   "projects": {str(self.work): {"hasTrustDialogAccepted": True, "disabledMcpServers": ["docs"]}}}, indent=2) + "\n")
        put(self.rules, '{\n  "permissions": {\n    "allow": ["Bash(ls)"],\n    "defaultMode": "default"\n  }\n}\n')


class Codex(Client):
    title, program, tool = "Codex", "codex", "mcp__platelet/{}"

    def is_back(self, path, now):
        """It adds what it noted about the terminal at the end."""
        was = self.before[path]
        return now == was or now.startswith(was + b"\n[tui]\n") and b"mcp" not in now[len(was):]

    def prepare(self):
        self.file = self.home / ".codex/config.toml"
        put(self.file, f'# mine\nmodel = "none"\nmodel_provider = "standin"\napproval_policy = "on-request"\n\n[model_providers.standin]\nname = "standin"\nbase_url = "{URL}/v1"\n'
                       f'wire_api = "responses"\n\n[mcp_servers.docs]\ncommand = "false"\nenabled = false\n\n[projects."{self.work}"]\ntrust_level = "trusted"\n')


class OpenCode(Client):
    title, program = "OpenCode", "opencode"
    # Its background service goes on without a window, and its connection with it.
    leaves = 1
    env = {"OPENCODE_DISABLE_MODELS_FETCH": "1", "OPENCODE_DISABLE_AUTOUPDATE": "1"}

    def words(self, task):
        """Its service runs already and knows the models. On a slow start it takes a prompt before that, for a model of its own that isn't there."""
        return ["sh", "-c", 'opencode models > /dev/null; exec opencode --prompt "$0"', task]

    def prepare(self):
        self.file = self.home / ".config/opencode/opencode.jsonc"
        put(self.file, '{\n  // mine\n  "model": "standin/none",\n  "disabled_providers": ["opencode"],\n  "providers": {\n    "standin": {\n      "package": "@ai-sdk/openai-compatible",\n'
                       f'      "settings": {{ "baseURL": "{URL}/v1", "apiKey": "none" }},\n'
                       '      "models": { "none": { "capabilities": { "tools": true, "input": ["text", "image"], "output": ["text"] } } },\n    },\n  },\n'
                       '  "mcp": {\n    "servers": {\n      "docs": { "type": "local", "command": ["false"], "disabled": true },\n    },\n  },\n}\n')


    def call(self, tool, arguments, names):
        """Its model gets no tool of an MCP server, but one that runs a script, and the server's name."""
        return "execute", {"code": f"return await tools.platelet.{tool}({json.dumps(arguments)})"}


class Pi(Client):
    title, program, more = "Pi", "pi", ["--provider", "standin", "--model", "none"]
    env = {"PI_OFFLINE": "1"}

    def prepare(self):
        self.file = self.home / ".pi/agent/mcp.json"
        put(self.file, '{\n  "mcpServers": {\n    "docs": { "command": "false", "enabled": false }\n  }\n}\n')
        put(self.home / ".pi/agent/models.json", json.dumps({"providers": {"standin": {"baseUrl": f"{URL}/v1", "api": "openai-completions", "apiKey": "none",
                                                                                      "models": [{"id": "none", "input": ["text", "image"]}]}}}))


    def call(self, tool, arguments, names):
        """As with OpenCode, and a script shows a picture by itself."""
        return "codemode", {"code": f"const r = await tools.mcp__platelet__{tool}({json.dumps(arguments)})\nfor (const b of r.content) b.type === 'image' ? image(b) : text(b.text)"}


class Antigravity(Client):
    title, program = "Antigravity", "agy"
    MODEL = f"gemini-api://{URL}/v1beta/models/none"
    more = ["--model", MODEL, "-i"]
    env = {"GEMINI_API_KEY": "none", "GOOGLE_GEMINI_BASE_URL": URL}

    def prepare(self):
        self.file, self.rules = self.home / ".gemini/config/mcp_config.json", self.home / ".gemini/antigravity-cli/settings.json"
        put(self.file, '{\n  "mcpServers": {\n    "docs": { "command": "false", "disabled": true } // mine\n  }\n}\n')
        put(self.rules, json.dumps({"modelProvider": "gemini", "trustedWorkspaces": [str(self.work)]}, indent=2))
        # The pages that it shows once: colors and what Google may collect.
        put(self.home / ".gemini/antigravity-cli/cache/onboarding.json", json.dumps({"consumerOnboardingComplete": True, "enterpriseOnboardingComplete": True, "onboardingComplete": True}))

    def opens(self, text):
        """It puts every picture that isn't small into a file of its own."""
        named = re.search(r"\[Resource offloaded to file://([^\]]+)\]", text)
        return ("read_file", {"Path": named[1]}) if named else None

    def call(self, tool, arguments, names):
        if tool in names:
            return tool, arguments
        return "call_mcp_tool", {"ServerName": "platelet", "ToolName": tool, "Arguments": arguments}


CLIENTS = {c.program: c for c in (Claude, Codex, OpenCode, Pi, Antigravity)}
