"""직제 자료: 지역별 직제순 이름 목록, xlsx 읽기·쓰기, 합치기(설계 2~4절)."""

from __future__ import annotations

import json
import unicodedata
from functools import lru_cache
from pathlib import Path

import openpyxl

from .errors import AppError
from .paths import bundled_orgs

OrgData = dict[str, list[str]]   # 지역 → 직제순 이름. 지역 순서 = 삽입 순서

_FILE = "기관현황.xlsx"
_SHEET = "기관현황"
_HEADER = ("지역", "기관·부서")


def _read_common(path: Path) -> tuple[OrgData, tuple[str, ...]]:
    """공통 직제 데이터(cbe_orgs 저장소의 orgs.json): (직제, 부서 이름의 끝말)."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        orgs = {r["name"]: list(r["orgs"]) for r in data["regions"]}
        endings = tuple(data["dept_endings"])
        if not orgs or not endings:
            raise ValueError("직제가 비어 있습니다.")
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise AppError("기본 직제 오류", f"기본 직제를 읽지 못했습니다.\n{path}") from e
    return orgs, endings


def read_default(path: Path) -> OrgData:
    return _read_common(path)[0]


@lru_cache(maxsize=None)
def _dept_endings() -> tuple[str, ...]:
    return _read_common(bundled_orgs())[1]


def is_dept(name: str) -> bool:
    """지원청 부서인지. 아니면 기관이다."""
    return name.endswith(_dept_endings())


def clean_name(name: str) -> str:
    """제어 문자·탭을 공백으로, 연속 공백은 하나로 바꾸고 앞뒤 공백을 없앤다."""
    return " ".join("".join(" " if unicodedata.category(c) in ("Cc", "Cs") else c for c in name).split())


def _cell(row: tuple, i: int) -> str:
    v = row[i] if i < len(row) else None
    return "" if v is None else clean_name(str(v))


def from_rows(rows: list[tuple], file: str = _FILE) -> OrgData:
    """1행(제목)을 포함한 줄들. 두 열(지역, 기관·부서)과 세 열(지역, 기관, 부서) 양식을 받는다.

    file은 안내 문구에 쓸 파일 이름이다.
    """
    header = rows[0] if rows else ()
    if "부서" in _cell(header, 1) and "기관" in _cell(header, 2):
        raise AppError("엑셀 양식 확인",
                       f"{file}가 예전 양식입니다. (B열: 부서명, C열: 기관명)\n"
                       "B열과 C열을 서로 맞바꿔 B열에 기관(학교)명, C열에 부서명이 오도록 저장해주세요.")
    if max((len(r) for r in rows), default=0) < 2:
        raise AppError("엑셀 형식 오류", f"{file}의 A열(지역명), B열(기관·부서명) 형식이 아닙니다.")

    three = "부서" in _cell(header, 2) or any(_cell(row, 2) for row in rows[1:])
    columns: dict[str, tuple[list[str], list[str]]] = {}   # 지역 → (B열, C열)
    region = ""
    for row in rows[1:]:
        region = _cell(row, 0) or region
        if not region:
            continue
        b, c = columns.setdefault(region, ([], []))
        if _cell(row, 1):
            b.append(_cell(row, 1))
        if _cell(row, 2):
            c.append(_cell(row, 2))
    if not columns:
        raise AppError("엑셀 형식 오류", f"{file}의 A열(2행부터)에서 지역명을 찾지 못했습니다.")

    orgs: OrgData = {}
    for region, (b, c) in columns.items():
        if three:   # 교육지원청 → 지원청 부서 → 기관
            b = ([n for n in b if "교육지원청" in n] + c
                 + [n for n in b if "교육지원청" not in n])
        orgs[region] = list(dict.fromkeys(b))
    return orgs


def read_xlsx(path: Path) -> OrgData:
    path = Path(path)
    if not path.exists():
        raise AppError("파일 없음", f"{path.name} 파일이 존재하지 않습니다.")
    try:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            ws = wb[_SHEET] if _SHEET in wb.sheetnames else wb.worksheets[0]
            ws.reset_dimensions()   # 다른 프로그램이 저장한 시트 크기 정보가 틀려도 끝까지 읽기
            rows = list(ws.iter_rows(values_only=True))
        finally:
            wb.close()
    except PermissionError as e:
        raise AppError("파일 열림 오류",
                       f"'{path.name}' 파일을 읽을 수 없습니다.\n엑셀에서 열려 있다면 저장 후 닫고 다시 시도해주세요.") from e
    except Exception as e:
        raise AppError("엑셀 읽기 오류", f"'{path.name}' 분석 중 오류가 발생했습니다.\n{e}") from e
    return from_rows(rows, path.name)


def write_xlsx(path: Path, orgs: OrgData) -> None:
    """두 열 양식으로 쓴다. 이름이 없는 지역도 한 줄 남긴다."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = _SHEET
    ws.append(_HEADER)
    for region, names in orgs.items():
        for name in names or [None]:
            ws.append((region, name))
            for cell in ws[ws.max_row]:
                if cell.value is not None:
                    cell.data_type = "s"   # "="로 시작해도 수식이 아니라 글자
    ws.column_dimensions["A"].width = 12
    ws.column_dimensions["B"].width = 30
    try:
        wb.save(path)
    except OSError as e:
        raise AppError("저장 실패",
                       f"'{Path(path).name}' 파일을 저장할 수 없습니다.\n엑셀에서 열려 있다면 닫고 다시 시도해주세요.") from e


def _insert_index(items: list[str], order: list[str], i: int) -> int:
    """order[i]를 넣을 자리: 가장 가까운 앞 항목 뒤 → 가장 가까운 뒤 항목 앞 → 맨 뒤."""
    for name in reversed(order[:i]):
        if name in items:
            return items.index(name) + 1
    for name in order[i + 1:]:
        if name in items:
            return items.index(name)
    return len(items)


def merge(mine: OrgData, incoming: OrgData, baseline: OrgData | None) -> OrgData:
    """내 직제에 새 직제의 새 지역·이름만 넣는다. 기준에 있는데 내게 없는 것은 내가 지운 것이다."""
    base = baseline or {}
    regions = list(mine)
    result = {region: list(names) for region, names in mine.items()}
    order = list(incoming)
    for i, (region, names) in enumerate(incoming.items()):
        if region not in result:
            if region in base:
                continue
            regions.insert(_insert_index(regions, order, i), region)
            result[region] = []
        target = result[region]
        for k, name in enumerate(names):
            if name not in target and name not in base.get(region, []):
                target.insert(_insert_index(target, names, k), name)
    return {region: result[region] for region in regions}


def missing(src: OrgData, into: OrgData) -> list[str]:
    """src에는 있고 into에는 없는 이름을 "지역 · 이름"으로 돌려준다."""
    return [f"{region} · {name}" for region, names in src.items()
            for name in names if name not in into.get(region, [])]


def same(a: OrgData, b: OrgData) -> bool:
    return list(a.items()) == list(b.items())
