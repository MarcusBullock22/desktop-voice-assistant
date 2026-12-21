from unittest import TestCase

from mai.briefing import build


class BriefingTests(TestCase):
    def test_day_boundary_and_total(self):
        event = {
            "allDay": False,
            "title": "Planning",
            "location": "Office",
            "start": "2026-12-21T09:00:00-05:00",
        }
        data = {
            "now": "2026-12-21T08:00:00-05:00",
            "planner": {"status": "ready", "calories": 799, "goal": 1900},
            "agenda": {
                "configured": True,
                "events": [event, {**event, "start": "2026-12-22T09:00:00-05:00"}],
            },
        }
        summary = build(data, 30)
        for phrase in ["1 timed event", "8:30 AM", "1,101 calories remaining"]:
            self.assertIn(phrase, summary["text"])
        self.assertEqual(summary["destination"], "Office")
        event["location"] = "https://meeting.example"
        self.assertFalse(build(data, 30)["destination"])

    def test_paired_lists_and_route_cache(self):
        import os
        from datetime import timedelta
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        from mai.server import create_app

        def fixture(_, now):
            start = now.replace(hour=23, minute=59, second=59, microsecond=999999)
            return {
                "configured": True,
                "failed": [],
                "events": [
                    {
                        "title": "Review",
                        "location": "Office",
                        "allDay": False,
                        "start": start.isoformat(),
                        "end": (start + timedelta(hours=1)).isoformat(),
                    }
                ],
            }

        with (
            TemporaryDirectory() as folder,
            patch.dict(os.environ, MAI_ROUTES_KEY="mock"),
            patch("mai.server.agenda.agenda", fixture),
            patch("mai.server.daybook.read", return_value={}),
            patch("mai.travel.driving_minutes", return_value=40) as lookup,
        ):
            c = create_app(
                {"memory_path": Path(folder) / "private.sqlite"}, "secret"
            ).test_client()

            def post(path, **data):
                return c.post(path, json=data, headers={"X-Mai": "1"})

            self.assertEqual(post("/api/lists", kind="shopping").status_code, 401)
            post("/pair", key="secret")
            self.assertEqual(
                post("/api/desktop", app="notepad", confirmed=True).status_code, 403
            )
            for label in ["Eggs", "eggs"]:
                items = post("/api/lists", kind="shopping", add=label).json["items"]
                self.assertEqual(len(items), 1)
            self.assertFalse(
                post("/api/lists", kind="shopping", done=items[0]["id"]).json["items"]
            )
            self.assertEqual(
                post("/api/traffic", origin="Home", destination="Office").status_code,
                400,
            )
            for _ in range(2):
                response = post(
                    "/api/traffic", origin="Home", destination="Office", confirmed=True
                )
                self.assertEqual(response.json["minutes"], 40)
            lookup.assert_called_once()
            self.assertIn("40 minutes", c.get("/api/today").json["briefing"]["text"])
