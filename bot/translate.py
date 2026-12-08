"""Автоматический перевод объявлений коммунальных служб на узбекский (латиница),
чтобы на сайте посты показывались на двух языках сразу.

Используем бесплатный GoogleTranslator из deep-translator (без API-ключа — это
обёртка над веб-интерфейсом Google Translate, поэтому возможны сбои/лимиты при
большой нагрузке; при любой ошибке просто возвращаем None, и объявление
сохраняется без узбекского перевода, а не ломает сохранение оригинала).

Важно: автоматический перевод не идеален, особенно для казённых формулировок
коммунальных служб — качество и стилистику узбекского текста нужно время от
времени проверять вручную (носителем языка), это не заменяет человека полностью.
"""

import logging
import re

from deep_translator import GoogleTranslator

logger = logging.getLogger(__name__)

# Google иногда отдаёт узбекский кириллицей вместо латиницы (старая локаль) —
# подстраховываемся транслитерацией, если в результате перевода вдруг
# встретилась кириллица.
_CYRILLIC_RE = re.compile(r"[а-яёЁ]")

_CYR_TO_LAT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo",
    "ж": "j", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "x", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sh", "ъ": "",
    "ь": "", "э": "e", "ю": "yu", "я": "ya", "ў": "o'", "қ": "q", "ғ": "g'",
    "ҳ": "h",
}


def _transliterate_cyrillic_to_latin(text: str) -> str:
    result = []
    for ch in text:
        lower = ch.lower()
        if lower in _CYR_TO_LAT:
            replacement = _CYR_TO_LAT[lower]
            if ch.isupper() and replacement:
                replacement = replacement[0].upper() + replacement[1:]
            result.append(replacement)
        else:
            result.append(ch)
    return "".join(result)


def translate_to_uz(text: str) -> str | None:
    """Переводит текст на узбекский (латиница). Возвращает None при сбое."""
    try:
        translated = GoogleTranslator(source="ru", target="uz").translate(text)
    except Exception:
        logger.exception("Не удалось перевести объявление на узбекский")
        return None

    if not translated:
        return None

    if _CYRILLIC_RE.search(translated):
        translated = _transliterate_cyrillic_to_latin(translated)

    return translated
