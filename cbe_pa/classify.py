"""발령 목록을 고른 지역의 칸별 전입·전출 줄로 나누고 정렬한다(설계 8.2~8.7절)."""

from __future__ import annotations

import datetime as _dt
import re
from collections import Counter
from dataclasses import dataclass

from .agencies import AgencyTable, looks_regional, order_key, region_of, regions_in_text, strip_tags
from .notice import Appointment
from .ordering import BLOCK_ORDER, KIND_ALIASES, KIND_ORDER, is_known_kind, kind_index
from .rank import Rank, parse_rank
from .sentence import appointed_rank, is_known_staying, is_leaving, summarize, work_dept

CHECK_SERIES = "처음 보는 직렬"
CHECK_KIND = "처음 보는 발령 유형"
CHECK_HEADING = "처음 보는 급수 구분"
CHECK_RANK = "직급 해석 실패"
CHECK_UNCLEAR = "발령 성격 불명확"

_GRADE_HEADINGS = ("5급 이상", "6급", "7급 이하")
_SPECIAL_HEADINGS = {"연구사": "기록연구사", "임기제": "임기제", "지방전문경력관": "전문경력관", "별정직": "별정직"}
_RETIRE_PREP_TAG = re.compile(r"\s*\(퇴직준비교육 파견중\)")
_DATE = re.compile(r"(\d{4})\.(\d{2})\.(\d{2})\.")


@dataclass(frozen=True)
class Line:
    kind: str
    dept: str
    rank: str
    name: str
    note: str
    checks: tuple[str, ...]


@dataclass(frozen=True)
class BlockResult:
    key: str
    title_in: str
    title_out: str
    incoming: list[Line]
    outgoing: list[Line]


@dataclass(frozen=True)
class Summary:
    title_date: str
    blocks: list[BlockResult]
    check_count: int
    check_reasons: dict[str, int]
    missing_agencies: list[str]


def _title_date(appts: list[Appointment]) -> tuple[str, str]:
    """(원래 형식 YYYY.MM.DD., 제목 형식 YYYY. M. D.) — 가장 많이 나온 임용일자, 없으면 오늘."""
    dates = [a.date for a in appts if _DATE.fullmatch(a.date)]
    if dates:
        counts = Counter(dates)
        best = max(counts.values())
        raw = next(d for d in dates if counts[d] == best)
        y, m, d = (int(x) for x in _DATE.fullmatch(raw).groups())
    else:
        today = _dt.date.today()
        y, m, d = today.year, today.month, today.day
        raw = f"{y:04d}.{m:02d}.{d:02d}."
    return raw, f"{y}. {m}. {d}."


def _display_rank(a: Appointment) -> Rank:
    if a.to is not None and a.to.rank:
        return parse_rank(a.to.rank)
    promoted = appointed_rank(a.to_sentence) if a.to is None else None
    return parse_rank(promoted or a.current.rank)


def _block_key(heading: str, rank: Rank) -> tuple[str, bool]:
    """(칸 이름, 처음 보는 급수 구분인지)."""
    if heading in _GRADE_HEADINGS:
        return f"{rank.group or 1}그룹 {heading}", False
    if heading in _SPECIAL_HEADINGS:
        return _SPECIAL_HEADINGS[heading], False
    return heading, True


def _with_date(note: str, a: Appointment, title_raw: str) -> str:
    if a.date and a.date != title_raw:
        note = f"{note} [{a.date}]"
    if a.date_note:
        note = f"{note} {a.date_note}"
    return " ".join(note.split())


def _missing_agencies(appts: list[Appointment], table: AgencyTable) -> list[str]:
    out: list[str] = []
    for a in appts:
        depts = [a.current.dept]
        if a.to is not None:
            depts.append(a.to.dept)
        else:
            depts.append(work_dept(a.to_sentence) or "")
        for d in depts:
            if d and looks_regional(d) and region_of(d, table) is None:
                words = strip_tags(d).split()
                name = words[0] if words else d
                if name not in out:
                    out.append(name)
    return out


def summarize_region(appts: list[Appointment], region: str, table: AgencyTable) -> Summary:
    title_raw, title_date = _title_date(appts)
    extra_kinds: list[str] = []
    for a in appts:
        if KIND_ALIASES.get(a.kind, a.kind) not in KIND_ORDER and a.kind not in extra_kinds:
            extra_kinds.append(a.kind)

    incoming: dict[str, list[tuple[tuple, Line]]] = {}
    outgoing: dict[str, list[tuple[tuple, Line]]] = {}
    seen_keys: list[str] = []

    for a in appts:
        rank = _display_rank(a)
        key, new_heading = _block_key(a.grade_heading, rank)
        checks: list[str] = []
        if not rank.parsed:
            checks.append(CHECK_RANK)
        elif not rank.known_series:
            checks.append(CHECK_SERIES)
        if not is_known_kind(a.kind):
            checks.append(CHECK_KIND)
        if new_heading:
            checks.append(CHECK_HEADING)

        to_dept = a.to.dept if a.to is not None else (work_dept(a.to_sentence) or "")
        cur_in = region_of(a.current.dept, table) == region
        if to_dept:
            go_in = region_of(to_dept, table) == region
            go_out = cur_in
        elif is_leaving(a.kind, a.to_sentence):
            go_in, go_out = False, cur_in
        else:
            go_in = go_out = cur_in or region in regions_in_text(a.to_sentence, table)
            if go_in and not is_known_staying(a.kind, a.to_sentence):
                checks.append(CHECK_UNCLEAR)
        if not (go_in or go_out):
            continue

        kind = "자체전보" if a.kind == "전보" and go_in and go_out else a.kind
        summary = summarize(a.to_sentence) if a.to is None else ""
        k_index = kind_index(a.kind, extra_kinds)
        if key not in seen_keys:
            seen_keys.append(key)

        if go_in:
            dept = to_dept or summary
            note = "" if a.current.dept == "신규임용" else a.current.dept
            line = Line(kind, dept, rank.label, a.name, _with_date(note, a, title_raw), tuple(checks))
            sort = (rank.sort_key, k_index, order_key(dept, region, table), a.name)
            incoming.setdefault(key, []).append((sort, line))
        if go_out:
            dept = " ".join(_RETIRE_PREP_TAG.sub("", a.current.dept).split())
            if a.to is not None:
                note = a.to.dept
            elif to_dept:
                note = to_dept if summary in ("", to_dept) else f"{to_dept} {summary}"
            else:
                note = summary
            line = Line(kind, dept, rank.label, a.name, _with_date(note, a, title_raw), tuple(checks))
            sort = (rank.sort_key, k_index, order_key(dept, region, table), a.name)
            outgoing.setdefault(key, []).append((sort, line))

    order = [k for k in BLOCK_ORDER if k in seen_keys] + [k for k in seen_keys if k not in BLOCK_ORDER]
    blocks: list[BlockResult] = []
    reasons: Counter[str] = Counter()
    check_count = 0
    for key in order:
        ins = [line for _, line in sorted(incoming.get(key, []), key=lambda x: x[0])]
        outs = [line for _, line in sorted(outgoing.get(key, []), key=lambda x: x[0])]
        if not ins and not outs:
            continue
        for line in ins + outs:
            if line.checks:
                check_count += 1
                reasons.update(line.checks)
        blocks.append(BlockResult(key, f"[ {key} 전입 ]", f"[ {key} 전출 ]", ins, outs))

    return Summary(title_date, blocks, check_count, dict(reasons), _missing_agencies(appts, table))
