from datetime import date, timedelta


def day_count(start: date, end: date, basis: str) -> float:
    if basis in ("ACT/360", "ACT/365F"):
        return (end - start).days / (360 if basis == "ACT/360" else 365)
    if basis == "30/360 US":
        d1, d2 = start.day, end.day
        if d1 == 31:
            d1 = 30
        if d2 == 31 and d1 == 30:
            d2 = 30
        return ((end.year - start.year) * 360 + (end.month - start.month) * 30
                + (d2 - d1)) / 360
    if basis == "30E/360":
        d1, d2 = min(start.day, 30), min(end.day, 30)
        return ((end.year - start.year) * 360 + (end.month - start.month) * 30
                + (d2 - d1)) / 360
    raise ValueError(basis)


def accrued_interest(face, coupon_pct, start: date, end: date, basis: str) -> float:
    return face * coupon_pct / 100 * day_count(start, end, basis)


def _back(d: date, hol) -> date:
    cur = d
    while cur.weekday() >= 5 or cur in hol:
        cur -= timedelta(days=1)
    return cur


def business_day(d: date, convention: str, holidays) -> date:
    hol = set(holidays)
    if d.weekday() < 5 and d not in hol:
        return d

    def fwd(x):
        while x.weekday() >= 5 or x in hol:
            x += timedelta(days=1)
        return x

    def back(x):
        while x.weekday() >= 5 or x in hol:
            x -= timedelta(days=1)
        return x

    if convention == "Following":
        return fwd(d)
    if convention == "Preceding":
        return back(d)
    if convention == "ModifiedFollowing":
        f = fwd(d)
        return f if f.month == d.month else back(d)
    if convention == "ModifiedPreceding":
        b = back(d)
        return b if b.month == d.month else fwd(d)
    raise ValueError(convention)


def modified_following(d: date, holidays) -> date:
    hol = set(holidays)
    if d.weekday() < 5 and d not in hol:
        return d
    cur = d
    while cur.weekday() >= 5 or cur in hol:
        cur += timedelta(days=1)
    return cur if cur.month == d.month else _back(d, hol)
