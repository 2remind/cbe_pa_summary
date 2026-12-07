"""문장형 임용사항 해석: 근무 부서, 발령 성격, 특별승진 직급, 비고 요약(설계 8.3·8.4절)."""

from __future__ import annotations

import re

# 법령 근거 구절 하나: '지방공무원법 제63조제2항제4호에 의하여 ', '지방별정직공무원 인사규정 제12조에 의하여 '
_BASIS = re.compile(r"(?:\S*공무원\s+)?\S*(?:법|령|규정|규칙)\s+(제[\d조의항호제]+)에 의하여\s*")
# 의원면직의 '원에 의하여 '
_REQUEST = re.compile(r"^원에 의하여\s*")
_RETIRE = re.compile(r"\d+년\s*\d+월\s*\d+일자로\s*(?:명예|정년)퇴직")
_WORK = re.compile(r"\s근무를 명함")
_CLAUSE_END = re.compile(r"(?:임함|의하여|명함)\s+")
# 비고에서 지우는 기간 괄호: '(2025.01.01.~2025.12.31.)', '(2025. 1. 1. ~)'
_DAY = r"\d{4}\.\s*\d{1,2}\.\s*\d{1,2}\.?"
_PERIOD = re.compile(rf"\s*\(\s*{_DAY}\s*[~∼～〜]\s*(?:{_DAY})?\s*\)")

_LEAVING_KINDS = ("휴직", "파견", "퇴직", "면직", "전출")
_LEAVING_WORDS = ("휴직", "파견", "퇴직", "면직", "직을 면함", "전출을 명함")
_STAYING_WORDS = ("대우", "겸임", "필수실무", "전문관", "근무기간")


def strip_basis(sentence: str) -> str:
    """법령 근거 구절을 하나씩 지운다."""
    s = _BASIS.sub("", sentence)
    s = _REQUEST.sub("", s)
    return " ".join(s.split())


def work_dept(sentence: str) -> str | None:
    """`○○ 근무를 명함`의 부서. 파견근무·겸임근무는 해당 없음."""
    m = _WORK.search(sentence)
    if not m:
        return None
    dept = _CLAUSE_END.split(sentence[:m.start()])[-1].strip()
    return dept or None


def is_leaving(kind: str, sentence: str) -> bool:
    """사람이 빠지는 발령(휴직·파견·퇴직·면직·전출)인지."""
    kind_part = kind.replace("파견복귀", "")
    return any(w in kind_part for w in _LEAVING_KINDS) or any(w in sentence for w in _LEAVING_WORDS)


def is_known_staying(kind: str, sentence: str) -> bool:
    """근무지가 그대로인 것으로 알려진 발령(대우·겸임·필수실무·전문관·근무기간)인지."""
    return any(w in kind or w in sentence for w in _STAYING_WORDS)


def appointed_rank(sentence: str) -> str | None:
    """`○○에 임함`의 직급(특별승진, 임기제 신규임용 등)."""
    m = re.search(r"(\S+)에 임함", sentence)
    return m.group(1) if m else None


def summarize(sentence: str) -> str:
    """비고에 쓸 요약. 기간 괄호는 뺀다."""
    return _PERIOD.sub("", _apply_rules(sentence)).strip()


def _apply_rules(sentence: str) -> str:
    """설계 8.4절 표의 패턴을 위에서부터 적용하고, 맞는 것이 없으면 근거만 지운 문장."""
    m = re.search(r"(제[\d조의항호제]+)에 의하여 휴직을 명함(.*)$", sentence)
    if m:
        return f"휴직 {m.group(1)}{m.group(2)}".strip()

    s = strip_basis(sentence)
    if _RETIRE.search(s) or "직을 면함" in s:
        return ""
    rules = (
        (r"(전문관\([^)]*\))을 명함", lambda m: m.group(1)),
        (r"(전문관\([^)]*\))을 면함", lambda m: f"{m.group(1)} 해제"),
        (r"^(.*?)\s*휴직을 명함(.*)$", lambda m: f"{m.group(1)} 휴직{m.group(2)}"),
        (r"^(.*?)\s*파견근무를 명함(.*)$", lambda m: f"{m.group(1)} 파견{m.group(2)}"),
        (r"^(.*?)\s*겸임근무를 명함(.*)$", lambda m: f"{m.group(1)} 겸임{m.group(2)}"),
        (r"^(.*?)\s*전출을 명함(.*)$", lambda m: f"{m.group(1)}{m.group(2)}"),
        (r"^(.*?)\s*대우로 선발함(.*)$", lambda m: f"{m.group(1)} 대우{m.group(2)}"),
        (r"^(.*?)으로 지정함(.*)$", lambda m: f"{m.group(1)} 지정{m.group(2)}"),
        (r"근무기간을 연장함(.*)$", lambda m: f"근무기간 연장{m.group(1)}"),
    )
    for pattern, build in rules:
        m = re.search(pattern, s)
        if m:
            return " ".join(build(m).split())
    return s
