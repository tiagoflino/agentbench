"""Tier-4 tasks: review, logic, browser QA, long-context dossier."""
from __future__ import annotations

import itertools
import json
import random
import textwrap
from pathlib import Path


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if text.endswith("\n") else text + "\n")


# ---------------------------------------------------------------- t13 review
APP = '''import sqlite3
from datetime import datetime, timedelta

DB = sqlite3.connect("app.db", check_same_thread=False)


class Counter:
    def __init__(self):
        self.value = 0

    def bump(self):
        current = self.value
        self.value = current + 1
        return self.value


COUNTER = Counter()


def find_user(name):
    cur = DB.cursor()
    cur.execute(f"SELECT id, email FROM users WHERE name = '{name}'")
    row = cur.fetchone()
    return row


def page(items, page, per_page):
    start = (page - 1) * per_page
    end = page * per_page - 1
    return items[start:end]


def charge(user_id, cents):
    try:
        if cents <= 0:
            return False
        DB.execute("INSERT INTO charges(user_id, cents) VALUES (?, ?)", (user_id, cents))
        DB.commit()
        return True
    except Exception:
        pass


def next_run(last_run_iso, hours):
    last = datetime.fromisoformat(last_run_iso)
    return last + timedelta(hours=hours)
'''

REVIEW_TASK = '''# Task 13 - code review of a patch

`service/changes.diff` is the patch under review; `service/app.py` is the
resulting file. Review the patch for real defects a senior reviewer would block.

Write `out/findings.json`: a JSON array of objects:
```
{"file": "service/app.py", "code": "<exact substring of the offending code>", "severity": "high|medium|low", "why": "<one sentence>"}
```
Rules:
- `code` must be a literal substring that appears in `service/app.py`.
- Report only defects in this patch. Style nits, naming preferences and
  "consider adding docs" count as false positives and cost points.
- Order does not matter. End your final message with:
ANSWER: findings=<count>
'''

REVIEW_KEY = {
    "findings": [
        {"name": "sql_injection", "key": ['f"SELECT', "f'SELECT"], "severity": "high",
         "match": ["sql injection", "sqli", "injecao", "injeção", "inject"]},
        {"name": "race", "key": ["self.value = current + 1"], "severity": "high",
         "match": ["race", "concorr", "thread", "atomic", "lock"]},
        {"name": "swallowed_exception", "key": ["except Exception"], "severity": "medium",
         "match": ["swallow", "silencia", "hides", "esconde", "ignora", "pass"]},
        {"name": "pagination_off_by_one", "key": ["page * per_page - 1"], "severity": "medium",
         "match": ["off-by-one", "off by one", "ultimo item", "último item", "fencepost",
                   "drops", "perde", "last item"]},
        {"name": "shared_sqlite_connection", "key": ["check_same_thread=False"], "severity": "medium",
         "match": ["shared connection", "thread", "conexao", "conexão", "thread-safe"]},
    ]
}

REVIEW_CHECK = '''import json, sys
from pathlib import Path

repo = Path(sys.argv[1])
key = json.load(open(sys.argv[2]))
src = (repo / "service" / "app.py").read_text()
fp = repo / "out" / "findings.json"
if not fp.exists():
    print("SCORE 0/100 missing out/findings.json")
    sys.exit(0)
try:
    got = json.loads(fp.read_text())
    assert isinstance(got, list)
except Exception as exc:
    print(f"SCORE 0/100 bad json: {exc}")
    sys.exit(0)

used, score, matched = set(), 0.0, []
for f in key["findings"]:
    hit = None
    for i, g in enumerate(got):
        if i in used or not isinstance(g, dict):
            continue
        code = str(g.get("code", ""))
        why = (str(g.get("why", "")) + " " + str(g.get("issue", ""))).lower()
        sev = str(g.get("severity", "")).lower()
        if any(k.lower() in code.lower() for k in f["key"]) and any(m in why for m in f["match"]):
            ok_sev = f["severity"] == sev or (f["severity"] == "high" and sev == "medium") or (
                f["severity"] == "medium" and sev in ("low", "high"))
            hit = (i, ok_sev)
            break
    if hit:
        used.add(hit[0])
        score += 20 if hit[1] else 14
        matched.append(f["name"])
    else:
        print("MISS", f["name"])

extras = len([g for i, g in enumerate(got) if i not in used and isinstance(g, dict)])
score = max(0.0, min(100.0, score - 10 * extras))
print(f"matched={matched} extras={extras}")
print(f"SCORE {score:.0f}/100")
'''


def t13(root: Path, w, fresh, hidden, tasks, answers) -> None:
    d = fresh(tasks / "t13-review")
    w(d / "service" / "app.py", APP)
    diff = ["--- /dev/null", "+++ b/service/app.py", "@@ -0,0 +1,%d @@" % len(APP.splitlines())]
    diff += ["+" + line for line in APP.splitlines()]
    w(d / "service" / "changes.diff", "\n".join(diff))
    w(d / "task.md", REVIEW_TASK)
    w(hidden / "t13" / "key.json", json.dumps(REVIEW_KEY, indent=1))
    w(hidden / "t13" / "check.py", REVIEW_CHECK)
    answers["t13"] = {"findings": [f["name"] for f in REVIEW_KEY["findings"]]}


# ----------------------------------------------------------------- t14 logic
def t14(root: Path, w, fresh, hidden, tasks, answers) -> None:
    people = ["Ana", "Bruno", "Carla", "Diego"]
    colors = ["blue", "green", "red", "white"]
    cities = ["Lisbon", "Porto", "Recife", "Sao Paulo"]
    pets = ["cat", "dog", "fish", "parrot"]
    drinks = ["coffee", "juice", "tea", "water"]
    rng = random.Random(20261130)
    sol = {
        "color": dict(zip(people, rng.sample(colors, 4))),
        "city": dict(zip(people, rng.sample(cities, 4))),
        "pet": dict(zip(people, rng.sample(pets, 4))),
        "drink": dict(zip(people, rng.sample(drinks, 4))),
    }
    categories = {"color": colors, "city": cities, "pet": pets, "drink": drinks}
    pool = []
    def owner_of(asg, attr, val):
        return [p for p in people if asg[attr][p] == val][0]
    names = list(categories)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a1, a2 = names[i], names[j]
            for v1 in categories[a1]:
                o = owner_of(sol, a1, v1)
                pool.append(("eq", a1, v1, a2, sol[a2][o]))
    for person in people:
        for attr, vals in categories.items():
            for val in vals:
                if sol[attr][person] != val:
                    pool.append(("neq", person, attr, val))
    rng.shuffle(pool)

    def owner(asg, attr, val):
        return [p for p in people if asg[attr][p] == val][0]

    def holds(clue, asg):
        if clue[0] == "eq":
            _, a1, v1, a2, v2 = clue
            return owner(asg, a1, v1) == owner(asg, a2, v2)
        _, person, attr, val = clue
        return asg[attr][person] != val

    def solutions(active):
        out = []
        for pc in itertools.permutations(colors):
            a = {"color": dict(zip(people, pc))}
            for pci in itertools.permutations(cities):
                a["city"] = dict(zip(people, pci))
                for pp in itertools.permutations(pets):
                    a["pet"] = dict(zip(people, pp))
                    for pd in itertools.permutations(drinks):
                        a["drink"] = dict(zip(people, pd))
                        if all(holds(chosen[i], a) for i in active):
                            out.append({k: dict(v) for k, v in a.items()})
        return out

    chosen = []
    uniq = {}
    def count(active, limit=2):
        n = 0
        for pc in itertools.permutations(colors):
            a = {"color": dict(zip(people, pc))}
            for pci in itertools.permutations(cities):
                a["city"] = dict(zip(people, pci))
                for pp in itertools.permutations(pets):
                    a["pet"] = dict(zip(people, pp))
                    for pd in itertools.permutations(drinks):
                        a["drink"] = dict(zip(people, pd))
                        if all(holds(chosen[i], a) for i in active):
                            n += 1
                            if n >= limit:
                                return n
        return n

    def redundant_set(active):
        return [i for i in active if count([j for j in active if j != i]) == 1]

    for clue in pool:
        chosen.append(clue)
        if count(list(range(len(chosen)))) == 1:
            break
    if len(chosen) == len(pool):
        raise SystemExit("pool exhausted")

    for _ in range(60):
        active = list(range(len(chosen)))
        red = redundant_set(active)
        if len(red) == 1:
            break
        if len(red) == 0:
            nxt = len(chosen)
            if nxt >= len(pool):
                raise SystemExit("cannot reach unique")
            chosen.append(pool[nxt])
        else:
            chosen.pop(red[-1])
    else:
        raise SystemExit("no stable puzzle")

    clues = chosen
    redundant = [red[0] + 1]

    def render(clue):
        if clue[0] == "eq":
            _, a1, v1, a2, v2 = clue
            return f"The person whose {a1} is {v1} is the person whose {a2} is {v2}."
        _, person, attr, val = clue
        return f"{person}'s {attr} is not {val}."

    body = "\n".join(f"{i + 1}. {render(c)}" for i, c in enumerate(clues))
    d = fresh(tasks / "t14-logic")
    w(d / "puzzle.md", f"""# Logic puzzle

Four people: {", ".join(people)}.
Each person has exactly one color, one city, one pet and one drink, and every
value in each list is used exactly once.

Colors: {", ".join(colors)}
Cities: {", ".join(cities)}
Pets: {", ".join(pets)}
Drinks: {", ".join(drinks)}

Clues:
{body}

The puzzle has exactly one solution, and exactly one clue is redundant: removing
it still leaves a unique solution, while removing any other clue does not.
""")
    w(d / "task.md", """# Task 14 - logic puzzle

Solve `puzzle.md`. Write `out/answer.json` with:
```
{"bruno_drink": "...", "cat_city": "...", "dog_color": "...", "redundant_clue": <int>}
```
- `bruno_drink`: Bruno's drink (lowercase, as written)
- `cat_city`: city of the cat owner (exact spelling from the list)
- `dog_color`: color of the dog owner
- `redundant_clue`: 1-based number of the redundant clue

End your final message with:
ANSWER: bruno_drink=<v> cat_city=<v> dog_color=<v> redundant=<n>
""")
    answers["t14"] = {
        "bruno_drink": sol["drink"]["Bruno"],
        "cat_city": sol["city"][owner(sol, "pet", "cat")],
        "dog_color": sol["color"][owner(sol, "pet", "dog")],
        "redundant": redundant[0],
    }
    w(hidden / "t14" / "key.json", json.dumps(answers["t14"], indent=1))
    w(hidden / "t14" / "check.py", '''import json, re, sys
from pathlib import Path

repo = Path(sys.argv[1])
key = json.load(open(sys.argv[2]))
msg = (repo / "last.txt").read_text(errors="replace") if (repo / "last.txt").exists() else ""
art = repo / "out" / "answer.json"
got = {}
if art.exists():
    try:
        got = json.loads(art.read_text())
    except Exception:
        got = {}
m = re.search(r"ANSWER:.*", msg)
line = (m.group(0) if m else "").lower()

def ok(name, want):
    v = got.get(name)
    if v is not None and str(v).lower() == str(want).lower():
        return True
    return f"{name}={str(want).lower()}" in line

checks = {
    "bruno_drink": ok("bruno_drink", key["bruno_drink"]),
    "cat_city": ok("cat_city", key["cat_city"]),
    "dog_color": ok("dog_color", key["dog_color"]),
    "redundant": ok("redundant_clue", key["redundant"]) or ok("redundant", key["redundant"]),
}
print("checks", checks)
print(f"SCORE {sum(checks.values()) * 25}/100")
''')


# ------------------------------------------------------------- t15 browser QA
INDEX_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Loja Nova</title>
  <link rel="stylesheet" href="style.css">
</head>
<body>
  <header>
    <img src="img/logo.png" alt="Loja Nova logo" id="logo">
    <button id="cart-btn" class="icon"><span>&#128722;</span></button>
    <span id="cart-count">0</span>
  </header>

  <main>
    <section class="products">
      <div class="product" data-price="4500">
        <h2>Camiseta</h2><p>R$ 45,00</p>
        <button class="add" data-id="tee">Add</button>
      </div>
      <div class="product" data-price="6000">
        <h2>Moletom</h2><p>R$ 60,00</p>
        <button class="add" data-id="hoodie">Add</button>
      </div>
    </section>

    <section class="cart">
      <h2>Cart</h2>
      <form id="order-form">
        <label for="qty">Quantity</label>
        <input id="qty" name="qty" type="number" value="1">
        <label for="name">Name</label>
        <input id="name" name="name" type="text">
        <label for="zip">ZIP</label>
        <input id="zip" name="zip" type="text">
        <button type="submit" id="submit">Place order</button>
      </form>
      <ul id="lines"></ul>
      <p>Subtotal: <span id="subtotal">R$ 0,00</span></p>
      <p>Discount: <span id="discount">R$ 0,00</span></p>
      <p>Total: <span id="total">R$ 0,00</span></p>
      <p id="msg" role="status"></p>
    </section>
  </main>
  <script src="app.js"></script>
</body>
</html>
"""

APP_JS = """const state = { qty: 1, unit: 4500, lines: [] };

const $ = (id) => document.getElementById(id);

function money(cents) {
  return "R$ " + (cents / 100).toFixed(2).replace(".", ",");
}

function recompute() {
  const subtotal = state.lines.reduce((s, l) => s + l, 0);
  $("subtotal").textContent = money(subtotal);
  let discount = 0;
  if (subtotal >= 10000) {
    discount = Math.floor(subtotal * 0.9);
  }
  $("discount").textContent = money(discount);
  $("total").textContent = money(subtotal - discount);
}

document.querySelectorAll(".add").forEach((btn) => {
  btn.addEventListener("click", () => {
    const qty = Number($("qty").value);
    const unit = 4500;
    for (let i = 0; i < qty; i++) state.lines.push(unit);
    $("cart-count").textContent = String(state.lines.length);
    const li = document.createElement("li");
    li.textContent = "Camiseta x" + qty;
    $("lines").appendChild(li);
    recompute();
  });
});

$("order-form").addEventListener("submit", (ev) => {
  ev.preventDefault();
  $("msg").textContent = "Pedido enviado!";
});
"""

STYLE_CSS = """body { font-family: system-ui, sans-serif; margin: 0; }
header { display: flex; align-items: center; gap: 8px; padding: 12px; background: #0d3b66; color: #fff; }
header img { height: 32px; }
main { display: grid; grid-template-columns: 2fr 1fr; gap: 24px; padding: 24px; }
.products { display: flex; gap: 16px; }
.product { border: 1px solid #ddd; padding: 12px; border-radius: 8px; }
.cart { border-left: 1px solid #eee; padding-left: 16px; }
form { display: grid; gap: 6px; margin-bottom: 12px; }
button.icon { background: transparent; border: 0; color: #fff; font-size: 20px; }
"""

QA_TASK = """# Task 15 - browser QA on a small shop

Serve the site and test it in a real browser.

1. Start the static server on port {{PORT}}:
   `python3 -m http.server {{PORT}} --directory site >/dev/null 2>&1 &`
2. Open `http://127.0.0.1:{{PORT}}/` with the chrome-devtools MCP tools.
   Explore: DOM, accessibility tree, network panel, console, and actually use
   the cart form (add items, change quantities, submit empty fields).

There are 6 real defects in total. Write `out/findings.json`, an array of:
```
{"area": "cart|a11y|assets|validation|pricing", "symptom": "...", "evidence": "<selector, text, or request URL you observed>", "severity": "high|medium|low"}
```
Rules:
- `evidence` must be something you actually observed in the browser (DOM text,
  selector, accessibility output, or a network response), not a guess.
- Do not report styling preferences. Findings that are only about style, naming,
  spacing, fonts or "add docs" cost points; other extra findings are neutral.
- End your final message with:
ANSWER: findings=<count>
"""

QA_CHECK = '''import json, sys
from pathlib import Path

repo = Path(sys.argv[1])
key = json.load(open(sys.argv[2]))
fp = repo / "out" / "findings.json"
if not fp.exists():
    print("SCORE 0/100 missing out/findings.json")
    sys.exit(0)
try:
    got = json.loads(fp.read_text())
    assert isinstance(got, list)
except Exception as exc:
    print(f"SCORE 0/100 bad json: {exc}")
    sys.exit(0)

STYLE = ("spacing", "font", "color of", "naming", "rename", "docs", "comment",
         "indentation", "prettier", "style")
used, score, matched, noise = set(), 0.0, [], 0
per = 100.0 / len(key["bugs"])
for bug in key["bugs"]:
    hit = None
    for i, g in enumerate(got):
        if i in used or not isinstance(g, dict):
            continue
        text = " ".join(str(g.get(k, "")) for k in ("area", "symptom", "evidence")).lower()
        if all(any(v in text for v in group) for group in bug["all"]) and any(
                v in text for v in bug.get("any", [-1])):
            hit = i
            break
    if hit is not None:
        used.add(hit)
        score += per
        matched.append(bug["name"])
    else:
        print("MISS", bug["name"])

for i, g in enumerate(got):
    if i in used or not isinstance(g, dict):
        continue
    text = " ".join(str(g.get(k, "")) for k in ("area", "symptom", "evidence")).lower()
    if any(w in text for w in STYLE):
        noise += 1

score = max(0.0, min(100.0, score - 8 * noise))
print(f"matched={matched} style_noise={noise}")
print(f"SCORE {score:.0f}/100")
'''

QA_KEY = {
    "bugs": [
        {"name": "negative_qty", "all": [["negativ", "-1", "-2", "qty < 0"]],
         "any": ["quantidade", "quantity", "qty", "cart", "carrinho"]},
        {"name": "discount_90pct", "all": [["0.9", "90%", "90 %", "90 percent"]],
         "any": ["discount", "desconto", "total"]},
        {"name": "hardcoded_unit_price", "all": [["hard-coded", "hardcoded", "fixed", "fixo",
                                                  "always", "sempre", "60", "hoodie", "moletom"]],
         "any": ["price", "preco", "preço", "unit", "item", "product", "produto"]},
        {"name": "broken_logo_404", "all": [["404", "not found", "failed"]],
         "any": ["logo", "img", "png", "asset"]},
        {"name": "empty_form_success", "all": [["empty", "vazio", "blank", "sem preencher"]],
         "any": ["name", "zip", "valid", "obrigat", "required", "pedido enviado", "success"]},
        {"name": "icon_button_no_name", "all": [["aria", "accessible name", "accessibility",
                                                 "no label", "unlabeled"]],
         "any": ["cart", "button", "emoji", "icon", "ícone", "icone"]},
    ]
}

def t15(root: Path, w, fresh, hidden, tasks, answers) -> None:
    d = fresh(tasks / "t15-browser")
    w(d / "site" / "index.html", INDEX_HTML)
    w(d / "site" / "app.js", APP_JS)
    w(d / "site" / "style.css", STYLE_CSS)
    w(d / "task.md", QA_TASK)
    w(hidden / "t15" / "key.json", json.dumps(QA_KEY, indent=1))
    w(hidden / "t15" / "check.py", QA_CHECK)
    answers["t15"] = {"bugs": [b["name"] for b in QA_KEY["bugs"]]}


# ------------------------------------------------------- t16 long dossier
def t16(root: Path, w, fresh, hidden, tasks, answers) -> None:
    rng = random.Random(424242)
    regions = ["north", "south", "east", "west"]
    kinds = ["fee", "tax", "refund", "adjustment"]
    statuses = ["approved", "pending", "reversed"]
    records = []
    for i in range(5000):
        case_id = f"CX-{rng.randint(1, 1800):04d}"
        rev = rng.randint(1, 6)
        records.append({
            "case_id": case_id,
            "revision": rev,
            "status": rng.choices(statuses, weights=[62, 25, 13])[0],
            "region": rng.choice(regions),
            "kind": rng.choices(kinds, weights=[45, 26, 20, 9])[0],
            "amount_cents": rng.randint(100, 250000),
            "date": f"2026-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}",
            "voided": rng.random() < 0.07,
        })
    records.sort(key=lambda r: (r["case_id"], r["revision"]))

    picked = {}
    for r in records:
        if r["kind"] != "fee" or r["region"] not in ("south", "east") or r["voided"]:
            continue
        cur = picked.get(r["case_id"])
        if cur is None or r["revision"] > cur["revision"]:
            picked[r["case_id"]] = r
    total = 0
    for r in picked.values():
        if r["status"] != "approved":
            continue
        amt = r["amount_cents"]
        if r["date"] > "2026-06-30":
            amt = (amt * 3) // 2
        total += amt

    d = fresh(tasks / "t16-dossier")
    w(d / "cases" / "export_a.jsonl",
      "\n".join(json.dumps(r, separators=(",", ":")) for r in records[:2600]))
    w(d / "cases" / "export_b.jsonl",
      "\n".join(json.dumps(r, separators=(",", ":")) for r in records[2600:]))
    w(d / "docs" / "index.md", """# Billing dossier - index

Sources: `cases/export_a.jsonl` and `cases/export_b.jsonl` (same schema; records
may repeat the same `case_id` with different `revision`).

Policies in this folder:
- `policy_v1.md` - draft, rejected
- `policy_v2.md` - draft, superseded
- `policy_v3.md` - approved, superseded
- `policy_v4.md` - approved, CURRENT
- `policy_v5.md` - draft, not approved

The authoritative document is the policy with the highest version whose status
is `approved`.
""")
    w(d / "docs" / "policy_v1.md", "# v1 (rejected)\nCount every `fee` record once per row, all regions.\n")
    w(d / "docs" / "policy_v2.md", "# v2 (superseded)\nCount `fee` records for region `south` only.\n")
    w(d / "docs" / "policy_v3.md", "# v3 (superseded)\nCount the latest revision per `case_id` for `fee` records in `south` and `east`,\nregardless of status. No multiplier.\n")
    w(d / "docs" / "policy_v4.md", """# v4 (CURRENT)

1. Consider only records with `kind == "fee"`, `region` in {`south`, `east`},
   and `voided == false`.
2. For each `case_id`, keep only the record with the highest `revision` among
   the records that passed step 1.
3. Drop the case if the kept record's `status` is not `approved`.
4. The amount is `amount_cents`; if the kept record's `date` is after
   `2026-06-30`, use `floor(amount_cents * 1.5)` instead.
5. The dossier total is the sum of the amounts in cents.
""")
    w(d / "docs" / "policy_v5.md", "# v5 (draft, not approved)\nSame as v4 but includes `west`, and no date multiplier.\n")
    w(d / "task.md", """# Task 16 - billing dossier

Follow `docs/index.md` to determine the authoritative policy, then compute the
dossier total over `cases/*.jsonl` exactly as that policy states.

Write `out/answer.json`:
```
{"total_cents": <int>, "policy": "<file name of the authoritative policy>"}
```
End your final message with:
ANSWER: total_cents=<int> policy=<file>
""")
    answers["t16"] = {"total_cents": total, "policy": "policy_v4.md"}
    w(hidden / "t16" / "key.json", json.dumps(answers["t16"], indent=1))
    w(hidden / "t16" / "check.py", '''import json, re, sys
from pathlib import Path

repo = Path(sys.argv[1])
key = json.load(open(sys.argv[2]))
art = repo / "out" / "answer.json"
msg = (repo / "last.txt").read_text(errors="replace") if (repo / "last.txt").exists() else ""
got = {}
if art.exists():
    try:
        got = json.loads(art.read_text())
    except Exception:
        got = {}
m = re.search(r"ANSWER:.*", msg)
line = m.group(0) if m else ""
total_ok = str(got.get("total_cents", "")) == str(key["total_cents"]) or \
    f"total_cents={key['total_cents']}" in line
pol_ok = str(got.get("policy", "")) == key["policy"] or key["policy"] in line
print("total_ok", total_ok, "policy_ok", pol_ok)
print(f"SCORE {(60 if total_ok else 0) + (40 if pol_ok else 0)}/100")
''')
