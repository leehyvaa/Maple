# DungeonExplorers 운영자 플레이어 관리 시스템 상세 구현 계획서

작성일: 2026-09-22 · 버전: 1.0 · 문서 성격: 구현 실행 계약 및 인수 기준

## 0. 목적과 적용 범위

운영 탭 안에 모든 플레이어를 관리하는 표를 만든다. 계정코드·유저명·원정대명·원정대 레벨·재화·시설 레벨을 검색하고 필터링하며, 행을 선택해 대원·교관·장비·아이템·진행 상태를 상세 조회한다. 재화와 아이템을 회수하거나 특정 플레이어에게 보상 우편을 발송할 때는 **행위를 수행한 운영자의 MSW 계정 DB에 상세 감사기록을 반드시 남긴다.**

단순한 DB 뷰어나 자유로운 JSON 수정기가 아니다. **조회용 표, 실제 계정 변경, 운영자별 감사 원장, 장애 복구를 구분한 운영 업무 시스템**이다.

본 문서는 프로젝트의 현재 소스를 읽어 작성한 계획이다. 게임 코드를 수정하거나 Maker·게시 월드 테스트를 실행한 결과 보고서가 아니다. 조사 시 HEAD는 `2413ee7c`였으며 워킹트리에 다른 작업의 미커밋 변경이 있었다. 본문의 파일·라인은 조사 당시 위치이며 구현 시작 전에 다시 확인한다. 순차적으로 읽은 소스를 동일 시점의 동결 스냅샷으로 간주하지 않는다.

### 0.1 반드시 제공할 기능

| 요구 | 완료 상태의 의미 |
|---|---|
| 모든 플레이어 목록 | 현재 접속자뿐 아니라 월드에 저장된 기존 계정도 탐색할 수 있다. 수집 누락·진행 중·읽기 실패를 숨기지 않는다. |
| 엑셀형 표 | 식별 열 고정, 가로 스크롤, 숫자 열, 열 선택, 정렬, 페이지 이동, 데이터 기준시각을 제공한다. |
| 검색 | 계정코드 정확 검색, 원정대명 검색, 확인 가능한 MSW 표시명 검색을 제공한다. |
| 필터 | 레벨·재화·시설·보유 수·계정 상태 등을 조합한다. 화면에 보이는 한 페이지만 필터링하지 않는다. |
| 대원·교관·아이템 전체 조회 | 첫 20개 샘플이 아니라 페이지를 끝까지 넘겨 전체를 확인할 수 있다. |
| 회수 | 허용된 재화·중첩 아이템·장비 인스턴스를 안전하게 제거한다. 대상·수량·상태를 실행 직전에 검증한다. |
| 개별 보상 | 한 명의 확정된 수신자에게 보상 명세가 고정된 우편을 발송한다. |
| 운영자 DB 감사 | 실행 의도, 실제 변경 전후, 대상과 사유, 우편 보상 명세 및 결과가 운영자 계정 저장소에 보존된다. |
| 장애 복구 | 저장 결과가 불명확하거나 감사 결과 기록이 지연돼도 같은 회수·지급을 중복 실행하지 않는다. |

### 0.2 최초 출시에서 제공하지 않을 기능

대원 삭제·레벨 임의 변경·시설 레벨 임의 변경·계정 전체 JSON 편집·플랫폼 결제 취소·자산을 다른 유저에게서 강제로 가져오기·선택 필터 전체에 일괄 회수는 포함하지 않는다. 대원과 교관, 시설은 조회 대상이다. 회수 대상은 별도로 허용한 자산뿐이다.

오프라인 계정은 즉시 원본을 덮어쓰지 않고 **감사기록이 있는 예약 명령**으로 처리한다. 다음 정상 로그인 처리 구간에서 실행하거나 조건이 달라졌다면 재검토 상태로 전환한다. 오프라인 즉시 수정은 현재 프로젝트의 접속·저장 책임 경계와 안전한 쓰기 경로를 별도로 확인한 뒤 도입할 추가 범위이다.

---

## 1. 현재 구현과 재사용 범위

### 1.1 기존 기능은 있으나 요청한 시스템 전체는 아니다

| 구성 | 현재 소스에서 확인한 사실 | 이번 작업 |
|---|---|---|
| `OperationsAdminUILogic` | 운영 UI에 ACCOUNT 탭이 있으나 계정코드로 한 계정을 조사하는 형태다. 전체계정 버튼은 `accounts list` 명령창으로 이동한다. [S01] | 실제 플레이어 표와 상세 패널을 추가하고 기존 조사 진입점을 유지한다. |
| `OperatorDataExplorerLogic` | 네이티브 UserDataStorage 목록을 순회한다. 한 응답에서 최대 5개 저장소를 확인하고 PlayerCore/Resources의 일부를 요약한다. [S02] | 전체계정 발견 경로를 재사용하고 빠른 표용 요약 저장소를 추가한다. |
| `OperatorAccountInspectionLogic` | 저장된 데이터만 조사하며 대원·장비 등의 컬렉션은 개수와 최대 20개 샘플을 제공한다. [S03] | 운영 상세용 페이지 API를 별도로 구현한다. 기존 결과를 전체 목록이라고 재표시하지 않는다. |
| `OperatorCommandLogic` | 허용 명령·권한을 검사하고 실행 전 COMMAND_ATTEMPT를 기록한다. 사전 감사 저장 실패 시 실행을 차단한다. [S04] | 이 원칙을 유지하면서 상세 작업 명세와 운영자 계정 DB 기록을 추가한다. |
| `OperatorAuditStorageLogic` | 공용 감사 저장소에 명령 결과를 기록한다. 일별 레코드 제한과 최근 기록 조회 제한이 있다. [S05] | 운영자별 영구 감사 원장을 신설한다. 기존 최근 감사 피드를 전체 이력으로 간주하지 않는다. |
| `PersonalMailDeliveryLogic` | 특정 UserId에 대한 영구 큐, 온라인 알림, 정상 로그인 인입, 계정 내부 원자 저장을 사용한다. [S06] | 개별 보상 작업 ID·고정된 보상 명세·운영자 감사 연계를 추가한다. |
| `OperatorBulkMailLogic` | 고정된 대상과 템플릿의 사전 검토, UNKNOWN 처리, 보존된 증거를 이용한 재조정이 있다. [S07] | 같은 감사 경계를 재사용하되 개별 우편을 우회 통로로 남기지 않는다. |
| `PlayerSaveCoordinatorComponent` | 계정 작업 직렬화, 필요한 도메인의 원자 저장, 불확실한 저장 후 추가 저장 차단이 있다. [S08] | 재구현하지 않는다. 운영 작업 영수증을 같은 계정 트랜잭션에 추가하는 좁은 확장만 한다. |
| `LiveOpsJournalStorageLogic` | 재화·중첩 아이템의 before/after/delta 원장이 계정 저장과 함께 커밋된다. 외부 수신 확인 후 원장이 삭제될 수 있다. [S09] | 그대로 유지한다. 별도 운영 영수증·운영자 원장의 대체물로 사용하지 않는다. |

### 1.2 지금 확인된 중요한 차이

**첫째, MSW에서 전체 계정 저장소를 열거할 수 없다는 가정은 틀리다.** 현재 프로젝트는 `GetUserDataStoragePagesAndWait()`를 이미 사용한다. 다만 저장소 목록이 곧바로 “원정대 레벨순으로 필터링된 완성된 플레이어 표”가 되는 것은 아니다. 계정 식별 검증과 필요한 값의 조회·색인이 추가로 필요하다. [S02][S10][S11]

**둘째, 기존 감사기록은 사용자가 요구한 운영자 계정 DB 원장과 다르다.** 공용 저장소에 운영자 ID를 필드로 적는 것만으로는 “운영자 계정의 MSW DB에 남긴다”는 요구를 충족하지 않는다. [S05][S10]

**셋째, 기존 개인 우편은 배달 큐에 templateId를 저장하고 실제 우편함으로 들어갈 때 템플릿 내용을 읽는다.** 따라서 발송 승인 당시와 배달 당시 사이에 템플릿이 바뀌는 경우를 이번 설계에서 제거해야 한다. 기존 일괄 발송 작업의 templateJson 보관만으로 배달 내용까지 고정되지는 않는다. [S06][S07][S12]

**넷째, 기존 원자 저장기에도 실제 변경 재화 원장이 있다.** 이를 버리고 새 저장기를 만드는 대신, 운영 작업의 대상·사유·장비 스냅샷·고정된 operationId를 담은 영수증을 기존 트랜잭션에 추가한다. 기존 `opsjournal`은 외부 아카이브 후 삭제될 수 있으므로 운영 영수증의 중복 방지 근거를 여기에만 맡기지 않는다. [S08][S09]

---

## 2. 설계 원칙과 보장 수준

### 2.1 조회와 쓰기의 권위를 분리한다

표에 표시되는 값은 **관리용 요약 데이터**다. 빠른 검색과 필터에 사용한다. 그 값만 보고 재화를 차감하지 않는다.

상세 패널은 저장 확정본 또는 현재 담당 서버의 직렬화된 계정 스냅샷을 표시한다. 두 종류를 화면에서 명확히 구분한다. 실제 회수는 현재 계정을 처리하는 정상 서버에서 최신 도메인 상태를 검사한 뒤 수행한다.

### 2.2 조회는 게임 상태를 바꾸지 않는다

목록을 열거나 대원·교관·시설을 보는 과정에서 로그인, 정산, 성장, 에너지 갱신, Hydrate, 스키마 저장 마이그레이션, Normalize의 원본 수정이 발생해서는 안 된다.

표시를 위한 계산은 복사본과 읽기 전용 어댑터에서 수행한다. 시간에 따라 계산한 에너지는 `계산 표시값`이고 DB의 저장 에너지와 구분한다. 조회 실패를 0으로 대체하지 않는다.

### 2.3 운영 권한은 화면이 아니라 서버에서 검사한다

탭 숨김·버튼 비활성화는 편의 장치다. 목록, 상세, 미리보기, 확정, 작업 상태, 감사기록, 내보내기 요청마다 인증된 호출자에 대해 해당 권한과 대상 범위를 검사한다. 권한 기본값은 거부다. [W01]

### 2.4 운영자 DB와 대상 DB의 교차 원자성을 가정하지 않는다

현재 네이티브 선언에서 UserDataStorage 트랜잭션은 한 저장소 객체의 여러 키를 저장하는 기능이다. 서로 다른 두 계정과 공용 큐를 한 번에 커밋하는 API로 확대 해석하지 않는다. [S11]

따라서 다음 조합으로 요구를 충족한다.

1. **운영자 계정 DB의 사전 감사기록 저장이 확인되기 전에는 변경하지 않는다.**
2. 실제 자산 변경과 대상 계정의 작업 영수증을 같은 트랜잭션으로 저장한다.
3. 대상 영수증을 근거로 운영자 계정 DB에 실행 결과를 확정한다.
4. 결과 기록이 지연되면 회수 재실행이 아니라 **감사 결과 동기화만** 재시도한다.

이 구조는 서로 다른 저장소에 쓰는 과정의 부분 성공을 다루기 위한 설계다. 업무 변경과 전달할 결과를 같은 저장 경계에 남기는 outbox 방식, 중복 전달에 안전한 소비가 그 근거다. [W04]

완료 성공은 `대상 계정 변경 확정 AND 운영자 결과 기록 확정`일 때만 표시한다. 영구적인 플랫폼 장애·월드 삭제·DB 소유자의 수동 삭제까지 막는다고 주장하지 않는다.

### 2.5 기존 MSW 책임 경계를 유지한다

`MSW_Responsibility_Boundary.md`를 우선 적용한다. 새 계정 세션 토큰, 영구 잠금, lease, TTL 소유권 갱신, 잠금 탈취, 서버 장애 판정, 리더 선출을 추가하지 않는다. `OperationInProgress`는 기존 업무 직렬화이며 접속 소유권 시스템이 아니다. 공용 운영 작업의 revision/CAS는 업무 상태 보호에만 사용한다. [S13]

---

## 3. 운영 화면 정보 구조

### 3.1 메뉴 구성

기존 운영 탭 안에 `플레이어 관리`를 기본 계정 화면으로 둔다. 기존 이벤트·공지·플래그·전체 우편 기능은 유지한다.

플레이어 관리에는 세 작업 영역이 있다.

- **플레이어 목록:** 검색·필터·표·열 설정.
- **플레이어 상세:** 선택한 계정의 전체 하위 데이터와 회수·개별 보상.
- **운영 이력:** 내 작업, 대상 계정 이력, 권한이 있는 전체 운영 이력, 처리 중 작업.

기존 고객지원 티켓에서 계정 조회로 이동하는 진입점은 새 상세 패널로 연결하되 사건 번호와 대상 계정코드를 유지한다.

### 3.2 표의 화면 구성

상단에는 검색 대상 선택, 검색어, 검색 버튼, 필터 추가, 조건 초기화, 열 설정, 목록 갱신을 둔다. 하단에는 현재 결과 범위, 검색 완료 여부, 다음 페이지, 기준시각을 둔다.

왼쪽 고정 열은 `계정코드 / MSW 표시명 / 원정대명 / 원정대 레벨`이다. 나머지는 가로로 스크롤한다. 기본 표시 열은 핵심 재화와 주요 시설만 선택하고 모든 관리 가능 열은 열 선택창에서 켤 수 있게 한다. 모든 열을 한 화면에 압축해 읽을 수 없게 만드는 방식은 사용하지 않는다.

각 셀은 숫자면 오른쪽 정렬, 텍스트면 왼쪽 정렬한다. 숫자는 구분기호로 표시하지만 원본 정수값으로 정렬·필터한다. 축약한 `1.2M`이 실제 변경 입력값이 되어서는 안 된다.

### 3.3 표시할 열 묶음

| 열 묶음 | 열 |
|---|---|
| 식별 | 계정코드, MSW 표시명, 원정대명, publicOwnerId의 제한된 표시, 프로필 설정 여부 |
| 성장 | 원정대 레벨, 현재 경험치, 다음 레벨 필요 경험치, 저장 데이터 버전 |
| 주요 재화 | 메소, 차원결정, 원정대토큰, 차원결정 조각, 에너지 저장값/계산값 구분 |
| 기타 자원 | 카탈로그에 정의된 티켓·광석·마나석·승급/성장 재료·각인 재료별 보유량 |
| 시설 | 스카우트 레벨, 치료소 레벨, 시설 포인트, 현재 저장된 기타 시설의 상태 |
| 보유 규모 | 활동 대원 수, 교관 수, 장비 인스턴스 수, 중첩 아이템 종류 수, 보유 수량 합계의 명확한 단위 |
| 진행 | 진행 중 탐험, 시설 작업, 리그 상태, 미수령 우편 수, 운영 조치 대기 여부 |
| 운영 품질 | 요약 갱신시각, 도메인별 갱신 버전, 데이터 누락/손상 경고, 확인된 제한 상태 |
| 선택 정보 | 신뢰할 수 있는 원본이 있을 때만 가입 시각·마지막 활동·접속 관측 상태 |

`접속 중`을 현재 인스턴스의 UserEntities만으로 전 세계 접속 상태라고 표시하지 않는다. 전체 접속 상태를 확인할 근거가 없으면 `현재 인스턴스에서 확인`, `마지막 관측`, `미확인`으로 구분한다. 표시명·가입일·최종접속이 저장돼 있지 않은 구계정은 추측하지 않는다.

### 3.4 클릭·선택·갱신 계약

행 클릭은 해당 행의 **고정된 ProfileCode**로 상세를 연다. 정렬 전의 행 번호나 RecycleScrollView 셀 번호를 계정 식별자로 사용하지 않는다.

다른 계정을 클릭한 뒤 늦게 도착한 이전 상세 응답은 `requestId + targetProfileCode + snapshotId/generation + 현재 탭`을 검사해 버린다. 회수 팝업은 선택 대상이 바뀌어도 내부 대상이 조용히 바뀌지 않는다. 다른 대상을 보려면 기존 팝업을 명시적으로 닫는다.

필터링·정렬·새로고침 시에도 현재 선택 계정은 별도 ID로 유지한다. 목록에서 사라진 경우 `현재 조건에 없는 계정`을 안내하고 상세를 임의의 다른 행으로 바꾸지 않는다.

---

## 4. 데이터 사전과 현재 저장 필드의 매핑

### 4.1 계정 식별자를 혼용하지 않는다

| 식별자 | 사용 |
|---|---|
| `ProfileCode` | 현재 프로젝트의 PlayerCore 소유자 확인 및 UserDataStorage 접근 키. 관리 화면의 계정코드 기본값. |
| MSW `UserId` | 현재 개인 우편 큐의 수신자 키 및 해당 사용자 엔티티 확인. |
| `publicOwnerId` | 프로젝트의 공개 소유자 식별자. 저장소 접근 키와 동일하지 않다. |
| 원정대명·MSW 표시명 | 사람이 확인하고 검색하는 값. 변경·중복이 가능하므로 쓰기 대상의 키로 사용하지 않는다. |

네이티브 API의 매개변수 이름이 userId라고 해서 현재 저장 키를 일괄 UserId로 바꾸지 않는다. 현재 코드는 `GetUserDataStorage(owner.PlayerComponent.ProfileCode)`를 사용한다. 개인 우편은 ProfileCode를 확인된 UserId로 해석한 뒤 큐에 넣는다. 해석 실패·불일치는 발송 금지다. 대소문자 정규화로 ProfileCode를 바꾸지 않는다. [S06][S07][S10][S11]

### 4.2 정확한 주요 필드

| 관리 항목 | 읽기 경로/해석 | 주의 |
|---|---|---|
| 계정코드 | `PlayerCore.ownerProfileCode` | 요청 저장소 키와 같은지 검사. |
| 원정대명 | `PlayerCore.expeditionName` | 미설정과 빈값을 정상 상태로 구분. |
| 원정대 레벨/경험치 | `PlayerCore.expeditionProgression.level/xp` | 기존 Progression의 읽기 전용 정책 사용. 구스키마 기본 해석은 별도 표시. |
| 메소 | `Resources.gold` | wallet.gold를 새로 만들지 않는다. |
| 차원결정 | `Resources.wallet.dimension_crystal` | 레거시 crystal·paidCrystal 필드와 섞지 않는다. |
| 원정대토큰 | `Resources.wallet.expedition_token` | 에너지와 다른 자원이다. |
| 차원결정 조각 | `Resources.wallet.dimension_crystal_fragment` | 차원결정과 다른 항목이다. |
| 에너지 | `Resources.energy.current` 등 | 저장값과 시간 경과 계산값 분리. 상한 초과 지급을 표시 단계에서 잘라내지 않는다. |
| 지갑 항목 | ResourceLedgerData의 `store=WALLET` | 표시는 카탈로그를 따라가고 쓰기는 별도 회수 허용 정책을 검사. |
| 중첩 재료 | `Inventory.stackables[itemId]` | ResourceLedgerData의 STACKABLE과 일치하는지 검사. |
| 장비 | `Inventory.items` 및 장착 연결 | templateId와 instanceId를 분리. 정확한 내부 스키마 어댑터를 확정한다. |
| 활동 대원 | `Characters.characters` | schemaVersion 등 메타데이터는 개수에서 제외. |
| 교관 | `PendingJobs.lifecycle.instructors` | 대원의 retired 플래그만으로 교관을 추정하지 않는다. |
| 교관 원본 기록 | `sourceCharacterId`와 은퇴 기록 연결 | 구형 기록 누락은 연결 실패로 표시. |
| 시설 | `PendingJobs.lifecycle.facilities` | scout/clinic은 현재 업그레이드 경로가 확인됨. academy 저장 필드를 곧바로 운영 중 콘텐츠로 판단하지 않는다. |
| 시설 포인트 | `PendingJobs.lifecycle.retirementContributions.totalPoints` | 진행 중 은퇴/시설 개편과 호환 확인. 지갑 재화로 임의 이관하지 않는다. |

근거: [S14][S15][S16][S17]. `PendingJobs.lifecycle`의 정확한 필드 결합은 구현 시 PendingJobComponent와 저장 샘플을 다시 대조한다.

### 4.3 카탈로그 기반 열 정의

새 `OperatorAccountFieldCatalog`는 다음을 정의한다.

`fieldId, displayLocaleKey, valueType, sourceDomain, readerId, filterOperators, sortable, defaultVisible, permission, nullPolicy, format, legacyState`.

`sourceDomain/readerId`는 서버에서 승인한 읽기 어댑터에 연결한다. 클라이언트가 JSON path를 보내 임의 DB 필드를 열람하는 인터페이스로 만들지 않는다.

회수 가능 여부는 별도의 `OperatorAssetPolicy`에서 `resourceId/assetKind, reclaimAllowed, maxPerOperation, requiredCapability, riskClass`로 관리한다. 새 카탈로그 행이 추가됐다는 이유만으로 운영자 회수 권한이 자동으로 생기지 않는다.

구버전·비활성·미등록 보유 항목은 표시에서 숨기지 않는다. `레거시/미등록 항목` 묶음으로 보이되 회수는 기본 금지하며 별도의 검증 어댑터가 생긴 뒤 허용한다.

---

## 5. 모든 계정의 발견과 요약 데이터 구성

### 5.1 기본 저장 구조

새로운 관리용 공용 저장소 `DE_OPERATOR_ACCOUNT_SUMMARY_V1`을 제안한다. 이 이름은 프로젝트에서 추가할 이름이지 MSW의 내장 서비스가 아니다.

계정별 한 개의 compact summary 문서를 저장한다. 최소 필드는 다음과 같다.

```text
kind, schemaVersion, worldId, environment
profileCode, verifiedUserId?, publicOwnerId?
expeditionName, observedUserDisplayName?
progression { level, xp }
resources { resourceId: exactInteger }
facilities { facilityId: level }, facilityPoints
counts { activeCharacters, instructors, equipmentInstances, stackableKinds }
stateFlags, sourceVersions, sourceResetEpoch
observedAtUtcMs, savedAtUtcMs, projectionRevision
coverage, errors, tombstone
```

표시 열을 요청에 맞춰 선택해 응답한다. summary에 있는 모든 항목을 매 페이지 클라이언트로 보내지 않는다.

### 5.2 과거 계정 수집

기존 `ReadAccountDirectoryPages`를 사용해 네이티브 저장소 목록을 순회한다. 각 후보에 대해 PlayerCore의 ownerProfileCode를 검증한다. 게임 계정으로 확인되지 않은 운영 전용·구형·비정상 저장소는 플레이어 계정으로 집계하지 않고 진단 목록으로 분리한다.

확인된 계정은 필요한 원본 도메인을 읽어 summary를 만든다. 기존 접속 계정만 등록하는 방식으로 끝내지 않는다. 오랫동안 접속하지 않은 계정도 수집 대상이다.

백필은 재개 가능한 업무로 기록한다. 진행 위치는 API가 재개 가능한 영구 토큰을 보장하지 않는다면 네이티브 cursor 객체를 직렬화하지 않는다. 재시작 시 다시 열거하고 이미 완료한 계정의 projection version을 이용해 중복 작업을 줄인다. 최초 전체 수집의 시작/종료시각과 발견·검증·실패 건수를 남긴다.

### 5.3 요약 갱신 시점

정상 계정 저장 성공 후, 표에 영향을 주는 값이 변한 경우 요약 갱신 필요를 표시한다. 메모리에 있는 검증된 논리 데이터로 생성하며 다시 13개 도메인을 읽지 않는다.

일반 변경은 계정별로 합쳐 제한된 주기로 갱신한다. 운영 조치가 성공한 계정은 해당 항목을 우선 갱신한다. 요약 저장 실패 때문에 이미 확정된 게임 거래를 롤백하거나 성공한 회수를 다시 실행하지 않는다.

재시작 후 놓친 변경은 로그인·상세 새로고침·주기적 제한 수집에서 복구한다. 무손실 실시간 전역 검색을 요구하는 경우에는 별도 durable projection 변경 기록이 필요하며 그 쓰기 비용을 예산에 반영해야 한다. 기본 버전은 **지연 가능한 관리용 요약**이다.

### 5.4 오래된 요약이 최신 값을 덮어쓰지 않게 한다

projection에 sourceResetEpoch와 실제 도메인별 dataVersion을 기록한다. 비동기 처리 순서만 믿고 무조건 Set하지 않는다.

이미 존재하는 summary는 현재 내용을 읽고 조건부 갱신한다. 모든 도메인의 버전이 서로 비교 가능하다고 가정하지 않는다. 서로 교차하는 버전 벡터가 관측되면 한 행을 무리하게 병합하지 않고 다시 읽는다. resetEpoch가 바뀐 경우는 새 계정 상태로 다시 만들고 오래된 결과를 거절한다.

최초 문서 생성의 경쟁은 별도 검증 항목이다. `SharedStorageLogic.SetOnce`라는 이름을 create-if-absent 보장으로 사용하지 않는다. 실제 내부는 SetAndWait이다. 미확인 초기화 원시기능을 추정해 도입하지 않는다. [S10]

### 5.5 전체성의 정확한 의미

네이티브 계정 열거와 요약 갱신이 하나의 전역 원자 스냅샷이라는 보장은 현재 확인되지 않았다. 따라서 `enumerationComplete`는 **해당 열거 패스가 끝났다는 뜻**이며, 같은 UTC 한 순간의 모든 계정 상태가 동시에 포착됐다는 뜻이 아니다.

목록에 다음 메타데이터를 표시한다.

`scanStartedAt`, `scanFinishedAt`, `discoveredStores`, `verifiedAccounts`, `summariesReady`, `readFailures`, `coverageState`, `oldestSourceTime`, `newestSourceTime`.

`완료`와 `실패 계정 없음`을 별도로 표시한다. 저장소 접근 오류가 난 계정을 계정 삭제나 빈 계정으로 처리하지 않는다.

---

## 6. 검색·필터·정렬의 실행 계약

### 6.1 검색 종류

| 종류 | 동작 |
|---|---|
| 계정코드 | 정확 일치 기본. 문자열을 그대로 검증해 조회하며, summary에 없어도 원본 확인 경로를 제공한다. |
| 원정대명 | 정확 일치·시작 문자·포함 검색을 제공한다. 표시 원문과 검색용 정규화 문자열을 구분한다. |
| MSW 유저명 | 확인된 표시명을 대상으로 검색한다. 표시명이 미확인인 계정 수와 이름 갱신 기준시각을 안내한다. |
| 통합 검색 | 계정코드 정확 일치를 우선하고 나머지 이름 검색 결과를 합친다. 중복은 ProfileCode로 제거한다. |

한글/영문 혼합, 공백, 대소문자 정책을 명시한다. Unicode NFC 지원이 네이티브에 확인되지 않으면 임의로 지원한다고 표시하지 않는다. 검증된 정규화 도우미를 사용하거나 원문 일치 의미로 제한하고 안내한다. 이름 중복은 허용하며 최종 조치는 반드시 계정코드로 확정한다.

### 6.2 필터

숫자에는 `=, !=, >=, <=, between`, 문자열에는 `equals, prefix, contains`, 상태에는 `in`, 누락 여부에는 `exists/isMissing`를 허용한다.

첫 버전은 조건 간 AND, 동일 조건의 선택값 간 OR를 지원한다. 임의 중첩 조건식이나 스크립트 표현식을 받지 않는다. 예시는 다음과 같다.

```text
원정대 레벨 10 이상
AND 차원결정 1,000 이상
AND 치료소 레벨 5 미만
AND 교관 수 0
```

```text
원정대명에 "새벽" 포함
AND 원정대토큰 100 미만
AND 운영 조치 상태가 "처리 대기" 또는 "재검토 필요"
```

시설 포인트 부족, 특정 재료 보유, 대원 수 범위 등의 조건도 같은 형식으로 추가한다. 알 수 없는 값은 0으로 비교하지 않는다. 기본 비교에서는 제외하되 `미확인 포함`을 명시적으로 선택할 수 있게 한다.

### 6.3 현재 페이지 필터링 금지

클라이언트가 받은 25개 행에서 조건에 맞는 계정만 보여주고 “전체 검색 결과”라고 표시하는 구현은 불합격이다.

색인된 조건이면 해당 후보를 조회한 뒤 나머지 조건을 서버에서 검증한다. 색인되지 않은 조합은 **관리 summary 전체를 대상으로 한 제한된 검색 작업**을 수행한다. 아직 전체를 검사하지 않았다면 `검색 진행 중 / 현재 확인된 일치 수`로 표시하고 정확한 총건수·전체 정렬을 주장하지 않는다.

### 6.4 기본 구현: 완료된 검색 결과 스냅샷

외부 DB를 필수로 만들지 않는 첫 버전은, 조회 범위의 summary를 나눠 읽고 검색 결과를 고정된 querySnapshot으로 구성한다. 작은 결과는 서버 캐시에, 상한을 넘는 결과는 명시적인 검색 업무의 페이지 저장소에 나눠 보관한다.

검색 완료 전의 발견순 목록은 임시 결과다. 전체 결과의 레벨 내림차순·다중 정렬은 범위 수집이 끝난 후 제공한다. 정렬의 마지막 tie-breaker는 ProfileCode다.

검색 결과는 수집 기간의 값을 고정한 것이며 현재 전체 계정에 대한 원자 스냅샷이 아니다. 검색 이후 자산이 바뀔 수 있다는 사실을 항상 표시한다.

### 6.5 네이티브 정렬 저장소의 활용 범위

SortableDataStorage의 정수 정렬/범위 조회는 일부 핵심 숫자 인덱스의 선택지다. 이를 문자열 포함 검색이나 임의 다중 열 SQL로 취급하지 않는다. 모든 재화·시설별 정렬 인덱스를 처음부터 만들면 평상시 저장 비용이 증가하므로 실제 자주 사용하는 조건부터 선택한다. [S11]

사용자 수와 질의량 증가로 native summary 검색이 예산에 맞지 않을 때만 별도의 읽기 전용 검색 저장소를 추가한다. 그 경우에도 회수·지급의 최종 권위는 MSW 대상 계정이며 외부 데이터베이스는 후보 검색만 담당한다.

### 6.6 query token

서버 token은 운영자, 권한 버전, 환경, queryHash, 선택 열, 정렬, snapshotId, 만료시각에 연결한다. token에 네이티브 저장소 객체나 임의 키 목록을 클라이언트가 조작할 수 있는 형태로 넣지 않는다.

다른 운영자의 token, 다른 필터의 다음 페이지 token, 만료 token은 거절한다. 검색 변경 후 늦게 도착한 페이지가 현재 표에 합쳐지지 않게 한다. 저장된 필터 프리셋은 조건만 저장하고 이후 적용 시 권한과 필드 허용 여부를 다시 검사한다.

---

## 7. 플레이어 상세 조회

### 7.1 상세 탭

| 탭 | 포함 정보 |
|---|---|
| 요약 | 식별, 원정대 성장, 주요 재화, 시설, 데이터 상태, 진행 중 작업, 최근 운영 조치 |
| 대원 | characterId, 이름, 직업, 레벨, 경험치, 승급, 고유/장착 스킬, 장비 연결, 부상·훈련·탐험 상태, 원본 기록 |
| 교관 | instructorId, sourceCharacterId, 표시명, 전승 스킬, 배치, 교관 메타데이터, 은퇴 전 기록 연결 |
| 장비 | instanceId, templateId, 이름, 등급, 강화/각인/옵션, 장착자, 잠금, 사용/거래 중 상태 |
| 재화·소모품 | 모든 승인된 resourceId의 저장 위치, 수량, 카탈로그 상태, 회수 가능 여부 |
| 시설·작업 | 시설별 저장 레벨, 시설 포인트, 스카우트/치료/훈련/은퇴 작업, 완료 예정시각, 잠금 관계 |
| 탐험·리그 | ActiveRun, PendingJobs, RunHistory, League의 읽기 전용 상태 |
| 우편 | 운영 발송/일반/시장 정산 우편의 구분, 첨부, 발송·배달·수령·만료·취소 상태 |
| 운영 이력 | 해당 대상 계정과 연결된 operationId, 운영자, 사유, 변경 전후, 기록 확정 여부 |
| 진단 | 허용된 도메인의 schemaVersion/dataVersion/바이트 수/코덱, 실패 원인. 별도 권한에서만 원문 확인 |

현재 시스템에서 제공하지 않는 기록은 `원본 없음`으로 표시한다. 오래된 이력이 보관 한도로 삭제됐다는 이유로 “한 번도 없었다”고 결론내리지 않는다.

### 7.2 전체 컬렉션 페이지

컬렉션마다 `totalKnownCount, returnedCount, nextCursor, enumerationComplete`를 반환한다. 대원·교관·장비 21개 이상 계정을 필수 회귀로 삼아 기존 샘플링 제한이 남지 않았는지 검사한다.

meta key와 실제 객체를 구분한다. 목록을 페이지 단위로 로드하더라도 특정 장비의 회수 권한·장착 관계는 서버에서 전체 관련 도메인을 검사한다. 보이지 않는 다음 페이지에 참조가 있을 수 있다.

### 7.3 데이터 기준

`PERSISTED_PER_DOMAIN`: DB에서 읽은 저장값. 도메인별 버전·관측시각을 표시한다. BatchGet이라는 이유만으로 전 도메인 원자 스냅샷이라고 명명하지 않는다.

`LIVE_SERIALIZED`: 정상 담당 서버가 계정 작업 경계에서 복사한 현재 논리 상태. 아직 저장되지 않은 자연 변화가 포함될 수 있으므로 저장 확정본과 구분한다.

상세 탭들을 같은 snapshotId에서 페이지로 제공한다. 최신화를 누르면 새 snapshotId를 만든다. 다른 시점의 대원 목록과 장비 연결을 조합해 “정합성이 깨졌다”고 오판하지 않는다.

---

## 8. 권한·보안·실수 방지

### 8.1 권한 분리안

| 권한 | 허용 |
|---|---|
| 기존 `ACCOUNT_READ` | 플레이어 목록·정형 상세 |
| `ACCOUNT_RAW_READ` 신규 | 허용된 원본 진단 데이터 |
| `ASSET_RECLAIM_CURRENCY` 신규 | 허용된 재화 회수 |
| `ASSET_RECLAIM_ITEM` 신규 | 중첩 아이템·비장착 장비 회수 |
| `ASSET_RECLAIM_EQUIPPED` 신규 | 안전 상태에서 장착 해제를 동반한 회수 |
| 기존 `GENERAL_MAIL_WRITE` + 개별 보상 정책 | 특정 플레이어에게 보상 우편 |
| `OPERATOR_AUDIT_SELF_READ` 신규 | 자신의 운영 원장 |
| `OPERATOR_AUDIT_ALL_READ` 신규 | 허용된 전체 운영자 원장 |
| `ACCOUNT_EXPORT` 신규 | 명시적으로 승인된 범위 내보내기 |
| `OPERATOR_HIGH_RISK_APPROVE` 선택 | 고위험 작업의 별도 승인 |

기존 READ 역할, 제작자 읽기 fallback, OPERATIONS 역할에 새 회수 권한을 자동 추가하지 않는다. 역할 설정을 명시적으로 갱신한다. 실시간 권한을 읽을 수 없거나 stale인 경우 새 변경을 거절한다. 이미 실행된 작업의 기록 복구는 권한 철회로 중단하지 않으며, 기록 복구 권한을 새 자산 변경으로 확대하지 않는다. [S04][S18][W01]

### 8.2 서버 입력 규칙

actorUserId/actorProfileCode는 클라이언트 값으로 확정하지 않는다. 인증된 bridge에서 해석한다. 클라이언트의 targetName, 보유량, equipment snapshot, reward JSON을 사실로 신뢰하지 않는다.

사유는 공백만으로 통과할 수 없고 길이 제한을 둔다. 사건 번호는 기존 운영 케이스가 있으면 연결한다. 사유 텍스트는 로그 제어문자·줄바꿈·렌더링 태그 주입을 방지하되 원문 의미는 보존한다. 로그에 인증 토큰·저장소 자격증명·원시 결제 비밀값을 넣지 않는다. [W02]

### 8.3 최종 확인

확인창에는 대상 원정대명과 계정코드, 항목별 이름/ID, 수량, 현재 값과 변경 후 값, 장착 해제 영향, 사유, 보상 명세를 보여준다.

서버가 만든 plan을 승인해야 하며 미리보기 이후 대상·수량·항목이 바뀌면 승인이 무효가 된다. 상세 팝업의 시각적 확인과 서버의 plan 검증을 연결한다. [W03]

고위험 재화, 자기 계정 보상, 다른 운영자 계정 대상 작업에는 추가 확인을 적용한다. 여러 운영자가 실제로 구성돼 있을 때만 두 사람 승인을 도입한다. 존재하지 않는 두 번째 승인자를 전제로 시스템을 막지 않는다. 초기 버전의 자기 계정 보상은 기본 금지로 두고 테스트 환경만 별도 정책을 사용한다.

---

## 9. 운영자 계정 DB 감사 원장

### 9.1 저장 위치

**필수 원본은 실행한 운영자 계정의 UserDataStorage다.** 현재 프로젝트의 계정 키 계약을 따라, 서버에서 확인한 actorProfileCode로 접근한다.

```text
UserDataStorage(verifiedActorProfileCode)
  opsadm:v1:<operationId>:INTENT
  opsadm:v1:<operationId>:EXECUTION_PREPARED:<executionPlanId>
  opsadm:v1:<operationId>:RESULT:<effectId>
```

위 키는 새 설계안이다. 기존 PlayerCore/Resources 등 게임 진행 도메인 안에 커지는 로그 배열을 넣지 않는다. 운영자 자신의 게임 플레이 저장이 감사키를 덮어쓰지 않도록 네임스페이스를 분리한다.

공용 `DE_OPERATOR_OPERATIONS_V1`은 작업의 발견·대상 연결·처리상태를 위한 업무 문서다. 필요 시 전체 운영 이력의 검색용 색인을 둔다. **공용 문서나 색인이 있어도 운영자 UserDataStorage 원본을 생략할 수 없다.**

대상 계정에는 `opsreceipt:v1:<operationId>:<effectKind>` 등의 검증된 고정키 영수증을 둔다. 영수증은 변경 확정 증거이자 감사 결과 전달용 outbox다. 영수증을 확인한 뒤 운영자 결과 기록을 생성한다.

### 9.2 이벤트 레코드 필수 필드

| 범주 | 필수 내용 |
|---|---|
| 형식 | kind, schemaVersion, eventId, operationId, effectId, phase |
| 실행자 | 인증된 actorUserId, actorProfileCode, 당시 표시명, capability, 권한 확인 시각 |
| 대상 | targetProfileCode, verifiedTargetUserId, publicOwnerId, 당시 원정대명 |
| 환경 | worldId, MAKER/PUBLISHED, 서버 관측 정보, serverBuild/catalogVersion |
| 시각 | 요청·승인·실행·기록 확정의 UTC 시각; UI에서 KST 변환 |
| 사유 | reasonCode, reasonText, caseId 또는 내부 조사 번호 |
| 승인 | previewId, executionPlanId, 승인한 명세의 canonical representation/digest, 승인자 |
| 재화·중첩 아이템 | resourceId, 저장 도메인, requestedQuantity, actualQuantity, before, after, delta |
| 장비 | instanceId, templateId, 정확한 회수 전 객체, 장착·잠금 관계, 정리된 참조 |
| 우편 | deliveryId, mailId, 고정된 제목·본문·첨부 명세, 수신자, 배달/만료 정책, 수령 상태 |
| 확정 근거 | targetReceiptKey, targetCommitReference, 대상 도메인 버전 전후, resetEpoch |
| 결과 | operationState, effectState, auditState, errorCode, unknown/deferred 사유 |
| 연결 | 원래 작업 ID, 보정 작업 ID, 취소·복구 작업 ID |

분쟁 조사에 필요한 `누가·언제·어디서·무엇을·누구에게·어떤 결과로`를 구조화한다. 비밀정보와 과도한 개인정보는 포함하지 않는다. [W02]

### 9.3 감사기록의 내용 예시

아래는 형식 설명용 가상 예시다. 실제 계정이나 실행 결과가 아니다.

```json
{
  "kind": "DE_OPERATOR_AUDIT",
  "schemaVersion": 1,
  "operationId": "server-generated-operation-id",
  "phase": "RESULT",
  "actor": {"profileCode": "ACTOR_CODE", "userId": "VERIFIED_ACTOR_ID"},
  "target": {"profileCode": "TARGET_CODE", "expeditionName": "예시 원정대"},
  "action": "RECLAIM_ASSETS",
  "reason": {"code": "DUPLICATE_REWARD", "text": "중복 지급분 회수", "caseId": "CASE_ID"},
  "changes": [
    {"kind": "COUNTED_RESOURCE", "id": "dimension_crystal", "before": "1500", "requested": "200", "actual": "200", "after": "1300"}
  ],
  "effectState": "COMMITTED",
  "targetReceiptKey": "opsreceipt:v1:server-generated-operation-id:RECLAIM",
  "auditState": "RESULT_COMMITTED"
}
```

정수의 wire 표현은 프로젝트에서 지원하는 범위를 정확히 왕복하도록 확정한다. 예시처럼 10진 문자열을 쓰면 UI의 부동소수점 변환이나 축약 표시로 수량이 손실되는 것을 피할 수 있다. 서버에서는 기존 재화 타입과 검증 범위를 사용한다.

### 9.4 수정·삭제·보관

감사 원본은 애플리케이션에서 append-only로 취급한다. 잘못된 작업을 정정할 때 과거 기록을 고치지 않고 새로운 보정 이벤트를 연결한다. 일반 운영 UI에는 감사 삭제·수정 기능을 만들지 않는다.

최초 버전에서는 회수·보상 감사 원본과 중복 방지 최소 영수증을 자동 삭제하지 않는다. 조회의 최근 7일 제한을 보관기간으로 사용하지 않는다. 장기 용량 관리가 필요하면 보관정책을 별도로 승인하고, **운영자 계정 DB의 기록 보존 요구**를 변경하지 않는 범위에서 날짜별 키와 페이지로 관리한다.

일반 게임 초기화는 감사 네임스페이스를 보존해야 한다. `DeleteUserDataStorage`와 같은 계정 저장소 전체 삭제는 감사도 없앨 수 있으므로 기존 초기화·탈퇴·운영 정리 경로를 출시 전에 점검한다. 플랫폼 소유자 권한의 수동 삭제까지 막는 물리적 WORM 저장소라고 주장하지 않는다. 선택적 외부 백업·해시 대조는 보강책이지 MSW 기록의 대체가 아니다.

### 9.5 감사 조회

자신의 기록은 자신의 DB에서 조회한다. 다른 운영자의 기록은 별도 권한으로만 조회한다. 검색 조건은 기간, 실행자, 대상 계정, 작업 종류, 자산 ID, 상태, 사건 번호, operationId다.

날짜 태그를 사용하는 경우 태그를 하나의 명확한 파티션 규칙으로 정의한다. MSW의 단일 tag를 다중 SQL 색인처럼 가정하지 않는다. KST 기간 검색은 UTC 범위로 변환하고 경계에 걸친 날짜/월 파티션을 모두 읽는다. 페이지를 끝까지 조사하지 않았으면 검색 완료나 정확한 총건수를 표시하지 않는다.

기존 공용 최신 50개 감사 UI는 요약 피드로만 유지한다. 해당 피드 밖에 있는 작업도 operationId와 기간 검색으로 찾을 수 있어야 한다.

---

## 10. 회수 처리 프로토콜

### 10.1 상태는 실행·효과·감사를 분리한다

| 상태 | 의미 | 운영 UI 동작 |
|---|---|---|
| PREVIEW | 변경안을 계산했으나 승인/실행하지 않음 | 확인·취소 가능 |
| INTENT_COMMITTED | 운영자 DB에 승인된 의도 기록 완료 | 아직 자산 변경 성공이 아님 |
| WAITING_TARGET | 대상의 정상 계정 처리 기회를 기다림 | 예약으로 표시; 취소 경로 제공 |
| REVIEW_REQUIRED | 계정 초기화·자산·조건이 승인 당시와 달라짐 | 새 미리보기·재승인 필요 |
| EXECUTION_PREPARED | 정확한 실제 변경 전후가 운영자 DB에 기록됨 | 변경 실행 단계 |
| EFFECT_COMMITTED_AUDIT_PENDING | 대상 자산/영수증 저장은 확정, 운영자 결과 기록은 지연 | 재회수 금지, 기록 복구 상태 표시 |
| COMPLETED | 대상 변경 및 운영자 결과 기록 모두 확정 | 완료 표시 |
| REJECTED / CANCELED / EXPIRED | 변경 전 확정적으로 중단 | 이유 표시, 자산은 변경되지 않음 |
| UNKNOWN | 네이티브 호출 결과만으로 실제 커밋 여부를 확정하지 못함 | 새 ID 재실행 금지, 증거 확인 |

`ok=false` 하나로 미실행과 적용 후 기록 지연을 섞지 않는다.

### 10.2 온라인 정상 처리 순서

1. **요청 인증:** 기존 bridge에서 운영자 ID를 해석하고 action/capability/환경/입력을 검증한다.
2. **미리보기:** 대상 데이터와 자산을 읽어 계획을 만든다. 대상 계정코드·수량·인스턴스·사유에 묶인 server preview token을 발급한다.
3. **승인:** 동일 token과 action ID의 재전송은 같은 operationId로 해석한다. 승인한 내용이 바뀌면 거절한다.
4. **의도 기록:** 운영자 DB에 INTENT를 저장한다. 성공이 확인되지 않으면 여기서 멈춘다.
5. **작업 게시:** 공용 업무 문서에 대상·operationId·운영자 intent reference를 게시한다. 최초 생성의 결과가 불명확하면 새 ready 작업을 임의 생성하지 않는다.
6. **대상 진입:** 대상 계정의 정상 처리 서버가 `RunAccountOperation` 경계에 진입한다. 이미 같은 영수증이 있으면 변경하지 않고 결과 기록 복구로 이동한다.
7. **최종 검증:** 계정의 load/closing/unsafe 상태, resetEpoch, 자산 상태, 운영 권한, 명령 만료, 허용 정책을 다시 검사한다.
8. **실행 계획 확정:** 실제 최신 before/after와 장비 스냅샷을 계산한다. 이미 승인한 범위를 넘는 변화는 금지한다. 이 실제 명세를 운영자 DB의 EXECUTION_PREPARED 이벤트에 저장한다.
9. **최종 제출 전 확인:** 감사 저장 동안 yield한 뒤 계정이 여전히 안전하고 명세가 유효한지 확인한다. 해당 경계를 우회하는 게임 mutation이 없어야 한다.
10. **대상 원자 저장:** 변경 도메인과 운영 영수증을 기존 원자 저장기에 함께 넘긴다. 기존 재화 원장도 보존한다.
11. **운영자 결과 저장:** 확정된 대상 영수증의 정확한 결과를 운영자 DB에 복사해 저장한다. 결과 저장은 이미 수행한 회수의 재실행과 분리한다.
12. **화면 반영:** 완료 결과 및 새 버전으로 상세를 갱신하고 요약 갱신을 요청한다. 요약 지연은 완료된 회수 결과를 취소하지 않는다.

연산 중 운영 권한이 철회되면 아직 제출하지 않은 변경을 중단한다. 이미 커밋된 작업의 권한을 소급해서 취소했다고 가장하지 않는다. 기존 효과의 감사 복구는 계속할 수 있어야 한다.

### 10.3 기존 저장기의 좁은 확장

신규 `commitOptions.operatorReceipt` 또는 같은 역할의 typed API를 추가한다. **현재 존재하는 매개변수라고 간주하지 않는다.** 기존 paidReceipt를 운영 영수증으로 위장하지 않는다.

확장 지점은 다음과 같다.

- PersistenceUnitOfWorkLogic: 운영 영수증이 포함된 commit 요청을 검증된 저장 경로로 전달.
- PlayerDBManagerComponent/PlayerSaveCoordinatorComponent: 허용된 운영 action만 typed receipt를 사용할 수 있게 하고, 계정 ProfileCode·operationId·domain 집합·크기를 검사.
- LiveOpsJournalStorageLogic의 tagged transaction 조립: 기존 opsjournal과 별개의 운영 영수증 tag/key를 같은 네이티브 transaction에 포함.
- 성공 ACK에 **변경 도메인 + opsjournal + operator receipt**가 모두 들어 있는지 검사.
- 예외와 모호한 실패는 기존 BlockUnsafeSaves/재접속 복구 계약을 유지.

우선안은 새 영구 도메인 하나에 모든 운영 이력을 누적하는 방식이 아니라 **검증된 전용 영수증 키**를 쓰는 것이다. 기존 paid receipt의 “같은 계정 트랜잭션에 추가 키” 구조는 참고하되 결제 전용 규칙은 훼손하지 않는다. [S08]

키 수 검증은 `변경 도메인 수 + 기존 journal 1 + 운영 영수증 키 수 + 기타 실제 추가 키 수 <= 20`으로 한다. 단순히 현재 등록 도메인이 13개라는 이유만으로 안전하다고 판정하지 않는다. 20은 현재 프로젝트 검증 및 소스 계약 기준이며 출시 대상 API 계약도 다시 확인한다. [S08][S09]

### 10.4 실제 delta와 기존 원장의 관계

기존 opsjournal의 previous balance는 마지막 저장 확정 기준일 수 있다. 회수 직전 논리 값까지 정상 게임 변화가 누적됐다면 opsjournal delta와 운영 action 자체의 delta가 다를 수 있다.

운영 영수증에는 **회수 action 직전/직후의 값**을 기록한다. 기존 journal의 확정 저장 기준 delta는 별도로 유지한다. 둘을 같다고 가정해 잘못된 회수량을 기록하지 않는다. 상이한 경우 정상 게임 변경과 운영 변경의 범위를 설명할 수 있어야 한다.

### 10.5 처리 중 장애 행렬

| 장애 위치 | 자산 상태 | 처리 |
|---|---|---|
| INTENT 저장 실패 | 변경 없음 | 실행 차단. 감사 불가 오류 표시 |
| INTENT 저장 timeout | 변경 없음 | 의도 기록 존재 여부를 같은 ID로 확인; 대상 실행 금지 |
| 의도는 확정, 업무 게시 실패 | 변경 없음 | intent에서 미게시 작업 발견·복구 또는 취소 |
| EXECUTION_PREPARED 저장 실패 | 변경 없음 | 대상 변경 금지, 예약/검토 상태 |
| 도메인 검증/용량 초과 | 변경 없음 | 구체적 사유로 거절; 기록을 잘라서 진행하지 않음 |
| 대상 원자 저장 timeout | 미확정 | UNKNOWN, 기존 unsafe gate 유지, 대상 영수증 확인 |
| 대상 영수증은 존재, 결과 감사 저장 실패 | 변경 확정 | EFFECT_COMMITTED_AUDIT_PENDING, 결과 복사만 재시도 |
| 결과 저장 timeout | 변경 확정 | 동일 immutable 결과 이벤트를 대조; 회수 재실행 금지 |
| 요약 색인 실패 | 변경 확정 | 상세 결과 유지, 요약 stale 표시 |
| 응답 유실/운영자 종료 | durable 상태에 따름 | 동일 operationId 상태 조회로 복구 |

단순 잔액 비교로 커밋 여부를 판정하지 않는다. 다른 정상 거래 때문에 잔액이 같아질 수 있다. 저장 결과와 해당 작업의 영수증이 확정 근거다.

---

## 11. 자산별 회수 규칙

### 11.1 재화·중첩 아이템

수량은 양의 정수이며 해당 자원의 검증 범위 안이어야 한다. 0·음수·소수·NaN·과도한 숫자·잘못된 문자열을 차단한다. 회수량은 서버의 허용 정책과 현재 보유량을 모두 만족해야 한다.

기본 정책은 **요청 수량이 부족하면 전체 거절**이다. `max(0, 현재-요청)`로 조용히 일부만 회수하지 않는다. 부분 회수가 필요하면 미리보기에서 별도 모드로 승인하고 requested/actual/remaining을 기록한다. 금액 부족을 음수 잔액 또는 자동 채무로 만들지 않는다.

`전체 회수` 버튼도 실행 당시 무제한 모든 자산을 가져가는 명령이 아니라 **확인창에 표시된 항목·수량을 고정한 계획**을 만든다. 실행 때 대상 값이 달라지면 정해진 revalidation 정책에 따라 재검토한다.

재화의 저장 위치는 ResourceLedger 카탈로그를 따른다. paid/free 구분이 실제 원장에 없는 자산을 임의로 나누지 않는다. 차원결정을 회수했다고 플랫폼 결제 취소·현금 환불·구매 승인 취소가 발생했다고 기록하지 않는다.

### 11.2 여러 항목 묶음

한 작업에 메소·차원결정·중첩 재료·비장착 장비를 함께 담을 수 있게 하되, 전체 명세·영수증·도메인 수가 제한 안에 들어올 때만 수행한다. 기본은 전부 성공하거나 전부 미실행이다.

항목 수/바이트 수가 초과되면 저장 전 거절한다. 서버가 몰래 여러 독립 작업으로 분할해 일부만 회수하지 않는다. 운영자가 범위를 나누어 새 미리보기를 승인하도록 한다.

### 11.3 장비 인스턴스

동일 templateId의 장비가 여러 개일 수 있으므로 **instanceId로 지정**한다. 강화, 옵션, 각인, 부여 정보 등 전체 인스턴스 상태를 저장한다. current template으로 장비를 재생성한 결과를 회수 전 스냅샷이라고 기록하지 않는다.

서버 검증 순서는 소유자 → 인스턴스 존재 → 승인 당시 fingerprint/버전 → 잠금 → 장착 관계 → 탐험/시설/거래 참조 → 회수 후 도메인 유효성이다.

| 장비 상태 | 기본 정책 |
|---|---|
| 인벤토리 비장착·미사용 | 일반 장비 회수 허용 |
| 장착 중이나 대원/계정이 안전한 유휴 상태 | 별도 권한과 명시적 동의로 장착 해제 후 회수 |
| 현재 탐험/전투/정산의 확정 스냅샷에서 사용 중 | 즉시 삭제 금지; 안전 구간까지 대기하거나 거절 |
| 매물/거래/에스크로 이동 중 | 일반 회수 금지; 해당 시장 업무의 취소·정산 경로와 별도 연계 |
| 미수령 우편의 첨부 | 일반 인벤토리 회수 대상 아님; 우편 취소 경로 |
| 이미 소비·분해·이전된 장비 | ITEM_NOT_FOUND/STATE_CHANGED; 같은 템플릿의 다른 장비를 대신 회수하지 않음 |

장착 해제를 동반하는 경우 Inventory뿐 아니라 실제 장착 참조를 보유한 Characters/Squads 등의 모든 관련 도메인을 확인하고 같은 transaction에 넣는다. 특정 도메인이 반드시 참조를 보유한다고 추정하지 말고 현재 코드의 소유 관계를 확인한다.

단순 삭제가 판매·분해 보상 지급·업적 획득으로 이어지면 안 된다. 기존 판매/분해 API를 운영 회수용으로 무조건 재사용하지 않는다.

### 11.4 잘못 회수한 경우

과거 감사기록 삭제나 전체 계정 rollback을 제공하지 않는다. 원래 operationId에 연결된 **보정 지급/복구 작업**을 새로 만든다.

수량형 재화는 별도 보상 명세로 반환 가능하다. 장비는 회수 전 전체 인스턴스 스냅샷으로 복구해야 옵션을 보존할 수 있다. 기존 일반 우편의 templateId 기반 AddEquipmentOnce는 정확한 장비 복원 기능이 아니므로, 완전 복구는 별도 검증된 명령으로 구현하거나 초기 범위에서 명확히 제외한다. [S12]

---

## 12. 다른 인스턴스·오프라인 계정

### 12.1 같은 인스턴스

정상 로드 완료, RequestReady, Closing/UnsafeSession 여부를 확인하고 기존 RunAccountOperation에서 처리한다. 운영 업무가 게임 업무 중간에 끼어들어 장착/보상 정산을 반만 적용하지 않게 한다.

### 12.2 다른 인스턴스

공용 업무 문서와 대상별 전달 참조를 먼저 저장하고 기존 WorldInstanceService 이벤트 패턴으로 힌트를 보낸다. 이벤트에는 업무 ID·대상 식별자·revision 등 최소 내용만 넣는다.

수신 인스턴스는 이벤트의 재화 수량을 그대로 실행하지 않고 영구 업무 문서와 운영자 INTENT를 읽는다. 실제 대상 엔티티를 처리하는 정상 서버만 계정 변경을 수행한다. 힌트 유실은 정상 로그인·대상 작업 확인·제한된 재조정으로 복구한다. 이벤트 성공을 DB 변경 성공으로 표시하지 않는다. [S06]

운영자 서버가 타 인스턴스의 대상 도메인 전체를 읽어 Set으로 덮어쓰는 경로는 금지한다. 접속자를 찾지 못했다고 곧바로 오프라인 계정으로 확정하지 않는다.

### 12.3 오프라인

기본 정책은 예약이다. 운영자가 확정하면 INTENT와 전달 업무를 영구 저장하고 `다음 정상 접속 시 적용 대기`로 표시한다.

정상 로그인 수명주기의 **데이터 복구·검증 이후, 사용자 gameplay 요청 허용 이전**에 적용 가능한 운영 업무를 확인한다. 기존 RunAccountOperation은 RequestReady를 요구하므로, bootstrap 단계에서 같은 함수를 억지로 호출하기 위해 RequestReady를 일찍 켜지 않는다. 로그인 단계가 이미 소유한 초기화 실행 경계를 사용하는 전용 adapter를 두고 일반 온라인 executor와 검증/변경 함수만 공유한다. [S06][S08]

예약 시와 실제 실행 시 계정 상태가 달라질 수 있다. 기본 예약은 승인한 대상·수량·장비 fingerprint·resetEpoch에 조건을 건다. 달라졌으면 REVIEW_REQUIRED다. 선택적으로 고정 수량 회수의 실행시점 재검증 모드를 제공할 경우, 그 의미를 확인창에 명시하고 실제 before/after를 EXECUTION_PREPARED로 먼저 기록한다. 이름·미리보기만 같다는 이유로 다른 resetEpoch에 적용하지 않는다.

### 12.4 취소 경쟁

미적용 업무의 취소 가능 경계를 공용 업무 문서의 조건부 전이로 고정한다. `READY → CANCELED`와 `READY → EXECUTION_RESERVED`가 같은 revision을 대상으로 경쟁하게 한다. 대상 executor는 실행 예약을 확인한 뒤에만 EXECUTION_PREPARED와 실제 저장으로 진행한다.

EXECUTION_RESERVED 이후의 취소 요청은 “취소 완료”로 응답하지 않는다. 진행 확인 또는 적용 결과 확인으로 전환한다. 이미 대상 영수증이 확정됐다면 `이미 적용됨`을 반환한다. 이 예약은 한 운영 업무의 단방향 상태 전이이지 계정 접속 소유권·lease가 아니다. 시간 경과만으로 다른 worker가 예약을 빼앗거나 READY로 되돌리지 않는다.

예약 CAS나 대상 저장이 불명확하면 UNKNOWN으로 두고 영수증과 정상 수명주기 복구로 확인한다. 단순히 영수증이 아직 보이지 않는다는 이유로 미실행을 확정하지 않는다. 취소가 확정된 READY 업무는 지연 알림이 도착해도 실행하지 않는다.

### 12.5 복구의 실행 주체

복구는 정상 월드 실행 중 제한된 업무 worker와 로그인/운영 조회 진입점에서 수행한다. 운영자가 로그아웃해도 actorProfileCode를 가진 immutable intent를 통해 결과를 기록할 수 있어야 한다.

월드가 전혀 실행되고 있지 않은 동안에도 복구 코드가 계속 돌아간다고 보장하지 않는다. 다음 정상 실행 기회까지 durable 상태를 보존한다. 별도 서버 장애 감시·세션 lease를 만들지 않는다.

---

## 13. 특정 유저 보상 우편

### 13.1 작성 화면

플레이어 상세의 `개별 보상 우편`에서 대상 계정은 고정한다. 대상 변경은 새 작성을 시작하게 한다.

입력은 사유/사건 번호, 제목, 본문, 보상 항목, 수량, 선택적 배달시각, 만료 정책이다. 기존 승인된 템플릿을 선택할 수 있고, 임의 보상 입력은 카탈로그·권한·한도를 통과한 구조화된 항목만 허용한다. Raw attachmentJson 입력창을 기본 운영 UI에 노출하지 않는다.

최종 확인에는 ProfileCode와 해석된 수신 UserId, 모든 첨부 항목, 합계, 발송/만료 정책, 사유를 표시한다. UI의 “전체 공지”와 다른 색상·제목·동작으로 구분하고, 수신자를 생략했을 때 전체 발송으로 fallback하지 않는다.

### 13.2 발송 시점의 보상 명세 고정

별도 immutable 보상 문서 `opmail:v1:<operationId>`에 실제 승인한 제목·본문·sender·첨부·보존 정책을 저장한다. 문서의 source templateId/version은 출처이고 최종 보상 내용 자체가 아니다.

수신자 큐는 이 문서의 reference와 내용 식별값, operationId, deliveryId를 저장한다. 큐에 모든 큰 첨부를 반복 저장해 기존 recipient 문서의 바이트 제한을 넘기지 않도록 compact reference 방식으로 설계한다.

배달자는 live templateId를 다시 해석하지 않고 고정 문서를 읽어 우편함을 생성한다. 원본 template이 이후 수정·비활성화돼도 이미 발송 확정된 보상이 조용히 바뀌지 않는다. 보안/운영상 취소가 필요하면 별도 감사된 revoke 명령을 사용한다.

기존 templateId-only 개인 우편과 새 frozen-payload 우편을 schema/type discriminator로 구분한다. 구형 큐를 몰래 새 의미로 재해석하지 않는다. [S06][S07][S12]

### 13.3 상태 의미

| 상태 | 확정한 사실 |
|---|---|
| INTENT_COMMITTED | 운영자 DB에 발송 승인 기록이 저장됨 |
| QUEUE_CONFIRMED | 특정 수신자의 영구 배달 큐에 등록됨. 우편함 배달·재화 지급은 아직 아님 |
| DELIVERED | 대상 GeneralMail에 실제 우편이 저장됨 |
| CLAIMED | 수신자 재화/인벤토리와 수령 표시가 함께 저장됨 |
| DELIVERY_BLOCKED | 우편함 용량 등으로 아직 배달하지 못함 |
| EXPIRED_UNCLAIMED | 배달된 우편이 미수령으로 만료됨 |
| REVOKED_UNCLAIMED | 수령 전에 취소됨 |
| UNKNOWN | 네이티브 결과만으로 특정 단계의 저장 여부가 미확정 |

단순 `발송 성공`이라는 표시를 `보상 지급 완료`와 혼용하지 않는다. 발송 작업의 완료는 큐 확정과 운영자 발송 결과 기록을 의미하고, 이후 배달·수령은 별도의 효과 이벤트로 같은 operationId에 연결한다.

### 13.4 발송부터 수령까지 감사

운영자 INTENT에는 고정된 보상 전체가 들어간다. QUEUE_CONFIRMED 결과도 운영자 DB에 남긴다. 대상 우편함 저장과 DELIVERED 영수증, 실제 재화/장비 지급과 CLAIMED 영수증은 각각 같은 대상 트랜잭션에 넣고 운영자 DB로 전달한다.

운영자가 오프라인이거나 더 이상 운영 권한을 갖지 않더라도 이미 정상 발송 확정된 우편의 배달·수령 사실 기록은 유지한다. **아직 발송 확정되지 않은 새 발송/회수**는 현재 권한을 재검사하지만, 정상 발송된 수신자의 권리는 운영자의 로그아웃만으로 사라지지 않는다.

### 13.5 중복 지급 방지

deliveryId는 operationId에서 안정적으로 결정한다. 수신자 큐의 단기 receipts 256개만으로 영구 중복 방지를 보장하지 않는다. 새 운영 우편은 별도의 durable delivered receipt를 대상 우편함 저장과 함께 남겨 오래된 큐 재전송으로 우편이 새로 생기지 않게 한다. [S06]

수령은 기존 GeneralMail의 claimed 상태와 계정 직렬화·원자 저장을 유지한다. clientActionId가 달라져도 같은 우편의 권리가 새로 생기지 않는다. 장비 지급 인스턴스는 사용자 임의 ID가 아니라 서버의 안정적인 부여 ID 규칙을 사용한다.

동일 사건·대상·동일보상으로 새 operationId를 만들어 재발송하려는 경우 이미 존재하는 작업을 보여주고, 별도 재보상이 의도된 것인지 확인시킨다. 기술적 재시도와 의도적 두 번째 보상을 구분한다.

### 13.6 수령 원자성 및 일괄 수령

한 우편의 수령은 GeneralMail, 필요한 Resources/Inventory, 운영 수령 영수증, 기존 journal을 함께 저장한다. 일부 재화만 지급하고 우편을 수령 완료로 처리하지 않는다.

기존 ClaimAll은 여러 우편을 하나의 업무 트랜잭션으로 처리한다. 운영 우편 100개에 영수증 키를 각각 추가해 네이티브 키 수 제한을 깨지 않는다. **한 수령 트랜잭션의 여러 감사 이벤트를 검증된 receipt batch로 묶는 형식**을 제공한다. 이벤트마다 원래 operationId/actorProfileCode를 유지하고, GeneralMail의 해당 메일에 claim receipt 참조를 함께 기록한다.

receipt batch가 바이트/키 제한을 넘으면 원자성 의미를 바꾸지 말고 저장 전에 차단한다. 임의로 부분 수령하면서 “전체 수령 성공”이라고 반환하지 않는다. 필요 시 사용자에게 개별 수령을 안내하고 운영 조치 상태에 용량 원인을 표시한다.

### 13.7 우편 취소

큐에만 있는 우편의 취소, 배달됐으나 미수령인 우편의 취소, 이미 수령한 보상의 회수는 각각 다른 작업이다.

미수령 revoke와 claim이 경쟁하면 대상 계정의 기존 직렬화 경계에서 먼저 확정된 상태를 따른다. 이미 CLAIMED이면 revoke가 자산을 자동 회수하지 않는다. 운영자는 해당 보상을 확인하고 별도의 자산 회수 plan을 승인해야 한다.

### 13.8 기존 경로의 우회 방지

새 화면뿐 아니라 `mailuser`, OperatorBulkMail, 고객지원 보상 버튼 등 운영자 개인 보상 경로를 같은 Application service에 연결한다. UI만 강화하고 명령어는 기존 간단 감사만 남기면 요구 미충족이다.

시스템 자동 우편은 actorType=SYSTEM과 명확한 업무 출처를 가진다. 실제로 실행하지 않은 운영자의 계정에 시스템 발송을 운영자 행위인 것처럼 기록하지 않는다.

---

## 14. 서버 요청·응답 계약

아래 명칭은 새로 추가할 프로젝트 Application/RPC 계약안이다. MSW 내장 API 이름이 아니다. 기존 GameRequestBridge의 인증·제한·응답 추적 구조에 연결한다.

| 계약 | 입력 핵심 | 출력 핵심 | 필수 검사 |
|---|---|---|---|
| ListOperatorPlayers | search, filters, columns, sort, cursor | rows, querySnapshotId, coverage, nextCursor, 정확도 표시 | ACCOUNT_READ, 필드 allowlist, 조회 예산 |
| GetOperatorPlayerDetail | targetProfileCode, section, snapshotId, cursor | 정형 상세, sourceVersions, 읽기 품질, nextCursor | 대상/섹션 권한, 원문 분리 |
| PreviewOperatorAssetAction | targetProfileCode, typed assets, reason, caseId | previewId, 고정 명세, 영향, 만료 | 자산별 권한, 수량, 사용 상태 |
| CommitOperatorAction | previewId, clientActionId, 승인 증거 | operationId, effectState, auditState | 인증 actor, plan 결합, 반복 요청 판별 |
| GetOperatorOperation | operationId | 단계별 상태와 확정 근거 | 본인 또는 감사 전체 권한 |
| CancelOperatorOperation | operationId, reason | 취소/이미 실행 예약/이미 적용 | 상태 전이, 실행 경쟁 검사 |
| PreviewOperatorCompensation | targetProfileCode, rewardSpec, message, reason | 고정 보상 문서의 미리보기 | GENERAL_MAIL_WRITE + 자산 정책 |
| ListOperatorAudit | 기간, 실행자, 대상, action, status, cursor | events, coverage, nextCursor | SELF/ALL 범위, 기간 파티션 |

### 14.1 목록 요청 예시

```json
{
  "requestId": "client-query-17",
  "search": {"field": "expeditionName", "operator": "contains", "value": "새벽"},
  "filters": [
    {"field": "expeditionLevel", "operator": "gte", "value": "10"},
    {"field": "resource.dimension_crystal", "operator": "gte", "value": "1000"},
    {"field": "facility.clinic", "operator": "lt", "value": "5"}
  ],
  "sort": [{"field": "expeditionLevel", "direction": "desc"}],
  "columns": ["profileCode", "expeditionName", "expeditionLevel", "resource.dimension_crystal", "facility.clinic"],
  "pageSize": 25
}
```

### 14.2 읽기 품질을 포함한 목록 응답

```json
{
  "requestId": "client-query-17",
  "querySnapshotId": "server-snapshot-id",
  "coverage": "SCAN_IN_PROGRESS",
  "knownMatchedCount": 12,
  "totalMatchedCount": null,
  "globalSortComplete": false,
  "rows": [],
  "nextCursor": "opaque-server-token",
  "sourceConsistency": "PER_ACCOUNT_SUMMARY_NOT_GLOBAL_ATOMIC_SNAPSHOT"
}
```

검색을 완료한 경우에만 totalMatchedCount를 확정하며 실패 계정이 있으면 전체 계정에 대한 exact result로 표시하지 않는다. 검색 범위를 제한한 경우 scope를 응답에 고정한다.

### 14.3 오류코드 초안

| 코드 | 의미 |
|---|---|
| OPERATOR_FORBIDDEN | 요청 또는 대상 권한 없음 |
| TARGET_IDENTITY_MISMATCH | ProfileCode/UserId/저장 소유자 불일치 |
| TARGET_NOT_VERIFIED | 실제 게임 계정 확인 불가 |
| QUERY_INCOMPLETE | 전체 검색 범위가 아직 완료되지 않음 |
| QUERY_BUDGET_EXCEEDED | 해당 검색의 처리 예산 초과 |
| SNAPSHOT_EXPIRED | 상세/목록 snapshot 유효기간 종료 |
| AUDIT_UNAVAILABLE | 변경 전 필수 운영자 감사기록 확정 불가 |
| PREVIEW_STALE | 승인한 변경안의 조건이 달라짐 |
| ACCOUNT_BUSY / PROFILE_NOT_LOADED | 기존 계정 작업 경계에 진입할 수 없음 |
| TARGET_RESET_EPOCH_CHANGED | 계정 초기화로 기존 승인 무효 |
| ASSET_NOT_FOUND / ASSET_IN_USE | 항목이 없거나 안전하게 회수할 수 없음 |
| INSUFFICIENT_ASSET | 요청한 회수량 부족 |
| OPERATION_ALREADY_APPLIED | 기존 영수증에 의해 추가 변경 없음 |
| OPERATION_OUTCOME_UNKNOWN | 네이티브 제출 결과 불확실 |
| AUDIT_RESULT_PENDING | 효과 확정, 운영자 결과 기록 지연 |
| AUDIT_CAPACITY_EXCEEDED | 누락 없는 기록을 저장할 수 없어 새 변경 차단 |
| MAIL_IDENTITY_INVALID | 개인 우편 수신자 해석 실패 |
| MAIL_PAYLOAD_UNAVAILABLE | 고정된 보상 문서 확인 불가 |
| MAIL_QUEUE_FULL / MAILBOX_FULL | 용량 부족으로 배달/등록 미완료 |

클라이언트는 code에 맞는 로케일 문구를 표시한다. 같은 문구 아래에 실패와 UNKNOWN을 숨기지 않는다.

---

## 15. 중복 방지·복구·보관의 수명

### 15.1 같은 요청의 재전송

미리보기에서 부여한 서버 operationId를 확정 이후의 모든 단계에 사용한다. 통신 재시도·버튼 연타·응답 유실로 새 operationId를 만들지 않는다. 같은 operationId인데 명세가 다르면 ID 재사용 공격/오류로 차단한다.

재시도는 “같은 업무의 상태 확인 또는 미완료 단계 재개”다. 같은 금액을 한 번 더 차감하는 동작이 아니다.

### 15.2 영수증과 복구 발견 경로

재화 회수 receipt는 대상 계정의 effectKind=RECLAIM 고정키에서 직접 확인한다. 우편 delivery receipt는 같은 operationId의 MAIL_DELIVERED 고정키에서 확인한다. ClaimAll의 다중 결과는 receipt batch를 통해 복구한다.

복구 대상으로 발견하는 경로는 공용 업무 문서의 미완료 작업, 대상 `opsreceipt` 태그, 운영자 INTENT 중 결과가 없는 작업이다. 셋 중 하나의 일시적 누락이 작업을 영원히 숨기지 않게 한다. 전체 계정의 receipt를 매 tick 전수 검사하지 않는다.

완료된 영수증의 상세를 줄이는 보관 정책이 필요하더라도, 오래된 업무 ID가 다시 새로운 권한으로 사용되지 않도록 최소 tombstone 또는 명확한 만료·epoch 거부 정책을 남긴다. 짧은 일반 게임 appliedOps/receipts 순환 버퍼만 재사용하지 않는다.

### 15.3 기록 복구의 권한

복구 worker는 이미 확인된 intent와 대상 영수증의 결과를 동일 actor DB에 기록하는 제한된 권한만 갖는다. target/actor를 이벤트 입력에 따라 임의 변경하거나 새 보상을 계산할 수 없다.

아직 미적용 상태인 회수 업무를 처리하려면 최신 실행 권한 검증을 다시 통과해야 한다. 이미 커밋된 효과를 감사기록에 복사하는 작업은 그와 구분한다.

### 15.4 용량 부족 및 재시도 정책

새 변경에 필요한 INTENT/EXECUTION_PREPARED/target receipt의 크기를 사전에 검사한다. 수량 목록을 `ITEM_LIST_OMITTED`로 축약하거나 장비 옵션을 빼고 회수해서는 안 된다. 현재 일반 우편 지원 영수증에 있는 제한된 summary는 보조정보일 뿐 신규 감사 원본을 대신하지 못한다. [S12]

영구 저장된 미완료 outbox는 횟수 초과라는 이유로 삭제하지 않는다. 재시도는 제한된 간격과 예산으로 수행하고 장기 미해결은 `검토 필요`로 노출한다. ResourceExhausted는 즉시 반복 호출하지 않는다. 전체 플랫폼 내부 장애를 자체 진단하는 watchdog을 만들지는 않는다. [S10][S13][S19]

---

## 16. MSW DB 크레딧·응답 크기·성능 예산

### 16.1 최적화 목표

평상시 자동탐험 ×4의 분당 크레딧 수요를 악화시키지 않는 것이 중요하다. 표를 열기 위해 전 플레이어의 13개 도메인을 매번 읽거나 모든 재화 변동마다 모든 검색 인덱스를 쓰는 방식은 피한다.

목록·상세·검색·감사·변경·복구를 각각 계측한다. 권한 없는 요청은 비용 큰 계정 원본 조회 이전에 거절한다. 운영자 여러 명이 같은 조건을 조회하면 권한·환경이 허용하는 범위에서 결과를 재사용한다.

### 16.2 예산식

그룹 g에 대해 다음을 측정한다.

```text
총 분당 수요(g)
= 정상 게임 수요(g)
+ summary 갱신 수요(g)
+ 운영 목록/상세/검색 수요(g)
+ 회수/보상/감사 기록 수요(g)
+ 재시도/복구 수요(g)

총 분당 수요(g) <= 안전계수 × 공식 허용 예산(g, 공식 산정 인원)
```

안전계수는 프로젝트의 합격 정책이지 MSW 공식 한도가 아니다. 실제 숫자는 현재 공식 크레딧 문서 및 프로젝트의 source-rule-map을 대조해 채운다. 읽기·쓰기·목록·정렬 등 독립 그룹을 합산 하나의 점수로 뭉개지 않는다. key 수·전송 바이트·페이지 추가 읽기·여러 인스턴스에서 중복 호출되는 비용·native 재시도도 포함한다.

### 16.3 첫 구현의 조정 가능한 안전값

아래 숫자는 **구현 시작을 위한 제안값**이다. MSW 공식 제한이나 검증된 성능이라고 인용하지 않는다.

| 설정 | 제안 시작값 | 확정 조건 |
|---|---:|---|
| 목록 pageSize | 25행, 최대 50행 | 직렬화 응답/프레임 비용 확인 |
| 목록/상세 응답 바이트 | 48 KiB 이하 목표 | 현재 request bridge/native 응답 제한과 대조 |
| 한 검색 조건 수 | 최대 10개 | 필터 평가 비용·입력 크기 측정 |
| 한 작업 자산 항목 | 최대 20줄 | 전체 audit/receipt 크기 검증이 더 우선 |
| preview 유효시간 | 120초 | 오래된 승인 방지; 예약 업무 만료와 별도 |
| 운영자 개별 audit 이벤트 | 24 KiB 이하 목표 | 저장소 실제 계약 확인; 초과 시 생략 금지 |
| 일반 summary 반영 | 변경을 합쳐 60초 단위 목표 | x4 게임 부하와 계정 수에 맞춰 조정 |
| 이름 입력 검색 | Enter/검색 버튼 기본 | 매 키 입력에 DB 요청하지 않음 |
| 폴링 | 처리 중인 작업에만 제한적으로 | 모든 계정·모든 운영 UI에 상시 적용 금지 |

기존 read cooldown을 UI 편의만을 위해 무조건 제거하지 않는다. summary 캐시 조회와 실제 DB 강제 갱신을 구분해 재설계한다.

### 16.4 예산 압박 시 우선순위

게임의 안전한 저장과 이미 수행한 운영 효과의 감사 결과 복구를 우선한다. 일반 표 새로고침·전체 필터 검색·백필은 지연 가능하다. 필수 감사 사전 저장을 생략해서 회수를 진행하는 성능 최적화는 금지한다.

색인 쓰기를 게임 transaction에 전부 포함시키면 검색용 저장소 문제로 정상 플레이까지 실패할 수 있다. 기본 summary는 별도 best-effort 갱신이며 stale 표시로 다룬다. 반면 target receipt는 실제 자산 변경과 분리할 수 없다.

### 16.5 측정 보고 필드

`operation`, `functionGroup`, `nativeMethod`, `keyCount`, `requestBytes`, `responseBytes`, `nativePageCalls`, `retryCount`, `durationMs`, `cacheHit`, `accountCount`, `operatorCount`, `instanceCount`, `x4Enabled`, `sourceRevision`, `coverage`를 남긴다.

평균뿐 아니라 요청 집중 구간과 최대 관측값을 보고한다. 실측 환경을 넘어서는 규모를 이미 안정권이라고 주장하지 않는다.

---

## 17. 파일·모듈 구현 지도

파일명은 권장 책임 분해다. 같은 책임의 기존 코드가 있다면 최소 확장하고, 파일 수를 맞추기 위한 중복 helper를 만들지 않는다.

### 17.1 신규 책임

| 권장 위치/이름 | 책임 |
|---|---|
| `Operator/Application/OperatorPlayerDirectoryLogic.mlua` | summary 기반 목록, 검색 작업, 결과 snapshot/페이지 |
| `Operator/Application/OperatorPlayerDetailLogic.mlua` | 읽기 전용 상세 projector와 전체 컬렉션 페이지 |
| `Operator/Application/OperatorOperationLogic.mlua` | 승인 plan, INTENT, 작업 상태, 대상 executor 연결 |
| `Operator/Domain/OperatorAssetMutationLogic.mlua` | 재화·중첩·장비의 순수 검증/변경안, 임의 DB 접근 금지 |
| `Operator/Storage/OperatorAccountAuditStorageLogic.mlua` | 운영자 UserDataStorage 전용 append-only 이벤트 |
| `Operator/Storage/OperatorOperationReceiptLogic.mlua` | target receipt/batch 형식, 크기/ID 검증, tagged transaction 자료 |
| `Operator/Application/OperatorOperationRecoveryLogic.mlua` | 이미 커밋된 영수증의 결과 전파, 미완료 발견·재조정 |
| `Operator/Application/OperatorCompensationMailLogic.mlua` | frozen payload, 개인 수신자 확정, 발송/취소 업무 |
| `Operator/UI/OperatorPlayerManagementUILogic.mlua` | 재사용 행 기반 표, 검색/필터/열 설정 |
| `Operator/UI/OperatorPlayerDetailUILogic.mlua` | 상세 탭과 페이지·기준시각 |
| `Operator/UI/OperatorAssetActionUILogic.mlua` | 회수·보상 미리보기/확정/상태 추적 |

### 17.2 기존 코드의 정확한 연결

| 기존 파일 | 변경 내용 | 보존할 계약 |
|---|---|---|
| OperationsAdminUILogic | 플레이어 관리 진입 및 기존 support deep-link | 기존 이벤트/공지/플래그/전체우편 |
| GameRequestBridgeOperatorLogic | 구조화된 요청·응답, actor 해석 | 서버 권한·요청 제한 |
| OperatorCatalogLogic / CommandDefinitionData | 새 업무 허용 목록, 기존 명령의 공통 서비스 연결 | publish capability allowlist |
| OperatorAuthorizationLogic | 새 권한 검사 | Maker와 게시 환경 구분, creator fallback의 read-only |
| OperatorDataExplorerLogic | 기존 발견/진단 재사용 | 임의 저장소/키 열람 금지, stale/partial 구분 |
| OperatorAccountInspectionLogic | 상세로 연결하되 진단 도구 유지 | persisted-only 조사 중 무변경 |
| SharedStorageLogic 또는 새 전용 adapter | typed summary/job/frozen payload 저장 포트 | 임의 namespace 인자 금지, native 오류 보존 |
| PersistenceUnitOfWorkLogic | typed operator receipt 전달 | 기존 participant 검증·rollback·원자 저장 |
| PlayerDBManagerComponent / SaveCoordinator | 영수증 extra-key 포함, ACK/unsafe 검사 | 현재 계정 업무 직렬화·dirty-only·불확실 저장 차단 |
| LiveOpsJournalStorageLogic | 검증된 extra receipt tag를 transaction에 포함 | 기존 재화 journal·외부 archive 규칙은 운영 영수증에 확장하지 않음 |
| PersonalMailQueueStorageLogic / DeliveryLogic | frozen delivery schema, 안정적 ID, delivery receipt | 기존 템플릿 우편 호환·제한된 폴링·로그인 인입 |
| GeneralMailLogic | 수령 receipt/batch, frozen payload 수령 | 한 우편/ClaimAll의 기존 원자성 |
| OperatorBulkMailLogic | 같은 개인 보상 감사 경계 사용 | 제한된 대상 plan, UNKNOWN에서 무조건 재발송 금지 |
| 정상 로그인 hook | 예약 운영 조치의 안전한 검사/실행 | RequestReady 이전 단계의 초기화 소유 경계 |
| 초기화/정리 정책 | opsadm/opsreceipt 키 보존 | 기존 gameplay domain reset의 의미 |

### 17.3 데이터·UI 리소스

관리 필드/자산 정책/성능 설정을 코드의 분산 하드코딩 대신 승인된 카탈로그에 정의한다. UI 로케일 키, command capability 메타데이터, `.mlua`에 대응하는 Maker `.codeblock`, `.ui` builder 결과를 함께 관리한다.

기존 UIBuilder·테마·RecycleScrollView 패턴을 따른다. 수천 행 entity를 한 번에 생성하지 않는다. 팝업과 표의 키보드 포커스, 마우스 휠, 가로 스크롤, 작은 해상도, 긴 한글 이름을 검증한다.

---

## 18. 구현 단계와 각 단계의 완료 증거

### 단계 A — 실행 계약 고정

현재 AGENTS·책임 경계·네이티브 API·dirty 파일을 확인한다. 본 문서의 주요 필드를 실제 저장 스키마와 대조해 데이터 사전을 완성한다. 현 운영 UI/명령 경로와 모든 개인 보상 호출 지점을 목록화한다.

완료 증거: 필드별 source adapter 표, 권한표, mutation 호출 경로 목록, 원본 변경 없는 조사 기록, 이후 수정 허용 파일 목록. 계획서를 다시 쓰거나 소스 수집만 하고 최종 작업 완료로 보고하지 않는다.

### 단계 B — 읽기 전용 표와 상세

전체 계정 발견, 최소 summary, 핵심 열, 행 선택, 대원/교관/장비 전체 페이지를 구현한다. 검색은 정확 계정코드부터 시작하고 이름·복합 필터·고정 검색 결과로 확장한다. 이 단계에서 회수 버튼은 서버에서도 비활성 상태다.

완료 증거: 구계정 포함 발견 결과, 21개 이상 컬렉션의 완전 조회, 검색 전체성·미완료 표시, 잘못된 응답 섞임 방지, 조회 전후 대상 도메인 바이트 불변.

### 단계 C — 감사/영수증/복구 기반

운영자 DB INTENT/결과 이벤트, 글로벌 업무 문서, typed target receipt transaction, 불확실 상태 전파를 구현한다. 자산 효과가 없는 테스트 업무로 먼저 모든 경로를 검증한다.

완료 증거: 운영자 ProfileCode 저장소에 실제 키가 존재함, 사전 감사 실패 시 target 변경 0, 대상 영수증과 업무 변경의 원자성, actor 오프라인 결과 복구, 같은 operationId 반복 효과 0.

### 단계 D — 개별 보상 우편

고정 보상 payload, 수신자 ID 해석, 큐·배달·수령 기록을 구현한다. 기존 mailuser/bulk 경로를 공통 서비스로 연결한다.

완료 증거: 승인 후 템플릿을 바꿔도 보상 불변, 다른 수신자에게 오발송 0, 오프라인/우편함 full/ACK 실패에서 중복 0, 단일·전체 수령 영수증과 자산의 원자성.

### 단계 E — 재화·중첩·비장착 장비 회수

정확 수량·전체 묶음·변경안 승인·자산 상태 검증을 구현한다. 의도적 부분 회수 정책은 필요할 때만 명시적으로 추가한다.

완료 증거: requested/actual/before/after 일치, 부족한 수량 거절, 장비 instanceId 정확 회수, 일반 게임 보상/판매 이벤트 미발생, 결과 감사 장애에서 재회수 0.

### 단계 F — 안전한 장착 해제 및 다른 인스턴스/예약

장착 참조 정리, 진행 중 탐험 거절/대기, 다른 인스턴스 전달, 정상 로그인 예약 적용, 취소 경쟁을 구현한다. 오프라인 즉시 원본 덮어쓰기는 이 단계에도 기본 허용하지 않는다.

완료 증거: 대상 계정의 정상 실행 경계 사용, 참조 유효성, 지연 힌트 중복 무효, resetEpoch 변경 시 거절, 온라인/오프라인 구분 오류로 직접 쓰기 없음.

### 단계 G — 운영 이력·성능·게시 인수

기간/대상/운영자 감사 검색, 상태 복구 UI, 권한별 접근, 백필/요약 비용을 완성한다. ×4 탐험 중 운영 조회·회수·보상을 함께 수행하는 부하를 측정한다.

완료 증거: 공식 그룹별 예산 대비 측정 결과, 장기 페이지/보관/재연결 회귀, Maker 및 가능한 게시 환경의 실제 저장/응답 확인. 실행하지 않은 통합 테스트는 미확인으로 남긴다.

---

## 19. 필수 회귀·인수 테스트 행렬

아래 테스트는 원본 게임 데이터와 정상 저장기를 사용하는 최소 fixture로 수행한다. 네이티브 함수의 반환 코드/부분 ACK를 주입하는 단위 테스트와 실제 Maker 통합을 구분한다. 플랫폼 내부 장애·네트워크 분할·세션 인계를 자체 재현하는 요구로 확대하지 않는다. [S13]

| ID | 시나리오 | 합격 조건 |
|---|---|---|
| R01 | 비운영자가 목록 RPC 직접 호출 | 대상 원본 데이터 반환 없음, 허용 이전 고비용 읽기 없음 |
| R02 | 읽기 운영자가 회수/개별 지급 호출 | 거절, 자산/발송 큐 변화 없음 |
| R03 | 미리보기 후 권한 철회 | 미적용 작업 실행 거절 |
| R04 | 실행 후 운영자 권한 철회 | 신규 효과는 금지, 기존 결과 감사 복구 가능 |
| R05 | A의 preview로 B 계정 변경 시도 | 거절 |
| R06 | 다른 운영자 cursor/operationId 조회 | 권한 범위를 넘는 정보 없음 |
| R07 | ProfileCode와 UserId를 바꿔 입력 | 잘못된 저장소/수신자 변경 없음 |
| R08 | 동명 원정대 2개 | 계정코드로 정확히 구분 |
| R09 | 한글/공백/혼합 대소문자/긴 이름 | 정의된 검색 의미 일치, 문자열 렌더링 주입 없음 |
| R10 | 접속하지 않는 구계정 포함 목록 | 백필 대상에 포함, 미확인/실패 수 표시 |
| R11 | 첫 페이지 뒤에만 필터 일치 계정 존재 | 전체 검색 완료 결과에 포함 |
| R12 | 검색 중 실패/중단 | 정확한 전체 건수/완료를 거짓 표시하지 않음 |
| R13 | 요약이 오래된 계정 회수 | 최신 검증 수행; 과거 수치만으로 차감 안 함 |
| R14 | 21개 이상 대원·교관·장비 | 마지막 페이지까지 모두 조회 가능 |
| R15 | A 상세 응답이 B 선택 후 도착 | B 화면/회수 대상에 섞이지 않음 |
| R16 | 조회 전후 persisted domain 비교 | 읽기로 대상 저장값이 바뀌지 않음 |
| R17 | 필수 도메인 누락/손상/미지원 코덱 | 0/빈 인벤토리로 위장하지 않고 쓰기 차단 |
| R18 | 차원결정 회수 | wallet.dimension_crystal만 올바르게 변경; 레거시 필드 혼용 없음 |
| R19 | 메소와 중첩 재료 묶음 회수 | 서로 다른 실제 저장 위치를 같은 transaction으로 변경 |
| R20 | 요청 수량 부족 | 기본 모드 전체 거절; 음수/몰래 부분 차감 없음 |
| R21 | 0/음수/소수/매우 큰 수량 | 서버 입력 검증 거절 |
| R22 | 같은 template 장비 여러 개 | 지정 instanceId만 회수 |
| R23 | 장비 옵션/각인/강화 | 원본 인스턴스가 감사기록에 누락 없이 존재 |
| R24 | 장착 장비 회수 | 실제 참조 전부 정리 또는 안전 거절 |
| R25 | 탐험/거래/정산 중 장비 | 승인 없는 강제 삭제/다른 유저 영향 없음 |
| R26 | 두 운영자의 동시 회수 | 실제 계정 경계에서 재검증, 초과 회수/이중 사용 없음 |
| R27 | INTENT 저장 실패 | 대상 effect 0 |
| R28 | EXECUTION_PREPARED 저장 실패 | 대상 effect 0 |
| R29 | target transaction 일부 ACK/timeout | 완료로 오판하지 않음, 기존 unsafe gate 유지 |
| R30 | effect 확정 후 actor 결과 저장 실패 | APPLIED_AUDIT_PENDING, 같은 자산 재회수 0 |
| R31 | 클라이언트 응답 유실 후 재전송 | 같은 operationId, effect 1회 |
| R32 | 운영자 UI 닫기/로그아웃 | durable 작업·감사 복구 소실 없음 |
| R33 | 다른 인스턴스 hint 유실/중복 | 영구 업무 근거로 복구, hint만으로 지급 없음 |
| R34 | 오프라인 예약 후 로그인 | RequestReady 우회 없이 정상 hook 경계에서 적용 |
| R35 | 예약 후 resetEpoch 변경 | 재검토/거절, 새 상태에 구승인 적용 없음 |
| R36 | 취소와 실행 예약 경쟁 | 취소 가능 경계를 명확히 지킴, 모호한 경우 UNKNOWN |
| R37 | 새 수신자 queue 최초 생성 | Missing-key/CAS 동작을 계약대로 처리; 기존 타 발송 덮어쓰기 없음 |
| R38 | 발송 승인 후 template 수정 | frozen 보상 내용 유지 |
| R39 | 우편 큐 등록만 완료 | CLAIMED/지급 완료로 표시하지 않음 |
| R40 | 우편함 full/배달 ACK 실패 | 나중에 정확히 배달, 중복 우편/지급 없음 |
| R41 | 오래된 단기 receipt가 제거된 delivery 재전송 | 영구 delivered receipt로 중복 무효 |
| R42 | Claim/ClaimAll/새 clientActionId 반복 | 같은 우편 권리가 한 번만 지급됨 |
| R43 | ClaimAll에 운영 우편 다수 | receipt batch 포함 키·바이트 한도 준수, 부분 수령 성공 위장 없음 |
| R44 | 수령과 revoke 경쟁 | 한쪽 확정 상태에 따름; 수령 후 revoke가 자동 회수하지 않음 |
| R45 | 로그에 비밀/태그/제어문자 입력 | 정책에 따른 안전한 기록·렌더링 |
| R46 | 감사 기록 50개/7일 초과 | 지정 기간/ID로 조회 가능, 기존 피드 제한에 잘리지 않음 |
| R47 | 게임 초기화·계정 정리 | opsadm/opsreceipt 보존 정책 준수 |
| R48 | 감사/receipt/summary 용량 초과 | 필수 기록 누락 없이 차단·지연, 정상 효과 재실행 없음 |
| R49 | ResourceExhausted | 즉시 무한 재시도/로그 폭주 없음 |
| R50 | ×4 탐험 + 운영자 다중 조회/회수/보상 | 공식 독립 그룹별 여유 기준 충족, 측정 범위 명시 |

### 19.1 기존 회귀와 함께 확인할 지점

현재 존재하는 `tools/msw/tests/storage/operator_account_inspection_regression.py`, `tools/msw/tests/economy/personal_mail_ack_regression.py`를 시작점으로 삼는다. 테스트 파일의 실제 실행 진입점을 확인한 후 실행하며 명령줄을 추측하지 않는다.

추가 테스트는 권한/검색/회수/receipt/우편/초기화/비용별로 책임을 나눈다. 기존 시뮬레이터·DB 최적화 회귀를 통과시키기 위해 guard를 축소하거나 합성 성공 값을 넣지 않는다.

### 19.2 증거 포맷

각 증거에는 수행한 입력, actual cwd, 소스 버전·변경 파일 hash, 카탈로그 버전, 환경, 시작/종료, 실제 실행 명령, stdout/stderr, exit code, 적용 전후 DB 키/버전/수량, 운영자 감사 키, target receipt key를 포함한다.

운영 UI에서 보이는 성공만으로 인수하지 않는다. 원본 저장 키와 effect/audit 상태가 맞는지 직접 대조한다. 실제 사용자 개인정보는 테스트 증거에서 불필요하게 복제하지 않는다.

---

## 20. 배포·전환·롤백

### 20.1 기능 플래그

신규 플레이어 조회, 개별 보상, 재화 회수, 장비 회수, 장착 장비 회수, 예약 실행을 각각 켤 수 있게 한다. 회수·보상은 감사/영수증 기능이 활성화·정상인 경우에만 켜진다.

기능 플래그를 끌 때 **새로운 효과 제출은 중단하지만 이미 커밋된 효과의 감사 결과 복구는 유지**한다. 작업 상태를 통째로 지우거나 완료로 바꾸지 않는다.

### 20.2 안전한 출시 순서

읽기 전용 내부 공개 → 백필/검색 검증 → 감사 영수증 기반 공개 → 제한된 운영자 개인 우편 → 소량 재화/중첩 회수 → 비장착 장비 → 안전한 장착 해제와 예약 경로 순으로 확장한다.

최종 사용자 요구의 완료 판정은 마지막 필요한 단계까지 통과한 뒤 한다. 읽기 표만 열린 상태를 “운영 관리 시스템 완성”이라고 보고하지 않는다.

### 20.3 구버전 호환

구형 템플릿-only mail 큐와 기존 공용 audit는 읽기 호환을 유지한다. 새 audit schema를 읽을 수 없는 구버전 서버가 새 운영 효과를 수행하지 못하게 최소 지원 버전/기능 정책을 둔다.

저장소 키의 스키마를 내리는 방식으로 rollback하지 않는다. 새 mutation 기능을 끄고 조회와 감사 복구를 유지하는 방향이 기본 rollback이다. 이미 회수한 자산은 승인된 보정 작업 외에는 되돌리지 않는다.

---

## 21. 최종 완료 체크리스트

다음 조건을 모두 만족해야 사용자 요청의 구현이 완료된 것이다.

1. 원정대명/계정코드 검색과 재화·레벨·시설 복합 필터가 전체 검색 범위를 대상으로 동작한다. 부분 검색과 오래된 요약을 명확히 표시한다.
2. 계정 행을 선택해 대원·교관·장비·중첩 아이템을 전체 페이지로 확인할 수 있다. 20개 샘플 제한이 남아 있지 않다.
3. 현재 프로젝트의 ProfileCode/UserId, 실제 재화 저장 위치, 시설/교관 구조를 정확히 사용한다.
4. 회수는 승인된 자산만 대상으로 하고 수량·인스턴스·참조·진행 중 상태를 실행 직전에 검증한다.
5. 운영자 **본인 UserDataStorage**에 사전 의도와 정확한 결과가 저장된다. 공용 로그나 콘솔 로그만으로 대신하지 않는다.
6. 필수 사전 감사 저장을 확인하지 못하면 자산 변경과 새 보상 발송이 발생하지 않는다.
7. 대상 자산 변경·우편 수령과 target receipt가 같은 정상 계정 트랜잭션에 들어간다.
8. 실행 결과가 불명확하거나 결과 감사가 지연되면 명확한 상태를 보이며 중복 실행하지 않는다.
9. 개인 보상 우편은 발송 당시 보상 내용이 고정되고 QUEUED/DELIVERED/CLAIMED를 구분하며 운영자 이력에서 추적할 수 있다.
10. 기존 개인 지급 명령·일괄 발송 경로가 새 감사 경계를 우회하지 않는다.
11. 조회가 대상 데이터를 바꾸지 않고 신규 플랫폼 세션 소유권/lease 시스템이 없다.
12. ×4 정상 플레이에 운영 기능을 더한 독립 크레딧 그룹별 수요가 실제 측정에서 합격 정책을 만족한다.
13. 원본 게임 초기화/아카이브가 필수 감사·중복 방지 기록을 지우지 않는다.
14. 실행한 검증과 미실행 검증이 구분되고, 실제 Maker/가능한 게시 통합을 확인했다.

---

## 22. 구현 전 확정해야 할 기술 검증 항목

아래는 모호한 요구 때문에 사용자에게 작업을 다시 되묻기 위한 목록이 아니다. 구현자가 현재 공식 계약과 소스로 확인해야 할 좁은 기술 항목이다.

| 항목 | 확인 방법 | 미확인 상태의 안전한 동작 |
|---|---|---|
| MSW 최신 함수 그룹별 크레딧 공식 | 공식 문서와 프로젝트 계측 규칙 대조 | 수치 여유를 임의 선언하지 않고 조회/백필 제한 |
| GetPages 및 정렬 cursor 수명/일관성 | 네이티브·공식 문서 확인 | 불투명 객체를 영구 token으로 저장하지 않음 |
| UserDataStorage 문자열 키 식별 계약 | 현재 ProfileCode 저장 경로·공식 사용자 해석 대조 | 기존 키 체계 유지, 별칭/레거시 미확인 계정 쓰기 금지 |
| Missing-key UpdateAndWait/CAS 동작 | 문서화된 반환 계약 및 정상 Maker 최소 테스트 | 초기화 성공을 가정하지 않고 발송/업무 게시 미확정 |
| 최초 shared job/summary 생성 경쟁 | unique 업무 생성/조건부 갱신 경로 검증 | SetOnce 이름만 믿지 않음; 불확실 초기화 무조건 재전송 금지 |
| 거래 예약/장비 참조의 실제 소유 도메인 | 현 Inventory·시장·장착 소스와 fixture 대조 | 관련 자산 회수 비활성 |
| MSW 표시명/과거 접속값의 권위 | 확인 가능한 API·저장 필드 확인 | 미확인 표시, 이름 검색 coverage 안내 |
| 일반 초기화와 receipt 보존 | 현재 reset/cleanup 대상 키 검사 | 전체 UserDataStorage 삭제 경로를 운영 UI에 제공하지 않음 |
| 개인 mail/ClaimAll 크기 경계 | 최대 정상 mailbox와 receipt batch 직렬화 측정 | 저장 전 차단, 일부 성공 위장 금지 |
| 은퇴/교관/시설 포인트 개편 | 관련 dirty 소스와 개편 계획 대조 | 현재 원본을 읽되 레거시/미지원 상태 구분 |

공식 포털의 API 및 DataStorage 활용 페이지를 온라인으로 조회했으나 일부 페이지는 본문이 도구에 제공되지 않았다. 따라서 본 문서의 MSW 메서드 상세는 **프로젝트에 포함된 네이티브 선언과 실제 호출 코드**를 근거로 삼았다. 로컬 p1073 문서는 2026-07-09 수집본이며 포털의 최신 페이지 메타데이터와 날짜가 다르다. 최신 수치와 미기재 동작까지 검증된 것으로 취급하지 않는다.

---

## 부록 A. 코드 근거 목록

아래 경로의 기준은 프로젝트 루트 `/dungeonexplorers`다. 전체 경로가 길어 본문에서는 S 번호를 사용한다. 라인은 조사 당시 기준이다.

| ID | 경로·라인 | 확인 사항 |
|---|---|---|
| S01 | `RootDesk/MyDesk/Operator/UI/OperationsAdminUILogic.mlua:96–135,192–215,484–561` | 기존 계정 입력창·명령 진입·비동기 응답 대상 검사 |
| S02 | `RootDesk/MyDesk/Operator/Application/OperatorDataExplorerLogic.mlua:39–113,148–188` | 저장소 열거·5개 단위 요약·owner 확인·비원자 persisted export |
| S03 | `RootDesk/MyDesk/Operator/Application/OperatorAccountInspectionLogic.mlua:81–104,142–187,248–272` | 컬렉션 샘플 제한과 persisted domain projection |
| S04 | `RootDesk/MyDesk/Operator/Application/OperatorCommandLogic.mlua:118–153,175–193,272–324` | 개인 mail handler·감사 전후·권한·역할 |
| S05 | `RootDesk/MyDesk/Operator/Storage/OperatorAuditStorageLogic.mlua:4–78` | global audit·일별 한도·최근 조회·행위 상세 부족 |
| S06 | `RootDesk/MyDesk/Mail/Storage/PersonalMailQueueStorageLogic.mlua:3–54`; `RootDesk/MyDesk/Mail/Application/PersonalMailDeliveryLogic.mlua:24–35,94–148,152–241` | UserId 큐·templateId 지연해석·단기 영수증·인입/ACK·정상 로그인 |
| S07 | `RootDesk/MyDesk/Operator/Application/OperatorBulkMailLogic.mlua:74–159` | 고정 대상·템플릿 검토·UNKNOWN·큐 증거 확인 |
| S08 | `RootDesk/MyDesk/Shared/Persistence/PlayerSaveCoordinatorComponent.mlua:17–81,232–280,360–435` | 작업 직렬화·추가 receipt·journal·키 수·unsafe commit |
| S09 | `RootDesk/MyDesk/LiveOps/Storage/LiveOpsJournalStorageLogic.mlua:5–71,85–135` | 실제 balance delta journal·같은 Transact·외부 ACK 후 삭제 |
| S10 | `RootDesk/MyDesk/Shared/Storage/SharedStorageLogic.mlua:65–131,183–217,235–294` | ProfileCode 계정 접근·목록 API·global audit·SetOnce 실제 의미·CAS |
| S11 | `Environment/NativeScripts/Service/DataStorageService.d.mlua:124–137`; `Environment/NativeScripts/Misc/UserDataStorage.d.mlua:2,30–43,70–133`; `Environment/NativeScripts/Misc/SortableDataStorage.d.mlua:2,80–93` | native 접근·Maker 분리·Batch/Transact·tag·정수 정렬 |
| S12 | `RootDesk/MyDesk/Mail/Application/GeneralMailLogic.mlua:6–65,115–179` | 배달시 템플릿 복사·제한된 지원 영수증·장비 template 지급·Claim/ClaimAll 원자성 |
| S13 | `Docs/Operations/MSW_Responsibility_Boundary.md:3–34` | 자체 세션/lease 금지·기존 업무 보호·검증 책임 |
| S14 | `RootDesk/MyDesk/Data/Catalogs/ResourceLedgerData.csv:1–108` | GOLD/WALLET/STACKABLE 분리·실제 자원 ID·레거시 항목 |
| S15 | `RootDesk/MyDesk/Player/PlayerCoreDataComponent.mlua:28–72`; `RootDesk/MyDesk/Player/Domain/ExpeditionProgressionDomainLogic.mlua:5–49` | 계정 식별·원정대명·expeditionProgression·에너지 상한 초과 지급 |
| S16 | `RootDesk/MyDesk/Facility/Policy/FacilityStatePolicyLogic.mlua:28–37,109–158`; `RootDesk/MyDesk/Facility/Domain/FacilityStateDomainLogic.mlua:17–56` | 시설 저장값·교관·기여 포인트·scout/clinic upgrade 경로 |
| S17 | `RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv:2–14`; `Docs/plan/Retirement_Instructor_Unification_Plan.md:3–5,17–38,104–108` | 13도메인·PendingJobs lifecycle·은퇴/교관 개편과 문서 상태 구분 |
| S18 | `RootDesk/MyDesk/Operator/Policy/OperatorAuthorizationLogic.mlua:13–45`; `RootDesk/MyDesk/Operator/Storage/OperatorRosterStorageLogic.mlua:6–19` | published roster·stale 거부·read-only fallback |
| S19 | `Docs/MapleStoryWorldsOfficialDocs/docs/03-effective-msw/p1073.md:299–355,477–487,677–684,776–895` | 로컬 공식 미러: 오류·연관 데이터·크레딧·UI 제한·퇴장 저장 |
| S20 | `RootDesk/MyDesk/Shared/Persistence/PersistenceUnitOfWorkLogic.mlua:11–43,70–105` | participant 검증·atomic commit·실패 메모리 복원 |
| S21 | `RootDesk/MyDesk/Shared/Networking/GameRequestBridgeOperatorLogic.mlua:49–79` | 인증된 명령 실행/읽기 요청 경계 |

특정 라인이 이후 변경되면 이름과 책임을 기준으로 다시 위치를 찾고 현재 소스를 우선한다. 기존 안전 계약을 약화시켜 문서의 예시 API 형태만 맞추지 않는다.

## 부록 B. 외부 1차 근거

본문의 설계는 아래 보안/저장 원칙을 참조했다. 제안한 클래스명·상태명·임계값은 이 문서의 프로젝트 설계이며 외부 표준의 필수 API라고 주장하지 않는다.

- **W01 — OWASP Authorization Cheat Sheet.** 최소 권한, 기본 거부, 매 요청의 서버 측 권한 검사.
  출처: `https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html`
- **W02 — OWASP Logging Cheat Sheet.** 구조화된 사건 정보, 민감정보 제한, 로그 접근 보호 및 검증.
  출처: `https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html`
- **W03 — OWASP Transaction Authorization Cheat Sheet.** 승인할 거래 내용과 실제 거래의 결합, 변경 시 승인 무효화, 단계별 검증.
  출처: `https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html`
- **W04 — AWS Prescriptive Guidance, Transactional outbox pattern.** 업무 저장과 결과 전달의 분리 실패, 동일 저장 경계의 outbox와 중복 소비 방지.
  출처: `https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html`
- **MSW 공식 API/문서 확인 경로.** 최신 제한과 누락된 계약은 구현 시 다시 확인한다.
  `https://maplestoryworlds-creators.nexon.com/ko/apiReference/Services/DataStorageService`
  `https://maplestoryworlds-creators.nexon.com/ko/apiReference/Misc/UserDataStorage`
  `https://maplestoryworlds-creators.nexon.com/ko/docs/?postId=1073`
  `https://maplestoryworlds-creators.nexon.com/ko/docs/?postId=1044`

## 부록 C. 후속 구현 에이전트용 작업 지시

이 문서를 다시 요약하거나 계획서를 재작성하는 것으로 끝내지 않는다. 먼저 현재 프로젝트 AGENTS와 MSW 책임 경계를 읽고, 본문 코드 근거를 현재 소스와 대조한다. 사용자 다른 작업의 dirty 파일을 보존하고 무관한 시뮬레이터/DB 최적화 작업으로 범위를 넓히지 않는다.

단계 A부터 진행해 실제 실행 가능한 읽기 전용 표와 전체 상세를 만들고, 감사/영수증 기반을 먼저 인수한 다음 회수·개별 보상 효과를 활성화한다. UI 성공 로그만으로 끝내지 말고 운영자 UserDataStorage의 감사 원본, 대상 영수증, 원본 자산 변경을 대조한다.

전체계정 열거 불가 가정, UserId/ProfileCode 혼용, 기존 20개 샘플 재사용, summary 값만으로 차감, 기존 BatchSet을 교차 계정 transaction처럼 사용, 없는 CAS 초기화 계약 가정, 자체 세션 lease 도입, audit 저장 실패 무시, UNKNOWN 재발송, 템플릿 수정으로 보상 변경, 오래된 영수증의 중복 허용, 원본 로그 삭제로 성공 처리하는 구현은 금지한다.

각 단계마다 실제 수정 파일·실행한 테스트·확정된 결과·미확인 항목을 남긴다. 현재 문서에 제시한 시도/시간/행 수 등의 시작값은 정책 제안이며 실측과 현재 API 계약에 따라 조정하되, 필수 감사·원자성·권한·실패 구분 기준을 낮추지 않는다.
