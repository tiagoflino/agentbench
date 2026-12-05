import unittest

from agentbench.budgets import evaluate
from agentbench.grading import pct


class TestScoring(unittest.TestCase):
    def test_budget_below(self):
        ev = evaluate({"tool_calls": 100}, {"tool_calls": 50}, 0)
        self.assertEqual(ev["factor"], 1.05)

    def test_budget_over_soft(self):
        ev = evaluate({"tool_calls": 100}, {"tool_calls": 150}, 0)
        self.assertAlmostEqual(ev["factor"], 0.667, places=3)

    def test_budget_floor(self):
        ev = evaluate({"tool_calls": 100}, {"tool_calls": 400}, 0)
        self.assertEqual(ev["factor"], 0.35)

    def test_budget_hard_and_off(self):
        self.assertEqual(evaluate({"tool_calls": 10}, {"tool_calls": 20}, 0, mode="hard")["factor"], 0.35)
        self.assertEqual(evaluate({"tool_calls": 10}, {"tool_calls": 20}, 0, mode="off")["factor"], 1.0)

    def test_pct(self):
        self.assertEqual(pct(3, 4), 75.0)
        self.assertEqual(pct(0, 4), 0.0)
        self.assertEqual(pct(0, 0), 0.0)
