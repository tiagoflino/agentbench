"""Configuration: where the workspace lives and which models/tasks exist."""
from __future__ import annotations

import json
import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path

PKG = Path(__file__).resolve().parent


def default_home() -> Path:
    env = os.environ.get("AGENTBENCH_HOME")
    if env:
        return Path(env).expanduser()
    return Path.home() / ".cache" / "agentbench"


def codex_binary() -> str:
    env = os.environ.get("AGENTBENCH_CODEX")
    if env:
        return env
    found = shutil.which("codex")
    if found:
        return found
    mac = ("/Applications/ChatGPT.app/Contents/Resources/codex-cli/"
           "CodexCLI.app/Contents/MacOS/codex")
    return mac if Path(mac).exists() else "codex"


@dataclass
class Settings:
    home: Path = field(default_factory=default_home)
    effort: str = "low"
    timeout: int = 900
    workers: int = 1
    codex: str = field(default_factory=codex_binary)
    codex_home: Path | None = None
    harness: str = field(default_factory=lambda: os.environ.get("AGENTBENCH_HARNESS", "codex"))
    provider_url: str | None = field(default_factory=lambda: (
        os.environ.get("AGENTBENCH_PROVIDER_URL")
        or os.environ.get("AGENTBENCH_GATEWAY") or None))
    provider_name: str = "agentbench"
    provider_token: str | None = field(default_factory=lambda: (
        os.environ.get("AGENTBENCH_PROVIDER_TOKEN") or "agentbench"))
    isolate: bool = True
    agent_cmd: str | None = None
    anthropic_base_url: str | None = None

    @property
    def codex_binary(self) -> str:
        return self.codex

    @property
    def tasks_dir(self) -> Path:
        return self.home / "tasks"

    @property
    def hidden_dir(self) -> Path:
        return self.home / "hidden"

    @property
    def runs_dir(self) -> Path:
        return self.home / "runs"

    @property
    def harness_home(self) -> Path:
        return self.codex_home or (self.home / "codex-home")


def task_catalog() -> dict:
    meta = json.loads((PKG / "data_meta.json").read_text())
    return meta


def all_tasks(settings: Settings) -> list[str]:
    if not settings.tasks_dir.exists():
        return []
    return sorted(p.name for p in settings.tasks_dir.iterdir() if p.is_dir())


def write_harness_home(settings: Settings) -> Path:
    """Create a clean CODEX_HOME with the magpie provider and browser MCP."""
    home = settings.harness_home
    home.mkdir(parents=True, exist_ok=True)
    base_url = settings.provider_url
    if not base_url:
        raise SystemExit("write_harness_home needs provider_url")
    config = f'''model_provider = "{settings.provider_name}"
forced_login_method = "api"
approval_policy = "never"
sandbox_mode = "danger-full-access"
model_reasoning_effort = "{settings.effort}"
web_search = "disabled"
mcp_optional_startup_grace_ms = 0

[model_providers.{settings.provider_name}]
name = "{settings.provider_name}"
base_url = "{base_url}"
wire_api = "responses"
experimental_bearer_token = "{settings.provider_token}"
http_headers = {{ "x-openai-actor-authorization" = "{settings.provider_token}" }}

[mcp_servers.chrome-devtools]
command = "npx"
args = ["-y", "chrome-devtools-mcp@latest"]
startup_timeout_sec = 60.0
'''
    (home / "config.toml").write_text(config)
    return home
