# cbe_pa

**Parent context:** `../AGENTS.md`  
**Generated:** 2026-12-06 · **Updated:** 2026-12-06

## Purpose
프로그램 본체입니다. 처리 흐름은 읽기(`hwp5`/`hwpx` → `docmodel`) → 해석(`notice`) → 지역별 정리(`classify`) → 저장(`report`)이며 `pipeline`이 묶고 `ui`가 호출합니다.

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
| `agencies.py` | `기관현황.xlsx` 읽기, 기관 이름 맞추기, 지역 판정, 직제순 |
| `classify.py` | 지역의 전입·전출 칸 분류와 정렬 |
| `report.py` | 결과 엑셀(`전의` 시트) 작성 |
| `ui.py` | 화면 |
| `settings.py` | `config.json` 읽기·쓰기 |
| `paths.py` | exe(또는 저장소 최상위) 옆 파일 경로 |
| `updater.py` | 새 버전 확인 |
| `errors.py` | 안내창으로 보여 줄 `AppError` |

## For AI Agents

### Working In This Directory
- 판단하지 못한 발령은 빼지 말고 '확인 필요'(노란색)로 남깁니다.
- `config.json`의 키(`remember`, `region`, `save_mode`)는 기존 사용자와 호환돼야 합니다.
- 새 버전 확인은 인터넷이 안 되거나 응답이 이상하면 조용히 넘어가야 합니다.

### Testing Requirements
- 모듈마다 `tests/test_<모듈>.py`가 대응합니다.

### Common Patterns
- 사용자에게 보여 줄 오류는 `errors.AppError`를 씁니다.

## Dependencies

### Internal
- `ui` → `pipeline` → 읽기·해석·분류·출력 모듈

### External
- olefile, openpyxl, customtkinter, tkinterdnd2

## Manual Notes

이 제목 아래의 내용은 사람이 적은 것으로, 다시 생성할 때 보존합니다.
