import unittest

from channel_finder import formatting


class FormattingTests(unittest.TestCase):
    def setUp(self):
        self.row = {
            "channel_id": 1,
            "username": "youtube_lab",
            "title": "YouTube <Automation> & Lab",
            "url": "https://t.me/youtube_lab",
            "language": "RU",
            "category": "Основной",
            "relevance_score": 87,
            "subscribers": 12345,
            "description": "YouTube automation\nand AI tools.",
            "source": "global search: тест",
            "last_post_at": "2026-12-01T10:00:00+00:00",
            "posts_count": 30,
            "discovered_at": "2026-11-01T10:00:00+00:00",
            "last_checked": "2026-12-01T10:00:00+00:00",
            "status": "active",
            "relevance_reason": "канал про YouTube; <b>не HTML</b>",
            "content": "Первый пост\n\nВторой пост",
        }

    def test_format_number(self):
        self.assertEqual(formatting.format_number(999), "999")
        self.assertEqual(formatting.format_number(12345), "12.3K")
        self.assertEqual(formatting.format_number(2_500_000), "2.5M")
        self.assertEqual(formatting.format_number(None), "")

    def test_short_date(self):
        self.assertEqual(formatting.short_date("2026-12-01T10:00:00+00:00"), "01.12.2026")
        self.assertEqual(formatting.short_date(""), "")

    def test_channel_card_escapes_html_and_links_channel(self):
        card = formatting.channel_card(self.row, 1)
        self.assertIn("YouTube &lt;Automation&gt; &amp; Lab", card)
        self.assertNotIn("<Automation>", card)
        self.assertIn('href="https://t.me/youtube_lab"', card)
        self.assertIn("@youtube_lab", card)
        self.assertIn("🎯 Основной", card)
        self.assertIn("87/100", card)
        self.assertIn("12.3K", card)
        self.assertIn("01.12.2026", card)

    def test_channel_details_escapes_reason_and_keeps_content(self):
        details = formatting.channel_details(self.row)
        self.assertIn("&lt;b&gt;не HTML&lt;/b&gt;", details)
        self.assertIn("Первый пост Второй пост", details)
        self.assertIn("Статус: активен", details)
        self.assertIn("https://t.me/youtube_lab", details)

    def test_list_header_reports_range(self):
        header = formatting.list_header("все категории", "RU", "rel", 1, 3, 12)
        self.assertIn("Каналы 6–10 из 12", header)
        self.assertIn("по релевантности", header)

    def test_compact_collapses_whitespace_and_truncates(self):
        self.assertEqual(formatting.compact("a\n\nb   c"), "a b c")
        result = formatting.compact("x" * 300, limit=20)
        self.assertLessEqual(len(result), 20)
        self.assertTrue(result.endswith("…"))


if __name__ == "__main__":
    unittest.main()
