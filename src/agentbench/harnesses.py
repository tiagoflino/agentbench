"""Agent harness adapters: how to invoke an agent and read its result."""
from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import tempfile
import urllib.request
from pathlib import Path

from .config import Settings, write_harness_home


class Harness:
    name = "base"
    supports_gateway = False

    def prepare(self, settings: Settings) -> dict[str, str]:
        return dict(os.environ)

    def command(self, settings: Settings, model: str, cwd: Path, prompt: str) -> list[str]:
        raise NotImplementedError

    def finalize(self, dst: Path) -> None:
        """Post-process the run directory (e.g. extract the final message)."""

    def usage(self, dst: Path) -> dict:
        return {"in": 0, "out": 0, "tool_calls": 0}


class CodexHarness(Harness):
    name = "codex"
    supports_gateway = True

    def prepare(self, settings: Settings) -> dict[str, str]:
        env = dict(os.environ)
        if settings.isolate and settings.provider_url:
            env["CODEX_HOME"] = str(write_harness_home(settings))
        return env

    def command(self, settings, model, cwd, prompt):
        return [
            settings.codex_binary, "exec", "-C", str(cwd), "-m", model,
            "-c", f'model_reasoning_effort="{settings.effort}"',
            "--skip-git-repo-check", "--ephemeral", "--json",
            "-o", "last.txt", prompt,
        ]

    def usage(self, dst: Path) -> dict:
        inp = out = calls = 0
        events = dst / "events.jsonl"
        if events.exists():
            for line in events.read_text(errors="replace").splitlines():
                try:
                    e = json.loads(line)
                except Exception:
                    continue
                if e.get("type") == "turn.completed":
                    u = e.get("usage") or {}
                    inp += u.get("input_tokens", 0)
                    out += u.get("output_tokens", 0)
                if e.get("type") == "item.completed":
                    it = e.get("item") or {}
                    if it.get("type") in ("function_call", "custom_tool_call",
                                          "command_execution", "file_change", "mcp_tool_call"):
                        calls += 1
        return {"in": inp, "out": out, "tool_calls": calls}


class ClaudeHarness(Harness):
    name = "claude"
    supports_gateway = False

    def prepare(self, settings: Settings) -> dict[str, str]:
        env = dict(os.environ)
        if settings.anthropic_base_url:
            env["ANTHROPIC_BASE_URL"] = settings.anthropic_base_url
        return env

    def command(self, settings, model, cwd, prompt):
        return [
            shutil.which("claude") or "claude", "-p", prompt,
            "--model", model, "--output-format", "json",
            "--dangerously-skip-permissions",
        ]

    def finalize(self, dst: Path) -> None:
        events = dst / "events.jsonl"
        last = dst / "last.txt"
        if not events.exists() or (last.exists() and last.stat().st_size):
            return
        raw = events.read_text(errors="replace").strip()
        try:
            data = json.loads(raw)
        except Exception:
            last.write_text(raw[-4000:] + "\n")
            return
        text = data.get("result") or data.get("text") or ""
        last.write_text(text if text.endswith("\n") else text + "\n")

    def usage(self, dst: Path) -> dict:
        events = dst / "events.jsonl"
        if not events.exists():
            return {"in": 0, "out": 0, "tool_calls": 0}
        try:
            data = json.loads(events.read_text(errors="replace").strip())
        except Exception:
            return {"in": 0, "out": 0, "tool_calls": 0}
        u = data.get("usage") or {}
        calls = sum(1 for _ in (data.get("iterations") or []))
        return {"in": int(u.get("input_tokens") or 0),
                "out": int(u.get("output_tokens") or 0),
                "tool_calls": calls}


class CmdHarness(Harness):
    """Any CLI: the template gets {prompt}, {model} and $AGENTBENCH_LAST."""

    name = "cmd"
    supports_gateway = False

    def prepare(self, settings: Settings) -> dict[str, str]:
        return dict(os.environ)

    def command(self, settings, model, cwd, prompt):
        if not settings.agent_cmd:
            raise SystemExit("--agent-cmd is required for --harness cmd")
        argv = shlex.split(settings.agent_cmd)
        out = [a.replace("{model}", model).replace("{cwd}", str(cwd))
                .replace("{prompt}", prompt) for a in argv]
        if not any("{prompt}" in a for a in argv):
            out.append(prompt)
        return out

    def finalize(self, dst: Path) -> None:
        last = dst / "last.txt"
        if last.exists() and last.stat().st_size:
            return
        events = dst / "events.jsonl"
        if events.exists():
            last.write_text(events.read_text(errors="replace")[-4000:] + "\n")


class GeminiHarness(Harness):
    name = "gemini"
    supports_gateway = False

    def command(self, settings, model, cwd, prompt):
        return [shutil.which("gemini") or "gemini", "-p", prompt,
                "-m", model, "-y", "--output-format", "text"]

    def finalize(self, dst: Path) -> None:
        last = dst / "last.txt"
        if last.exists() and last.stat().st_size:
            return
        events = dst / "events.jsonl"
        if events.exists():
            last.write_text(events.read_text(errors="replace")[-4000:] + "\n")


class OpencodeHarness(Harness):
    name = "opencode"
    supports_gateway = False

    def command(self, settings, model, cwd, prompt):
        return [shutil.which("opencode") or "opencode", "run", prompt,
                "--model", model, "--auto"]

    def finalize(self, dst: Path) -> None:
        last = dst / "last.txt"
        if last.exists() and last.stat().st_size:
            return
        events = dst / "events.jsonl"
        if events.exists():
            last.write_text(events.read_text(errors="replace")[-4000:] + "\n")


HARNESSES = {"codex": CodexHarness, "claude": ClaudeHarness, "cmd": CmdHarness,
             "gemini": GeminiHarness, "opencode": OpencodeHarness}


def get_harness(name: str) -> Harness:
    try:
        return HARNESSES[name]()
    except KeyError:
        raise SystemExit(f"unknown harness {name!r}; choose from {', '.join(HARNESSES)}")


def _catalog_models(settings: Settings) -> list[str] | None:
    """Models from the Codex model catalog, when the user has one configured."""
    import tomllib

    home = Path(settings.codex_home).expanduser() if settings.codex_home else Path("~/.codex").expanduser()
    cfg = home / "config.toml"
    if not cfg.exists():
        return None
    try:
        data = tomllib.loads(cfg.read_text())
    except Exception:
        return None
    catalog = data.get("model_catalog_json")
    if not catalog:
        return None
    path = Path(catalog).expanduser()
    if not path.exists():
        return None
    try:
        payload = json.loads(path.read_text())
    except Exception:
        return None
    entries = payload.get("models") or payload.get("data") or []
    out = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        slug = entry.get("slug") or entry.get("id") or entry.get("model") or entry.get("name")
        if slug:
            out.append(str(slug))
    return sorted(set(out)) or None


def list_models(settings: Settings) -> list[str] | None:
    """Models the harness can enumerate, or None when it cannot.

    Order: explicit provider URL (HTTP) -> Codex model catalog -> unknown.
    """
    if settings.provider_url and settings.harness == "codex":
        url = settings.provider_url.rstrip("/") + "/v1/models"
        try:
            with urllib.request.urlopen(url, timeout=5) as resp:
                payload = json.loads(resp.read())
        except Exception:
            return None
        return sorted(m.get("id") for m in payload.get("data", []) if m.get("id")) or None
    if settings.harness == "codex":
        return _catalog_models(settings)
    return None


def probe(settings: Settings, model: str, timeout: int = 180) -> tuple[bool, str]:
    """One tiny turn through the real harness. Costs a few tokens; catches
    unknown models, missing auth and broken config before a long run."""
    h = get_harness(settings.harness)
    with tempfile.TemporaryDirectory(prefix="agentbench-probe-") as tmp:
        d = Path(tmp)
        env = dict(h.prepare(settings), AGENTBENCH_LAST=str(d / "last.txt"))
        argv = h.command(settings, model, d, "Reply with exactly: OK")
        try:
            proc = subprocess.run(argv, cwd=d, env=env, capture_output=True,
                                  text=True, timeout=timeout)
        except FileNotFoundError:
            return False, f"binary not found: {argv[0]}"
        except subprocess.TimeoutExpired:
            return False, f"probe timed out after {timeout}s"
        out = (proc.stdout or "").strip()
        err = (proc.stderr or "").strip()
        if proc.returncode != 0:
            tail = (err or out)[-300:].replace("\n", " ")
            return False, f"exit {proc.returncode}: {tail}"
        if not out and not (d / "last.txt").exists():
            return False, "empty response"
        return True, (out or err)[:200].replace("\n", " ")
