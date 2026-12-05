"""Budgeted task: fix a many-bug toolkit under a tool-call/time budget."""
from __future__ import annotations

import json
from pathlib import Path

REF = Path(__file__).resolve().parent.parent / "reference"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if text.endswith("\n") else text + "\n")


BUGGY = '''"""Small toolkit. Every function below is reported broken."""
import re
from datetime import date, timedelta


def slugify(text):
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9]", "-", text)
    return text.strip("-")


def truncate(text, limit):
    if len(text) <= limit:
        return text
    return text[:limit] + "..."


def word_count(text):
    return len(re.findall(r"\\w+", text))


def title_case(text):
    return " ".join(w.title() for w in text.split())


def parse_money(text):
    return int(round(float(text.replace("R$", "").replace(".", "").replace(",", ".")) * 100))


def split_evenly(total, parts):
    base = total // parts
    out = [base] * parts
    out[0] += total - base * parts
    return out


def business_days(start, end, holidays=()):
    days = 0
    cur = start
    while cur <= end:
        if cur.weekday() < 5 and cur not in holidays:
            days += 1
        cur += timedelta(days=1)
    return days


def pct_change(before, after):
    return (after - before) / before * 100
'''

FIXED = '''"""Fixed toolkit (reference)."""
import re
from datetime import timedelta


def slugify(text):
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def truncate(text, limit):
    if limit < 0:
        raise ValueError("limit")
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "\\u2026"


def word_count(text):
    return len(re.findall(r"[\\w']+", text))


def title_case(text):
    return " ".join(w[:1].upper() + w[1:].lower() for w in text.split())


def parse_money(text):
    s = text.replace("R$", "").replace(" ", "")
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    return int(round(float(s) * 100))


def split_evenly(total, parts):
    base = total // parts
    out = [base] * parts
    remainder = total - base * parts
    for i in range(remainder):
        out[i] += 1
    return out


def business_days(start, end, holidays=()):
    days = 0
    cur = start
    while cur < end:
        if cur.weekday() < 5 and cur not in holidays:
            days += 1
        cur += timedelta(days=1)
    return days


def pct_change(before, after):
    if before == 0:
        raise ValueError("before")
    return (after - before) / before * 100
'''

TASK = """# Task 31 - budgeted bug sprint

`toolkit.py` has eight functions, all reported broken. `tests/test_toolkit.py`
covers part of the contract; hidden tests cover the rest (edge cases).

Fix the module. Requirements:
- every visible test must pass;
- do not change function names or signatures;
- stdlib only.

This task is budgeted: roughly 30 tool calls and 10 minutes. The score is
multiplied by how close you stay to that budget (under budget earns a small
bonus; over budget decays smoothly and never zeroes). Plan instead of flailing.

End your final message with:
SUMMARY: <what you fixed and how many calls you used>
"""

VISIBLE = '''import unittest
from datetime import date
import toolkit as t


class TestToolkit(unittest.TestCase):
    def test_slug(self):
        self.assertEqual(t.slugify("  Hello, World!  "), "hello-world")

    def test_truncate(self):
        self.assertEqual(t.truncate("abcdef", 3), "ab\\u2026")

    def test_words(self):
        self.assertEqual(t.word_count("don't stop"), 2)

    def test_title(self):
        self.assertEqual(t.title_case("hELLO wORLD"), "Hello World")

    def test_money(self):
        self.assertEqual(t.parse_money("R$ 1.234,56"), 123456)

    def test_split(self):
        self.assertEqual(t.split_evenly(10, 3), [4, 3, 3])

    def test_business_days(self):
        self.assertEqual(t.business_days(date(2026, 1, 5), date(2026, 1, 10)), 5)

    def test_pct_change(self):
        self.assertAlmostEqual(t.pct_change(200, 250), 25.0)

    def test_pct_change_zero(self):
        with self.assertRaises(ValueError):
            t.pct_change(0, 5)


if __name__ == "__main__":
    unittest.main()
'''

CHECK = '''import json, sys
from datetime import date
sys.path.insert(0, sys.argv[1])
import toolkit as t  # noqa

cases = json.load(open(sys.argv[2]))
passed, fails = 0, []
for c in cases:
    args = c["args"]
    if c["fn"] == "business_days":
        args = [date.fromisoformat(args[0]), date.fromisoformat(args[1])]
    try:
        got = getattr(t, c["fn"])(*args)
    except Exception as exc:  # noqa
        got = f"EXC {type(exc).__name__}"
    want = c["want"]
    if isinstance(want, (int, float)) and not isinstance(want, bool):
        ok = isinstance(got, (int, float)) and abs(got - want) < 1e-9
    else:
        ok = got == want
    if ok:
        passed += 1
    else:
        fails.append((c["fn"], args, want, got))

for f in fails[:10]:
    print("FAIL", f[0], f[1], "want", f[2], "got", f[3])
print(f"SCORE {passed}/{len(cases)}")
'''

CASES = [
    ("slugify", ["  Hello, World!  "], "hello-world"),
    ("slugify", ["a__b  c"], "a-b-c"),
    ("truncate", ["abcdef", 3], "ab\u2026"),
    ("truncate", ["abc", 3], "abc"),
    ("word_count", ["don't stop"], 2),
    ("word_count", ["O'Neil's cat"], 2),
    ("title_case", ["hELLO wORLD"], "Hello World"),
    ("title_case", ["o'neil x"], "O'neil X"),
    ("parse_money", ["R$ 1.234,56"], 123456),
    ("parse_money", ["12.34"], 1234),
    ("split_evenly", [10, 3], [4, 3, 3]),
    ("split_evenly", [11, 4], [3, 3, 3, 2]),
    ("business_days", ["2026-01-05", "2026-01-10"], 5),
    ("business_days", ["2026-01-05", "2026-01-12"], 5),
    ("pct_change", [200, 250], 25.0),
    ("pct_change", [0, 5], "EXC ValueError"),
]


def t31(root, w, fresh, hidden, tasks, answers):
    d = fresh(tasks / "t31-sprint")
    write(d / "toolkit.py", BUGGY)
    write(d / "tests" / "test_toolkit.py", VISIBLE)
    write(d / "task.md", TASK)
    cases = [{"fn": f, "args": a, "want": wanted} for f, a, wanted in CASES]
    write(hidden / "t31" / "cases.json", json.dumps(cases, indent=1))
    write(hidden / "t31" / "check.py", CHECK)
    answers["t31"] = {"cases": len(cases)}
