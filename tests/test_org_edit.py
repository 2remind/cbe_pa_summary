from cbe_pa.org_edit import OrgEdit


def edit(): return OrgEdit({"가": ["a", "b", "c", "d"], "나": []})


def test_add_below_selection_cleans_and_skips():
    e = edit()
    assert e.add_names("가", "  x \t\n\n a \ny\nx\n", [1]) == ([2, 3], 2)
    assert e.orgs["가"] == ["a", "b", "x", "y", "c", "d"]


def test_add_below_lowest_selection():
    e = edit()
    assert e.add_names("가", "x\r\ny", [2, 0]) == ([3, 4], 0)
    assert e.orgs["가"] == ["a", "b", "c", "x", "y", "d"]


def test_add_without_selection_goes_last():
    e = edit(); e.add_names("가", "x", []); assert e.orgs["가"][-1] == "x"


def test_move():
    e = edit()
    assert e.move_names("가", [0, 2], -1) == [0, 2] and e.orgs["가"] == ["a", "b", "c", "d"]
    assert e.move_names_to("가", [0, 2], 4) == [2, 3] and e.orgs["가"] == ["b", "d", "a", "c"]


def test_move_one_step():
    e = edit()
    assert e.move_names("가", [2, 1], 1) == [2, 3] and e.orgs["가"] == ["a", "d", "b", "c"]
    assert e.move_names("가", [1], -1) == [0] and e.orgs["가"] == ["d", "a", "b", "c"]


def test_move_to_top_and_into_own_block():
    e = edit()
    assert e.move_names_to("가", [2, 3], 0) == [0, 1] and e.orgs["가"] == ["c", "d", "a", "b"]
    assert e.move_names_to("가", [1, 2], 2) == [1, 2] and e.orgs["가"] == ["c", "d", "a", "b"]


def test_region_rules():
    e = edit()
    assert e.add_region(" ") == "지역 이름을 입력하세요."
    assert e.rename_region("가", "나") == "이미 있는 지역입니다: 나"
    assert e.rename_region("가", "다") == "" and list(e.orgs) == ["다", "나"]


def test_region_add_delete_move():
    e = edit()
    assert e.add_region(" 다\t라 ") == "" and list(e.orgs) == ["가", "나", "다 라"]
    assert e.add_region("나") == "이미 있는 지역입니다: 나"
    assert e.rename_region("가", " 가 ") == "" and list(e.orgs) == ["가", "나", "다 라"]
    assert e.rename_region("가", "") == "지역 이름을 입력하세요."
    assert e.orgs["가"] == ["a", "b", "c", "d"]
    assert e.move_region("가", -1) is False
    assert e.move_region("가", 1) is True and list(e.orgs) == ["나", "가", "다 라"]
    e.delete_region("나")
    assert list(e.orgs) == ["가", "다 라"]


def test_edit_name():
    e = edit()
    assert e.edit_name("가", 1, "  ") == "기관 이름을 입력하세요."
    assert e.edit_name("가", 1, "c") == "이 지역에 이미 있는 기관입니다: c"
    assert e.edit_name("가", 1, " b ") == ""
    assert e.edit_name("가", 1, "b\t2") == "" and e.orgs["가"] == ["a", "b 2", "c", "d"]


def test_delete_names_selects_next():
    e = edit()
    assert e.delete_names("가", [3, 1]) == [1] and e.orgs["가"] == ["a", "c"]
    assert e.delete_names("가", [1]) == [0]
    assert e.delete_names("가", [0]) == [] and e.orgs["가"] == []


def test_source_not_mutated():
    src = {"가": ["a"]}; OrgEdit(src).delete_names("가", [0]); assert src == {"가": ["a"]}
