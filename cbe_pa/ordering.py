"""임용서 작성 순서(설계 6절). 해마다 바뀌지 않으므로 프로그램 안에 둔다."""

from __future__ import annotations

# 직렬 순서. 1그룹(행정·기술): '기술'은 3·4급 '지방기술 서기관'용으로 교행 다음에 둔다.
SERIES_GROUP1 = ("교행", "기술", "전산", "사서", "속기", "방호", "공업", "농업", "녹지", "보건",
                 "식품위생", "간호", "환경", "시설", "방송통신")
# 2그룹(관리운영직군)
SERIES_GROUP2 = ("위생", "조리", "시설관리", "운전", "통신", "전기", "기계", "열관리", "화공", "농림",
                 "사육", "사무")
SERIES_OTHER = ("연구사", "전문경력관", "별정직")

# 발령 유형 순서
KIND_ORDER = ("승진", "전보", "전직", "파견복귀", "전입", "전출", "파견(공로연수)", "복직", "휴직",
              "명예퇴직", "정년퇴직", "의원면직", "정규임용", "신규임용", "대우", "필수실무",
              "보직부여(전문관)", "지원근무")
# 발령서 제목 → 작성 순서 이름
KIND_ALIASES = {"파견": "파견(공로연수)", "필수실무요원": "필수실무", "전문관지정": "보직부여(전문관)"}
# 목록 밖이지만 알고 있는 유형(확인 필요로 표시하지 않음)
KNOWN_EXTRA_KINDS = ("겸임", "전문관해제", "근무기간연장", "면직")

# 결과 칸 순서
BLOCK_ORDER = ("1그룹 5급 이상", "1그룹 6급", "1그룹 7급 이하",
               "2그룹 5급 이상", "2그룹 6급", "2그룹 7급 이하",
               "기록연구사", "임기제", "전문경력관", "별정직")

# 도 단위 직제순서(참고용). 결과 정렬은 기관현황.xlsx의 지역 순서를 쓴다.
PROVINCE_ORDER = ("본청", "자연과학교육원", "단재교육연수원", "교육도서관", "교육문화원", "학생수련원",
                  "국제교육원", "교육연구정보원", "중원교육문화원", "유아교육진흥원", "해양교육원",
                  "진로교육원", "특수교육원", "고교", "특수학교",
                  "청주", "충주", "제천", "보은", "옥천", "영동", "진천", "괴증", "음성", "단양")


def _canonical(kind: str) -> str:
    return KIND_ALIASES.get(kind, kind)


def kind_index(kind: str, extra_order: list[str]) -> int:
    """정렬용 유형 위치. 목록 밖 유형은 목록 뒤에 발령서에 처음 나온 순서대로."""
    k = _canonical(kind)
    if k in KIND_ORDER:
        return KIND_ORDER.index(k)
    if kind in extra_order:
        return len(KIND_ORDER) + extra_order.index(kind)
    return len(KIND_ORDER) + len(extra_order)


def is_known_kind(kind: str) -> bool:
    return _canonical(kind) in KIND_ORDER or kind in KNOWN_EXTRA_KINDS
