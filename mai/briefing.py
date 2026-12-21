"""Generate the same local briefing for the paired browser and Siri."""

from datetime import datetime, timedelta


def calorie_summary(planner):
    if planner.get("status") != "ready":
        return "I can't read your calorie log right now."
    total = planner.get("calories")
    goal = planner.get("goal")
    result = (
        "No calories logged today."
        if total is None
        else f"You've logged {total:,.0f} calories today."
    )
    if goal:
        left = goal - (total or 0)
        result += f" {abs(left):,.0f} calories {'remaining' if left >= 0 else 'over your goal'}."
    return result


def in_person(location):
    return bool(location.strip()) and not location.strip().lower().startswith(
        (
            "http",
            "zoom",
            "teams",
            "online",
            "virtual",
            "microsoft teams",
            "google meet",
            "webex",
        )
    )


def build(data, lead=0):
    now = datetime.fromisoformat(data["now"])
    agenda = data["agenda"]
    planner = data["planner"]
    greeting = (
        "morning" if now.hour < 12 else "afternoon" if now.hour < 18 else "evening"
    )
    parts = [f"Good {greeting}."]
    location = ""
    event_start = None
    if not agenda.get("configured"):
        parts.append("No calendars linked.")
    else:
        if agenda.get("failed"):
            parts.append("Some calendars are unavailable.")
        events = [
            (datetime.fromisoformat(e["start"]), e)
            for e in agenda["events"]
            if not e["allDay"]
        ]
        remaining = [
            (start, e)
            for start, e in events
            if start >= now and start.date() == now.date()
        ]
        count = len(remaining)
        parts.append(f"{count} timed {'event' if count == 1 else 'events'} left today.")
        for start, event in remaining[:3]:
            when = start.strftime("%I:%M %p").lstrip("0")
            parts.append(f"{event['title']} at {when}.")
        if remaining:
            start, event = remaining[0]
            if in_person(event.get("location", "")):
                location = event["location"]
                event_start = event["start"]
                if data.get("tripMinutes"):
                    lead = data["tripMinutes"] + 10
                    parts.append(
                        f"The last traffic estimate was {data['tripMinutes']} minutes plus ten minutes to spare."
                    )
                if type(lead) is int and 0 < lead <= 1440:
                    departure = start - timedelta(minutes=lead)
                    when = departure.strftime("%I:%M %p").lstrip("0")
                    parts.append(
                        f"Your {lead}-minute buffer puts departure at {when}."
                        if departure > now
                        else "Your departure reminder is due."
                    )
                parts.append("Say navigate to my next meeting to prepare directions.")
    if planner.get("message"):
        parts.append(planner["message"])
    if planner.get("status") == "ready":
        parts.append(calorie_summary(planner))
    return {
        "start": event_start,
        "text": " ".join(parts),
        "destination": location,
        "calories": calorie_summary(planner),
    }
