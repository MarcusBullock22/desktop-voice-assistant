"""Private, single-user HTTP boundary for the desktop and phone clients."""

import hmac
import os
import secrets
import time
from datetime import datetime
from pathlib import Path
from threading import Lock
from zoneinfo import ZoneInfo

from flask import Flask, abort, request, session
from openai import OpenAIError
from werkzeug.exceptions import HTTPException

from voice.responses import generate_gpt_response

from . import agenda, audio, briefing, daybook, desktop, lists, reminders, shortcuts
from .meals import routes as meals
from .memory import Memory
from .platform import grocery
from .platform.core import Platform
from .platform.providers import local_answer
from .plugins import engineering, family, finance, health, planning
from .travel import Travel


def answer(question, tone="warm"):
    from openai import OpenAI

    with OpenAI(timeout=30, max_retries=0) as client:
        return generate_gpt_response(question, client, tone)


def create_app(settings, key):
    app = Flask(__name__, static_url_path="/assets")
    zone = ZoneInfo(settings.get("timezone", "America/New_York"))
    app.config.update(
        MAX_CONTENT_LENGTH=2000000,
        SECRET_KEY=secrets.token_bytes(32),
        SESSION_COOKIE_SAMESITE="Strict",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SECURE=bool(settings.get("private_host")),
        TRUSTED_HOSTS=["localhost", "127.0.0.1"]
        + ([settings["private_host"]] if settings.get("private_host") else []),
    )
    memory = Memory(
        settings.get("memory_path", Path.home() / ".mai" / "memory.sqlite3")
    )
    platform = Platform(app, memory.path.parent, settings, zone)
    platform.register([planning, health, finance, engineering, family])
    travel = Travel()
    cache = {}
    lock = Lock()
    asking = Lock()
    last_call = float("-inf")

    @app.after_request
    def headers(r):
        if request.endpoint == "static" and request.path.endswith((".js", ".mjs")):
            r.mimetype = "text/javascript"
        r.headers.update(
            {
                "Cache-Control": "no-store",
                "Referrer-Policy": "no-referrer",
                "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'",
                "X-Content-Type-Options": "nosniff",
            }
        )
        return r

    @app.before_request
    def guard():
        if request.method == "POST" and (
            (request.path != "/api/transcribe" and not request.is_json)
            or request.headers.get("X-Mai") != "1"
        ):
            abort(403)
        if (
            request.path.startswith("/api/")
            and not session.get("paired")
            and not grocery.allowed()
        ):
            abort(401)

    @app.errorhandler(500)
    def failed(_):
        return {"error": "Unavailable"}, 500

    @app.get("/")
    def home():
        return app.send_static_file("index.html")

    @app.post("/pair")
    def pair():
        if not isinstance(request.json, dict):
            abort(400)
        supplied = request.json.get("key", "")
        if not isinstance(supplied, str) or not hmac.compare_digest(
            supplied.encode(), key.encode()
        ):
            abort(401)
        session.clear()
        session["paired"] = True
        return {"ok": True}

    @app.post("/api/lock")
    def logout():
        session.clear()
        return {"ok": True}

    @app.get("/api/today")
    def today():
        now = datetime.now(zone)
        with lock:
            if cache.get("day") != now.date() or time.monotonic() >= cache.get(
                "expires", 0
            ):
                cache.update(
                    day=now.date(),
                    agenda=agenda.agenda(settings.get("calendars", {}), now),
                    planner=daybook.read(now.date().isoformat()),
                    expires=time.monotonic() + 300,
                )
            data = {
                "agenda": cache["agenda"],
                "planner": cache["planner"],
                "zone": str(zone),
                "mealWrites": meals.enabled(),
                "ai": bool(os.getenv("OPENAI_API_KEY") or os.getenv("MAI_LOCAL_MODEL")),
                "localAI": bool(os.getenv("MAI_LOCAL_MODEL")),
                "cloudAudio": bool(os.getenv("OPENAI_API_KEY")),
                "now": now.isoformat(),
            }

            data["briefing"] = briefing.build(
                data, settings.get("reminders", {}).get("departure_minutes", 0)
            )
            travel.apply(data)
            if data.get("tripMinutes"):
                data["briefing"] = briefing.build(data)
            return data

    @app.post("/api/memory")
    def edit_memory():
        data = request.json
        if not isinstance(data, dict):
            abort(400)
        note = data.get("note")
        clear = data.get("clear") is True
        if not clear and (not isinstance(note, str) or len(note) > 500):
            abort(400)
        if not asking.acquire(False):
            abort(429)
        try:
            memory.update(note, clear)
            return {"ok": True}
        finally:
            asking.release()

    @app.post("/api/memory/search")
    def search():
        term = request.json.get("term") if isinstance(request.json, dict) else None
        if not isinstance(term, str) or len(term) > 100:
            abort(400)
        return {"results": memory.search(term.strip())}

    @app.post("/api/ask")
    def ask():
        nonlocal last_call
        if not isinstance(request.json, dict):
            abort(400)
        q = request.json.get("question")
        if not isinstance(q, str) or not 0 < len(q.strip()) <= 2000:
            abort(400)
        if not os.getenv("OPENAI_API_KEY") and not os.getenv("MAI_LOCAL_MODEL"):
            abort(503)
        if not asking.acquire(False):
            abort(429)
        try:
            if time.monotonic() - last_call < 5:
                abort(429)
            last_call = time.monotonic()
            use_memory = request.json.get("memory") is True
            question = q.strip()
            prompt = memory.context(question) if use_memory else question
            if os.getenv("MAI_LOCAL_MODEL"):
                reply = local_answer(prompt)
            else:
                platform.reserve("answer")
                reply = answer(prompt, "mai")
            if use_memory and reply:
                memory.remember(
                    question, reply, archive=request.json.get("archive") is True
                )
            return {"answer": reply}
        except HTTPException:
            raise
        except (OpenAIError, ValueError, OSError):
            abort(502)
        finally:
            asking.release()

    def invalidate():
        with lock:
            cache.clear()

    meals.register(app, zone, invalidate, settings.get("foods", {}))
    desktop.register(app, settings)
    platform.snapshot = today
    travel.register(app, today)
    lists.register(app, memory.path.parent)
    grocery.register(app)
    audio.register_audio(app)
    shortcuts.register(app, today)
    reminders.start(today, settings.get("reminders", {}), platform)
    return app
