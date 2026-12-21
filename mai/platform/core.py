"""Register trusted local modules. Untrusted input never selects a Python import."""

from datetime import datetime
from time import monotonic

from flask import abort, g, request

from .store import Store


class Platform:
    def __init__(self, app, folder, settings, zone):
        self.store = Store(folder)
        self.settings = settings
        self.zone = zone
        self.plugins = {}
        self.app = app
        app.extensions["mai"] = self
        app.add_url_rule("/api/modules", "modules", self.catalog)
        app.add_url_rule("/api/modules/<name>", "module", self.handle, methods=["POST"])
        app.before_request(self.begin)
        app.after_request(self.finish)

    def now(self):
        return datetime.now(self.zone)

    def begin(self):
        g.started = monotonic()

    def finish(self, response):
        if hasattr(g, "started"):
            ms = round(1000 * (monotonic() - g.started))
            response.headers["Server-Timing"] = f"app;dur={ms}"
            self.app.logger.info(
                '{"endpoint":"%s","status":%d,"ms":%d}',
                request.endpoint,
                response.status_code,
                ms,
            )
        return response

    def register(self, modules):
        for module in modules:
            name = module.__name__.split(".")[-1]
            if self.settings.get("modules", {}).get(name, True):
                self.plugins[name] = module

    def reserve(self, service):
        if not self.store.reserve(
            self.now().strftime("%Y-%m"), service, self.settings.get("budget", {})
        ):
            abort(402)

    def catalog(self):
        count, cents = self.store.usage(self.now().strftime("%Y-%m"))
        return {
            "modules": [
                {"name": name, "title": mod.TITLE, "forms": mod.FORMS}
                for name, mod in self.plugins.items()
            ],
            "calls": count,
            "reserved": cents,
        }

    def handle(self, name):
        module = self.plugins.get(name)
        if not module:
            abort(404)
        data = request.json
        if not isinstance(data, dict):
            abort(400)
        action = data.get("action", "report")
        if not isinstance(action, str):
            abort(400)
        today = self.now().date()
        try:
            if action == "remove":
                if not isinstance(data.get("id"), str):
                    abort(400)
                self.store.remove(name, data["id"])
            elif action != "report":
                if action not in module.FORMS:
                    abort(400)
                values = {k: v.strip() for k, v in data.items() if isinstance(v, str)}
                result = module.run(self, action, values, today)
                if result is not None:
                    return result
            rows = self.store.records(name)
            return {
                "text": module.report(rows, today),
                "records": [
                    module.display(r) if hasattr(module, "display") else r
                    for r in rows[:100]
                ],
            }
        except (KeyError, ValueError, OverflowError, ArithmeticError):
            return {"error": "Check required fields, amounts and dates."}, 400
