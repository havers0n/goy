"""Structured, extensible search-query catalogue.

The dictionary is deliberately data-driven: adding a new topic group (or a
few phrases to an existing group) does not require changing the discovery
engine.  Every group carries both Russian and English phrases.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class QueryGroup:
    key: str
    title_ru: str
    title_en: str
    queries_ru: tuple[str, ...]
    queries_en: tuple[str, ...]

    def queries(self, language: str = "all") -> tuple[str, ...]:
        language = language.lower()
        if language == "ru":
            return self.queries_ru
        if language == "en":
            return self.queries_en
        return self.queries_ru + self.queries_en


# A. YouTube -----------------------------------------------------------------
YOUTUBE = QueryGroup(
    key="youtube",
    title_ru="YouTube",
    title_en="YouTube",
    queries_ru=(
        "продвижение YouTube",
        "монетизация YouTube",
        "развитие YouTube-канала",
        "заработок на YouTube",
        "создание YouTube-каналов",
        "ютуб канал",
        "продвижение ютуб",
        "монетизация ютуба",
        "заработок на ютубе",
        "раскрутка ютуб канала",
        "создание ютуб канала",
        "ютуб шортс",
        "ютуб shorts",
        "стратегия ютуб",
        "ютуб бизнес",
        "youtube канал",
        "youtube продвижение",
        "youtube монетизация",
        "youtube shorts",
        "youtube рост",
        "ютуб для бизнеса",
        "обучение youtube",
        "youtube для новичков",
    ),
    queries_en=(
        "YouTube",
        "YouTube Growth",
        "YouTube Marketing",
        "YouTube Monetization",
        "YouTube SEO",
        "YouTube Shorts",
        "YouTube Creator",
        "YouTube Strategy",
        "YouTube Business",
        "YouTube Promotion",
        "YouTube channel growth",
        "YouTube channel monetization",
        "YouTube subscribers",
        "YouTube content strategy",
        "YouTube channel ideas",
        "start a YouTube channel",
        "grow a YouTube channel",
        "YouTube for beginners",
        "YouTube content creator",
        "YouTube video marketing",
    ),
)

# B. YouTube automation -------------------------------------------------------
YOUTUBE_AUTOMATION = QueryGroup(
    key="youtube_automation",
    title_ru="YouTube Automation",
    title_en="YouTube Automation",
    queries_ru=(
        "автоматизация YouTube",
        "безликие YouTube-каналы",
        "безликий ютуб канал",
        "автоматическое создание видео",
        "создание YouTube-каналов под ключ",
        "контент-заводы",
        "контент завод",
        "ютуб автоматизация",
        "автоматизация ютуб канала",
        "пассивный доход на YouTube",
        "заработок на безликих каналах",
        "безликие каналы ютуб",
        "фабрика контента youtube",
        "автоматический ютуб",
        "видео под ключ youtube",
        "канал без лица",
    ),
    queries_en=(
        "YouTube Automation",
        "Faceless YouTube",
        "Faceless YouTube channel",
        "Cash Cow Channels",
        "Cash Cow YouTube",
        "YouTube Automation Business",
        "Faceless Channel",
        "Automated YouTube",
        "Automated YouTube channel",
        "YouTube Passive Income",
        "YouTube automation agency",
        "faceless channel ideas",
        "YouTube cash cow",
        "automated content factory",
        "passive income YouTube channel",
        "YouTube channel automation",
    ),
)

# C. AI / neural networks ----------------------------------------------------
AI = QueryGroup(
    key="ai",
    title_ru="AI и нейросети",
    title_en="AI and neural networks",
    queries_ru=(
        "нейросети",
        "нейросеть",
        "искусственный интеллект",
        "генерация видео",
        "генерация изображений",
        "AI для создания контента",
        "нейросети для видео",
        "нейросети для контента",
        "нейросети для бизнеса",
        "нейросети обучение",
        "промпты для нейросетей",
        "промпт инжиниринг",
        "ai инструменты",
        "ai новости",
        "chatgpt на русском",
        "chatgpt промпты",
        "midjourney на русском",
        "sora видео",
        "kling ai",
        "runway ai",
        "генерация видео нейросетью",
        "нейрокартинки",
        "нейросети для маркетинга",
        "ai контент",
    ),
    queries_en=(
        "Artificial Intelligence",
        "AI Tools",
        "AI News",
        "ChatGPT",
        "Claude AI",
        "Gemini AI",
        "Midjourney",
        "Runway AI",
        "Kling AI",
        "Sora AI",
        "AI Video Generator",
        "AI Content Creation",
        "AI tools for creators",
        "AI video generation",
        "AI image generation",
        "AI prompts",
        "prompt engineering",
        "generative AI",
        "LLM tools",
        "AI for business",
        "AI for marketing",
        "AI content generator",
    ),
)

# D. AI automation -----------------------------------------------------------
AI_AUTOMATION = QueryGroup(
    key="ai_automation",
    title_ru="AI Automation",
    title_en="AI Automation",
    queries_ru=(
        "AI Automation",
        "AI-агенты",
        "AI агенты",
        "автоматизация бизнеса",
        "автоматизация процессов",
        "автоматизация работы",
        "автоматизация контента",
        "автоматизация маркетинга",
        "автоматизация продаж",
        "автоматизация YouTube через AI",
        "создание видео с помощью AI",
        "AI для автоматизации",
        "агенты искусственного интеллекта",
        "нейросети автоматизация",
        "автоматизация рутины",
        "автоматизация бизнес-процессов",
    ),
    queries_en=(
        "AI Automation",
        "AI Agents",
        "AI Agent Automation",
        "Workflow Automation",
        "Business Automation",
        "No Code Automation",
        "Automation Tools",
        "AI workflow automation",
        "AI agents for business",
        "agentic AI",
        "AI content automation",
        "AI video automation",
        "automate content creation",
        "business process automation",
        "AI automation agency",
        "AI automation tools",
    ),
)

# E. Automation tools / integrations -----------------------------------------
AUTOMATION_TOOLS = QueryGroup(
    key="automation_tools",
    title_ru="Инструменты автоматизации",
    title_en="Automation tools",
    queries_ru=(
        "n8n",
        "Make.com",
        "Zapier",
        "Activepieces",
        "Pipedream",
        "Airtable автоматизация",
        "Notion автоматизация",
        "Telegram автоматизация",
        "ChatGPT автоматизация",
        "API автоматизация",
        "интеграции сервисов",
        "автоматизация через API",
        "автоматизация Telegram",
        "автоматизация Notion",
        "автоматизация Airtable",
        "связка сервисов",
        "webhook автоматизация",
        "low-code автоматизация",
        "no-code автоматизация",
    ),
    queries_en=(
        "n8n",
        "Make.com",
        "Zapier",
        "Activepieces",
        "Pipedream",
        "Airtable Automation",
        "Notion Automation",
        "Telegram Automation",
        "ChatGPT Automation",
        "API Automation",
        "workflow integrations",
        "no-code integrations",
        "low-code automation",
        "webhook automation",
        "n8n workflows",
        "Make.com automation",
        "Zapier automation",
        "automation integrations",
        "API integrations",
    ),
)

# F. Content creation / editing ----------------------------------------------
CONTENT = QueryGroup(
    key="content",
    title_ru="Создание и монтаж контента",
    title_en="Content creation and editing",
    queries_ru=(
        "видеомонтаж",
        "создание роликов",
        "автоматический монтаж",
        "массовое создание видео",
        "производство контента",
        "создание контента",
        "контент для соцсетей",
        "контент-фабрика",
        "фабрика контента",
        "монтаж видео",
        "монтаж reels",
        "монтаж shorts",
        "создание рилс",
        "создание шортс",
        "видео для TikTok",
        "CapCut",
        "DaVinci Resolve",
        "Premiere Pro",
        "нейросетевой монтаж",
        "AI видеомонтаж",
        "создание видео с нуля",
        "сценарии для видео",
    ),
    queries_en=(
        "Video Editing",
        "AI Video Editing",
        "Video Production",
        "Content Factory",
        "Content Creation",
        "Short Form Content",
        "Reels Automation",
        "Shorts Automation",
        "CapCut",
        "DaVinci Resolve",
        "Premiere Pro",
        "faceless content creation",
        "mass video production",
        "automated video editing",
        "AI video editing",
        "content creation workflow",
        "short form video",
        "reels creation",
        "shorts creation",
        "video content factory",
    ),
)

# G. Adjacent business / marketing topics ------------------------------------
MARKETING = QueryGroup(
    key="marketing",
    title_ru="Смежные направления",
    title_en="Adjacent business topics",
    queries_ru=(
        "заработок в интернете",
        "онлайн-бизнес",
        "партнёрский маркетинг",
        "партнерский маркетинг",
        "контент-маркетинг",
        "цифровые продукты",
        "пассивный доход",
        "удаленная работа",
        "фриланс",
        "создание digital-продуктов",
        "инфобизнес",
        "продвижение в соцсетях",
        "маркетинг в телеграм",
        "монетизация контента",
        "личный бренд",
        "запуск онлайн-школы",
    ),
    queries_en=(
        "Digital Marketing",
        "Affiliate Marketing",
        "Online Business",
        "Creator Economy",
        "Passive Income",
        "Online Entrepreneurship",
        "Content Marketing",
        "Digital Products",
        "content creator business",
        "digital product business",
        "social media marketing",
        "personal brand",
        "monetize content",
        "online course business",
        "creator monetization",
    ),
)

QUERY_GROUPS: tuple[QueryGroup, ...] = (
    YOUTUBE,
    YOUTUBE_AUTOMATION,
    AI,
    AI_AUTOMATION,
    AUTOMATION_TOOLS,
    CONTENT,
    MARKETING,
)

# Catalog/index queries.  Telegram has no complete public directory API, so
# these queries are used to find catalog posts and their outgoing channel links.
CATALOG_QUERIES_RU: tuple[str, ...] = (
    "каталог телеграм каналов",
    "каталог telegram каналов",
    "подборка телеграм каналов",
    "полезные телеграм каналы",
    "топ телеграм каналов",
    "база телеграм каналов",
    "индекс телеграм каналов",
    "telegram каталог",
    "каналы про нейросети",
    "телеграм каналы youtube",
    "телеграм каналы автоматизация",
    "каналы про искусственный интеллект",
    "каналы про видеомонтаж",
    "каналы про заработок",
    "tgstat",
    "telemetr",
)

CATALOG_QUERIES_EN: tuple[str, ...] = (
    "telegram channel directory",
    "telegram channels list",
    "best telegram channels",
    "telegram channel catalog",
    "list of telegram channels",
    "best AI telegram channels",
    "youtube telegram channels",
    "automation telegram channels",
    "telegram channels for creators",
    "telegram channels AI tools",
    "telegram channels n8n",
    "telegram channel index",
)

EXTRA_DISCOVERY_QUERIES: tuple[str, ...] = (
    "youtube automation telegram",
    "faceless youtube telegram channel",
    "ai automation telegram",
    "n8n telegram",
    "make.com telegram",
    "нейросети telegram",
    "автоматизация telegram",
    "видеомонтаж telegram",
    "заработок youtube telegram",
    "контент завод telegram",
)


def _dedupe(items: Iterable[str]) -> tuple[str, ...]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        value = " ".join(str(item).split())
        if not value:
            continue
        key = value.casefold()
        if key in seen:
            continue
        seen.add(key)
        result.append(value)
    return tuple(result)


def group_by_key(key: str) -> QueryGroup | None:
    for group in QUERY_GROUPS:
        if group.key.casefold() == key.casefold():
            return group
    return None


def query_groups() -> tuple[QueryGroup, ...]:
    return QUERY_GROUPS


def queries_for_group(key: str, language: str = "all") -> tuple[str, ...]:
    group = group_by_key(key)
    if not group:
        return ()
    return _dedupe(group.queries(language))


def core_queries(language: str = "all") -> tuple[str, ...]:
    items: list[str] = []
    for group in QUERY_GROUPS:
        items.extend(group.queries(language))
    return _dedupe(items)


def catalog_queries(language: str = "all") -> tuple[str, ...]:
    if language == "ru":
        return _dedupe(CATALOG_QUERIES_RU)
    if language == "en":
        return _dedupe(CATALOG_QUERIES_EN)
    return _dedupe(CATALOG_QUERIES_RU + CATALOG_QUERIES_EN)


def all_queries(
    language: str = "all",
    include_catalogs: bool = True,
    include_extras: bool = True,
) -> tuple[str, ...]:
    items: list[str] = list(core_queries(language))
    if include_catalogs:
        items.extend(catalog_queries(language))
    if include_extras:
        items.extend(EXTRA_DISCOVERY_QUERIES)
    return _dedupe(items)


def build_default_plan(
    language: str = "all",
    include_catalogs: bool = True,
    limit: int = 0,
) -> list[str]:
    """Return the default search plan, de-duplicated and optionally capped."""
    plan = list(all_queries(language=language, include_catalogs=include_catalogs))
    if limit and limit > 0:
        plan = plan[:limit]
    return plan


def query_stats() -> dict[str, int]:
    stats = {
        "groups": len(QUERY_GROUPS),
        "core": len(core_queries()),
        "catalogs": len(catalog_queries()),
        "extras": len(EXTRA_DISCOVERY_QUERIES),
    }
    stats["total"] = len(all_queries())
    return stats
