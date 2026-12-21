import sqlite3
from unittest import TestCase

from mai.meals.estimate import estimate
from mai.meals.store import append, goal


class Meals(TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:", isolation_level=None)
        self.addCleanup(self.db.close)
        self.db.executescript("""
        CREATE TABLE settings(name TEXT PRIMARY KEY,value TEXT);
        INSERT INTO settings VALUES ('revision','initial');
        CREATE TABLE daily_logs(day TEXT PRIMARY KEY,weight REAL,calories REAL);
        INSERT INTO daily_logs VALUES ('today',180,100);
        CREATE TABLE milestones(day,note);
        CREATE TABLE additional_fields(day,field,value,PRIMARY KEY(day,field));
        CREATE TABLE goals(name TEXT PRIMARY KEY,value REAL);
        """)
        self.entry = {
            "id": "a" * 32,
            "description": "Breakfast",
            "calories": 189,
            "memo": "Full",
        }

    def test_estimates(self):
        for text in [
            "For breakfast I had 2 eggs and a slice of bacon and a coffee",
            "Breakfast: two eggs, one strip of bacon, and a black coffee",
        ]:
            self.assertEqual(estimate(text)["calories"], 189)
        self.assertIsNone(estimate("two eggs with butter")["calories"])

    def test_save_retry(self):
        goal(self.db, 1900)
        first = append(self.db, "today", self.entry)
        self.assertEqual(first, {"total": 289, "goal": 1900, "added": True})
        self.assertFalse(append(self.db, "today", self.entry)["added"])
        self.assertEqual(
            self.db.execute("SELECT weight,calories FROM daily_logs").fetchone(),
            (180, 289),
        )
        self.assertEqual(len(self.db.execute("SELECT * FROM milestones").fetchall()), 1)
        self.assertNotEqual(
            self.db.execute("SELECT value FROM settings").fetchone()[0], "initial"
        )

    def test_failure_rolls_back(self):
        self.db.execute("DROP TABLE milestones")
        with self.assertRaises(sqlite3.Error):
            append(self.db, "today", self.entry)
        self.assertEqual(
            self.db.execute("SELECT calories FROM daily_logs").fetchone()[0], 100
        )

    def test_paired_routes(self):
        import os
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        from mai.server import create_app

        with (
            TemporaryDirectory() as directory,
            patch.dict(
                os.environ,
                TURSO_DATABASE_URL="libsql://test.turso.io",
                MAI_DAYBOOK_WRITE_TOKEN="test",
            ),
        ):
            path = directory + "/test.sqlite"
            target = sqlite3.connect(path)
            self.db.backup(target)
            target.close()
            client = create_app({}, "key").test_client()

            def post(route, **data):
                return client.post(route, json=data, headers={"X-Mai": "1"})

            self.assertEqual(post("/api/meals/save").status_code, 401)
            post("/pair", key="key")
            with patch(
                "mai.meals.routes.turso_serverless.connect",
                side_effect=lambda *a, **kw: sqlite3.connect(
                    path, isolation_level=None
                ),
            ):
                draft = post(
                    "/api/meals/estimate",
                    description="2 eggs and a slice of bacon and a coffee",
                ).json
                self.assertEqual(draft["calories"], 189)
                entry = dict(self.entry, day=draft["day"])
                self.assertEqual(post("/api/meals/save", **entry).status_code, 400)
                self.assertEqual(
                    post("/api/meals/goal", calories=1900, confirmed=True).status_code,
                    200,
                )
                for added in (True, False):
                    self.assertEqual(
                        post("/api/meals/save", confirmed=True, **entry).json,
                        {"added": added, "total": 189, "goal": 1900},
                    )

    def test_custom_portion(self):
        self.assertEqual(
            estimate("my sandwich and a coffee", {"my sandwich": 350})["calories"], 352
        )

    def test_multiple_meals_reset_at_day_boundary(self):
        goal(self.db, 1900)
        for idx, (amount, total) in enumerate([(189, 289), (510, 799), (700, 1499)]):
            entry = {**self.entry, "id": str(idx) * 32, "calories": amount}
            self.assertEqual(append(self.db, "today", entry)["total"], total)
            self.assertFalse(append(self.db, "today", entry)["added"])
        self.assertEqual(append(self.db, "tomorrow", self.entry)["total"], 189)
        self.assertEqual(
            self.db.execute(
                "SELECT COUNT(*) FROM milestones WHERE day='today'"
            ).fetchone()[0],
            3,
        )
