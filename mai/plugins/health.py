"""Local self-reports. No clinical interpretation or exercise calorie offsets."""

from datetime import date
from statistics import mean

from ..platform.fields import latest, number, save, text

TITLE = "Health"
FORMS = {
    "water": ["Log water", "ml|Milliliters|number"],
    "sleep": [
        "Log sleep and activity",
        "date|Day|date",
        "hours|Sleep hours|number",
        "active|Active minutes|number",
        "focus|Focused minutes|number",
    ],
    "weight": ["Log weight", "date|Day|date", "lb|Weight in lb|number"],
    "target": ["Set weight target", "lb|Goal in lb|number"],
    "favorite": [
        "Remember a meal",
        "name|Meal name",
        "kcal|Calories per serving|number",
    ],
    "weekly": ["Weekly report"],
}


def run(ctx, action, v, today):
    if action == "weekly":
        return {
            "text": report(ctx.store.records("health"), today)
            + "\n"
            + ctx.snapshot()["briefing"]["calories"]
        }
    day = v.get("date") or str(today)
    if date.fromisoformat(day) > today:
        raise ValueError
    if action == "water":
        body = {"ml": int(number(v["ml"], 20000, 1))}
    elif action == "sleep":
        body = {
            k: number(v[k], 24 if k == "hours" else 1440)
            for k in ("hours", "active", "focus")
        }
    elif action == "favorite":
        body = {
            "name": text(v["name"], 80).casefold(),
            "kcal": int(number(v["kcal"], 50000, 1)),
        }
    else:
        body = {"lb": number(v["lb"], 2000, 1)}
    save(ctx, __name__, action, day, body)


def favorites(rows):
    return {r["name"]: r["kcal"] for r in reversed(rows) if r["kind"] == "favorite"}


def report(rows, today):
    def days(kind, limit):
        return list(
            {
                r["day"]: r
                for r in reversed(rows)
                if r["kind"] == kind
                and 0 <= (today - date.fromisoformat(r["day"])).days < limit
            }.values()
        )

    water = [
        r
        for r in rows
        if r["kind"] == "water" and 0 <= (today - date.fromisoformat(r["day"])).days < 7
    ]
    lines = [
        f"Water today: {sum(r['ml'] for r in water if r['day'] == str(today)):,} ml · Last 7 days: {sum(r['ml'] for r in water):,} ml"
    ]
    sleep = days("sleep", 7)
    if sleep:
        average = mean(r["hours"] for r in sleep)
        lines.append(
            f"{len(sleep)} days logged · {average:.1f} h average sleep · {sum(r['active'] for r in sleep):g} active minutes"
        )
        for high in (True, False):
            group = [r for r in sleep if (r["hours"] >= average) == high]
            if group and len(group) < len(sleep):
                lines.append(
                    ("At/above" if high else "Below")
                    + f" average sleep ({len(group)} days): {mean(r['active'] for r in group):.0f} active and {mean(r['focus'] for r in group):.0f} focused min/day"
                )
    weights = days("weight", 28)
    target = latest(rows, "target").get("lb")
    if weights:
        recent = weights[-1]
        lines.append(f"Latest: {recent['lb']:g} lb")
        if len(weights) >= 3:
            span = (
                date.fromisoformat(recent["day"])
                - date.fromisoformat(weights[0]["day"])
            ).days
            if span >= 7:
                trend = (recent["lb"] - weights[0]["lb"]) * 7 / span
                lines.append(f"Observed change: {trend:+.2f} lb/week")
                if target and trend and (target - recent["lb"]) / trend > 0:
                    lines.append(
                        f"At that same pace: {(target - recent['lb']) / trend:.1f} weeks from last entry. Simple extrapolation only."
                    )
    return "\n".join(lines)
