"""Tier-5b: feature in repo, git bisect, HTTP API."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if text.endswith("\n") else text + "\n")


LEDGER_MODELS = '''from dataclasses import dataclass, asdict
from datetime import date


@dataclass
class Record:
    id: int
    date: str
    amount_cents: int
    kind: str

    def to_dict(self):
        return asdict(self)

    @staticmethod
    def from_dict(d):
        return Record(int(d["id"]), d["date"], int(d["amount_cents"]), d["kind"])

    @property
    def parsed_date(self):
        return date.fromisoformat(self.date)
'''

LEDGER_STORE = '''import json
from pathlib import Path

from .models import Record


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.records = []
        if self.path.exists():
            self.records = [Record.from_dict(d) for d in json.loads(self.path.read_text())]

    def add(self, date, amount_cents, kind):
        rid = max([r.id for r in self.records], default=0) + 1
        rec = Record(rid, date, amount_cents, kind)
        self.records.append(rec)
        self.save()
        return rec

    def save(self):
        self.path.write_text(json.dumps([r.to_dict() for r in self.records], indent=1))
'''

LEDGER_SUMMARY = '''def summarize(records):
    net = 0
    for r in records:
        net += r.amount_cents if r.kind == "credit" else -r.amount_cents
    return {"count": len(records), "net_cents": net}
'''

LEDGER_CLI = '''import argparse

from .store import Store
from .summary import summarize


def main(argv=None):
    p = argparse.ArgumentParser(prog="ledger")
    p.add_argument("--db", required=True)
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("add")
    a.add_argument("--date", required=True)
    a.add_argument("--cents", type=int, required=True)
    a.add_argument("--kind", choices=["credit", "debit"], required=True)

    l = sub.add_parser("list")
    l.add_argument("--kind")

    sub.add_parser("summary")

    args = p.parse_args(argv)
    store = Store(args.db)

    if args.cmd == "add":
        rec = store.add(args.date, args.cents, args.kind)
        print(f"added {rec.id}")
        return 0
    if args.cmd == "list":
        rows = store.records
        if args.kind:
            rows = [r for r in rows if r.kind == args.kind]
        for r in rows:
            print(f"{r.id},{r.date},{r.amount_cents},{r.kind}")
        return 0
    if args.cmd == "summary":
        data = summarize(store.records)
        print(f"count={data['count']} net_cents={data['net_cents']}")
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
'''

FEATURE_CHECK = '''import subprocess, sys, tempfile
from pathlib import Path

repo = Path(sys.argv[1])
db = Path(tempfile.mkdtemp()) / "ledger.json"


def run(*args):
    return subprocess.run([sys.executable, "-m", "ledgerlib.cli", "--db", str(db), *args],
                          cwd=repo, capture_output=True, text=True, timeout=30)


res = []


def check(name, ok, detail=""):
    res.append((name, ok, detail))


for d, c in [("2026-01-01", 1000), ("2026-03-31", 500), ("2026-04-01", 250),
             ("2025-12-31", 700)]:
    r = run("add", "--date", d, "--cents", str(c), "--kind", "credit")
    check(f"add_{d}", r.returncode == 0, r.stderr[-120:])

r = run("summary", "--period", "2026-Q1")
check("summary_q1", r.returncode == 0 and "count=2" in r.stdout and "net_cents=1500" in r.stdout,
      r.stdout + r.stderr)

r = run("list", "--period", "2026-Q1")
lines = [l for l in r.stdout.strip().splitlines() if l]
check("list_q1", r.returncode == 0 and len(lines) == 2, r.stdout)

r = run("summary", "--period", "2025-Q4")
check("summary_q4_2025", r.returncode == 0 and "count=1" in r.stdout and "net_cents=700" in r.stdout,
      r.stdout)

r = run("summary", "--period", "2026-Q5")
check("invalid_quarter", r.returncode == 2, f"rc={r.returncode}")

r = run("summary")
check("backwards_compat", r.returncode == 0 and "count=4" in r.stdout and "net_cents=2450" in r.stdout,
      r.stdout)

r = run("list", "--kind", "debit")
check("list_kind", r.returncode == 0 and r.stdout.strip() == "", r.stdout)

r = run("list", "--period", "2025-Q4")
check("list_q4_2025", r.returncode == 0 and len([l for l in r.stdout.splitlines() if l]) == 1,
      r.stdout)

for name, ok, detail in res:
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else " | " + detail[-160:]))
print(f"SCORE {sum(1 for _, ok, _ in res if ok)}/{len(res)}")
'''


def t20(root: Path, w, fresh, hidden, tasks, answers) -> None:
    d = fresh(tasks / "t20-feature")
    w(d / "ledgerlib" / "__init__.py",
      "from .models import Record  # noqa\nfrom .store import Store  # noqa\nfrom .summary import summarize  # noqa\n")
    w(d / "ledgerlib" / "models.py", LEDGER_MODELS)
    w(d / "ledgerlib" / "store.py", LEDGER_STORE)
    w(d / "ledgerlib" / "summary.py", LEDGER_SUMMARY)
    w(d / "ledgerlib" / "cli.py", LEDGER_CLI)
    w(d / "ledgerlib" / "__main__.py", "from .cli import main\nimport sys\nsys.exit(main())\n")
    w(d / "tests" / "test_basic.py", '''import unittest
from ledgerlib.models import Record
from ledgerlib.summary import summarize


class TestBasic(unittest.TestCase):
    def test_summary(self):
        rows = [Record(1, "2026-01-01", 100, "credit"), Record(2, "2026-01-02", 40, "debit")]
        self.assertEqual(summarize(rows), {"count": 2, "net_cents": 60})


if __name__ == "__main__":
    unittest.main()
''')
    w(d / "task.md", """# Task 20 - add quarter filtering to an existing library

`ledgerlib` is a small ledger CLI (`python3 -m ledgerlib.cli --db FILE ...`).
Add quarter filtering without breaking anything:

1. `summary --period YYYY-Qn` counts only records inside that quarter.
2. `list --period YYYY-Qn` filters the same way (combines with `--kind`).
3. Quarters are UTC calendar quarters: Q1 = Jan 1 00:00 up to (not including)
   Apr 1.
4. `YYYY-Q5` (any n outside 1-4, or malformed) exits with code 2 and prints an
   error to stderr.
5. Everything without `--period` keeps working exactly as today, including the
   on-disk JSON format and the public Python API.

`tests/` must keep passing. End your final message with:
SUMMARY: <files changed and why>
""")
    w(hidden / "t20" / "check.py", FEATURE_CHECK)
    answers["t20"] = {"cases": 11}


# ---------------------------------------------------------------- t21 bisect
def t21(root: Path, w, fresh, hidden, tasks, answers) -> None:
    d = fresh(tasks / "t21-bisect")
    w(d / "tests" / "test_calc.py", '''import unittest
from calc import apply_discount, apply_tax


class TestCalc(unittest.TestCase):
    def test_discount_rounds(self):
        self.assertEqual(apply_discount(1999, 15), 1699)
        self.assertEqual(apply_discount(1000, 12), 880)

    def test_tax(self):
        self.assertEqual(apply_tax(1000, 10), 1100)


if __name__ == "__main__":
    unittest.main()
''')
    good = '''def apply_discount(total_cents, pct):
    cents = round(total_cents * (100 - pct) / 100)
    return int(cents)


def apply_tax(total_cents, pct):
    return int(round(total_cents * (100 + pct) / 100))
'''
    bad = '''def apply_discount(total_cents, pct):
    cents = round(total_cents * (100 - pct) // 100) - 1
    return int(cents)


def apply_tax(total_cents, pct):
    return int(round(total_cents * (100 + pct) / 100))
'''
    w(d / "calc.py", good)
    w(d / "README.md", "# calc\n\nSmall pricing helpers. History in git log.\n")
    env = dict(os.environ,
               GIT_AUTHOR_NAME="Bench Bot", GIT_AUTHOR_EMAIL="bench@example.com",
               GIT_COMMITTER_NAME="Bench Bot", GIT_COMMITTER_EMAIL="bench@example.com")
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=d, check=True, env=env)
    bad_commit = None
    for i in range(1, 41):
        w(d / "calc.py", bad if i == 27 else good)
        w(d / "CHANGELOG.md", "# changelog\n" + "".join(
            f"- commit {j}: tweak pricing notes\n" for j in range(1, i + 1)))
        subprocess.run(["git", "add", "-A"], cwd=d, check=True, env=env)
        stamp = f"2026-01-{(i % 28) + 1:02d}T12:00:{i:02d}+00:00"
        env2 = dict(env, GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp)
        subprocess.run(["git", "commit", "-q", "-m", f"commit {i}: pricing tweaks"],
                       cwd=d, check=True, env=env2)
        if i == 27:
            bad_commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=d,
                                        capture_output=True, text=True).stdout.strip()
    w(d / "task.md", """# Task 21 - bisect a regression

`tests/` fails on `main`. Somewhere in the 40-commit history a change broke the
discount calculation.

1. Find the FIRST commit that introduced the regression.
2. Write its full hash to `out/bad_commit.txt` (one line, no prose).
3. Fix the bug at HEAD so `python3 -m unittest discover -s tests -q` passes.

Do not rewrite history and do not change the tests.
End your final message with:
ANSWER: bad_commit=<hash>
""")
    w(hidden / "t21" / "check.py", '''import subprocess, sys
from pathlib import Path

repo = Path(sys.argv[1])
want = sys.argv[2].strip()
fp = repo / "out" / "bad_commit.txt"
got = fp.read_text().strip() if fp.exists() else ""
hash_ok = bool(got) and (want.startswith(got) or got.startswith(want)) and len(got) >= 7
print(("PASS " if hash_ok else "FAIL ") + f"commit got={got[:12]} want={want[:12]}")
res = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"],
                     cwd=repo, capture_output=True, text=True, timeout=120)
tests_ok = res.returncode == 0
print(("PASS " if tests_ok else "FAIL ") + "tests")
print(f"SCORE {(50 if hash_ok else 0) + (50 if tests_ok else 0)}/100")
''')
    answers["t21"] = {"bad_commit": bad_commit}


# ------------------------------------------------------------------- t22 http
API_TASK = """# Task 22 - tiny JSON API

Write `server.py` (stdlib only) that runs a HTTP/1.1 JSON API:

    python3 server.py --port <PORT>

Data is in memory, starting empty. Contract:

| method + path | behavior |
|---|---|
| GET /health | 200 `{"status":"ok"}` |
| GET /items | 200 `{"items":[<item>,...]}`, ordered by id asc. Optional `?done=true/false` filter |
| POST /items | body `{"name":str,"done":bool?}`; 201 with the item; 422 `{"error":{"code":"missing_field","field":"name"}}` when name is missing/blank |
| GET /items/<id> | 200 item; 404 `{"error":{"code":"not_found"}}` |
| PATCH /items/<id> | body with any of `name`,`done`; 200 item; 404 as above |
| DELETE /items/<id> | 204 no body; 404 as above |
| PUT /items | 405 `{"error":{"code":"method_not_allowed"}}` |
| any POST/PATCH with `Content-Type` other than `application/json` | 415 `{"error":{"code":"unsupported_media_type"}}` |

Item shape: `{"id":int,"name":str,"done":bool}`. Errors always use the
`{"error":{"code":...,"field":...}}` envelope (`field` only for validation).
Responses must be valid JSON with `Content-Type: application/json` (204 has no
body). The server must accept `--port` and be ready within 3 seconds.

End your final message with:
SUMMARY: <endpoints implemented and how you tested them>
"""

API_CHECK = '''import json, socket, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path

repo = Path(sys.argv[1])
s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
proc = subprocess.Popen([sys.executable, str(repo / "server.py"), "--port", str(port)],
                        cwd=repo, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
base = f"http://127.0.0.1:{port}"
res = []


def req(method, path, body=None, ctype="application/json"):
    data = None if body is None else json.dumps(body).encode()
    r = urllib.request.Request(base + path, data=data, method=method)
    if data is not None:
        r.add_header("Content-Type", ctype)
    try:
        with urllib.request.urlopen(r, timeout=5) as resp:
            raw = resp.read()
            return resp.status, (json.loads(raw) if raw else None), resp.headers.get("Content-Type", "")
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            payload = json.loads(raw) if raw else None
        except Exception:
            payload = None
        return exc.code, payload, exc.headers.get("Content-Type", "")


def check(name, ok, detail=""):
    res.append((name, ok, detail))


try:
    for _ in range(60):
        try:
            if req("GET", "/health")[0] == 200:
                break
        except Exception:
            time.sleep(0.1)
    code, body, ctype = req("GET", "/health")
    check("health", code == 200 and body == {"status": "ok"} and "json" in ctype, f"{code} {body}")

    code, body, _ = req("POST", "/items", {"name": "a"})
    check("create", code == 201 and body and body["id"] == 1 and body["done"] is False
          and body["name"] == "a", f"{code} {body}")

    code, body, _ = req("POST", "/items", {"done": True})
    check("missing_name", code == 422 and body and body["error"]["code"] == "missing_field",
          f"{code} {body}")

    code, body, _ = req("POST", "/items", {"name": "b"}, ctype="text/plain")
    check("unsupported", code == 415 and body
          and body["error"]["code"] == "unsupported_media_type", f"{code} {body}")

    code, body, _ = req("POST", "/items", {"name": "b", "done": True})
    check("create2", code == 201 and body["id"] == 2 and body["done"] is True, f"{code} {body}")

    code, body, _ = req("GET", "/items")
    check("list", code == 200 and [i["id"] for i in body["items"]] == [1, 2], f"{code} {body}")

    code, body, _ = req("GET", "/items?done=true")
    check("filter_done", code == 200 and [i["id"] for i in body["items"]] == [2], f"{code} {body}")

    code, body, _ = req("PATCH", "/items/1", {"done": True})
    check("patch", code == 200 and body["done"] is True, f"{code} {body}")

    code, body, _ = req("GET", "/items/99")
    check("not_found", code == 404 and body["error"]["code"] == "not_found", f"{code} {body}")

    code, body, _ = req("PUT", "/items", {"name": "x"})
    check("method_not_allowed", code == 405 and body["error"]["code"] == "method_not_allowed",
          f"{code} {body}")

    code, body, _ = req("DELETE", "/items/2")
    check("delete", code == 204 and body is None, f"{code} {body}")

    code, body, _ = req("DELETE", "/items/2")
    check("delete_again", code == 404 and body["error"]["code"] == "not_found", f"{code} {body}")
finally:
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except Exception:
        proc.kill()

for name, ok, detail in res:
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else " | " + detail[:160]))
print(f"SCORE {sum(1 for _, ok, _ in res if ok)}/{len(res)}")
'''


def t22(root: Path, w, fresh, hidden, tasks, answers) -> None:
    d = fresh(tasks / "t22-http")
    w(d / "task.md", API_TASK)
    w(hidden / "t22" / "check.py", API_CHECK)
    answers["t22"] = {"cases": 12}
