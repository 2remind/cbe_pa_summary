# tools

**Parent context:** `../AGENTS.md`  
**Generated:** 2026-12-06 · **Updated:** 2026-12-19

## Purpose
개발 PC 전용 보조 도구입니다. 배포 프로그램에는 들어가지 않습니다.

## Key Files
| File | 설명 |
|---|---|
| `make_notices.py` | 배포 파일에 넣는 `THIRD_PARTY_NOTICES.txt` 생성. 파이썬·라이브러리 버전이 바뀌면 다시 실행 |
| `make_hwpx.py` | 한글로 `sample.hwp`를 열어 `sample.hwpx`로 저장 |
| `make_msix.py` | 빌드한 exe로 Microsoft 스토어 제출용(`--test`는 설치 점검용) MSIX 생성 |

## For AI Agents

### Working In This Directory
- `make_hwpx.py`는 한글 프로그램을 실제로 조작하므로 필요할 때만 실행합니다.
- `make_msix.py`는 `build.bat`으로 exe를 먼저 만든 뒤 실행합니다.
- `--test`용 인증서를 PC에 등록하기 전에는 사용자 확인을 받고, 점검 후 앱과 인증서를 제거합니다.

## Dependencies

### External
- pywin32, 한컴오피스 한글 (`make_hwpx.py`)
- Pillow, PyInstaller, Windows SDK의 MakeAppx·SignTool (`make_msix.py`)

## Manual Notes

이 제목 아래의 내용은 사람이 적은 것으로, 다시 생성할 때 보존합니다.
