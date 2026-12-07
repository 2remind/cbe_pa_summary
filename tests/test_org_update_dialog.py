import pytest

from cbe_pa.org_update_dialog import ask_update, summary_text
from cbe_pa.orgstore import UpdateInfo

INFO = UpdateInfo(added=["청주 · 새초", "충주 · 새중"], removed=["청주 · 옛초"], order_only=False)
NOTHING = UpdateInfo([], [], False)


def drive(app, info, action):
    """창을 띄워 action으로 조작하고 (답, action이 돌려준 값)을 돌려준다."""
    seen, errors = [], []

    def ready(window):
        try:
            window.attributes("-alpha", 0.0)
            window.update()
            seen.append(action(window))
        except BaseException as e:   # 여기서 난 오류는 시험으로 넘긴다
            errors.append(e)
        finally:
            if window.winfo_exists():
                window.destroy()

    answer = ask_update(app, info, on_ready=ready)
    if errors:
        raise errors[0]
    return answer, seen[0]


def test_summary_text():
    assert summary_text(UpdateInfo([], [], True)) == "기관 순서가 바뀌었습니다."
    assert summary_text(NOTHING) == "추가할 새 기관이 없습니다."
    assert summary_text(INFO) == "새 기관 2곳 · 없어진 기관 1곳"
    assert summary_text(UpdateInfo([], ["청주 · 옛초"], False)) == "새 기관 0곳 · 없어진 기관 1곳"


def test_words_and_default_choice(app):
    def look(w):
        return (w.title(), w.lbl_head.cget("text"), w.lbl_summary.cget("text"), w.var.get(),
                [r.cget("text") for r in w.radios.values()],
                [w.btn_detail.cget("text"), w.btn_ok.cget("text"), w.btn_later.cget("text")])

    _, seen = drive(app, INFO, look)
    assert seen == (
        "직제 업데이트", "기본 직제가 바뀌었습니다.", "새 기관 2곳 · 없어진 기관 1곳", "add",
        ["새 기관만 추가 (내 순서·수정은 그대로)", "내 직제 유지", "새 직제로 바꾸기 (내가 고친 내용은 사라집니다)"],
        ["자세히", "확인", "나중에"])


def test_ok_with_default_is_add(app):
    answer, _ = drive(app, INFO, lambda w: w.btn_ok.invoke())
    assert answer == "add"


@pytest.mark.parametrize("choice", ["keep", "replace"])
def test_ok_with_other_choice(app, choice):
    def pick(w):
        w.radios[choice].invoke()
        w.btn_ok.invoke()

    answer, _ = drive(app, INFO, pick)
    assert answer == choice


def test_later_button(app):
    def later(w):
        w.radios["replace"].invoke()
        w.btn_later.invoke()

    answer, _ = drive(app, INFO, later)
    assert answer == "later"


def test_closing_the_window_is_later(app):
    def close(w):
        w.radios["replace"].invoke()
        w.tk.call(w.protocol("WM_DELETE_WINDOW"))   # 제목 표시줄의 X
        return w.winfo_exists()

    answer, exists = drive(app, INFO, close)
    assert (answer, exists) == ("later", 0)


def test_detail_shows_and_hides_lists(app):
    def toggle(w):
        seen = [(bool(w.txt_detail.winfo_manager()), w.winfo_height())]
        for _ in range(2):
            w.btn_detail.invoke()
            w.update()
            seen.append((bool(w.txt_detail.winfo_manager()), w.winfo_height()))
        return seen, w.txt_detail.get("1.0", "end-1c")

    _, (seen, text) = drive(app, INFO, toggle)
    assert [shown for shown, _ in seen] == [False, True, False]
    closed, opened, again = (height for _, height in seen)
    assert opened > closed and again == closed   # 창이 내용에 맞춰 늘고 준다
    assert text == "[새 기관]\n청주 · 새초\n충주 · 새중\n\n[없어진 기관]\n청주 · 옛초"


def test_no_detail_button_when_nothing_to_list(app):
    _, manager = drive(app, NOTHING, lambda w: w.btn_detail.winfo_manager())
    assert manager == ""
