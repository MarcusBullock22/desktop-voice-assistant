"""Family calendar, household maintenance and trip checklists."""

from datetime import date, timedelta

from ..platform.fields import save, text

TITLE = "Family"
FORMS = {
    "occasion": [
        "Birthday or anniversary",
        "label|Name and occasion",
        "date|Original date|date",
    ],
    "appointment": [
        "Schedule appointment",
        "label|Appointment",
        "date|Date|date",
        "time|Time|time",
    ],
    "maintenance": [
        "Schedule maintenance",
        "area|Type|select|Home,Vehicle",
        "label|Service",
        "date|Next due date|date",
    ],
    "menu": [
        "Plan family meal",
        "date|Day|date",
        "meal|Meal|select|Breakfast,Lunch,Dinner",
        "label|Menu",
    ],
    "trip": [
        "Plan vacation",
        "label|Destination",
        "date|Departure|date",
        "notes|Itinerary|multiline",
        "packing|Packing list separated by commas",
    ],
    "packed": ["Mark packed", "item|Packing item exactly as shown"],
}


def run(ctx, action, v, today):
    if action == "packed":
        item = text(v["item"])
        for row in ctx.store.records("family"):
            if row["kind"] == "pack" and row["label"] == item:
                ctx.store.remove("family", row["id"])
                return
        raise ValueError
    day = date.fromisoformat(v["date"]).isoformat()
    body = {"label": text(v["label"])}
    if action == "trip":
        body["notes"] = text(v["notes"], 2000)
        items = [text(i.strip(), 100) for i in v["packing"].split(",") if i.strip()]
        if not 1 <= len(items) <= 100:
            raise ValueError
        ctx.store.add(
            "family",
            [(action, day, body, None)]
            + [
                ("pack", day, {"label": body["label"] + " · " + item}, None)
                for item in items
            ],
        )
        return
    for key in ("time", "area", "meal"):
        if key in v:
            body[key] = text(v[key], 40)
    save(ctx, __name__, action, day, body)


def upcoming(rows, today):
    result = []
    for r in rows:
        day = date.fromisoformat(r["day"])
        if r["kind"] == "occasion":
            year = today.year + int((day.month, day.day) < (today.month, today.day))
            try:
                day = day.replace(year=year)
            except ValueError:
                day = date(year, 3, 1)
        if day >= today or r["kind"] == "maintenance":
            result.append((day, r))
    return sorted(result, key=lambda pair: (pair[0], pair[1].get("time", "")))


def report(rows, today):
    events = upcoming(rows, today)
    return (
        "\n".join(
            [
                f"{day} · {r.get('time') or r.get('area') or r.get('meal') or r['kind']} · {r['label']}"
                for day, r in events
            ]
        )
        or "Add an occasion, service, appointment, meal or trip."
    )


def alerts(rows, now):
    for day, r in upcoming(rows, now.date()):
        if r["kind"] == "pack":
            continue
        if day <= now.date() + timedelta(days=1) and now.hour >= 8:
            yield (
                ("family", r["id"], now.date()),
                f"Family calendar: {r['kind']} due {day}.",
            )
