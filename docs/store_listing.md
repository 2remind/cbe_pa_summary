# Microsoft Store 등록 문구 (초안)

파트너센터 제출 화면에 그대로 붙여넣을 수 있게 정리한 문구다. 값이 바뀌면(버전, 기능) 이 파일도 같이 고친다.

## 1. 제품 정보

| 항목 | 값 |
|---|---|
| 제품 이름(예약한 이름) | 충북교육청 지방공무원 인사발령 도우미 |
| 카테고리 | 생산성 (Productivity) |
| 가격 | 무료 |
| 판매 시장 | 대한민국 |
| 지원 언어 | 한국어 |
| 지원 연락처 | https://github.com/2remind/cbe_pa_summary/issues |
| 웹사이트 | https://github.com/2remind/cbe_pa_summary |
| 개인정보처리방침 URL | https://github.com/2remind/cbe_pa_summary/blob/main/docs/privacy.md |
| 키워드 (최대 7개) | 인사발령, 충북교육청, 지방공무원, 전입전출, 발령서, 엑셀 정리, 교육청 |

개인정보처리방침 URL은 `docs/privacy.md`를 `main`에 푸시한 뒤에야 열린다. 제출 전에 푸시되었는지 확인한다.

## 2. 짧은 설명 (Short description, 최대 200자)

충북교육청 인사발령서(hwp·hwpx)를 끌어다 놓으면 선택한 지역의 전입·전출을 직급·직렬별로 정리해 엑셀로 만들어 주는 프로그램입니다.

## 3. 설명 (Description)

충북교육청 인사발령서에서 우리 지역의 전입·전출만 골라, 직급·직렬 순서대로 정리한 엑셀 파일을 만들어 줍니다.

※ 개인이 만든 비공식 프로그램이며 충청북도교육청과 관련이 없습니다.

■ 이렇게 쓰세요
1. 인사발령서 파일(.hwp, .hwpx)을 창 위로 끌어다 놓거나 [인사발령서 선택]을 누릅니다.
2. 오른쪽에서 지역을 고릅니다.
3. [정리 시작]을 누르면 잠시 후 결과 엑셀이 자동으로 열립니다.

■ 주요 기능
- 한글(아래아한글) 프로그램이 없어도 인사발령서를 읽습니다.
- 선택한 지역의 전입·전출을 직급·직렬별로 자동 분류하고 직제 순서로 정렬합니다.
- 모든 발령 유형을 표시하고, 전문경력관·별정직 칸을 따로 둡니다.
- 사람이 한 번 더 확인해야 하는 줄은 노란색으로 표시합니다.
- 기관현황에 없는 기관은 안내해 주며, 기관현황은 프로그램 안에서 바로 고칠 수 있습니다.
- 마지막에 고른 지역과 저장 위치를 기억합니다.
- 인터넷 연결이 필요 없고, 인사발령서와 결과 파일은 내 컴퓨터 밖으로 나가지 않습니다.

■ 기관현황
기관(학교)과 부서 목록이 프로그램에 기본으로 들어 있습니다. [기관현황 편집]에서 지역과 기관·부서를 추가·삭제하고 순서를 바꾸거나, 엑셀 파일에서 불러올 수 있습니다. 목록을 고쳐 저장해 둔 상태에서 업데이트로 기본 목록이 바뀌면 새 기관만 추가할지, 내 목록을 유지할지, 새 목록으로 바꿀지 물어봅니다.

## 4. 새로운 기능 (What's new, 이 버전 설명)

v3.1.0
- 기관현황을 프로그램 안에서 고칠 수 있습니다. 엑셀에서 불러오기도 됩니다.
- 업데이트로 기본 기관 목록이 바뀌면 반영 방법을 고를 수 있습니다.
- 결과 엑셀이 A1 셀부터 시작하고, 비고에 기간을 적지 않습니다.
- 선택한 지역과 저장 방식을 항상 기억합니다.
- 3.0.0에서 기관현황.xlsx를 고쳐 썼다면 [기관현황 편집] → [엑셀에서 불러오기]로 가져오세요.

(다음 버전부터는 `docs/change.md`의 해당 버전 내용을 옮겨 쓴다.)

## 5. 스크린샷

`images/store/`의 1920×1080 PNG 4장을 번호 순서대로 올린다. (스토어 기준: 1366×768 이상 3840×2160 이하)

| 순서 | 파일 | 내용 | 상태 |
|---|---|---|---|
| 1 | `images/store/1_main.png` | 메인 화면 | 다시 찍어야 함 ([기관현황 편집] 단추, 옵션 변경) |
| 2 | `images/store/2_region.png` | 지역 선택 | 다시 찍어야 함 (메인 화면 변경) |
| 3 | `images/store/3_result.png` | 결과 엑셀 | 다시 찍어야 함 (A1부터 시작, 비고에 기간 없음) |
| 4 | `images/store/4_diff.png` | 기관현황 편집 창 (지금 파일은 없어진 '기관현황 차이 안내 창') | 다시 찍어야 함 |

- 화면 속 이름은 모두 `tests/fixtures`의 가상 인사발령서에서 나온 것이다. 실제 인명은 없다.
- 프로그램 화면이 바뀌면 다시 찍는다. (`images/screenshot.png`와 함께 점검)

## 6. 인증 참고사항 (Notes for certification)

심사원이 볼 수 있는 영어·한국어 메모란이다. 아래를 그대로 쓴다.

> 이 앱은 충북교육청 인사발령서(.hwp/.hwpx) 파일을 읽어 엑셀(.xlsx)로 정리하는 데스크톱 앱입니다. 로그인이나 계정이 필요 없습니다.
> 테스트 방법: 인사발령서 샘플이 없으면 앱 실행, 지역 선택, [기관현황 편집] 창(추가·수정·저장, 엑셀에서 불러오기)까지 확인할 수 있습니다. 발령서 파일은 교육청 내부 문서라 공개 샘플이 없습니다. 필요하면 지원 연락처로 알려 주세요.
> This is a desktop app that reads Chungbuk office of education personnel notices (.hwp/.hwpx) and exports a summary to Excel. No sign-in is required. The app works offline.

## 7. runFullTrust 기능 사유 (제한된 기능 설명)

패키지 매니페스트에 `runFullTrust`를 선언했기 때문에, 제출 화면의 "제한된 기능(restricted capabilities)" 사유란에 설명을 써야 한다. (일반 Win32 데스크톱 프로그램을 MSIX로 묶을 때 필수인 기능이다.)

> This is an existing Win32 desktop application (Python, packaged with PyInstaller) converted to MSIX. runFullTrust is required to run the Win32 executable. The app reads the user-selected personnel-notice file, writes the resulting Excel file next to it (or to a folder the user chooses), and opens that file with the default application. It keeps its agency list and settings in its app data folder, and reads or writes an agency-list Excel file only when the user picks one. It makes no network connections.

## 8. 연령 등급 설문 (IARC)

생산성 앱이라 모든 항목에 "아니오"로 답한다. 폭력·성적 내용·도박·욕설·사용자 간 소통·위치 공유·구매 모두 해당 없음. 예상 등급은 전체 이용가(3+).

## 9. 제출 전 확인

- [ ] 제품 이름 예약, 제품 ID 3개를 `msix/identity.json`에 입력
- [ ] `python tools/make_msix.py`로 제출용 MSIX 생성
- [ ] 개인정보처리방침이 `main`에 푸시되어 URL이 열린다
- [x] 스크린샷에 실제 인명이 없다 (가상 이름 사용)
- [ ] "비공식 프로그램" 문구가 설명에 들어 있다 (기관명 사칭으로 오해받지 않게)
