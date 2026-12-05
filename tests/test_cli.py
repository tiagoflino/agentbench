import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from agentbench.cli import main


def run_cli(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = main(list(argv))
    return code, buf.getvalue()


class TestCli(unittest.TestCase):
    def test_list_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out = run_cli("--home", tmp, "list", "--json")
        self.assertEqual(code, 0)
        rows = json.loads(out)
        self.assertEqual(len(rows), 30)
        self.assertTrue(all(r["built"] is False for r in rows))

    def test_bare_invocation_prints_guide(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out = run_cli("--home", tmp, "--plain")
        self.assertEqual(code, 0)
        self.assertIn("build", out)
        self.assertIn("agentbench run", out)

    def test_help_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out = run_cli("--home", tmp, "--plain", "help")
        self.assertEqual(code, 0)
        self.assertIn("compare", out)

    def test_unknown_task_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _ = run_cli("--home", tmp, "run", "--models", "m", "--tasks", "nope")
        self.assertEqual(code, 2)

    def test_build_subset(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out = run_cli("--home", tmp, "build", "--only", "t14-logic")
            self.assertEqual(code, 0, out)
            home = Path(tmp)
            self.assertTrue((home / "tasks" / "t14-logic" / "puzzle.md").exists())
            answers = json.loads((home / "answers.json").read_text())
            self.assertIn("t14", answers)
            self.assertNotIn("t1", answers)
