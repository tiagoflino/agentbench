"""Benchmark-inspired but procedurally generated: HumanEval-like and math word problems."""
from __future__ import annotations

import importlib.util
import json
import random
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

REF = Path(__file__).resolve().parent.parent / "reference"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if text.endswith("\n") else text + "\n")


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.path.pop(0)
    return mod


FUNCS = [
    ("rle_encode", "(s: str) -> str",
     "Run-length encode: 'aaab' -> 'a3b1'. Empty string -> ''."),
    ("rle_decode", "(s: str) -> str",
     "Inverse of rle_encode; the input is always valid."),
    ("balanced", "(s: str, pairs: str) -> bool",
     "pairs is a flat string like '()[]{}' (open, close, open, close...). "
     "True iff every bracket is closed in the right order and nothing is left open."),
    ("rotate", "(m: list) -> list",
     "Rotate a rectangular matrix 90 degrees clockwise."),
    ("caesar", "(s: str, k: int, alphabet: str) -> str",
     "Shift letters of `alphabet` by k (mod len). A character whose swapcase is in "
     "the alphabet is shifted and keeps its case; everything else is unchanged."),
    ("top_k_words", "(text: str, k: int) -> list",
     "Lowercase, keep [a-z']+ tokens, return the k most frequent words; ties by "
     "alphabetical order."),
    ("merge_intervals", "(intervals: list) -> list",
     "Merge half-open [start, end] pairs that touch or overlap; return sorted "
     "lists [start, end]."),
    ("base_convert", "(n: int, base: int) -> str",
     "Convert an integer to base 2..36 using 0-9a-z, lowercase, '-' for negatives. "
     "Raise ValueError outside that range."),
    ("chunk_ranges", "(nums: list) -> str",
     "Sorted unique ints -> compressed ranges: [1,2,3,5] -> '1-3,5'."),
    ("parse_duration", "(s: str) -> int",
     "Parse '1h30m', '45s', '2h' into seconds; raise ValueError on malformed input."),
    ("sort_records", "(rows: list, keys: list) -> list",
     "Stable multi-key sort of dicts. 'field' ascending, '-field' descending; "
     "rows with None in that field go last regardless of direction."),
]

T29_TASK = """# Task 29 - implementation sheet (procedural, HumanEval-style)

Implement every function below in `coding_kit.py`. Hidden tests use different
inputs from the examples, so do not hardcode.

{specs}

Rules: stdlib only, exact return values (no extra whitespace), keep the
signatures. End your final message with:
SUMMARY: <which functions you verified and how>
"""

T29_CHECK = '''import json, sys
sys.path.insert(0, sys.argv[1])
import coding_kit as ck  # noqa

cases = json.load(open(sys.argv[2]))
passed, fails = 0, []
for c in cases:
    try:
        got = getattr(ck, c["fn"])(*c["args"])
    except Exception as exc:  # noqa
        got = f"EXC {type(exc).__name__}"
    if c["raise"]:
        ok = isinstance(got, str) and got.startswith("EXC ValueError")
    else:
        ok = got == c["want"]
    if ok:
        passed += 1
    else:
        fails.append((c, got))

for c, got in fails[:12]:
    print(f"FAIL {c['fn']}{c['args']} want {c['want']} got {got}")
print(f"SCORE {passed}/{len(cases)}")
'''


def t29(root, w, fresh, hidden, tasks, answers):
    d = fresh(tasks / "t29-coding")
    ref = _load(REF / "t29" / "coding_kit.py", "ref_t29")
    rng = random.Random(2901)

    examples = {
        "rle_encode": [["aaab"], ["abcd"], [""], ["wwwwwwwwwwww"]],
        "rle_decode": [["a3b1"], ["x1"], ["z12"]],
        "balanced": [["([]{})", "()[]{}"], ["(]", "()[]{}"], ["", "()[]{}"], ["<a>", "<>"]],
        "rotate": [[[[1, 2], [3, 4]]], [[[1, 2, 3]]], [[[1], [2], [3]]]],
        "caesar": [["abc", 2, "abcdefghijklmnopqrstuvwxyz"], ["XyZ", 3, "abcdefghijklmnopqrstuvwxyz"],
                   ["a-b", 1, "abc"]],
        "top_k_words": [["the cat the dog", 2], ["a b c", 3]],
        "merge_intervals": [[[[1, 3], [2, 5], [8, 9]]], [[[1, 2], [2, 3]]], [[]]],
        "base_convert": [[255, 16], [-10, 2], [0, 7], [35, 36]],
        "chunk_ranges": [[[1, 2, 3, 5, 7, 8]], [[4]], [[]]],
        "parse_duration": [["1h30m"], ["45s"], ["2h"]],
        "sort_records": [[[{"a": 2, "b": 1}, {"a": 1, "b": 2}], ["a"]],
                         [[{"a": 1, "b": None}, {"a": 1, "b": 3}], ["a", "-b"]]],
    }
    specs = []
    for name, sig, doc in FUNCS:
        lines = [f"### `{name}{sig}`", "", doc, ""]
        for args in examples[name]:
            val = getattr(ref, name)(*args)
            lines.append(f"- `{name}({', '.join(json.dumps(a) for a in args)})` -> `{json.dumps(val)}`")
        specs.append("\n".join(lines))
    write(d / "task.md", T29_TASK.format(specs="\n\n".join(specs)))

    cases = []
    words = ["alpha", "beta", "gamma", "delta", "epsilon", "zeta"]
    for _ in range(10):
        s = "".join(rng.choice("abc") for _ in range(rng.randint(1, 8)))
        cases.append({"fn": "rle_encode", "args": [s], "want": ref.rle_encode(s), "raise": False})
        cases.append({"fn": "rle_decode", "args": [ref.rle_encode(s)], "want": s, "raise": False})
        cases.append({"fn": "balanced", "args": [s + "()", "()[]{}"],
                      "want": ref.balanced(s + "()", "()[]{}"), "raise": False})
        m = [[rng.randint(0, 9) for _ in range(3)] for _ in range(2)]
        cases.append({"fn": "rotate", "args": [m], "want": ref.rotate(m), "raise": False})
        txt = " ".join(rng.choice(words) for _ in range(12))
        cases.append({"fn": "top_k_words", "args": [txt, 3], "want": ref.top_k_words(txt, 3),
                      "raise": False})
        ints = sorted(rng.sample(range(1, 40), 6))
        ivs = [[i, i + rng.randint(0, 4)] for i in ints]
        cases.append({"fn": "merge_intervals", "args": [ivs],
                      "want": ref.merge_intervals(ivs), "raise": False})
        n = rng.randint(-5000, 5000)
        b = rng.choice([2, 8, 16, 36])
        cases.append({"fn": "base_convert", "args": [n, b], "want": ref.base_convert(n, b),
                      "raise": False})
        nums = sorted(rng.sample(range(1, 60), 7))
        cases.append({"fn": "chunk_ranges", "args": [nums],
                      "want": ref.chunk_ranges(nums), "raise": False})

    for _ in range(10):
        h, mnt, sec = rng.randint(0, 5), rng.randint(0, 59), rng.randint(0, 59)
        dur = f"{h}h{mnt}m{sec}s"
        cases.append({"fn": "parse_duration", "args": [dur], "want": ref.parse_duration(dur),
                      "raise": False})
        rows = [{"k": rng.randint(0, 3), "v": rng.choice([None, "a", "b", "c"])} for _ in range(5)]
        cases.append({"fn": "sort_records", "args": [rows, ["k", "-v"]],
                      "want": ref.sort_records(rows, ["k", "-v"]), "raise": False})
        alpha = "abcdefghijklmnopqrstuvwxyz"
        shift = rng.randint(1, 25)
        cases.append({"fn": "caesar", "args": ["Hello, World", shift, alpha],
                      "want": ref.caesar("Hello, World", shift, alpha), "raise": False})

    write(hidden / "t29" / "cases.json", json.dumps(cases))
    write(hidden / "t29" / "check.py", T29_CHECK)
    answers["t29"] = {"cases": len(cases)}


# ------------------------------------------------------------------ t30 math
MATH_TASK = """# Task 30 - word problems (procedural, GSM8K-style)

Solve the problems below. Numbers are randomised per build, so memorising known
datasets does not help. Write `out/answers.json`:

```
[{{"id": 1, "answer": "1234.56"}}, ...]
```

Every answer is a decimal number rounded half-up to 2 decimals, written with a
dot and no thousands separator. Graded with a tolerance of 0.005, so formatting
edge cases do not matter but the value does.

{problems}

End your final message with:
ANSWER: solved=<n>
"""

T30_CHECK = '''import json, sys
from decimal import Decimal
from pathlib import Path

repo = Path(sys.argv[1])
key = json.load(open(sys.argv[2]))
fp = repo / "out" / "answers.json"
if not fp.exists():
    print("SCORE 0/100 missing out/answers.json")
    sys.exit(0)
try:
    got = {int(a["id"]): str(a["answer"]) for a in json.loads(fp.read_text())}
except Exception as exc:
    print(f"SCORE 0/100 bad json: {exc}")
    sys.exit(0)

ok = 0
for item in key:
    raw = got.get(item["id"], "")
    try:
        val = Decimal(str(raw).replace(",", "").replace("R$", "").strip())
        good = abs(val - Decimal(item["answer"])) <= Decimal("0.005")
    except Exception:
        good = False
    if good:
        ok += 1
    else:
        print(f"FAIL q{item['id']} got {raw!r} want {item['answer']}")
print(f"SCORE {ok}/{len(key)}")
'''


def _money(x):
    return str(Decimal(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def t30(root, w, fresh, hidden, tasks, answers):
    d = fresh(tasks / "t30-math")
    rng = random.Random(3007)
    problems, key = [], []

    def add(text, value, kind="money"):
        idx = len(problems) + 1
        problems.append(f"{idx}. {text}")
        key.append({"id": idx, "answer": _money(value)})

    p = rng.randint(8000, 40000); r = rng.choice([3, 4.5, 6, 7.25]); n = rng.randint(3, 9)
    add(f"A fund of R$ {p:,} grows {r}% per year, compounded annually. Value after {n} years?",
        p * (1 + r / 100) ** n)
    a, b = rng.randint(4, 12), rng.randint(5, 15)
    add(f"Worker A finishes a job in {a} days, B in {b} days. Working together, "
        f"how many days (2 decimals)?", a * b / (a + b), "days")
    x, px = rng.randint(10, 40), rng.choice([5, 10, 12.5]); y, py = rng.randint(10, 40), rng.choice([25, 30, 40])
    add(f"Mix {x} L of a {px}% solution with {y} L of a {py}% solution. "
        f"Final concentration (%)?", (x * px + y * py) / (x + y), "pct")
    d1, s1, d2, s2 = rng.randint(50, 200), rng.randint(40, 90), rng.randint(50, 200), rng.randint(40, 90)
    add(f"Leg 1: {d1} km at {s1} km/h; leg 2: {d2} km at {s2} km/h. Average speed (km/h)?",
        (d1 + d2) / (d1 / s1 + d2 / s2), "speed")
    total = rng.randint(1200, 9000); ra, rb, rc = sorted(rng.sample(range(1, 9), 3))
    add(f"Split R$ {total:,} in the ratio {ra}:{rb}:{rc}. Largest share?",
        total * rc / (ra + rb + rc))
    price = rng.randint(200, 1500); d1p, d2p = rng.choice([10, 15, 20]), rng.choice([5, 10, 12.5])
    add(f"A R$ {price:,} item gets {d1p}% off, then another {d2p}% off the reduced price. Final price?",
        price * (1 - d1p / 100) * (1 - d2p / 100))
    cost, sell = rng.randint(40, 400), rng.randint(50, 900)
    add(f"Cost R$ {cost}, sold for R$ {sell}. Gross margin (%)?",
        (sell - cost) / sell * 100, "pct")
    kmh, t = rng.randint(36, 144), rng.randint(10, 90)
    add(f"A car at {kmh} km/h for {t} seconds covers how many metres?", kmh / 3.6 * t, "metres")
    a0, step, terms = rng.randint(1, 20), rng.randint(2, 9), rng.randint(10, 40)
    add(f"Arithmetic series starting at {a0}, step {step}, {terms} terms. Sum?",
        terms * (2 * a0 + (terms - 1) * step) / 2)
    f, price_u, var = rng.randint(20000, 90000), rng.randint(80, 300), rng.randint(20, 70)
    add(f"Fixed cost R$ {f:,}, unit price R$ {price_u}, unit variable cost R$ {var}. "
        f"Break-even units (round up)?", -(-f // (price_u - var)), "units")
    start, end = rng.randint(400, 2000), rng.randint(300, 2500)
    add(f"A price moves from R$ {start} to R$ {end}. Percentage change (%)?",
        (end - start) / start * 100, "pct")
    p1, p2, p3 = rng.randint(100, 400), rng.randint(100, 400), rng.randint(100, 400)
    add(f"Three warehouses hold {p1}, {p2} and {p3} units. After moving 15% of the "
        f"largest one to the smallest, how many units does the smallest hold?",
        min(p1, p2, p3) + 0.15 * max(p1, p2, p3), "units")

    write(d / "task.md", MATH_TASK.format(problems="\n".join(problems)))
    write(hidden / "t30" / "key.json", json.dumps(key, indent=1))
    write(hidden / "t30" / "check.py", T30_CHECK)
    answers["t30"] = {"problems": len(key)}
