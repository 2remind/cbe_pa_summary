import pytest

from cbe_pa.agencies import load_agency_table, looks_regional, order_key, region_of, regions_in_text
from cbe_pa.errors import AppError


def test_load_real_table(agency_table):
    assert agency_table.regions == ["청주", "충주", "제천", "보은", "옥천", "영동", "진천", "괴산증평", "음성", "단양"]
    assert agency_table.agencies["청주"][:2] == ["청주교육지원청", "남성유"]
    assert agency_table.depts["청주"][4] == "행정국 총무과"


def test_region_of(agency_table):
    assert region_of("청주교육지원청 행정국 총무과", agency_table) == "청주"
    assert region_of("오갑초 (휴직중)", agency_table) == "음성"
    assert region_of("서전고", agency_table) is None


def test_prefix_names_do_not_collide(agency_table):
    assert region_of("제천덕산중 (교육부 파견중)", agency_table) == "제천"
    assert region_of("덕산중", agency_table) == "진천"
    assert region_of("충주중앙탑초", agency_table) == "충주"


def test_regions_in_text(agency_table):
    assert regions_in_text("지방공무원법 제30조의3에 의하여 학산중학교 겸임근무를 명함", agency_table) == {"영동"}
    assert regions_in_text("청주고등학교부설방송통신고등학교 겸임근무를 명함", agency_table) == set()


def test_order_key(agency_table):
    t = agency_table
    assert order_key("청주교육지원청", "청주", t) == (0, -1)
    assert order_key("청주교육지원청 행정국", "청주", t) == (0, 4)
    assert order_key("청주교육지원청 학교지원국 (중앙교육연수원 파견중)", "청주", t) == (0, 8)
    assert order_key("서전고", "청주", t) == (9999, 9999)


def test_looks_regional():
    assert looks_regional("원평중") and looks_regional("○○교육지원청 행정과")
    assert not looks_regional("서전고") and not looks_regional("행정국 총무과")


def test_blank_region_inherits(tmp_path, make_agency_xlsx):
    p = make_agency_xlsx(tmp_path, [("지역", "기관명", "부서명"), ("가", "가초", None), (None, "나초", None)])
    assert load_agency_table(p).agencies == {"가": ["가초", "나초"]}


def test_old_layout(tmp_path, make_agency_xlsx):
    p = make_agency_xlsx(tmp_path, [("지역", "부서명", "기관명"), ("가", "행정과", "가초")])
    with pytest.raises(AppError) as e: load_agency_table(p)
    assert e.value.title == "엑셀 양식 확인"


def test_missing_file(tmp_path):
    with pytest.raises(AppError) as e: load_agency_table(tmp_path / "기관현황.xlsx")
    assert e.value.title == "파일 없음"


def test_locked_agency_file(monkeypatch, tmp_path, make_agency_xlsx):
    p = make_agency_xlsx(tmp_path, [("지역", "기관명", "부서명"), ("가", "가초", None)])
    monkeypatch.setattr("cbe_pa.agencies.openpyxl.load_workbook", lambda *a, **k: (_ for _ in ()).throw(PermissionError()))
    with pytest.raises(AppError) as e: load_agency_table(p)
    assert e.value.title == "파일 열림 오류"


def test_stale_sheet_dimension(tmp_path, make_agency_xlsx):
    """다른 프로그램이 저장해 시트 크기 정보가 실제보다 작아도 모든 줄을 읽는다."""
    import re, zipfile
    src = make_agency_xlsx(tmp_path, [("지역", "기관명", "부서명"), ("가", "가초", None), ("나", "나초", None)])
    dst = tmp_path / "stale.xlsx"
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w") as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "xl/worksheets/sheet1.xml":
                data = re.sub(rb'<dimension ref="[^"]*"/>', b'<dimension ref="A1:C2"/>', data)
            zout.writestr(item, data)
    assert load_agency_table(dst).regions == ["가", "나"]
