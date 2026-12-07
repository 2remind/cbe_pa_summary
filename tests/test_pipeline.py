from pathlib import Path

import pytest

from cbe_pa.errors import AppError
from cbe_pa.pipeline import output_path, prepare, read_document, save

FIXTURES = Path(__file__).parent / "fixtures"


def test_prepare_hwp_and_hwpx_same(agency_table):
    a = prepare(FIXTURES / "sample.hwp", "청주", agency_table)
    b = prepare(FIXTURES / "sample.hwpx", "청주", agency_table)
    assert a == b


def test_unknown_region(agency_table):
    with pytest.raises(AppError) as e: prepare(FIXTURES / "sample.hwp", "서울", agency_table)
    assert e.value.title == "지역 확인"
    assert str(e.value) == "기관현황에 '서울' 지역이 없습니다." + chr(10) + "지역을 다시 선택해주세요."


def test_output_path(cheongju_summary, tmp_path):
    assert output_path(cheongju_summary, tmp_path).name == "2025. 1. 1. 인사발령 전의 기초자료.xlsx"


def test_save_locked_file(cheongju_summary, tmp_path, monkeypatch):
    """결과 파일이 이미 있고 엑셀에 열려 있어 잠긴 경우."""
    monkeypatch.setattr("cbe_pa.pipeline.write_report", lambda *a: (_ for _ in ()).throw(PermissionError()))
    out = tmp_path / "x.xlsx"; out.write_bytes(b"old")
    with pytest.raises(AppError) as e: save(cheongju_summary, out)
    assert e.value.title == "파일 열림 오류" and "열려 있어" in str(e.value)


def test_save_folder_not_writable(cheongju_summary, tmp_path, monkeypatch):
    """결과 파일이 없는데 쓰기가 막히면 폴더에 쓸 권한이 없는 것."""
    monkeypatch.setattr("cbe_pa.pipeline.write_report", lambda *a: (_ for _ in ()).throw(PermissionError()))
    folder = tmp_path / "읽기 전용 폴더"; folder.mkdir()
    with pytest.raises(AppError) as e: save(cheongju_summary, folder / "x.xlsx")
    msg = str(e.value)
    assert e.value.title == "저장 위치 오류"
    assert f"'{folder}' 폴더에 저장할 수 없습니다." in msg and "열려 있어" not in msg


def test_unsupported_extension(tmp_path):
    p = tmp_path / "발령.pdf"; p.write_bytes(b"%PDF")
    with pytest.raises(AppError) as e: read_document(p)
    assert e.value.title == "파일 형식 확인"
    upper = tmp_path / "SAMPLE.HWP"; upper.write_bytes((FIXTURES / "sample.hwp").read_bytes())
    assert len(read_document(upper)) == len(read_document(FIXTURES / "sample.hwp"))


def test_prepare_reports_steps(agency_table):
    steps = []
    prepare(FIXTURES / "sample.hwp", "청주", agency_table, progress=steps.append)
    assert steps == ["notice", "classify"]
