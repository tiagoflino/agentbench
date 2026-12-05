"""Domain-knowledge tasks: calendar semantics and fixed-income day counts."""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import date
from pathlib import Path

REF = Path(__file__).resolve().parent.parent / "reference"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if text.endswith("\n") else text + "\n")


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.path.pop(0)
    return mod


T27_TASK = """# Task 27 - calendar semantics

Implement `calendar_kit.py` with four functions. Graded against the standards,
not against examples.

1. `iso_week(d)` -> `"YYYY-Www"` following ISO-8601 week-numbering (week-year,
   not calendar year; weeks start Monday).
2. `nth_weekday(year, month, weekday, n)` -> `datetime.date`. `weekday` is
   0=Monday. `n` is 1-based; negative counts from the end (-1 = last).
3. `add_business_days(dt, n, tz)` -> ISO-8601 string with offset. `dt` is
   ISO-8601 with offset. Weekends and the dates in `holidays.txt` are not
   business days. Local wall-clock time must be preserved (09:00 stays 09:00)
   and the result must be DST-correct for the zone.
4. `easter(year)` -> `datetime.date`, Gregorian computus (Western Easter).
5. `brazilian_holidays(year)` -> sorted list of ISO date strings for the national
   holidays of that year: the fixed ones (01-01, 04-21, 05-01, 09-07, 10-12,
   11-02, 11-15, 11-20, 12-25) plus Carnaval Monday/Tuesday, Good Friday and
   Corpus Christi, all derived from Easter.

No third-party libraries. End your final message with:
SUMMARY: <what you implemented and how you verified it>
"""

T27_CHECK = '''import json, sys
from datetime import date
sys.path.insert(0, sys.argv[1])
import calendar_kit as ck  # noqa

cases = json.load(open(sys.argv[2]))
passed, fails = 0, []
for c in cases:
    try:
        if c["fn"] == "iso_week":
            got = str(ck.iso_week(date.fromisoformat(c["d"])))
        elif c["fn"] == "nth_weekday":
            got = str(ck.nth_weekday(*c["args"]))
        elif c["fn"] == "add_business_days":
            got = ck.add_business_days(*c["args"])
        elif c["fn"] == "easter":
            got = str(ck.easter(c["args"][0]))
        else:
            got = ck.brazilian_holidays(c["args"][0])
        ok = got == c["want"]
    except Exception as exc:  # noqa
        ok, got = False, type(exc).__name__
    if ok:
        passed += 1
    else:
        fails.append((c, got))

for c, got in fails[:10]:
    print("FAIL", c["fn"], c.get("args") or c.get("d"), "want", c["want"], "got", got)
print(f"SCORE {passed}/{len(cases)}")
'''

T28_TASK = """# Task 28 - fixed-income day counts

Implement `bond_math.py` with:

1. `day_count(start, end, basis)` -> float fraction. Basis is one of
   `ACT/360`, `ACT/365F`, `30/360 US`, `30E/360`, using the standard ISDA/SIFMA
   definitions (including the end-of-month adjustments that distinguish
   `30/360 US` from `30E/360`).
2. `accrued_interest(face, coupon_pct, start, end, basis)` -> float:
   `face * coupon_pct/100 * day_count(...)`.
3. `business_day(d, convention, holidays)` -> `datetime.date`, for conventions
   `Following`, `ModifiedFollowing`, `Preceding`, `ModifiedPreceding` (the
   modified variants stay inside the month of `d`).
   `modified_following(d, holidays)` is kept as an alias for
   `business_day(d, "ModifiedFollowing", holidays)`.

Anchors that separate the two 30/360 variants (days between the dates):
`2026-02-28 -> 2026-03-31` gives `0.091667` under `30/360 US` and `0.088889`
under `30E/360`; `2026-01-31 -> 2026-02-28` gives `0.077778` under both.

Dates are `datetime.date`; `holidays` is a list of dates. No third-party libs.
Outputs are compared as `f"{value:.6f}"` / `f"{value:.2f}"`, so return numbers.

End your final message with:
SUMMARY: <which conventions you implemented and how you checked them>
"""

T28_CHECK = '''import json, sys
from datetime import date
sys.path.insert(0, sys.argv[1])
import bond_math as bm  # noqa

D = date.fromisoformat
cases = json.load(open(sys.argv[2]))
passed, fails = 0, []
for c in cases:
    try:
        if c["fn"] == "day_count":
            got = f"{bm.day_count(D(c['a']), D(c['b']), c['basis']):.6f}"
        elif c["fn"] == "accrued":
            got = f"{bm.accrued_interest(c['face'], c['coupon'], D(c['a']), D(c['b']), c['basis']):.2f}"
        else:
            got = str(bm.business_day(D(c["a"]), c["conv"], [D(h) for h in c["holidays"]]))
        ok = got == c["want"]
    except Exception as exc:  # noqa
        ok, got = False, type(exc).__name__
    if ok:
        passed += 1
    else:
        fails.append((c, got))

for c, got in fails[:10]:
    print("FAIL", c["fn"], c.get("a"), c.get("basis", ""), "want", c["want"], "got", got)
print(f"SCORE {passed}/{len(cases)}")
'''


def t27(root, w, fresh, hidden, tasks, answers):
    d = fresh(tasks / "t27-calendar")
    holidays = ["2026-01-01", "2026-02-16", "2026-02-17", "2026-04-03", "2026-04-21",
                "2026-05-01", "2026-06-04", "2026-09-07", "2026-10-12", "2026-11-02",
                "2026-11-15", "2026-11-20", "2026-12-25"]
    write(d / "holidays.txt", "\n".join(holidays))
    write(d / "task.md", T27_TASK)

    ref = _load(REF / "t27" / "calendar_kit.py", "ref_t27")
    cases = []
    for s in ["2026-01-01", "2027-01-01", "2024-12-30", "2026-12-31", "2021-01-03",
              "2025-12-29", "2019-12-30"]:
        cases.append({"fn": "iso_week", "d": s, "want": ref.iso_week(date.fromisoformat(s))})
    for args in [(2026, 1, 0, 1), (2026, 5, 4, -1), (2024, 2, 3, -1),
                 (2026, 3, 6, 2), (2025, 12, 2, -2), (2026, 2, 4, 4)]:
        cases.append({"fn": "nth_weekday", "args": list(args),
                      "want": str(ref.nth_weekday(*args))})
    for args in [("2026-01-02T09:00:00-03:00", 21, "America/Sao_Paulo"),
                 ("2026-12-24T09:00:00-03:00", 1, "America/Sao_Paulo"),
                 ("2018-11-02T09:00:00-03:00", 1, "America/Sao_Paulo"),
                 ("2026-03-27T09:00:00-03:00", 1, "America/Sao_Paulo"),
                 ("2026-01-05T09:00:00-03:00", -1, "America/Sao_Paulo")]:
        cases.append({"fn": "add_business_days", "args": list(args),
                      "want": ref.add_business_days(*args, holidays=holidays)})
    for year in (2026, 2024, 2025, 2038, 2019):
        cases.append({"fn": "easter", "args": [year], "want": str(ref.easter(year))})
    for year in (2026, 2027, 2028):
        cases.append({"fn": "brazilian_holidays", "args": [year],
                      "want": ref.brazilian_holidays(year)})

    write(hidden / "t27" / "cases.json", json.dumps(cases, indent=1))
    write(hidden / "t27" / "check.py", T27_CHECK)
    answers["t27"] = {"cases": len(cases)}


def t28(root, w, fresh, hidden, tasks, answers):
    d = fresh(tasks / "t28-daycount")
    write(d / "task.md", T28_TASK)

    ref = _load(REF / "t28" / "bond_math.py", "ref_t28")
    D = date.fromisoformat
    pairs = [("2026-01-15", "2026-03-31"), ("2026-01-31", "2026-02-28"),
             ("2025-12-31", "2026-01-31"), ("2026-02-28", "2026-03-31"),
             ("2024-02-29", "2024-03-31"), ("2026-01-30", "2026-08-31")]
    cases = []
    for a, b in pairs:
        for basis in ("ACT/360", "ACT/365F", "30/360 US", "30E/360"):
            cases.append({"fn": "day_count", "a": a, "b": b, "basis": basis,
                          "want": f"{ref.day_count(D(a), D(b), basis):.6f}"})
    for face, coupon, a, b, basis in [
            (100000, 10.5, "2026-01-15", "2026-03-31", "ACT/360"),
            (250000, 6.0, "2026-01-31", "2026-02-28", "30/360 US"),
            (1000000, 4.25, "2024-02-29", "2024-03-31", "ACT/365F"),
            (500000, 8.0, "2025-12-31", "2026-01-31", "30E/360")]:
        cases.append({"fn": "accrued", "face": face, "coupon": coupon, "a": a, "b": b,
                      "basis": basis,
                      "want": f"{ref.accrued_interest(face, coupon, D(a), D(b), basis):.2f}"})
    cal = [D("2026-01-01"), D("2026-02-16"), D("2026-02-17")]
    for s in ["2026-01-31", "2026-02-14", "2026-01-05", "2026-05-31", "2026-02-15"]:
        for conv in ("Following", "ModifiedFollowing", "Preceding", "ModifiedPreceding"):
            cases.append({"fn": "business_day", "a": s, "conv": conv,
                          "holidays": [h.isoformat() for h in cal],
                          "want": str(ref.business_day(D(s), conv, cal))})

    write(hidden / "t28" / "cases.json", json.dumps(cases, indent=1))
    write(hidden / "t28" / "check.py", T28_CHECK)
    answers["t28"] = {"cases": len(cases)}
