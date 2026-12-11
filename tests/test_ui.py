from pathlib import Path
from types import SimpleNamespace

import pytest

from cbe_pa import __version__
from cbe_pa.agencies import table_from_orgs
from cbe_pa.classify import Summary
from cbe_pa.errors import AppError
from cbe_pa.orgstore import OrgStore, UpdateInfo
from cbe_pa.paths import settings_file
from cbe_pa.settings import Settings, load_settings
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


# Tk 루트는 시험 전체에서 하나(conftest의 app)이므로 App의 동작을 이 시험 하나로 함께 확인한다.
def test_app_builds_remembers_and_closes(app, sample_hwp, monkeypatch):
    default = {"청주": ["청주교육지원청"], "충주": []}
    store = app.store
    p = settings_file()
    errors = []
    monkeypatch.setattr("cbe_pa.ui.messagebox.showerror", lambda title, message, **k: errors.append(title))

    # 만들 때 저장된 설정('충주', 'ask')을 읽었다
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
    store.path.write_text("{", encoding="utf-8")
    app.reload_regions()
    assert errors == ["기관현황 파일 오류"]
    assert app.orgs == default and app.var_region.get() == "청주"
    assert store.path.read_text(encoding="utf-8") == "{"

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

    # [기관현황 편집]은 지금 직제와 기본 직제로 편집 창을 연다. 정리 중에는 열지 않는다
    opened = []
    monkeypatch.setattr("cbe_pa.ui.OrgEditorWindow", lambda *a: opened.append(a))
    assert app.btn_edit.cget("text") == "기관현황 편집"
    app._busy = True
    app.open_editor()
    assert opened == []
    app._busy = False
    app.btn_edit.invoke()
    assert len(opened) == 1
    parent, orgs, default, on_save = opened[0]
    assert (parent, orgs, default, on_save) == (app, app.orgs, store.default, app.save_orgs)

    # 저장: 망가진 파일도 날짜 붙은 백업을 남기고, 옮긴 곳을 알리고, 지역 목록을 바로 바꾼다
    infos = []
    monkeypatch.setattr("cbe_pa.ui.messagebox.showinfo", lambda title, message, **k: infos.append(message))
    assert app.save_orgs({"옥천": ["옥천교육지원청"]}) is True
    folder = store.path.parent
    assert [f.read_text(encoding="utf-8") for f in folder.glob("기관현황.backup-*.json")] == ["{"]
    assert len(list(folder.glob("기관현황.broken-*.json"))) == 1 and "broken" in infos[0]
    assert app.orgs == {"옥천": ["옥천교육지원청"]} and app.var_region.get() == "옥천"
    assert app.menu_region.cget("values") == ["옥천"]

    p.unlink()
    monkeypatch.setattr(app, "destroy", lambda: None)   # 다른 시험도 이 창을 쓴다
    app.on_close()                      # 닫을 때도 저장한다
    assert load_settings(p) == Settings("옥천", "same")


class FakeStore:
    def __init__(self, fail=None, moved=None):
        self.log, self.fail, self.moved = [], fail, moved

    def backup(self):
        self.log.append("backup")
        if self.fail == "backup":
            raise AppError("저장 실패", "백업 못 함")

    def save(self, orgs):
        self.log.append(("save", orgs))
        if self.fail == "save":
            raise AppError("저장 실패", "저장 못 함")
        return self.moved


def _fake_app(store):
    return SimpleNamespace(store=store, _editor=None, reload_regions=lambda: None)


def _boxes(monkeypatch):
    shown = []
    monkeypatch.setattr("cbe_pa.ui.messagebox.showerror", lambda t, m, **k: shown.append(("error", t, m)))
    monkeypatch.setattr("cbe_pa.ui.messagebox.showinfo", lambda t, m, **k: shown.append(("info", t, m)))
    return shown


def test_save_orgs_backs_up_before_saving(monkeypatch):
    shown = _boxes(monkeypatch)
    store = FakeStore()
    app = _fake_app(store)
    reloaded = []
    app.reload_regions = lambda: reloaded.append(1)
    assert App.save_orgs(app, {"가": ["a"]}) is True
    assert store.log == ["backup", ("save", {"가": ["a"]})]
    assert reloaded == [1] and shown == []


def test_save_orgs_backup_failure_does_not_save(monkeypatch):
    shown = _boxes(monkeypatch)
    store = FakeStore(fail="backup")
    app = _fake_app(store)
    assert App.save_orgs(app, {"가": ["a"]}) is False
    assert store.log == ["backup"]
    assert shown == [("error", "저장 실패", "백업 못 함")]


def test_save_orgs_save_failure(monkeypatch):
    shown = _boxes(monkeypatch)
    store = FakeStore(fail="save")
    assert App.save_orgs(_fake_app(store), {"가": ["a"]}) is False
    assert shown == [("error", "저장 실패", "저장 못 함")]


def test_save_orgs_tells_where_broken_file_went(monkeypatch):
    shown = _boxes(monkeypatch)
    moved = Path("C:/x/기관현황.broken-20261208-101010.json")
    assert App.save_orgs(_fake_app(FakeStore(moved=moved)), {"가": ["a"]}) is True
    assert shown[0][0] == "info" and str(moved) in shown[0][2]


# ---------- 업데이트 선택 창 ----------
OLD = {"청주": ["청주교육지원청"]}
NEW = {"청주": ["청주교육지원청", "새초"]}


def _update_app(tmp_path, monkeypatch, answer, default=NEW, mine=None):
    """OLD를 기준으로 저장해 둔 사용자. 선택 창은 answer를 돌려주는 것으로 바꾼다."""
    store = OrgStore(tmp_path / "기관현황.json", default)
    store.save(mine or {"청주": ["청주교육지원청", "내가 넣은 초"]}, OLD)
    asked, reloaded = [], []
    app = SimpleNamespace(store=store, _editor=None, reload_regions=lambda: reloaded.append(1))

    def fake_ask(parent, info):
        asked.append((parent, info))
        return answer

    monkeypatch.setattr("cbe_pa.ui.ask_update", fake_ask)
    return app, asked, reloaded


def test_check_update_add(tmp_path, monkeypatch):
    shown = _boxes(monkeypatch)
    app, asked, reloaded = _update_app(tmp_path, monkeypatch, "add")
    App.check_update(app)
    assert asked == [(app, UpdateInfo(["청주 · 새초"], [], False))]
    assert app.store.load() == {"청주": ["청주교육지원청", "새초", "내가 넣은 초"]}
    assert app.store.baseline() == NEW and reloaded == [1]
    assert shown == [("info", "직제 업데이트", "새 기관 1곳을 추가했습니다.")]


@pytest.mark.parametrize("answer, orgs", [("keep", ["청주교육지원청", "내가 넣은 초"]),
                                          ("replace", ["청주교육지원청", "새초"])])
def test_check_update_keep_and_replace_say_nothing(tmp_path, monkeypatch, answer, orgs):
    shown = _boxes(monkeypatch)
    app, _, reloaded = _update_app(tmp_path, monkeypatch, answer)
    App.check_update(app)
    assert app.store.load() == {"청주": orgs} and app.store.baseline() == NEW
    assert reloaded == [1] and shown == []


def test_check_update_add_without_new_names_says_nothing(tmp_path, monkeypatch):
    shown = _boxes(monkeypatch)
    app, _, reloaded = _update_app(tmp_path, monkeypatch, "add", default={"청주": []})
    App.check_update(app)
    assert app.store.baseline() == {"청주": []} and reloaded == [1] and shown == []


def test_check_update_later_changes_nothing(tmp_path, monkeypatch):
    shown = _boxes(monkeypatch)
    app, asked, reloaded = _update_app(tmp_path, monkeypatch, "later")
    before = app.store.path.read_bytes()
    App.check_update(app)
    assert len(asked) == 1 and app.store.path.read_bytes() == before
    assert reloaded == [] and shown == []


def test_check_update_does_not_ask_without_change(tmp_path, monkeypatch):
    app, asked, reloaded = _update_app(tmp_path, monkeypatch, "add", default=OLD)
    App.check_update(app)
    assert asked == [] and reloaded == []


def test_check_update_save_failure_shows_error(tmp_path, monkeypatch):
    shown = _boxes(monkeypatch)
    app, _, reloaded = _update_app(tmp_path, monkeypatch, "add")

    def fail(*args):
        raise AppError("저장 실패", "저장 못 함")

    monkeypatch.setattr(app.store, "save", fail)
    App.check_update(app)
    assert shown == [("error", "저장 실패", "저장 못 함")] and reloaded == []


def test_app_schedules_update_check_and_cancels_it_on_destroy(app, monkeypatch):
    cancelled = []
    assert app._update_id.startswith("after#")
    monkeypatch.setattr(app, "after_cancel", cancelled.append)
    monkeypatch.setattr("cbe_pa.ui.ctk.CTk.destroy", lambda self: None)   # 다른 시험도 이 창을 쓴다
    App.destroy(app)
    assert app._update_id in cancelled


def test_check_update_waits_while_editor_is_open(app, monkeypatch):
    """편집 창이 열린 채 직제를 바꾸면, 편집 창의 저장이 새로 추가한 기관을 조용히 지운다."""
    checked = []
    monkeypatch.setattr("cbe_pa.ui.pending_update", lambda store: checked.append(store))
    monkeypatch.setattr(app, "_update_id", app._update_id)
    monkeypatch.setattr(app, "_editor", SimpleNamespace(winfo_exists=lambda: 1))
    before = app._update_id
    app.check_update()
    job = app._update_id
    try:
        assert checked == [] and job != before and job in app.tk.call("after", "info")
        cancelled = []
        with monkeypatch.context() as m:
            m.setattr(app, "after_cancel", cancelled.append)      # 다른 시험도 이 창을 쓴다
            m.setattr("cbe_pa.ui.ctk.CTk.destroy", lambda self: None)
            App.destroy(app)
        assert job in cancelled
    finally:
        app.after_cancel(job)

    app._editor = SimpleNamespace(winfo_exists=lambda: 0)   # 닫힌 편집 창은 막지 않는다
    app.check_update()
    assert checked == [app.store]


def test_main_loads_the_shared_default(monkeypatch, agency_path):
    """프로그램을 켜면 exe에 든 공통 직제가 기본 직제가 된다."""
    from cbe_pa import ui
    from cbe_pa.orgdata import read_default
    seen = {}

    class Window:
        def __init__(self, store):
            seen["default"] = store.default

        def mainloop(self):
            pass

    monkeypatch.setattr(ui, "App", Window)
    monkeypatch.setattr(ui.ctk, "set_appearance_mode", lambda mode: None)
    ui.main()
    assert seen["default"] == read_default(agency_path)
