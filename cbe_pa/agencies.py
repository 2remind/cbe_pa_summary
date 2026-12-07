"""기관현황.xlsx 읽기, 기관 이름 맞추기, 지역 판정, 직제순 키(설계 7절)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import openpyxl

from .errors import AppError
from .orgdata import OrgData, is_dept

NOT_FOUND = 9999
_FILE = "기관현황.xlsx"
_TAG = re.compile(r"\([^)]*\)")
_SHORT_NAMES = (("유치원", "유"), ("초등학교", "초"), ("중학교", "중"), ("고등학교", "고"))
_REGIONAL_ENDINGS = ("유치원", "초등학교", "중학교", "유", "초", "중")


@dataclass(frozen=True)
class AgencyTable:
    regions: list[str]
    agencies: dict[str, list[str]]   # 지역 → B열 기관(직제순, 원문)
    depts: dict[str, list[str]]      # 지역 → C열 부서(직제순, 원문)

    def lookup(self) -> dict[str, tuple[str, int]]:
        """정규화한 기관명 → (지역, B열 위치). 같은 이름이 둘이면 먼저 나온 것."""
        cached = self.__dict__.get("_lookup")
        if cached is None:
            cached = {}
            for region in self.regions:
                for i, name in enumerate(self.agencies.get(region, [])):
                    cached.setdefault(normalize(name), (region, i))
            object.__setattr__(self, "_lookup", cached)
        return cached


def table_from_orgs(orgs: OrgData) -> AgencyTable:
    """직제 한 줄을 기관과 지원청 부서로 나눈다."""
    return AgencyTable(list(orgs),
                       {r: [n for n in names if not is_dept(n)] for r, names in orgs.items()},
                       {r: [n for n in names if is_dept(n)] for r, names in orgs.items()})


def normalize(name: str) -> str:
    """비교용 이름: 공백·괄호·특수문자 제거, 앞의 충청북도 제거, 정식 이름을 줄임말로."""
    s = re.sub(r"[^0-9A-Za-z가-힣]", "", name)
    if s.startswith("충청북도"):
        s = s[len("충청북도"):]
    for long, short in _SHORT_NAMES:
        s = s.replace(long, short)
    return s


def strip_tags(dept: str) -> str:
    """`(○○ 파견중)`, `(휴직중)` 같은 괄호 꼬리표를 지운다."""
    return " ".join(_TAG.sub(" ", dept).split())


def _first_word(dept: str) -> str:
    words = strip_tags(dept).split()
    return words[0] if words else ""


def region_of(dept: str, table: AgencyTable) -> str | None:
    """부서 문자열의 첫 낱말이 기관명과 정확히 같을 때 그 기관의 지역."""
    hit = table.lookup().get(normalize(_first_word(dept)))
    return hit[0] if hit else None


def regions_in_text(text: str, table: AgencyTable) -> set[str]:
    """문장 속 낱말 중 기관명과 정확히 같은 것들의 지역."""
    lookup = table.lookup()
    return {lookup[n][0] for w in text.split() if (n := normalize(w)) in lookup}


def order_key(dept: str, region: str, table: AgencyTable) -> tuple[int, int]:
    """그 지역의 직제순: (B열 위치, 교육지원청이면 C열 부서 위치)."""
    words = strip_tags(dept).split()
    if not words:
        return (NOT_FOUND, NOT_FOUND)
    hit = table.lookup().get(normalize(words[0]))
    if hit is None or hit[0] != region:
        return (NOT_FOUND, NOT_FOUND)
    agency_pos = hit[1]
    if "교육지원청" not in words[0]:
        return (agency_pos, 0)
    rest = "".join(words[1:])
    if not rest:
        return (agency_pos, -1)
    for i, d in enumerate(table.depts.get(region, [])):
        d = "".join(d.split())
        if d == rest or d.startswith(rest) or rest.startswith(d):
            return (agency_pos, i)
    return (agency_pos, NOT_FOUND)


def looks_regional(dept: str) -> bool:
    """유·초·중학교나 교육지원청처럼 지역 소속으로 보이는 부서인지."""
    first = _first_word(dept)
    return first.endswith(_REGIONAL_ENDINGS) or "교육지원청" in dept


def _cell(row: tuple, i: int) -> str:
    v = row[i] if i < len(row) else None
    return "" if v is None else str(v).strip()


def load_agency_table(path: Path) -> AgencyTable:
    path = Path(path)
    if not path.exists():
        raise AppError("파일 없음", f"{_FILE} 파일이 존재하지 않습니다.\n프로그램을 다시 실행해 주세요.")
    try:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            ws = wb["기관현황"] if "기관현황" in wb.sheetnames else wb.worksheets[0]
            ws.reset_dimensions()   # 다른 프로그램이 저장한 시트 크기 정보가 틀려도 끝까지 읽기
            rows = list(ws.iter_rows(values_only=True))
        finally:
            wb.close()
    except PermissionError as e:
        raise AppError("파일 열림 오류",
                       f"'{_FILE}' 파일을 읽을 수 없습니다.\n엑셀에서 열려 있다면 저장 후 닫고 다시 시도해주세요.") from e
    except Exception as e:
        raise AppError("엑셀 읽기 오류", f"'{_FILE}' 분석 중 오류가 발생했습니다.\n{e}") from e

    header = rows[0] if rows else ()
    if "부서" in _cell(header, 1) and "기관" in _cell(header, 2):
        raise AppError("엑셀 양식 확인",
                       f"{_FILE}가 예전 양식입니다. (B열: 부서명, C열: 기관명)\n"
                       "B열과 C열을 서로 맞바꿔 B열에 기관(학교)명, C열에 부서명이 오도록 저장해주세요.")
    if max((len(r) for r in rows), default=0) < 3:
        raise AppError("엑셀 형식 오류", f"{_FILE}의 A열(지역명), B열(기관·학교명), C열(부서명) 형식이 아닙니다.")

    regions: list[str] = []
    agencies: dict[str, list[str]] = {}
    depts: dict[str, list[str]] = {}
    region = ""
    for row in rows[1:]:
        if _cell(row, 0):
            region = _cell(row, 0)
            if region not in agencies:
                regions.append(region)
                agencies[region] = []
                depts[region] = []
        if not region:
            continue
        if _cell(row, 1):
            agencies[region].append(_cell(row, 1))
        if _cell(row, 2):
            depts[region].append(_cell(row, 2))
    if not regions:
        raise AppError("엑셀 형식 오류", f"{_FILE}의 A열(2행부터)에서 지역명을 찾지 못했습니다.")
    return AgencyTable(regions, agencies, depts)
