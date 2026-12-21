from datetime import date
from decimal import Decimal


def number(value, limit=100000000, minimum=0):
    n = Decimal(value)
    if not n.is_finite() or not minimum <= n <= limit:
        raise ValueError
    return float(n)


def text(value, limit=500):
    if not value or len(value) > limit:
        raise ValueError
    return value


def save(ctx, module, kind, day, body, key=None):
    ctx.store.add(
        module.split(".")[-1], [(kind, date.fromisoformat(day).isoformat(), body, key)]
    )


def latest(rows, kind):
    return next((r for r in rows if r["kind"] == kind), {})
