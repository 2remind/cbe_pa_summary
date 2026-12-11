import re
import zipfile

import openpyxl
import pytest

from cbe_pa.agencies import table_from_orgs
from cbe_pa.errors import AppError
from cbe_pa.orgdata import clean_name, from_rows, is_dept, merge, missing, read_default, read_xlsx, same, write_xlsx

THREE = [("지역", "기관명", "부서명"), ("가", "가교육지원청", "교육과"), (None, "가초", "행정과"), (None, "가초", None)]


def test_three_column_rows_become_one_line():
    assert from_rows(THREE) == {"가": ["가교육지원청", "교육과", "행정과", "가초"]}


def test_two_column_rows_keep_order_and_drop_repeats():
    rows = [("지역", "기관·부서"), ("가", "가초"), (None, " 가초 "), ("나", None), ("가", "나초")]
    assert from_rows(rows) == {"가": ["가초", "나초"], "나": []}


def test_two_column_roundtrip(tmp_path):
    orgs = {"나": ["나교육지원청", "행정과", "나초"], "가": ["가초"]}
    write_xlsx(tmp_path / "t.xlsx", orgs)
    assert same(read_xlsx(tmp_path / "t.xlsx"), orgs)


def test_written_layout_keeps_empty_region(tmp_path):
    p = tmp_path / "t.xlsx"
    write_xlsx(p, {"가": [], "나": ["나초"]})
    wb = openpyxl.load_workbook(p)
    assert wb.sheetnames == ["기관현황"]
    assert list(wb.active.iter_rows(values_only=True)) == [("지역", "기관·부서"), ("가", None), ("나", "나초")]
    assert same(read_xlsx(p), {"가": [], "나": ["나초"]})


def test_write_locked_file(monkeypatch, tmp_path):
    def locked(*a, **k):
        raise PermissionError()
    monkeypatch.setattr("cbe_pa.orgdata.openpyxl.Workbook.save", locked)
    with pytest.raises(AppError) as e: write_xlsx(tmp_path / "t.xlsx", {"가": ["가초"]})
    assert e.value.title == "저장 실패"


def test_clean_name():
    assert clean_name("  가\t\n 초\x00\x0b ") == "가 초"
    assert clean_name(" \t") == ""


def test_old_layout_rejected():
    with pytest.raises(AppError) as e: from_rows([("지역", "부서명", "기관명"), ("가", "행정과", "가초")])
    assert e.value.title == "엑셀 양식 확인"


@pytest.mark.parametrize("rows", [[], [("지역",), ("가",)], [("지역", "기관·부서")], [("지역", "기관·부서"), (None, "가초")]])
def test_format_error(rows):
    with pytest.raises(AppError) as e: from_rows(rows)
    assert e.value.title == "엑셀 형식 오류"


def test_is_dept():
    assert all(map(is_dept, ["교육과", "학교지원센터", "감사담당관", "행정팀", "행정국"]))
    assert not any(map(is_dept, ["가교육지원청", "가초", "제천학생회관", "단양교육도서관"]))


def test_table_from_orgs():
    t = table_from_orgs({"나": ["나교육지원청", "행정과", "나초"], "가": []})
    assert t.regions == ["나", "가"]
    assert t.agencies == {"나": ["나교육지원청", "나초"], "가": []}
    assert t.depts == {"나": ["행정과"], "가": []}


def test_merge_adds_only_new():
    base = {"가": ["a", "b", "c"]}
    mine = {"가": ["c", "a", "내것"]}                 # b는 지움
    new = {"가": ["a", "새것", "b", "c"], "나": ["x"]}
    assert merge(mine, new, base) == {"가": ["c", "a", "새것", "내것"], "나": ["x"]}
    assert mine == {"가": ["c", "a", "내것"]}
    assert merge(mine, new, None)["가"] == ["c", "a", "새것", "b", "내것"]


def test_merge_regions():
    mine = {"다": ["d"], "내지역": []}
    new = {"가": ["a"], "나": ["b"], "다": ["d"], "라": []}
    got = merge(mine, new, {"나": ["b"]})            # 나 지역은 지움
    assert list(got) == ["가", "다", "라", "내지역"]
    got["다"].append("z")
    assert mine["다"] == ["d"] and new["가"] == ["a"]


def test_missing_and_same():
    assert missing({"가": ["a", "b"]}, {"가": ["a"]}) == ["가 · b"]
    assert not same({"가": [], "나": []}, {"나": [], "가": []})


def test_blank_region_inherits(tmp_path, make_agency_xlsx):
    p = make_agency_xlsx(tmp_path, [("지역", "기관명", "부서명"), ("가", "가초", None), (None, "나초", None)])
    assert read_xlsx(p) == {"가": ["가초", "나초"]}


def test_missing_file(tmp_path):
    with pytest.raises(AppError) as e: read_xlsx(tmp_path / "기관현황.xlsx")
    assert e.value.title == "파일 없음"


def test_broken_file(tmp_path):
    p = tmp_path / "t.xlsx"
    p.write_bytes(b"not a zip")
    with pytest.raises(AppError) as e: read_xlsx(p)
    assert e.value.title == "엑셀 읽기 오류"


def test_locked_agency_file(monkeypatch, tmp_path, make_agency_xlsx):
    p = make_agency_xlsx(tmp_path, [("지역", "기관명", "부서명"), ("가", "가초", None)])
    monkeypatch.setattr("cbe_pa.orgdata.openpyxl.load_workbook", lambda *a, **k: (_ for _ in ()).throw(PermissionError()))
    with pytest.raises(AppError) as e: read_xlsx(p)
    assert e.value.title == "파일 열림 오류"


def test_stale_sheet_dimension(tmp_path, make_agency_xlsx):
    """다른 프로그램이 저장해 시트 크기 정보가 실제보다 작아도 모든 줄을 읽는다."""
    src = make_agency_xlsx(tmp_path, [("지역", "기관명", "부서명"), ("가", "가초", None), ("나", "나초", None)])
    dst = tmp_path / "stale.xlsx"
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w") as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "xl/worksheets/sheet1.xml":
                data = re.sub(rb'<dimension ref="[^"]*"/>', b'<dimension ref="A1:C2"/>', data)
            zout.writestr(item, data)
    assert list(read_xlsx(dst)) == ["가", "나"]


@pytest.mark.parametrize("title", [None, "비고"])
def test_third_column_with_values_is_departments(title):
    """C열 제목에 '부서'가 없어도 값이 있으면 부서다(예전 읽기는 늘 C열을 읽었다)."""
    rows = [("지역", "기관명", title), ("가", "가교육지원청", None), (None, "가초", "행정과")]
    assert from_rows(rows) == {"가": ["가교육지원청", "행정과", "가초"]}


def test_written_values_stay_text(tmp_path):
    p = tmp_path / "t.xlsx"
    orgs = {"=가": ["=1+1", "#N/A", "가초"]}
    write_xlsx(p, orgs)
    assert same(read_xlsx(p), orgs)


@pytest.mark.parametrize("make, title", [
    (lambda p: None, "파일 없음"),
    (lambda p: p.write_bytes(b"not a zip"), "엑셀 읽기 오류"),
    (lambda p: openpyxl.Workbook().save(p), "엑셀 형식 오류"),
    (lambda p: _save_rows(p, [("지역", "부서명", "기관명")]), "엑셀 양식 확인"),
])
def test_errors_name_the_given_file(tmp_path, make, title):
    p = tmp_path / "내 목록.xlsx"
    make(p)
    with pytest.raises(AppError) as e: read_xlsx(p)
    assert e.value.title == title
    assert "내 목록.xlsx" in str(e.value) and "기관현황.xlsx" not in str(e.value)
    assert "다시 실행" not in str(e.value)


def test_locked_error_names_the_given_file(monkeypatch, tmp_path):
    p = tmp_path / "내 목록.xlsx"
    p.write_bytes(b"")
    monkeypatch.setattr("cbe_pa.orgdata.openpyxl.load_workbook", lambda *a, **k: (_ for _ in ()).throw(PermissionError()))
    with pytest.raises(AppError) as e: read_xlsx(p)
    assert "'내 목록.xlsx'" in str(e.value)


def _save_rows(path, rows):
    wb = openpyxl.Workbook()
    for row in rows:
        wb.active.append(row)
    wb.save(path)


def test_read_default(tmp_path):
    p = tmp_path / "orgs.json"
    p.write_text('{"dept_endings": ["과"], "regions": [{"name": "나", "orgs": ["나초", "행정과"]}, '
                 '{"name": "가", "orgs": []}]}', encoding="utf-8")
    assert list(read_default(p).items()) == [("나", ["나초", "행정과"]), ("가", [])]


@pytest.mark.parametrize("text", [None, "망가진 파일", "{}", '{"regions": []}', '{"regions": [{"orgs": []}]}'])
def test_read_default_broken(tmp_path, text):
    p = tmp_path / "orgs.json"
    if text is not None:
        p.write_text(text, encoding="utf-8")
    with pytest.raises(AppError):
        read_default(p)


def test_shared_default(agency_path):
    orgs = read_default(agency_path)
    assert list(orgs)[0] == "청주" and len(orgs) == 10
    assert sum(map(is_dept, (n for names in orgs.values() for n in names))) == 41
