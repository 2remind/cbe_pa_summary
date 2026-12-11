# cbe_pa

**Parent context:** `../AGENTS.md`  
**Generated:** 2026-12-06 · **Updated:** 2026-12-08

## Purpose
프로그램 본체입니다. 처리 흐름은 읽기(`hwp5`/`hwpx` → `docmodel`) → 해석(`notice`) → 지역별 정리(`classify`) → 저장(`report`)이며 `pipeline`이 묶고 `ui`가 호출합니다. 직제(기관현황)는 `orgdata`(자료) → `orgstore`(저장·업데이트) → `org_edit`/`org_editor`/`org_update_dialog`(편집·선택 화면)이 맡고, `agencies.table_from_orgs`로 정리에 넘깁니다.

## Key Files
| File | 설명 |
|---|---|
| `pipeline.py` | 화면이 부르는 처리 흐름 |
| `hwp5.py` | olefile·zlib으로 한글 5.0 레코드 해석 |
| `hwpx.py` | hwpx(zip + XML) 읽기 |
| `docmodel.py` | hwp·hwpx 공통 문서 모델(문단, 글상자, 표) |
| `notice.py` | 문서 모델에서 발령 목록 추출 |
| `sentence.py` | 문장형 임용사항 해석 |
| `rank.py` | 직급 문자열 해석과 정렬 키 |
| `ordering.py` | 임용서 작성 순서 |
| `agencies.py` | 직제를 기관·지원청 부서로 나눈 직제표, 기관 이름 맞추기, 지역 판정, 직제순 |
| `orgdata.py` | 직제 자료(지역 → 직제순 이름), 공통 직제 데이터(`orgs.json`) 읽기, 부서 판별, xlsx 읽기·쓰기, 합치기 |
| `orgstore.py` | `기관현황.json` 저장·백업, 기본 직제가 바뀌었는지 판단과 반영 |
| `org_edit.py` | 창 없는 직제 편집 동작 |
| `org_editor.py` | [기관현황 편집] 창과 엑셀 불러오기 대화상자 |
| `org_update_dialog.py` | 기본 직제 업데이트 선택 창 |
| `classify.py` | 지역의 전입·전출 칸 분류와 정렬 |
| `report.py` | 결과 엑셀(`전의` 시트) 작성 |
| `ui.py` | 화면 |
| `settings.py` | `config.json` 읽기·쓰기 |
| `paths.py` | `%APPDATA%\cbe_pa_summary`의 사용자 파일과 exe 안 기본 직제의 경로 |
| `errors.py` | 안내창으로 보여 줄 `AppError` |

## For AI Agents

### Working In This Directory
- 판단하지 못한 발령은 빼지 말고 '확인 필요'(노란색)로 남깁니다.
- `config.json`의 키(`region`, `save_mode`)는 기존 사용자와 호환돼야 합니다. `기관현황.json`의 형식(`orgs`, `base`)도 마찬가지입니다.
- 이름이 `과`·`센터`·`담당관`·`팀`·`국`으로 끝나면 지원청 부서입니다(`orgdata.is_dept`). 이 끝말 목록은 `orgs.json`의 `dept_endings`에서 읽습니다.
- exe 옆과 '문서' 폴더에는 파일을 두지 않습니다.

### Testing Requirements
- 시험은 `tests/test_<모듈>.py`에 둡니다.

### Common Patterns
- 사용자에게 보여 줄 오류는 `errors.AppError`를 씁니다.

## Dependencies

### Internal
- `ui` → `pipeline` → 읽기·해석·분류·출력 모듈
- `ui` → `org_editor`·`org_update_dialog`·`orgstore` → `orgdata`

### External
- olefile, openpyxl, customtkinter, tkinterdnd2

## Manual Notes

이 제목 아래의 내용은 사람이 적은 것으로, 다시 생성할 때 보존합니다.
