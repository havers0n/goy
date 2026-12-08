import unittest

from channel_finder.classifier import (
    CATEGORY_ADJACENT,
    CATEGORY_IRRELEVANT,
    CATEGORY_MAIN,
    CATEGORY_PERIODIC,
    CATEGORIES,
    classify_channel,
)


class ClassifierTests(unittest.TestCase):
    def test_youtube_channel_is_main(self):
        result = classify_channel(
            "PRO YouTube",
            "Продвижение и монетизация YouTube-каналов.",
            [
                "Как вырасти на YouTube",
                "Монетизация YouTube в 2026",
                "YouTube Shorts и продвижение",
            ] * 10,
        )
        self.assertEqual(result.category, CATEGORY_MAIN)
        self.assertGreaterEqual(result.relevance, 70)
        self.assertTrue(result.reason)

    def test_ai_automation_is_main(self):
        result = classify_channel(
            "AI Automation Lab",
            "AI-агенты, n8n и автоматизация контента.",
            [
                "n8n workflow automation",
                "AI agents for business automation",
                "автоматизация контента через n8n",
            ] * 10,
        )
        self.assertEqual(result.category, CATEGORY_MAIN)
        self.assertIn("AI Automation", result.reason)

    def test_ai_tools_channel_is_adjacent(self):
        result = classify_channel(
            "Нейросети | ChatGPT",
            "Новости нейросетей, ChatGPT, Midjourney, Sora.",
            ["Обзор ChatGPT", "Генерация видео в Sora", "Midjourney промпты"] * 10,
        )
        self.assertEqual(result.category, CATEGORY_ADJACENT)

    def test_general_tech_news_with_rare_topic_mentions_is_irrelevant(self):
        result = classify_channel(
            "Новости технологий",
            "Канал о технологиях и новостях.",
            [
                "YouTube заблокировали в России",
                "Новости политики",
                "Обзор смартфона",
                "Нейросети научились рисовать",
            ] * 7,
        )
        # A general-news channel that mentions the topic once in a while must
        # not pollute the active database.
        self.assertEqual(result.category, CATEGORY_IRRELEVANT)
        self.assertNotEqual(result.category, CATEGORY_MAIN)

    def test_channel_with_regular_ai_posts_is_periodic(self):
        ai_posts = [
            "Нейросети и ChatGPT для монтажа видео",
            "Как использовать нейросети в работе с видео",
            "ChatGPT и монтаж видео: практика",
        ]
        neutral = [
            "Обзор смартфона",
            "Тест ноутбука",
            "Новинки гаджетов",
            "Сравнение планшетов",
            "Настройка камеры",
            "Обзор наушников",
            "Выбор монитора",
        ]
        result = classify_channel(
            "Технологии и гаджеты",
            "Обзоры техники и новинок.",
            (ai_posts + neutral) * 2,
        )
        self.assertEqual(result.category, CATEGORY_PERIODIC)

    def test_medical_channel_with_youtube_links_is_irrelevant(self):
        result = classify_channel(
            "Врач-уролог, онкоуролог, андролог",
            "Видео о здоровье.",
            ["Смотрите видео на YouTube", "Новый ролик на канале"] * 13,
        )
        self.assertEqual(result.category, CATEGORY_IRRELEVANT)

    def test_news_channel_with_generic_words_is_irrelevant(self):
        result = classify_channel(
            "Новости",
            "Главные новости и аналитика.",
            [
                "Новости политики и бизнеса",
                "Свежий контент и аналитика",
                "Курс валют и ставки",
                "Видео дня",
            ] * 10,
        )
        self.assertEqual(result.category, CATEGORY_IRRELEVANT)

    def test_crypto_channel_is_irrelevant(self):
        result = classify_channel(
            "Coin Post",
            "Деньги, инвестиции, биткоин.",
            ["Курс биткоина вырос", "Новости криптовалют", "Инвестиции в 2026"] * 10,
        )
        self.assertEqual(result.category, CATEGORY_IRRELEVANT)
        self.assertLess(result.relevance, 20)

    def test_repeated_incidental_youtube_mentions_are_not_main(self):
        result = classify_channel(
            "Автоновости",
            "Всё про автомобили.",
            [
                "Обзор новой модели",
                "Тест-драйв кроссовера",
                "YouTube-канал автоблогера",
            ]
            * 6,
        )
        self.assertNotEqual(result.category, CATEGORY_MAIN)
        self.assertLess(result.relevance, 70)

    def test_one_incidental_keyword_is_not_main(self):
        result = classify_channel(
            "Люди PRO",
            "Наш YouTube: https://youtube.com/peoplepro",
            ["Новости", "Разное", "Ещё новости"] * 10,
        )
        self.assertNotEqual(result.category, CATEGORY_MAIN)
        self.assertLess(result.relevance, 40)

    def test_relevance_is_bounded_and_explained(self):
        for title, about, posts in [
            ("YouTube", "", []),
            ("Нейросети", "AI tools", ["ChatGPT"] * 10),
            ("Новости", "Политика и спорт", ["Новости"] * 10),
        ]:
            result = classify_channel(title, about, posts)
            self.assertIn(result.category, CATEGORIES)
            self.assertGreaterEqual(result.relevance, 0)
            self.assertLessEqual(result.relevance, 100)
            self.assertTrue(result.reason)
            self.assertIsInstance(result.details, dict)


if __name__ == "__main__":
    unittest.main()
