from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo


def iso_week(d: date) -> str:
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    if n > 0:
        d = date(year, month, 1)
        return d + timedelta(days=(weekday - d.weekday()) % 7 + 7 * (n - 1))
    nxt = date(year + (month == 12), month % 12 + 1, 1)
    d = nxt - timedelta(days=1)
    return d - timedelta(days=(d.weekday() - weekday) % 7 + 7 * (-n - 1))


def add_business_days(dt: str, n: int, tz: str, holidays=None) -> str:
    if holidays is None:
        from pathlib import Path

        f = Path("holidays.txt")
        holidays = f.read_text().split() if f.exists() else []
    zone = ZoneInfo(tz)
    start = datetime.fromisoformat(dt).astimezone(zone)
    hol = set(holidays or [])
    cur = start
    step = 1 if n >= 0 else -1
    remaining = abs(n)
    while remaining:
        cur = (cur + timedelta(days=step)).replace(hour=start.hour, minute=start.minute,
                                                   second=start.second)
        if cur.weekday() < 5 and cur.date().isoformat() not in hol:
            remaining -= 1
    return cur.isoformat()


def easter(year: int) -> date:
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month, day = divmod(h + l - 7 * m + 114, 31)
    return date(year, month, day + 1)


def brazilian_holidays(year: int):
    e = easter(year)
    fixed = [(1, 1), (4, 21), (5, 1), (9, 7), (10, 12), (11, 2), (11, 15),
             (11, 20), (12, 25)]
    out = [date(year, m, d) for m, d in fixed]
    out += [e - timedelta(days=48), e - timedelta(days=47), e - timedelta(days=2),
            e + timedelta(days=60)]
    return sorted(d.isoformat() for d in out)
