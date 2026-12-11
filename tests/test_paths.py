from pathlib import Path

from cbe_pa.paths import bundled_orgs, data_dir, orgs_file, settings_file


def test_user_files_are_in_appdata(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    assert data_dir() == tmp_path / "cbe_pa_summary"
    assert orgs_file() == data_dir() / "기관현황.json"
    assert settings_file() == data_dir() / "config.json"


def test_without_appdata(monkeypatch):
    monkeypatch.delenv("APPDATA")
    assert data_dir() == Path.home() / "AppData" / "Roaming" / "cbe_pa_summary"


def test_bundled_orgs(tmp_path, monkeypatch, agency_path):
    assert bundled_orgs() == agency_path
    monkeypatch.setattr("sys.frozen", True, raising=False)
    monkeypatch.setattr("sys._MEIPASS", str(tmp_path), raising=False)
    assert bundled_orgs() == tmp_path / "orgs.json"
