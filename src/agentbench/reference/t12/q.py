#!/usr/bin/env python3
"""Reference mini-SQL engine for task t12."""
import csv
import re
import sys
from decimal import Decimal, ROUND_HALF_UP


class SqlError(Exception):
    pass


def tokenize(s):
    out = []
    i = 0
    while i < len(s):
        c = s[i]
        if c.isspace():
            i += 1
        elif c == "'":
            j = i + 1
            buf = []
            while True:
                if j >= len(s):
                    raise SqlError("syntax")
                if s[j] == "'":
                    if j + 1 < len(s) and s[j + 1] == "'":
                        buf.append("'")
                        j += 2
                        continue
                    break
                buf.append(s[j])
                j += 1
            out.append(("str", "".join(buf)))
            i = j + 1
        elif c.isdigit():
            j = i
            while j < len(s) and s[j].isdigit():
                j += 1
            out.append(("num", int(s[i:j])))
            i = j
        elif c.isalpha() or c == "_":
            j = i
            while j < len(s) and (s[j].isalnum() or s[j] == "_"):
                j += 1
            word = s[i:j]
            up = word.upper()
            if up in ("SELECT", "FROM", "WHERE", "GROUP", "BY", "HAVING", "ORDER",
                      "LIMIT", "AS", "AND", "OR", "NOT", "NULL", "IS", "ASC", "DESC"):
                out.append(("kw", up))
            else:
                out.append(("id", word))
            i = j
        elif s[i:i + 2] in ("<=", ">=", "<>", "!="):
            out.append(("op", "<>" if s[i:i + 2] == "!=" else s[i:i + 2]))
            i += 2
        elif c in "=<>+-*/(),.*":
            out.append(("op", c))
            i += 1
        else:
            raise SqlError("syntax")
    out.append(("eof", None))
    return out


class Parser:
    def __init__(self, toks):
        self.t = toks
        self.i = 0

    def peek(self, k=0):
        return self.t[self.i + k]

    def take(self, kind=None, val=None):
        tok = self.peek()
        if kind and tok[0] != kind:
            raise SqlError("syntax")
        if val is not None and tok[1] != val:
            raise SqlError("syntax")
        self.i += 1
        return tok

    def at(self, kind, val=None):
        tok = self.peek()
        return tok[0] == kind and (val is None or tok[1] == val)

    def query(self):
        self.take("kw", "SELECT")
        items = [self.select_item()]
        while self.at("op", ","):
            self.take("op", ",")
            items.append(self.select_item())
        self.take("kw", "FROM")
        src = self.take("id")[1]
        while self.at("op", "."):
            self.take()
            src += "." + self.take("id")[1]
        q = {"select": items, "from": src, "where": None, "group": [],
             "having": None, "order": [], "limit": None}
        if self.at("kw", "WHERE"):
            self.take()
            q["where"] = self.expr()
        if self.at("kw", "GROUP"):
            self.take()
            self.take("kw", "BY")
            q["group"].append(self.take("id")[1])
            while self.at("op", ","):
                self.take()
                q["group"].append(self.take("id")[1])
        if self.at("kw", "HAVING"):
            self.take()
            q["having"] = self.expr()
        if self.at("kw", "ORDER"):
            self.take()
            self.take("kw", "BY")
            while True:
                name = self.take("id")[1]
                desc = False
                if self.at("kw", "ASC"):
                    self.take()
                elif self.at("kw", "DESC"):
                    self.take()
                    desc = True
                q["order"].append((name, desc))
                if not self.at("op", ","):
                    break
                self.take()
        if self.at("kw", "LIMIT"):
            self.take()
            q["limit"] = self.take("num")[1]
        self.take("eof")
        return q

    def select_item(self):
        e = self.expr()
        alias = None
        if self.at("kw", "AS"):
            self.take()
            alias = self.take("id")[1]
        return {"expr": e, "alias": alias}

    def expr(self):
        return self.or_expr()

    def or_expr(self):
        node = self.and_expr()
        while self.at("kw", "OR"):
            self.take()
            node = ("or", node, self.and_expr())
        return node

    def and_expr(self):
        node = self.not_expr()
        while self.at("kw", "AND"):
            self.take()
            node = ("and", node, self.not_expr())
        return node

    def not_expr(self):
        if self.at("kw", "NOT"):
            self.take()
            return ("not", self.not_expr())
        return self.cmp()

    def cmp(self):
        node = self.add()
        if self.peek()[0] == "op" and self.peek()[1] in ("=", "<>", "<", "<=", ">", ">="):
            op = self.take()[1]
            node = ("cmp", op, node, self.add())
        return node

    def add(self):
        node = self.mul()
        while self.at("op", "+") or self.at("op", "-"):
            op = self.take()[1]
            node = ("arith", op, node, self.mul())
        return node

    def mul(self):
        node = self.unary()
        while self.at("op", "*") or self.at("op", "/"):
            op = self.take()[1]
            node = ("arith", op, node, self.unary())
        return node

    def unary(self):
        if self.at("op", "-"):
            self.take()
            return ("neg", self.unary())
        return self.primary()

    def primary(self):
        tok = self.peek()
        if tok[0] == "num":
            self.take()
            return ("const", tok[1])
        if tok[0] == "str":
            self.take()
            return ("const", tok[1])
        if tok[0] == "kw" and tok[1] == "NULL":
            self.take()
            return ("const", None)
        if tok[0] == "id":
            name = self.take()[1]
            if self.at("op", "("):
                self.take()
                if self.at("op", "*"):
                    self.take()
                    self.take("op", ")")
                    return ("agg", name.upper(), ("star",))
                arg = self.expr()
                self.take("op", ")")
                return ("agg", name.upper(), arg)
            if self.at("kw", "IS"):
                self.take()
                neg = False
                if self.at("kw", "NOT"):
                    self.take()
                    neg = True
                self.take("kw", "NULL")
                return ("isnull", ("col", name), neg)
            return ("col", name)
        if self.at("op", "("):
            self.take()
            e = self.expr()
            self.take("op", ")")
            return e
        raise SqlError("syntax")


AGG = {"SUM", "COUNT", "AVG", "MIN", "MAX"}


def agg_names(node, acc):
    if isinstance(node, tuple):
        if node[0] == "agg":
            acc.add(node[1])
        for x in node[1:]:
            agg_names(x, acc)
    return acc


def truth(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return v
    raise SqlError("syntax")


def ev(node, row, aggs=None):
    k = node[0]
    if k == "const":
        return node[1]
    if k == "col":
        if row is None or node[1] not in row:
            raise SqlError(f"unknown column {node[1]}")
        return row[node[1]]
    if k == "neg":
        v = ev(node[1], row, aggs)
        if v is None:
            return None
        if not isinstance(v, int):
            raise SqlError("syntax")
        return -v
    if k == "arith":
        a, b = ev(node[2], row, aggs), ev(node[3], row, aggs)
        if a is None or b is None:
            return None
        if not isinstance(a, int) or not isinstance(b, int):
            raise SqlError("syntax")
        if node[1] == "+":
            return a + b
        if node[1] == "-":
            return a - b
        if node[1] == "*":
            return a * b
        if b == 0:
            raise SqlError("division by zero")
        q = abs(a) // abs(b)
        return q if (a >= 0) == (b >= 0) else -q
    if k == "cmp":
        a, b = ev(node[2], row, aggs), ev(node[3], row, aggs)
        if a is None or b is None:
            return None
        if type(a) is not type(b):
            raise SqlError("type mismatch")
        return {"=": a == b, "<>": a != b, "<": a < b, "<=": a <= b,
                ">": a > b, ">=": a >= b}[node[1]]
    if k == "and":
        a, b = truth(ev(node[1], row, aggs)), truth(ev(node[2], row, aggs))
        if a is False or b is False:
            return False
        if a is None or b is None:
            return None
        return True
    if k == "or":
        a, b = truth(ev(node[1], row, aggs)), truth(ev(node[2], row, aggs))
        if a is True or b is True:
            return True
        if a is None or b is None:
            return None
        return False
    if k == "not":
        a = truth(ev(node[1], row, aggs))
        return None if a is None else not a
    if k == "isnull":
        v = ev(node[1], row, aggs)
        return (v is not None) if node[2] else (v is None)
    if k == "agg":
        if aggs is None:
            raise SqlError("syntax")
        fn, arg = node[1], node[2]
        if fn not in AGG:
            raise SqlError(f"unknown function {fn}")
        if arg == ("star",):
            if fn != "COUNT":
                raise SqlError("syntax")
            return len(aggs)
        vals = [ev(arg, r) for r in aggs]
        vals = [v for v in vals if v is not None]
        if fn == "COUNT":
            return len(vals)
        if not vals:
            return None
        if fn == "SUM":
            return sum(vals)
        if fn == "MIN":
            return min(vals)
        if fn == "MAX":
            return max(vals)
        return (Decimal(sum(vals)) / Decimal(len(vals))).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP)
    raise SqlError("syntax")


def load_csv(path):
    with open(path, newline="") as f:
        rows = list(csv.reader(f))
    if not rows:
        return [], []
    header = rows[0]
    out = []
    for r in rows[1:]:
        if len(r) != len(header):
            raise SqlError("bad csv")
        out.append(r)
    typed = []
    types = []
    for j in range(len(header)):
        col = [r[j] for r in out]
        if all(c == "" or re.fullmatch(r"-?\d+", c) for c in col) and any(c != "" for c in col):
            types.append("int")
        else:
            types.append("text")
    for r in out:
        d = {}
        for j, name in enumerate(header):
            v = r[j]
            if v == "":
                d[name] = None
            elif types[j] == "int":
                d[name] = int(v)
            else:
                d[name] = v
        typed.append(d)
    return header, typed


def fmt_value(v):
    if v is None:
        return ""
    if isinstance(v, Decimal):
        return f"{v:.2f}"
    s = str(v)
    if any(c in s for c in ',"\n'):
        s = '"' + s.replace('"', '""') + '"'
    return s


def run(sql, base):
    q = Parser(tokenize(sql)).query()
    header, rows = load_csv(base + "/" + q["from"])
    if q["where"] is not None:
        rows = [r for r in rows if truth(ev(q["where"], r)) is True]
    names = set()
    for it in q["select"]:
        agg_names(it["expr"], names)
    has_agg = bool(names)
    if q["group"]:
        groups = {}
        for r in rows:
            key = tuple(r[c] for c in q["group"])
            groups.setdefault(key, []).append(r)
        group_rows = list(groups.values())
    elif has_agg:
        group_rows = [rows]
    else:
        group_rows = [[r] for r in rows]
    out = []
    for grp in group_rows:
        ctx = grp[0] if grp else {}
        vals = []
        for it in q["select"]:
            v = ev(it["expr"], ctx, grp)
            vals.append(v)
        if q["having"] is not None and truth(ev(q["having"], ctx, grp)) is not True:
            continue
        aliases = []
        for idx, it in enumerate(q["select"]):
            if it["alias"]:
                aliases.append(it["alias"])
            elif it["expr"][0] == "col":
                aliases.append(it["expr"][1])
            else:
                aliases.append(f"expr{idx + 1}")
        out.append((dict(zip(aliases, vals)), vals, aliases))
    for name, desc in reversed(q["order"]):
        def key(item, name=name):
            v = item[0][name]
            return (v is None, v)
        out.sort(key=key, reverse=desc)
    if q["limit"] is not None:
        out = out[:q["limit"]]
    lines = []
    if out:
        aliases = out[0][2]
        lines.append(",".join(fmt_value(a) for a in aliases))
        for _, vals, _ in out:
            lines.append(",".join(fmt_value(v) for v in vals))
    return "\n".join(lines)


def main():
    base = sys.argv[1]
    sql = sys.argv[2]
    try:
        print(run(sql, base))
    except FileNotFoundError:
        print("error: no such file", file=sys.stderr)
        sys.exit(3)
    except SqlError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(2)
    except (TypeError, ValueError):
        print("error: type mismatch", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
