from __future__ import annotations

import re
from typing import Iterable

from src.config.tools import (
    CITY_ALIASES,
    EXCLUDED_TITLE_KEYWORDS,
    REQUIRED_TOOLS,
    TARGET_TITLE_KEYWORDS,
)


def normalize_text(value: str | None) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def contains_target_title(
    title: str,
    keywords: Iterable[str] = TARGET_TITLE_KEYWORDS,
    excluded_keywords: Iterable[str] = EXCLUDED_TITLE_KEYWORDS,
) -> bool:
    normalized = normalize_text(title).lower()
    if any(
        re.search(
            r"(?<![a-zа-яіїєґ0-9])" + re.escape(keyword.lower()) + r"(?![a-zа-яіїєґ0-9])",
            normalized,
        )
        for keyword in excluded_keywords
    ):
        return False
    return any(keyword.lower() in normalized for keyword in keywords)


def detect_language(text: str) -> str:
    normalized = normalize_text(text)
    if not normalized:
        return "unknown"

    ukrainian_markers = len(re.findall(r"[іїєґІЇЄҐ]", normalized))
    cyrillic_count = len(re.findall(r"[а-яА-ЯіїєґІЇЄҐ]", normalized))
    latin_count = len(re.findall(r"[a-zA-Z]", normalized))

    if cyrillic_count == 0 and latin_count == 0:
        return "unknown"
    if cyrillic_count > latin_count * 0.35:
        return "ukrainian" if ukrainian_markers else "russian_or_ukrainian"
    return "english"


def detect_tools(text: str, tools: Iterable[str] = REQUIRED_TOOLS) -> list[str]:
    found: list[str] = []
    haystack = normalize_text(text).lower()
    for tool in tools:
        pattern = r"(?<![a-zа-яіїєґ0-9])" + re.escape(tool.lower()) + r"(?![a-zа-яіїєґ0-9])"
        if re.search(pattern, haystack, flags=re.IGNORECASE):
            canonical = "Numpy" if tool.lower() == "numpy" else tool
            if canonical not in found:
                found.append(canonical)
    return found


def detect_booking(text: str) -> str:
    return "бронювання" if "бронювання" in normalize_text(text).lower() else "None"


def parse_city_filters(city_filter: str | Iterable[str]) -> list[str]:
    if isinstance(city_filter, str):
        raw_values = re.split(r"[,;|]", city_filter)
    else:
        raw_values = list(city_filter)
    return [normalize_text(value) for value in raw_values if normalize_text(value)]


def city_matches(city: str, city_filter: str | Iterable[str]) -> bool:
    filters = parse_city_filters(city_filter)
    if not filters:
        return True
    normalized_city = normalize_text(city).lower()
    for filter_value in filters:
        normalized_filter = filter_value.lower()
        aliases = CITY_ALIASES.get(normalized_filter, {normalized_filter})
        if any(alias in normalized_city for alias in aliases):
            return True
    return False


def is_relevant_vacancy(vacancy: dict, city_filter: str | Iterable[str]) -> bool:
    if not vacancy.get("url"):
        return False
    if not contains_target_title(vacancy.get("name_vacancies", "")):
        return False
    return city_matches(vacancy.get("city", ""), city_filter)
