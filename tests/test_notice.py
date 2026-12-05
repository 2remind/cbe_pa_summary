import pytest

from cbe_pa.docmodel import Cell, Paragraph, Table
from cbe_pa.errors import AppError
from cbe_pa.notice import Appointment, Post, parse_notice


def test_count_and_headings(sample_appointments):
    a = sample_appointments
    assert len(a) == 107
    assert list(dict.fromkeys(x.grade_heading for x in a)) == [
        "5급 이상", "6급", "7급 이하", "연구사", "지방전문경력관", "임기제", "별정직"]


def test_first_row(sample_appointments):
    assert sample_appointments[0] == Appointment(
        "5급 이상", "승진", 1, "이교육", Post("지방 부이사관", "관장", "교육도서관"), "",
        Post("지방 서기관", "부장", "학생수련원 학생수영부"), "2025.01.01.", "")


def test_date_note(sample_appointments):
    x = next(a for a in sample_appointments if a.name == "방총무")
    assert (x.date, x.date_note) == ("2025.01.01.", "(2025.03.01. 교육파견예정)")


def test_sentence_row(sample_appointments):
    x = next(a for a in sample_appointments if a.name == "안총무" and a.kind == "파견")
    assert x.to is None
    assert x.to_sentence == "지방공무원임용령 제27조의2제1항제4호에 의하여 중앙교육연수원 파견근무를 명함 (2025.01.01.~2025.12.31.)"
    assert x.current == Post("지방 서기관", "", "행정국 총무과")


def test_columns_by_header_text(sample_appointments):
    six = next(a for a in sample_appointments if a.name == "김재정")      # 8열 표(현직 직위 없음)
    assert six.to == Post("지방교육행정 주사", "", "충주교육지원청")
    assert six.current == Post("지방교육행정 주사보", "", "행정국 재정복지과")
    seven = next(a for a in sample_appointments if a.name == "조신규")   # 7열 표, 신규임용
    assert seven.current == Post("", "", "신규임용")


def test_kinds_in_7th_grade_order(sample_appointments):
    kinds = list(dict.fromkeys(a.kind for a in sample_appointments if a.grade_heading == "7급 이하"))
    assert kinds == ["승진", "전보", "전입", "전출", "파견복귀", "파견", "복직", "휴직", "명예퇴직",
                     "의원면직", "정규임용", "신규임용", "대우", "전문관지정"]


def test_name_with_space_kept(sample_appointments):
    assert any(a.name == "김 명" for a in sample_appointments)


def test_no_notice_tables():
    with pytest.raises(AppError) as e:
        parse_notice([Paragraph("회의록"), Table(1, 1, (Cell(0, 0, 1, 1, "안건"),))])
    assert e.value.title == "인사발령서 확인"
