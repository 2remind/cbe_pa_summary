from pathlib import Path

import pytest

from cbe_pa.hwp5 import read_hwp5

FIXTURES = Path(__file__).parent / "fixtures"
ROOT = Path(__file__).parent.parent


@pytest.fixture(autouse=True)
def temp_appdata(tmp_path, monkeypatch):
    """시험이 사용자의 %APPDATA%를 건드리지 않게 한다."""
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))


@pytest.fixture(scope="session")
def sample_hwp() -> Path:
    return FIXTURES / "sample.hwp"


@pytest.fixture(scope="session")
def sample_blocks(sample_hwp):
    return read_hwp5(sample_hwp)


@pytest.fixture(scope="session")
def sample_appointments(sample_blocks):
    from cbe_pa.notice import parse_notice
    return parse_notice(sample_blocks)


@pytest.fixture(scope="session")
def agency_path() -> Path:
    return ROOT / "기관현황.xlsx"


@pytest.fixture(scope="session")
def agency_table(agency_path):
    from cbe_pa.agencies import table_from_orgs
    from cbe_pa.orgdata import read_xlsx
    return table_from_orgs(read_xlsx(agency_path))


@pytest.fixture
def make_agency_xlsx():
    """rows(1행 제목 포함)로 기관현황 형식 xlsx를 만들어 경로를 돌려준다."""
    def make(tmp_path: Path, rows) -> Path:
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "기관현황"
        for r in rows:
            ws.append(list(r))
        p = tmp_path / "기관현황.xlsx"
        wb.save(p)
        return p
    return make


@pytest.fixture(scope="session")
def cheongju_summary(sample_appointments, agency_table):
    from cbe_pa.classify import summarize_region
    return summarize_region(sample_appointments, "청주", agency_table)
