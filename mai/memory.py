"""Bounded opt-in history for a single paired household workspace."""

import sqlite3
from contextlib import closing
from pathlib import Path

from .platform.search import ranked, vectors


class Memory:
    def __init__(self, path):
        self.path = Path(path)

    def connect(self):
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        db = sqlite3.connect(self.path)
        db.execute(
            "CREATE TABLE IF NOT EXISTS turns(id INTEGER PRIMARY KEY, question TEXT, reply TEXT)"
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS preferences(id INTEGER PRIMARY KEY, note TEXT)"
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS archive(id INTEGER PRIMARY KEY,question TEXT, reply TEXT)"
        )
        return db

    def context(self, question):
        with closing(self.connect()) as db:
            messages = []
            note = db.execute("SELECT note FROM preferences WHERE id=1").fetchone()
            if note and note[0]:
                messages.append(
                    {"role": "user", "content": "My preferences: " + note[0]}
                )
            for q, a in db.execute("SELECT question,reply FROM turns ORDER BY id"):
                messages.extend(
                    [
                        {"role": "user", "content": q},
                        {"role": "assistant", "content": a},
                    ]
                )
            return [*messages, {"role": "user", "content": question}]

    def remember(self, q, a, archive=False):
        with closing(self.connect()) as db, db:
            if archive:
                db.execute("INSERT INTO archive(question,reply) VALUES(?,?)", (q, a))
                db.execute(
                    "DELETE FROM archive WHERE id NOT IN (SELECT id FROM archive ORDER BY id DESC LIMIT 100)"
                )
            db.execute("INSERT INTO turns(question,reply) VALUES(?,?)", (q, a))
            db.execute(
                "DELETE FROM turns WHERE id NOT IN (SELECT id FROM turns ORDER BY id DESC LIMIT 4)"
            )

    def update(self, note, clear):
        with closing(self.connect()) as db, db:
            if clear:
                db.execute("DELETE FROM turns")
                db.execute("DELETE FROM preferences")
                db.execute("DELETE FROM archive")
                vectors.cache_clear()
            else:
                db.execute("INSERT OR REPLACE INTO preferences VALUES(1,?)", (note,))

    def search(self, term):
        """Local results are never appended to the OpenAI prompt automatically."""
        with closing(self.connect()) as db:
            rows = db.execute(
                "SELECT question,reply FROM archive ORDER BY id DESC LIMIT 100"
            ).fetchall()
        return [{"question": q, "answer": a} for q, a in ranked(rows, term)]
