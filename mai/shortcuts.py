"""Read-only iPhone shortcut with a separate, revocable credential."""

import hmac
import os
from datetime import datetime

from flask import abort, request


def register(app, snapshot):
    @app.get("/shortcuts/briefing")
    def briefing():
        key = os.getenv("MAI_SHORTCUT_TOKEN", "")
        if len(key) < 32:
            abort(404)
        if not hmac.compare_digest(
            request.headers.get("Authorization", "").encode(),
            ("Bearer " + key).encode(),
        ):
            abort(401)
        data = snapshot()
        agenda = data["agenda"]
        now = datetime.fromisoformat(data["now"])
        parts = []
        if not agenda["configured"]:
            parts.append("No calendars linked.")
        else:
            if agenda["failed"]:
                parts.append("Calendar information is incomplete.")
            for event in agenda["events"]:
                start = datetime.fromisoformat(event["start"])
                if not event["allDay"] and start >= now:
                    parts.append(
                        f"Up next, {event['title']} on {start:%A at %I:%M %p}."
                    )
                    break
            else:
                parts.append("No upcoming timed meetings through tomorrow.")
        parts.append(data["planner"].get("message", "Daybook is unavailable."))
        return {"briefing": " ".join(parts)}
