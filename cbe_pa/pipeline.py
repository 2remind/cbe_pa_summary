"""화면이 부르는 처리 흐름: 발령서 읽기 → 해석 → 지역별 정리 → 저장."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from .agencies import load_agency_table
from .classify import Summary, summarize_region
from .docmodel import Block
from .errors import AppError
from .hwp5 import read_hwp5
from .hwpx import read_hwpx
from .notice import parse_notice
from .report import write_report


def read_document(path: Path) -> list[Block]:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".hwp":
        return read_hwp5(path)
    if suffix == ".hwpx":
        return read_hwpx(path)
    raise AppError("파일 형식 확인", "한글 파일(hwp, hwpx)만 사용할 수 있습니다.")


def prepare(notice_path: Path, region: str, agency_path: Path,
            progress: Callable[[str], None] | None = None) -> Summary:
    """progress가 있으면 단계마다 "agency" → "notice" → "classify"로 알린다."""
    step = progress or (lambda _: None)
    step("agency")
    table = load_agency_table(agency_path)
    if region not in table.regions:
        raise AppError("지역 확인", f"기관현황.xlsx에 '{region}' 지역이 없습니다.\n지역을 다시 선택해주세요.")
    step("notice")
    appointments = parse_notice(read_document(notice_path))
    step("classify")
    return summarize_region(appointments, region, table)


def output_path(summary: Summary, out_dir: Path) -> Path:
    return Path(out_dir) / f"{summary.title_date} 인사발령 전의 기초자료.xlsx"


def save(summary: Summary, path: Path) -> None:
    path = Path(path)
    try:
        write_report(summary, path)
    except PermissionError as e:
        if not path.exists():   # 열려 있는 파일이 없는데 막혔으면 폴더에 쓸 권한이 없는 것
            raise AppError("저장 위치 오류",
                           f"'{path.parent}' 폴더에 저장할 수 없습니다.\n다른 폴더를 선택해 주세요.\n"
                           "(옵션에서 '직접 선택하여 저장'을 고르면 저장할 폴더를 정할 수 있습니다.)") from e
        raise AppError("파일 열림 오류",
                       f"'{path.name}' 파일이 이미 열려 있어 저장할 수 없습니다.\n엑셀을 완전히 종료하고 다시 실행해주세요.") from e
