"""Allow only built-in Windows utilities on the paired loopback client."""

import os
import subprocess
from pathlib import Path

from flask import abort, request

APPS = {"calculator": "calc.exe", "notepad": "notepad.exe"}


def register(app, settings):
    @app.post("/api/desktop")
    def launch():
        if (
            os.name != "nt"
            or settings.get("desktop_controls") is not True
            or request.host.split(":")[0] not in ("localhost", "127.0.0.1")
            or settings.get("private_host")
        ):
            abort(403)
        data = request.json
        if not isinstance(data, dict) or data.get("confirmed") is not True:
            abort(400)
        name = data.get("app")
        if not isinstance(name, str) or name not in APPS:
            abort(400)
        subprocess.Popen(
            [str(Path(os.environ["SystemRoot"]) / "System32" / APPS[name])]
        )
        return {"ok": True}
