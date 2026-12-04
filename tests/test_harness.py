import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from agentbench import harnesses
from agentbench.cli import main
from agentbench.config import Settings


class TestHarnessAdapters(unittest.TestCase):
    def test_codex_command_shape(self):
        s = Settings()
        argv = harnesses.CodexHarness().command(s, "some/model", Path("/tmp/x"), "do it")
        self.assertEqual(argv[0], s.codex_binary)
        self.assertIn("exec", argv)
        self.assertEqual(argv[-1], "do it")
        self.assertIn("-o", argv)

    def test_claude_finalize_extracts_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "events.jsonl").write_text(json.dumps(
                {"result": "ANSWER: 42", "usage": {"input_tokens": 10, "output_tokens": 2}}))
            h = harnesses.ClaudeHarness()
            h.finalize(d)
            self.assertEqual((d / "last.txt").read_text().strip(), "ANSWER: 42")
            u = h.usage(d)
            self.assertEqual((u["in"], u["out"]), (10, 2))

    def test_cmd_harness_substitutes_placeholders(self):
        s = Settings(agent_cmd="my-agent --model {model} --cwd {cwd} {prompt}")
        argv = harnesses.CmdHarness().command(s, "m1", Path("/tmp/t"), "hi")
        self.assertEqual(argv, ["my-agent", "--model", "m1", "--cwd", "/tmp/t", "hi"])


class TestCmdHarnessEndToEnd(unittest.TestCase):
    """Runs a task with a fake agent: no model, no gateway, no codex."""

    def test_fake_agent_scores_100(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            self.assertEqual(main(["--home", str(home), "build", "--only", "t1-knapsack"]), 0)
            answers = json.loads((home / "answers.json").read_text())
            a = answers["t1"]

            agent = Path(tmp) / "agent.sh"
            agent.write_text(
                "#!/bin/sh\n"
                "mkdir -p out\n"
                f'printf "ANSWER: value={a["value"]} items={a["hash"]}\\n" > out/answer.txt\n'
                f'printf "ANSWER: value={a["value"]} items={a["hash"]}\\n" > "$AGENTBENCH_LAST"\n'
            )
            agent.chmod(0o755)

            code = main(["--home", str(home), "run", "--harness", "cmd",
                         "--agent-cmd", f"sh {agent}", "--models", "fake/model",
                         "--tasks", "t1-knapsack", "--run-id", "fake"])
            self.assertEqual(code, 0)

            task_dir = home / "runs" / "fake" / "fake_model" / "t1-knapsack"
            self.assertTrue((task_dir / "last.txt").exists())
            self.assertEqual((task_dir / "exit_code").read_text().strip(), "0")
            self.assertTrue((task_dir / "usage.json").exists())

            self.assertEqual(main(["--home", str(home), "grade",
                                   str(home / "runs" / "fake")]), 0)
            report = json.loads((home / "runs" / "fake" / "report.json").read_text())
            self.assertEqual(report["models"][0]["overall"], 100.0)
