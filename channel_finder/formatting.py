"""HTML formatting helpers for in-chat channel browsing.

Telegram messages use HTML parse mode, so every title/description coming from
Telegram must be escaped.  The helpers accept both ``aiosqlite.Row`` objects and
plain mappings, which keeps them easy to unit-test.
"""

from __future__ import annotations

import html
from datetime import datetime

PAGE_SIZE = 5

CATEGORY_ICONS = {
    "Основной": "🎯",
    "Смежный": "🔗",
    "Периодический": "🕒",
    "Нерелевантный": "🚫",
}

LANGUAGE_LABELS = {
    "RU": "🇷🇺 RU",
    "EN": "🇬🇧 EN",
    "MULTI": "🌐 MULTI",
    "OTHER": "🌍 OTHER",
    "UNKNOWN": "❔ UNKNOWN",
}

SORT_LABELS = {
    "rel": "по релевантности",
    "new": "сначала новые",
    "subs": "по подписчикам",
    "title": "по названию",
}


def _value(row, key: str, default=None):
    try:
        return row[key]
    except (KeyError, IndexError, TypeError):
        return default


def esc(value) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def format_number(value) -> str:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return ""
    if number >= 1_000_000:
        return f"{number / 1_000_000:.1f}M"
    if number >= 1_000:
        return f"{number / 1_000:.1f}K"
    return str(number)


def short_date(value) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    try:
        moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
        return moment.strftime("%d.%m.%Y")
    except ValueError:
        return text[:10]


def compact(value, limit: int = 180) -> str:
    text = " ".join(str(value or "").split())
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def category_label(category) -> str:
    if not category:
        return "—"
    return f"{CATEGORY_ICONS.get(category, '•')} {category}"


def language_label(language) -> str:
    if not language:
        return ""
    return LANGUAGE_LABELS.get(language, str(language))


def channel_url(row) -> str:
    url = _value(row, "url")
    if url:
        return str(url)
    username = _value(row, "username")
    return f"https://t.me/{username}" if username else ""


def channel_card(row, index: int) -> str:
    """One compact card used inside /list and /find results."""
    username = (_value(row, "username") or "").strip()
    url = channel_url(row)
    title = esc(_value(row, "title") or username or "Без названия")
    if url:
        title_html = f'<b><a href="{esc(url)}">{title}</a></b>'
    else:
        title_html = f"<b>{title}</b>"

    meta = [category_label(_value(row, "category"))]
    score = _value(row, "relevance_score")
    if score:
        meta.append(f"{int(score)}/100")
    language = _value(row, "language")
    if language:
        meta.append(language_label(language))
    subscribers = _value(row, "subscribers")
    if subscribers:
        meta.append(f"👥 {format_number(subscribers)}")

    lines = [f"{index}. {title_html}", " · ".join(meta)]

    description = compact(_value(row, "description"), 180)
    if description:
        lines.append(esc(description))

    if username:
        lines.append(f'<a href="https://t.me/{esc(username)}">@{esc(username)}</a>')
    last_post = short_date(_value(row, "last_post_at"))
    if last_post:
        lines.append(f"Последний пост: {esc(last_post)}")
    return "\n".join(lines)


def list_header(
    category: str,
    language: str,
    sort: str,
    page: int,
    pages: int,
    total: int,
) -> str:
    start = page * PAGE_SIZE + 1
    end = min(total, (page + 1) * PAGE_SIZE)
    return (
        f"📚 <b>Каналы {start}–{end} из {total}</b>\n"
        f"{esc(category)} · {esc(language)} · {esc(SORT_LABELS.get(sort, sort))}"
    )


def channel_details(row) -> str:
    """Full card used by /channel, /random and manual refresh."""
    username = (_value(row, "username") or "").strip()
    url = channel_url(row)
    title = esc(_value(row, "title") or username or "Без названия")

    lines = [f"<b>{title}</b>"]
    if username:
        lines.append(f'<code>@{esc(username)}</code>')
    if url:
        lines.append(f'Ссылка: <a href="{esc(url)}">{esc(url)}</a>')
    lines.append("")
    lines.append(f"Категория: {category_label(_value(row, 'category'))}")
    lines.append(f"Релевантность: {int(_value(row, 'relevance_score') or 0)}/100")
    if _value(row, "language"):
        lines.append(f"Язык: {language_label(_value(row, 'language'))}")
    if _value(row, "subscribers"):
        lines.append(f"Подписчики: {format_number(_value(row, 'subscribers'))}")
    if _value(row, "posts_count"):
        lines.append(f"Проанализировано постов: {int(_value(row, 'posts_count') or 0)}")
    if _value(row, "last_post_at"):
        lines.append(f"Последний пост: {esc(short_date(_value(row, 'last_post_at')))}")
    if _value(row, "discovered_at"):
        lines.append(f"Добавлен: {esc(short_date(_value(row, 'discovered_at')))}")
    if _value(row, "last_checked"):
        lines.append(f"Проверен: {esc(short_date(_value(row, 'last_checked')))}")
    if _value(row, "source"):
        lines.append(f"Источник: {esc(compact(_value(row, 'source'), 120))}")
    status = _value(row, "status") or "active"
    lines.append(f"Статус: {'активен' if status == 'active' else 'в архиве'}")

    reason = _value(row, "relevance_reason")
    if reason:
        lines.extend(["", f"<b>Почему:</b> {esc(compact(reason, 700))}"])

    content = _value(row, "content")
    if content:
        lines.extend(
            ["", "<b>Последние посты:</b>", esc(compact(content, 700))]
        )
    return "\n".join(lines)
