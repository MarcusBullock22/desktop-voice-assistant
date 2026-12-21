"""Versioned, single-user SQLite storage outside the checkout."""

import json
import sqlite3
from contextlib import closing, contextmanager
from uuid import uuid4


class Store:
    def __init__(self, folder):
        self.path = folder / "workspace.sqlite3"

    @contextmanager
    def db(self):
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path, timeout=8)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version > 1:
                raise RuntimeError("Upgrade Mai before opening a newer workspace")
            if version == 0:
                db.execute(
                    "CREATE TABLE records(id TEXT PRIMARY KEY,plugin TEXT,kind TEXT,day TEXT,body TEXT)"
                )
                db.execute("CREATE INDEX by_plugin ON records(plugin,kind,day)")
                db.execute(
                    "CREATE TABLE charges(month TEXT,service TEXT,cents INTEGER)"
                )
                db.execute("PRAGMA user_version=1")
            yield db

    def add(self, plugin, rows):
        with self.db() as db:
            before = db.total_changes
            for kind, day, body, key in rows:
                db.execute(
                    "INSERT OR IGNORE INTO records VALUES(?,?,?,?,?)",
                    (
                        key or uuid4().hex,
                        plugin,
                        kind,
                        day,
                        json.dumps(body, allow_nan=False),
                    ),
                )
            return db.total_changes - before

    def records(self, plugin):
        with self.db() as db:
            return [
                dict(id=i, kind=k, day=d, **json.loads(b))
                for i, k, d, b in db.execute(
                    "SELECT id,kind,day,body FROM records WHERE plugin=? ORDER BY day DESC,rowid DESC",
                    (plugin,),
                )
            ]

    def remove(self, plugin, key):
        with self.db() as db:
            db.execute("DELETE FROM records WHERE plugin=? AND id=?", (plugin, key))

    def usage(self, month):
        with self.db() as db:
            return db.execute(
                "SELECT COUNT(*),COALESCE(SUM(cents),0) FROM charges WHERE month=?",
                (month,),
            ).fetchone()

    def reserve(self, month, service, settings):
        cap = settings.get("monthly_cents")
        maximum = settings.get("monthly_calls", 100)
        cost = settings.get(service + "_cents", 0)
        if (
            type(maximum) != int
            or type(cost) != int
            or cost < 0
            or (cap is not None and (type(cap) != int or cost <= 0))
        ):
            return False
        with self.db() as db:
            count, spent = db.execute(
                "SELECT COUNT(*),COALESCE(SUM(cents),0) FROM charges WHERE month=?",
                (month,),
            ).fetchone()
            if count >= maximum or (cap is not None and spent + cost > cap):
                return False
            db.execute("INSERT INTO charges VALUES(?,?,?)", (month, service, cost))
            return True
