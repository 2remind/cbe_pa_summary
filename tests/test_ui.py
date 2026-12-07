from cbe_pa import __version__
from cbe_pa.agencies import table_from_orgs
from cbe_pa.classify import Summary
from cbe_pa.errors import AppError
from cbe_pa.orgstore import OrgStore
from cbe_pa.paths import orgs_file, settings_file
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
        "기관현황에 없는 기관: 원평중, 가초\n[기관현황 편집]에서 추가한 뒤 다시 정리해 주세요.")


# Tk를 여러 번 만들면 가끔 init.tcl을 못 읽으므로 App 하나로 함께 확인한다.
def test_app_builds_remembers_and_closes(sample_hwp, monkeypatch):
    default = {"청주": ["청주교육지원청"], "충주": []}
    store = OrgStore(orgs_file(), default)
    p = settings_file()
    save_settings(p, Settings("충주", "ask"))
    errors = []
    monkeypatch.setattr("cbe_pa.ui.messagebox.showerror", lambda title, message, **k: errors.append(title))

    app = App(store)
    app.update()
    assert app.title() == f"충북교육청 지방공무원 인사발령 도우미 v{__version__}"
    assert app.orgs == default
    assert (app.var_region.get(), app.var_save_mode.get()) == ("충주", "ask")
    app.var_region.set("청주")          # 바꾸는 즉시 저장된다
    assert load_settings(p) == Settings("청주", "ask")
    app.var_save_mode.set("same")
    assert load_settings(p) == Settings("청주", "same")

    # 저장한 지역이 직제에 없으면 첫 지역을 고른다
    store.save({"보은": ["보은교육지원청"], "옥천": []})
    app.reload_regions()
    assert app.var_region.get() == "보은"
    assert app.menu_region.cget("values") == ["보은", "옥천"]
    assert errors == []

    # 저장 파일이 망가졌으면 알리고 기본 직제를 쓰며, 파일은 그대로 둔다
    orgs_file().write_text("{", encoding="utf-8")
    app.reload_regions()
    assert errors == ["기관현황 파일 오류"]
    assert app.orgs == default and app.var_region.get() == "청주"
    assert orgs_file().read_text(encoding="utf-8") == "{"

    # 정리에는 [정리 시작]을 누른 때의 직제를 넘긴다
    seen = []

    def fake_prepare(notice, region, table, progress=None):
        seen.append((region, table))
        raise AppError("멈춤", "시험")

    monkeypatch.setattr("cbe_pa.ui.prepare", fake_prepare)
    app.set_hwp(str(sample_hwp))
    app.start()
    for _ in range(200):
        app.update()
        if not app._busy:
            break
        app.after(20)
    assert seen == [("청주", table_from_orgs(default))]
    assert errors[-1] == "멈춤"

    p.unlink()
    app.on_close()                      # 닫을 때도 저장한다
    assert load_settings(p) == Settings("청주", "same")
