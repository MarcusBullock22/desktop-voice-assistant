"""Short, opt-in fallback recordings for browsers without speech recognition."""

import os
from threading import Lock
from time import monotonic

from flask import abort, request
from openai import OpenAIError


def transcribe(data, extension):
    from openai import OpenAI

    with OpenAI(timeout=30, max_retries=0) as client:
        return client.audio.transcriptions.create(
            model="gpt-4o-mini-transcribe", file=("recording." + extension, data)
        ).text


def register_audio(app):
    lock = Lock()
    last = float("-inf")

    @app.post("/api/transcribe")
    def recording():
        nonlocal last
        if not os.getenv("OPENAI_API_KEY"):
            abort(503)
        extension = {"audio/mp4": "mp4", "audio/webm": "webm"}.get(request.mimetype)
        if not extension:
            abort(415)
        data = request.get_data()
        if not data or len(data) > 2000000:
            abort(400)
        if not lock.acquire(False):
            abort(429)
        try:
            if monotonic() - last < 5:
                abort(429)
            app.extensions["mai"].reserve("audio")
            last = monotonic()
            try:
                return {"text": transcribe(data, extension)}
            except (OpenAIError, ValueError, OSError):
                abort(502)
        finally:
            lock.release()
