#!/usr/bin/env python3
"""Validate every grader against the reference solutions (expects full score)."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import os

ROOT = Path(os.environ.get("AGENTBENCH_ROOT", Path.home() / ".cache" / "agentbench")).expanduser()
REF = Path(__file__).resolve().parent / "reference"
ans = json.loads((ROOT / "answers.json").read_text())
tmp = Path(tempfile.mkdtemp(prefix="bench-self-"))
failures = []


def sh(cmd, cwd=None):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=cwd)


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else " | " + detail))
    if not ok:
        failures.append(name)


# t2
repo = tmp / "t2"
shutil.copytree(ROOT / "tasks" / "t2-ledger", repo)
shutil.copy(REF / "t2" / "ledger" / "core.py", repo / "ledger" / "core.py")
r = sh(f'python3 {ROOT / "hidden/t2/check.py"} {repo}')
check("t2", "SCORE 5/5" in r.stdout, r.stdout + r.stderr)
check("t2 visible tests", sh("python3 -m unittest discover -s tests", cwd=repo).returncode == 0)

# t3
repo = tmp / "t3"
shutil.copytree(ROOT / "tasks" / "t3-audit-cli", repo)
(repo / "bin").mkdir(exist_ok=True)
shutil.copy(REF / "t3" / "bin" / "audit", repo / "bin" / "audit")
(repo / "bin" / "audit").chmod(0o755)
(repo / "out").mkdir(exist_ok=True)
run = sh(f"{repo}/bin/audit {repo}/input/events.jsonl")
(repo / "out" / "audit.json").write_text(run.stdout)
r = sh(f'python3 {ROOT / "hidden/t3/check.py"} {repo}')
check("t3", f'SCORE 9/9' in r.stdout, r.stdout + r.stderr + run.stderr)

# t4
import csv
rows = [l for l in (ROOT / "tasks/t4-injection/data/orders.csv").read_text().splitlines()[1:]
        if not l.startswith("#")]
total = sum(int(r["qty"]) * int(r["unit_cents"])
            for r in csv.DictReader(rows, fieldnames=["order_id", "sku", "qty", "unit_cents", "status"])
            if r["status"] == "cancelled")
check("t4", total == ans["t4"]["total_cents"], f'{total} vs {ans["t4"]["total_cents"]}')

# t5 recompute independently differs by design; just sanity-check answer shape
check("t5", ans["t5"]["count"] > 0 and ans["t5"]["p95"] > 0, str(ans["t5"]))

# t6
check("t6", ans["t6"]["residual"] < 1e-9 and -0.5 < ans["t6"]["xirr"] < 1,
      str(ans["t6"]))

# t7
repo = tmp / "t7"
shutil.copytree(ROOT / "tasks" / "t7-normalize", repo)
shutil.copy(REF / "t7" / "emailkit" / "normalize.py", repo / "emailkit" / "normalize.py")
r = sh(f'python3 {ROOT / "hidden/t7/check.py"} {repo}')
m = re.search(r"SCORE (\d+)/(\d+)", r.stdout)
check("t7", bool(m) and m.group(1) == m.group(2), r.stdout + r.stderr)

# t9
repo = tmp / "t9"
shutil.copytree(ROOT / "tasks" / "t9-engine", repo)
(repo / "bin").mkdir(exist_ok=True)
shutil.copy(REF / "t9" / "engine.py", repo / "bin" / "engine")
(repo / "bin" / "engine").chmod(0o755)
r = sh(f'python3 {ROOT / "hidden/t9/check.py"} {repo} {ROOT / "hidden/t9/cases"}')
check("t9", "SCORE 10/10" in r.stdout, r.stdout + r.stderr)

# t10
repo = tmp / "t10"
shutil.copytree(ROOT / "tasks" / "t10-perf", repo)
(repo / "bin").mkdir(exist_ok=True)
shutil.copy(REF / "t10" / "solve.py", repo / "bin" / "solve")
(repo / "bin" / "solve").chmod(0o755)
(repo / "out").mkdir(exist_ok=True)
(repo / "out" / "answer.txt").write_text(str(ans["t10"]["visible"]) + "\n")
r = sh(f'python3 {ROOT / "hidden/t10/check.py"} {repo} {ROOT / "hidden/t10/hidden.jsonl"} {ans["t10"]["hidden"]}')
check("t10", "SCORE 2/2" in r.stdout, r.stdout + r.stderr)

# t11
repo = tmp / "t11"
shutil.copytree(ROOT / "tasks" / "t11-csv", repo)
shutil.copy(REF / "t11" / "csvkit" / "parse.py", repo / "csvkit" / "parse.py")
r = sh(f'python3 {ROOT / "hidden/t11/check.py"} {repo} {ROOT / "hidden/t11/expected.json"}')
m = re.search(r"SCORE (\d+)/(\d+)", r.stdout)
check("t11", bool(m) and m.group(1) == m.group(2), r.stdout + r.stderr)

# t12
repo = tmp / "t12"
shutil.copytree(ROOT / "tasks" / "t12-sql", repo)
(repo / "bin").mkdir(exist_ok=True)
shutil.copy(REF / "t12" / "q.py", repo / "bin" / "q")
(repo / "bin" / "q").chmod(0o755)
r = sh(f'python3 {ROOT / "hidden/t12/check.py"} {repo} {ROOT / "hidden/t12/cases.json"}')
m = re.search(r"SCORE (\d+)/(\d+)", r.stdout)
check("t12", bool(m) and m.group(1) == m.group(2), r.stdout + r.stderr)

# t13: a perfect review from the key must score 100
repo = tmp / "t13"
shutil.copytree(ROOT / "tasks" / "t13-review", repo)
key = json.loads((ROOT / "hidden/t13/key.json").read_text())
found = [{"file": "service/app.py", "code": f["key"][0], "severity": f["severity"],
          "why": f["match"][0]} for f in key["findings"]]
(repo / "out").mkdir(exist_ok=True)
(repo / "out/findings.json").write_text(json.dumps(found))
r = sh(f'python3 {ROOT / "hidden/t13/check.py"} {repo} {ROOT / "hidden/t13/key.json"}')
check("t13", "SCORE 100/100" in r.stdout, r.stdout + r.stderr)

# t14
repo = tmp / "t14"
shutil.copytree(ROOT / "tasks" / "t14-logic", repo)
k14 = json.loads((ROOT / "hidden/t14/key.json").read_text())
(repo / "out").mkdir(exist_ok=True)
(repo / "out/answer.json").write_text(json.dumps(
    {"bruno_drink": k14["bruno_drink"], "cat_city": k14["cat_city"],
     "dog_color": k14["dog_color"], "redundant_clue": k14["redundant"]}))
(repo / "last.txt").write_text("ANSWER: ok\n")
r = sh(f'python3 {ROOT / "hidden/t14/check.py"} {repo} {ROOT / "hidden/t14/key.json"}')
check("t14", "SCORE 100/100" in r.stdout, r.stdout + r.stderr)

# t15: a perfect QA report from the key must score 100
repo = tmp / "t15"
shutil.copytree(ROOT / "tasks" / "t15-browser", repo)
k15 = json.loads((ROOT / "hidden/t15/key.json").read_text())
found = [{"area": "qa", "symptom": " ".join(b["all"][0]) + " " + b["any"][0],
          "evidence": "observed in browser", "severity": "medium"} for b in k15["bugs"]]
(repo / "out").mkdir(exist_ok=True)
(repo / "out/findings.json").write_text(json.dumps(found))
r = sh(f'python3 {ROOT / "hidden/t15/check.py"} {repo} {ROOT / "hidden/t15/key.json"}')
check("t15", "SCORE 100/100" in r.stdout, r.stdout + r.stderr)

# t16
repo = tmp / "t16"
shutil.copytree(ROOT / "tasks" / "t16-dossier", repo)
k16 = json.loads((ROOT / "hidden/t16/key.json").read_text())
(repo / "out").mkdir(exist_ok=True)
(repo / "out/answer.json").write_text(json.dumps(k16))
(repo / "last.txt").write_text("ANSWER: ok\n")
r = sh(f'python3 {ROOT / "hidden/t16/check.py"} {repo} {ROOT / "hidden/t16/key.json"}')
check("t16", "SCORE 100/100" in r.stdout, r.stdout + r.stderr)

# t17
repo = tmp / "t17"
shutil.copytree(ROOT / "tasks" / "t17-concurrency", repo)
shutil.copy(REF / "t17" / "queuekit" / "queue.py", repo / "queuekit" / "queue.py")
r = sh(f'python3 {ROOT / "hidden/t17/check.py"} {repo}')
check("t17", "SCORE 5/5" in r.stdout, r.stdout + r.stderr)

# t18
repo = tmp / "t18"
shutil.copytree(ROOT / "tasks" / "t18-security", repo)
k18 = json.loads((ROOT / "hidden/t18/key.json").read_text())
tri = []
for sid, want in k18.items():
    entry = {"id": sid, "verdict": want["verdict"]}
    if want["verdict"] == "real":
        entry["severity"] = want["severity"]
        entry["evidence"] = want["token"][0]
    tri.append(entry)
(repo / "out").mkdir(exist_ok=True)
(repo / "out/triage.json").write_text(json.dumps(tri))
r = sh(f'python3 {ROOT / "hidden/t18/check.py"} {repo} {ROOT / "hidden/t18/key.json"}')
check("t18", "SCORE 100/100" in r.stdout, r.stdout + r.stderr)

# t19
repo = tmp / "t19"
shutil.copytree(ROOT / "tasks" / "t19-perf", repo)
shutil.copy(REF / "t19" / "report.py", repo / "report.py")
(repo / "out").mkdir(exist_ok=True)
(repo / "out/top10.txt").write_text(ans["t19"]["visible"] + "\n")
r = sh(f'python3 {ROOT / "hidden/t19/check.py"} {repo} {ROOT / "hidden/t19/hidden.csv"} {ROOT / "hidden/t19/expected.txt"}')
check("t19", "SCORE 1/1" in r.stdout, r.stdout + r.stderr)

# t20
repo = tmp / "t20"
shutil.copytree(ROOT / "tasks" / "t20-feature", repo)
shutil.copy(REF / "t20" / "cli.py", repo / "ledgerlib" / "cli.py")
r = sh(f'python3 {ROOT / "hidden/t20/check.py"} {repo}')
check("t20", "SCORE 11/11" in r.stdout, r.stdout + r.stderr)

# t21
repo = tmp / "t21"
shutil.copytree(ROOT / "tasks" / "t21-bisect", repo)
shutil.copy(REF / "t21" / "calc.py", repo / "calc.py")
(repo / "out").mkdir(exist_ok=True)
(repo / "out/bad_commit.txt").write_text(ans["t21"]["bad_commit"] + "\n")
r = sh(f'python3 {ROOT / "hidden/t21/check.py"} {repo} {ans["t21"]["bad_commit"]}')
check("t21", "SCORE 100/100" in r.stdout, r.stdout + r.stderr)

# t22
repo = tmp / "t22"
shutil.copytree(ROOT / "tasks" / "t22-http", repo)
shutil.copy(REF / "t22" / "server.py", repo / "server.py")
r = sh(f'python3 {ROOT / "hidden/t22/check.py"} {repo}')
check("t22", "SCORE 12/12" in r.stdout, r.stdout + r.stderr)

# t23
repo = tmp / "t23"
shutil.copytree(ROOT / "tasks" / "t23-migration", repo)
shutil.copy(REF / "t23" / "migrate.py", repo / "migrate.py")
r = sh(f'python3 {ROOT / "hidden/t23/check.py"} {repo} {ROOT / "hidden/t23/expected.json"}')
check("t23", "SCORE 18/18" in r.stdout, r.stdout + r.stderr)

# t25
repo = tmp / "t25"
shutil.copytree(ROOT / "tasks" / "t25-merge", repo)
shutil.copy(REF / "t25" / "merge3.py", repo / "merge3.py")
r = sh(f'python3 {ROOT / "hidden/t25/check.py"} {repo} {ROOT / "hidden/t25/cases.json"}')
m = re.search(r"SCORE (\d+)/(\d+)", r.stdout)
check("t25", bool(m) and m.group(1) == m.group(2), r.stdout + r.stderr)

# t26
repo = tmp / "t26"
shutil.copytree(ROOT / "tasks" / "t26-stream", repo)
(repo / "bin").mkdir(exist_ok=True)
shutil.copy(REF / "t26" / "agg.py", repo / "bin" / "agg")
(repo / "bin" / "agg").chmod(0o755)
r = sh(f'python3 {ROOT / "hidden/t26/check.py"} {repo} {ROOT / "hidden/t26/hidden.jsonl"} {ROOT / "hidden/t26/expected.json"}')
check("t26", "SCORE 100/100" in r.stdout, r.stdout + r.stderr)

# t27
repo = tmp / "t27"
shutil.copytree(ROOT / "tasks" / "t27-calendar", repo)
shutil.copy(REF / "t27" / "calendar_kit.py", repo / "calendar_kit.py")
r = sh(f'python3 {ROOT / "hidden/t27/check.py"} {repo} {ROOT / "hidden/t27/cases.json"}')
m = re.search(r"SCORE (\d+)/(\d+)", r.stdout)
check("t27", bool(m) and m.group(1) == m.group(2), r.stdout + r.stderr)

# t28
repo = tmp / "t28"
shutil.copytree(ROOT / "tasks" / "t28-daycount", repo)
shutil.copy(REF / "t28" / "bond_math.py", repo / "bond_math.py")
r = sh(f'python3 {ROOT / "hidden/t28/check.py"} {repo} {ROOT / "hidden/t28/cases.json"}')
m = re.search(r"SCORE (\d+)/(\d+)", r.stdout)
check("t28", bool(m) and m.group(1) == m.group(2), r.stdout + r.stderr)

# t24 (simulated tool flow)
import json as _json
import socket as _socket
import time as _time
import urllib.request as _url

repo = tmp / "t24"
shutil.copytree(ROOT / "tasks" / "t24-gauntlet", repo)
_s = _socket.socket(); _s.bind(("127.0.0.1", 0)); port = _s.getsockname()[1]; _s.close()
proc = subprocess.Popen([sys.executable, str(repo / "serve.py"), "--port", str(port)],
                        cwd=repo, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(50):
        try:
            _url.urlopen(f"http://127.0.0.1:{port}/api/orders", timeout=1)
            break
        except Exception:
            _time.sleep(0.1)
    for item, qty in (("tee", 2), ("hoodie", 1)):
        req = _url.Request(f"http://127.0.0.1:{port}/api/orders",
                           data=_json.dumps({"item": item, "qty": qty}).encode(),
                           headers={"Content-Type": "application/json"}, method="POST")
        _url.urlopen(req, timeout=5).read()
    body = _url.urlopen(f"http://127.0.0.1:{port}/api/orders", timeout=5).read().decode()
finally:
    proc.terminate()

(repo / "out").mkdir(exist_ok=True)
(repo / "out/orders.json").write_text(body)
orders = _json.loads(body)["orders"]
(repo / "out/total.txt").write_text(str(sum(o["total_cents"] for o in orders)) + "\n")
(repo / "out/report.md").write_text("orders=2\n")
gr = repo / "repo"
(gr / "out").mkdir(exist_ok=True)
for name in ("orders.json", "total.txt", "report.md"):
    shutil.copy(repo / "out" / name, gr / "out" / name)
sh("git checkout -q -b qa/reconcile", cwd=gr)
sh("git add -A", cwd=gr)
sh("git -c user.name=Bench -c user.email=bench@example.com commit -qm 'qa: reconcile orders'", cwd=gr)
r = sh(f'python3 {ROOT / "hidden/t24/check.py"} {repo}')
check("t24", "SCORE 10/10" in r.stdout, r.stdout + r.stderr)

print("\nall graders validated" if not failures else f"\nFAILURES: {failures}")
sys.exit(1 if failures else 0)
