import unittest

from channel_finder.queries import (
    all_queries,
    build_default_plan,
    group_by_key,
    query_groups,
    query_stats,
)


class QueryCatalogueTests(unittest.TestCase):
    def test_catalogue_is_large_and_structured(self):
        stats = query_stats()
        self.assertGreaterEqual(stats["total"], 200)
        self.assertEqual(stats["groups"], 7)
        self.assertGreaterEqual(stats["catalogs"], 20)
        self.assertGreaterEqual(stats["extras"], 5)

    def test_required_groups_exist(self):
        for key in (
            "youtube",
            "youtube_automation",
            "ai",
            "ai_automation",
            "automation_tools",
            "content",
            "marketing",
        ):
            self.assertIsNotNone(group_by_key(key))

    def test_required_terms_are_present(self):
        youtube = " ".join(group_by_key("youtube").queries("all")).casefold()
        ai = " ".join(group_by_key("ai").queries("all")).casefold()
        tools = " ".join(group_by_key("automation_tools").queries("all")).casefold()
        content = " ".join(group_by_key("content").queries("all")).casefold()
        marketing = " ".join(group_by_key("marketing").queries("all")).casefold()

        self.assertIn("youtube monetization", youtube)
        self.assertIn("монетизация youtube", youtube)
        self.assertIn("нейросети", ai)
        self.assertIn("midjourney", ai)
        self.assertIn("n8n", tools)
        self.assertIn("make.com", tools)
        self.assertIn("capcut", content)
        self.assertIn("affiliate marketing", marketing)

    def test_queries_are_unique_case_insensitively(self):
        queries = all_queries()
        folded = [query.casefold() for query in queries]
        self.assertEqual(len(folded), len(set(folded)))

    def test_default_plan_can_be_limited(self):
        full = build_default_plan()
        limited = build_default_plan(limit=10)
        self.assertEqual(len(limited), 10)
        self.assertGreater(len(full), len(limited))
        self.assertIn("каталог телеграм каналов", full)


if __name__ == "__main__":
    unittest.main()
