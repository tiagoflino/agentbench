import argparse
import re
import sys

from .store import Store
from .summary import summarize


def quarter_range(period):
    m = re.fullmatch(r"(\d{4})-Q([1-4])", period or "")
    if not m:
        raise ValueError(f"invalid period: {period}")
    year, q = int(m.group(1)), int(m.group(2))
    start = f"{year}-{(q - 1) * 3 + 1:02d}-01"
    if q == 4:
        end = f"{year + 1}-01-01"
    else:
        end = f"{year}-{q * 3 + 1:02d}-01"
    return start, end


def in_period(record, period):
    start, end = quarter_range(period)
    return start <= record.date < end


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
    l.add_argument("--period")

    s = sub.add_parser("summary")
    s.add_argument("--period")

    args = p.parse_args(argv)
    store = Store(args.db)

    if args.cmd == "add":
        rec = store.add(args.date, args.cents, args.kind)
        print(f"added {rec.id}")
        return 0
    if args.cmd == "list":
        rows = store.records
        try:
            if getattr(args, "period", None):
                rows = [r for r in rows if in_period(r, args.period)]
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        if args.kind:
            rows = [r for r in rows if r.kind == args.kind]
        for r in rows:
            print(f"{r.id},{r.date},{r.amount_cents},{r.kind}")
        return 0
    if args.cmd == "summary":
        rows = store.records
        try:
            if getattr(args, "period", None):
                rows = [r for r in rows if in_period(r, args.period)]
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        data = summarize(rows)
        print(f"count={data['count']} net_cents={data['net_cents']}")
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
