# DungeonExplorers 운영관리 UI·UX 전면 리뉴얼 구현계획서

**작성일:** 2026-09-22  
**목적:** 명령어·좁은 편집폼·원시 JSON 중심 운영 화면을, 실제 운영자가 버튼으로 사용하는 전체 화면 관리 도구로 교체한다.  
**문서 상태:** 현행 코드 열람에 근거한 구현 계획. 제품 수정·빌드·회귀 테스트·Maker 런타임 검증은 수행하지 않았다.

> **완성 기준은 ‘서버에 기능이 있다’가 아니다. 운영자가 계정 표에서 대상을 찾고, 상세를 읽고, 회수 또는 보상을 검토·실행하고, 결과와 감사기록을 확인하는 전 과정을 명령어 없이 끝낼 수 있어야 한다.**

## 0. 이번 계획의 기준과 범위

### 0.1 조사 기준

프로젝트는 `C:/DungeonExplorers`이며 도구 경로는 `/dungeonexplorers`이다. 조사 시 Git HEAD는 `81da504c7e499596b5e5660f2467eaa3243ead9f`, 브랜치는 `feature/ui4`였다. 운영 UI·서버·카탈로그 등에 커밋되지 않은 변경이 있으므로, **HEAD의 과거 코드가 아니라 열람 당시 작업 트리**를 기준으로 작성했다. 여러 파일을 순차적으로 읽었으므로 원자적 저장소 스냅샷은 아니다. 구현 시작 시 변경 내역을 다시 확인하고 다른 작업자의 수정은 보존한다.

`AGENTS.md`, `Docs/Operations/MSW_Responsibility_Boundary.md`, 기존 운영자 관리 계획서, 운영 콘솔·계정 조회 문서 및 관련 코드·빌더를 대조했다. 본문의 기존 메서드·줄 번호는 조사 시점 근거이며, 새 파일·새 API·새 메서드는 반드시 **[신규 제안]** 또는 **[변경 제안]**으로 표시한다.

첨부 화면은 실제 사용 화면의 문제를 확인하는 자료다. 스크린샷만으로 권한 상태, 운영 플래그 실효값, 엔진 실행 결과까지 확인했다고 간주하지 않는다. CSV의 기본값과 현재 서버의 실효값도 구분한다.

### 0.2 반드시 반영할 사용자 요구

- 계정 목록은 화면 한쪽에 끼워 넣는 작은 표가 아니라 **본문 전체를 쓰는 엑셀형 데이터 표**다.
- 계정 행을 누르면 계정 상세, 상세 분류를 누르면 해당 분류, 회수·보상 버튼을 누르면 해당 작업 페이지로 **본문 전체가 전환**된다.
- 평상시 운영에 콘솔 명령, JSON 해석, 템플릿·자산 ID 암기를 요구하지 않는다.
- 모든 페이지의 버튼·입력·표·상태·문구를 통일한다. 정보가 없거나 작업이 막혔으면 이유와 다음 행동을 보여준다.
- 회수와 개인 보상은 인증된 **운영자 본인의 MSW 계정 DB 감사 원장**에 기록한다. 공유 작업 문서나 화면 로그로 대체하지 않는다.
- 이미 있는 기능은 화면 연결까지 조사해 빠짐없이 배치한다. 아직 안전하게 노출할 수 없는 기능은 이유와 선행 구현을 명시한다.

### 0.3 이번에 하지 않을 것

웹사이트처럼 **사용하는 인게임 UI**를 만드는 것이지, 새 웹서버·React 운영사이트·외부 쓰기 관리자·별도 인증 플랫폼을 만드는 것이 아니다. 프로젝트의 기존 UI 빌더·네트워킹·서버 서비스·저장 트랜잭션을 재사용한다.

계정 표는 기본적으로 조회용이다. 셀 더블클릭으로 재화를 직접 고치거나 붙여넣기로 수백 계정의 DB를 변경하는 기능, 계산식 엔진, 새 대량 회수 엔진은 범위 밖이다. 운영 변경은 사유와 검토 단계를 가진 명시적 작업으로만 수행한다.

고객지원/버그 조사용 기존 사건 수집·다운로드·HTML 분석기의 데이터 형식과 처리 경로는 유지한다. 문의함의 읽기·첨부·내보내기 로직은 재사용하며 외곽 화면과 관리 화면 연결만 정돈한다. 성장 시뮬레이터, 별도 분석기 통합, 게임 밸런스, 플랫폼 세션·락·소유권 처리는 변경하지 않는다.

---

## 1. 현재 화면이 불편한 이유: 코드로 확인한 사실

| 항목 | 현행 근거 | 운영자에게 생기는 문제 | 리뉴얼 조치 |
|---|---|---|---|
| 전체 계정 목록이 표를 열지 않는다 | `OperationsAdminUILogic.OnBeginPlay`:204–205가 `accounts list`, `accounts archive 1000`을 콘솔에 전달 | 목록/내보내기 버튼을 눌러도 다시 명령을 실행하고 결과를 해석해야 함 | 계정 목록/내보내기 작업 페이지에 직접 연결 |
| 표가 실제 셀 구조가 아니다 | `OperatorPlayerManagementUILogic.PadCell/ShowTable`:122–179가 두 개의 긴 문자열을 생성 | 열별 정렬·선택·가독성·긴 이름·독립 버튼·행 높이 관리가 불가능 | 행 객체와 실제 셀 엔티티로 렌더링 |
| 표가 기존 편집폼에 덧붙어 있다 | `patch_operator_player_table_ui.cjs`:3–15의 `PlayerIdentity`, `PlayerScroll/Columns` | 본문 전체를 쓰지 못하고 좌측 목록/폼/표가 경쟁 | 구 `Content/Grid/Editor` 구조 폐기, 전폭 `PageHost` 사용 |
| 숫자 영역의 부모 표시 상태도 연결 점검이 필요하다 | 같은 빌더의 `PlayerScroll`은 `enable:false`, `ShowTable`은 자식 `ColumnText` 표시를 변경 | 텍스트를 채웠어도 계층상 보이지 않을 수 있음 | 새 페이지의 부모→viewport→row 활성 상태를 자동 검증. 이 항목은 런타임 재현 미실시 |
| 상세가 원시 데이터다 | `OperatorPlayerManagementUILogic.OnPlayerDetail`:252–267, 특히 263–265의 `JSONEncode(payload.rows)` | 대원·장비·시설을 운영 정보로 읽지 못함 | 분류별 표와 이름·등급·상태·수치 표시 모델 도입 |
| 필터·회수 등이 숨은 명령문이다 | `OperationsAdminUILogic.PrepareApply`:377–445 | `filter`, `sort`, `cols`, `reclaim`, `restore`, `audit`, 분류명을 외워야 함 | 검색 필드·필터 빌더·열 선택·분류 탭·작업 버튼으로 대체 |
| 일반 운영 저장도 콘솔을 다시 연다 | `BuildCommandDraft`:342–374, `ConfirmApply`:458–471 | 작성→검토→콘솔→실행의 중복 단계 | 폼→서버 검토→확정→결과 페이지. 일반 흐름에서 콘솔 제거 |
| 목록 로딩이 자동으로 첫 계정 상세를 요청한다 | `OperatorPlayerManagementUILogic.OnPlayerList`:223–248, 마지막 `SelectRow(1)` | 운영자가 선택하지 않았는데 화면/선택이 바뀜 | 목록은 목록으로 유지. 행 클릭 시에만 상세 진입 |
| 실행 결과가 짧은 코드 문자열이다 | `OnCommit`:311–320, `OnRestore`:298–307 | ‘접수’, ‘반영’, ‘감사 저장 대기’를 구별하기 어려움 | 결과 페이지에서 작업 효과와 감사 상태를 따로 표시 |
| 기능 이름·설명이 일부만 정의돼 있다 | `OperationsAdminUILogic.FeatureName`:57–61의 제한된 하드코딩 | 새 플래그는 긴 영문 ID로 노출 | 전체 기능의 한국어 이름·영향·차단 사유 메타데이터 작성 |

**판정:** 색과 버튼 스킨만 고치면 해결되지 않는다. 목록·상세·편집·결과를 한 폼에 몰아넣은 화면 구성, 콘솔 중심 조작, 문자열 기반 표시를 함께 교체해야 한다.

### 1.1 ‘기능이 없다’와 ‘있지만 쓰기 어렵다’를 구분한다

계정 목록/분류별 상세, 회수 미리보기/확정, 작업 상태/취소, 자산 복원, 개인 보상 우편, 운영자 감사 저장의 서버 경로는 존재한다. 다만 **서버 메서드 존재 = 기능 완성 또는 안전성 검증 완료**는 아니다.

예를 들어 현재 회수 확정에는 다음 계약 충돌이 있다.

- UI `RequestCommit`은 `player-commit:` 뒤에 GUID를 붙인다.
- `GameRequestBridgeOperatorLogic.CommitReclaim`:118은 이 값을 서버 요청의 `clientActionId`로 전달한다.
- `OperatorOperationLogic.Commit`:119–120은 `IsOperationId`로 검사한다.
- `OperatorAccountFieldCatalogLogic.IsOperationId`:70–72의 패턴은 `^[%w%-]+$`여서 콜론을 허용하지 않는다.

따라서 열람한 원문 조합에서는 UI가 만든 확정 ID가 서버 입력 검사를 통과하지 못한다. **소스 계약상 확인한 문제이며 실제 Maker 호출은 실행하지 않았다.** 최소 변경은 서버 키 규칙을 넓히는 것이 아니라 UI가 허용된 GUID 또는 `player-commit-<guid>`를 생성하도록 맞추는 것이다. 재전송 때 새 ID를 만들지 않는 규칙도 함께 검증한다.

---

## 2. 새 화면 구조: 상단은 공통, 본문은 페이지 전체 교체

### 2.1 공통 화면 틀

큰 게임 장식 헤더, 상시 테스트 바로가기, 중복 상단 버튼, 좌측 고정 목록을 제거한다. 대신 다음 구조를 사용한다.

```text
┌ 운영 관리  |  운영 서버/테스트 환경  |  운영자·권한  |  게임으로 돌아가기 ┐
│ 계정 관리   문의·사건   이벤트·공지   우편   운영 이력   도구·설정       │
├ 계정 관리 > 전체 계정                                                 ┤
│ 페이지 제목 / 짧은 설명                     페이지별 주요 작업 버튼     │
│ 검색 / 필터 / 열 선택 / 새로고침                                       │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│                  PageHost — 본문 전체 폭과 남은 높이                  │
│                  표 / 상세 / 작성 / 검토 / 결과                       │
│                                                                      │
├ 조회 기준·일치 수·진행 상태                         이전 / 다음 페이지   ┤
└──────────────────────────────────────────────────────────────────────┘
```

고정된 큰 좌측 메뉴는 두지 않는다. 전역 메뉴는 작게 유지하고, 계정 표의 가로 공간을 우선 확보한다. 환경·운영자·계정 대상 식별은 위험 작업 페이지에서도 사라지지 않는다.

### 2.2 ‘전체 화면 전환’의 정확한 의미

계정 목록→계정 상세, 장비→장비 상세, 회수 작성→검토→결과 같은 **업무 이동은 PageHost 전체를 교체**한다. 작은 우측 패널의 글자만 바꾸거나 폼 위에 또 폼을 겹치지 않는다.

체크박스·정렬 화살표·필터 입력·페이지 내 탭 포커스 같은 조작까지 화면을 닫았다 다시 여는 것은 아니다. 이런 조작은 해당 페이지 안에서 처리한다. 로딩 때마다 전역 인증·모든 데이터 재요청·게임 화면 깜빡임이 발생해서는 안 된다.

회수·보상·복원 검토는 별도 전체 본문 페이지다. 일반 확인 팝업은 ‘작성 중인 내용을 버리고 나가기’ 같은 짧은 보조 확인에만 사용한다.

### 2.3 기본 페이지 목록

아래 ID는 **[신규 제안] 내부 운영 페이지 ID**다. 모든 ID를 글로벌 게임 라우트에 무조건 추가하지 않는다. 운영 도구의 외부 진입은 기존 화면 코디네이터를 유지하고 내부 페이지 이동은 운영 전용 페이지 상태로 관리한다.

| 페이지 ID | 내용 | 진입 |
|---|---|---|
| `ACCOUNTS` | 전체 계정 표 | 운영 관리 기본 진입 |
| `ACCOUNT_OVERVIEW` | 선택 계정 개요 | 계정 행 클릭 |
| `ACCOUNT_RESOURCES` | 재화 전체 표 | 계정 상세 분류 |
| `ACCOUNT_CHARACTERS` / `CHARACTER_DETAIL` | 대원 목록/대원 상세 | 계정 상세 및 대원 행 |
| `ACCOUNT_INSTRUCTORS` / `INSTRUCTOR_DETAIL` | 교관 목록/상세 | 계정 상세 및 교관 행 |
| `ACCOUNT_EQUIPMENT` / `EQUIPMENT_DETAIL` | 장비 목록/개별 인스턴스 | 계정 상세 및 장비 행 |
| `ACCOUNT_STACKABLES` / `ACCOUNT_FACILITIES` | 아이템/시설 표 | 계정 상세 분류 |
| `ACCOUNT_MAIL` | 저장된 우편/확인 가능한 단계 | 계정 상세 분류 |
| `ACCOUNT_RESTRICTIONS` | 게임 내 신규 경제 작업 제한 | 계정 상세 관리 |
| `RECLAIM_EDIT` / `RECLAIM_REVIEW` | 회수 작성/서버 미리보기 | 선택 자산 회수 |
| `COMPENSATION_EDIT` / `COMPENSATION_REVIEW` | 개인 보상 작성/검토 | 계정 상세 보상 |
| `RESTORE_REVIEW` | 원 작업에 연결된 자산 복원 검토 | 확정 회수 이력 |
| `OPERATION_RESULT` / `OPERATION_DETAIL` | 작업 결과/지속 상태/증거 | 변경 실행, 이력 행 |
| `EVENTS` / `EVENT_EDIT` | 이벤트 일정 목록/편집 | 이벤트·공지 |
| `ANNOUNCEMENTS` / `ANNOUNCEMENT_EDIT` / `NOTICE_EDIT` | 예약/즉시 공지 | 이벤트·공지 |
| `FLAGS` / `FLAG_REVIEW` | 기능 설정/영향 검토 | 도구·설정 또는 이벤트·공지 |
| `GLOBAL_MAIL` / `GLOBAL_MAIL_EDIT` | 전체 우편 캠페인 | 우편 |
| `BULK_MAIL` / `BULK_MAIL_REVIEW` / `BULK_MAIL_JOB` | 고정 대상 보상 | 우편 |
| `AUDIT` | 작업 단위 운영 이력 표 | 운영 이력 |
| `EXPORTS` / `EXPORT_JOB` | 내보내기 범위/진행/결과 | 도구·설정 |
| `CASES` / `CASE_DETAIL` | 기존 사건 문서 목록/상세 | 문의·사건 |
| `OPERATOR_ROLES` / `DIAGNOSTICS` / `TEST_TOOLS` | 역할/고급 도구/테스트 | 권한별 도구·설정 |

문의함은 기존 `OPEN_SUPPORT_INBOX` 경로와 처리 기능을 재사용한다. 화면 외곽을 전체 화면 규칙에 맞추되, 문의 본문·첨부·서버 기록·내보내기 기능을 새로 복제하지 않는다.

### 2.4 이동과 상태 복원

계정 목록에서 3페이지, 메소 내림차순, 특정 필터, 가로 스크롤 위치를 보고 있었다면 계정 상세에서 돌아왔을 때 그대로 복원한다. 단, 저장된 데이터가 최신이라는 뜻은 아니다. 이전 페이지 캐시에는 ‘조회 시각’을 유지하고 새로고침으로 갱신한다.

내부 경로 상태에는 `pageId`, `targetProfileCode`, `section`, `entityId`, `queryKey`, `querySnapshotId`, 페이지 커서/캐시, 정렬/필터/열 구성, 세로·가로 스크롤, 선택 셀/행, 돌아갈 경로를 둔다. 결제·보상 payload나 원시 개인 데이터의 영구 클라이언트 저장은 하지 않는다.

뒤로가기는 ‘현재 계정의 이전 분류 또는 목록’으로 간다. 별도 ‘게임으로 돌아가기’만 게임 홈으로 간다. 현재 `OperationsAdminUILogic.Close`처럼 모든 뒤로가기를 홈으로 처리하지 않는다.

---

## 3. 공통 디자인·가독성 규칙

### 3.1 운영 화면 전용 표현 규칙

게임 안의 화면이라는 정체성은 유지하되, 운영 업무에서는 장식보다 정보 밀도·대비·일관성이 우선이다. 장식성 탭의 크기를 줄이고, 데이터 영역은 단순한 배경·명확한 구분선·선택 표시로 통일한다. 장비마다 게임용 큰 카드 디자인을 그대로 펼쳐 표 공간을 소모하지 않는다.

버튼은 **주요 작업 / 보조 작업 / 위험 작업 / 텍스트 작업** 네 가지 역할만 둔다. 역할별 색은 달라도 모서리·높이·테두리·글꼴·안쪽 여백·눌림·포커스 표현은 같은 컴포넌트에서 나온다. 화면마다 임의 RUID·회색 사각형·장식 버튼을 섞지 않는다.

표의 일반 글자는 왼쪽, 수치는 오른쪽, 상태는 일정 폭의 텍스트 배지로 표시한다. 숫자는 `1,234,567`처럼 읽기 편하게 표시하지만 서버에는 정규화된 정수 문자열을 보낸다. `1.2M` 같은 축약값을 변경 입력으로 사용하지 않는다.


**[신규 제안] 운영 화면 스타일 토큰**은 공통 theme helper 한 곳에서 정의한다. 아래 색은 새 디자인의 제안값이며 현재 화면의 측정값이 아니다. 스킨 리소스는 기존 승인된 평면/단색 surface에 적용하고, RUID를 추정하거나 화면마다 다른 그림을 임의 선택하지 않는다.

| 토큰 | 제안값 | 용도 |
|---|---|---|
| `ops.surface.canvas` / `ops.surface.panel` | `#F5F7FB` / `#FFFFFF` | 배경/데이터 표·폼 |
| `ops.header` | `#172B4D` | 작고 일관된 상단 내비게이션 |
| `ops.text.primary` / `ops.text.secondary` | `#1F2937` / `#475569` | 본문/설명 |
| `ops.border` | `#CBD5E1` | 표 셀·입력 구분선 |
| `ops.action.primary` | `#1D4ED8` + 흰 글자 | 검색·검토·일반 저장 |
| `ops.action.danger` | `#B91C1C` + 흰 글자 | 회수 확정·우편 캠페인 중지 등 실제 위험 작업 |
| `ops.action.secondary` | 흰 배경 + `#334155` 글자 + 공통 테두리 | 뒤로/새로고침/취소 |
| `ops.row.selected` / `ops.row.hover` | `#DBEAFE` / `#EFF6FF` | 선택/포인터 상태. 텍스트 대비 유지 |
| `ops.action.disabled` | `#E2E8F0` 배경 + `#475569` 글자 | 비활성. 잠금 아이콘/이유와 함께 표시 |

기본 본문 글자 크기는 1920×1080 논리 좌표에서 24, 표 머리글 24, 보조 정보 21, 페이지 제목 36–40을 출발값으로 제안한다. 자동 글자 축소로 내용을 맞추지 말고 말줄임/상세/줄바꿈 정책을 요소별로 정한다. 글꼴은 프로젝트에서 실제 등록·지원이 확인된 한글 본문 글꼴 토큰 하나로 통일하고 새 폰트 파일 의존성을 임의 도입하지 않는다.

입력 필드는 검색 한 줄/수량/날짜·시간/사유 여러 줄로 역할을 나눈다. 모든 입력에 항상 보이는 label을 두고 placeholder만으로 설명하지 않는다. 오류는 입력 바로 아래에 보이고 페이지 상단에도 ‘확인할 입력 N개’ 요약을 제공한다. 공통 버튼 컴포넌트에 기존 click/hover 피드백과 처리 중 상태를 연결하되, 요청 중 버튼 문구만 바꾸고 클릭은 계속 허용하는 구현을 하지 않는다.

### 3.2 크기 기준

현재 L-screen은 `UILargeScreenLayoutLogic`의 1920×1080 기준 안전 영역 처리를 사용한다. 아래는 이 기준과 실제 표시 크기를 함께 보는 **디자인 제안**이다. 최종 스케일·클리핑은 Maker에서 검증한다. 클릭 영역은 프로젝트의 88×88 논리 좌표 규칙을 우선하며, 고밀도 PC 예외는 별도 정책 확인 없이는 도입하지 않는다.

| 요소 | 제안 기준 |
|---|---|
| 표 본문 | 1280×720 표시에서 약 14–16px 이상으로 읽히는 크기 |
| 보조 설명 | 본문보다 한 단계만 작게. 필수 경고는 작게 줄이지 않음 |
| 클릭 가능한 표 행 | 기본은 프로젝트 터치 영역 88×88 논리 좌표 이상을 충족. 화면당 행 수를 강제로 늘리지 않음 |
| 버튼/입력 | 버튼의 실제 hit area는 최소 88×88 논리 좌표. 시각 면적과 hit area를 구분하되 이웃 클릭 영역과 겹치지 않음 |
| 행의 정보량 | 기본 1줄. 긴 내용은 상세 페이지로 연결 |
| 본문 비중 | 필터를 접은 기본 상태에서 데이터 영역이 화면 높이의 약 65% 이상을 목표 |
| 안전 영역 | 오른쪽/아래 버튼·스크롤바가 클립되지 않도록 실제 viewport 기준 배치 |

1920×1080 같은 논리 좌표를 사용하더라도 1280×720 스크린샷에서 읽히는 크기를 검사한다. 논리 글꼴 크기만 보고 통과시키지 않는다. 페이지당 요청 행 수 25/50과 동시에 화면에 보이는 행 수는 다른 값이다. 720px 화면에 25행을 억지로 넣지 않는다.

### 3.3 대비·입력·초점

일반 텍스트 대비는 WCAG 2.2의 4.5:1을 디자인 참고 기준으로 사용한다. 현재 화면의 실제 대비를 수치 측정했다는 뜻은 아니다. 활성 버튼을 비활성처럼 보이는 연한 회색+연한 글자로 만들지 않는다. 비활성에는 이유 문구를 붙이고, 오류·위험은 색뿐 아니라 아이콘/제목/설명으로 구분한다.

표 키보드 조작은 W3C APG의 데이터 그리드 패턴을 참고한다. 화살표로 셀 이동, Enter로 상세 열기, Esc로 선택/입력 취소, Tab으로 주요 컨트롤 이동을 일관되게 정의한다. 입력 중에는 단축키가 발동하지 않아야 한다. 이는 네이티브 MSW UI에서 ARIA 지원을 이미 확보했다는 주장이 아니며, 실제 지원되는 입력/초점 API로 구현·검증한다.

글꼴의 자동 축소로 긴 문구를 숨기지 않는다. 긴 영문 ID는 보조 정보로 한 줄 말줄임 처리하고, 전체 값 확인·복사를 제공한다. 복사 API는 엔진에서 검증된 경로가 있을 때만 자동 복사로 구현하고, 그렇지 않으면 선택 가능한 텍스트로 제공한다. ‘복사 완료’라는 허위 성공을 표시하지 않는다.

### 3.4 문구 사전

고정 문구는 `LocaleOperationsData.csv`와 기존 로컬라이즈 바인딩 규칙으로 관리한다. 사용자 이름·우편 본문·ID는 locale key가 아닌 동적 텍스트로 처리하고 rich text는 기본 비활성화한다.

| 현행 노출/표현 | 바꿀 표현 |
|---|---|
| `SCAN_IN_PROGRESS` | ‘전체 저장 계정을 확인하고 있습니다. 현재 확인한 계정 N개 중 조건 일치 M개입니다.’ |
| `PERSISTED_PER_DOMAIN` | ‘마지막으로 저장된 정보입니다. 항목별 저장 시점이 다를 수 있습니다.’ |
| `enumerationComplete=false` | ‘다음 항목이 있습니다.’ 또는 ‘아직 전체를 확인하지 못했습니다.’ — 실제 의미에 따라 구분 |
| `PROFILE_NOT_LOADED` | ‘현재 이 서버에서 바로 처리할 수 없습니다.’ + 해당 작업의 예약 지원 여부 |
| `PREVIEW_STALE` | ‘검토 정보가 만료되었거나 달라졌습니다. 최신 정보를 불러와 다시 확인하세요.’ |
| `ARGUMENT_INVALID` | 해당 입력 옆의 구체적 오류. 기술 코드는 펼쳐보기로 제공 |
| `RESULT_PENDING` | ‘대상 반영은 확인되었습니다. 운영자 감사기록의 결과 저장은 확인 중입니다.’ — 효과 확인 시에만 사용 |
| ‘전체 내보내기’ | ‘계정 데이터 내보내기’ + 전체/조건 일치/선택 계정 범위 명시 |
| ‘항목 삭제’ | 실제 효과에 따라 ‘이벤트 비활성화’, ‘예약 공지 삭제’, ‘우편 캠페인 중지’로 구분 |

중요 작업 버튼은 ‘확인’ 대신 **‘검토하기’, ‘메소 10,000 회수’, ‘선택 계정 1명에게 보상 우편 보내기’, ‘대기 중 작업 취소’**처럼 행동을 표시한다.

---

## 4. 계정 목록: 실제 전폭 데이터 그리드

### 4.1 기본 열과 추가 열

계정코드와 원정대명은 왼쪽에 고정한다. 그 오른쪽 데이터 열만 가로 스크롤한다. 행 단위 선택 상태와 세로 스크롤은 하나의 데이터 원본을 공유한다.

| 열 | 현행 데이터/필드 | 기본 표시 | 주의 |
|---|---|---:|---|
| 계정코드 | `PublicRow.profileCode` | 고정 | 작업의 대상 키. 원정대명으로 대체 금지 |
| 원정대명 | `expeditionName` | 고정 | MSW 표시명/닉네임과 동일하다고 가정 금지 |
| 원정대 레벨 | `expeditionLevel` | 예 | 레거시/미확인은 0이 아님 |
| 메소 | `gold` | 예 | 표시 명칭만 메소, 저장 키는 기존 `gold` |
| 차원결정 | `dimensionCrystal` | 예 | 위험도가 높은 회수 자산 |
| 원정대 토큰 | `expeditionToken` | 예 | 저장된 수량 |
| 차원결정 조각 | `dimensionCrystalFragment` | 선택 | 열 선택에서 켬 |
| 저장 에너지 | `energyStored` | 선택 | 현재 실시간 충전량으로 표시 금지 |
| 스카우트/치료소 레벨 | `scoutLevel`, `clinicLevel` | 선택 | 값 없음과 0 구분 |
| 아카데미 레벨 | summary의 `facilities.academy` | 선택 | 현재 `PublicRow`에 없으므로 projection 추가 필요 |
| 시설 기여도 | `facilityPoints` | 선택 | 이름/정의는 기획 카탈로그와 대조 |
| 대원/교관 수 | `activeCharacters`, `instructors` | 예/선택 | 읽기 실패가 0으로 오인되지 않도록 상태 보강 |
| 장비 수/아이템 종류 수 | `equipmentInstances`, `stackableKinds` | 선택 | 개별 수량 합계가 아님 |
| 조회 시각/정보 상태 | `observedAtUtcMs`, `errors` | 예/선택 | 오래됨·부분 오류를 감추지 않음 |
| 기타 보유 재화 | `summary.resources.wallet` | 선택 | 안전한 필드 사전과 상태 정보의 typed projection 추가 |

‘모든 정보’를 열 수백 개로 강제 표시하지 않는다. 운영자가 필요한 재화·시설 열을 선택할 수 있어야 하고, 상세 페이지에서 전체 지원 데이터를 누락 없이 확인할 수 있어야 한다.

현재 `OperatorPlayerDirectoryLogic.PublicRow`:91–104와 `OperatorAccountReadAdapterLogic.BuildSummary`:77–117을 재사용한다. 없는 필드를 클라이언트가 임의 계산해 존재하는 것처럼 채우지 않는다. 특히 `presence=UNCONFIRMED`를 ‘오프라인’으로 바꾸지 않는다.

### 4.2 검색·필터·정렬

검색 모드는 ‘계정코드 정확히’, ‘원정대명 포함’을 명시적으로 선택한다. 운영자가 `code:` 문법을 입력할 필요가 없다. 검색 실행은 Enter 또는 검색 버튼으로 한다. 입력 글자마다 전체 계정 스캔을 시작하지 않는다.

필터는 `열 선택 → 조건 선택 → 값 입력 → 적용`이다. 필터 칩에 `메소 ≥ 100,000`, `치료소 레벨 = 3`을 표시하고 개별 제거/전체 초기화를 제공한다. 현재 서버 최대 10개 제한을 그대로 보여준다. 숫자 필드에는 숫자 연산자만, 이름에는 문자 연산자만 제시한다.

열 머리글 클릭은 정렬 방향을 바꾼다. ProfileCode를 마지막 tie-break로 사용한다. 알 수 없는 값은 오름차순/내림차순 모두 정해진 쪽에 두어 비교 규칙이 일관되게 유지되도록 서버를 보강한다. 정렬/필터 변경 시 이전 cursor를 재사용하지 않는다.

### 4.3 전역 검색과 페이지의 계약 보강 — 필수

현재 `OperatorPlayerDirectoryLogic.List`:212–275는 한 요청에서 최대 8개 계정 읽기 예산으로 스캔을 진행하고, 진행 중 부분 행을 반환하면서 `rowIndex`를 전진시킨다. 완료 시 전체 matches를 다시 정렬한다. `querySnapshotId`는 고정 ID가 아니라 현재 cursor 또는 `COMPLETE`다.

이 상태에서 UI만 ‘정확한 전체 정렬 표’처럼 바꾸면, 진행 중 페이지와 최종 정렬 순서가 달라질 수 있다. 다음과 같이 **현재 List 구현을 분리·보강**한다. 새 DB/분산 검색엔진은 만들지 않는다.

1. 검색 생성 시 변경되지 않는 `querySnapshotId`와 검색 조건 서명을 만든다.
2. 계정 열거 진행용 `scanCursor`와 완료된 결과의 페이지용 `pageCursor`를 분리한다.
3. 스캔 중에는 ‘집계 중’ 상태와 확인된 수치를 보여준다. 부분 행을 보여줄 경우 별도 임시 화면으로 표시하고, 최종 페이지 cursor와 혼용하지 않는다.
4. 검색 결과 열거가 끝나면 일관된 비교 규칙으로 한 번 정렬한 결과에 대해 페이지를 발행한다. 완료 직전의 임시 행 번호를 최종 정렬 목록에 적용하지 않는다.
5. 전체 열거가 끝났어도 읽기 실패가 있으면 `exactResult=false`다. ‘조회 완료, 일부 계정 읽기 실패’라고 표시하며 전체 수를 정확한 값으로 확정하지 않는다.
6. 정확한 계정코드 검색은 기존 단건 읽기 경로를 사용하므로 전체 스캔을 기다리지 않는다.
7. 목록 재진입/이전 페이지는 같은 완료 snapshot의 캐시 또는 유효한 pageCursor로 처리한다. 현재 전진용 cursor를 ‘이전’ 버튼에 재전송하지 않는다.
8. 검색 세션의 수명·동시 수·메모리 제한을 둔다. 이는 운영 조회 캐시 제한이지 MSW 계정 세션/소유권 관리가 아니다.

기존 `coverage`, `knownMatchedCount`, `globalSortComplete`, `exactResult` 의미를 유지·명확화한다. 진행 중 ‘총 N명’, ‘0명’, ‘전체 완료’를 단정하지 않는다. 페이지를 넘겼을 때 0행이어도 `nextCursor`가 있으면 종료라고 하지 않는다.

현재 `CompareNumber`:33–53은 `tonumber(raw)` 검사 뒤에 `between`의 `a:b` 파싱이 있어 범위 문자열이 먼저 거절된다. 범위 필터를 노출하기 전에 분기 순서를 고친다. 클라이언트만 예쁘게 만들고 모든 범위 검색이 0건이 되는 상태를 인수하지 않는다.

### 4.4 그리드 렌더링

**[신규 제안] `OperatorDataGridUILogic`**는 다음만 담당한다: 열 정의, 행 바인딩, 고정 열/가로 스크롤, 선택/초점, 정렬 이벤트, 재활용. 계정 읽기나 자산 변경 RPC를 직접 호출하지 않는다.

행은 `rowKey=profileCode`로 식별한다. 장비는 instance ID, 대원은 character ID처럼 분류의 실제 고유키를 쓴다. 화면에 보이는 순번으로 작업 대상을 결정하지 않는다. 재활용 행마다 텍스트·상태 배지·버튼 대상·툴팁·선택을 전부 다시 바인딩한다.

왼쪽 고정 열과 오른쪽 스크롤 열은 동일한 행 인덱스·높이·세로 오프셋을 사용한다. 두 개의 독립 세로 스크롤을 만들어 행이 어긋나게 하지 않는다. 표 머리글은 세로 스크롤에 따라 사라지지 않는다.

요청 페이지 크기는 우선 현행 25, 선택적으로 최대 50을 유지한다. 동시에 생성하는 행 엔티티는 보이는 범위+작은 여유 범위로 제한한다. 모든 계정×모든 열을 한 번에 엔티티로 만들지 않는다. 열 숨김/숫자 서식 변경에 DB 재조회를 요구하지 않는다.

---

## 5. 계정 상세: JSON 대신 운영자가 이해하는 분류별 정보

### 5.1 상단 공통 식별 영역

모든 계정 상세와 해당 계정의 회수/보상 페이지 상단에는 다음을 고정한다.

`원정대명 · 계정코드 · 원정대 레벨 · 조회 시각 · 저장 정보/현재 처리 상태 · 목록으로 돌아가기`

변경 검토에서는 대상 이름과 코드를 더 강조한다. 이름은 표시용이며 서버가 검증한 ProfileCode를 변경 대상에 사용한다. 보상 수신 UserId는 서버가 해결하고 필요할 때만 보조 정보로 보여준다.

### 5.2 분류별 화면

| 분류 | 표/상세 내용 | 작업 |
|---|---|---|
| 개요 | 원정대 성장, 주요 재화, 대원/교관/장비 수, 시설, 정보 읽기 상태 | 재화/대원 등 분류로 이동, 개인 보상 |
| 재화 | 한국어 이름, 저장 위치 구분, 보유량, 회수 가능 여부/이유 | 선택 재화 회수 |
| 탐험대원 | 이름·ID, 레벨, 승급, 직업/등급 등 실제 저장/카탈로그가 제공하는 값, 사용 중 상태 | 행 클릭 상세, 장착 장비로 이동. 임의 대원 삭제는 추가하지 않음 |
| 교관 | 이름/원본 대원 참조, 역할·훈련 관련 저장 정보 | 교관 상세. 대원 목록에 섞지 않음 |
| 장비 | 이름, 종류, 등급, 강화/각인 등 실제 속성, 잠금, 장착 대원, instance ID | 상세 보기, 선택 장비 회수 |
| 아이템 | 이름, 분류, 수량, ID, 회수 가능 여부 | 선택 아이템 회수 |
| 시설 | 시설명, 레벨, 실제 보유한 진행/기여도 정보 | 조회. 시설 레벨 직접 편집은 별도 승인 없이 추가하지 않음 |
| 우편 | 제목, 생성/만료, 읽음/수령/회수 상태, 확인 가능한 보상·작업 연결 | 우편 상세, 보상 작업 이력 |
| 운영 이력 | 해당 계정 대상의 작업 단위 기록 | 결과 상세, 조건 충족 시 자산 복원 |
| 관리 제한 | 현재 게임 내 제한 범위·만료·사유 | 기존 허용 범위 설정/해제 |
| 진단 | 도메인 읽기 상태·버전·바이트 수·고급 원시 자료 | 권한자만 접근. 정상 업무의 필수 단계가 아님 |

대원/장비의 세부 열은 실제 카탈로그와 원본 필드를 매핑한 표시 스키마로 확정한다. 아직 읽지 않은 개별 도메인 필드명을 계획서에서 가짜 기존 필드로 단정하지 않는다. 이름 해석에 실패하면 ‘이름 확인 불가’와 원래 ID를 함께 보여준다.

### 5.3 기존 상세 API 재사용

현재 `OperatorPlayerDetailLogic.Get`:17–18은 `summary`, `characters`, `instructors`, `equipment`, `stackables`, `facilities`, `mail`, `diagnostic`을 지원한다. `OperatorAccountReadAdapterLogic.SectionRows`와 `PageCollection`은 행·총수·다음 cursor·완료 여부를 반환한다.

새 UI는 `OnPlayerDetail`의 JSON 출력 대신 분류별 presenter로 전달한다. 다음 cursor를 별도로 보관하고 ‘이전/다음’을 제공한다. `snapshotId`는 계정별이며 다른 계정으로 바뀌면 비운다. 현재 서버 상세 snapshot의 유효시간은 120초다. 만료하면 ‘새로고침 필요’로 표시하고 이전 계정 또는 이전 분류 응답으로 화면을 덮지 않는다.

현재 `summary`의 wallet을 재화 표로 변환할 수 있다. 별도 `resources` section은 필요한 경우에만 추가한다. 장비별 장착 대원 정보처럼 현재 `items` 값만으로 부족한 관계는 읽기 전용 projection에 보강한다. 클라이언트가 여러 도메인 원시 JSON을 임의 결합해 변경 가능 여부를 판정하게 하지 않는다.

### 5.4 정보 품질을 숨기지 않는다

`MISSING`, `DECODE_FAILED`, `FIELD_UNAVAILABLE`, 레거시 포맷, 읽기 실패를 구분한다. 현행 summary의 일부 count는 없는 collection을 `SortedCount(nil)`로 계산하면 0이 되므로, 새 표에는 도메인/필드별 가용성 정보를 함께 반환하도록 보강한다. 값 0과 확인 불가는 다른 상태다.

현행 상세 조회는 `PERSISTED_PER_DOMAIN`이다. 여러 도메인의 조회가 같은 시점의 원자적 전체 계정 snapshot임을 주장하지 않는다. 현재 접속 여부, 실시간 자동 충전 에너지, 과거 특정 시점의 계정 상태도 추정하지 않는다.

조회 화면을 만들기 위해 플레이어 mailbox의 `GetGeneralMail`을 운영 조회로 재사용하지 않는다. 이 경로는 우편 배달 갱신을 포함한다. 운영 상세는 기존 읽기 전용 `ReadDomains`/`SectionRows`를 사용한다.

---

## 6. 회수: 선택 → 수량·사유 → 영향 검토 → 확정 → 결과

### 6.1 운영자가 실제로 수행할 흐름

```text
전체 계정 표
  → 계정 행 클릭
  → 재화 또는 장비/아이템 분류
  → 행 선택 또는 체크박스 선택
  → [선택 항목 회수]
  → 전체 본문 ‘회수 작성’ 페이지
  → 수량·사유·관련 문의/사건 입력
  → [서버에서 영향 확인]
  → 전체 본문 ‘회수 검토’ 페이지
  → 대상·변경 수량·장착 해제·탐험 영향·감사 기록 확인
  → [회수 실행]
  → 전체 본문 ‘작업 결과’ 페이지
  → [해당 계정으로] / [운영 이력 보기]
```

**한 번의 회수는 한 계정의 자산만** 대상으로 한다. 현재 서버는 최대 20개 자산 행을 지원하므로 그 한도 안에서 장바구니형 선택을 제공한다. 계정 목록의 여러 행 선택을 곧바로 여러 계정 회수로 연결하지 않는다.

장비는 template ID가 아니라 **해당 계정의 instance ID**를 고정한다. 수량은 1이다. 재화/소모품은 직접 수량을 입력하고, ‘전량’도 확인 시점의 수량을 명시적 숫자로 고정한 뒤 서버가 다시 검증한다. 그 사이 증가한 자산까지 암묵적으로 모두 회수하지 않는다.

### 6.2 회수 작성 페이지

상단 대상 식별, 선택 자산 표, 행별 수량, 필수 사유, 선택적 관련 문의/사건 ID, 검토 버튼을 배치한다. 자동 입력한 대상 코드는 여기서 수정하지 못한다. 대상을 바꾸려면 목록으로 돌아가 새 작업을 시작한다.

현재 지원 자산 종류는 `GOLD`, `WALLET`, `STACKABLE`, `EQUIPMENT`다. `OperatorAccountFieldCatalogLogic.AssetPolicy`와 권한을 서버가 판정한다. 클라이언트의 재화 카탈로그에 있다고 무조건 회수 가능한 것으로 표시하지 않는다. 레거시 wallet deny 대상은 기존 정책을 따른다.

이름 옆에 ‘회수할 수 없음’과 이유를 보여준다. 권한 없음, 운영 기능 OFF, 자산이 없음, 확인할 수 없음은 서로 다른 이유다. 기능이 막혀 있다고 모든 운영 메뉴를 숨기거나 일반 버튼과 같은 회색으로만 표현하지 않는다.

### 6.3 회수 검토 페이지

서버 `Preview`가 반환한 값만 사용한다. ‘보유량 → 회수량 → 처리 후 수량’을 실제 수치로 보여주고, 만료 시각과 관련 사건을 표시한다. 대상 계정/자산/수량/사유를 바꾸면 이전 preview와 승인을 폐기한다.

현재 서버의 preview 유효시간은 120초다. UI는 남은 유효시간을 안내하되 서버 시간을 판정의 기준으로 둔다. 클라이언트 카운트다운이 남아 있어도 서버의 `PREVIEW_STALE`을 우회하지 않는다.

검토 페이지에서 `previewId`, `operationId`, 대상, 자산 행, 승인 옵션을 하나의 불변 작업 문맥으로 묶는다. 실행 버튼은 최신 `SelectedProfileCode` 같은 전역 가변 상태에서 대상을 다시 읽지 않는다.

### 6.4 장착·잠금·진행 중 탐험 영향 — 현재 정책을 숨기지 않는다

현재 `OperatorOperationLogic.Preview/RequireReclaim`와 `OperatorAssetMutationLogic.ReleaseForReclaim/Apply`는 장착·잠금 장비의 회수도 처리한다. 관련 대원이 사용 중인 탐험이나 자동 탐험 작업에 영향을 줄 수 있다. 이 정책을 옛 계획서의 ‘무조건 회수 금지’로 되돌리거나, 반대로 모든 회수가 탐험을 종료한다고 쓰지 않는다.

현재 코드의 구체적 효과는 다음과 같다.

- 장비 잠금 해제, 장착 슬롯 해제, 해당 장비 인스턴스 제거.
- 장착 대원이 관련된 활성 탐험이 확인되면 `ActiveRun` 상태를 종료 방향으로 바꾸고 관련 run lock을 해제.
- 조건에 맞는 해당 대원의 자동 탐험 jobs 제거.
- 이 회수 경로에서 탐험 보상 지급이나 에너지 환급을 수행하지 않음.

문제는 현재 preview에는 `equippedOwner`, `wasLocked`만 있고, `endedRunId`, `endedJobs`는 실행 중에야 만들어진다는 점이다. 현재 UI는 모든 preview에 탐험 종료 문장을 붙인다. 이를 다음과 같이 고친다.

**[변경 제안] `OperatorAssetMutationLogic`에 순수 영향 계산 메서드를 추가한다.** 예시명은 `BuildReclaimImpact`다. 원본 상태를 변경하지 않고 `wouldUnlock`, `wouldUnequip`, 영향받는 대원/탐험/자동작업의 정확한 ID, 보상/에너지 처리 정책을 반환한다. 이름과 화면 문구는 presenter가 붙인다.

`Preview`와 실행 직전 검사에서 동일 계산을 사용한다. 검토 당시 없었던 탐험 종료/장착 해제가 새로 필요해졌다면 임의로 실행하지 않고 `REVIEW_REQUIRED`로 되돌린다. 단순 잔액 변동은 고정 수량 회수 정책과 구분하되, 바뀐 최종 before/after를 결과에 남긴다.

현재 `highRisk`는 주로 차원결정 정책에서 계산된다. UI의 위험 확인은 통화 위험뿐 아니라 **실제로 탐험 중단·장착 해제를 수반하는 영향**도 표현하도록 서버 승인 계약을 보강한다. 이 변경은 회수 권한을 새로 확대하는 것이 아니라 이미 실행되는 효과를 운영자가 확인하게 만드는 것이다.

순수 forecast와 실제 실행이 서로 다른 내용을 기록해서는 안 된다. `ReleaseForReclaim`에서 계산한 영향이 `Apply`의 재평가 결과로 덮여 사라지지 않도록, 실제 처리 결과·target receipt·운영자 감사에 동일한 영향 정보를 전달한다. 대상의 `GetData()` 반환 객체를 미리 변경하지 않도록 참여 도메인의 detached copy와 기존 UoW 경계를 유지·검증한다.

### 6.5 확정과 결과

현재 `Commit` → durable operation/inbox → `ExecuteOnline` → `RunAccountOperation` → target receipt/UoW 흐름을 재사용한다. 인증·권한 재검사, 사유, reset epoch 검사, 대상 receipt, 운영자 INTENT/BIND/RESULT 원장을 UI 구현을 이유로 생략하지 않는다.

한 번 확정한 요청의 `clientActionId`는 허용된 포맷으로 한 번 생성하고 유지한다. 더블클릭/늦은 응답/재시도 때문에 새 operation이 생성되어서는 안 된다. 성공 여부를 확인하지 못했을 때 새 preview를 만들어 바로 다시 회수하지 않는다.

원격/오프라인 대상은 현행 처리에 따라 `WAITING_TARGET`이 될 수 있다. 이를 ‘회수 완료’로 표시하지 않는다. ‘요청이 기록되었으며, 대상이 처리 가능한 시점에 실행됩니다’와 작업 ID, 상태 조회 버튼, 서버가 허용하는 경우에만 취소 버튼을 보여준다. 단순히 현재 서버에서 못 찾았다는 이유로 플랫폼 전체 오프라인이라고 단정하지 않는다.

---

## 7. 개인 보상 우편: 계정에서 바로 작성하되 수신자와 보상을 서버가 고정

### 7.1 사용자 화면

계정 상세의 `[개인 보상]` → 템플릿 선택 → 제목/본문/첨부 미리보기 → 사유/문의 연결 → 대상과 보상 검토 → 발송 결과로 이동한다. 정상 운영자는 UserId·templateId·deliveryId를 직접 입력하지 않는다.

우편 템플릿 선택에는 한국어 이름, 제목, 첨부 목록, 유지기간, 사용 여부를 보여준다. 템플릿 ID는 보조 정보로 남긴다. 현재 서버가 템플릿 기반 보상만 제공하는 부분은 그대로 유지한다. 무제한 자유 보상 편집기나 새로운 재화 지급 엔진을 이번 UI 작업에 끼워 넣지 않는다.

### 7.2 현행 코드와 최소 연결

현재 개인 보상은 `mailuser` 명령이 `OperatorCompensationMailLogic.QueueFromCommand`를 호출한다. 전용 계정 UI RPC는 없다. `SnapshotTemplate`, `QueueFrozen`, `StageFrozen`, `DescribeDelivery`는 재사용할 수 있다.

ProfileCode→UserId를 해결하기 위한 새 저장소를 만들 필요는 없다. 기존 `OperatorBulkMailLogic.Execute`:41–50은 `_UserService:GetUserByProfileCode(profile)`로 확인한 뒤 UserId를 사용한다. **[신규 제안] 개인 보상 typed endpoint도 이 검증 패턴을 재사용**하고, 요청은 `{targetProfileCode, templateId, reason, caseId}`처럼 운영자의 업무 단위로 받는다.

`found.ProfileCode` 일치와 `found.UserId` 존재가 확인되지 않으면 발송하지 않는다. 이름으로 수신자를 추정하거나 ProfileCode를 UserId 인수에 그대로 넣지 않는다. 발송 시점과 실제 수신 단계 모두 기존 identity 검증을 유지한다.

### 7.3 검토와 발송 사이의 템플릿 변경

검토는 화면에서 현재 템플릿을 보기만 하는 단계로 끝나면 안 된다. **[신규 제안] `PreviewOperatorCompensation`**에서 권한과 대상을 검증하고 제목·본문·첨부·유지기간을 서버 승인 snapshot으로 고정한다. **[신규 제안] `CommitOperatorCompensation`**은 그 preview를 사용해 `QueueFrozen`으로 연결한다.

검토 후 템플릿이 바뀌더라도 승인한 보상과 실제 보상이 달라지지 않아야 한다. 정책상 재검토가 필요하면 명시적으로 재검토를 요구하고, 몰래 최신 템플릿을 다시 읽어 발송하지 않는다.

운영 사유/문의 ID/승인 문맥은 운영자 감사 기록에 별도 필드로 남긴다. 이용자에게 보내는 우편 본문에 내부 사유를 자동으로 섞지 않는다. 기존 `QueueFrozen` 호출자와 호환되는 얇은 승인 문맥 어댑터를 둔다.

`deliveryId`는 초안/승인 작업에 대해 한 번 고정한다. 응답 유실 시 같은 발송의 상태를 조회할 수 있도록 actor와 대상이 검증된 보상 상태 조회 계약을 추가한다. 일반 회수의 `GetOperatorOperation`은 현재 보상 우편의 frozen payload를 자동으로 조회하는 API가 아니므로 무조건 대입하지 않는다.

### 7.4 결과 의미

`QUEUE_CONFIRMED`는 ‘발송 대기열 등록 확인’이다. `DELIVERED`는 우편함 반영 확인, `CLAIMED`는 첨부 수령 확인이다. 이 세 상태를 ‘지급 완료’ 한 가지로 합치지 않는다.

원장 저장 실패, 수신자 해결 실패, 이미 같은 delivery가 등록됨, 다른 보상과 ID 충돌, 우편함 용량 문제를 각각 설명한다. 확인 불가능한 응답에서는 새 deliveryId로 재발송 버튼을 제공하지 않는다.

---

## 8. 자산 복원: 현재 함수에 버튼만 연결하면 안 되는 이유

`OperatorOperationLogic.Restore`:316–348과 `ApplyRestore`:351–408은 이미 존재한다. 그러나 현재는 운영자 자신의 원 `INTENT`를 읽고 매번 새 operationId를 만든 뒤 자산을 더하는 경로다. 원 회수의 실제 커밋 receipt 확인, 복원 preview/commit, 같은 회수에 대한 중복 복원 방지가 충분한 별도 계약으로 연결돼 있지 않다.

따라서 **복원 버튼을 정상 활성화하기 전에 아래를 필수 구현**한다.

1. 원 회수가 실제로 커밋된 target `RECLAIM` receipt를 확인하고, 확정된 실제 변경분을 읽는다. 미실행 INTENT만으로 복원하지 않는다.
2. 같은 원 회수의 해당 자산이 이미 복원되었는지 기존 durable receipt/BIND 패턴으로 확인한다. 중복 클릭·다른 actionId·재접속으로 두 번 더해지지 않아야 한다.
3. 복원 전 현재 계정, reset epoch, 장비 instance 중복 여부, 원 receipt 접근 권한, 자산별 권한을 검증한다.
4. 전체 페이지에서 ‘원 회수 내용 → 이번에 되돌릴 자산 → 되돌리지 않는 효과’를 검토한다.
5. 새 복원 operation은 `correctionOf=원 operationId`로 연결하고, 원 감사기록은 수정/삭제하지 않는다.
6. 대상 자산 반영과 복원 target receipt는 기존 UoW 안에서 처리한다. 감사 결과가 늦더라도 같은 자산을 다시 추가하지 않는다.

현재 복원은 장비 snapshot을 돌려놓되 `locked=false`로 만들며, 장착관계·취소한 탐험·자동 탐험 jobs·탐험 보상·에너지까지 복원하는 기능은 아니다. UI 명칭은 **‘회수한 자산 복원’**으로 하고 이 범위를 명시한다. ‘계정 전체 되돌리기’, ‘탐험 복구’, ‘원상복구 완료’처럼 넓은 효과를 약속하지 않는다.

현재 함수는 대상이 현재 인스턴스에 로드돼 있어야 진행한다. UI 리뉴얼만으로 원격/오프라인 복원을 지원한다고 표시하지 않는다. 그 경우 비활성 이유와 현재 지원 경계를 안내한다. 지원 확대는 별도 서버 작업으로 승인·검증해야 한다.

---

## 9. 작업 결과와 운영 이력

### 9.1 결과 페이지 공통 모델

**[신규 제안] 결과 presenter**는 각 서비스의 결과를 다음 표현 모델로 변환한다. 회수·보상·이벤트·내보내기 서비스 자체를 하나의 거대 실행기로 합치지 않는다.

```text
작업 유형 / 작업 ID / 대상 / 요청자 / 요청 시각 / 관련 사건
요청 상태: 검토·접수·대상 대기·처리 중·완료·재검토·취소·확인 불가
실제 효과: 반영 전·반영 확인·반영 여부 확인 불가
감사 상태: 요청 기록 확인·결과 기록 확인·결과 기록 대기
변경 목록: 항목·이전·요청·실제 반영·이후
부가 영향: 장착/잠금/탐험/자동 작업, 있는 경우에만
가능한 다음 행동: 상태 확인 / 계정 새로고침 / 이력 / 허용된 취소 / 안전한 복원
```

응답의 `ok`만으로 녹색 성공/빨간 실패를 판정하지 않는다. 예를 들어 `CopyResult`는 대상 효과가 `COMMITTED`지만 감사 결과 저장 대기여서 `ok=false`일 수 있다. 이 경우 ‘회수 실패 — 다시 실행’이 아니라 ‘회수 반영 확인, 감사 결과 확인 중’이다.

| 서버 상태 예 | 화면 표시 | 허용 행동 |
|---|---|---|
| `WAITING_TARGET` | 대상 처리 대기 | 상태 조회, 허용 시 취소 |
| `COMMITTED` + `RESULT_COMMITTED` | 자산 반영·감사 결과 확인 | 계정/이력 보기 |
| `COMMITTED` + `RESULT_PENDING` | 자산 반영 확인, 감사 결과 확인 중 | 결과 확인. 재회수 금지 |
| `REVIEW_REQUIRED` | 대상 상태가 달라 재검토 필요 | 최신 상태로 검토 |
| `UNKNOWN` / `OPERATION_OUTCOME_UNKNOWN` | 처리 여부 확인 불가 | 원 작업 증거/상태 확인. 자동 재실행 금지 |
| `CANCELED` | 실행 전 취소 확인 | 이력 보기 |
| `QUEUE_CONFIRMED` | 보상 우편 발송 대기열 등록 확인 | 우편 상태 확인 |

타임아웃은 위 상태와 별개인 **클라이언트가 응답을 받지 못한 상태**다. 실패로 확정하지 않는다. 화면을 닫는 것도 서버 작업 취소가 아니다.

### 9.2 이력은 작업 단위로 읽히게 한다

현재는 `GetAdminSnapshot.audit`의 일반 명령 실행기록과 `ListOperatorAudit`의 운영자 자산 감사가 서로 다른 경로다. 새 메뉴 이름은 ‘운영 이력’으로 통일하되 데이터 출처를 유지하고, 하위 분류를 `자산·보상 작업`, `운영 설정`, `조회·진단`으로 구분한다.

기본 표는 시각, 운영자, 대상 계정, 작업 종류, 변경 요약, 사유/사건, 효과 상태, 감사 상태, 작업 ID다. 행을 누르면 전체 본문 상세에서 INTENT → 실행 준비 → target receipt → RESULT를 읽는다. 평상시에 단계별 기록을 3개의 ‘성공’ 행으로 흩어 놓지 않는다.

`OperatorAccountAuditStorageLogic.List`:131–133의 현재 projection에는 자산/수량/사유의 상세가 없다. **[변경 제안] 작업 요약 projection과 [신규 제안] 감사 상세 읽기 API**를 추가한다. 읽기 전용으로 원장의 관련 단계와 target receipt를 연결하며 원장을 재작성하지 않는다.

대상·기간·상태 필터가 각기 다른 원장 단계에 있는 필드 때문에 필요한 기록을 누락시키지 않도록, `operationId` 기준으로 연결한 작업 단위 요약에 필터를 적용한다. 예를 들어 target가 INTENT에만 있고 effectState가 RESULT에만 있을 때 두 조건을 동시에 적용해 결과를 잃어서는 안 된다.

### 9.3 감사 범위를 정직하게 표시한다

기본은 ‘내 작업’이다. `OPERATOR_AUDIT_ALL_READ`가 있어도 현재 서버는 다른 운영자 ledger를 명시적으로 지정하는 방식이지 모든 운영자 원장이 한 번에 합쳐진 목록은 아니다. ‘운영자 선택’과 현재 조회 범위를 표시한다.

여러 운영자 합산 조회를 제공한다면, 접근 가능한 원장 목록·cursor·완료/실패 범위를 가진 제한된 읽기 집계 계약을 추가한다. 일부 원장만 읽고 ‘전체 운영 이력’이라고 표시하지 않는다. 공유 검색용 projection이 필요해도 원본은 운영자 UserDataStorage이며, 검색 인덱스가 원본 감사기록을 대체하지 않는다.

---

## 10. 나머지 운영 기능도 페이지와 버튼으로 완결한다

### 10.1 기능 연결 지도

`CommandDefinitionData.csv`의 현재 22개 명령과 계정용 typed endpoint, 문의함의 별도 액션을 함께 확인해야 한다. ‘콘솔에서 호출 가능’은 일반 업무 UI 완료로 세지 않는다.

| 기능 | 현재 코드/경로 | 현행 UI 상태 | 새 화면과 완료 조건 |
|---|---|---|---|
| 전체 계정 조회 | `OperatorPlayerDirectoryLogic.List` | ACCOUNT 탭/문자열 표, 별도 목록 버튼은 콘솔 | `ACCOUNTS` 실제 그리드, 검색/정렬/전체 범위 표시 |
| 분류별 상세 | `OperatorPlayerDetailLogic.Get` | 분류명 입력, JSON 표시 | 상세 분류 탭과 표, 전체 페이지 이동 |
| 자산 회수 | `OperatorOperationLogic.Preview/Commit` | `reclaim ...` 및 팝업 | 선택→수량→영향 검토→결과. 확정 ID 충돌 수정 |
| 작업 상태/취소 | `GetOperation/Cancel` 및 bridge | 별도 일반 UI 경로 부족 | 결과/이력 상세의 조건부 버튼 |
| 자산 복원 | `Restore/ApplyRestore` | `restore ...` 직접 실행 | 원 receipt/중복 방지 보강 후 검토 페이지 |
| 개인 보상 | `mailuser`, `QueueFrozen` | 계정용 전용 폼/RPC 없음 | ProfileCode 기반 템플릿 선택·검토·발송 |
| 내 감사 원장 | `ListOperatorAudit` | 텍스트 입력/원시 요약 | 작업 단위 이력 표와 상세 |
| 이벤트 일정 | `eventupsert/eventdelete` | 폼 작성 후 콘솔 | 일정 목록→편집→검토→결과 |
| 예약 공지 | `messageupsert/messagedelete` | 폼 작성 후 콘솔 | 공지 목록·미리보기·예약 편집 |
| 즉시 공지 | `notice` | 명령 경로 | 즉시 공지 작성/전송 범위/검토 |
| 기능 설정 | `flag` | 일부 이름만, 콘솔 실행 | 한국어 설정 목록·영향 설명·변경 검토 |
| 전체 우편 | `mailglobal/mailrevoke` | ID 중심 폼/콘솔 | 템플릿 선택, 캠페인 등록/중지, 정확한 결과 |
| 고정 대상 보상 | `OperatorBulkMailLogic.Execute` / `opsbulk` | 명령 경로 | 대상 고정→검토→작업 표→상태/허용된 제어 |
| 문의/첨부 | `SupportInquiryUILogic` | 상대적으로 읽기 쉬운 문의함 | 기존 처리 재사용, 계정 상세 deep-link 및 복귀 |
| 사건 관리 | `OperatorCaseManagementLogic.Execute` / `opscase` | 명령 경로 | 사건 표/상세/상태·담당·해결 내용 편집 |
| 경제 작업 제한 | `OperatorRestrictionLogic.Execute` / `opsrestrict` | 명령 경로 | 계정 관리 제한 페이지, 범위/기간/사유/해제 |
| 역할 관리 | `OperatorCommandLogic.ManageRole` / `opsrole` | 제작자 명령 | 제작자 전용 역할 페이지, 권한 묶음 미리보기 |
| 계정 데이터 내보내기 | `OperatorDataExplorerLogic`, archive 경로 | 콘솔/수동 복사 | 범위 선택→진행→완료/부분 실패→기존 내보내기 연결 |
| 레거시 계정/영수증 진단 | `accountinspect` | 일반 계정 폼에 혼재 | 권한별 진단 페이지. 일반 상세와 분리 |
| 공개 이벤트 보기 | client `events` | 명령 제공 | 이벤트 목록의 이용자 표시 미리보기 |
| 명령 도움말 | client `help` | 콘솔 목록 | 고급 콘솔 안에 유지 |
| 인트로/튜토리얼/침략/리그 진행권/카탈로그 reload | Maker-only 명령 | 일부 상시 바로가기, 일부 콘솔 | ‘테스트 도구’ 페이지, 게시 빌드 금지 유지 |

### 10.2 이벤트 일정

목록에는 이름/ID, 사용 여부, 공개·시작·종료·수령 마감, 현재 확인한 상태를 표로 보여준다. 일정 편집은 전체 본문 폼이다. 등록된 이벤트를 고르는 기능이지 게임 이벤트 콘텐츠를 무제한 생성하는 새 편집기가 아니다.

현재 사용 중인 1970/2100 값은 실제 저장된 날짜일 수 있다. 화면에서 무조건 ‘무기한’으로 추정하지 않는다. 카탈로그/정책에서 명시적으로 무기한으로 정의된 경우에만 해당 표현을 쓴다. 그렇지 않으면 실제 날짜를 보여주고 오래된 기본 일정이라는 설명을 붙인다.

한국 시간을 입력하고 UTC 저장값으로 변환하는 기존 `ParseDate/FormatDate`를 재사용한다. 공개≤시작≤종료≤수령 마감과 정확한 시간 형식을 검증한다. revision 충돌이면 다른 운영자의 변경을 덮어쓰지 말고 차이를 보여준다.

### 10.3 예약·즉시 공지

예약 공지는 목록→편집→실제 표시 미리보기→검토→저장이다. 우선순위, 반복 간격, 한 번 표시 시간은 단위와 유효 범위를 입력 옆에 적는다. 더 큰 우선순위가 먼저라는 현재 규칙을 설명한다.

즉시 공지는 예약 공지와 별도 버튼이다. 실제 서버가 적용하는 발행 범위를 확인해 ‘현재 인스턴스’인지 ‘전체 월드’인지 정확히 표시한다. 메서드 이름만으로 범위를 넓혀 설명하지 않는다.

현재 공지 폼은 파이프/따옴표 기반 명령 문자열 때문에 일부 문자를 거부한다. 새 typed 폼 전송은 문자열을 JSON 필드로 전달해 표현용 문자가 명령 구분자로 해석되지 않게 한다. 단, 서버의 길이·안전·허용 문자 정책은 명시적으로 유지하고 rich text 삽입은 허용하지 않는다.

### 10.4 기능 켜기·끄기

행마다 한국어 기능명, 짧은 영향, 현재 실효값, 저장된 override/기본값의 구분, 변경 권한, 조회 시각을 보여준다. 상세 설명에서 어떤 사용자 행동을 막는지 안내한다. 사용자가 입력할 ID는 없다.

토글은 초안을 바꿀 뿐 즉시 운영 값을 변경하지 않는다. `[변경 검토]`에서 바뀌는 기능만 확인하고 적용한다. 여러 플래그를 한 번에 바꾸면서 현재 API가 원자적 다중 저장을 제공하지 않으면, 모든 변경이 한 트랜잭션인 것처럼 표시하지 않는다. 1차는 개별 기능 변경 검토로 제한해도 된다.

현재 운영 화면 진입은 `OPERATOR_CONSOLE_ENABLED`에도 연결되어 있다. 1차에서는 이 기존 게이트를 없애지 않고 화면 설명을 ‘운영 도구 접근 제어’로 명확히 한다. 고급 콘솔을 메뉴 뒤로 옮기는 것을 서버 권한/운영 게이트 해제로 구현하지 않는다. 플래그 키를 분리하려면 별도 호환 이행과 회귀 검증을 수행한다.

### 10.5 전체 우편과 고정 대상 보상

‘전체 우편 캠페인’과 ‘선택 계정 보상’은 서로 다른 기능이다. 버튼/목록/결과 문구도 분리한다. 캠페인 등록은 모든 이용자의 첨부 수령 완료가 아니다. 캠페인 중지도 이미 수령한 자산 회수와 같지 않다.

고정 대상 보상은 현행 최대 20명 제한을 유지한다. 계정 표 체크박스는 선택한 ProfileCode 집합을 명시적으로 전달한다. ‘현재 페이지 선택’과 ‘전체 검색 결과 선택’을 같은 의미로 처리하지 않는다. 검색 결과가 아직 미확정이면 전체 결과 대상의 보상을 허용하지 않는다.

현재 지원되는 `prepare-profiles`, 상태, 실행/중단/재개, 대상별 확인, 확실한 대기열 진입 전 실패의 재시도만 버튼으로 연결한다. `UNKNOWN`을 ‘실패’로 바꾸어 다시 지급하지 않는다. 작업 표에 대상별 상태와 기존 revision 충돌을 보여준다.

### 10.6 문의함·사건 관리

문의 본문·첨부의 현재 정보 구조는 유지하고 글자/스크롤/버튼을 공통 디자인에 맞춘다. 고객지원용 외부 사건 분석기의 수집·전송·파일 형식·오프라인 HTML 동작은 변경하지 않는다.

현재 `SupportInquiryUILogic.Act`:99–100은 `{supportProfile=...}`로 운영 화면을 연다. 새 구조에서는 이 payload를 호환해 **해당 계정 상세**로 직접 연결한다. 목록 검색→첫 행 자동 선택을 거치지 않는다. 돌아가기 시 문의 목록 위치와 선택 티켓을 복원한다.

동일 `SupportInquiryUI`가 이용자 문의 작성과 운영자 문의함을 함께 담당하므로, 운영자 문의함을 전체 화면으로 정돈할 때 일반 이용자의 제출·동의 화면까지 임의 확대/재배치하지 않는다. InboxMode 전용 presentation을 분리하거나 검증된 전체 화면 어댑터로 감싸고, 서버 기능은 공유한다.

사건 문서는 별도 페이지에서 `OPEN/INVESTIGATING/MITIGATED/RESOLVED/CLOSED`, 담당자, 중요도, 관련 계정/증거, 해결·재발방지 내용을 편집한다. 기존 revision/CAS와 종료 시 해결 내용 필수 조건을 유지한다. 사건 해결 저장을 이용자에게 답장이 발송된 것으로 표현하지 않는다.

### 10.7 경제 제한·역할·테스트

경제 제한은 기존 `MARKET`, `SHOP`, `EQUIPMENT` 신규 작업에 대한 게임 정책이다. 로그인 차단·플랫폼 계정 정지·강제 로그아웃으로 표시하지 않는다. 기존 기간 상한, 사유, 예상 전파 시간의 실제 서버 응답을 표시한다.

역할 페이지는 제작자 권한을 서버에서 재확인한다. `READ`, `SUPPORT`, `OPERATIONS`, `PLAYER_OPS`, `AUDITOR`, `REVOKE` 등 현행 코드가 지원하는 역할의 실제 capability 집합을 보여준다. CSV 설명과 실제 코드가 다른 항목은 메타데이터도 동기화한다. 관리자에게 편하다는 이유로 전 역할을 자동 부여하지 않는다.

테스트 바로가기는 상시 화면 높이를 차지하지 않게 ‘테스트 도구’로 옮긴다. 인트로, 튜토리얼 재시작, 다음 탐험 침략, 리그 진행권 충전, 카탈로그 reload의 Maker-only 제한과 현재 사용자 대상 의미를 유지한다. 버튼마다 무엇이 초기화/변경되는지 설명한다.

### 10.8 내보내기

전체/현재 조건 일치/선택 계정/단일 계정의 범위를 먼저 고른다. 그 범위의 ID 집합 또는 snapshot을 고정하고 작업 진행 페이지에서 읽은 계정, 확인된 완료, 실패, 건너뜀, 이어받기 지점을 보여준다. 현재 `accounts archive 1000`을 눌렀다는 이유로 제한 없는 전체 내보내기가 완료됐다고 하지 않는다.

단일 계정은 현행 `OperatorDataExplorerLogic.ExportAccount/ExportPart`의 읽기 전용 13도메인·분할 데이터 규약을 재사용할 수 있다. 새 typed bridge로 최초 분할/다음 분할을 연결하되, 실제 파일 저장/다운로드는 현재 검증된 전송/로컬 도구 경로를 사용한다. 인게임에서 임의 OS 파일 다운로드 API가 지원된다고 가정하지 않는다.

전송 미설정, 최대 크기 초과, 부분 내보내기, 누락 도메인, 아직 복사되지 않음, 실제 전송 확인을 구분한다. 정상 페이지에서 운영자가 JSON 명령을 조립하게 하지 않는다. 단, 검증된 자동 전달 수단이 없는 환경의 ‘원문 복사’는 명시적 대체 경로로 제공할 수 있다.

엑셀용 표 데이터 출력 기능을 추가한다면 원본 숫자·한국어 인코딩·열 정의·조회 시각·범위/완료 정보를 보존한다. 이름/문자열의 `=`, `+`, `-`, `@` 시작값이 스프레드시트 수식으로 실행되지 않도록 출력 규약을 정의한다. 원시 진단 아카이브는 임의로 값을 바꾸지 않고 별도로 유지한다.

---

## 11. 코드 구조와 파일별 변경 계획

### 11.1 기존 화면·내비게이션을 재사용한다

현재 운영 화면은 이미 `OPERATIONS_ADMIN`이라는 **L-screen / no-dim** 화면이다. 새 대형 창 시스템을 만들 필요가 없다. `UILargeScreenLayoutLogic`의 1920×1080 기준 안전 영역 처리, 기존 테마·UI archetype·화면 코디네이터를 재사용한다.

경로는 다음 기존 파일에 있다.

- `RootDesk/MyDesk/Data/Catalogs/UITransitionRouteData.csv`
- `RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenRouteLogic.mlua`
- `RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenCoordinatorLogic.mlua`
- `RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenDismissCatalogLogic.mlua`
- `RootDesk/MyDesk/Shared/UIShell/Screen/UILargeScreenLayoutLogic.mlua`

외부에서 운영 도구를 열 때는 등록된 `OPEN_OPERATIONS_ADMIN`을 사용한다. 내부 업무 페이지 이동은 같은 root의 `PageHost`를 교체하고 현재 page ID를 기록한다. 단순히 `.Open()`을 직접 호출해 화면 소유권/라우터를 우회하지 않는다.

`UIScreenHistoryStateLogic.Capture/OpenVisit/TryApply`에는 현재 `OPERATIONS_ADMIN`의 상세 상태 보존이 없으므로 이 화면의 page/target/filter/sort/section/row anchor를 추가한다. 새로운 범용 브라우저 히스토리 프레임워크 대신 기존 L-screen 히스토리의 어댑터로 구현한다.

구체적 연결점은 기존 `UIScreenHistoryLogic.CaptureCurrent`:26–46, `Back`:72–84, `Observe`:102–143이다. **[변경 제안]** `NavigatePage`는 기존 페이지/대상 상태를 바꾸기 전에 `CaptureCurrent()`를 호출하고, 새 페이지가 표시 준비를 마치면 기존 `Observe`의 캡처 흐름을 사용한다. 위치 키에는 `OPERATIONS_ADMIN:<pageId>:<profileCode>:<section>`처럼 실제로 구별해야 하는 방문 문맥을 포함한다. 뒤로가기 버튼은 별도 스택 대신 기존 `_UIScreenHistoryLogic:Back()`으로 연결하며, 이 메서드의 등록된 `RESTORE_L_HISTORY` 이동을 유지한다.

**[변경 제안]** `UIScreenHistoryStateLogic.OpenVisit`:91–143과 `TryApply`:146–277에 운영 페이지 복원을 추가한다. 같은 `OPERATIONS_ADMIN` 화면 안에서 돌아갈 때는 root를 닫거나 공통 인증을 다시 초기화하지 않고 내부 페이지/조회 상태만 복원한다. 필요한 조회가 있다면 해당 응답을 확인한 뒤 복원을 완료한다. 로딩 화면·확정 전송 중 상태는 재실행 가능한 방문으로 기록하지 않는다. 뒤로가기는 폼/선택 상태를 되돌릴 뿐, 이전 회수·보상 요청을 다시 보내지 않는다.

### 11.2 UI 엔티티 구조 — [신규 제안]

아래는 새 `.ui`의 논리 구조다. 실제 엔티티·컴포넌트 값은 승인된 빌더로 생성한다.

```text
OperationsAdminUI
└─ ScreenRoot
   └─ SafeArea
      └─ Window
         ├─ Header                 운영자·환경·전역 메뉴
         ├─ PageHeader             경로·페이지 제목·주요 행동
         ├─ PageHost
         │  ├─ AccountsPage
         │  │  ├─ QueryToolbar
         │  │  ├─ FilterEditor
         │  │  ├─ GridHeader
         │  │  ├─ GridViewport
         │  │  │  └─ RowTemplate
         │  │  │     ├─ FrozenCells
         │  │  │     └─ ScrollCells
         │  │  └─ PagingFooter
         │  ├─ AccountDetailPage
         │  │  ├─ AccountIdentity
         │  │  ├─ SectionNavigation
         │  │  └─ SectionHost
         │  ├─ AssetActionPage      회수/복원 공통 검토 구성
         │  ├─ MailAdminPage
         │  ├─ LiveOpsPage
         │  ├─ OperationResultPage
         │  ├─ AuditPage
         │  └─ ToolsPage
         └─ GlobalStatus           꼭 필요한 전역 오류만
```

각 페이지는 공통 shell 아래에서 하나만 활성화한다. 표시되지 않는 페이지의 클릭 영역·스크롤 입력·포커스가 남아 있어서는 안 된다. 일반 결과를 다른 페이지 위에 modal처럼 겹치지 않는다.

계정 상세의 여러 분류는 같은 그리드 컴포넌트에 다른 열/행 스키마를 전달한다. 분류마다 전체 UI 파일을 복제하지 않는다. 스크롤 viewport와 실제 행 템플릿을 분리하고, 부모가 비활성인 상태에서 자식만 켜는 문제를 검증한다.

### 11.3 프론트 파일 책임

아래 새 이름은 제안이며, 기존 클래스가 동일 책임을 맡을 수 있으면 불필요하게 추가하지 않는다. ‘페이지 하나당 파일 하나’로 수십 개의 로직을 만드는 것이 목표가 아니다.

| 파일 | 변경/추가할 메서드와 책임 | 제거·축소할 코드 |
|---|---|---|
| 기존 `Operator/UI/OperationsAdminUILogic.mlua` | **[변경]** `Open`, `OnBeginPlay`, `ResetSession`, `Close`; **[신규 메서드]** `NavigatePage`, `ShowPage`, `CapturePageState`, `RestorePageState`, `OpenAccountDeepLink`, `RenderFeatureAvailability` | `PrepareApply`의 ACCOUNT 미니 명령어 해석, 일반 저장 후 콘솔 전송, 상시 테스트 버튼, 좌측 목록 공용 폼 |
| 기존 `Operator/UI/OperatorPlayerManagementUILogic.mlua` | **[변경]** `RequestList`, `RequestDetail`, 응답 처리; **[신규 메서드]** `ResetPageSession`, `ApplyListResult`, `ApplyDetailResult`, `RequestNextSectionPage` | `PadCell`, `ShowTable`의 문자열 표, `RowLabel`에 주요 정보 합치기, `OnPlayerDetail` JSON 출력, 첫 행 자동 선택 |
| **[신규 파일]** `Operator/UI/OperatorDataGridUILogic.mlua` | `BindColumns`, `SetRows`, `BindRow`, `SetSelection`, `SetLoading`, `SetError`, `SetSort`, `RestoreRowAnchor`; 행 재활용·초점·열 스크롤 | RPC/권한/DB 변경 로직을 넣지 않음 |
| **[신규 파일]** `Operator/UI/OperatorAccountPresenterLogic.mlua` | `BuildAccountColumns`, `BuildSectionColumns`, `BuildSectionRows`, `FormatField`, `DescribeAvailability`; 이름·수치·미확인 표현 | 서버 권한이나 잔액 판정을 복제하지 않음 |
| **[신규 파일]** `Operator/UI/OperatorAssetActionUILogic.mlua` | `BeginReclaim`, `EditDraft`, `RequestPreview`, `RenderReview`, `CommitApprovedAction`, `BeginRestore`, `DiscardDraft` | 직접 자산 변경/전역 SelectedProfile 재참조 금지 |
| **[신규 파일]** `Operator/UI/OperatorMailAdminUILogic.mlua` | 개인·전체·고정 대상 우편의 템플릿 선택, 검토, 상태 화면 | 수신 UserId 추정·임의 보상 구성 금지 |
| **[신규 파일]** `Operator/UI/OperatorLiveOpsAdminUILogic.mlua` | 이벤트·예약/즉시 공지·기능 설정의 typed form/presenter | 명령 문자열을 사용자에게 작성시키지 않음 |
| **[신규 파일]** `Operator/UI/OperatorOperationPresenterLogic.mlua` | `DescribeOperationState`, `RenderResult`, `BuildAuditRows`, `RenderAuditDetail`, 가능한 다음 행동 표시 | `ok`만으로 지급/회수 완료 판정 금지 |
| **[신규 파일 또는 기존 도구 로직 분리]** `Operator/UI/OperatorToolsUILogic.mlua` | 사건/역할/제한/내보내기의 페이지 adapter | 새 외부 서버·일반 계정 편집기를 만들지 않음 |
| 기존 `Operator/UI/OperatorCommandConsoleUILogic.mlua` | 고급 도구에서만 진입, 설명은 목록 행과 도움말 영역으로 분리, 기존 명령 호환 | 전체 계정/일상 저장의 필수 경로 역할 제거 |
| 기존 `Support/UI/SupportInquiryUILogic.mlua` | `Act`의 계정 상세 연결·복귀, InboxMode 전용 presentation 경계 | 제출/첨부/사건 수집·전송 로직 재작성 금지 |

### 11.4 비동기 요청 수명 — 기존 세션 도구를 사용한다

현재 `OperationsAdminUILogic.ResetSession`:498–512는 player manager의 List/Detail/Preview/Commit/Restore/Audit request ID를 함께 지우지 않는다. List 외의 일부 응답은 현재 화면/방문 세대를 확인하지 않고 requestId만 확인한다. 페이지가 늘어나면 이 문제를 먼저 정리해야 한다.

기존 `UIScreenRequestSessionLogic`의 `Begin`, `Track`, `Accept`, `AdvanceTimeout`, `ConfirmRecovery`, `Close`를 재사용한다. 이 도구는 한 session에 outstanding 요청 하나만 허용하므로 서로 독립적으로 동시에 실행할 목록·상세·상태 조회에는 별도 scope를 둔다. 한 `RequestStarted` 타이머에 모든 작업을 덮어쓰지 않는다. 기존 세션은 복구 중 `Get...` 요청만 허용하므로, `ListOperatorPlayers` 재조회는 읽기 전용 목록 scope를 닫고 새 방문 scope로 시작한다. 변경 scope는 원 operation 상태 조회로 확인한다. 목록 재시도를 가능하게 하려고 공유 helper의 변경 재실행 금지를 느슨하게 만들지 않는다.

모든 표시 응답은 다음 조건을 함께 검사한다.

```text
운영 화면의 유효한 방문인가
AND 응답을 기다리는 page/scope인가
AND operation + requestId가 현재 요청과 일치하는가
AND 계정 관련 응답의 targetProfileCode가 캡처한 대상과 일치하는가
AND snapshot/query ID가 해당 페이지 문맥과 일치하는가
```

페이지를 떠날 때 이전 표시 요청은 무효화한다. 이미 서버에 보낸 회수·보상은 UI 종료로 취소됐다고 표시하지 않는다. 재진입 시 원 operationId/deliveryId로 권위 있는 상태를 읽는다. 변경 응답을 무시하더라도 서버의 durable job/receipt는 유지되어야 한다.

기존 `RecycleScrollView.SetTotalCount/ScrollToIndex`로 행 anchor 복원을 구현할 수 있다. 확인되지 않은 임의 스크롤 offset getter를 있다고 가정하지 않는다. 정확한 픽셀 offset이 필요하면 네이티브 API/기존 위젯을 확인한 후 지원되는 방식으로 저장한다.

### 11.5 서버 파일의 필요한 변경

| 파일 | 구체적인 변경 |
|---|---|
| `Operator/Application/OperatorPlayerDirectoryLogic.mlua` | `List`의 스캔과 확정 페이지 분리, 고정 query ID, 필터 조건 서명, 정렬 안정성, `CompareNumber` 범위 분기, 필드 가용성 포함 `PublicRow` |
| `Operator/Domain/OperatorAccountReadAdapterLogic.mlua` | `BuildSummary`의 count/field 상태, 재화/관계 표시 projection 보강. 읽기만 수행하고 target hydrate/save 금지 |
| `Operator/Application/OperatorPlayerDetailLogic.mlua` | 기존 section paging 유지. 새 계정은 빈 snapshot으로 시작, 진단 권한과 만료 처리. 필요 최소 section/관계 정보만 추가 |
| `Operator/Domain/OperatorAssetMutationLogic.mlua` | **[신규]** 순수 `BuildReclaimImpact`; preview와 실행의 동일 영향 계산, detached copy와 결과 전달 검증 |
| `Operator/Application/OperatorOperationLogic.mlua` | 기존 `Preview/Commit`의 승인 영향 검증; **[신규]** 복원 preview/commit 및 원 receipt/중복 correction 확인; `GetOperation`의 결과·가능 행동 projection 보강 |
| `Operator/Storage/OperatorAccountAuditStorageLogic.mlua` | 원장 변경 없이 작업 단위 요약/관련 단계 상세 읽기. 필터를 적용해도 결과 단계가 사라지지 않게 연결 |
| `Operator/Application/OperatorCompensationMailLogic.mlua` | 기존 frozen/idempotency 유지; 계정 기반 승인 preview, 감사 사유/사건 연결, 동일 delivery 상태 조회 adapter |
| **[신규 제안]** `Operator/Application/OperatorWorkbenchReadLogic.mlua` | 공통 진입 정보, 기능 가용성/이유, 페이지별 표시 사전/템플릿 읽기. 서버 권한은 기존 Authorization/Catalog를 참조 |
| `Operator/Application/OperatorCommandLogic.mlua` | **[신규 메서드]** `ExecuteStructured`와 공통 승인/감사 경계 추출. 기존 `ExecuteForUser` 명령 호환과 같은 정책/감사 경로 사용 |
| `Operator/Application/OperatorDataExplorerLogic.mlua` | 기존 단일 계정 export/chunk 읽기의 typed adapter. 전체 archive 경로는 기존 서비스 책임을 유지 |
| `Shared/Networking/GameRequestBridgeFeatureLogic.mlua` | 새 요청들의 현재 `RunRequest` 진입 패턴 등록. 인증된 caller를 기존 방식으로 전달 |
| `Shared/Networking/GameRequestBridgeOperatorLogic.mlua` | Decode→타입/필드 검증→AuthorizeRead/Mutation→기존 서비스→tracked result. 보상/복원/상세/내보내기 신규 adapter |
| `Shared/Networking/GameRequestBridgeComponent.mlua` | 필요 시 기존 tracked result 전달만 연결. 이 파일에 업무 서비스/권한 로직을 몰아넣지 않음 |
| `Data/Catalogs/RequestRateLimitData.csv` | 신규 endpoint마다 조회/변경 분류와 허용 횟수 명시. UI 전용이라는 이유로 누락 금지 |
| `Data/Catalogs/LocaleOperationsData.csv`, `LocalizedUIBindingData.csv` | 전체 화면 문구·새 입력 안내·기능명·오류/상태 이름·동적/고정 텍스트 바인딩 분리 |

본문의 경로에서 `Operator/...`, `Shared/...`, `Data/...` 앞에는 `RootDesk/MyDesk/`를 붙인다.

### 11.6 신규 RPC 제안과 기존 RPC의 구분

기존 endpoint는 우선 유지한다: `ListOperatorPlayers`, `GetOperatorPlayerDetail`, `PreviewOperatorAssetAction`, `CommitOperatorAction`, `GetOperatorOperation`, `CancelOperatorOperation`, `ListOperatorAudit`, `RestoreOperatorAssets`. 마지막 직접 복원 endpoint는 호환 경로로 남기더라도 새 안전 계약을 우회하지 못하게 해야 한다.

| [신규 제안] tracked operation | 핵심 요청 | 핵심 응답/재사용 |
|---|---|---|
| `GetOperatorWorkbench` | 진입 requestId | 환경, 인증된 운영자 표시, 기능 가용성/이유, 서버 시간, 한도. 전체 계정 데이터 없음 |
| `GetOperatorLookups` | 종류, 검색/페이지 | 허용된 템플릿/이벤트/필드 이름과 설명. 필요한 페이지에서만 읽음 |
| `PreviewOperatorCompensation` | 대상 ProfileCode, templateId, 사유/사건 | 해결된 대상, frozen 승인 보상, previewId/유효기간/고정 deliveryId |
| `CommitOperatorCompensation` | previewId, 고정 clientActionId | 기존 `QueueFrozen` 결과와 operationId/deliveryId/감사 상태 |
| `GetOperatorCompensationStatus` | 대상·deliveryId 또는 operationId | 인증된 actor의 binding/우편 단계 확인. 새 발송을 만들지 않음 |
| `PreviewOperatorRestore` | 원 operationId, 사유/사건 | 원 receipt와 복원 가능 자산·되돌리지 않는 영향·previewId |
| `CommitOperatorRestore` | previewId, 고정 clientActionId | 원 회수에 연결된 idempotent 복원·receipt·감사 상태 |
| `GetOperatorAuditDetail` | actor 범위, operationId | INTENT/실행/효과/감사, 변경분, 사유, target receipt 연결 |
| `ExecuteOperatorForm` | 허용된 actionId, revision, typed fields, clientActionId | 기존 이벤트/공지/플래그/캠페인/사건/역할의 동일 승인·감사 서비스 |
| `BeginOperatorAccountExport` / `GetOperatorAccountExportPart` | 대상 ProfileCode, exportId/part | 기존 읽기 전용 export 규약·분할/완료 상태 |

이름은 설계용이며 아직 등록된 API가 아니다. 실제 구현에는 `Request...` FeatureLogic 진입, OperatorLogic dispatch, tracked result handler, `RequestRateLimitData`, UI scope, capability/flag 검사가 함께 필요하다. API 정의만 만들고 UI 응답 구독을 빠뜨리면 완료가 아니다.

`ExecuteOperatorForm`은 임의 명령 문자열 실행 API가 아니다. 서버가 허용한 action별 typed 필드만 받는 작은 tagged-union dispatcher다. 기존 카탈로그의 command/handler ID와 공통 `COMMAND_ATTEMPT/COMMAND_RESULT` 감사·게시 빌드·capability 검사를 재사용한다. 로컬 UI가 표시한 권한을 서버의 권한으로 신뢰하지 않는다.

---

## 12. 빌더·스킨·레이아웃 변경 절차

### 12.1 단일 기준 빌더

현재 `build_priority2_ui_suite.cjs` 이후 `patch_operations_admin_ui.cjs`, `patch_operator_account_ui.cjs`, `patch_operator_player_table_ui.cjs`, `support_screen_shells.cjs`가 화면을 누적 변경한다. 기존 좌우 폼과 문자열 표가 후속 실행으로 다시 생기면 안 된다.

**`tools/msw/builders/patch_operations_admin_ui.cjs`를 새 운영 화면의 단일 기준 빌더로 정리**한다. 필요하면 내부 helper를 분리하되 실행 순서가 달라도 옛 UI가 부활하지 않게 한다. 구 account/table patch는 명시적으로 새 기준 빌더에 위임하거나 폐기 목록에 올리고 호출 위치를 제거한다.

`tools/msw/builders/lib/support_screen_shells.cjs`의 `operationsShell`은 새 운영 shell 규칙을 호출하도록 조정한다. 현재의 6개 장식 탭·테스트 바로가기·작은 고정 Content 위치와 `UIScale.y=.85`를 신규 본문에 다시 적용하지 않는다. `supportShell`은 이용자 문의/운영자 문의 모드의 영향 범위를 구분한다.

공통 스타일는 기존 `dungeon_explorers_theme.cjs`, `ui_archetypes.cjs`, `ui_nine_slice_policy.cjs`를 재사용해 **운영 화면용 역할 토큰**을 추가한다. 다른 게임 화면 전체의 버튼 스킨을 임의 변경하지 않는다.

### 12.2 승인된 생성 방식

`project_ui_builder.cjs`는 공식 `msw_ui_builder.cjs`와 nine-slice 정책 wrapper다. `.ui`는 이 빌더로 읽고 생성/패치한다. raw JSON을 직접 읽어 조작하거나 UUID를 손으로 고치지 않는다.

구현 순서는 공식 UI skill의 builder protocol/디자인 가이드/recipe 확인 → 부모부터 생성 → `b.write(...,{bind:...})`로 바인딩 → 자동 lint → preview → Maker refresh/실행 확인이다. 새 `.mlua`의 등록/UUID 연결은 프로젝트의 승인된 방법을 사용하고 누락을 검사한다.

이번 계획 작성에서는 Maker 도구를 통한 생성·Refresh·렌더 검증을 수행하지 않았다. 공식 로컬 UI skill/기존 빌더 계약은 열람했다. 구현자는 필요한 Foundation·builder protocol·컴포넌트 참조를 다시 확보한 뒤 실제 변경을 시작한다.

### 12.3 클릭 면적과 표 밀도

프로젝트 UI skill은 버튼의 터치 영역을 **논리 좌표 88×88 이상**으로 규정한다. 표를 촘촘하게 보이게 하려고 이 규칙을 몰래 낮추지 않는다. 파괴적 작업은 특히 충분한 크기의 공통 툴바 버튼으로 제공한다.

기본 터치 지원 레이아웃의 클릭 가능한 행은 이 기준을 만족하도록 설계하고, 보이는 행 수보다 전체 폭·가로 스크롤·페이지 이동·정보 구성을 우선한다. 별도 PC 고밀도 모드는 프로젝트의 플랫폼별 UI 정책을 확인하고 필요한 명시적 예외·QA 기준을 승인한 뒤 추가할 항목이다. 작은 시각 버튼 위에 서로 겹치는 88px 클릭 영역을 얹어 검사를 통과시키는 방식은 금지한다.

폰트·행높이·컨트롤 크기는 1920×1080 논리 좌표와 실제 1280×720 표시 크기를 함께 문서화한다. 고밀도 모드를 기본 인수의 필수 조건으로 삼지 않고, 25/50개 요청 행은 스크롤/페이지로 접근 가능하게 한다.

### 12.4 빌더 회귀 기준

현재 `operations_admin_builder.test.cjs`는 구 화면의 동적 label 및 기존 entity ID 전체 보존을 검사한다. 이를 그대로 유지하며 새 화면을 억지로 덧붙이지 않는다.

유지할 root/진입 버튼/외부 참조의 ID와 폐기할 구 폼/문자열 표의 ID를 먼저 목록으로 만든다. 살아 있는 참조의 ID는 보존하거나 자동 바인딩을 갱신하고, 삭제된 노드를 가리키는 참조가 남지 않게 한다. 같은 빌더를 두 번 실행해 결과가 달라지지 않는 idempotence 검사는 계속 유지한다.

새 검사는 PageHost, 하나만 활성화되는 페이지, 필수 버튼/입력/그리드 셀, 부모 활성 상태, binding, clipping, locale, nine-slice, 안정된 row template 구조를 대상으로 한다. 구 7개 공용 입력 라벨의 존재를 새 화면 완성 조건으로 삼지 않는다.

---

## 13. 기능이 코드에만 남지 않게 하는 연결 계약

**[신규 제안] `tools/msw/operator_ui_coverage.json`** 같은 개발용 매핑 파일을 둔다. 권한 정책의 새 원본이 아니라 구현 누락을 찾기 위한 검사 목록이다.

각 행에는 `featureId`, 기존 handler/typed endpoint, 표시 페이지, 버튼/이벤트 ID, 요구 capability의 원본 참조, 운영 플래그 참조, 읽기/변경 구분, 결과 presenter, 테스트 ID, 완료 상태를 기록한다.

```json
{
  "featureId": "account.reclaim",
  "pageId": "ACCOUNT_EQUIPMENT",
  "entryControl": "ReclaimSelectedButton",
  "previewOperation": "PreviewOperatorAssetAction",
  "commitOperation": "CommitOperatorAction",
  "resultPage": "OPERATION_RESULT",
  "state": "PLANNED",
  "acceptanceTests": ["OPS-U16", "OPS-U17", "OPS-U18", "OPS-U19"]
}
```

위 JSON은 매핑 예시이며 구현 완료를 의미하지 않는다. capability를 이 파일에 하드코딩해 서버 권한을 대체하지 않는다.

기능별 완료 상태는 `서버만 존재`, `고급 콘솔만 지원`, `일반 화면 연결`, `자동 검증 완료`, `Maker 사용자 흐름 검증 완료`를 구분한다. 코드가 있어도 일반 화면이 없으면 일반 운영 기능은 미완료다. 반대로 권한/플래그 OFF로 잠긴 기능을 미구현으로 오인하지 않도록 UI에도 이유를 표시한다.

카탈로그에 새 운영 명령/endpoint가 추가되면 해당 매핑과 화면 또는 명시적 ‘고급 도구 전용’ 분류가 없을 때 검증을 실패시킨다. 일상 운영 기능을 이유 없이 고급 도구 전용으로 분류해 완료율만 맞추지 않는다.

---

## 14. 구현 순서와 각 단계의 산출물

### 단계 A — 화면 계약과 현재 작업 트리 고정

현재 Git diff와 사용자 변경을 확인한다. 본 문서의 소스 줄 번호를 최신 코드에 다시 매핑하고, 서버 기능/일반 UI/고급 도구 분류 및 유지/폐기 엔티티 목록을 작성한다. 실제 엔진 기준 해상도·터치 정책·스크롤 API를 확인한다.

산출물: 페이지/기능 매핑, 공통 토큰, root/binding 이행표, 필요한 API 변경 목록. 다른 작업자의 변경을 덮어쓰지 않는다.

### 단계 B — ‘계정 목록 → 계정 상세’ 읽기 전용 세로 구현

shell/PageHost/실제 grid를 만들고 기존 List/Detail에 연결한다. 스캔/정렬/페이지 계약, 범위 필터, snapshot/비동기 무효화, 뒤로가기 복원을 함께 처리한다. 읽기만 가능한 상태에서 실제 저장 계정을 표와 상세로 볼 수 있어야 한다.

산출물: 전폭 계정 표, 분류별 실제 데이터 표, 이름/수치/미확인 표시, 기존 문의함에서 계정 상세 연결. **테스트용 가짜 데이터를 표시한 시연만으로 통과하지 않는다.**

### 단계 C — ‘자산 선택 → 회수 검토 → 결과’ 완결

허용 포맷의 action ID, 동일 요청 재전송, 장착/탐험 영향 forecast, 조건 변경 재검토, target receipt/운영자 감사 결과 표시를 연결한다. 결과 조회/대기 취소를 화면에 제공한다. 일반 운영 경로에서 콘솔을 거치지 않게 한다.

산출물: 실제 자산을 선택하는 회수 페이지, 효과/감사를 분리한 결과와 이력. 파괴적 검증은 전용 Maker/테스트 계정과 승인된 데이터에서만 수행한다.

### 단계 D — 개인 보상·안전한 복원·감사 상세

ProfileCode 기반 개인 보상, 템플릿 frozen preview, 고정 delivery ID, 상태 확인, 원 receipt 기반 복원과 중복 방지를 구현한다. 작업 단위 이력/상세/대상·기간·상태 필터를 연결한다.

산출물: 개인 보상과 자산 복원을 버튼으로 수행하고 원 감사기록/대상 receipt를 읽을 수 있는 흐름. 복원 선행 안전 조건이 미완료면 복원은 미완료로 남긴다.

### 단계 E — 이벤트·공지·기능·전체/고정 대상 우편·도구

기존 명령 서비스의 공통 auth/audit 경계를 typed form adapter로 연결한다. 모든 일반 운영 기능을 해당 페이지에 배치하고 고급 콘솔을 분리한다. 사건/경제 제한/역할/내보내기를 실제 지원 범위로 연결한다.

산출물: 기능 연결 지도 전 항목의 명시적 처리 상태. 기능 없는 버튼·콘솔로 떠넘기는 일반 저장 흐름·설명 없는 ID 입력을 제거한다.

### 단계 F — 실제 해상도/권한/지연 조건 검증 및 구 UI 제거

읽기·변경·실패·지연·복귀·모드별 시나리오를 실제 라우트로 확인한다. 구 빌더 재실행 시 옛 UI가 재생성되지 않는지 검사한다. 관련 문서/locale/카탈로그를 동기화한다.

산출물: 자동검사 결과, 실제 Maker 화면 캡처/로그, 수행한 클릭 경로, 미지원·실패·미검증 항목 목록. 화면 캡처만 있고 서버 효과가 확인되지 않거나 그 반대이면 완료가 아니다.

단계별로 눈에 보이는 사용자 흐름을 먼저 완성한다. 서버 파일을 계속 늘리고 마지막에 UI를 붙이는 순서로 돌아가지 않는다. 단계 B부터 사용자가 전체 화면 표와 상세 이동을 확인할 수 있어야 한다.

---

## 15. 검증 계획: 소스 검사와 실제 사용 흐름을 구분한다

### 15.1 기존 검사 재사용

다음 파일은 조사 시 존재를 확인했으며 이번 작업에서 실행하지 않았다.

- `tools/msw/tests/tooling/operations_admin_builder.test.cjs`
- `tools/msw/tests/storage/operator_player_management_regression.py`
- `tools/msw/tests/storage/operator_compensation_contract_regression.py`
- `tools/msw/tests/storage/operator_account_inspection_regression.py`
- `tools/msw/tests/storage/liveops_expansion_regression.py`
- `tools/msw/tests/ui/ui_architecture_regression.py`
- `tools/msw/tests/ui/ui_request_ownership_regression.py`
- `tools/msw/tests/ui/ui_entry_loading_regression.py`
- `tools/msw/audit_ui_qa.cjs`
- `tools/msw/tests/storage/support_inquiry_regression.py`
- `tools/msw/tests/storage/support_case_evidence_regression.py`
- `tools/msw/tests/storage/support_case_transport_regression.py`

현재 테스트 파일의 존재나 과거 통과 이력을 이번 리뉴얼 통과 증거로 사용하지 않는다. 실행 가능한 정확한 명령은 각 파일의 현재 entrypoint/테스트 러너를 확인해 기록한다. `operations_admin_builder.test.cjs`는 Node test runner를 사용하는 현재 구조를 유지하고 임시 작업공간에서 검증한다.

### 15.2 새로 추가/보강할 검사 — 제안 이름

| 테스트/검사 제안 | 무엇을 검사하는가 |
|---|---|
| `tools/msw/tests/ui/operator_workspace_navigation_regression.py` | PageHost 전환, 히스토리 복원, 지원 문의 deep-link, root 소유권 |
| `tools/msw/tests/ui/operator_data_grid_regression.py` | 실제 열/행, 고정 열과 스크롤 동기, 긴 이름/큰 수, 재활용 행 타깃 |
| `tools/msw/tests/ui/operator_request_lifecycle_regression.py` | 방문 종료 후 늦은 결과, 다른 계정 응답, timeout·재진입 |
| `tools/msw/tests/storage/operator_directory_snapshot_regression.py` | 스캔→정렬→페이지 누락/중복, 범위 필터, 미확인/일부 실패 |
| `tools/msw/tests/storage/operator_action_contract_regression.py` | 실제 UI가 생성한 action ID, preview expiry/변경 영향, 권한/플래그 |
| `tools/msw/tests/storage/operator_restore_receipt_regression.py` | 원 효과 receipt 없는 복원 거절, 중복/충돌/reset epoch/실패 경계 |
| 기존 compensation contract 보강 | 실제 UI preview→commit→frozen payload→상태조회와 사유·대상 연결 |
| `tools/msw/tests/tooling/operator_ui_coverage.test.cjs` | 기능 카탈로그→RPC→rate-limit→버튼→결과→검증 목록 연결 |
| 기존 builder test 개편 | 새 root/page 구조, 활성 부모, 바인딩·locale·idempotence |

이 이름들은 아직 생성되지 않은 제안이다. 테스트에서는 가능한 한 실제 원문 메서드·응답을 사용하고, 서버가 하지 않는 성공을 UI stub으로 만들어 통과시키지 않는다.

### 15.3 구체적 인수 시나리오

| ID | 시나리오 | 통과 조건 |
|---|---|---|
| OPS-U01 | 운영 관리 첫 진입 | 콘솔/좌우 폼이 아니라 전폭 계정 표와 명확한 로딩 상태 |
| OPS-U02 | 계정 행 클릭 | 올바른 ProfileCode의 전체 본문 상세, 원 목록은 숨김 |
| OPS-U03 | 대원/교관/장비/재화/시설 전환 | 분류별 실제 표. 원시 JSON이 기본 화면에 없음 |
| OPS-U04 | 목록 복귀 | 필터/정렬/페이지/선택 행 anchor/열 구성 복원 |
| OPS-U05 | 문의에서 계정 상세 열기/복귀 | 문의의 정확한 계정으로 직접 이동, 선택 티켓 복원 |
| OPS-U06 | 1280×720·1920×1080 및 넓거나 좁은 비율 | 제목/버튼/필수 설명/스크롤바 잘림 없음, 안전 영역 준수 |
| OPS-U07 | 긴 한국어 이름/긴 instance ID/큰 정수 | 행 어긋남 없음, 숫자 오른쪽 정렬, 전체 값 확인 가능 |
| OPS-U08 | 실제 0과 정보 누락/읽기 실패 | 서로 다른 표시, 미확인을 0/오프라인으로 바꾸지 않음 |
| OPS-U09 | 계정코드/원정대명 검색 | 명령 접두어 없이 검색. 의도한 검색 모드 명시 |
| OPS-U10 | 필터 gte/lte/between/exists/isMissing | 서버 전체 범위에 적용, 잘못된 입력은 해당 필드에 오류 |
| OPS-U11 | 25/26/51/101개 등 페이지 경계 데이터 | 같은 고정 snapshot에서 중복/누락 없는 페이지 |
| OPS-U12 | 스캔 중 정렬/완료 전환 | 임시 행을 최종 정렬 cursor에 섞지 않음 |
| OPS-U13 | 전체 열거 중 일부 읽기 실패 | ‘전체 정확 완료’ 오표시 없음, 실패 범위와 재조회 안내 |
| OPS-U14 | 상세 20/21/25/26개 이상 컬렉션 | 기존 20개 샘플로 잘리지 않고 끝까지 접근 가능 |
| OPS-U15 | 계정 A 요청 후 B로 이동, A 늦은 응답 | B 화면/초안/선택을 A가 덮어쓰지 않음 |
| OPS-U16 | 실제 UI에서 회수 작성·preview·commit | 생성된 clientActionId가 실제 서버 validator 통과 |
| OPS-U17 | 더블클릭·응답 중복·타임아웃 | 한 번의 효과, 같은 operation/receipt로 확인 |
| OPS-U18 | 회수 preview 후 대상 상태 변경 | 승인하지 않은 장착 해제/탐험 종료를 새로 실행하지 않음 |
| OPS-U19 | 장착/잠금/탐험 중 장비 회수 | 실제 부가 영향이 검토/처리/receipt/감사에 일치 |
| OPS-U20 | 단순 메소/소모품 회수 | 존재하지 않는 탐험 종료 경고를 표시하지 않음 |
| OPS-U21 | 현재 서버에 대상 없음 | WAITING_TARGET 등 실제 상태, 완료 오표시 없음 |
| OPS-U22 | 실행 전 취소/실행 중 취소 | 서버 허용 상태만 취소, 불확실한 결과를 취소 완료로 표시하지 않음 |
| OPS-U23 | 자산 반영 성공·감사 결과 지연 | 반영 확인+감사 대기 표시, 재회수 유도 없음 |
| OPS-U24 | 원 회수 미실행/실패 후 복원 요청 | 원 효과 receipt 없으면 자산을 추가하지 않음 |
| OPS-U25 | 같은 회수의 복원 반복/다른 requestId | 중복 자산 증가 없음, 원 correction 연결 유지 |
| OPS-U26 | 복원된 장비/탐험 상태 설명 | 자산 복원 범위만 표시, 탐험·장착 복구를 거짓으로 약속하지 않음 |
| OPS-U27 | 개인 보상 계정 선택 | 서버 ProfileCode→UserId 검증, 다른 계정 발송 금지 |
| OPS-U28 | 보상 검토 후 템플릿 변경 | 승인된 frozen payload 또는 명시적 재검토, 조용한 보상 변경 없음 |
| OPS-U29 | 같은 deliveryId 중복/다른 보상 충돌 | 동일 발송 조회 또는 충돌, 중복 우편 없음 |
| OPS-U30 | 보상 대기열/우편함/수령 상태 | QUEUED/DELIVERED/CLAIMED를 구분 |
| OPS-U31 | 운영자 요청 원장 저장 실패 | 회수/보상 효과를 먼저 실행하지 않음 |
| OPS-U32 | 감사 대상+기간+상태 필터 | INTENT/RESULT 분리 때문에 작업이 사라지지 않음 |
| OPS-U33 | 권한 없음/플래그 OFF/지원 안 됨 | 이유를 구분하고 서버도 재검사 |
| OPS-U34 | 이벤트/공지/플래그/전체 우편 저장 | 콘솔 없이 작성→검토→결과. 기존 권한·감사 유지 |
| OPS-U35 | 예약 revision 충돌 | 다른 운영자 변경을 조용히 덮어쓰지 않음 |
| OPS-U36 | 고정 대상 보상 20/21명 및 UNKNOWN | 기존 한도와 대상 고정, UNKNOWN 재지급 금지 |
| OPS-U37 | 사건 해결/경제 제한/역할 변경 | 실제 지원 정책·기간·권한·감사와 동일, 플랫폼 제재로 오표시 없음 |
| OPS-U38 | 내보내기 미설정/부분 실패/분할/이어받기 | 완료/범위/파일 전달 확인이 실제 증거와 일치 |
| OPS-U39 | 일반 이용자·읽기 운영자·변경 운영자·감사자·제작자 | 권한별 메뉴/행동 차이, 클라이언트만으로 권한 우회 불가 |
| OPS-U40 | 게시 빌드에서 테스트 도구 | Maker-only 서버 거절 유지, 일반 운영 메뉴를 오염시키지 않음 |
| OPS-U41 | 화면 종료 후 늦은 preview/result/audit 응답 | 이전 방문의 화면·팝업을 다시 열지 않음 |
| OPS-U42 | 빌더 2회 실행/구 patch 호출 | byte-idempotence 또는 명시적 정규화 일치, 옛 좌우 폼/문자열 표 재생성 없음 |
| OPS-U43 | 문의 첨부·기존 외부 분석기 회귀 | 기존 수집·전송·파일 형식·사건 HTML 동작 보존 |
| OPS-U44 | 카탈로그 새 명령/RPC 추가 | 일반 화면 또는 명시적 고급 분류/검증이 없으면 coverage 검사 실패 |

### 15.4 Maker 검증 기록

실제 `Navigate`의 등록된 경로로 진입한다. 콘솔에서 view의 `.Open()`만 호출해 보여 준 화면을 정상 navigation 검증으로 인정하지 않는다. `DE-UI TRANSITION_DONE`, 현재 screen/root 소유권, 업무 페이지 ready 로그를 함께 확인한다.

실제 지원 도구가 허용하는 방식으로 바인딩된 버튼 handler를 확인하고 실행한다. 추정 마우스 좌표로 다른 버튼을 눌러 검증하지 않는다. 화면 캡처에는 환경, 해상도, page ID, 검사 ID와 실제 결과를 연결한다.

읽기 전용 화면의 Maker 검증과 파괴적 회수/보상 테스트는 분리한다. 운영 실계정에 시험 회수·시험 보상을 보내지 않는다. 서버 효과/감사 확인은 전용 테스트 계정에서 승인된 절차로 진행한다.

---

## 16. 최종 완료 기준과 금지되는 ‘완료’ 보고

아래 조건을 모두 충족해야 전면 리뉴얼 완료다.

1. 운영 관리 기본 진입이 전폭 실제 계정 표이며, 구 좌측 목록/공용 우측 편집폼/문자열 보조 표가 일반 경로에 남지 않는다.
2. 목록→계정→분류→자산 상세→회수/보상/복원 검토→결과→이력을 버튼으로 이동한다. 정상 업무에 콘솔·JSON·ID 암기가 필요 없다.
3. 서버에 이미 존재하는 일반 운영 기능이 기능 연결 지도에서 빠지지 않고, 숨김/차단에는 정확한 이유가 있다.
4. 표의 데이터 범위·정렬·페이지·미확인·저장 시점이 실제 서버 계약과 일치한다.
5. 요청 중복·화면 전환·늦은 응답·snapshot 만료·권한 변경에서 잘못된 계정 표시/변경이 발생하지 않는다.
6. 회수/보상/복원은 실제 효과와 운영자 DB 감사기록을 확인할 수 있다. 조회 완료나 대기열 등록을 자산 지급 완료로 부르지 않는다.
7. 장착 장비 회수의 실제 부가 효과를 검토 단계에서 알고 승인하며, 복원은 확정 회수의 자산만 idempotent하게 처리한다.
8. 버튼/글자/표/오류/설명/레이아웃이 공통 규칙을 따르고 실제 화면에서 잘림 없이 읽힌다.
9. 문의/외부 사건 분석기, 게임 화면 진입/복귀, 기존 서버 권한·저장 경계를 깨뜨리지 않는다.
10. 빌더·자동 회귀·실제 Maker 업무 흐름의 증거를 구분해 제출한다. 미실행 항목은 미실행이라고 적는다.

**불합격 예:** ‘서버 RPC를 만들었으므로 회수 완료’, ‘표처럼 정렬한 텍스트이므로 엑셀 UI 완료’, ‘필터 버튼은 있으나 현재 25행만 필터링’, ‘사용자가 마지막에 콘솔 명령을 실행해야 함’, ‘회수 결과가 불확실하니 다시 누르도록 안내’, ‘샘플 화면만 정상이고 실제 account/detail response는 JSON으로 출력’.

---

## 17. 구현 에이전트에게 전달할 실행 지시

> 이 문서를 운영관리 UI 리뉴얼의 구현 기준으로 사용한다. 먼저 최신 AGENTS·Foundation/UI builder protocol과 현재 Git diff를 확인한다. 기존 운영자 관리 기능을 새로 발명하지 말고, 본 문서의 기능 연결 지도와 실제 서버 코드를 대조해 재사용한다. 제품 구현은 사용자가 별도로 승인한 세션에서 수행한다.
>
> 우선순위는 전폭 계정 표와 계정 상세의 실제 데이터 연결, 그 다음 회수·개인 보상·안전한 복원·이력, 그 다음 나머지 운영 화면이다. 일반 흐름에 CLI/JSON을 남긴 상태로 완료 보고하지 않는다. 서버와 UI 사이의 actionId, snapshot, 수량, 상태, 감사 계약도 함께 검증한다.
>
> `.ui`는 승인된 빌더로만 변경하고, 단일 기준 빌더와 자동 바인딩을 유지한다. 코디네이터·history·request session·recycler·theme 등 기존 구조를 재사용한다. 새로운 범용 UI 프레임워크·플랫폼 세션 관리·외부 쓰기 서버를 도입하지 않는다.
>
> 변경 전후의 정확한 파일, 실행한 테스트 명령/exit, 실제 Maker 화면/버튼 흐름, 서버 효과와 운영자 DB 감사 원장 확인 결과를 보고한다. 검증하지 않은 기능은 미검증, 서버만 있는 기능은 UI 미완료, 권한/기능 OFF는 사유 있는 비활성으로 구분한다. 다른 세션의 dirty 변경을 덮어쓰거나 임의 Git commit을 하지 않는다.

---

## 부록 A. 주요 소스 근거 색인

줄 번호는 조사 당시 작업 트리 기준이다. 아래는 기능 사실 확인용이며 새로운 설계 API는 포함하지 않는다.

| 코드/문서 | 핵심 근거 |
|---|---|
| `RootDesk/MyDesk/Operator/UI/OperationsAdminUILogic.mlua:194–222,377–445,458–478,498–512` | 버튼→콘솔, 숨은 입력 명령, preview 확인 흐름, 세션 초기화 |
| `RootDesk/MyDesk/Operator/UI/OperatorPlayerManagementUILogic.mlua:36–98,108–179,223–343` | typed 요청, 문자열 표, 첫 행 자동 선택, JSON 상세, 원시 상태 출력 |
| `tools/msw/builders/patch_operator_player_table_ui.cjs:3–25` | 두 Text 엔티티 및 disabled PlayerScroll 부모, property 바인딩 |
| `tools/msw/builders/patch_operations_admin_ui.cjs:23–70` | 좌/우 고정 폼·7개 필드·팝업·후속 shell 적용 |
| `tools/msw/builders/lib/support_screen_shells.cjs:37–67` | 현재 운영 L-shell 재사용, 중복 상단 요소·본문 축소 |
| `RootDesk/MyDesk/Operator/Application/OperatorPlayerDirectoryLogic.mlua:15–104,154–275` | 필드/비교/공개행/coverage/스캔/정렬/페이지 계약 |
| `RootDesk/MyDesk/Operator/Application/OperatorPlayerDetailLogic.mlua:7–54` | 분류·actor/target snapshot·120초·section paging |
| `RootDesk/MyDesk/Operator/Domain/OperatorAccountReadAdapterLogic.mlua:5–24,39–64,77–161` | persisted-only, collection paging, summary/section projection |
| `RootDesk/MyDesk/Operator/Catalog/OperatorAccountFieldCatalogLogic.mlua:17–38,52–102` | page25/max50/filter10/assets20/preview120초, ID/수량/자산 정책 |
| `RootDesk/MyDesk/Operator/Application/OperatorOperationLogic.mlua:49–79,114–162,174–284,288–425` | preview/commit/UoW/receipt/status/cancel/restore/audit |
| `RootDesk/MyDesk/Operator/Domain/OperatorAssetMutationLogic.mlua:53–96,116–219` | 회수 수량/장착·잠금 snapshot, 탐험/jobs 영향, 실제 적용 |
| `RootDesk/MyDesk/Operator/Storage/OperatorAccountAuditStorageLogic.mlua:7–73,77–146` | actor UserDataStorage 원장, 상세 원본과 제한된 List projection |
| `RootDesk/MyDesk/Operator/Application/OperatorCompensationMailLogic.mlua:5–11,25–42,79–175,179–234` | frozen 보상, 권한/대상, deliveryId, 감사/배달/수령 상태 |
| `RootDesk/MyDesk/Operator/Application/OperatorBulkMailLogic.mlua:31–106` | ProfileCode 해결, 20명, revision/실행/상태/재시도 제한 |
| `RootDesk/MyDesk/Operator/Application/OperatorCommandLogic.mlua:118–153,186–193,197–297,299–330` | 기존 handler, 권한·명령 감사, admin snapshot, 실제 역할 |
| `RootDesk/MyDesk/Data/Catalogs/CommandDefinitionData.csv:1–23` | 22개 명령·실행 범위·capability·Maker-only |
| `RootDesk/MyDesk/Data/Catalogs/OperationalFlagData.csv:1–18` | 현재 기본값/플래그 목록. 실효값과 동일하다고 간주하지 않음 |
| `RootDesk/MyDesk/Shared/Networking/GameRequestBridgeOperatorLogic.mlua:83–156` | 계정 관련 typed bridge와 actionId 전달 |
| `RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFeatureLogic.mlua:213–296` | 현재 8개 계정 관련 Request 진입 |
| `RootDesk/MyDesk/Shared/Networking/GameRequestBridgeGeneralMailLogic.mlua:10–20` | 사용자 mailbox 조회에는 배달 갱신이 포함됨 |
| `RootDesk/MyDesk/Operator/Application/OperatorCaseManagementLogic.mlua:27–83` | 사건의 읽기/쓰기 권한·revision·해결 조건 |
| `RootDesk/MyDesk/Operator/Application/OperatorRestrictionLogic.mlua:28–85` | 신규 경제 작업 제한, 범위/기간/사유, 플랫폼 계정 무관 |
| `RootDesk/MyDesk/Operator/Application/OperatorDataExplorerLogic.mlua:148–205` | 기존 단일 계정/분할 export. 별도 조사자 원문 열람 결과 포함 |
| `RootDesk/MyDesk/Support/UI/SupportInquiryUILogic.mlua:61–104,255–405` | 문의함 이벤트와 supportProfile deep-link, 기존 본문/내보내기 |
| `RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenRequestSessionLogic.mlua:5–63` | 방문별 요청 추적/timeout/Accept/Close |
| `RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenHistoryLogic.mlua:26–57,72–143` | 기존 페이지 캡처·등록된 뒤로가기·복원 완료 흐름 |
| `RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenHistoryStateLogic.mlua:14–143` | 현재 캡처/복원에 운영 상세 상태가 없음 |
| `RootDesk/MyDesk/Shared/UIShell/Widgets/RecycleScrollView.mlua:170–200` | 현재 SetTotalCount/ScrollToIndex 재사용 근거 |
| `.agents/skills/msw-ui-system/SKILL.md:40–74` | builder/binding/lint/preview/Maker, raw UI 금지, 88×88 터치 규칙 |
| `tools/msw/builders/lib/project_ui_builder.cjs:3–16` | 공식 UIBuilder+nine-slice wrapper |
| `tools/msw/tests/tooling/operations_admin_builder.test.cjs:19–34,46–99` | 격리 빌더 검사와 구 구조/ID/idempotence 기준 |
| `Docs/Operations/MSW_Responsibility_Boundary.md` | 플랫폼/프로젝트 책임 경계 유지 |
| `Docs/Operations/Runtime_UI_Verification.md` | 실제 UI 진입·런타임 검증 시 따라야 할 프로젝트 절차 |
| `Docs/plan/DungeonExplorers_Operator_Player_Management_Plan_20260922.md` | 이전 관리 요구/감사/조회 범위. UI 구조와 최신 force/restore 정책은 현행 코드·이번 요구 우선 |

## 부록 B. 문서·기준 동기화

실제 구현 후 `Docs/Architecture_Guide.md`, `Docs/GDD_Appendices/16_UI_Implementation_Spec.md`, `Docs/Operations/LiveOps_Console.md`, `Docs/Operations/Account_Inspection.md` 및 해당 기능 GDD에 새 진입 경로와 권한·상태·운영 절차를 반영한다. 아직 구현하지 않은 기능을 현재 구현 사실처럼 문서에 적지 않는다.

디자인 참고 1차 자료:

- W3C, WCAG 2.2 Understanding Contrast (Minimum): `https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html`
- W3C, ARIA Authoring Practices Guide, Grid Pattern: `https://www.w3.org/WAI/ARIA/apg/patterns/grid/`

웹 UI 가이드는 대비/조작 설계 참고용이다. 네이티브 MSW UI의 컴포넌트 지원·접근성 지원을 대신 증명하지 않으며, 실제 엔진 지원은 공식 참조와 Maker에서 별도로 확인한다.

---

**이 계획에서 제품 코드 변경, 서버 상태 변경, 테스트 실행, Maker 검증, Git commit은 수행하지 않았다. 계획서와 소스 대조만 완료했다.**
