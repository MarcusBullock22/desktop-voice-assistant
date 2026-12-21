"""Atomic writes compatible with Daybook's revision and backup model."""

from contextlib import contextmanager
from uuid import uuid4


@contextmanager
def transaction(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        db.execute("UPDATE settings SET value=? WHERE name='revision'", (uuid4().hex,))
        db.execute("COMMIT")
    except BaseException:
        db.execute("ROLLBACK")
        raise


def goal(db, value):
    with transaction(db):
        db.execute(
            "INSERT OR REPLACE INTO goals(name,value) VALUES ('Calories',?)", (value,)
        )


def append(db, day, entry):
    # Use Daybook's additional fields for retry receipts. They follow day deletion.
    receipt = "mai-meal-" + entry["id"]
    amount = entry["calories"]
    with transaction(db):
        previous = db.execute(
            "SELECT value FROM additional_fields WHERE day=? AND field=?",
            (day, receipt),
        ).fetchone()
        if previous:
            if previous[0] != str(amount):
                raise ValueError("Conflicting retry")
        else:
            db.execute(
                """INSERT INTO daily_logs(day,calories) VALUES(?,?)
               ON CONFLICT(day) DO UPDATE SET calories=COALESCE(daily_logs.calories,0)+excluded.calories""",
                (day, amount),
            )
            note = f"Meal · {entry['description']} · {amount} kcal"
            if entry.get("memo"):
                note += " · " + entry["memo"]
            db.execute("INSERT INTO milestones(day,note) VALUES(?,?)", (day, note))
            db.execute(
                "INSERT INTO additional_fields VALUES(?,?,?)",
                (day, receipt, str(amount)),
            )
        total = db.execute(
            "SELECT calories FROM daily_logs WHERE day=?", (day,)
        ).fetchone()[0]
        target = db.execute("SELECT value FROM goals WHERE name='Calories'").fetchone()
    return {
        "total": total,
        "goal": target[0] if target else None,
        "added": not bool(previous),
    }
