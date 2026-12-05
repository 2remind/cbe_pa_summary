from cbe_pa import __version__
from cbe_pa.classify import Summary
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


def test_app_builds_and_closes():
    app = App(["청주", "충주"])
    app.update()
    assert app.title() == f"충북교육청 지방공무원 인사발령 도우미 v{__version__}"
    app.destroy()
