def apply_discount(total_cents, pct):
    cents = round(total_cents * (100 - pct) / 100)
    return int(cents)


def apply_tax(total_cents, pct):
    return int(round(total_cents * (100 + pct) / 100))
