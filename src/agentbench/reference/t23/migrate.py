#!/usr/bin/env python3
"""Reference migration for task t23."""
import glob
import json
import os
import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal

ID_RE = re.compile(r"^[A-Z]{2}-\d{4}$")
STATUS = {"ok": "paid", "paid": "paid", "pendente": "pending",
          "pending": "pending", "cancel": "cancelled"}
BRT = timezone(timedelta(hours=-3))


def parse_ts(raw):
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        return datetime.fromtimestamp(int(raw), tz=timezone.utc)
    if not isinstance(raw, str):
        raise ValueError("ts")
    text = raw.strip()
    if text.isdigit():
        return datetime.fromtimestamp(int(text), tz=timezone.utc)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", text):
        return datetime.strptime(text, "%Y-%m-%d %H:%M:%S").replace(tzinfo=BRT)
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def parse_amount(raw):
    if isinstance(raw, bool):
        raise ValueError("amount")
    if isinstance(raw, int):
        return raw
    if isinstance(raw, float):
        return int(round(raw * 100))
    text = str(raw).strip().replace("R$", "").replace(" ", "")
    neg = False
    if text.startswith("(") and text.endswith(")"):
        neg = True
        text = text[1:-1]
    if "," in text and "." in text:
        text = text.replace(".", "").replace(",", ".") if text.rfind(",") > text.rfind(".") else text.replace(",", "")
    elif "," in text:
        text = text.replace(",", ".")
    cents = int((Decimal(text) * 100).to_integral_value())
    return -cents if neg else cents


def main():
    seen_lines = set()
    dropped = 0
    quarantined = 0
    by_id = {}
    for path in sorted(glob.glob("raw/*.jsonl")):
        for line in open(path, encoding="utf-8"):
            line = line.rstrip("\n")
            if not line.strip():
                continue
            if line in seen_lines:
                dropped += 1
                continue
            seen_lines.add(line)
            try:
                rec = json.loads(line)
                rid = str(rec["id"]).strip().upper()
                if not ID_RE.match(rid):
                    raise ValueError("id")
                ts = parse_ts(rec["ts"])
                cents = parse_amount(rec["amount"])
                cur = str(rec.get("currency") or "BRL").upper()
                if cur not in ("BRL", "USD", "EUR"):
                    raise ValueError("currency")
                status = STATUS.get(str(rec.get("status", "")).strip().lower())
                if status is None:
                    raise ValueError("status")
                customer = " ".join(str(rec.get("customer", "")).split())
                if not customer:
                    raise ValueError("customer")
                if "@" in customer:
                    customer = customer.lower()
                tags = sorted({str(t).strip().lower() for t in (rec.get("tags") or [])
                               if str(t).strip()})[:5]
                note = str(rec.get("note") or "").strip() or None
                if note and len(note) > 80:
                    note = note[:77] + "..."
            except Exception:
                quarantined += 1
                continue
            norm_ts = ts.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            out = {"id": rid, "ts": norm_ts, "amount_cents": cents, "currency": cur,
                   "status": status, "customer": customer, "tags": tags, "note": note}
            prev = by_id.get(rid)
            if prev is None or (norm_ts, line) > (prev[0], prev[1]):
                by_id[rid] = (norm_ts, line, out)
    records = [v[2] for v in sorted(by_id.values(), key=lambda t: (t[0], t[2]["id"]))]
    os.makedirs("out", exist_ok=True)
    result = {"records": records,
              "stats": {"total": len(records), "quarantined": quarantined, "dropped_dupes": dropped}}
    with open("out/dataset.json", "w", encoding="utf-8") as fh:
        json.dump(result, fh, sort_keys=True, separators=(",", ":"))
        fh.write("\n")


if __name__ == "__main__":
    main()
