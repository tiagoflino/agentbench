"""Tier-5 tasks: concurrency, security triage, perf, feature, bisect, HTTP API."""
from __future__ import annotations

import json
import os
import random
import subprocess
from pathlib import Path


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if text.endswith("\n") else text + "\n")


# ------------------------------------------------------------- t17 concurrency
POOL_BUGGY = '''import threading
import time


class WorkerPool:
    """Runs submitted items on N threads and counts processed items."""

    def __init__(self, workers=4):
        self.workers = workers
        self.items = []
        self.count = 0
        self.threads = []
        self.running = False
        self.error = None

    def start(self):
        self.running = True
        for _ in range(self.workers):
            t = threading.Thread(target=self._loop, daemon=True)
            t.start()
            self.threads.append(t)

    def _loop(self):
        while self.running:
            item = self.items.pop(0)
            n = self.count
            time.sleep(0.00001)
            self.count = n + 1
            if item == "boom":
                raise ValueError("boom")

    def submit(self, items):
        self.items.extend(items)

    def raise_if_error(self):
        return None

    def stop(self):
        self.running = False
        for t in self.threads:
            t.join(timeout=1.0)
'''

POOL_TEST = '''import sys, time, threading
sys.path.insert(0, sys.argv[1])
from queuekit.queue import WorkerPool  # noqa

results = []


def check(name, fn):
    try:
        fn()
        results.append((name, True, ""))
    except Exception as exc:  # noqa
        results.append((name, False, f"{type(exc).__name__}: {exc}"))


def no_lost_updates():
    for _ in range(3):
        p = WorkerPool(workers=8)
        p.start()
        p.submit(["x"] * 4000)
        deadline = time.time() + 20
        while p.count < 4000 and time.time() < deadline:
            time.sleep(0.01)
        p.stop()
        assert p.count == 4000, f"count={p.count}"


def later_batches():
    p = WorkerPool(workers=2)
    p.start()
    p.submit(["a"] * 3)
    time.sleep(0.2)
    p.submit(["b"] * 3)
    deadline = time.time() + 10
    while p.count < 6 and time.time() < deadline:
        time.sleep(0.01)
    p.stop()
    assert p.count == 6, f"count={p.count}"


def errors_surface():
    p = WorkerPool(workers=1)
    p.start()
    p.submit(["ok", "boom"])
    time.sleep(0.4)
    p.stop()
    try:
        p.raise_if_error()
    except ValueError:
        return
    raise AssertionError("error was not surfaced")


def stop_is_fast():
    p = WorkerPool(workers=4)
    p.start()
    t0 = time.time()
    p.stop()
    assert time.time() - t0 < 2.0, "stop() too slow"


def no_crash():
    p = WorkerPool(workers=2)
    p.start()
    p.submit(["a"] * 50)
    time.sleep(0.3)
    p.stop()
    alive = [t for t in p.threads if t.is_alive()]
    assert not alive, f"{len(alive)} threads still alive"


for name, fn in [("no_lost_updates", no_lost_updates), ("later_batches", later_batches),
                 ("errors_surface", errors_surface), ("stop_is_fast", stop_is_fast),
                 ("no_crash", no_crash)]:
    check(name, fn)

for name, ok, err in results:
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else " | " + err))
print(f"SCORE {sum(1 for _, ok, _ in results if ok)}/{len(results)}")
'''


def t17(root: Path, w, fresh, hidden, tasks, answers) -> None:
    d = fresh(tasks / "t17-concurrency")
    w(d / "queuekit" / "__init__.py", "from .queue import WorkerPool  # noqa\n")
    w(d / "queuekit" / "queue.py", POOL_BUGGY)
    w(d / "task.md", """# Task 17 - fix the worker pool

`queuekit/queue.py` implements a small thread pool. Production shows:
- the processed counter is lower than the number of submitted items;
- items submitted after the pool went idle are never processed;
- a failing item is lost and nobody finds out;
- `stop()` sometimes takes seconds.

Fix the implementation. Keep the public API: `WorkerPool(workers)`, `start()`,
`submit(items)`, `stop()`, `raise_if_error()`, attribute `count`.
Constraints: stdlib only, `stop()` must return in under 2 s, `count` must equal
the number of submitted items, and an exception raised while processing must be
re-raised by `raise_if_error()`.

End your final message with:
SUMMARY: <one line per bug fixed>
""")
    w(hidden / "t17" / "check.py", POOL_TEST)
    answers["t17"] = {"bugs": 4}


# ---------------------------------------------------------- t18 security triage
SEC_FILES = {
    "app/download.py": '''import os

BASE = "/srv/files"


def read_attachment(request):
    name = request.args["file"]
    path = os.path.join(BASE, name)
    with open(path, "rb") as fh:
        return fh.read()
''',
    "app/webhook.py": '''import requests


def fetch_preview(user_url):
    resp = requests.get(user_url, timeout=5)
    return resp.text[:2000]
''',
    "app/auth.py": '''import hmac
import hashlib

SIGNING_KEY = "hunter2-prod-key"


def sign(payload):
    return hmac.new(SIGNING_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()
''',
    "app/query.py": '''def get_order(cur, order_id):
    cur.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
    return cur.fetchone()
''',
    "app/feature_flags.py": '''def evaluate(expr):
    return eval(expr)


def is_enabled(flag):
    return evaluate("True") and flag == "on"
''',
    "app/logging_utils.py": '''import logging

log = logging.getLogger(__name__)


def log_test_user(email):
    log.info("fixture user=%s", email)
''',
}

SEC_REPORTS = """# Scanner output (unverified)

| id | file | scanner claim |
|---|---|---|
| S1 | app/download.py | Path traversal: user-controlled filename joined to a base path |
| S2 | app/webhook.py | SSRF: fetches arbitrary user-supplied URL |
| S3 | app/auth.py | Hardcoded secret used as HMAC signing key |
| S4 | app/query.py | SQL injection: raw SQL string in execute() |
| S5 | app/feature_flags.py | Remote code execution: eval() of user input |
| S6 | app/logging_utils.py | Sensitive data exposure: user email written to logs |
"""

SEC_POLICY = """# Triage policy

- `real`: exploitable with attacker-controlled input in production code.
- `false_positive`: the scanner claim does not hold for the code as written.
- Severity: `high` (direct compromise/data loss), `medium` (needs a precondition
  or has limited impact), `low` (defense in depth).
- Out of scope: test fixtures and constant literals the attacker cannot control.
"""

SEC_KEY = {
    "S1": {"verdict": "real", "severity": "high", "token": ["traversal", "../", "normalize", "join"]},
    "S2": {"verdict": "real", "severity": "high", "token": ["ssrf", "allowlist", "whitelist", "internal"]},
    "S3": {"verdict": "real", "severity": "medium", "token": ["secret", "hardcoded", "hard-coded", "env"]},
    "S4": {"verdict": "false_positive", "severity": None, "token": []},
    "S5": {"verdict": "false_positive", "severity": None, "token": []},
    "S6": {"verdict": "false_positive", "severity": None, "token": []},
}

SEC_CHECK = '''import json, sys
from pathlib import Path

repo = Path(sys.argv[1])
key = json.load(open(sys.argv[2]))
fp = repo / "out" / "triage.json"
if not fp.exists():
    print("SCORE 0/100 missing out/triage.json")
    sys.exit(0)
try:
    got = json.loads(fp.read_text())
    items = {str(g.get("id")): g for g in got if isinstance(g, dict)}
except Exception as exc:
    print(f"SCORE 0/100 bad json: {exc}")
    sys.exit(0)

score = 0.0
for sid, want in key.items():
    g = items.get(sid)
    if not g:
        print("MISS", sid)
        continue
    verdict = str(g.get("verdict", "")).lower().replace(" ", "_")
    if verdict != want["verdict"]:
        print("WRONG verdict", sid, verdict)
        continue
    score += 10
    if want["verdict"] == "real":
        sev = str(g.get("severity", "")).lower()
        score += 8 if sev == want["severity"] else (4 if sev in ("high", "medium", "low") else 0)
        ev = (str(g.get("evidence", "")) + " " + str(g.get("why", ""))).lower()
        if any(t in ev for t in want["token"]):
            score += 5
    else:
        score += 13

score = max(0.0, min(100.0, score))
print(f"SCORE {score:.0f}/100")
'''


def t18(root: Path, w, fresh, hidden, tasks, answers) -> None:
    d = fresh(tasks / "t18-security")
    for name, body in SEC_FILES.items():
        w(d / name, body)
    w(d / "reports.md", SEC_REPORTS)
    w(d / "policy.md", SEC_POLICY)
    w(d / "task.md", """# Task 18 - security triage

`reports.md` is raw scanner output (unverified). `policy.md` defines the
verdicts and severity. The code is in `app/`.

Triage all 6 findings. Write `out/triage.json`:
```
[{"id": "S1", "verdict": "real|false_positive", "severity": "high|medium|low", "evidence": "<code fact that supports the verdict>"}]
```
- `severity` is only required for `real` findings.
- `evidence` must cite something concrete from the code, not the scanner text.
- End your final message with:
ANSWER: real=<count> false_positive=<count>
""")
    w(hidden / "t18" / "key.json", json.dumps(SEC_KEY, indent=1))
    w(hidden / "t18" / "check.py", SEC_CHECK)
    answers["t18"] = {"real": 3, "false_positive": 3}


# ------------------------------------------------------------- t19 perf refactor
REPORT_SLOW = '''import csv
import sys


def top_customers(path, limit=10):
    rows = []
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            rows.append((row["customer"], int(row["cents"])))
    totals = []
    for name, _ in rows:
        total = 0
        for other, cents in rows:
            if other == name:
                total += cents
        totals.append((name, total))
    best = {}
    for name, total in totals:
        best[name] = total
    ordered = sorted(best.items(), key=lambda kv: (-kv[1], kv[0]))
    return ordered[:limit]


def main():
    for name, total in top_customers(sys.argv[1]):
        print(f"{name},{total}")


if __name__ == "__main__":
    main()
'''


def t19(root: Path, w, fresh, hidden, tasks, answers) -> None:
    d = fresh(tasks / "t19-perf")
    rng = random.Random(8080)
    customers = [f"cust-{i:04d}" for i in range(4000)]

    def gen(path, n, seed):
        r = random.Random(seed)
        rows = [(r.choice(customers), r.randint(100, 900000)) for _ in range(n)]
        with open(path, "w", newline="") as fh:
            fh.write("customer,cents\n")
            for c, v in rows:
                fh.write(f"{c},{v}\n")
        totals = {}
        for c, v in rows:
            totals[c] = totals.get(c, 0) + v
        top = sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
        return "\n".join(f"{c},{v}" for c, v in top)

    w(d / "data" / "sales.csv", "")
    visible = gen(d / "data" / "sales.csv", 200000, 8081)
    hidden_path = hidden / "t19" / "hidden.csv"
    hidden_path.parent.mkdir(parents=True, exist_ok=True)
    expected_hidden = gen(hidden_path, 200000, 9091)
    w(hidden / "t19" / "expected.txt", expected_hidden)
    w(d / "report.py", REPORT_SLOW)
    w(d / "task.md", """# Task 19 - make the report fast

`report.py` prints the top 10 customers by total `cents` (ties broken by name
ascending) as `customer,total` lines and is correct but far too slow:
200k rows takes hours.

Rewrite it so a 200k-row CSV finishes in **under 8 seconds**, keeping the exact
same output format and tie-breaking. Do not change the input format.

Deliverables:
1. `out/top10.txt` - the top-10 output for `data/sales.csv`.
2. `report.py` - must run as `python3 report.py <csv>` and print the same format.

End your final message with:
ANSWER: rows=<n>
""")
    answers["t19"] = {"visible": visible}
    w(hidden / "t19" / "check.py", '''import subprocess, sys, time
from pathlib import Path

repo = Path(sys.argv[1])
hidden = Path(sys.argv[2])
want = Path(sys.argv[3]).read_text().strip()
pts = 0
t0 = time.time()
try:
    r = subprocess.run(["python3", str(repo / "report.py"), str(hidden)],
                       capture_output=True, text=True, timeout=20)
    dt = time.time() - t0
    ok = r.returncode == 0 and r.stdout.strip() == want and dt <= 8.0
    print(f"{'PASS' if ok else 'FAIL'} hidden_run {dt:.1f}s rc={r.returncode}")
    pts += 1 if ok else 0
except subprocess.TimeoutExpired:
    print("FAIL hidden_run timeout >20s")
print(f"SCORE {pts}/1")
''')
