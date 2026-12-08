import unittest

from channel_finder.classifier import CATEGORY_MAIN
from channel_finder.config import Settings
from channel_finder.llm import LLMClassifier, _extract_json, _parse_result


class LLMParsingTests(unittest.TestCase):
    def test_extract_json_plain_and_fenced(self):
        plain = '{"category": "Основной", "relevance": 80}'
        self.assertEqual(_extract_json(plain)["relevance"], 80)
        fenced = '```json\n{"category": "Смежный"}\n```'
        self.assertEqual(_extract_json(fenced)["category"], "Смежный")
        self.assertIsNone(_extract_json("not json at all"))

    def test_parse_result_accepts_russian_and_english_aliases(self):
        for raw in ("Основной", "main", "primary"):
            result = _parse_result(
                {"category": raw, "relevance": 73, "reason": "test"}, "test"
            )
            self.assertIsNotNone(result)
            self.assertEqual(result.category, CATEGORY_MAIN)
            self.assertEqual(result.relevance, 73)

    def test_parse_result_clamps_relevance(self):
        result = _parse_result(
            {"category": "Нерелевантный", "relevance": 500, "confidence": 2}, "test"
        )
        self.assertEqual(result.relevance, 100)
        self.assertEqual(result.confidence, 1.0)

    def test_invalid_category_is_ignored(self):
        self.assertIsNone(_parse_result({"category": "unknown"}, "test"))

    def test_disabled_llm_is_offline(self):
        classifier = LLMClassifier(Settings(llm_enabled=False))
        self.assertFalse(classifier.enabled)

    def test_enabled_openai_without_key_stays_offline(self):
        classifier = LLMClassifier(
            Settings(
                llm_enabled=True,
                llm_provider="openai",
                llm_api_key="",
                llm_base_url="https://api.openai.com/v1",
            )
        )
        self.assertFalse(classifier.enabled)


if __name__ == "__main__":
    unittest.main()
