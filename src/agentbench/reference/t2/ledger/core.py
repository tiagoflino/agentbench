from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP

BRT = timezone(timedelta(hours=-3))


def paginate(items, page, per_page):
    if page < 1 or per_page < 1:
        raise ValueError("page and per_page must be >= 1")
    start = (page - 1) * per_page
    return list(items[start:start + per_page])


def round_money(x):
    return Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def is_expired(now, expires_at):
    if now.tzinfo is None:
        now = now.replace(tzinfo=BRT)
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=BRT)
    return now >= expires_at
