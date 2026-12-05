import pytest

from cbe_pa.ordering import KIND_ORDER, is_known_kind, kind_index
from cbe_pa.rank import parse_rank


@pytest.mark.parametrize("raw,label,series,group", [
    ("지방 부이사관", "3급", "", 1),
    ("지방 서기관", "4급", "", 1),
    ("지방기술 서기관", "4급", "기술", 1),
    ("지방교육행정 사무관", "행정 5급", "교행", 1),
    ("지방교육행정 주사", "행정 6급", "교행", 1),
    ("지방교육행정 주사보", "행정 7급", "교행", 1),
    ("지방운전 서기", "운전 8급", "운전", 2),
    ("지방교육행정 서기보", "행정 9급", "교행", 1),
    ("지방교육행정 서기보시보", "행정 9급 시보", "교행", 1),
    ("지방시설관리 주사보", "시설관리 7급", "시설관리", 2),
    ("지방식품위생 주사", "식품위생 6급", "식품위생", 1),
    ("지방시설관리주사", "시설관리 6급", "시설관리", 2),
    ("지방기록연구사", "기록연구사", "연구사", 0),
    ("지방전문경력관 다군", "전문경력관 다군", "전문경력관", 0),
    ("지방별정직 7급상당", "별정직 7급상당", "별정직", 0),
    ("지방교육행정 서기 (일반임기제)", "행정 8급(일반임기제)", "교행", 1),
    ("지방교육행정사무관(일반임기제)", "행정 5급(일반임기제)", "교행", 1),
    ("지방이사관", "2급", "", 1),
])
def test_parse_rank(raw, label, series, group):
    r = parse_rank(raw)
    assert (r.label, r.series, r.group, r.parsed, r.known_series) == (label, series, group, True, True)


def test_unknown_series_flagged():
    r = parse_rank("지방의료기술 주사")
    assert r.parsed and not r.known_series and r.label == "의료기술 6급" and r.group == 1


def test_unparsable():
    r = parse_rank("알수없음")
    assert not r.parsed and r.label == "알수없음"


def test_sort_order():
    raws = ["지방교육행정 주사보", "지방 서기관", "지방운전 서기", "지방기술 서기관", "지방교육행정 주사", "지방사서 주사"]
    assert sorted(raws, key=lambda s: parse_rank(s).sort_key) == [
        "지방 서기관", "지방기술 서기관", "지방교육행정 주사", "지방사서 주사", "지방교육행정 주사보", "지방운전 서기"]


def test_kind_index():
    extra = ["겸임", "근무기간연장"]
    assert kind_index("파견", extra) == KIND_ORDER.index("파견(공로연수)")
    assert kind_index("파견복귀", extra) < kind_index("전입", extra)
    assert kind_index("근무기간연장", extra) == len(KIND_ORDER) + 1
    assert is_known_kind("면직") and not is_known_kind("특별휴가")
