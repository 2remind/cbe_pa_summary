# cbe_pa_summary

**Generated:** 2026-12-06 · **Updated:** 2026-12-08

## Purpose
충북교육청 지방공무원 인사발령서(`.hwp`·`.hwpx`)를 읽어, 고른 지역의 전입·전출을 직급·직렬별로 정리한 검토용 엑셀을 만드는 Windows 프로그램입니다. 한글 프로그램 없이 파일을 직접 해석합니다.

## Key Files
| File | 설명 |
|---|---|
| `cbe_pa_summary.py` | 얇은 진입점 |
| `build.bat` | PyInstaller로 `dist\cbe_pa_summary.exe` 빌드(스토어 MSIX의 재료) |
| `THIRD_PARTY_NOTICES.txt` | 오픈소스 고지문(`tools/make_notices.py`가 만듦). exe와 MSIX에 함께 넣음 |
| `orgs.json` | exe에 넣는 기본 직제. `cbe_orgs` 저장소에서 복사한 것이라 여기서 고치지 않음 |
| `pyproject.toml` | pytest 설정 |
| `requirements.txt / requirements-dev.txt` | 실행 / 개발 의존성 |

## Subdirectories
| Directory | 설명 |
|---|---|
| `cbe_pa/` | 프로그램 코드 (`cbe_pa/AGENTS.md`) |
| `tests/` | pytest 시험 (`tests/AGENTS.md`) |
| `tools/` | 개발 PC 전용 도구 (`tools/AGENTS.md`) |
| `docs/` | `change.md` 버전 이력, `progress.md` 진행 상황, `superpowers/` 설계·구현 계획 |
| `images/` | README 화면 사진 |

## For AI Agents

### Working In This Directory
- 규칙의 근거는 `docs/superpowers/specs/2026-12-05-rewrite-design.md`이며, 기관현황·결과 배치·옵션은 `2026-12-07-agency-editor-design.md`가 우선합니다.
- 코드 주석의 '설계 N절'은 직제 모듈(`orgdata`, `orgstore`, `org_edit`, `org_editor`, `org_update_dialog`)에서는 agency-editor 설계를, 그 밖에서는 rewrite 설계를 가리킵니다.
- 버전 문자열은 `cbe_pa/__init__.py`의 `__version__`에 있습니다.
- `config.json`은 개인 설정이라 커밋하지 않습니다.
- 배포는 Microsoft 스토어로만 합니다.
- 기본 직제는 `file_renamer`와 함께 씁니다. `cbe_orgs`의 `직제.xlsx`를 고치고 `python sync.py`를 실행한 뒤, exe를 다시 빌드하고 MSIX를 새로 만듭니다.

### Testing Requirements
- `pip install -r requirements.txt -r requirements-dev.txt` 후 `python -m pytest`
- 기능을 고칠 때는 실패하는 시험을 먼저 씁니다.

## Dependencies

### External
- olefile, openpyxl, customtkinter, tkinterdnd2
- pywin32 (`tools/` 전용), pytest, pyinstaller

## Manual Notes

이 제목 아래의 내용은 사람이 적은 것으로, 다시 생성할 때 보존합니다.

- 작업 지침은 상위 작업 폴더의 `CLAUDE.md`(별도 저장소)를 따릅니다.
- 화면이 바뀌었으면 `images/screenshot.png`와 스토어용 스크린샷(`images/store/`)을 다시 찍습니다.
- 스토어 주소는 `https://apps.microsoft.com/detail/<msix/identity.json의 store_id>`입니다.
- 버전을 올려 푸시하기 전에 `README.md`, `docs/change.md`, `images/screenshot.png`를 살펴보고 필요한 것은 함께 커밋합니다.
- 공개 저장소입니다. 실제 인사발령서나 개인정보를 커밋하지 않습니다.
