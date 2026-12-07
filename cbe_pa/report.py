"""결과 엑셀(전의 시트) 작성(설계 9절). 모양은 v2.2.1 결과와 같되 A1부터 쓴다."""

from __future__ import annotations

from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.pagebreak import Break
from openpyxl.worksheet.page import PageMargins

from .classify import BlockResult, Line, Summary

SHEET = "전의"
ROWS_PER_PAGE = 37
FIRST_ROW = 3
HEADERS_IN = ("구분", "임용 부서", "직급", "성명", "비고")
HEADERS_OUT = ("구분", "현임 부서", "직급", "성명", "비고")
IN_COL, OUT_COL = 1, 7           # A, G
DATA_COLUMNS = list(range(1, 6)) + list(range(7, 12))
NONE_TEXT = "해당 없음"

_THIN = Side(style="thin")
_BORDER = Border(left=_THIN, right=_THIN, top=_THIN, bottom=_THIN)
_HEADER_FILL = PatternFill(start_color="DDEBF7", end_color="DDEBF7", fill_type="solid")
_CHECK_FILL = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
_CENTER = Alignment(horizontal="center", vertical="center")


def report_title(summary: Summary) -> str:
    return f"{summary.title_date} 자 지방공무원 인사발령 전의 기초자료"


def _placeholder(lines: list[Line]) -> list[Line | None]:
    """한쪽이 비면 '해당 없음' 한 줄(None으로 표시)."""
    return list(lines) if lines else [None]


def _write_side(ws, row: int, col: int, line: Line | None) -> None:
    if line is None:
        ws.cell(row, col + 1, NONE_TEXT)
        return
    for i, v in enumerate((line.kind, line.dept, line.rank, line.name, line.note)):
        ws.cell(row, col + i, v)
    if line.checks:
        for i in range(5):
            ws.cell(row, col + i).fill = _CHECK_FILL


def _width(text: str) -> float:
    return sum(1.8 if ord(c) > 127 else 1.1 for c in text)


def write_report(summary: Summary, path: Path) -> None:
    blocks = summary.blocks or [BlockResult("1그룹 5급 이상", "[ 1그룹 5급 이상 전입 ]", "[ 1그룹 5급 이상 전출 ]", [], [])]
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = SHEET

    ws.merge_cells("A1:K1")
    ws["A1"] = report_title(summary)
    ws["A1"].font = Font(bold=True, size=20)
    ws["A1"].alignment = _CENTER
    ws.row_dimensions[1].height = 30

    sizes = [max(len(b.incoming) or 1, len(b.outgoing) or 1) + 3 for b in blocks]
    fits_one_page = 2 + sum(sizes) <= ROWS_PER_PAGE
    page_rows = 2
    row = FIRST_ROW
    titles: set[str] = set()
    for idx, (b, size) in enumerate(zip(blocks, sizes)):
        after_group1 = idx > 0 and "1그룹" in blocks[idx - 1].key and "1그룹" not in b.key
        if (after_group1 and not fits_one_page) or page_rows + size > ROWS_PER_PAGE:
            if row > FIRST_ROW and page_rows > 2:
                ws.row_breaks.append(Break(id=row - 1))
                page_rows = 2
        page_rows += size
        while page_rows > ROWS_PER_PAGE:          # 한 쪽보다 큰 칸은 엑셀이 알아서 넘김
            page_rows -= ROWS_PER_PAGE - 2

        ws.merge_cells(start_row=row, start_column=IN_COL, end_row=row, end_column=IN_COL + 4)
        ws.merge_cells(start_row=row, start_column=OUT_COL, end_row=row, end_column=OUT_COL + 4)
        for col, title in ((IN_COL, b.title_in), (OUT_COL, b.title_out)):
            ws.cell(row, col, title).font = Font(bold=True, size=13)
            titles.add(title)

        header = row + 1
        for i, (h_in, h_out) in enumerate(zip(HEADERS_IN, HEADERS_OUT)):
            ws.cell(header, IN_COL + i, h_in)
            ws.cell(header, OUT_COL + i, h_out)
        ins, outs = _placeholder(b.incoming), _placeholder(b.outgoing)
        n = max(len(ins), len(outs))
        for i in range(n):
            if i < len(ins):
                _write_side(ws, header + 1 + i, IN_COL, ins[i])
            if i < len(outs):
                _write_side(ws, header + 1 + i, OUT_COL, outs[i])
        for r in range(header, header + n + 1):
            for col in DATA_COLUMNS:
                cell = ws.cell(r, col)
                cell.border = _BORDER
                if r == header:
                    cell.fill = _HEADER_FILL
                    cell.font = Font(bold=True)
                    cell.alignment = _CENTER
        row = header + n + 2

    for col in DATA_COLUMNS:
        letter = get_column_letter(col)
        longest = 0.0
        for cell in ws[letter]:
            if cell.row == 1 or cell.value is None or str(cell.value) in titles:
                continue
            longest = max(longest, _width(str(cell.value)))
        ws.column_dimensions[letter].width = max(longest + 2, 8)
    ws.column_dimensions["F"].width = 3

    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_margins = PageMargins(left=0.25, right=0.25, top=0.75, bottom=0.75, header=0.3, footer=0.3)
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.print_title_rows = "1:2"
    wb.save(path)
