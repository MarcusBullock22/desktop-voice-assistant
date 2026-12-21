"""Separate write capability from the read-only planner integration."""

import os
import re
from contextlib import closing
from datetime import datetime

import turso_serverless
from flask import abort, request

from . import store
from .estimate import estimate


def enabled():
    return bool(
        os.getenv("MAI_DAYBOOK_WRITE_TOKEN")
        and re.fullmatch(
            r"(?:libsql|https|turso)://[A-Za-z0-9.-]+\.turso\.(?:io|tech)/?",
            os.getenv("TURSO_DATABASE_URL", ""),
        )
    )


def register(app, zone, invalidate, foods):
    @app.post("/api/meals/estimate")
    def preview():
        text = (
            request.json.get("description") if isinstance(request.json, dict) else None
        )
        if not isinstance(text, str) or not 0 < len(text.strip()) <= 500:
            abort(400)
        platform = app.extensions["mai"]
        custom = dict(foods)
        if "health" in platform.plugins:
            custom.update(
                platform.plugins["health"].favorites(platform.store.records("health"))
            )
        return {
            **estimate(text, custom),
            "day": datetime.now(zone).date().isoformat(),
            "enabled": enabled(),
        }

    @app.post("/api/meals/save")
    @app.post("/api/meals/goal")
    def save():
        data = request.json
        if not enabled():
            abort(503)
        if not isinstance(data, dict) or data.get("confirmed") is not True:
            abort(400)
        value = data.get("calories")
        if type(value) is not int or not 1 <= value <= 50000:
            abort(400)
        day = datetime.now(zone).date().isoformat()
        is_goal = request.path.endswith("/goal")
        if not is_goal:
            if data.get("day") != day:
                abort(409)
            if not isinstance(data.get("id"), str) or not re.fullmatch(
                "[0-9a-f]{32}", data["id"]
            ):
                abort(400)
            for field in ("memo", "description"):
                if (
                    not isinstance(data.get(field, ""), str)
                    or len(data.get(field, "")) > 500
                ):
                    abort(400)
            if not data.get("description", "").strip():
                abort(400)
        try:
            with closing(
                turso_serverless.connect(
                    os.environ["TURSO_DATABASE_URL"],
                    auth_token=os.environ["MAI_DAYBOOK_WRITE_TOKEN"],
                    isolation_level=None,
                )
            ) as db:
                if is_goal:
                    store.goal(db, value)
                    result = {"goal": value}
                else:
                    result = store.append(db, day, data)
        except ValueError:
            abort(409)
        except (turso_serverless.Error, OSError, RuntimeError):
            abort(502)
        invalidate()
        return result
