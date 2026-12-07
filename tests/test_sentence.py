import pytest

from cbe_pa.sentence import appointed_rank, is_known_staying, is_leaving, summarize, work_dept


# 설계 8.4절 비고 요약표
@pytest.mark.parametrize("sentence,expected", [
    ("지방공무원임용령 제27조의2제1항제4호에 의하여 중앙교육연수원 파견근무를 명함 (2025.01.01.~2025.12.31.)",
     "중앙교육연수원 파견"),
    ("퇴직준비교육 파견근무를 명함 (2025.01.01.~2025.12.30.)", "퇴직준비교육 파견"),
    ("지방공무원법 제63조제2항제4호에 의하여 휴직을 명함 (2025.01.01.~2025.08.31.)",
     "휴직 제63조제2항제4호"),
    ("지방공무원법 제66조의2에 의하여 2024년 12월 31일자로 명예퇴직", ""),
    ("충청남도교육청 전출을 명함", "충청남도교육청"),
    ("4급(지방서기관)대우로 선발함", "4급(지방서기관) 대우"),
    ("지방공무원법 제30조의3에 의하여 학산중학교 겸임근무를 명함", "학산중학교 겸임"),
    ("필수실무요원으로 지정함", "필수실무요원 지정"),
    ("감사관 근무를 명함 지방공무원임용령 제7조의3에 의하여 전문관(사안조사)을 명함", "전문관(사안조사)"),
    ("전문관(교육공무직원단체)을 면함", "전문관(교육공무직원단체) 해제"),
    ("지방공무원임용령 제21조의4제2항에 의하여 근무기간을 연장함 (2026.07.01.~2027.06.30.)",
     "근무기간 연장"),
    ("원에 의하여 그 직을 면함", ""),
])
def test_summarize_spec_table(sentence, expected):
    assert summarize(sentence) == expected


@pytest.mark.parametrize("sentence,expected", [
    ("지방공무원법 제65조의4제1항에 의하여 지방교육행정서기로 강임함 인천광역시교육청 전출을 명함",
     "지방교육행정서기로 강임함 인천광역시교육청"),
    ("법무부 대구지방교정청 전출을 명함", "법무부 대구지방교정청"),
    ("지방별정직공무원 인사규정 제12조에 의하여 면직함", "면직함"),
])
def test_summarize_other(sentence, expected):
    assert summarize(sentence) == expected


@pytest.mark.parametrize("sentence,expected", [
    ("교육부 파견근무를 명함 (2025. 1. 1. ~ 2025. 12. 31.)", "교육부 파견"),
    ("교육부 파견근무를 명함 (2025.01.01.~)", "교육부 파견"),
    ("전문관(사안조사)을 명함", "전문관(사안조사)"),
    ("교육부 파견근무를 명함 (2025.01.01.\u223c2025.12.31.)", "교육부 파견"),
    ("교육부 파견근무를 명함 (2025.01.01.\uff5e2025.12.31.)", "교육부 파견"),
    ("교육부 파견근무를 명함 (2025.01.01. \u301c )", "교육부 파견"),
])
def test_summarize_drops_period_only(sentence, expected):
    assert summarize(sentence) == expected


def test_work_dept():
    assert work_dept("감사관 근무를 명함 지방공무원임용령 제7조의3에 의하여 전문관(사안조사)을 명함") == "감사관"
    assert work_dept("지방교육행정사무관(일반임기제)에 임함 행정국 행정과 근무를 명함 (2025.01.01.~2026.12.31.)") == "행정국 행정과"
    assert work_dept("지방공무원법 제30조의3에 의하여 학산중학교 겸임근무를 명함") is None
    assert work_dept("퇴직준비교육 파견근무를 명함 (2025.01.01.~2025.12.30.)") is None


def test_leaving_and_staying():
    assert is_leaving("파견", "퇴직준비교육 파견근무를 명함 (2025.01.01.~2025.12.30.)")
    assert is_leaving("의원면직", "원에 의하여 그 직을 면함")
    assert is_leaving("면직", "지방별정직공무원 인사규정 제12조에 의하여 면직함")
    assert not is_leaving("전문관해제", "전문관(교육공무직원단체)을 면함")
    assert is_known_staying("전문관해제", "전문관(교육공무직원단체)을 면함")
    assert not is_known_staying("특별휴가", "특별휴가를 명함")


def test_appointed_rank():
    assert appointed_rank("지방공무원법 제39조의3제1항제4호에 의하여 지방시설관리주사에 임함 지방공무원법 제66조의2에 의하여 2024년 12월 31일자로 명예퇴직") == "지방시설관리주사"
    assert appointed_rank("지방교육행정사무관(일반임기제)에 임함 행정국 행정과 근무를 명함") == "지방교육행정사무관(일반임기제)"
    assert appointed_rank("충청남도교육청 전출을 명함") is None
