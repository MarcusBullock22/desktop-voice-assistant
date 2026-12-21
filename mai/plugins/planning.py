"""Time-block local tasks around existing calendar events."""

from datetime import date, datetime, timedelta

from ..platform.fields import latest, number, save, text

TITLE = "My day"
FORMS = {
    "task": [
        "Plan a priority",
        "label|Task",
        "date|Day|date",
        "minutes|Minutes|number",
    ],
    "complete": ["Record an accomplishment", "label|What went well"],
    "routine": [
        "Save recurring routine",
        "label|Activity",
        "minutes|Minutes|number",
        "repeat|Repeat|select|Daily,Weekdays,Weekends",
    ],
    "preference": ["Set accountability", "level|Style|select|Gentle,Direct,Firm"],
    "plan": ["Find time today"],
    "evening": ["Evening debrief", "next|Tomorrow's top priority (optional)"],
}


def blocks(rows, events, now):
    day = now.date()
    cursor = max(
        now.replace(hour=8, minute=0, second=0, microsecond=0),
        now.replace(second=0, microsecond=0) + timedelta(minutes=1),
    )
    close = now.replace(hour=21, minute=0, second=0, microsecond=0)
    busy = sorted(
        (datetime.fromisoformat(e["start"]), datetime.fromisoformat(e["end"]))
        for e in events
        if not e["allDay"]
    )
    result = []
    for row in rows:
        priority = row["kind"] == "task" and row["day"] == day.isoformat()
        routine = row["kind"] == "routine" and row["repeat"] in (
            "Daily",
            "Weekdays" if day.weekday() < 5 else "Weekends",
        )
        if not (routine or priority):
            continue
        duration = timedelta(minutes=row["minutes"])
        start = cursor
        for left, right in busy:
            if start < right and start + duration > left:
                start = right
        if start + duration <= close:
            cursor = start + duration
            result.append(f"{start:%H:%M}–{cursor:%H:%M}  {row['label']}")
        else:
            result.append("No free slot · " + row["label"])
    return result


def run(ctx, action, v, today):
    if action == "plan":
        data = ctx.snapshot()
        schedule = blocks(
            ctx.store.records("planning"), data["agenda"]["events"], ctx.now()
        )
        return {
            "text": data["briefing"]["text"]
            + "\n\nSuggested blocks · "
            + data["zone"]
            + "\n"
            + ("\n".join(schedule) or "Add priorities or routines to build a schedule.")
        }
    if action == "evening":
        if v.get("next"):
            save(
                ctx,
                __name__,
                "task",
                (today + timedelta(days=1)).isoformat(),
                {"label": text(v["next"]), "minutes": 30},
            )
        rows = ctx.store.records("planning")
        wins = [
            r["label"]
            for r in rows
            if r["kind"] == "complete" and r["day"] == str(today)
        ]
        future = [
            r["label"]
            for r in rows
            if r["day"] == str(today + timedelta(days=1)) and r["kind"] == "task"
        ]
        return {
            "text": "Wins: "
            + ("; ".join(wins) or "None logged yet")
            + "\n"
            + ctx.snapshot()["planner"].get("message", "Planner unavailable.")
            + "\nTomorrow: "
            + ("; ".join(future) or "No priorities yet")
        }
    if action == "preference":
        save(ctx, __name__, action, str(today), {"level": text(v["level"])})
        return
    body = {"label": text(v["label"])}
    if action in ("task", "routine"):
        body["minutes"] = int(number(v["minutes"], 780, 1))
    if action == "routine":
        body["repeat"] = text(v["repeat"])
    save(ctx, __name__, action, v.get("date") or str(today), body)


def report(rows, today):
    wins = [
        r
        for r in rows
        if r["kind"] == "complete"
        and 0 <= (today - date.fromisoformat(r["day"])).days < 7
    ]
    active = len({r["day"] for r in wins})
    message = {
        "Gentle": "Start with a small win.",
        "Direct": "Pick one priority for the next open slot.",
        "Firm": "The calendar is not going to do it for you. Pick one task and start.",
    }
    return (
        f"{len(wins)} accomplishments across {active} days this week.\n"
        + message.get(latest(rows, "preference").get("level"), message["Direct"])
    )
