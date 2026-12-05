"""직급 문자열 해석: 직렬, 급, 그룹, 표시 이름, 정렬 키(설계 6절, 8.4절, 8.5절)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .ordering import SERIES_GROUP1, SERIES_GROUP2

# 직급 낱말 → (급 표시, 급 순서). 긴 낱말부터 맞춘다.
_GRADES = (
    ("서기보시보", "9급 시보", 8),
    ("부이사관", "3급", 1),
    ("이사관", "2급", 0),
    ("서기관", "4급", 2),
    ("사무관", "5급", 3),
    ("주사보", "7급", 5),
    ("서기보", "9급", 7),
    ("주사", "6급", 4),
    ("서기", "8급", 6),
)
_NO_SERIES_GRADES = ("2급", "3급", "4급")
_SERIES_ALIASES = {"교육행정": "교행", "사무운영": "사무"}
_SERIES_LABELS = {"교행": "행정"}
_UNKNOWN_SERIES_POS = 900
_FAILED_KEY = (99, 999, 0, "")


@dataclass(frozen=True)
class Rank:
    raw: str
    series: str
    label: str
    group: int
    sort_key: tuple
    known_series: bool
    parsed: bool


def _series_pos(series: str) -> int:
    if series == "":
        return 0
    if series in SERIES_GROUP1:
        return SERIES_GROUP1.index(series)
    if series in SERIES_GROUP2:
        return len(SERIES_GROUP1) + SERIES_GROUP2.index(series)
    return _UNKNOWN_SERIES_POS


def _special(raw: str, body: str, term: str) -> Rank | None:
    """연구사·전문경력관·별정직."""
    compact = body.replace(" ", "")
    suffix = f"({term})" if term else ""
    m = re.fullmatch(r"(\w*?)(연구관|연구사)", compact)
    if m:
        order = 10 if m.group(2) == "연구관" else 11
        return Rank(raw, "연구사", compact + suffix, 0, (order, 0, 0, term), True, True)
    m = re.fullmatch(r"전문경력관([가-힣])군", compact)
    if m:
        order = 20 + "가나다라마".find(m.group(1)) if m.group(1) in "가나다라마" else 29
        return Rank(raw, "전문경력관", f"전문경력관 {m.group(1)}군{suffix}", 0, (order, 0, 0, term), True, True)
    m = re.fullmatch(r"별정직(\d+)급상당", compact)
    if m:
        return Rank(raw, "별정직", f"별정직 {m.group(1)}급상당{suffix}", 0,
                    (30 + int(m.group(1)), 0, 0, term), True, True)
    return None


def parse_rank(raw: str) -> Rank:
    text = " ".join(raw.split())
    body = text[2:] if text.startswith("지방") else text
    term = ""
    m = re.search(r"\(([^)]*)\)\s*$", body)
    if m:
        term = m.group(1).strip()
        body = body[:m.start()]
    body = body.strip()

    special = _special(raw, body, term)
    if special:
        return special

    compact = body.replace(" ", "")
    for word, grade_label, grade_order in _GRADES:
        if compact.endswith(word):
            prefix = compact[: -len(word)]
            series = _SERIES_ALIASES.get(prefix, prefix)
            known = series == "" or series in SERIES_GROUP1 or series in SERIES_GROUP2
            group = 2 if series in SERIES_GROUP2 else 1
            if grade_label in _NO_SERIES_GRADES or series == "":
                label = grade_label
            else:
                label = f"{_SERIES_LABELS.get(series, series)} {grade_label}"
            if term:
                label += f"({term})"
            return Rank(raw, series, label, group, (grade_order, _series_pos(series), 0, term), known, True)

    return Rank(raw, "", text or raw, 1, _FAILED_KEY, False, False)
