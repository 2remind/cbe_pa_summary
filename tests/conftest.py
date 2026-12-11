from pathlib import Path

import pytest

from cbe_pa.hwp5 import read_hwp5

FIXTURES = Path(__file__).parent / "fixtures"
ROOT = Path(__file__).parent.parent


@pytest.fixture(autouse=True)
def temp_appdata(tmp_path, monkeypatch):
    """시험이 사용자의 %APPDATA%를 건드리지 않게 한다."""
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))


APP_DEFAULT = {"청주": ["청주교육지원청"], "충주": []}


@pytest.fixture(scope="session")
def app(tmp_path_factory):
    """시험 전체가 함께 쓰는 프로그램 창(Tk 루트).

    Tk 루트를 여러 번 만들면 가끔 init.tcl·tk.tcl을 못 읽으므로 하나만 만든다.
    만들 때의 %APPDATA%는 시험용 폴더이며, 지역 '충주'와 저장 방식 'ask'를 저장해 둔 상태다.
    창은 화면 밖에 투명하게 띄운다(편집 창은 이 창에 딸려 뜨고, 끌기 시험에 실제 크기가 필요하다).
    """
    from cbe_pa.orgstore import OrgStore
    from cbe_pa.paths import orgs_file, settings_file
    from cbe_pa.settings import Settings, save_settings
    from cbe_pa.ui import App

    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("APPDATA", str(tmp_path_factory.mktemp("app_appdata")))
        save_settings(settings_file(), Settings("충주", "ask"))
        window = App(OrgStore(orgs_file(), APP_DEFAULT))
    window.attributes("-alpha", 0.0)
    window.geometry("+-3000+-3000")
    window.update()
    yield window
    try:
        window.destroy()
    except Exception:
        pass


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
    return ROOT / "orgs.json"


@pytest.fixture(scope="session")
def agency_table(agency_path):
    from cbe_pa.agencies import table_from_orgs
    from cbe_pa.orgdata import read_default
    return table_from_orgs(read_default(agency_path))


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
