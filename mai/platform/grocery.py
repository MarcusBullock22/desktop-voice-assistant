"""A separate session capability permits shared groceries only."""

import hmac
import os

from flask import abort, request, session


def register(app):
    @app.get("/groceries")
    def groceries():
        return app.send_static_file("groceries.html")

    @app.post("/grocery-pair")
    def grocery_pair():
        token = os.getenv("MAI_GROCERY_TOKEN", "")
        if len(token) < 32:
            abort(404)
        supplied = request.json.get("key") if isinstance(request.json, dict) else None
        if not isinstance(supplied, str) or not hmac.compare_digest(
            supplied.encode(), token.encode()
        ):
            abort(401)
        session.clear()
        session["grocery"] = True
        return {"ok": True}


def allowed():
    if not session.get("grocery"):
        return False
    if request.endpoint == "logout":
        return True
    return (
        request.endpoint == "items"
        and request.is_json
        and isinstance(request.json, dict)
        and request.json.get("kind") == "shopping"
    )
