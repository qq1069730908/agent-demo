from __future__ import annotations

import re
from collections.abc import Iterable, Sequence


SEPARATOR_PATTERN = re.compile(r"[\s,，、;；/|]+")
LIST_MARKER_PATTERN = re.compile(r"^\s*(?:[-*]|\d{1,2}[.)、])\s*")
WHITESPACE_PATTERN = re.compile(r"\s+")


def contains_cjk(value: str) -> bool:
    return any("\u4e00" <= char <= "\u9fff" for char in value)


def normalize_whitespace(value: str) -> str:
    return WHITESPACE_PATTERN.sub(" ", str(value or "")).strip()


def normalize_text(value: str) -> str:
    normalized = str(value or "")
    normalized = normalized.replace("\r\n", "\n").replace("\r", "\n")
    normalized = normalized.replace("\u3000", " ")
    normalized = normalize_whitespace(normalized)
    return normalized


def normalize_for_match(value: str) -> str:
    return normalize_text(value).lower()


def split_phrases(value: str) -> list[str]:
    phrases: list[str] = []
    for item in SEPARATOR_PATTERN.split(str(value or "")):
        normalized = normalize_text(item)
        if not normalized or normalized in phrases:
            continue
        phrases.append(normalized)
    return phrases


def dedupe_list(values: Iterable[str]) -> list[str]:
    unique: list[str] = []
    seen: set[str] = set()
    for value in values:
        normalized = normalize_text(value)
        if not normalized:
            continue
        key = normalized.lower()
        if key in seen:
            continue
        seen.add(key)
        unique.append(normalized)
    return unique


def strip_list_marker(value: str) -> str:
    return LIST_MARKER_PATTERN.sub("", str(value or "")).strip()


def ensure_sentence_ending(value: str) -> str:
    normalized = normalize_text(value)
    if not normalized:
        return normalized
    if contains_cjk(normalized):
        return normalized if normalized.endswith(("。", "！", "？")) else f"{normalized}。"
    return normalized if normalized.endswith((".", "!", "?")) else f"{normalized}."


def bulletize_text(value: str, max_points: int = 6) -> list[str]:
    normalized = str(value or "").replace("\r", "").strip()
    if not normalized:
        return []

    lines = [strip_list_marker(line) for line in normalized.split("\n")]
    lines = [normalize_text(line) for line in lines if normalize_text(line)]
    if len(lines) >= 2:
        return [ensure_sentence_ending(line) for line in lines[:max_points]]

    sentence_pattern = r"[。！？.!?；;]"
    segments = [normalize_text(strip_list_marker(item)) for item in re.split(sentence_pattern, normalized)]
    segments = [item for item in segments if len(item) >= 4]
    if len(segments) >= 2:
        return [ensure_sentence_ending(item) for item in segments[:max_points]]

    return [ensure_sentence_ending(normalized)]


def safe_truncate(value: str, limit: int) -> str:
    normalized = str(value or "").strip()
    if len(normalized) <= limit:
        return normalized
    clipped = normalized[: max(0, limit - 1)].rstrip()
    return f"{clipped}…"


def collect_keywords(*sources: str, limit: int = 20) -> list[str]:
    keywords: list[str] = []
    for source in sources:
        text = normalize_for_match(source)
        if not text:
            continue
        if text not in keywords:
            keywords.append(text)
        for part in split_phrases(text):
            normalized = normalize_for_match(part)
            if len(normalized) < 2:
                continue
            if normalized not in keywords:
                keywords.append(normalized)
        if len(keywords) >= limit:
            break
    return keywords[:limit]


def overlap_count(text: str, keywords: Sequence[str]) -> int:
    normalized = normalize_for_match(text)
    return sum(1 for keyword in keywords if keyword and keyword in normalized)
