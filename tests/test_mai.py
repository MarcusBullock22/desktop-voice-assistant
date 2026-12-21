import os
import sqlite3
from datetime import datetime
from unittest import TestCase
from unittest.mock import patch
from zoneinfo import ZoneInfo

from mai.agenda import agenda
from mai.daybook import summary
from mai.server import create_app

SAMPLE = b"""BEGIN:VCALENDAR
VERSION:2.0
BEGIN:VEVENT
UID:test
DTSTART:20260105T160000Z
DTEND:20260105T163000Z
RRULE:FREQ=DAILY;COUNT=3
SUMMARY:Planning
LOCATION:1 Main St
END:VEVENT
END:VCALENDAR"""


class BriefingTests(TestCase):
    def test_recurring_calendar_and_duplicate_invites(self):
        now = datetime(2026, 1, 5, 9, tzinfo=ZoneInfo("America/New_York"))
        with patch(
            "mai.agenda.read_source",
            side_effect=[SAMPLE, SAMPLE, ValueError("private")],
        ):
            result = agenda({"Home": "a", "Work": "b", "Other": "c"}, now)
        self.assertEqual(len(result["events"]), 2)
        self.assertEqual(result["failed"], ["Other"])
        self.assertIn("T11:00", result["events"][0]["start"])

    def test_planner_read_only(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript("""
          CREATE TABLE daily_logs(day,calories);
          CREATE TABLE workouts(day,minutes);
          CREATE TABLE study_sessions(day,hours);
          CREATE TABLE goals(name,value);
          INSERT INTO goals VALUES ('Calories',1900);
          INSERT INTO goals VALUES ('Workout Minutes',30),('Study Hours',1);
          INSERT INTO daily_logs(day) VALUES ('2026-01-05');
          INSERT INTO workouts VALUES ('2026-01-05',15),('2026-01-05',5);
          INSERT INTO study_sessions VALUES ('2026-01-05',1);
          PRAGMA query_only=1;
        """)
        self.assertEqual(
            summary(db, "2026-01-05")["message"], "10 workout minutes remaining."
        )
        self.assertEqual(summary(db, "2026-01-05")["goal"], 1900)
        self.assertIn("checked in", summary(db, "2026-01-06")["message"])


class ServerTests(TestCase):
    def setUp(self):
        self.c = create_app({}, "secret").test_client()
        self.headers = {"X-Mai": "1"}

    def post(self, path, **data):
        return self.c.post(path, json=data, headers=self.headers)

    def test_pairing_and_logout(self):
        self.assertEqual(self.c.get("/api/today").status_code, 401)
        self.assertEqual(self.c.post("/pair", json={"key": "secret"}).status_code, 403)
        self.assertEqual(self.post("/pair", key="bad").status_code, 401)
        self.assertEqual(self.post("/pair", key="secret").status_code, 200)
        self.post("/api/lock")
        self.assertEqual(self.c.get("/api/today").status_code, 401)

    @patch("mai.server.daybook.read", return_value={"status": "disconnected"})
    @patch("mai.server.agenda.agenda", return_value={})
    def test_cache(self, calendar, book):
        self.post("/pair", key="secret")
        for _ in range(3):
            self.assertEqual(self.c.get("/api/today").status_code, 200)
        calendar.assert_called_once()
        book.assert_called_once()

    @patch.dict(os.environ, {"OPENAI_API_KEY": "fake"})
    @patch("mai.server.answer", return_value="ok")
    def test_question_only(self, ask):
        self.post("/pair", key="secret")
        self.assertEqual(
            self.post("/api/ask", question="Hello", planner="private").json,
            {"answer": "ok"},
        )
        self.assertEqual(self.post("/api/ask", question="Hello").status_code, 429)
        ask.assert_called_once_with("Hello", "warm")

    @patch.dict(os.environ, {"OPENAI_API_KEY": "fake"})
    @patch("mai.audio.transcribe", return_value="Hi")
    def test_audio_is_private_and_throttled(self, transcribe):
        def record():
            return self.c.post(
                "/api/transcribe",
                data=b"fake",
                content_type="audio/mp4",
                headers=self.headers,
            )

        self.assertEqual(record().status_code, 401)
        self.post("/pair", key="secret")
        self.assertEqual(record().json, {"text": "Hi"})
        self.assertEqual(record().status_code, 429)
        transcribe.assert_called_once_with(b"fake", "mp4")
