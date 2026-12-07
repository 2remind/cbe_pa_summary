# tests

**Parent context:** `../AGENTS.md`  
**Generated:** 2026-12-06 · **Updated:** 2026-12-08

## Purpose
pytest 시험입니다.

## Key Files
| File | 설명 |
|---|---|
| `conftest.py` | 공용 픽스처(`%APPDATA%` 격리, 시험 전체가 함께 쓰는 프로그램 창 `app`) |
| `test_*.py` | `cbe_pa/` 모듈별 시험 |
| `test_orgdata.py`, `test_orgstore.py`, `test_org_edit.py` | 직제 자료·저장·편집 동작 |
| `test_org_editor.py`, `test_org_update_dialog.py` | 편집 창·업데이트 선택 창 |
| `fixtures/sample.hwp, sample.hwpx` | 비식별화한 시험용 발령서 |

## For AI Agents

### Working In This Directory
- 시험 자료에는 실제 개인정보를 넣지 않습니다.
- 화면 시험은 Tk 루트를 새로 만들지 말고 `app` 픽스처를 씁니다.
- 대화상자는 창 속성(`confirm`, `notify`, `ask_text` 등)을 바꿔 끼워 시험합니다.

### Testing Requirements
- 저장소 최상위에서 `python -m pytest`

## Dependencies

### Internal
- `../cbe_pa/`

## Manual Notes

이 제목 아래의 내용은 사람이 적은 것으로, 다시 생성할 때 보존합니다.
