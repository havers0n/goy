"""Optional LLM classifier.

The bot works without any paid API.  If an OpenAI-compatible endpoint,
Anthropic, or a local Ollama instance is configured, the LLM is consulted only
for borderline channels.  Any failure silently falls back to the offline
rule-based classifier.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from typing import Iterable

import httpx

from .classifier import (
    CATEGORY_ADJACENT,
    CATEGORY_IRRELEVANT,
    CATEGORY_MAIN,
    CATEGORY_PERIODIC,
    CATEGORIES,
)
from .config import Settings

log = logging.getLogger("channel_finder.llm")

_CATEGORY_ALIASES = {
    "основной": CATEGORY_MAIN,
    "main": CATEGORY_MAIN,
    "primary": CATEGORY_MAIN,
    "смежный": CATEGORY_ADJACENT,
    "adjacent": CATEGORY_ADJACENT,
    "related": CATEGORY_ADJACENT,
    "периодический": CATEGORY_PERIODIC,
    "periodic": CATEGORY_PERIODIC,
    "occasional": CATEGORY_PERIODIC,
    "нерелевантный": CATEGORY_IRRELEVANT,
    "irrelevant": CATEGORY_IRRELEVANT,
    "off-topic": CATEGORY_IRRELEVANT,
    "offtopic": CATEGORY_IRRELEVANT,
}

SYSTEM_PROMPT = """Ты — эксперт по классификации публичных Telegram-каналов.
Определи, к какой из четырёх категорий относится канал:

1. Основной — канал преимущественно посвящён YouTube, YouTube Automation,
   монетизации/продвижению YouTube, AI Automation, созданию видео с помощью AI
   или автоматизации контента.
2. Смежный — канал посвящён нейросетям, AI-инструментам, AI-агентам,
   автоматизации бизнеса, видеомонтажу, созданию контента или маркетингу.
3. Периодический — основная тема канала другая, но он регулярно или иногда
   публикует полезные материалы по нашим направлениям.
4. Нерелевантный — содержательной связи с нужными темами нет.

Важно: не относи канал к «Основному» из-за одного случайного упоминания
ключевого слова. Анализируй название, описание и совокупность последних
публикаций. Верни ТОЛЬКО JSON без пояснений:
{"category": "Основной|Смежный|Периодический|Нерелевантный",
 "relevance": 0-100,
 "confidence": 0.0-1.0,
 "reason": "краткое объяснение на русском, 1-3 предложения"}
"""


@dataclass
class LLMResult:
    category: str
    relevance: int
    reason: str
    confidence: float = 0.75
    provider: str = "llm"


def _truncate(text: str, limit: int) -> str:
    text = (text or "").strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def _extract_json(text: str) -> dict | None:
    text = (text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.I)
        text = re.sub(r"\s*```$", "", text)
    try:
        value = json.loads(text)
        return value if isinstance(value, dict) else None
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        return None
    try:
        value = json.loads(match.group(0))
        return value if isinstance(value, dict) else None
    except json.JSONDecodeError:
        return None


def _parse_result(payload: dict, provider: str) -> LLMResult | None:
    category_raw = str(payload.get("category", "")).strip()
    category = _CATEGORY_ALIASES.get(category_raw.casefold())
    if not category:
        # Exact Russian category names are handled by the alias map above; try
        # a case-insensitive match against the canonical values as a fallback.
        for canonical in CATEGORIES:
            if canonical.casefold() == category_raw.casefold():
                category = canonical
                break
    if not category:
        return None
    try:
        relevance = int(round(float(payload.get("relevance", 0))))
    except (TypeError, ValueError):
        relevance = 0
    relevance = max(0, min(100, relevance))
    try:
        confidence = float(payload.get("confidence", 0.75))
    except (TypeError, ValueError):
        confidence = 0.75
    reason = str(payload.get("reason", "")).strip() or "LLM classification"
    return LLMResult(
        category=category,
        relevance=relevance,
        reason=reason[:900],
        confidence=max(0.0, min(1.0, confidence)),
        provider=provider,
    )


class LLMClassifier:
    def __init__(self, settings: Settings):
        self.enabled = bool(settings.llm_enabled)
        self.provider = (settings.llm_provider or "openai").lower()
        self.api_key = settings.llm_api_key
        self.model = settings.llm_model
        self.base_url = (settings.llm_base_url or "").rstrip("/")
        self.timeout = settings.llm_timeout
        if self.enabled and self.provider not in {"off", "none", "disabled"}:
            if self.provider in {"openai", "openrouter", "custom", "ollama"} and not self.base_url:
                self.enabled = False
            if self.provider in {"openai", "openrouter", "anthropic", "custom"} and not self.api_key:
                log.warning("LLM включён, но LLM_API_KEY не задан — используется автономный классификатор.")
                self.enabled = False

    def _user_prompt(self, title: str, about: str, posts: Iterable[str], language: str | None) -> str:
        post_lines = []
        for idx, post in enumerate(list(posts)[:30], 1):
            post_lines.append(f"{idx}. {_truncate(post, 500)}")
        posts_text = "\n".join(post_lines) or "(публикации недоступны)"
        return (
            f"Название канала: {_truncate(title, 300)}\n"
            f"Язык (предварительно): {language or 'UNKNOWN'}\n"
            f"Описание:\n{_truncate(about, 2000) or '(пусто)'}\n\n"
            f"Последние публикации:\n{_truncate(posts_text, 6000)}"
        )

    async def classify(
        self,
        title: str,
        about: str = "",
        posts: Iterable[str] | None = None,
        language: str | None = None,
    ) -> LLMResult | None:
        if not self.enabled:
            return None
        posts = list(posts or [])
        user_prompt = self._user_prompt(title, about, posts, language)
        try:
            if self.provider == "anthropic":
                return await self._classify_anthropic(user_prompt)
            return await self._classify_openai_compatible(user_prompt)
        except httpx.TimeoutException:
            log.warning("LLM timeout (%s)", self.provider)
        except Exception as exc:
            log.warning("LLM classification failed (%s): %s", self.provider, exc)
        return None

    async def _classify_openai_compatible(self, user_prompt: str) -> LLMResult | None:
        url = f"{self.base_url}/chat/completions"
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        body = {
            "model": self.model,
            "temperature": 0,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(url, headers=headers, json=body)
            response.raise_for_status()
            data = response.json()
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            return None
        payload = _extract_json(content)
        return _parse_result(payload, self.provider) if payload else None

    async def _classify_anthropic(self, user_prompt: str) -> LLMResult | None:
        base = self.base_url if self.base_url and "anthropic" in self.base_url else "https://api.anthropic.com/v1"
        url = f"{base}/messages"
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
        }
        body = {
            "model": self.model,
            "max_tokens": 500,
            "temperature": 0,
            "system": SYSTEM_PROMPT,
            "messages": [{"role": "user", "content": user_prompt}],
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(url, headers=headers, json=body)
            response.raise_for_status()
            data = response.json()
        try:
            content = "".join(
                block.get("text", "") for block in data.get("content", []) if isinstance(block, dict)
            )
        except (AttributeError, TypeError):
            return None
        payload = _extract_json(content)
        return _parse_result(payload, self.provider) if payload else None
