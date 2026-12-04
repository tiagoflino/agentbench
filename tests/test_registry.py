import json
import unittest
from pathlib import Path

from agentbench.config import PKG, task_catalog


class TestRegistry(unittest.TestCase):
    def test_catalog_has_26_tasks(self):
        meta = task_catalog()
        self.assertEqual(len(meta), 26)
        self.assertEqual(len(set(meta)), 26)

    def test_ids_are_well_formed(self):
        for task in task_catalog():
            self.assertRegex(task, r"^t\d{1,2}-[a-z0-9-]+$")

    def test_categories_are_known(self):
        cats = set(task_catalog().values())
        self.assertIn("tooling", cats)
        self.assertIn("long-horizon", cats)
        self.assertLessEqual(len(cats), 16)

    def test_every_task_has_reference_or_builder(self):
        from agentbench.fixtures import base

        names = [n for n in dir(base) if n.startswith("t") and callable(getattr(base, n))]
        self.assertGreaterEqual(len(names), 12)

    def test_reference_tree_present(self):
        ref = PKG / "reference"
        self.assertTrue(ref.is_dir())
        self.assertTrue(any(ref.iterdir()))
