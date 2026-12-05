"""공통 문서 모델에서 발령 목록을 뽑는다(설계 5절, 8.1절)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .docmodel import Block, Paragraph, Table, TextBox
from .errors import AppError

_DATE = re.compile(r"\d{4}\.\d{2}\.\d{2}\.")


@dataclass(frozen=True)
class Post:
    rank: str
    position: str
    dept: str


@dataclass(frozen=True)
class Appointment:
    grade_heading: str
    kind: str
    serial: int
    name: str
    to: Post | None
    to_sentence: str
    current: Post
    date: str
    date_note: str


@dataclass(frozen=True)
class _Columns:
    serial: int | None   # 일련번호·임용일자 열은 없어도 읽는다
    name: int
    date: int | None
    to_start: int
    to_end: int          # 임용사항 범위 끝(포함하지 않음)
    to: dict[str, int]   # 직급·직위·부서 → 열
    current: dict[str, int]


def _text(t: Table, row: int, col: int) -> str:
    c = t.cell_at(row, col)
    return c.text if c else ""


def _sub_columns(t: Table, start: int, end: int) -> dict[str, int]:
    """상위 머리글 범위 안에서 1행 하위 머리글(직급·직위·부서)의 열."""
    out: dict[str, int] = {}
    for col in range(start, end):
        label = _text(t, 1, col).replace(" ", "")
        if label in ("직급", "직위", "부서") and label not in out:
            out[label] = col
    return out


_SERIAL_LABELS = ("연번", "순번", "번호")
_DATE_LABELS = ("임용일자", "발령일자", "임용일", "발령일")


def _columns(t: Table) -> _Columns | None:
    """발령 표면 열 배치, 0행에 성명이 없으면 None.

    성명은 있는데 임용사항·현직 머리글을 못 찾으면 그 표 사람들이 조용히 빠지지 않도록 AppError."""
    if t.rows < 2:
        return None
    serial = name = date = None
    to_range = cur_range = None
    col = 0
    while col < t.cols:
        cell = t.cell_at(0, col)
        if cell is None:
            col += 1
            continue
        label = cell.text.replace(" ", "")
        span = range(cell.col, cell.col + cell.col_span)
        if label.startswith("일련") or label in _SERIAL_LABELS:
            serial = cell.col
        elif label == "성명":
            name = cell.col
        elif label == "임용사항":
            to_range = span
        elif label == "현직":
            cur_range = span
        elif label in _DATE_LABELS:
            date = cell.col
        col = cell.col + cell.col_span
    if name is None:
        return None
    if to_range is None or cur_range is None:
        labels = " / ".join(dict.fromkeys(c.text.strip() for c in t.cells if c.row == 0 and c.text.strip()))
        raise AppError("인사발령서 확인",
                       f"인사발령 표의 머리글을 알아보지 못했습니다.\n머리글: {labels}\n"
                       "임용사항·현직 머리글이 있는 충북교육청 인사발령서인지 확인해 주세요.")
    return _Columns(serial, name, date, to_range.start, to_range.stop,
                    _sub_columns(t, to_range.start, to_range.stop),
                    _sub_columns(t, cur_range.start, cur_range.stop))


def _post(t: Table, row: int, cols: dict[str, int]) -> Post:
    def get(key: str) -> str:
        return _text(t, row, cols[key]) if key in cols else ""
    return Post(get("직급"), get("직위"), get("부서"))


def _serial(s: str) -> int:
    m = re.search(r"\d+", s)
    return int(m.group()) if m else 0


def _rows(t: Table, cols: _Columns, heading: str, kind: str) -> list[Appointment]:
    out: list[Appointment] = []
    for row in range(2, t.rows):
        name = _text(t, row, cols.name)
        first = t.cell_at(row, cols.to_start)
        sentence_row = (first is not None and first.col == cols.to_start
                        and first.col + first.col_span >= cols.to_end and cols.to_end - cols.to_start > 1)
        if sentence_row:
            to, sentence = None, first.text
        else:
            to, sentence = _post(t, row, cols.to), ""
        raw_date = _text(t, row, cols.date) if cols.date is not None else ""
        m = _DATE.search(raw_date)
        if m:
            date = m.group()
            note = (raw_date[:m.start()] + raw_date[m.end():]).strip()
        else:
            date, note = "", raw_date.strip()
        out.append(Appointment(heading, kind, _serial(_text(t, row, cols.serial) if cols.serial is not None else ""), name, to, sentence,
                               _post(t, row, cols.current), date, note))
    return out


def parse_notice(blocks: list[Block]) -> list[Appointment]:
    heading = ""
    kind = ""
    found = False
    out: list[Appointment] = []
    for b in blocks:
        if isinstance(b, Paragraph):
            if b.text.startswith("□"):
                heading = b.text[1:].strip()
        elif isinstance(b, TextBox):
            kind = b.text.strip()
        elif isinstance(b, Table):
            cols = _columns(b)
            if cols is None:
                continue
            found = True
            out.extend(_rows(b, cols, heading, kind))
    if not found:
        raise AppError("인사발령서 확인",
                       "인사발령 표(일련번호·성명·임용사항·현직·임용일자)를 찾지 못했습니다.\n"
                       "충북교육청 인사발령서가 맞는지 확인해 주세요.")
    return out
