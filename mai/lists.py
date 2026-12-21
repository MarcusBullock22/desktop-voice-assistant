"""Shared household checklist. Items are local and never included in AI prompts."""

import sqlite3
from contextlib import closing

from flask import abort, request


def register(app, folder):
    @app.post("/api/lists")
    def items():
        data = request.json
        if not isinstance(data, dict):
            abort(400)
        kind = data.get("kind")
        if kind not in ("shopping", "household"):
            abort(400)
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        with closing(sqlite3.connect(folder / "lists.sqlite3")) as db, db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS items(id INTEGER PRIMARY KEY AUTOINCREMENT,kind TEXT,label TEXT COLLATE NOCASE,UNIQUE(kind,label))"
            )
            if "add" in data:
                label = data["add"]
                if not isinstance(label, str) or not 0 < len(label.strip()) <= 160:
                    abort(400)
                db.execute(
                    "INSERT OR IGNORE INTO items(kind,label) VALUES(?,?)",
                    (kind, label.strip()),
                )
            elif "done" in data:
                if type(data["done"]) is not int:
                    abort(400)
                db.execute(
                    "DELETE FROM items WHERE id=? AND kind=?", (data["done"], kind)
                )
            return {
                "items": [
                    {"id": i, "label": label}
                    for i, label in db.execute(
                        "SELECT id,label FROM items WHERE kind=? ORDER BY id", (kind,)
                    )
                ]
            }
