"""USD ledger. Keep amounts in cents and validate the entire batch before insertion."""

import base64
import csv
import io
import json
import re
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from math import ceil

from ..platform.fields import save, text

TITLE = "Money"
FORMS = {
    "preview": ["Preview CSV · no changes", "file|CSV file|file|.csv"],
    "import": ["Import reviewed CSV", "file|CSV file|file|.csv"],
    "purchase": [
        "Record purchase",
        "label|Merchant",
        "category|Category",
        "amount|Amount in USD|number",
    ],
    "budget": [
        "Set monthly budget",
        "category|Category",
        "amount|Monthly limit|number",
    ],
    "subscription": [
        "Track subscription",
        "label|Subscription",
        "amount|Monthly amount|number",
    ],
    "debt": [
        "Update debt",
        "label|Account nickname",
        "balance|Original balance|number",
        "remaining|Remaining balance|number",
    ],
    "savings": [
        "Project savings",
        "label|Goal",
        "target|Target amount|number",
        "current|Saved so far|number",
        "monthly|Monthly contribution|number",
    ],
    "month": ["Spending report", "month|Month|month"],
}


def cents(raw):
    if not re.fullmatch(r"-?\$?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d{1,2})?", raw.strip()):
        raise ValueError
    amount = Decimal(raw.strip().replace("$", "").replace(",", ""))
    if (
        not amount.is_finite()
        or not -100000000 <= amount <= 100000000
        or amount != amount.quantize(Decimal(".01"))
    ):
        raise ValueError
    return int(amount * 100)


def positive(raw):
    value = cents(raw)
    if value < 0:
        raise ValueError
    return value


def usd(value):
    return f"${value / 100:,.2f}"


def batch(encoded):
    stream = io.StringIO(
        base64.b64decode(encoded, validate=True).decode("utf-8-sig"), newline=""
    )
    reader = csv.DictReader(stream, strict=True)
    headers = [f.strip().lower() for f in reader.fieldnames or []]
    if len(headers) != len(set(headers)) or not {
        "date",
        "description",
        "amount",
    } <= set(headers):
        raise ValueError
    reader.fieldnames = headers
    rows = []
    counts = Counter()
    for raw in reader:
        if len(rows) >= 5000 or None in raw or None in raw.values():
            raise ValueError
        day = date.fromisoformat(raw["date"].strip()).isoformat()
        label = text(raw["description"].strip(), 180)
        category = text(raw.get("category", "").strip() or "Other", 80)
        value = cents(raw["amount"])
        identity = raw.get("id", "").strip()
        if not identity:
            core = json.dumps([day, label, value])
            counts[core] += 1
            identity = json.dumps([core, counts[core]])
        key = sha256(("money:" + identity).encode()).hexdigest()
        rows.append(
            (
                "transaction",
                day,
                {"label": label, "category": category, "amount": value},
                key,
            )
        )
    if not rows or len({r[3] for r in rows}) != len(rows):
        raise ValueError
    return rows


def run(ctx, action, v, today):
    if action in ("preview", "import"):
        try:
            rows = batch(v["file"])
        except (ValueError, KeyError, InvalidOperation, csv.Error):
            return {
                "text": "No rows saved. Use date,description,amount,category,id with ISO dates and signed USD amounts. Category and id are optional. Supply unique IDs."
            }
        known = {r["id"] for r in ctx.store.records("finance")}
        fresh = [r for r in rows if r[3] not in known]
        if action == "preview":
            sample = [
                f"{d} · {b['label']} · {usd(b['amount'])}" for _, d, b, _ in fresh[:8]
            ]
            return {
                "text": f"{len(fresh)} new · {len(rows) - len(fresh)} duplicates · Net {usd(sum(r[2]['amount'] for r in fresh))}\n"
                + "\n".join(sample)
            }
        added = ctx.store.add("finance", rows)
        return {
            "text": f"Imported {added} transactions. Skipped {len(rows) - added}.\n"
            + report(ctx.store.records("finance"), today)
        }
    if action == "month":
        month = date.fromisoformat(v["month"] + "-01")
        return {"text": report(ctx.store.records("finance"), month)}
    fields = {
        "purchase": ["amount"],
        "subscription": ["amount"],
        "budget": ["amount"],
        "debt": ["balance", "remaining"],
        "savings": ["target", "current", "monthly"],
    }
    body = {f: positive(v[f]) for f in fields[action]}
    if action != "budget":
        body["label"] = text(v["label"], 180)
    if action in ("budget", "purchase"):
        body["category"] = text(v["category"], 80)
    if action == "purchase":
        body["amount"] *= -1
        action = "transaction"
    save(ctx, __name__, action, str(today), body)


def report(rows, today):
    month = str(today)[:7]
    expenses = Counter()
    income = 0
    settings = {}
    for r in rows:
        kind = r["kind"]
        if kind != "transaction":
            if r["day"][:7] <= month:
                settings.setdefault(
                    (kind, r.get("label", r.get("category")).casefold()), r
                )
        elif r["day"].startswith(month):
            if r["amount"] < 0:
                expenses[r["category"].casefold()] -= r["amount"]
            else:
                income += r["amount"]
    spent = sum(expenses.values())
    out = [f"{month} · In {usd(income)} · Out {usd(spent)} · Net {usd(income - spent)}"]
    categories = set(expenses) | {key for kind, key in settings if kind == "budget"}
    for cat in sorted(categories):
        budget = settings.get(("budget", cat))
        amount = expenses[cat]
        out.append(
            cat.title()
            + " · "
            + usd(amount)
            + (f" of {usd(budget['amount'])} budget" if budget else "")
        )
    subscriptions = 0
    for (kind, _), r in settings.items():
        if kind == "subscription":
            subscriptions += r["amount"]
        if kind == "debt":
            out.append(
                f"{r['label']} · {usd(r['remaining'])} remaining · balance change {usd(r['remaining'] - r['balance'])}"
            )
        if kind == "savings":
            gap = max(0, r["target"] - r["current"])
            eta = (
                "Reached"
                if not gap
                else f"{ceil(gap / r['monthly'])} months at current contributions"
                if r["monthly"]
                else "No contributions set"
            )
            out.append(r["label"] + " · " + eta)
    return "\n".join(
        out
        + [
            f"Tracked subscriptions · {usd(subscriptions)}/month (separate from transactions)"
        ]
    )


def display(row):
    return {
        key: usd(value) if type(value) == int else value for key, value in row.items()
    }
