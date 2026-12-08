"""Лучшее-из-возможного извлечение адреса из поста коммунальной службы и его
геокодинг в координаты — чтобы официальные объявления (из зарегистрированных
каналов/групп) появлялись на карте как отдельный тип точки (source='channel'),
а не только в текстовой ленте /announcements.

Намеренно консервативно: если в тексте не нашлось ничего похожего на адрес,
или геокодер ничего не вернул — функция отдаёт None, и пост остаётся только в
текстовой ленте, без точки на карте. Ложное "не нашли" безопаснее, чем точка
в неправильном месте.

Формат постов коммунальных служб у разных каналов будет отличаться — эти
правила извлечения адреса почти наверняка потребуется донастроить после того,
как накопятся реальные примеры сообщений.
"""

import logging
import re
import time

import httpx

logger = logging.getLogger(__name__)

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
CITY_SUFFIX = ", Angren, Uzbekistan"
USER_AGENT = "angrensignal-geocoder/1.0 (https://angrensignal.vercel.app)"

_last_request_monotonic = 0.0


def _respect_nominatim_rate_limit() -> None:
    """Nominatim просит не чаще 1 запроса в секунду."""
    global _last_request_monotonic
    elapsed = time.monotonic() - _last_request_monotonic
    if elapsed < 1.0:
        time.sleep(1.0 - elapsed)
    _last_request_monotonic = time.monotonic()


# Ищем кусок текста рядом со словами-маркерами адреса (улица/квартал/массив/
# махалля — в русском и узбекском написании).
_ADDRESS_HINT_RE = re.compile(
    r"(?:ул\.?|улица|массив|мавзе|mavze|mahalla|маҳалла|махалля|"
    r"ko[’'`]?chasi|kochasi|кўча|куча|кв\.?\s*\d+)"
    r"[^\n,.;:]{0,60}",
    re.IGNORECASE,
)

_CATEGORY_KEYWORDS = {
    "light": ("свет", "электр", "yorug", "svet", "elektr", "ток", "tok"),
    "gas": ("газ", "gaz"),
    "water": ("вода", "suv", "вод"),
    "heating": ("отоплен", "тепло", "isitish", "issiq"),
}


def infer_category(source_label: str) -> str:
    """Определяет категорию проблемы по метке источника (например «Свет»/«Газ»,
    заданной администратором через /register_source или resolve_sources.py)."""
    low = source_label.lower()
    for category, keywords in _CATEGORY_KEYWORDS.items():
        if any(keyword in low for keyword in keywords):
            return category
    return "other"


def extract_address_snippet(text: str) -> str | None:
    match = _ADDRESS_HINT_RE.search(text)
    if not match:
        return None
    return match.group(0).strip()


def geocode(text: str) -> tuple[float, float] | None:
    """Пытается определить координаты по тексту поста. None, если не удалось."""
    snippet = extract_address_snippet(text)
    if snippet is None:
        return None

    _respect_nominatim_rate_limit()
    try:
        response = httpx.get(
            NOMINATIM_URL,
            params={"q": f"{snippet}{CITY_SUFFIX}", "format": "json", "limit": 1},
            headers={"User-Agent": USER_AGENT},
            timeout=10,
        )
        response.raise_for_status()
        results = response.json()
    except Exception:
        logger.exception("Геокодинг не удался для фрагмента %r", snippet)
        return None

    if not results:
        return None

    try:
        return float(results[0]["lat"]), float(results[0]["lon"])
    except (KeyError, ValueError, TypeError):
        return None
