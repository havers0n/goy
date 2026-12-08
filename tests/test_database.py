import sqlite3
import tempfile
import unittest
from pathlib import Path

from channel_finder.database import Store
from channel_finder.maintenance import reclassify_existing


class DatabaseTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.tmp.name) / "test.sqlite3")
        self.store = Store(self.path)
        await self.store.init()

    async def asyncTearDown(self):
        self.tmp.cleanup()

    async def test_insert_update_and_counts(self):
        item = {
            "channel_id": 1,
            "username": "sample",
            "title": "YouTube Automation",
            "url": "https://t.me/sample",
            "language": "EN",
            "category": "Основной",
            "relevance": 90,
            "relevance_score": 90,
            "description": "AI automation",
            "content": "YouTube automation workflow",
            "source": "test",
        }
        first = await self.store.upsert(item)
        second = await self.store.upsert(dict(item, subscribers=100))
        self.assertEqual(first.status, "inserted")
        self.assertEqual(second.status, "updated")
        self.assertEqual(await self.store.count_active(), 1)
        self.assertEqual(await self.store.count_total(), 1)
        row = await self.store.get(1)
        self.assertEqual(row["subscribers"], 100)
        self.assertEqual(row["relevance_score"], 90)

    async def test_irrelevant_new_channel_is_not_inserted(self):
        result = await self.store.upsert(
            {
                "channel_id": 2,
                "username": "crypto",
                "title": "Crypto News",
                "category": "Нерелевантный",
                "relevance": 0,
                "relevance_score": 0,
            }
        )
        self.assertEqual(result.status, "rejected")
        self.assertEqual(await self.store.count_total(), 0)
        self.assertEqual(await self.store.count_active(), 0)

    async def test_existing_channel_can_be_archived_and_restored(self):
        base = {
            "channel_id": 3,
            "username": "topic",
            "title": "YouTube",
            "category": "Периодический",
            "relevance": 30,
            "relevance_score": 30,
        }
        await self.store.upsert(base)
        rejected = await self.store.upsert(
            dict(base, category="Нерелевантный", relevance=0, relevance_score=0)
        )
        self.assertEqual(rejected.status, "rejected")
        self.assertEqual(await self.store.count_active(), 0)
        self.assertEqual(await self.store.count_archived(), 1)
        restored = await self.store.upsert(dict(base, category="Основной", relevance=80, relevance_score=80))
        self.assertEqual(restored.status, "updated")
        self.assertEqual(await self.store.count_active(), 1)

    async def test_export_excludes_archive_by_default(self):
        await self.store.upsert(
            {
                "channel_id": 4,
                "username": "active",
                "title": "Active",
                "category": "Основной",
                "relevance": 70,
                "relevance_score": 70,
            }
        )
        await self.store.upsert(
            {
                "channel_id": 5,
                "username": "archived",
                "title": "Archived",
                "category": "Периодический",
                "relevance": 20,
                "relevance_score": 20,
            }
        )
        await self.store.upsert(
            {
                "channel_id": 5,
                "username": "archived",
                "title": "Archived",
                "category": "Нерелевантный",
                "relevance": 0,
                "relevance_score": 0,
            }
        )
        active = await self.store.export_rows()
        everything = await self.store.export_rows(include_archived=True)
        self.assertEqual(len(active), 1)
        self.assertEqual(len(everything), 2)

    async def _seed_browse_rows(self):
        await self.store.upsert(
            {
                "channel_id": 11,
                "username": "economy_ru",
                "title": "Экономика и финансы",
                "url": "https://t.me/economy_ru",
                "language": "RU",
                "category": "Основной",
                "relevance": 90,
                "relevance_score": 90,
                "subscribers": 5000,
                "description": "Макроэкономика, ставки, инфляция.",
            }
        )
        await self.store.upsert(
            {
                "channel_id": 12,
                "username": "ai_tools",
                "title": "AI Tools",
                "url": "https://t.me/ai_tools",
                "language": "EN",
                "category": "Смежный",
                "relevance": 60,
                "relevance_score": 60,
                "subscribers": 100,
                "description": "AI tools and automation.",
            }
        )
        await self.store.upsert(
            {
                "channel_id": 13,
                "username": "news_ru",
                "title": "Новости",
                "url": "https://t.me/news_ru",
                "language": "RU",
                "category": "Периодический",
                "relevance": 30,
                "relevance_score": 30,
            }
        )

    async def test_browse_filters_and_pagination(self):
        await self._seed_browse_rows()
        self.assertEqual(
            [row["username"] for row in await self.store.browse(category="Основной")],
            ["economy_ru"],
        )
        ru_rows = await self.store.browse(language="RU")
        self.assertEqual({row["username"] for row in ru_rows}, {"economy_ru", "news_ru"})
        self.assertEqual(await self.store.count_browse(language="RU"), 2)

        first = await self.store.browse(sort="relevance", limit=1, offset=0)
        second = await self.store.browse(sort="relevance", limit=1, offset=1)
        self.assertEqual(first[0]["channel_id"], 11)
        self.assertEqual(second[0]["channel_id"], 12)

    async def test_search_local_is_unicode_case_insensitive(self):
        await self._seed_browse_rows()
        matches = await self.store.search_local("эконом")
        self.assertEqual([row["username"] for row in matches], ["economy_ru"])
        self.assertEqual(
            [row["username"] for row in await self.store.search_local("AI")],
            ["ai_tools"],
        )
        self.assertEqual(await self.store.search_local("нет такого"), [])

    async def test_get_by_username_and_manual_status(self):
        await self._seed_browse_rows()
        row = await self.store.get_by_username("@ECONOMY_RU")
        self.assertIsNotNone(row)
        self.assertEqual(row["channel_id"], 11)

        await self.store.set_status(11, "rejected")
        self.assertEqual(await self.store.count_active(), 2)

        await self.store.restore_channel(11)
        self.assertEqual(await self.store.count_active(), 3)
        restored = await self.store.get(11)
        self.assertEqual(restored["status"], "active")

    async def test_restore_promotes_archived_irrelevant_channel(self):
        await self.store.upsert(
            {
                "channel_id": 14,
                "username": "ambiguous",
                "title": "Ambiguous",
                "category": "Периодический",
                "relevance": 20,
                "relevance_score": 20,
            }
        )
        await self.store.upsert(
            {
                "channel_id": 14,
                "username": "ambiguous",
                "title": "Ambiguous",
                "category": "Нерелевантный",
                "relevance": 0,
                "relevance_score": 0,
            }
        )
        self.assertEqual(await self.store.count_active(), 0)
        await self.store.restore_channel(14)
        row = await self.store.get(14)
        self.assertEqual(row["category"], "Периодический")
        self.assertGreaterEqual(row["relevance_score"], 17)
        self.assertEqual(await self.store.count_active(), 1)

    async def test_run_checkpoint_and_resume(self):
        run_id = await self.store.start_run(["q1", "q2", "q3"])
        await self.store.update_run(
            run_id,
            stats={"queries_total": 3, "queries_processed": 1},
            last_query_index=1,
            status="paused",
        )
        row = await self.store.latest_resumable_run()
        self.assertIsNotNone(row)
        self.assertEqual(row["last_query_index"], 1)
        await self.store.finish_run(
            run_id,
            stats={"queries_total": 3, "queries_processed": 3},
            status="completed",
        )
        self.assertIsNone(await self.store.latest_resumable_run())

    async def test_seed_run_is_not_offered_for_resume(self):
        run_id = await self.store.start_run(["seed:example"], kind="seed")
        await self.store.update_run(
            run_id,
            stats={"queries_total": 1, "queries_processed": 0},
            last_query_index=0,
            status="paused",
        )
        self.assertIsNone(await self.store.latest_resumable_run())


class LegacyMigrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_v1_database_is_preserved_and_reclassified(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "legacy.sqlite3")
            connection = sqlite3.connect(path)
            connection.execute(
                """CREATE TABLE channels (
                    channel_id INTEGER PRIMARY KEY,
                    username TEXT,
                    title TEXT NOT NULL,
                    url TEXT,
                    language TEXT,
                    category TEXT NOT NULL,
                    relevance INTEGER NOT NULL DEFAULT 0,
                    subscribers INTEGER,
                    description TEXT,
                    source TEXT,
                    last_checked TEXT,
                    discovered_at TEXT NOT NULL
                )"""
            )
            connection.execute(
                """INSERT INTO channels
                   (channel_id, username, title, url, language, category, relevance,
                    subscribers, description, source, last_checked, discovered_at)
                   VALUES (1, 'hebrew', 'מכבי חיפה', 'https://t.me/hebrew', 'EN',
                           'Основной', 79, 100, 'עמוד האוהדים הגדול של מכבי חיפה', 'test',
                           '2026-01-01T00:00:00+00:00', '2026-01-01T00:00:00+00:00')"""
            )
            connection.commit()
            connection.close()

            store = Store(path)
            await store.init()
            self.assertTrue(store.needs_legacy_reclassify)
            row = await store.get(1)
            self.assertEqual(row["title"], "מכבי חיפה")
            self.assertEqual(row["category"], "Основной")
            self.assertEqual(row["relevance_score"], 79)
            self.assertEqual(row["content"], None)

            report = await reclassify_existing(store)
            self.assertEqual(report.checked, 1)
            row = await store.get(1)
            self.assertEqual(row["language"], "OTHER")
            self.assertEqual(row["category"], "Нерелевантный")
            self.assertEqual(row["status"], "rejected")
            self.assertEqual(row["legacy_category"], "Основной")
            self.assertEqual(row["legacy_language"], "EN")
            self.assertEqual(row["legacy_relevance"], 79)
            self.assertEqual(await store.count_total(), 1)
            self.assertEqual(await store.count_active(), 0)


class RunSchemaMigrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_old_search_runs_table_gets_kind_column(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "runs.sqlite3")
            connection = sqlite3.connect(path)
            connection.execute(
                """CREATE TABLE search_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    started_at TEXT NOT NULL,
                    finished_at TEXT,
                    status TEXT NOT NULL DEFAULT 'running',
                    plan_json TEXT NOT NULL,
                    stats_json TEXT NOT NULL DEFAULT '{}',
                    last_query_index INTEGER NOT NULL DEFAULT 0,
                    queries_total INTEGER NOT NULL DEFAULT 0
                )"""
            )
            connection.execute(
                """INSERT INTO search_runs
                   (started_at, status, plan_json, stats_json, last_query_index, queries_total)
                   VALUES ('2026-01-01T00:00:00+00:00', 'paused', '["q1"]', '{}', 0, 1)"""
            )
            connection.commit()
            connection.close()

            store = Store(path)
            await store.init()
            run_id = await store.start_run(["seed:demo"], kind="seed")
            row = await store.latest_resumable_run()
            self.assertIsNotNone(row)
            self.assertNotEqual(row["id"], run_id)
            self.assertEqual(row["kind"], "search")


if __name__ == "__main__":
    unittest.main()
