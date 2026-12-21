"""Read-only iPhone shortcut with a separate, revocable credential."""

import hmac
import os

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
        return {"briefing": snapshot()["briefing"]["text"]}
