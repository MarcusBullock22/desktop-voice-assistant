"""Opt-in reminders run in the PC service and reuse the browser's snapshot."""

import logging
import os
import subprocess
from datetime import datetime
from pathlib import Path
from threading import Thread
from time import sleep

from .briefing import in_person


def due(snapshot, config):
    now = datetime.fromisoformat(snapshot["now"])
    hour = config.get("daybook_hour")
    if (
        hour is not None
        and now.hour >= hour
        and snapshot["planner"].get("needsCheckIn")
    ):
        yield ("daybook", now.date()), "Time for your Daybook check-in."
    for event in snapshot["agenda"]["events"]:
        if event["allDay"]:
            continue
        start = datetime.fromisoformat(event["start"])
        minutes = (start - now).total_seconds() / 60
        if minutes <= 0:
            continue
        key = (event["calendar"], event["start"], event["title"])
        when = start.strftime("%I:%M %p").lstrip("0")
        lead = config.get("departure_minutes", 0)
        location = event["location"].strip().lower()
        physical = in_person(location)
        meeting = config.get("meeting_minutes", 0)
        if minutes <= meeting:
            yield ("meeting", key), f"Upcoming meeting at {when}."
        elif physical and minutes <= lead:
            yield ("departure", key), f"Check your route for the {when} meeting."


def notify(message):
    if os.name != "nt":
        print("Mai:", message, flush=True)
        return
    script = Path(__file__).with_name("notify.ps1")
    subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-File",
            str(script),
            message,
        ],
        check=True,
        timeout=20,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


def start(snapshot, config, platform=None):
    if config.get("enabled") is not True:
        return
    for field, maximum in [
        ("meeting_minutes", 180),
        ("departure_minutes", 240),
        ("daybook_hour", 23),
    ]:
        value = config.get(field, 0)
        if type(value) is not int or not 0 <= value <= maximum:
            raise ValueError(f"Invalid reminder setting: {field}")

    def worker():
        seen = set()
        while True:
            try:
                current = dict(due(snapshot(), config))
                if platform is not None:
                    from .platform.schedule import alerts

                    current.update(alerts(platform, platform.now()))
                for key, message in current.items():
                    if key not in seen:
                        seen.add(key)
                        notify(message)
                seen.intersection_update(current)
            except (OSError, subprocess.SubprocessError, ValueError):
                logging.getLogger(__name__).warning(
                    "Mai could not refresh or display a reminder."
                )
            sleep(60)

    Thread(target=worker, name="mai-reminders", daemon=True).start()
