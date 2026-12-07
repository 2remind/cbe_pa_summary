from cbe_pa import __version__
from cbe_pa.classify import Summary
from cbe_pa.settings import Settings, load_settings, save_settings
from cbe_pa.ui import App, finish_message


def test_finish_message_plain(tmp_path):
    s = Summary("2025. 1. 1.", [], 0, {}, [])
    assert finish_message(s, tmp_path / "a.xlsx") == "'a.xlsx' 파일을 저장했습니다."


def test_finish_message_with_checks(tmp_path):
    s = Summary("2025. 1. 1.", [], 3, {"처음 보는 발령 유형": 2, "발령 성격 불명확": 1}, ["원평중", "가초"])
    assert finish_message(s, tmp_path / "a.xlsx") == (
        "'a.xlsx' 파일을 저장했습니다.\n\n"
        "확인 필요 3건 (노란색 줄)\n- 처음 보는 발령 유형: 2건\n- 발령 성격 불명확: 1건\n\n"
        "기관현황에 없는 기관: 원평중, 가초\n기관현황.xlsx에 추가한 뒤 다시 정리해 주세요.")


# Tk를 여러 번 만들면 가끔 init.tcl을 못 읽으므로 App 하나로 함께 확인한다.
def test_app_builds_remembers_and_closes(tmp_path, monkeypatch):
    p = tmp_path / "config.json"
    save_settings(p, Settings("충주", "ask"))
    monkeypatch.setattr("cbe_pa.ui.settings_file", lambda: p)
    app = App(["청주", "충주"])
    app.update()
    assert app.title() == f"충북교육청 지방공무원 인사발령 도우미 v{__version__}"
    assert (app.var_region.get(), app.var_save_mode.get()) == ("충주", "ask")
    app.var_region.set("청주")          # 바꾸는 즉시 저장된다
    assert load_settings(p) == Settings("청주", "ask")
    app.var_save_mode.set("same")
    assert load_settings(p) == Settings("청주", "same")
    p.unlink()
    app.on_close()                      # 닫을 때도 저장한다
    assert load_settings(p) == Settings("청주", "same")
