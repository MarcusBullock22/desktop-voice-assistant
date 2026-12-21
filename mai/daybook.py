"""Only daily totals and targets cross the Daybook boundary."""

import os
import re
from contextlib import closing

import turso_serverless


def summary(db, day):
    row = db.execute(
        """
        SELECT EXISTS(SELECT 1 FROM daily_logs WHERE day=?),
            (SELECT COALESCE(SUM(minutes),0) FROM workouts WHERE day=?),
            (SELECT COALESCE(SUM(hours),0) FROM study_sessions WHERE day=?),
            (SELECT value FROM goals WHERE name='Workout Minutes'),
            (SELECT value FROM goals WHERE name='Study Hours'),
            (SELECT calories FROM daily_logs WHERE day=?),
            (SELECT value FROM goals WHERE name='Calories')
        """,
        (day, day, day, day),
    ).fetchone()
    logged, work, study, work_goal, study_goal, calories, calorie_goal = row
    prompts = []
    if not logged:
        prompts.append("You haven't checked in today.")
    for actual, goal, unit in [
        (work, work_goal, "workout minutes"),
        (study, study_goal, "study hours"),
    ]:
        if goal and actual < goal:
            prompts.append(
                f"{goal - actual:.2f}".rstrip("0").rstrip(".") + f" {unit} remaining."
            )
    return {
        "status": "ready",
        "needsCheckIn": bool(prompts),
        "message": " ".join(prompts) or "You're caught up on your logged targets.",
        "work": work,
        "study": study,
        "calories": calories,
        "goal": calorie_goal,
    }


def read(day):
    url = os.getenv("TURSO_DATABASE_URL")
    token = os.getenv("TURSO_AUTH_TOKEN")
    if not (url or token):
        return {"status": "disconnected"}
    if not token or not re.fullmatch(
        r"(?:libsql|https|turso)://[A-Za-z0-9.-]+\.turso\.(?:io|tech)/?", url or ""
    ):
        return {"status": "unavailable"}
    try:
        with closing(
            turso_serverless.connect(url, auth_token=token, isolation_level=None)
        ) as db:
            return summary(db, day)
    except (turso_serverless.Error, OSError, ValueError, TypeError, RuntimeError):
        return {"status": "unavailable"}
