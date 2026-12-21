import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from unittest import TestCase

from mai.plugins.planning import blocks
from mai.server import create_app


class ModuleTests(TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.app = create_app({"memory_path": Path(temp.name) / "test.db"}, "test")
        self.client = self.app.test_client()
        self.headers = {"X-Mai": "1"}
        self.client.post("/pair", json={"key": "test"}, headers=self.headers)
        self.today = self.app.extensions["mai"].now().date()

    def call(self, module, action, **data):
        result = self.client.post(
            "/api/modules/" + module,
            json={"action": action, **data},
            headers=self.headers,
        )
        self.assertEqual(result.status_code, 200, result.data)
        return result.json

    def test_blocks(self):
        now = datetime.fromisoformat("2026-12-21T07:30:00-05:00")
        tasks = [{"kind": "task", "label": "Exam", "day": "2026-12-21", "minutes": 60}]
        meetings = [
            {
                "allDay": False,
                "start": "2026-12-21T08:30:00-05:00",
                "end": "2026-12-21T09:30:00-05:00",
            }
        ]
        self.assertIn("09:30", blocks(tasks, meetings, now)[0])

    def test_health(self):
        self.call("health", "favorite", name="my usual breakfast", kcal="422")
        response = self.client.post(
            "/api/meals/estimate",
            json={"description": "my usual breakfast"},
            headers=self.headers,
        )
        self.assertEqual(response.json["calories"], 422)
        self.call("health", "water", ml="250")
        self.call("health", "target", lb="170")
        for i in (14, 7, 0):
            day = str(self.today - timedelta(days=i))
            result = self.call("health", "weight", date=day, lb=str(200 + i / 7))
        self.assertIn("30.0 weeks", result["text"])
        self.assertIn("250 ml", result["text"])

    def test_csv(self):
        import base64

        raw = f"date,description,amount,category\n{self.today},A,-2.55,Food\n{self.today},A,-2.55,Food\n{self.today},Income,10.00,Pay\n"
        encoded = base64.b64encode(raw.encode()).decode()
        self.assertIn("3 new", self.call("finance", "preview", file=encoded)["text"])
        self.assertEqual(self.call("finance", "report")["records"], [])
        self.assertIn("Net $4.90", self.call("finance", "import", file=encoded)["text"])
        self.assertIn("Skipped 3", self.call("finance", "import", file=encoded)["text"])
        bad = base64.b64encode((raw + "broken\n").encode()).decode()
        self.assertIn("No rows saved", self.call("finance", "import", file=bad)["text"])
        self.assertEqual(len(self.call("finance", "report")["records"]), 3)

    def test_engineering(self):
        import base64

        for lang in ("SQL", "Python", "Go", "C#"):
            data = self.call(
                "engineering",
                "code",
                language=lang,
                task="Check performance",
                snippet="example",
            )
            self.assertIn(lang, data["prompt"])
        result = self.call(
            "engineering",
            "document",
            file=base64.b64encode(b"Pipeline latency was 120ms").decode(),
            query="What was latency?",
        )
        self.assertIn("120ms", result["prompt"])
        result = self.call(
            "engineering",
            "study",
            label="Practice",
            date=str(self.today + timedelta(days=9)),
            topics="A,B,C",
        )
        self.assertEqual(len(result["records"]), 3)

    def test_family(self):
        result = self.call(
            "family",
            "trip",
            label="Beach",
            date=str(self.today),
            notes="Drive",
            packing="Towels,Hat",
        )
        self.assertEqual(len(result["records"]), 3)
        self.assertEqual(
            len(self.call("family", "packed", item="Beach · Hat")["records"]), 2
        )

    def test_grocery_access(self):
        import os
        from unittest.mock import patch

        with patch.dict(os.environ, MAI_GROCERY_TOKEN="a" * 40):
            guest = self.app.test_client()
            self.assertEqual(
                guest.post(
                    "/grocery-pair", json={"key": "a" * 40}, headers=self.headers
                ).status_code,
                200,
            )
            for kind, code in [("shopping", 200), ("household", 401)]:
                self.assertEqual(
                    guest.post(
                        "/api/lists",
                        json={"kind": kind, "add": "Milk"},
                        headers=self.headers,
                    ).status_code,
                    code,
                )
            self.assertEqual(guest.get("/api/today").status_code, 401)
            self.assertEqual(guest.get("/api/modules").status_code, 401)
