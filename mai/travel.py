"""One explicitly requested traffic estimate, reused by the PC reminders."""

import json
import os
import time
from math import ceil
from threading import Lock
from urllib.request import Request, urlopen

from flask import abort, request


def driving_minutes(origin, destination):
    body = {
        "origin": {"address": origin},
        "destination": {"address": destination},
        "travelMode": "DRIVE",
        "routingPreference": "TRAFFIC_AWARE",
    }
    req = Request(
        "https://routes.googleapis.com/directions/v2:computeRoutes",
        data=json.dumps(body).encode(),
        headers={
            "Content-Type": "application/json",
            "X-Goog-Api-Key": os.environ["MAI_ROUTES_KEY"],
            "X-Goog-FieldMask": "routes.duration",
        },
    )
    with urlopen(req, timeout=8) as response:
        value = json.load(response)["routes"][0]["duration"]
    return max(1, ceil(float(value.removesuffix("s")) / 60))


class Travel:
    def __init__(self):
        self.lock = Lock()
        self.cache = None
        self.last = float("-inf")

    def apply(self, data):
        data["trafficEnabled"] = bool(os.getenv("MAI_ROUTES_KEY"))
        item = self.cache
        if (
            item
            and item["expires"] > time.monotonic()
            and item["start"] == data["briefing"].get("start")
            and item["destination"] == data["briefing"]["destination"]
        ):
            data["tripMinutes"] = item["minutes"]

    def register(self, app, today):
        @app.post("/api/traffic")
        def traffic():
            if not os.getenv("MAI_ROUTES_KEY"):
                abort(503)
            payload = request.json
            if not isinstance(payload, dict) or payload.get("confirmed") is not True:
                abort(400)
            origin = payload.get("origin")
            if not isinstance(origin, str) or not 0 < len(origin.strip()) <= 250:
                abort(400)
            with self.lock:
                snapshot = today()
                dest = snapshot["briefing"]["destination"]
                if not dest or dest != payload.get("destination"):
                    abort(409)
                if snapshot.get("tripMinutes") and self.cache["origin"] == origin:
                    return {"minutes": snapshot["tripMinutes"]}
                if time.monotonic() - self.last < 60:
                    abort(429)
                app.extensions["mai"].reserve("route")
                self.last = time.monotonic()
                try:
                    minutes = driving_minutes(origin, dest)
                except (
                    OSError,
                    ValueError,
                    KeyError,
                    IndexError,
                    TypeError,
                    AttributeError,
                    OverflowError,
                ):
                    abort(502)
                self.cache = {
                    "origin": origin,
                    "destination": dest,
                    "start": snapshot["briefing"]["start"],
                    "minutes": minutes,
                    "expires": time.monotonic() + 900,
                }
                return {"minutes": minutes}
