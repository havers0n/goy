import unittest

from channel_finder.language import LANGUAGES, detect_language


class LanguageDetectionTests(unittest.TestCase):
    def test_russian(self):
        result = detect_language(
            "Нейросети для видео",
            "Канал про нейросети, генерацию видео и монтаж контента.",
            ["Как создать видео с помощью нейросетей", "Обзор инструментов для монтажа"],
        )
        self.assertEqual(result.code, "RU")

    def test_english(self):
        result = detect_language(
            "AI Tools Daily",
            "Daily AI tools, automation workflows and content creation tips.",
            ["Best AI video generators", "How to automate content creation"],
        )
        self.assertEqual(result.code, "EN")

    def test_multi(self):
        result = detect_language(
            "AI & YouTube",
            "Обзор инструментов для создателей контента. English summary below.",
            [
                "Сегодня разбираем новые AI-инструменты для монтажа и генерации видео. "
                "They help creators produce content faster and grow their channels.",
                "This is a longer English paragraph about AI automation, YouTube growth "
                "and content workflows for creators. Useful tools and practical examples.",
            ],
        )
        self.assertEqual(result.code, "MULTI")

    def test_hebrew_is_other_not_english(self):
        result = detect_language(
            "מכבי חיפה",
            "עמוד האוהדים הגדול של מכבי חיפה בטלגרם. חדשות, תקצירים, הרכבים, ראיונות.",
            ["חדשות הקבוצה", "תקציר המשחק"],
        )
        self.assertEqual(result.code, "OTHER")

    def test_cjk_is_other(self):
        result = detect_language("人工智能", "关于人工智能和视频制作的频道", ["最新人工智能工具"])
        self.assertEqual(result.code, "OTHER")

    def test_short_text_is_unknown(self):
        self.assertEqual(detect_language("s", "", []).code, "UNKNOWN")

    def test_russian_with_links_and_handles_stays_russian(self):
        result = detect_language(
            "Кирилл Фёдоров / Война История Оружие",
            "👉Реклама - @dmakarow Менеджер @glavkoomm @magister_mg "
            "https://youtube.com/peoplepro https://t.me/example",
            ["Новое видео уже на канале", "Поддержать проект можно по ссылке"],
        )
        self.assertEqual(result.code, "RU")

    def test_russian_with_english_product_names_stays_russian(self):
        result = detect_language(
            "AI инструменты",
            "Обзор ChatGPT, Midjourney и Sora для создателей контента.",
            ["Как использовать ChatGPT для сценариев", "Генерация видео в Sora"],
        )
        self.assertEqual(result.code, "RU")

    def test_language_values(self):
        self.assertEqual(set(LANGUAGES), {"RU", "EN", "MULTI", "OTHER", "UNKNOWN"})


if __name__ == "__main__":
    unittest.main()
