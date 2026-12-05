"""Soft budgets: turn token/tool/time budgets into score multipliers.

A task never "fails" because it went over budget. The correctness score is
multiplied by a factor in [floor, 1 + bonus]:

    ratio <= 1  -> 1 + bonus * (1 - ratio)          (efficiency bonus)
    ratio >  1  -> max(floor, 1 / ratio)            (soft, default)
                   floor                            (hard)
"""
from __future__ import annotations

import json
import tomllib
from pathlib import Path

AXES = ("tool_calls", "tokens_in", "seconds")
DEFAULTS = {"mode": "soft", "floor": 0.35, "bonus": 0.10}


def load(path) -> dict:
    """Read a budgets file: {task: {tool_calls, tokens_in, seconds, ...}}."""
    p = Path(path).expanduser()
    raw = p.read_text()
    data = json.loads(raw) if p.suffix == ".json" else tomllib.loads(raw)
    return data.get("tasks", data)


def evaluate(budget: dict, usage: dict, duration_s: float, *,
             mode: str = "soft", floor: float = 0.35, bonus: float = 0.10) -> dict:
    """Return {ratio, factor, axis} for one task. No budget -> factor 1."""
    if mode == "off" or not budget:
        return {"ratio": None, "factor": 1.0, "axis": None}
    ratios = {}
    if budget.get("tool_calls"):
        ratios["tool_calls"] = usage.get("tool_calls", 0) / float(budget["tool_calls"])
    if budget.get("tokens_in"):
        ratios["tokens_in"] = usage.get("in", 0) / float(budget["tokens_in"])
    if budget.get("seconds"):
        ratios["seconds"] = duration_s / float(budget["seconds"])
    if not ratios:
        return {"ratio": None, "factor": 1.0, "axis": None}
    axis, ratio = max(ratios.items(), key=lambda kv: kv[1])
    if ratio <= 1:
        factor = min(1 + bonus * (1 - ratio), 1 + bonus)
    elif mode == "hard":
        factor = floor
    else:
        factor = max(floor, 1 / ratio)
    return {"ratio": round(ratio, 3), "factor": round(factor, 3), "axis": axis}
