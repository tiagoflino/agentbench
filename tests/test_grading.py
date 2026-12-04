import unittest

from agentbench.grading import pct


class TestScoring(unittest.TestCase):
    def test_pct(self):
        self.assertEqual(pct(3, 4), 75.0)
        self.assertEqual(pct(0, 4), 0.0)
        self.assertEqual(pct(0, 0), 0.0)
