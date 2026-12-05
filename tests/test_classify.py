from dataclasses import replace

from cbe_pa.classify import summarize_region
from cbe_pa.notice import Appointment, Post
from cbe_pa.ordering import BLOCK_ORDER


def rows(lines):
    return [(l.kind, l.dept, l.rank, l.name, l.note) for l in lines]


def block(summary, key):
    return next(b for b in summary.blocks if b.key == key)


def test_title_date(sample_appointments, agency_table):
    assert summarize_region(sample_appointments, "청주", agency_table).title_date == "2025. 1. 1."


def test_cheongju_grade5_group1(sample_appointments, agency_table):
    # 황청주: 임용 부서 청주교육지원청 행정국, 현직 부서 청주교육지원청 학교지원국(발령서 표 그대로, 설계 8.4)
    b = block(summarize_region(sample_appointments, "청주", agency_table), "1그룹 5급 이상")
    assert rows(b.incoming) == [("자체전보", "청주교육지원청 행정국", "4급", "황청주", "청주교육지원청 학교지원국")]
    assert rows(b.outgoing) == [
        ("전보", "청주교육지원청 학교지원국 (중앙교육연수원 파견중)", "4급", "최도서", "교육도서관 학교도서관지원부"),
        ("자체전보", "청주교육지원청 학교지원국", "4급", "황청주", "청주교육지원청 행정국"),
        ("파견", "청주교육지원청 행정국", "4급", "박청주", "퇴직준비교육 파견 (2025.01.01.~2025.12.30.)"),
        ("승진", "청주교육지원청 행정국 시설1과", "4급", "이시설", "행정국 교육시설과"),
        ("파견복귀", "청주교육지원청 행정국 총무과 (학교안전공제회 파견중)", "행정 5급", "최감사", "감사관 [2026.01.01.]"),
        ("파견", "청주교육지원청 행정국 총무과", "행정 5급", "최안전", "충청북도학교안전공제회 파견 (2025.01.01.~2025.12.31.)"),
    ]


def test_jecheon_group2(sample_appointments, agency_table):
    b = block(summarize_region(sample_appointments, "제천", agency_table), "2그룹 7급 이하")
    assert rows(b.incoming) == [("전입", "제천교육지원청", "운전 8급", "차강원", "강원특별자치도교육청")]
    assert rows(b.outgoing) == [("전출", "봉양초", "운전 8급", "최강원", "강원특별자치도교육청")]


def test_concurrent_post_both_sides(sample_appointments, agency_table):
    b = block(summarize_region(sample_appointments, "영동", agency_table), "1그룹 6급")
    assert rows(b.incoming) == [("겸임", "학산중학교 겸임", "행정 6급", "김학산", "학산고 [2025.07.01.]")]
    assert rows(b.outgoing) == [("겸임", "학산고", "행정 6급", "김학산", "학산중학교 겸임 [2025.07.01.]")]


def test_staying_order_both_sides(sample_appointments, agency_table):
    b = block(summarize_region(sample_appointments, "청주", agency_table), "1그룹 6급")
    assert ("필수실무요원", "필수실무요원 지정", "행정 6급", "김필수", "원평중") in rows(b.incoming)
    assert ("필수실무요원", "원평중", "행정 6급", "김필수", "필수실무요원 지정") in rows(b.outgoing)


def test_return_from_leave(sample_appointments, agency_table):
    b = block(summarize_region(sample_appointments, "음성", agency_table), "1그룹 6급")
    assert rows(b.incoming) == [("전보", "음성교육지원청", "행정 6급", "권교육", "중앙탑중 (교육부 파견중)")]
    assert rows(b.outgoing) == [("복직", "오갑초 (휴직중)", "행정 6급", "박청주", "청주교육지원청 [2024.12.31.]")]


def test_special_promotion_rank(sample_appointments, agency_table):
    b = block(summarize_region(sample_appointments, "청주", agency_table), "2그룹 7급 이하")
    assert ("명예퇴직", "수곡중", "시설관리 6급", "황특별", "[2024.12.31.]") in rows(b.outgoing)


def test_records_block_and_titles(sample_appointments, agency_table):
    s = summarize_region(sample_appointments, "보은", agency_table)
    b = block(s, "기록연구사")
    assert (b.title_in, b.title_out) == ("[ 기록연구사 전입 ]", "[ 기록연구사 전출 ]")
    assert rows(b.incoming) == [("전보", "보은교육지원청", "기록연구사", "김전보", "단양교육지원청 행정과 [2026.01.01.]")]
    assert rows(b.outgoing) == [("전출", "보은교육지원청 행정과", "기록연구사", "김전출", "법무부 대구지방교정청 [2026.01.01.]")]


def test_empty_blocks_dropped_and_order(sample_appointments, agency_table):
    keys = [b.key for b in summarize_region(sample_appointments, "청주", agency_table).blocks]
    assert keys == [k for k in BLOCK_ORDER if k in keys]


def test_sample_has_no_missing_agencies(sample_appointments, agency_table):
    s = summarize_region(sample_appointments, "청주", agency_table)
    assert s.missing_agencies == [] and s.check_count == 0


def test_missing_agency_reported(sample_appointments, agency_table):
    t = replace(agency_table, agencies={**agency_table.agencies,
                "청주": [a for a in agency_table.agencies["청주"] if a != "원평중"]})
    assert summarize_region(sample_appointments, "청주", t).missing_agencies == ["원평중"]


def test_unknown_kind_and_heading_flagged(agency_table):
    a = Appointment("6급", "특별휴가", 1, "홍길동", None, "특별휴가를 명함",
                    Post("지방교육행정 주사", "", "원평중"), "2025.01.01.", "")
    b = Appointment("기능직", "전보", 1, "김기능", Post("지방교육행정 주사", "", "원평중"), "",
                    Post("지방교육행정 주사", "", "청주교육지원청"), "2025.01.01.", "")
    s = summarize_region([a, b], "청주", agency_table)
    assert s.check_reasons == {"처음 보는 발령 유형": 2, "발령 성격 불명확": 2, "처음 보는 급수 구분": 2}
    assert s.check_count == 4          # 줄 수(양쪽 각각): a 2줄, b 2줄
    assert [x.key for x in s.blocks][-1] == "기능직"
