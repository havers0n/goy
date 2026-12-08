import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from telethon import functions, types

from channel_finder.classifier import ChannelClassifier
from channel_finder.config import Settings
from channel_finder.database import Store
from channel_finder.discovery import DiscoveryEngine, RunStats, extract_usernames, is_public_broadcast


def make_channel(channel_id: int, username: str, title: str):
    return types.Channel(
        id=channel_id,
        title=title,
        photo=types.ChatPhotoEmpty(),
        date=None,
        broadcast=True,
        megagroup=False,
        username=username,
        access_hash=123456,
        participants_count=1000,
        scam=False,
        fake=False,
        restricted=False,
    )


def make_message(text: str):
    return SimpleNamespace(message=text, date=datetime.now(timezone.utc))


class FakeClient:
    def __init__(self, entities, abouts, messages):
        self.entities = {key.casefold(): value for key, value in entities.items()}
        self.abouts = abouts
        self.messages = messages

    async def __call__(self, request):
        if isinstance(request, functions.channels.GetFullChannelRequest):
            username = request.channel.username.casefold()
            return SimpleNamespace(
                full_chat=SimpleNamespace(
                    about=self.abouts.get(username, ""),
                    participants_count=1000,
                )
            )
        if isinstance(request, functions.channels.GetChannelRecommendationsRequest):
            return SimpleNamespace(chats=[])
        raise AssertionError(f"Unexpected request: {request!r}")

    async def get_entity(self, username):
        return self.entities.get(username.casefold())

    async def get_messages(self, entity, limit=30):
        return self.messages.get(entity.id, [])[:limit]


class DiscoveryStatsTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(str(Path(self.tmp.name) / "discovery.sqlite3"))
        await self.store.init()
        self.settings = Settings(
            max_channels=10,
            enable_link_crawl=False,
            enable_recommendations=False,
            request_delay=0,
        )
        self.youtube = make_channel(101, "youtube_lab", "YouTube Automation Lab")
        self.crypto = make_channel(102, "crypto_news", "Crypto News")
        self.hebrew = make_channel(103, "youtube_hebrew", "YouTube AI")
        self.client = FakeClient(
            entities={
                "youtube_lab": self.youtube,
                "crypto_news": self.crypto,
                "youtube_hebrew": self.hebrew,
            },
            abouts={
                "youtube_lab": "YouTube automation, AI tools and content creation.",
                "crypto_news": "Bitcoin, trading and investment news.",
                "youtube_hebrew": "ערוץ על יוטיוב, בינה מלאכותית וכלים לעריכת וידאו.",
            },
            messages={
                101: [make_message("YouTube automation workflow and AI tools") for _ in range(10)],
                102: [make_message("Bitcoin price and crypto news") for _ in range(10)],
                103: [make_message("סרטונים חדשים על יוטיוב ובינה מלאכותית") for _ in range(10)],
            },
        )
        self.engine = DiscoveryEngine(
            self.client, self.store, self.settings, ChannelClassifier()
        )

    async def asyncTearDown(self):
        self.tmp.cleanup()

    async def test_new_channel_is_counted_and_saved(self):
        item = await self.engine._consider_entity(self.youtube, "test", depth=0, scan_related=False)
        self.assertIsNotNone(item)
        stats = self.engine._stats
        self.assertEqual(stats.unique_channels, 1)
        self.assertEqual(stats.new_channels, 1)
        self.assertEqual(stats.duplicates, 0)
        self.assertEqual(stats.rejected, 0)
        self.assertEqual(await self.store.count_active(), 1)
        report = stats.report(await self.store.count_active(), 10)
        self.assertIn("Добавлено новых: 1", report)
        self.assertIn("Всего в базе: 1/10", report)

    async def test_repeated_channel_is_duplicate_not_new(self):
        await self.engine._consider_entity(self.youtube, "test", depth=0, scan_related=False)
        await self.engine._consider_entity(self.youtube, "test", depth=0, scan_related=False)
        stats = self.engine._stats
        self.assertEqual(stats.unique_channels, 1)
        self.assertEqual(stats.new_channels, 1)
        self.assertEqual(stats.duplicates, 1)
        self.assertEqual(await self.store.count_active(), 1)
        self.assertEqual(await self.store.count_total(), 1)

    async def test_existing_channel_is_updated_in_new_run(self):
        await self.engine._consider_entity(self.youtube, "test", depth=0, scan_related=False)
        second_engine = DiscoveryEngine(
            self.client, self.store, self.settings, ChannelClassifier()
        )
        await second_engine._consider_entity(self.youtube, "test-2", depth=0, scan_related=False)
        stats = second_engine._stats
        self.assertEqual(stats.unique_channels, 1)
        self.assertEqual(stats.new_channels, 0)
        self.assertEqual(stats.updated_channels, 1)
        self.assertEqual(await self.store.count_active(), 1)
        row = await self.store.get(101)
        self.assertEqual(row["source"], "test")

    async def test_irrelevant_channel_is_rejected_and_not_saved(self):
        await self.engine._consider_entity(self.crypto, "test", depth=0, scan_related=False)
        stats = self.engine._stats
        self.assertEqual(stats.unique_channels, 1)
        self.assertEqual(stats.rejected, 1)
        self.assertEqual(await self.store.count_total(), 0)
        self.assertEqual(await self.store.count_active(), 0)

    async def test_other_language_channel_is_rejected_even_if_topical(self):
        item = await self.engine._consider_entity(
            self.hebrew, "test", depth=0, scan_related=False
        )
        self.assertIsNotNone(item)
        self.assertEqual(item["language"], "OTHER")
        self.assertEqual(item["category"], "Нерелевантный")
        self.assertEqual(self.engine._stats.rejected, 1)
        self.assertEqual(await self.store.count_total(), 0)

    async def test_refresh_rereads_existing_channel(self):
        await self.engine._consider_entity(
            self.youtube, "test", depth=0, scan_related=False
        )
        engine = DiscoveryEngine(
            self.client, self.store, self.settings, ChannelClassifier()
        )
        item = await engine.refresh("youtube_lab")
        self.assertIsNotNone(item)
        self.assertEqual(item["channel_id"], 101)
        self.assertEqual(engine._stats.updated_channels, 1)

    def test_extract_usernames(self):
        text = "Смотри https://t.me/channel_one и @channel_two, ещё t.me/s/channel_three"
        self.assertEqual(
            extract_usernames(text),
            ["channel_one", "channel_two", "channel_three"],
        )

    def test_is_public_broadcast(self):
        self.assertTrue(is_public_broadcast(self.youtube))
        self.assertFalse(is_public_broadcast(SimpleNamespace(broadcast=True, username="x")))


if __name__ == "__main__":
    unittest.main()
