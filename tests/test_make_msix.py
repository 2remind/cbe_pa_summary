import glob
import importlib.util
import re

import pytest

from conftest import ROOT

spec = importlib.util.spec_from_file_location("make_msix", ROOT / "tools" / "make_msix.py")
make_msix = importlib.util.module_from_spec(spec)
spec.loader.exec_module(make_msix)


def test_build_packs_only_the_agency_workbook(tmp_path):
    """저장소 폴더에 남은 결과 파일(실명)이나 엑셀 잠금 파일이 exe에 들어가면 안 된다."""
    bat = (ROOT / "build.bat").read_text(encoding="ascii")
    pattern = re.search(r'--add-data "([^";]+);\."', bat).group(1)
    for name in ("기관현황.xlsx", "~$기관현황.xlsx", "2026. 1. 1. 인사발령 전의 기초자료.xlsx"):
        (tmp_path / name).write_bytes(b"")
    assert glob.glob(pattern, root_dir=tmp_path) == ["기관현황.xlsx"]


def test_bundled_xlsx_ok():
    make_msix.check_bundled_xlsx(["PYZ.pyz", "기관현황.xlsx", "customtkinter\\assets\\a.json"])


@pytest.mark.parametrize("names", [
    [],
    ["PYZ.pyz"],
    ["기관현황.xlsx", "~$기관현황.xlsx"],
    ["기관현황.xlsx", "2026. 1. 1. 인사발령 전의 기초자료.XLSX"],
    ["다른파일.xlsx"],
])
def test_bundled_xlsx_refused(names):
    with pytest.raises(SystemExit) as e:
        make_msix.check_bundled_xlsx(names)
    assert isinstance(e.value.code, str) and "build.bat" in e.value.code   # 문구가 있으면 종료 코드는 1


def test_main_refuses_exe_with_extra_workbook(tmp_path, monkeypatch):
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "cbe_pa_summary.exe").write_bytes(b"")
    monkeypatch.setattr(make_msix, "ROOT", tmp_path)
    monkeypatch.setattr(make_msix, "OUT", tmp_path / "dist" / "msix")
    monkeypatch.setattr(make_msix.sys, "argv", ["make_msix.py"])
    monkeypatch.setattr("PyInstaller.archive.readers.CArchiveReader",
                        lambda path: type("R", (), {"toc": {"기관현황.xlsx": 0, "결과.xlsx": 0}})())
    with pytest.raises(SystemExit) as e:
        make_msix.main()
    assert "결과.xlsx" in e.value.code
    assert not (tmp_path / "dist" / "msix").exists()
