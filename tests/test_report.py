import openpyxl

from cbe_pa.classify import BlockResult, Line, Summary
from cbe_pa.report import write_report


def test_layout(cheongju_summary, tmp_path):        # cheongju_summary: 샘플 + 청주
    p = tmp_path / "out.xlsx"; write_report(cheongju_summary, p)
    ws = openpyxl.load_workbook(p)["전의"]
    assert ws["A1"].value == "2025. 1. 1. 자 지방공무원 인사발령 전의 기초자료"
    assert "A1:K1" in ws.merged_cells
    assert ws["A3"].value == "[ 1그룹 5급 이상 전입 ]" and ws["G3"].value == "[ 1그룹 5급 이상 전출 ]"
    assert [ws.cell(4, c).value for c in range(1, 12)] == ["구분", "임용 부서", "직급", "성명", "비고", None,
                                                          "구분", "현임 부서", "직급", "성명", "비고"]
    assert ws.cell(4, 1).fill.start_color.rgb.endswith("DDEBF7")
    # 전출 첫 줄은 최도서(전보), 둘째 줄이 황청주(자체전보) — Task 7 정렬 기준
    assert ws["A5"].value == "자체전보" and ws["G6"].value == "자체전보" and ws["J10"].value == "최안전"
    assert ws.column_dimensions["F"].width == 3
    assert ws.page_setup.orientation == "landscape" and int(ws.page_setup.paperSize) == int(ws.PAPERSIZE_A4)
    assert ws.page_setup.fitToWidth == 1 and ws.page_setup.fitToHeight == 0
    assert ws.print_title_rows == "$1:$2"


def test_none_side_placeholder(tmp_path):
    s = Summary("2025. 1. 1.", [BlockResult("1그룹 6급", "[ 1그룹 6급 전입 ]", "[ 1그룹 6급 전출 ]",
                [Line("전보", "원평중", "행정 6급", "가", "", ())], [])], 0, {}, [])
    p = tmp_path / "o.xlsx"; write_report(s, p)
    assert openpyxl.load_workbook(p)["전의"]["H5"].value == "해당 없음"


def test_check_rows_highlighted(tmp_path):
    s = Summary("2025. 1. 1.", [BlockResult("1그룹 6급", "[ 1그룹 6급 전입 ]", "[ 1그룹 6급 전출 ]",
                [Line("특별휴가", "원평중", "행정 6급", "가", "", ("처음 보는 발령 유형",))], [])], 1, {"처음 보는 발령 유형": 1}, [])
    p = tmp_path / "o.xlsx"; write_report(s, p)
    ws = openpyxl.load_workbook(p)["전의"]
    assert all(ws.cell(5, c).fill.start_color.rgb.endswith("FFF2CC") for c in range(1, 6))


def test_empty_summary_writes_placeholder(tmp_path):
    p = tmp_path / "o.xlsx"; write_report(Summary("2025. 1. 1.", [], 0, {}, []), p)
    ws = openpyxl.load_workbook(p)["전의"]
    assert ws["A3"].value == "[ 1그룹 5급 이상 전입 ]" and ws["B5"].value == "해당 없음" and ws["H5"].value == "해당 없음"


def test_page_breaks_keep_blocks_whole(tmp_path):
    lines = [Line("전보", "원평중", "행정 6급", f"사람{i}", "", ()) for i in range(30)]
    blocks = [BlockResult(k, f"[ {k} 전입 ]", f"[ {k} 전출 ]", list(lines), []) for k in ("1그룹 6급", "2그룹 6급")]
    p = tmp_path / "o.xlsx"; write_report(Summary("2025. 1. 1.", blocks, 0, {}, []), p)
    breaks = [b.id for b in openpyxl.load_workbook(p)["전의"].row_breaks.brk]
    assert breaks == [35]                # 첫 칸(3~34행) 끝에서 끊김
