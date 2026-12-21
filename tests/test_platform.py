import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import TestCase

from mai.platform.backup import copy
from mai.platform.store import Store


class PlatformTests(TestCase):
    def test_atomic_budget(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder))

            def attempt(i):
                return store.reserve(
                    "2026-12", "answer", {"monthly_cents": 10, "answer_cents": 3}
                )

            with ThreadPoolExecutor(6) as pool:
                self.assertEqual(sum(pool.map(attempt, range(10))), 3)
            self.assertEqual(store.usage("2026-12"), (3, 9))
            self.assertFalse(store.reserve("2026-12", "route", {"monthly_cents": 10}))

    def test_backup(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            Store(root).add("demo", [("note", "2026-12-21", {"text": "ok"}, None)])
            copy(root, root / "copy")
            self.assertEqual(Store(root / "copy").records("demo")[0]["text"], "ok")
            Store(root).reserve("2026-12", "answer", {})
            copy(root / "copy", root, restore=True)
            self.assertEqual(Store(root).usage("2026-12"), (1, 0))

    def test_cached_github_alert(self):
        import io
        from unittest.mock import patch

        from mai.plugins import github

        github._cache.clear()
        self.addCleanup(github._cache.clear)
        result = io.BytesIO(
            b'{"workflow_runs":[{"name":"unit","run_number":2,"conclusion":"failure","html_url":"test"}]}'
        )
        with patch.object(github, "urlopen", return_value=result) as fetch:
            for _ in range(2):
                self.assertEqual(len(list(github.failures(["example/project"]))), 1)
            self.assertEqual(fetch.call_count, 1)

    def test_ranked_archive(self):
        import io
        import os
        from unittest.mock import patch

        from mai.platform import search

        self.addCleanup(search.vectors.cache_clear)
        with (
            patch.dict(os.environ, MAI_EMBED_MODEL="test"),
            patch.object(
                search,
                "urlopen",
                side_effect=[
                    io.BytesIO(b'{"embeddings":[[1,0],[0,1]]}'),
                    io.BytesIO(b'{"embeddings":[[0,1]]}'),
                ],
            ) as fetch,
        ):
            rows = [("first", "a"), ("second", "b")]
            for _ in range(2):
                self.assertEqual(search.ranked(rows, "concept")[0], rows[1])
            self.assertEqual(fetch.call_count, 2)
