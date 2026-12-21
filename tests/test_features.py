from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from mai.memory import Memory


class MemoryTests(TestCase):
    def test_limit_restart_and_delete(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "memory.sqlite"
            store = Memory(path)
            store.update("Be brief", False)
            for i in range(6):
                store.remember(str(i), "answer")
            messages = Memory(path).context("new")
            self.assertEqual(len(messages), 10)
            self.assertEqual(messages[1]["content"], "2")
            self.assertIn("Be brief", messages[0]["content"])
            store.update(None, True)
            self.assertEqual(len(store.context("new")), 1)


class ReminderTests(TestCase):
    def test_lead_times(self):
        from mai.reminders import due

        config = {"meeting_minutes": 10, "departure_minutes": 30, "daybook_hour": 12}
        event = {
            "allDay": False,
            "calendar": "Home",
            "title": "Private",
            "location": "123 Main",
            "start": "2026-12-21T13:00:00-05:00",
        }
        data = {
            "now": "2026-12-21T12:30:00-05:00",
            "agenda": {"events": [event]},
            "planner": {"needsCheckIn": True},
        }
        self.assertEqual([k[0] for k, v in due(data, config)], ["daybook", "departure"])
        event["location"] = "https://example.org"
        self.assertEqual(len(list(due(data, config))), 1)
        data["now"] = "2026-12-21T12:55:00-05:00"
        self.assertEqual([k[0] for k, v in due(data, config)], ["daybook", "meeting"])
        self.assertFalse(list(due(data, {})))


class ShortcutTests(TestCase):
    def test_shortcut_has_no_workspace_access(self):
        import os
        from unittest.mock import patch

        from mai.server import create_app

        token = "a" * 32
        with (
            patch.dict(os.environ, MAI_SHORTCUT_TOKEN=token),
            patch("mai.server.daybook.read", return_value={"message": "Study today."}),
        ):
            client = create_app({}, "test").test_client()
            headers = {"Authorization": "Bearer " + token}
            self.assertEqual(client.get("/shortcuts/briefing").status_code, 401)
            self.assertIn(
                "Study today.",
                client.get("/shortcuts/briefing", headers=headers).json["briefing"],
            )
            self.assertEqual(client.get("/api/today", headers=headers).status_code, 401)


class PersonalityTests(TestCase):
    def test_reply_style(self):
        from unittest.mock import Mock

        from voice.responses import generate_gpt_response

        client = Mock()
        generate_gpt_response("hello", client, "witty")
        self.assertIn(
            "dry humor", client.responses.create.call_args.kwargs["instructions"]
        )

    def test_preference_only_sent_when_opted_in(self):
        import os
        from unittest.mock import patch

        from mai.server import create_app

        with (
            TemporaryDirectory() as folder,
            patch.dict(os.environ, OPENAI_API_KEY="fake"),
            patch("mai.server.answer", return_value="ok") as answer,
        ):
            c = create_app(
                {"memory_path": Path(folder) / "memory.sqlite"}, "key"
            ).test_client()
            headers = {"X-Mai": "1"}
            c.post("/pair", json={"key": "key"}, headers=headers)
            c.post("/api/memory", json={"note": "Python"}, headers=headers)
            c.post(
                "/api/ask",
                json={"question": "Example?", "memory": True, "tone": "direct"},
                headers=headers,
            )
            self.assertEqual(answer.call_args.args[1], "direct")
            self.assertIn("Python", answer.call_args.args[0][0]["content"])
            self.assertEqual(
                c.post(
                    "/api/memory", json={"clear": True}, headers=headers
                ).status_code,
                200,
            )


class ArchiveTests(TestCase):
    def test_history_stays_out_of_context(self):
        with TemporaryDirectory() as folder:
            store = Memory(Path(folder) / "test.sqlite")
            store.remember("Never archived", "ok")
            for i in range(101):
                store.remember(f"Archived {i}", "ok", archive=True)
            self.assertFalse(store.search("Never archived"))
            self.assertFalse(store.search("Archived 0"))
            self.assertEqual(len(store.search("Archived 25")), 1)
            self.assertNotIn("Archived 25", str(store.context("hello")))
            store.update(None, True)
            self.assertFalse(store.search(""))
