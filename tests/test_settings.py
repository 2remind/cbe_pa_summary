import json

from cbe_pa.settings import Settings, load_settings, save_settings


def test_settings_roundtrip(tmp_path):
    p = tmp_path / "config.json"
    save_settings(p, Settings(True, "제천", "ask"))
    assert json.loads(p.read_text(encoding="utf-8")) == {"remember": True, "region": "제천", "save_mode": "ask"}
    assert load_settings(p) == Settings(True, "제천", "ask")


def test_settings_defaults(tmp_path):
    p = tmp_path / "config.json"
    assert load_settings(p) == Settings()
    p.write_text("{broken", encoding="utf-8");                          assert load_settings(p) == Settings()
    p.write_text('{"remember": true, "region": "청주", "save_mode": "x"}', encoding="utf-8")
    assert load_settings(p) == Settings(True, "청주", "same")
    save_settings(p, Settings(False, "청주", "ask"))
    assert json.loads(p.read_text(encoding="utf-8")) == {"remember": False}
