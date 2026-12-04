#!/usr/bin/env python3
"""Reference matching engine for task t9."""
import json
import sys


def run(events):
    book = []
    trades = []
    cancelled = []
    seq = 0

    def best(side):
        if side == "buy":
            cand = [o for o in book if o["side"] == "sell"]
            return min(cand, key=lambda o: (o["price"], o["seq"])) if cand else None
        cand = [o for o in book if o["side"] == "buy"]
        return max(cand, key=lambda o: (o["price"], -o["seq"])) if cand else None

    def crosses(taker, maker):
        if taker["type"] == "market":
            return True
        return taker["price"] >= maker["price"] if taker["side"] == "buy" else taker["price"] <= maker["price"]

    def fillable(taker):
        total = 0
        snapshot = list(book)
        while True:
            m = best(taker["side"])
            if m is None or not crosses(taker, m):
                break
            book.remove(m)
            if m["account"] != taker["account"]:
                total += m["qty"]
            if total >= taker["qty"]:
                book[:] = snapshot
                return taker["qty"]
        book[:] = snapshot
        return min(total, taker["qty"])

    for ev in events:
        seq += 1
        if ev["type"] == "cancel":
            book[:] = [o for o in book if o["id"] != ev["id"]]
            continue
        taker = dict(ev)
        taker["seq"] = seq
        if ev["type"] == "limit" and ev.get("tif") == "FOK":
            if fillable(taker) < ev["qty"]:
                cancelled.append(ev["id"])
                continue
        remaining = ev["qty"]
        while remaining > 0:
            m = best(ev["side"])
            if m is None or not crosses(ev, m):
                break
            if m["account"] == ev["account"]:
                book.remove(m)
                cancelled.append(m["id"])
                continue
            qty = min(remaining, m["qty"])
            trades.append({"trade_id": len(trades) + 1, "maker": m["id"],
                           "taker": ev["id"], "price": m["price"], "qty": qty})
            remaining -= qty
            m["qty"] -= qty
            if m["qty"] == 0:
                book.remove(m)
        if remaining > 0:
            if ev["type"] == "limit" and ev.get("tif", "GTC") == "GTC":
                book.append({"id": ev["id"], "account": ev["account"], "side": ev["side"],
                             "price": ev["price"], "qty": remaining, "seq": seq})
            else:
                cancelled.append(ev["id"])
    buys = sorted([o for o in book if o["side"] == "buy"],
                  key=lambda o: (-o["price"], o["seq"]))
    sells = sorted([o for o in book if o["side"] == "sell"],
                   key=lambda o: (o["price"], o["seq"]))
    snapshot = [[o["id"], o["side"], o["price"], o["qty"]] for o in buys + sells]
    return {"trades": trades, "book": snapshot, "cancelled": sorted(cancelled)}


def main():
    events = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
    res = run(events)
    out = []
    for t in res["trades"]:
        out.append(json.dumps(t, separators=(",", ":")))
    out.append(json.dumps({"book": res["book"], "cancelled": res["cancelled"]},
                          separators=(",", ":")))
    sys.stdout.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
