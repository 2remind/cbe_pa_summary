import pytest

from cbe_pa.errors import AppError
from cbe_pa.org_editor import OrgEditorWindow
from cbe_pa.orgdata import merge, read_xlsx, write_xlsx

ORGS = {"가": ["가교육지원청", "교육과", "가초", "가중"], "나": ["나교육지원청"]}
DEFAULT = {"가": ["가교육지원청", "가초"], "기본": ["기본초"]}


# Tk 루트는 시험 전체에서 하나만 만든다(conftest의 app). 편집 창은 그 창에 딸려 화면 밖에 투명하게 뜬다.
@pytest.fixture
def root(app):
    return app


class Calls:
    """대화상자 대신 끼우는 기록기."""

    def __init__(self, **answers):
        self.answers = answers
        self.log = []

    def __getattr__(self, name):
        def call(*args):
            self.log.append((name, *args))
            answer = self.answers.get(name)
            return answer(*args) if callable(answer) else answer
        return call


@pytest.fixture
def make(root):
    made = []

    def make(orgs=ORGS, default=DEFAULT, on_save=lambda orgs: True, **answers):
        win = OrgEditorWindow(root, orgs, default, on_save)
        win.attributes("-alpha", 0.0)
        calls = Calls(**answers)
        for name in ("confirm", "notify", "ask_text", "show_import_guide",
                     "ask_import_mode", "pick_xlsx", "pick_save_path"):
            setattr(win, name, getattr(calls, name))
        win.update()
        made.append(win)
        return win, calls

    yield make
    for win in made:
        if win.winfo_exists():
            win.destroy()


def shown(win):
    return list(win.lst_orgs.get(0, "end"))


def selected(win):
    return list(win.lst_orgs.curselection())


def test_window_basics(make):
    win, _ = make()
    assert win.title() == "기관현황 편집"
    assert list(win.lst_regions.get(0, "end")) == ["가", "나"]
    assert win.lst_regions.curselection() == (0,)
    assert win.lst_orgs.cget("selectmode") == "extended"
    assert not win.lst_orgs.cget("exportselection")


def test_minsize_uses_same_scale_as_window_size(make, monkeypatch):
    monkeypatch.setattr("cbe_pa.org_editor.ctk.ScalingTracker.get_window_scaling", lambda window: 1.5)
    win, _ = make()
    assert win.minsize() == (1050, 810)
    assert win.geometry().startswith("1050x810")


def test_depts_are_indented(make):
    win, _ = make()
    assert shown(win) == ["가교육지원청", "    교육과", "가초", "가중"]
    assert win.edit.orgs["가"][1] == "교육과"


def test_source_and_default_not_mutated(make):
    orgs = {"가": ["a"]}
    default = {"나": ["b"]}
    win, _ = make(orgs, default, confirm=True, ask_text=lambda prompt, initial: "x")
    win.lst_orgs.selection_set(0)
    win.delete_names()
    win.reset_default()
    win.lst_orgs.selection_set(0)
    win.edit_name()
    win.add_region()
    assert orgs == {"가": ["a"]} and default == {"나": ["b"]}


def test_region_select_fills_names(make):
    win, _ = make()
    win.lst_regions.selection_clear(0, "end")
    win.lst_regions.selection_set(1)
    win.lst_regions.event_generate("<<ListboxSelect>>")
    win.update()
    assert shown(win) == ["나교육지원청"]


def test_paste_adds_below_selection(make):
    win, _ = make()
    win.lst_orgs.selection_set(2)
    win.txt_paste.insert("1.0", " 새초 \n\n가중\n새중\t \n")
    win.add_names()
    assert win.edit.orgs["가"] == ["가교육지원청", "교육과", "가초", "새초", "새중", "가중"]
    assert selected(win) == [3, 4]
    assert win.txt_paste.get("1.0", "end").strip() == ""
    assert win.lbl_message.cget("text") == "이미 있는 기관 1곳은 건너뛰었습니다."


def test_region_buttons_use_ask_text(make):
    win, calls = make(ask_text=lambda prompt, initial: " 다 ")
    win.add_region()
    assert list(win.edit.orgs) == ["가", "나", "다"]
    assert win.lst_regions.curselection() == (2,)
    win.add_region()
    assert win.lbl_message.cget("text") == "이미 있는 지역입니다: 다"
    calls.answers["ask_text"] = lambda prompt, initial: "라"
    win.rename_region()
    assert list(win.edit.orgs) == ["가", "나", "라"]
    assert ("ask_text", "지역 이름", "다") in calls.log


def test_delete_region_asks_when_not_empty(make):
    win, calls = make(confirm=False)
    win.delete_region()
    assert list(win.edit.orgs) == ["가", "나"]
    assert calls.log[-1] == ("confirm", "'가' 지역과 기관 4곳을 지웁니다. 계속할까요?")
    calls.answers["confirm"] = True
    win.delete_region()
    assert list(win.edit.orgs) == ["나"]
    assert win.lst_regions.curselection() == (0,) and shown(win) == ["나교육지원청"]


def test_edit_name_needs_one(make):
    win, calls = make(ask_text=lambda prompt, initial: "새과")
    win.lst_orgs.selection_set(1, 2)
    win.edit_name()
    assert win.lbl_message.cget("text") == "고칠 기관을 하나만 고르세요."
    win.lst_orgs.selection_clear(0, "end")
    win.lst_orgs.selection_set(1)
    win.edit_name()
    assert ("ask_text", "기관 이름", "교육과") in calls.log
    assert win.edit.orgs["가"][1] == "새과" and selected(win) == [1]


def test_move_buttons(make):
    win, _ = make()
    win.lst_orgs.selection_set(1, 2)
    win.move_names(1)
    assert win.edit.orgs["가"] == ["가교육지원청", "가중", "교육과", "가초"]
    assert selected(win) == [2, 3]
    win.move_names(1)   # 끝에 닿으면 그대로
    assert win.edit.orgs["가"] == ["가교육지원청", "가중", "교육과", "가초"]
    win.move_region(1)
    assert list(win.edit.orgs) == ["나", "가"] and win.lst_regions.curselection() == (1,)


def _press(lst, index, part, event="<ButtonPress-1>", **kw):
    x, y, w, h = lst.bbox(index)
    lst.event_generate(event, x=x + 5, y=y + (1 if part == "top" else h - 2), **kw)


def test_drag_selected_rows_below_target(make):
    win, _ = make({"가": ["a", "b", "c", "d", "e", "f"]})
    lst = win.lst_orgs
    lst.selection_set(1)
    lst.selection_set(3)
    _press(lst, 1, "top")
    assert selected(win) == [1, 3]           # 고른 줄을 누르면 선택이 유지된다
    _press(lst, 3, "top", "<B1-Motion>")
    _press(lst, 4, "bottom", "<B1-Motion>")
    _press(lst, 4, "bottom", "<ButtonRelease-1>")
    win.update()
    assert win.edit.orgs["가"] == ["a", "c", "e", "b", "d", "f"]
    assert selected(win) == [3, 4]


def test_drag_to_top_half(make):
    win, _ = make({"가": ["a", "b", "c", "d"]})
    lst = win.lst_orgs
    lst.selection_set(2, 3)
    _press(lst, 3, "top")
    _press(lst, 0, "bottom", "<B1-Motion>")
    _press(lst, 0, "top", "<B1-Motion>")
    _press(lst, 0, "top", "<ButtonRelease-1>")
    assert win.edit.orgs["가"] == ["c", "d", "a", "b"] and selected(win) == [0, 1]


def test_click_selected_without_drag_selects_only_it(make):
    win, _ = make({"가": ["a", "b", "c"]})
    lst = win.lst_orgs
    lst.selection_set(0, 2)
    _press(lst, 1, "top")
    _press(lst, 1, "top", "<ButtonRelease-1>")
    assert selected(win) == [1] and win.edit.orgs["가"] == ["a", "b", "c"]


def test_click_unselected_row_selects_it(make):
    win, _ = make({"가": ["a", "b", "c"]})
    lst = win.lst_orgs
    lst.selection_set(0)
    _press(lst, 2, "top")
    _press(lst, 2, "top", "<ButtonRelease-1>")
    assert selected(win) == [2]


B1_HELD = 0x0100    # 왼쪽 단추를 누른 채


def test_press_and_drag_unselected_row_moves_it(make):
    win, _ = make({"가": ["a", "b", "c", "d"]})
    lst = win.lst_orgs
    _press(lst, 0, "top")
    _press(lst, 2, "bottom", "<B1-Motion>", state=B1_HELD)
    assert selected(win) == [0]              # 끌어도 선택이 늘지 않는다
    _press(lst, 2, "bottom", "<ButtonRelease-1>", state=B1_HELD)
    assert win.edit.orgs["가"] == ["b", "c", "a", "d"] and selected(win) == [2]


@pytest.mark.parametrize("modifier", [0x0001, 0x0004], ids=["shift", "control"])
def test_modifier_drag_does_not_extend_selection(make, modifier):
    win, _ = make({"가": ["a", "b", "c", "d"]})
    lst = win.lst_orgs
    _press(lst, 0, "top", state=modifier)
    before = selected(win)
    _press(lst, 3, "top", "<B1-Motion>", state=B1_HELD | modifier)
    _press(lst, 3, "top", "<ButtonRelease-1>", state=B1_HELD | modifier)
    assert selected(win) == before and win.edit.orgs["가"] == ["a", "b", "c", "d"]


def test_drag_from_blank_area_selects_no_range(make):
    win, _ = make({"가": ["a", "b", "c"]})
    lst = win.lst_orgs
    x, y, w, h = lst.bbox(2)
    lst.event_generate("<ButtonPress-1>", x=x + 5, y=y + h * 3)
    before = selected(win)
    _press(lst, 0, "top", "<B1-Motion>", state=B1_HELD)
    assert selected(win) == before


def test_leaving_list_while_pressed_does_not_extend_selection(make):
    win, _ = make({"가": [f"{i}초" for i in range(100)]})
    lst = win.lst_orgs
    lst.event_generate("<ButtonPress-1>", x=5, y=lst.winfo_height() + 40, state=0x0004)
    before = selected(win)
    lst.event_generate("<Leave>", x=5, y=lst.winfo_height() + 40, state=B1_HELD)
    win.after(200, win.quit)    # 자동 굴림이 돌 시간
    win.mainloop()
    assert selected(win) == before


def test_shift_click_extends_from_clicked_row(make):
    win, _ = make({"가": ["a", "b", "c", "d", "e"]})
    lst = win.lst_orgs

    def click(index, state=0):
        _press(lst, index, "top", state=state)
        _press(lst, index, "top", "<ButtonRelease-1>", state=state | B1_HELD)

    click(0)
    click(3, state=0x0001)
    assert selected(win) == [0, 1, 2, 3]
    click(1)                     # 이미 고른 줄을 다시 눌러 하나만 남긴다
    click(3, state=0x0001)
    assert selected(win) == [1, 2, 3]


def _xlsx(tmp_path, orgs):
    p = tmp_path / "불러올.xlsx"
    write_xlsx(p, orgs)
    return p


LOADED = {"가": ["가교육지원청", "가초", "새초"], "다": ["다초"]}


def test_import_add_new(make, tmp_path):
    path = _xlsx(tmp_path, LOADED)
    win, calls = make(show_import_guide=True, pick_xlsx=str(path), ask_import_mode="add")
    win.import_xlsx()
    assert ("ask_import_mode", 2) in calls.log
    assert win.edit.orgs == merge(ORGS, LOADED, None)
    assert win.edit.orgs["가"] == ["가교육지원청", "교육과", "가초", "새초", "가중"]
    assert win.lbl_message.cget("text") == "새 기관 2곳을 추가했습니다."
    assert win.lst_regions.curselection() == (0,)


def test_import_replace(make, tmp_path):
    path = _xlsx(tmp_path, LOADED)
    win, _ = make(show_import_guide=True, pick_xlsx=str(path), ask_import_mode="replace")
    win.import_xlsx()
    assert win.edit.orgs == LOADED
    assert list(win.lst_regions.get(0, "end")) == ["가", "다"]


def test_import_cancel(make, tmp_path):
    path = _xlsx(tmp_path, LOADED)
    win, calls = make(show_import_guide=True, pick_xlsx=str(path), ask_import_mode=None)
    win.import_xlsx()
    assert win.edit.orgs == ORGS
    win, calls = make(show_import_guide=False)
    win.import_xlsx()
    assert [c[0] for c in calls.log] == ["show_import_guide"]
    win, calls = make(show_import_guide=True, pick_xlsx="")
    win.import_xlsx()
    assert win.edit.orgs == ORGS and "ask_import_mode" not in [c[0] for c in calls.log]


def test_import_locked_file_keeps_data(make, tmp_path, monkeypatch):
    def locked(path):
        raise AppError("파일 열림 오류", "엑셀에서 열려 있다면 닫아 주세요.")
    monkeypatch.setattr("cbe_pa.org_editor.read_xlsx", locked)
    win, calls = make(show_import_guide=True, pick_xlsx=str(tmp_path / "x.xlsx"))
    win.import_xlsx()
    assert calls.log[-1] == ("notify", "엑셀에서 열려 있다면 닫아 주세요.")
    assert win.edit.orgs == ORGS


def test_reset_default(make):
    win, calls = make(confirm=False)
    win.reset_default()
    assert win.edit.orgs == ORGS
    assert calls.log[-1] == ("confirm", "기본 직제로 되돌립니다. 저장해야 반영됩니다. 계속할까요?")
    calls.answers["confirm"] = True
    win.reset_default()
    assert win.edit.orgs == DEFAULT and list(win.lst_regions.get(0, "end")) == ["가", "기본"]


def test_save_with_no_region_blocked(make):
    saved = []
    win, calls = make({"가": []}, on_save=saved.append)
    win.delete_region()
    win.save()
    assert calls.log[-1] == ("notify", "지역이 하나도 없습니다. 지역을 추가한 뒤 저장해 주세요.")
    assert saved == [] and win.winfo_exists()


def test_save_failure_keeps_window(make):
    saved = []

    def fail(orgs):
        saved.append(orgs)
        return False
    win, _ = make(on_save=fail)
    win.lst_orgs.selection_set(0)
    win.delete_names()
    win.save()
    assert saved == [{"가": ["교육과", "가초", "가중"], "나": ["나교육지원청"]}]
    assert win.winfo_exists()


def test_save_success_closes(make):
    saved = []
    win, _ = make(on_save=lambda orgs: saved.append(orgs) or True)
    win.save()
    assert saved == [ORGS] and not win.winfo_exists()


def test_cancel_closes_without_saving(make):
    saved = []
    win, _ = make(on_save=saved.append)
    win.cancel()
    assert saved == [] and not win.winfo_exists()


def test_save_template(make, tmp_path):
    path = tmp_path / "양식.xlsx"
    win, calls = make(pick_save_path=str(path))
    win.lst_orgs.selection_set(0)
    win.delete_names()
    win.save_template()
    assert read_xlsx(path) == win.edit.orgs
    calls.answers["pick_save_path"] = ""
    win.save_template()                       # 고르지 않으면 아무것도 안 한다
    assert [c[0] for c in calls.log] == ["pick_save_path", "pick_save_path"]


def test_save_template_failure_notifies(make, tmp_path):
    win, calls = make(pick_save_path=str(tmp_path))   # 폴더에는 쓸 수 없다
    win.save_template()
    assert calls.log[-1][0] == "notify" and "저장할 수 없습니다" in calls.log[-1][1]


# ---------- 실제 대화상자 ----------
def _hidden(dialog):
    dialog.attributes("-alpha", 0.0)


def test_ask_text_dialog(make):
    from cbe_pa.org_editor import ask_text
    win, _ = make()

    def answer(d):
        _hidden(d)
        assert d.entry.get() == "처음"
        d.entry.delete(0, "end")
        d.entry.insert(0, "새 값")
        d.ok()
    assert ask_text(win, "지역 이름", "처음", on_ready=answer) == "새 값"
    assert ask_text(win, "지역 이름", "", on_ready=lambda d: d.destroy()) is None


def test_import_dialogs(make):
    from cbe_pa.org_editor import ask_import_mode, show_import_guide
    win, _ = make()
    saved = []

    def guide(d):
        _hidden(d)
        d.event_generate("<Escape>")
    assert show_import_guide(win, lambda: saved.append(1), on_ready=guide) is False
    assert show_import_guide(win, lambda: None, on_ready=lambda d: d.pick()) is True

    def mode(d, value):
        _hidden(d)
        assert d.var.get() == "add"            # 기본은 새 기관만 추가
        d.var.set(value)
        d.ok()
    assert ask_import_mode(win, 3, on_ready=lambda d: mode(d, "add")) == "add"
    assert ask_import_mode(win, 3, on_ready=lambda d: mode(d, "replace")) == "replace"
    assert ask_import_mode(win, 3, on_ready=lambda d: d.destroy()) is None
