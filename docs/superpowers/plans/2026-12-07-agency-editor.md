# 기관현황 편집 창과 결과·옵션 정리 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 기관현황을 프로그램 안에서 편집하게 하고, 결과 엑셀의 기간·빈 칸과 '현재 상태 기억하기'를 없앤다.

**Architecture:** 직제는 `지역 → 이름 목록` 한 줄(`orgdata`)로 다루고, 정렬·판정 코드는 지금의 `AgencyTable`을 그대로 쓰되 만드는 방법만 바꾼다. 기본 직제는 exe에 넣고 사용자 직제는 `%APPDATA%`의 JSON(`orgstore`)에 둔다. 편집 동작(`org_edit`)과 창(`org_editor`)을 나눠 동작은 창 없이 시험한다.

**Tech Stack:** Python 3.14, tkinter + customtkinter, openpyxl, pytest, PyInstaller 6

**Spec:** `docs/superpowers/specs/2026-12-07-agency-editor-design.md` (참고 구현: `C:\Dev\file_renamer\src\OrgData.cs`, `OrgStore.cs`, `OrgEditorForm.cs`, `OrgUpdateForm.cs`, `OrgImportForms.cs`)

## Global Constraints

- 새 의존성을 추가하지 않는다. 버전(`__version__`, `version.json`)을 올리지 않고 릴리즈하지 않는다.
- 사용자에게 보일 오류는 `errors.AppError(title, message)`. 화면 글꼴은 `맑은 고딕`.
- 부서 판별 끝말: `과`, `센터`, `담당관`, `팀`, `국`.
- 저장 폴더: `%APPDATA%\cbe_pa_summary`. 파일: `기관현황.json`, `config.json`.
- 선택지 문구: `새 기관만 추가` / `내 직제 유지` / `새 직제로 바꾸기`, 불러오기는 `새 기관만 추가` / `전체 바꾸기`.
- 시험은 실제 `%APPDATA%`를 건드리지 않는다.
- 각 작업은 실패하는 시험 먼저, `python -m pytest` 전체 통과 후 커밋. 커밋 메시지는 한국어.
- 실제 인명·발령서를 커밋하지 않는다.

## Review Focus

- 저장한 `기관현황.json`이 망가짐 → 알리고 기본 직제로 시작, 파일은 덮어쓰지 않음 (Task 5)
- 저장해 둔 지역을 편집에서 지움 → 첫 지역이 선택됨, 지역이 0개면 저장 불가 (Task 7)
- 불러온 xlsx가 엑셀에 열려 있거나 형식이 다름 → 안내만 하고 직제는 그대로 (Task 4, 7)
- 붙여 넣은 이름에 앞뒤 공백·탭·빈 줄·중복 → 정리해 넣고 중복은 건너뜀 (Task 7)
- 저장 폴더에 쓸 수 없음 → 안내하고 편집 창을 닫지 않음 (Task 5, 7)

---

### Task 1: 비고의 기간 없애기

**Files:** Modify `cbe_pa/sentence.py`; Test `tests/test_sentence.py`, `tests/test_classify.py`

**Interfaces:** `summarize(sentence: str) -> str` 시그니처 그대로. 반환값에 기간 괄호가 없다.

- [ ] **Step 1:** `test_summarize_spec_table`의 기대값에서 기간을 뺀다: `"중앙교육연수원 파견"`, `"퇴직준비교육 파견"`, `"휴직 제63조제2항제4호"`, `"근무기간 연장"`. 다음 시험을 추가한다.

```python
@pytest.mark.parametrize("sentence,expected", [
    ("교육부 파견근무를 명함 (2025. 1. 1. ~ 2025. 12. 31.)", "교육부 파견"),
    ("교육부 파견근무를 명함 (2025.01.01.~)", "교육부 파견"),
    ("전문관(사안조사)을 명함", "전문관(사안조사)"),
])
def test_summarize_drops_period_only(sentence, expected):
    assert summarize(sentence) == expected
```

  `test_classify.py`의 `test_cheongju_grade5_group1` 비고 두 곳도 `"퇴직준비교육 파견"`, `"충청북도학교안전공제회 파견"`으로 바꾼다.
- [ ] **Step 2:** `python -m pytest tests/test_sentence.py tests/test_classify.py -q` → FAIL
- [ ] **Step 3:** `sentence.py`에 `_PERIOD`를 두고 `summarize`의 **모든** 반환 경로에 적용한다.

```python
_DAY = r"\d{4}\.\s*\d{1,2}\.\s*\d{1,2}\.?"
_PERIOD = re.compile(rf"\s*\(\s*{_DAY}\s*~\s*(?:{_DAY})?\s*\)")
```

- [ ] **Step 4:** `python -m pytest -q` → PASS
- [ ] **Step 5:** 커밋 `비고에서 기간 표시 삭제`

### Task 2: 결과 엑셀을 A1부터

**Files:** Modify `cbe_pa/report.py`; Test `tests/test_report.py`

**Interfaces:** `write_report(summary, path)` 그대로.

- [ ] **Step 1:** `test_report.py`의 셀 주소를 한 칸 위·왼쪽으로 옮긴다: 제목 `A1`, 병합 `A1:K1`, 칸 제목 `A3`/`G3`, 머리글 `ws.cell(4, c) for c in range(1, 12)`, `A5`·`G6`·`J10`, 빈 열 `F` 너비 3, `print_title_rows == "$1:$2"`, `해당 없음`은 `H5`(한쪽 없음), 빈 결과는 `A3`·`B5`·`H5`, 노란 줄은 `ws.cell(5, c) for c in range(1, 6)`, `breaks == [35]`.
- [ ] **Step 2:** `python -m pytest tests/test_report.py -q` → FAIL
- [ ] **Step 3:** `report.py`: `FIRST_ROW = 3`, `IN_COL, OUT_COL = 1, 7`, `DATA_COLUMNS` 1~5·7~11, `ROWS_PER_PAGE = 37`, 쪽 계산의 머리 행 수 `3` → `2`, 제목 1행(높이 30), 너비 계산에서 1행 제외, `print_title_rows = "1:2"`.
- [ ] **Step 4:** `python -m pytest -q` → PASS
- [ ] **Step 5:** 커밋 `결과 엑셀을 A1부터 작성`

### Task 3: 옵션을 항상 기억

**Files:** Modify `cbe_pa/settings.py`, `cbe_pa/ui.py`, `cbe_pa/AGENTS.md`(`remember` 언급 삭제); Test `tests/test_settings.py`

**Interfaces:** `Settings(region: str = "", save_mode: str = "same")`, `load_settings(path)`, `save_settings(path, s)`. `save_settings`는 상위 폴더가 없으면 만든다.

- [ ] **Step 1:** 시험을 바꾼다.

```python
def test_settings_roundtrip(tmp_path):
    p = tmp_path / "새 폴더" / "config.json"
    save_settings(p, Settings("제천", "ask"))
    assert json.loads(p.read_text(encoding="utf-8")) == {"region": "제천", "save_mode": "ask"}
    assert load_settings(p) == Settings("제천", "ask")


def test_settings_defaults(tmp_path):
    p = tmp_path / "config.json"
    assert load_settings(p) == Settings()
    p.write_text("{broken", encoding="utf-8"); assert load_settings(p) == Settings()
    p.write_text('{"remember": false}', encoding="utf-8"); assert load_settings(p) == Settings()
    p.write_text('{"remember": true, "region": "청주", "save_mode": "x"}', encoding="utf-8")
    assert load_settings(p) == Settings("청주", "same")
```

- [ ] **Step 2:** `python -m pytest tests/test_settings.py -q` → FAIL
- [ ] **Step 3:** 구현하고, `ui.py`에서 `var_remember`와 체크박스를 지운다. 옵션 카드는 `결과물 저장 위치`부터 시작한다. 창 높이를 `780x620`으로 줄인다.
- [ ] **Step 4:** `python -m pytest -q` → PASS. `python cbe_pa_summary.py`를 띄워 화면 캡처로 아래 안내 문구가 잘리지 않는지 확인한다(잘리면 높이 조정).
- [ ] **Step 5:** 커밋 `옵션을 항상 기억`

### Task 4: 직제 자료 모듈

**Files:** Create `cbe_pa/orgdata.py`, `tests/test_orgdata.py`; Modify `cbe_pa/agencies.py`

**Interfaces (Produces):**

```python
OrgData = dict[str, list[str]]                      # 지역 → 직제순 이름. 지역 순서 = 삽입 순서
def is_dept(name: str) -> bool
def clean_name(name: str) -> str                    # 제어 문자·탭을 공백으로, 연속 공백 하나로, 앞뒤 제거
def from_rows(rows: list[tuple]) -> OrgData         # 1행 제목 포함. AppError("엑셀 양식 확인" | "엑셀 형식 오류")
def read_xlsx(path: Path) -> OrgData                # AppError("파일 없음" | "파일 열림 오류" | "엑셀 읽기 오류" | 위 두 가지)
def write_xlsx(path: Path, orgs: OrgData) -> None   # 시트 "기관현황", 제목 ("지역", "기관·부서")
def merge(mine: OrgData, incoming: OrgData, baseline: OrgData | None) -> OrgData
def missing(src: OrgData, into: OrgData) -> list[str]   # "지역 · 이름"
def same(a: OrgData, b: OrgData) -> bool            # 지역 순서까지 같아야 True
# agencies.py
def table_from_orgs(orgs: OrgData) -> AgencyTable   # is_dept로 agencies / depts 를 나눔
```

`from_rows` 규칙: A열이 비면 위 지역을 이어받는다. 제목 C열에 `부서`가 있으면 세 열 양식(`B에 "교육지원청"이 든 것 → C열 전부 → 나머지 B` 순), 아니면 두 열 양식. 제목 B에 `부서`, C에 `기관`이면 예전 양식 안내(`load_agency_table`의 문구에서 파일 이름 부분을 유지). 지역 안 중복 이름은 처음 것만. 지역이 하나도 없으면 형식 오류.

`read_xlsx`는 `load_agency_table`의 읽기 방식(`기관현황` 시트 또는 첫 시트, `reset_dimensions()`)을 그대로 쓴다.

`merge` 규칙은 `OrgData.cs`의 `Merge`/`InsertIndex`와 같다: 기준에 있는데 내게 없는 지역·이름은 넣지 않고, 새 것은 새 직제에서 가장 가까운 앞 항목 뒤 → 없으면 가장 가까운 뒤 항목 앞 → 없으면 맨 뒤. 입력은 바꾸지 않는다.

- [ ] **Step 1:** `tests/test_orgdata.py`

```python
THREE = [("지역", "기관명", "부서명"), ("가", "가교육지원청", "교육과"), (None, "가초", "행정과"), (None, "가초", None)]

def test_three_column_rows_become_one_line():
    assert from_rows(THREE) == {"가": ["가교육지원청", "교육과", "행정과", "가초"]}

def test_two_column_roundtrip(tmp_path):
    orgs = {"나": ["나교육지원청", "행정과", "나초"], "가": ["가초"]}
    write_xlsx(tmp_path / "t.xlsx", orgs)
    assert same(read_xlsx(tmp_path / "t.xlsx"), orgs)

def test_old_layout_rejected():
    with pytest.raises(AppError) as e: from_rows([("지역", "부서명", "기관명"), ("가", "행정과", "가초")])
    assert e.value.title == "엑셀 양식 확인"

def test_is_dept():
    assert all(map(is_dept, ["교육과", "학교지원센터", "감사담당관", "행정팀", "행정국"]))
    assert not any(map(is_dept, ["가교육지원청", "가초", "제천학생회관", "단양교육도서관"]))

def test_merge_adds_only_new():
    base = {"가": ["a", "b", "c"]}
    mine = {"가": ["c", "a", "내것"]}                 # b는 지움
    new = {"가": ["a", "새것", "b", "c"], "나": ["x"]}
    assert merge(mine, new, base) == {"가": ["c", "a", "새것", "내것"], "나": ["x"]}
    assert mine == {"가": ["c", "a", "내것"]}
    assert merge(mine, new, None)["가"] == ["c", "a", "새것", "b", "내것"]

def test_missing_and_same():
    assert missing({"가": ["a", "b"]}, {"가": ["a"]}) == ["가 · b"]
    assert not same({"가": [], "나": []}, {"나": [], "가": []})
```

  `test_agencies.py`의 빈 지역 이어받기·파일 없음·잠긴 파일·잘못된 시트 크기 시험을 `read_xlsx` 대상으로 옮겨 온다(잠금은 `cbe_pa.orgdata.openpyxl.load_workbook`을 바꿔치기).
- [ ] **Step 2:** `python -m pytest tests/test_orgdata.py -q` → FAIL (모듈 없음)
- [ ] **Step 3:** `orgdata.py`와 `table_from_orgs`를 구현한다. `load_agency_table`은 Task 6까지 둔다.
- [ ] **Step 4:** `python -m pytest -q` → PASS
- [ ] **Step 5:** 커밋 `직제 자료 모듈 추가`

### Task 5: 직제 저장

**Files:** Create `cbe_pa/orgstore.py`, `tests/test_orgstore.py`

**Interfaces:**
- Consumes: `orgdata.OrgData, merge, missing, same`
- Produces:

```python
class OrgStore:
    def __init__(self, path: Path, default: OrgData)
    default: OrgData
    def load(self) -> OrgData                 # 파일 없으면 default 복사본. 못 읽으면 AppError("기관현황 파일 오류", 경로 포함)
    def baseline(self) -> OrgData | None      # 파일 없으면 None
    def save(self, orgs: OrgData, baseline: OrgData | None = None) -> Path | None
        # baseline 생략: 저장된 기준 유지, 처음이면 default. 내용이 망가진 파일은 '기관현황.broken-yyyyMMdd-HHmmss.json'으로
        # 옮기고 그 경로 반환. 임시 파일에 쓴 뒤 os.replace. 쓰기 실패는 AppError("저장 실패", ...)
    def backup(self) -> Path | None           # '기관현황.backup-yyyyMMdd-HHmmss.json', 겹치면 -2, -3
@dataclass(frozen=True)
class UpdateInfo:
    added: list[str]; removed: list[str]; order_only: bool
def pending_update(store: OrgStore) -> UpdateInfo | None
def apply_update(store: OrgStore, choice: str) -> None   # "add" | "keep" | "replace" ("later"는 아무것도 안 함)
```

JSON: `{"orgs": [[지역, [이름...]], ...], "base": [[...]]}` (지역 순서 보존, UTF-8, `ensure_ascii=False`). 목록 구조가 아니면 망가진 파일로 본다. 잠김·권한 오류(`OSError`)는 옮기지 않는다.

`pending_update`: 파일이 없거나 못 읽거나 `baseline == default`면 None. 내 직제가 default와 같으면 기준만 default로 저장하고 None. `added = missing(merge(mine, default, base), mine)`, `removed = missing(base, default)`, `order_only`는 `missing`이 양방향 모두 비었을 때.
`apply_update`: add → 백업 후 `save(merge(...), default)`; keep → `save(mine, default)`; replace → 백업 후 `save(default, default)`.

- [ ] **Step 1:** `tests/test_orgstore.py` (`OLD = {"가": ["a"]}`, `NEW = {"가": ["a", "b"]}`, `store(d) = OrgStore(tmp_path / "x" / "기관현황.json", d)`)

```python
def test_no_file_uses_default(tmp_path):
    s = store(tmp_path, OLD)
    assert s.load() == OLD and s.baseline() is None and pending_update(s) is None

def test_save_keeps_baseline(tmp_path):
    store(tmp_path, OLD).save({"가": ["내것"]})
    s = store(tmp_path, NEW)
    assert s.load() == {"가": ["내것"]} and s.baseline() == OLD
    assert pending_update(s) == UpdateInfo(["가 · b"], [], False)

@pytest.mark.parametrize("choice,expected", [("add", ["내것", "b"]), ("keep", ["내것"]), ("replace", ["a", "b"])])
def test_apply_update(tmp_path, choice, expected):
    store(tmp_path, OLD).save({"가": ["내것"]})
    s = store(tmp_path, NEW)
    apply_update(s, choice)
    assert s.load()["가"] == expected and s.baseline() == NEW and pending_update(s) is None
```

  (add: `b`의 앞 항목 `a`가 내게 없고 뒤 항목도 없으므로 맨 뒤.)
  추가 시험: `test_broken_file`(`"{broken"`을 쓴 뒤 `load`는 AppError, `pending_update`는 None, 파일 내용 그대로, `save`는 옮긴 경로를 돌려주고 그 파일에 원래 내용), `test_backup_names_do_not_collide`(두 번 호출 시 다른 경로), `test_write_failure`(`os.replace`를 `PermissionError`로 바꿔치기 → AppError, 원래 파일 그대로).
- [ ] **Step 2:** `python -m pytest tests/test_orgstore.py -q` → FAIL
- [ ] **Step 3:** 구현
- [ ] **Step 4:** `python -m pytest -q` → PASS
- [ ] **Step 5:** 커밋 `직제 저장과 업데이트 판단 추가`

### Task 6: 프로그램을 새 저장 방식으로 전환

**Files:** Modify `cbe_pa/paths.py`, `cbe_pa/agencies.py`, `cbe_pa/pipeline.py`, `cbe_pa/ui.py`, `build.bat`, `tools/make_msix.py`, `기관현황.xlsx`, `tests/conftest.py`, `tests/test_agencies.py`, `tests/test_pipeline.py`, `tests/test_classify.py`, `tests/test_ui.py`; Delete `cbe_pa/agency_sync.py`, `cbe_pa/sync_dialog.py`, `tests/test_agency_sync.py`

**Interfaces (Produces):**

```python
# paths.py  (documents_dir, agency_file, AGENCY_NAME의 옛 용도 삭제)
def data_dir() -> Path       # %APPDATA%\cbe_pa_summary (APPDATA 없으면 ~/AppData/Roaming)
def orgs_file() -> Path      # data_dir()/"기관현황.json"
def settings_file() -> Path
def bundled_orgs() -> Path   # frozen이면 sys._MEIPASS, 아니면 저장소 최상위 / "기관현황.xlsx"
# pipeline.py
def prepare(notice_path: Path, region: str, table: AgencyTable, progress=None) -> Summary   # progress 단계: "notice", "classify"
# ui.py
class App: __init__(self, store: OrgStore); reload_regions(self) -> None; self.orgs: OrgData
```

- [ ] **Step 1:** 저장소의 xlsx를 변환하고 직제표가 같은지 대조한다(한 번만 쓰는 스크립트, scratchpad에 둔다): 변환 전 `load_agency_table` 결과를 잡아 두고 → `write_xlsx(path, read_xlsx(path))` → `table_from_orgs(read_xlsx(path))`의 `regions`, `depts`가 같고 `agencies`는 중복(`제천학생회관`)만 빠졌음을 `assert`. 시트는 `기관현황` 하나가 된다.
- [ ] **Step 2:** 시험을 바꾼다. `conftest.py`에 autouse 픽스처 `monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))`, `agency_table = table_from_orgs(read_xlsx(agency_path))`. `test_pipeline`은 `agency_table`을 넘기고 단계 기대값 `["notice", "classify"]`. `test_ui`의 `App`은 `OrgStore(orgs_file(), {"청주": ["청주교육지원청"], "충주": []})`로 만들고, 안내 문구 기대값은 `[기관현황 편집]에서 추가한 뒤 다시 정리해 주세요.`. `test_agencies`의 `test_load_real_table`은 `agency_table` 기준으로 유지, `load_agency_table`·`make_agency_xlsx` 시험은 삭제(Task 4에서 옮김). `conftest`의 `make_agency_xlsx`는 쓰는 시험이 없으면 삭제.
  `test_ui`에 추가: 저장한 지역이 직제에 없으면 `app.var_region.get()`이 첫 지역.
- [ ] **Step 3:** `python -m pytest -q` → FAIL
- [ ] **Step 4:** 구현. `main()`: `OrgStore(orgs_file(), read_xlsx(bundled_orgs()))`(AppError면 알리고 종료) → `store.load()`가 AppError면 알리고 `store.default` 사용. 정리 실행은 시작 시점의 `table_from_orgs(self.orgs)`를 넘긴다. ↻·[기관현황 열기]·[기관현황 폴더 열기]와 해당 메서드를 지운다(편집 버튼은 Task 7). `STATUS_STEPS`의 `agency` 삭제. `pipeline`의 지역 오류 문구는 `기관현황에 '{region}' 지역이 없습니다.\n지역을 다시 선택해주세요.`. `load_agency_table`과 그 도우미를 삭제.
  `build.bat`: PyInstaller에 `--add-data "*.xlsx;."` 추가(배치 파일에 한글 파일명을 쓰지 않는다), 주석 갱신. `make_msix.py`: xlsx 복사 줄 삭제.
- [ ] **Step 5:** `python -m pytest -q` → PASS. `.\build.bat` 후 `python -m PyInstaller.utils.cliutils.archive_viewer -l -b dist\cbe_pa_summary.exe`에 xlsx가 `기관현황.xlsx` 하나만 있는지 확인. exe를 빈 폴더에 복사해 실행 → 지역 목록이 뜨고 exe 옆에 파일이 생기지 않는다.
- [ ] **Step 6:** 커밋 `기본 직제를 exe에 넣고 AppData에 저장`

### Task 7: 편집 창

**Files:** Create `cbe_pa/org_edit.py`, `cbe_pa/org_editor.py`, `tests/test_org_edit.py`, `tests/test_org_editor.py`; Modify `cbe_pa/ui.py`

**Interfaces:**
- Consumes: `orgdata.*`, `orgstore.OrgStore`
- Produces:

```python
# org_edit.py — 창 없는 편집 동작. 문자열 반환은 안내 문구("" = 성공)
class OrgEdit:
    def __init__(self, orgs: OrgData)            # 복사본을 .orgs에 둠
    def add_region(self, name) -> str            # "지역 이름을 입력하세요." / "이미 있는 지역입니다: {name}"
    def rename_region(self, old, new) -> str     # 위치 유지
    def delete_region(self, name) -> None
    def move_region(self, name, delta) -> bool
    def add_names(self, region, text, selected: list[int]) -> tuple[list[int], int]   # (넣은 자리, 건너뛴 중복 수)
    def edit_name(self, region, index, new) -> str   # "기관 이름을 입력하세요." / "이 지역에 이미 있는 기관입니다: {name}"
    def delete_names(self, region, indices) -> list[int]       # 다음에 고를 자리(0~1개)
    def move_names(self, region, indices, delta) -> list[int]  # 하나라도 끝이면 그대로
    def move_names_to(self, region, indices, target) -> list[int]   # target: 옮기기 전 목록의 끼울 자리 0..len
# org_editor.py
class OrgEditorWindow(tk.Toplevel):
    def __init__(self, parent, orgs: OrgData, default: OrgData, on_save: Callable[[OrgData], bool])
    # on_save가 True면 닫힘, False면 창 유지. 대화상자는 속성(confirm, notify, ask_text, show_import_guide,
    # ask_import_mode, pick_xlsx, pick_save_path)으로 두어 시험에서 바꿔 끼운다.
```

동작 세부(줄 선택·추가 위치·스크롤 유지·불러오기 흐름)는 `OrgEditorForm.cs`를 따른다.

- [ ] **Step 1:** `test_org_edit.py`

```python
def edit(): return OrgEdit({"가": ["a", "b", "c", "d"], "나": []})

def test_add_below_selection_cleans_and_skips():
    e = edit()
    assert e.add_names("가", "  x \t\n\n a \ny\nx\n", [1]) == ([2, 3], 2)
    assert e.orgs["가"] == ["a", "b", "x", "y", "c", "d"]

def test_add_without_selection_goes_last():
    e = edit(); e.add_names("가", "x", []); assert e.orgs["가"][-1] == "x"

def test_move():
    e = edit()
    assert e.move_names("가", [0, 2], -1) == [0, 2] and e.orgs["가"] == ["a", "b", "c", "d"]
    assert e.move_names_to("가", [0, 2], 4) == [2, 3] and e.orgs["가"] == ["b", "d", "a", "c"]

def test_region_rules():
    e = edit()
    assert e.add_region(" ") == "지역 이름을 입력하세요."
    assert e.rename_region("가", "나") == "이미 있는 지역입니다: 나"
    assert e.rename_region("가", "다") == "" and list(e.orgs) == ["다", "나"]

def test_source_not_mutated():
    src = {"가": ["a"]}; OrgEdit(src).delete_names("가", [0]); assert src == {"가": ["a"]}
```

- [ ] **Step 2:** FAIL 확인 → `org_edit.py` 구현 → PASS
- [ ] **Step 3:** `test_org_editor.py`: 창을 만들고(`win.update()`) 대화상자 속성을 바꿔 다음을 확인한다.
  - `test_depts_are_indented`: 목록 표시 문자열이 부서는 `"    교육과"`, 기관은 `"가초"`(저장 값은 들여쓰기 없음)
  - `test_import_add_new` / `test_import_replace` / `test_import_cancel`
  - `test_import_locked_file_keeps_data`: `pick_xlsx`가 가리키는 파일 읽기가 AppError → `notify` 호출, 직제 그대로
  - `test_save_with_no_region_blocked`: `notify("지역이 하나도 없습니다. 지역을 추가한 뒤 저장해 주세요.")`, 창 유지
  - `test_save_failure_keeps_window`: `on_save`가 False → `win.winfo_exists()`
  - `test_save_template`: 저장한 xlsx를 `read_xlsx`한 값이 편집 중 직제와 같음
- [ ] **Step 4:** `org_editor.py` 구현. 목록은 `tk.Listbox(selectmode="extended", exportselection=False)`. 끌기: 이미 고른 줄을 수정키 없이 누르면 `"break"`로 선택을 유지하고, 놓은 위치의 위/아래 절반으로 `target`을 정해 `move_names_to`. 안 끌고 놓았으면 그 줄만 선택. 창은 모달(`transient` + `grab_set`), 크기 700x540. 안내 창의 설명 문구: `1행은 제목, A열은 지역, B열은 기관·부서 이름입니다. 위에서부터 직제순(교육지원청 → 부서 → 기관)으로 적어 주세요.` 편집 창 아래 설명: `고른 줄 아래에 들어갑니다(없으면 맨 아래). 한 줄에 하나씩, 엑셀에서 복사해도 됩니다.`
- [ ] **Step 5:** `ui.py` 지역 카드에 [기관현황 편집] 버튼. `on_save`: `store.save(orgs)`가 AppError면 오류창 후 False, 옮긴 파일 경로가 있으면 알림, 성공이면 `self.orgs` 갱신·`reload_regions()`·True. 정리 실행 중(`_busy`)에는 열지 않는다.
- [ ] **Step 6:** `python -m pytest -q` → PASS. 프로그램을 띄워 창을 캡처로 확인하고, 실제 마우스로 여러 줄 끌기를 점검한다(시작 전 사용자에게 마우스·키보드를 두라고 알려 확인받는다).
- [ ] **Step 7:** 커밋 `기관현황 편집 창 추가`

### Task 8: 업데이트 선택 창

**Files:** Create `cbe_pa/org_update_dialog.py`, `tests/test_org_update_dialog.py`; Modify `cbe_pa/ui.py`

**Interfaces:**
- Consumes: `orgstore.pending_update, apply_update, UpdateInfo`
- Produces: `ask_update(parent, info: UpdateInfo, on_ready: Callable | None = None) -> str` → `"add" | "keep" | "replace" | "later"`. `on_ready(window)`는 시험이 창을 조작하는 통로.

문구는 `OrgUpdateForm.cs`와 같다: 제목 `직제 업데이트`, `기본 직제가 바뀌었습니다.`, 요약은 `기관 순서가 바뀌었습니다.` / `추가할 새 기관이 없습니다.` / `새 기관 {n}곳 · 없어진 기관 {m}곳`, [자세히], 라디오 `새 기관만 추가 (내 순서·수정은 그대로)`(기본) / `내 직제 유지` / `새 직제로 바꾸기 (내가 고친 내용은 사라집니다)`, [확인] [나중에].

- [ ] **Step 1:** 시험: 기본 선택으로 확인 → `"add"`; `keep`·`replace` 라디오 선택 후 확인; 창 닫기와 [나중에] → `"later"`; 요약 문구 세 가지.
- [ ] **Step 2:** FAIL → 구현 → PASS
- [ ] **Step 3:** `App`이 뜬 뒤 `after`로 `pending_update`를 확인해 창을 띄우고 `apply_update`, `self.orgs` 갱신, `reload_regions()`. 추가했으면 `새 기관 {n}곳을 추가했습니다.` 알림. 저장 실패는 오류창. `destroy()`에서 이 `after`도 취소.
- [ ] **Step 4:** `python -m pytest -q` → PASS. `APPDATA`를 임시 폴더로 바꾸고 기준이 다른 JSON을 만들어 실행해 창을 캡처로 확인.
- [ ] **Step 5:** 커밋 `기본 직제 업데이트 선택 창 추가`

### Task 9: 문서와 최종 점검

**Files:** Modify `README.md`, `docs/privacy.md`, `docs/store_listing.md`, `docs/progress.md`, `AGENTS.md`, `cbe_pa/AGENTS.md`, `C:\Dev\CLAUDE.md`

- [ ] **Step 1:** README: 설치(exe만), 사용법의 [기관현황 편집]·항상 기억, '기관현황.xlsx 작성 방법'을 편집 창·엑셀 불러오기 안내로 교체, 폴더 구성 예시 삭제, `3.0.0에서 고쳐 쓰던 기관현황.xlsx는 [기관현황 편집] → [엑셀에서 불러오기]로 가져오세요.`
- [ ] **Step 2:** `privacy.md` 3절 표를 `%APPDATA%` 두 파일과 백업으로, 삭제 시 설명(스토어 앱은 함께 지워짐)으로 교체하고 시행일 갱신. `store_listing.md`의 설명·기관현황 파일 절·인증 메모를 갱신하고 4번 스크린샷은 `다시 찍어야 함`으로 표시.
- [ ] **Step 3:** `C:\Dev\CLAUDE.md`의 인사발령 도우미 절 두 줄을 바꾼 뒤 그 저장소에서 커밋·푸시(사용자 승인됨):
  - `- GitHub 릴리즈에는 exe를 zip으로 압축해 올린다.`
  - `` - `기관현황.xlsx`를 고치면 exe를 다시 빌드하고 스토어 MSIX를 새로 만든다. GitHub zip은 GitHub 릴리즈를 요청받았을 때 새로 만든다. ``
  - `AGENTS.md`의 같은 내용(파일 표, Manual Notes)도 맞춘다.
- [ ] **Step 4:** 최종 점검: `python -m pytest -q`, `.\build.bat`, 빌드한 exe로 `tests\fixtures\sample.hwp` 정리 → 결과 엑셀이 A1부터이고 비고에 기간이 없음을 확인. 편집 → 저장 → 재실행 시 유지.
- [ ] **Step 5:** `docs/progress.md` 갱신, 커밋·푸시.
