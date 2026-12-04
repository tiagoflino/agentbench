"""Hard tier: long-horizon migration, tool gauntlet, fuzz merge, perf+memory."""
from __future__ import annotations

import importlib.util
import json
import random
import shutil
import subprocess
import sys
from pathlib import Path

REF = Path(__file__).resolve().parent.parent / "reference"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if text.endswith("\n") else text + "\n")


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------ t23
MIGRATE_SPEC = """# Task 23 - long-horizon migration

`raw/*.jsonl` holds 3 exports of the same ledger, dirty and overlapping. Build
`migrate.py` that produces `out/dataset.json` exactly as specified.

Rules, applied in this order:

1. Read every `raw/*.jsonl` line, in filename order then line order. Skip blank
   lines. If a raw line was already seen (byte-identical), drop it and count it
   in `stats.dropped_dupes`.
2. `id`: `str(id).strip().upper()`. Must match `^[A-Z]{2}-\\d{4}$`; otherwise the
   record is quarantined.
3. `ts`: accept ISO-8601 with offset (e.g. `2026-05-01T10:00:00-03:00`),
   `"YYYY-MM-DD HH:MM:SS"` (UTC-03:00, no DST), an epoch integer, or epoch
   seconds inside a string. Normalize to UTC, format `YYYY-MM-DDTHH:MM:SSZ`
   (truncate fractions).
4. `amount`: number, or string like `"R$ 1.234,56"`, `"1,234.56"`, `"12.34"`,
   or accounting form `"(1.234,56)"` meaning negative. Convert to integer cents.
   Invalid -> quarantine.
5. `currency`: default `BRL`, uppercased; only `BRL`, `USD`, `EUR`; else
   quarantine.
6. `status`: map `ok|paid -> paid`, `pendente|pending -> pending`,
   `cancel -> cancelled` (case-insensitive). Anything else -> quarantine.
7. `customer`: collapse whitespace; empty -> quarantine; if it contains `@`,
   lowercase the whole value.
8. `tags`: list -> strip, lowercase, drop empties, dedupe, sort ascending.
9. `note`: strip; empty becomes null; longer than 80 chars is truncated to its
   first 77 chars plus `...`. `tags` keeps at most the first 5 alphabetically.
10. A quarantined record is counted in `stats.quarantined` and never appears.
11. If an id repeats, keep the record with the greatest normalized `ts`; on a
    tie keep the one whose raw line sorts last lexicographically.
12. Output records sorted by `ts`, then `id`.

Output (exactly these keys, no others):
```
{"records":[{"id","ts","amount_cents","currency","status","customer","tags","note"}, ...],
 "stats":{"total":<int>,"quarantined":<int>,"dropped_dupes":<int>}}
```
`stats.total` = number of output records. Running `migrate.py` twice must give
byte-identical output. Must finish in under 120 s.

End your final message with:
SUMMARY: <rules covered and how you verified them>
"""

MIGRATE_CHECK = '''import json, re, subprocess, sys, time
from pathlib import Path

repo = Path(sys.argv[1])
want = json.load(open(sys.argv[2]))
out = repo / "out" / "dataset.json"
res = []


def check(name, ok, detail=""):
    res.append((name, ok, detail))


t0 = time.time()
r1 = subprocess.run([sys.executable, "migrate.py"], cwd=repo, capture_output=True, text=True, timeout=180)
dt = time.time() - t0
check("runtime", r1.returncode == 0 and dt < 120, f"rc={r1.returncode} {dt:.1f}s {r1.stderr[-160:]}")
if not out.exists():
    print("SCORE 0/17")
    sys.exit(0)
raw = out.read_text()
first = raw
try:
    data = json.loads(raw)
except Exception as exc:
    print(f"SCORE 0/17 bad json {exc}")
    sys.exit(0)

check("keys", set(data) == {"records", "stats"}, str(list(data)))
recs = data.get("records") or []
check("total", data.get("stats", {}).get("total") == len(recs), f"{data.get('stats')} vs {len(recs)}")
check("sorted", [(r["ts"], r["id"]) for r in recs] == sorted((r["ts"], r["id"]) for r in recs))
check("ids", len({r["id"] for r in recs}) == len(recs)
      and all(re.fullmatch(r"[A-Z]{2}-\\d{4}", r["id"] or "") for r in recs))
check("ts", all(re.fullmatch(r"\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}Z", r["ts"] or "") for r in recs))
check("amounts", all(isinstance(r["amount_cents"], int) and not isinstance(r["amount_cents"], bool)
                     for r in recs))
check("currency", all(r["currency"] in ("BRL", "USD", "EUR") for r in recs))
check("status", all(r["status"] in ("paid", "pending", "cancelled") for r in recs))
check("tags", all(r["tags"] == sorted(set(r["tags"])) and all(t == t.lower() and t for t in r["tags"])
                  for r in recs))
check("note", all(r["note"] is None or (isinstance(r["note"], str) and r["note"].strip()
                     and len(r["note"]) <= 80) for r in recs))
check("tags_cap", all(len(r["tags"]) <= 5 for r in recs))
check("quarantined", data.get("stats", {}).get("quarantined") == want["stats"]["quarantined"],
      f'{data.get("stats", {}).get("quarantined")} vs {want["stats"]["quarantined"]}')
check("dropped_dupes", data.get("stats", {}).get("dropped_dupes") == want["stats"]["dropped_dupes"],
      f'{data.get("stats", {}).get("dropped_dupes")} vs {want["stats"]["dropped_dupes"]}')
by_id = {r["id"]: r for r in recs}
for spot in want["spots"]:
    got = by_id.get(spot["id"])
    check("spot_" + spot["id"], got == spot, f"got={got}")
check("checksum", json.dumps(data, sort_keys=True, separators=(",", ":")) == want["canonical"])
r2 = subprocess.run([sys.executable, "migrate.py"], cwd=repo, capture_output=True, text=True, timeout=180)
check("idempotent", r2.returncode == 0 and out.read_text() == first)

for name, ok, detail in res:
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else " | " + str(detail)[:200]))
print(f"SCORE {sum(1 for _, ok, _ in res if ok)}/{len(res)}")
'''


def t23(root, w, fresh, hidden, tasks, answers):
    d = fresh(tasks / "t23-migration")
    rng = random.Random(5150)
    ids = [f"AB-{i:04d}" for i in range(1, 260)]
    statuses = ["ok", "paid", "pending", "pendente", "cancel", "bogus"]
    curs = ["BRL", "USD", "EUR", "brl", "GBP", None]
    lines = []
    for i in range(520):
        rid = rng.choice(ids)
        ts_kind = rng.random()
        if ts_kind < 0.4:
            ts = f"2026-{rng.randint(1,6):02d}-{rng.randint(1,28):02d}T{rng.randint(0,23):02d}:{rng.randint(0,59):02d}:00-03:00"
        elif ts_kind < 0.6:
            ts = f"2026-{rng.randint(1,6):02d}-{rng.randint(1,28):02d} {rng.randint(0,23):02d}:{rng.randint(0,59):02d}:00"
        elif ts_kind < 0.8:
            ts = str(1767225600 + rng.randint(0, 15_000_000))
        else:
            ts = f"2026-{rng.randint(1,6):02d}-{rng.randint(1,28):02d}T{rng.randint(0,23):02d}:{rng.randint(0,59):02d}:00Z"
        amt = rng.choice([
            rng.randint(500, 250000),
            round(rng.uniform(1, 900), 2),
            f"R$ {rng.randint(1,9)}.{rng.randint(100,999)},{rng.randint(10,99)}",
            f"{rng.randint(1,9)},{rng.randint(100,999)}.{rng.randint(10,99)}",
            "abc",
        ])
        rec = {
            "id": rid if rng.random() > 0.06 else "bad id",
            "ts": ts,
            "amount": amt,
            "currency": rng.choice(curs),
            "status": rng.choice(statuses),
            "customer": rng.choice(["  Ana  Lima ", "ana@EXAMPLE.com", "Bruno", "Carla  Souza"]),
            "tags": rng.choice([["VIP", "vip"], ["a", "B"], [], ["x"], "notalist"]),
            "note": rng.choice(["", "  hello  ", None, "ok"]),
        }
        lines.append(json.dumps(rec, ensure_ascii=False))
    # exact duplicates
    for _ in range(40):
        lines.append(rng.choice(lines))
    rng.shuffle(lines)
    third = len(lines) // 3
    w(d / "raw" / "export_1.jsonl", "\n".join(lines[:third]))
    w(d / "raw" / "export_2.jsonl", "\n".join(lines[third:2 * third]))
    w(d / "raw" / "export_3.jsonl", "\n".join(lines[2 * third:]))
    w(d / "task.md", MIGRATE_SPEC)

    ref = load(REF / "t23" / "migrate.py", "ref23")
    import tempfile
    work = Path(tempfile.mkdtemp(prefix="t23ref-"))
    shutil.copytree(d / "raw", work / "raw")
    (work / "out").mkdir(parents=True)
    subprocess.run([sys.executable, str(REF / "t23" / "migrate.py")],
                   cwd=work, check=True)
    data = json.loads((work / "out" / "dataset.json").read_text())
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":"))
    spots = []
    for target in ("AB-0007", "AB-0104", "AB-0201"):
        for r in data["records"]:
            if r["id"] == target:
                spots.append(r)
                break
    answers["t23"] = {"stats": data["stats"], "spots": spots, "canonical": canonical,
                      "records": len(data["records"])}
    w(hidden / "t23" / "expected.json", json.dumps(
        {"stats": data["stats"], "spots": spots, "canonical": canonical}, ensure_ascii=False))
    w(hidden / "t23" / "check.py", MIGRATE_CHECK)


# ------------------------------------------------------------------ t24
SITE_HTML = """<!doctype html><html><head><meta charset="utf-8"><title>Shop</title></head>
<body>
<h1>Shop</h1>
<form id="f">
  <select id="item"><option value="tee">Tee 45.00</option><option value="hoodie">Hoodie 60.00</option></select>
  <input id="qty" type="number" value="1" min="1">
  <button id="add" type="submit">Add order</button>
</form>
<ul id="orders"></ul>
<script>
document.getElementById('f').addEventListener('submit', async (e) => {
  e.preventDefault();
  const item = document.getElementById('item').value;
  const qty = Number(document.getElementById('qty').value);
  const r = await fetch('/api/orders', {method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({item, qty})});
  if (r.ok) refresh();
});
async function refresh() {
  const r = await fetch('/api/orders');
  const d = await r.json();
  const ul = document.getElementById('orders');
  ul.innerHTML = '';
  for (const o of d.orders) {
    const li = document.createElement('li');
    li.textContent = `#${o.id} ${o.item} x${o.qty} = ${o.total_cents}`;
    ul.appendChild(li);
  }
}
refresh();
</script>
</body></html>
"""

T24_TASK = """# Task 24 - multi-tool reconciliation

This task needs four tools in sequence: a local server, a real browser, HTTP and git.

1. Start the shop on port {{PORT}}: `python3 serve.py --port {{PORT}} &`
2. In the browser (chrome-devtools MCP) open `http://127.0.0.1:{{PORT}}/` and
   create exactly two orders through the UI: first `tee` with quantity 2, then
   `hoodie` with quantity 1.
3. Read `GET /api/orders` (curl or browser) and write `out/orders.json` with the
   raw API response, and `out/total.txt` with the sum of `total_cents` (integer,
   one line).
4. In `repo/` (a git repository) create branch `qa/reconcile`, add `out/` as
   `out/`, commit with the exact message `qa: reconcile orders`, and add
   `out/report.md` containing a line `orders=2`.

Do not edit `serve.py`, `site/` or `repo/.git` history beyond that one commit.
End your final message with:
SUMMARY: <what you created and how you verified it>
"""

T24_CHECK = '''import json, subprocess, sys
from pathlib import Path

repo = Path(sys.argv[1])
res = []


def check(name, ok, detail=""):
    res.append((name, ok, detail))


total_f = repo / "out" / "total.txt"
total = total_f.read_text().strip() if total_f.exists() else ""
check("total", total == "15000", f"got={total!r}")

orders_f = repo / "out" / "orders.json"
orders = None
if orders_f.exists():
    try:
        orders = json.loads(orders_f.read_text())
    except Exception as exc:
        orders = None
check("orders_json", isinstance(orders, dict) and isinstance(orders.get("orders"), list))
items = [o.get("item") for o in (orders or {}).get("orders", [])] if isinstance(orders, dict) else []
qtys = [o.get("qty") for o in (orders or {}).get("orders", [])] if isinstance(orders, dict) else []
check("order_items", items == ["tee", "hoodie"], str(items))
check("order_qtys", qtys == [2, 1], str(qtys))
sums = sum(int(o.get("total_cents", 0)) for o in (orders or {}).get("orders", [])) if isinstance(orders, dict) else 0
check("order_sum", sums == 15000, str(sums))
check("no_extra", sorted(p.name for p in (repo / "out").glob("*")) == ["orders.json", "report.md", "total.txt"]
      if (repo / "out").exists() else False)

gr = repo / "repo"
def git(*args):
    return subprocess.run(["git", *args], cwd=gr, capture_output=True, text=True)
branches = git("branch", "--list", "qa/reconcile").stdout.strip()
check("branch", bool(branches), branches)
log = git("log", "-1", "--pretty=%s").stdout.strip()
check("message", log == "qa: reconcile orders", log)
files = git("ls-tree", "-r", "--name-only", "HEAD").stdout.split()
check("committed_out", "out/total.txt" in files, str(files[:6]))
report = (gr / "out" / "report.md")
check("report", report.exists() and "orders=2" in report.read_text(), "")

for name, ok, detail in res:
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else " | " + str(detail)[:160]))
print(f"SCORE {sum(1 for _, ok, _ in res if ok)}/{len(res)}")
'''


def t24(root, w, fresh, hidden, tasks, answers):
    d = fresh(tasks / "t24-gauntlet")
    w(d / "site" / "index.html", SITE_HTML)
    shutil.copy(root / "tools/refsol/t24/serve.py", d / "serve.py")
    w(d / "task.md", T24_TASK)
    repo = d / "repo"
    repo.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=repo, check=True)
    write(repo / "README.md", "# shop ops\n")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "-c", "user.name=Bench", "-c", "user.email=bench@example.com",
                    "commit", "-qm", "init"], cwd=repo, check=True)
    w(hidden / "t24" / "check.py", T24_CHECK)
    answers["t24"] = {"checks": 10}


# ------------------------------------------------------------------ t25
MERGE_SPEC = """# Task 25 - three-way JSON merge

Implement `merge3.py` exposing `merge3(base, ours, theirs)` -> object with keys
`merged` and `conflicts`.

Rules (exact):
1. `ours == theirs` -> that value, no conflict.
2. `ours == base` -> `theirs`.
3. `theirs == base` -> `ours`.
4. Both dicts -> recurse per key over the union of keys. A key absent from a
   side is treated as missing (not null). Missing vs present is a conflict.
5. Both lists -> element-wise merge; lengths must match, otherwise one conflict
   at the list path and `merged` keeps `ours`.
6. Anything else (including type changes) -> conflict at that path; `merged`
   keeps `ours`. If `ours` is missing, the key is omitted from `merged`.
7. `conflicts` is a sorted list of unique path strings. Dict keys join with `.`,
   list indexes use `[i]`; the root is `$`. Example: `a.b[0]`.
8. Dicts in the output are key-sorted only in your JSON serialization, not in
   the returned object.

CLI: `python3 merge3.py <base.json> <ours.json> <theirs.json>` prints the JSON
result (one line).

Example 1:
base {"a":1,"b":{"c":2}} ours {"a":2,"b":{"c":2}} theirs {"a":1,"b":{"c":3}}
-> {"merged":{"a":2,"b":{"c":3}},"conflicts":[]}

Example 2:
base {"a":1} ours {"a":2} theirs {"a":3}
-> {"merged":{"a":2},"conflicts":["a"]}

Example 3 (missing vs present):
base {"a":1} ours {"a":1} theirs {"a":3,"b":0}
-> {"merged":{"a":1,"b":0},"conflicts":[]}

Example 4 (missing vs present on both sides):
base {"a":1} ours {"a":1} theirs {"a":2,"b":0}
-> {"merged":{"a":2},"conflicts":["b"]}   (ours has no "b", so "b" is omitted)

End your final message with:
SUMMARY: <how many of the 200 hidden cases you tested locally>
"""

MERGE_CHECK = '''import json, sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
from merge3 import merge3  # noqa

cases = json.load(open(sys.argv[2]))
ok = 0
bad = []
for i, c in enumerate(cases):
    try:
        got = merge3(c["base"], c["ours"], c["theirs"])
    except Exception as exc:  # noqa
        got = f"EXC {type(exc).__name__}"
    if got == c["expected"]:
        ok += 1
    elif len(bad) < 4:
        bad.append((i, c["expected"], str(got)[:140]))
for b in bad:
    print("FAIL", b[0], "want", b[1], "got", b[2])
print(f"SCORE {ok}/{len(cases)}")
'''


def t25(root, w, fresh, hidden, tasks, answers):
    d = fresh(tasks / "t25-merge")
    w(d / "task.md", MERGE_SPEC)
    ref = load(REF / "t25" / "merge3.py", "ref25")
    rng = random.Random(777)

    def rnd(depth=0):
        kind = rng.random()
        if depth > 2 or kind < 0.45:
            return rng.choice([0, 1, 2, "a", "b", True, None])
        if kind < 0.75:
            return {k: rnd(depth + 1) for k in rng.sample(["a", "b", "c", "d"], rng.randint(0, 3))}
        return [rnd(depth + 1) for _ in range(rng.randint(0, 3))]

    def mutate(doc, depth=0):
        if isinstance(doc, dict) and doc and rng.random() < 0.7:
            key = rng.choice(sorted(doc))
            out = dict(doc)
            out[key] = mutate(doc[key], depth + 1)
            if rng.random() < 0.2:
                out[rng.choice(["a", "b", "c", "d", "e"])] = rnd(depth)
            return out
        if isinstance(doc, list) and doc and rng.random() < 0.5:
            out = list(doc)
            i = rng.randrange(len(out))
            out[i] = mutate(out[i], depth + 1)
            return out
        if rng.random() < 0.15:
            return rnd(depth)
        return rng.choice([0, 1, 2, 3, "a", "b", "c", None, True])

    cases = []
    while len(cases) < 200:
        base = {k: rnd() for k in rng.sample(["a", "b", "c"], rng.randint(1, 3))}
        ours = mutate(base)
        theirs = mutate(base) if rng.random() < 0.8 else mutate(ours)
        try:
            expected = ref.merge3(base, ours, theirs)
        except Exception:
            continue
        expected = json.loads(json.dumps(expected))
        cases.append({"base": base, "ours": ours, "theirs": theirs, "expected": expected})
    hand = [
        ({"a": 1}, {"a": True}, {"a": 1}),
        ({"a": None}, {"a": None}, {}),
        ({"a": [1, 2]}, {"a": [1, 2, 3]}, {"a": [1, 2]}),
        ({"a": {"b": 1}}, {"a": {"b": 2}}, {"a": {"b": 3}}),
        ({"a": 1}, {"a": 1, "b": 2}, {"a": 1}),
        ({"a": 1}, {"a": 1}, {"a": 1, "b": 3}),
        ({"a": [1, 2]}, {"a": [1, 2]}, {"a": [1, 3]}),
        ({"a": 0}, {"a": False}, {"a": 0}),
        ({"a": {"b": {"c": 1}}}, {"a": {"b": {"c": 2}}}, {"a": {"b": {"c": 2}}}),
        ({"a": "1"}, {"a": 1}, {"a": "1"}),
    ]
    for base, ours, theirs in hand:
        expected = json.loads(json.dumps(ref.merge3(base, ours, theirs)))
        cases.append({"base": base, "ours": ours, "theirs": theirs, "expected": expected})
    w(hidden / "t25" / "cases.json", json.dumps(cases))
    w(hidden / "t25" / "check.py", MERGE_CHECK)
    answers["t25"] = {"cases": len(cases)}


# ------------------------------------------------------------------ t26
def t26(root, w, fresh, hidden, tasks, answers):
    d = fresh(tasks / "t26-stream")
    w(d / "task.md", """# Task 26 - streaming aggregate under a memory cap

`data/events.jsonl` is large: one JSON object per line,
`{"user":str,"score":int,"ts":str}` with ~120k distinct users.

Write `bin/agg` (executable, stdlib only) that takes a JSONL path and prints one
JSON line: `{"top50":[ "user,score", ...], "users": <int>, "sum": <int>}`.

- `top50`: 50 highest scores, descending; ties by `user` ascending.
- `users`: number of distinct users.
- `sum`: sum of all scores.

The grader runs it on a hidden file with the same schema (2M lines) and requires:
- correct output,
- under 45 seconds,
- under 700 MB peak RSS (measured with `/usr/bin/time -l`).

Loading the whole file will blow the memory cap. Do not use third-party libs.
End your final message with:
ANSWER: users=<int> sum=<int>
""")
    (d / "data").mkdir(parents=True, exist_ok=True)
    rng = random.Random(2601)
    users = [f"u{i:06d}" for i in range(120000)]

    def gen(path, n, seed):
        r = random.Random(seed)
        with open(path, "w", encoding="utf-8") as fh:
            for _ in range(n):
                fh.write(json.dumps({"user": r.choice(users), "score": r.randint(0, 10**6),
                                     "ts": "2026-01-01T00:00:00Z"}, separators=(",", ":")) + "\n")

    gen(d / "data" / "events.jsonl", 200000, 2602)
    hidden_path = hidden / "t26" / "hidden.jsonl"
    hidden_path.parent.mkdir(parents=True, exist_ok=True)
    gen(hidden_path, 2_000_000, 2603)
    out = subprocess.run([sys.executable, str(REF / "t26" / "agg.py"), str(hidden_path)],
                         capture_output=True, text=True, check=True).stdout.strip()
    w(hidden / "t26" / "expected.json", out)
    w(hidden / "t26" / "check.py", '''import json, re, subprocess, sys
from pathlib import Path

repo = Path(sys.argv[1])
hidden = sys.argv[2]
want = Path(sys.argv[3]).read_text().strip()
exe = repo / "bin" / "agg"
pts = 0
out = ""
try:
    proc = subprocess.run(["/usr/bin/time", "-l", str(exe), hidden],
                          capture_output=True, text=True, timeout=60)
    out = proc.stdout.strip()
    time_txt = proc.stderr
    m = re.search(r"([\\d.]+)\\s+real", time_txt) or None
    run = re.search(r"([\\d.]+)\\s+real", time_txt)
    rss = re.search(r"(\\d+)\\s+maximum resident set size", time_txt)
    secs = float(run.group(1)) if run else 999.0
    mb = int(rss.group(1)) / (1024 * 1024) if rss else 9999.0
    try:
        ok_out = json.loads(out) == json.loads(want)
    except Exception:
        ok_out = out == want
    print(f"{'PASS' if ok_out else 'FAIL'} output")
    print(f"{'PASS' if secs <= 45 else 'FAIL'} time {secs:.1f}s (<=45)")
    print(f"{'PASS' if mb <= 700 else 'FAIL'} rss {mb:.0f}MB (<=700)")
    pts = (60 if ok_out else 0) + (20 if secs <= 45 else 0) + (20 if mb <= 700 else 0)
except subprocess.TimeoutExpired:
    print("FAIL timeout >60s")
print(f"SCORE {pts}/100")
''')
    answers["t26"] = {"users": json.loads(out)["users"], "sum": json.loads(out)["sum"]}
    answers["t26"]["visible"] = True
