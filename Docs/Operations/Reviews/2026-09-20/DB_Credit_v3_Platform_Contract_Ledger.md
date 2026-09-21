# DB Credit v3 — Platform Contract Ledger / R1 Native-Ready Handoff

작성일: 2026-09-20  
대상: `C:\DungeonExplorers`, `feature/ui4` 현재 작업 트리  
초기 검수 HEAD: `52245812b75e176479163bd271e3b15d34f2f47a`; 후속 관측 HEAD: `059cbf1e1926706be7347e37678469095137fb00`; 재개 시 관측 HEAD: `a105b5c3d954bfc3c64a488d75987829b83293ac`  
상태: **R1 문서 준비 완료 / native 검증은 미실행(UNPROVEN)**

이 문서는 DB Credit v3의 실제 Maker/native 검증 전에 무엇을 확정 사실로 사용할 수 있고 무엇을 아직 추정하면 안 되는지 고정한다. 이 문서 작성 자체는 DataStorage 호출, 운영 DB 쓰기/삭제, 결제, 배포, 플레이 테스트를 승인하거나 실행하지 않는다. 제품 writer gate도 변경하지 않는다. 특히 `LiveAutoExplorationApplicationLogic.InlineSessionWritesEnabled`의 현재 기본값 `false`를 유지한다.

**책임 경계 정정:** `Docs/Operations/MSW_Responsibility_Boundary.md`의 2026-09-20 사용자 결정이 첨부 v3의 자체 계정 세션 잠금/플랫폼 장애 실증 요구보다 우선한다. 아래 N07은 플랫폼 내부 fencing 재구현이나 강제 장애 재현을 요구하지 않는다. 현재 코드가 동기 UserLeave 저장·정상 재접속 API 계약을 올바르게 사용하는지, 불확실 저장 뒤 위험한 덮어쓰기를 막는지를 확인한다. MSW 내부 세션 소유권은 플랫폼 책임으로 남긴다.

## 1. 판정 등급

| 등급 | 의미 |
|---|---|
| `CURRENT_REPO` | 현재 프로젝트 코드에서 직접 확인한 정적 사실. 실제 MSW native 동작을 증명하지 않는다. |
| `ARCHIVED_MODEL` | 2026-07-09에 로컬 보존된 MapleStory Worlds 공식 문서/API 본문에서 읽은 계약. 최신 온라인 본문과 일치한다고 가정하지 않는다. |
| `ONLINE_SHELL_ONLY` | prime이 2026-09-20 실제 온라인 페이지를 열어 제목/탐색/갱신일만 확인한 상태. 상세 본문은 회수하지 못했으므로 계약 근거로 사용하지 않는다. |
| `UNPROVEN_NATIVE` | 실제 Maker/출시형 native DataStorage 또는 다중 인스턴스에서 확인해야 하는 항목. 호스트 포트/주입 테스트 성공으로 닫지 않는다. |

`PROVEN`이라는 표현은 이 문서에서 native 항목에 사용하지 않는다. native 실행은 이번 범위에서 하나도 수행하지 않았다.

## 2. 공식 문서 탐색 결과와 버전 경계

로컬 Docs 탐색 인덱스의 정확한 경로는 다음과 같다.

- `Docs/MapleStoryWorldsOfficialDocs/TASK_MAP.md:225-228` → `docs/01-basic/p1044.md` **DataStorage 사용량 제한 알아보기**, `docs/01-basic/p1045.md` **DataStorage 사용량 제한 활용하기**.
- `Docs/MapleStoryWorldsOfficialDocs/KEYWORD_INDEX.md:60,83,127,154,236,292` → `GetUserDataStorage`, `DataStorageService`, `UserDataStorage`, `GlobalDataStorage`, `GetSortableDataStorage`, `SortableDataStorage`의 관련 문서 연결.
- API 심볼 인덱스 `Docs/ApiReference/_meta/symbols.jsonl`에서 현재 보존 ID는 `DataStorageService=p309`, `GlobalDataStorage=p708`, `SortableDataStorage=p710`, **`UserDataStorage=p716`**이다. `p714`는 `Tweener`이므로 UserDataStorage 후보가 아니다.
- 정확 API 파일은 `Docs/ApiReference/api/services/p309--datastorageservice.md`, `api/misc/p708--globaldatastorage.md`, `api/misc/p710--sortabledatastorage.md`, `api/misc/p716--userdatastorage.md`다.

로컬 보존본은 `Docs/MapleStoryWorldsOfficialDocs/README.md:13-33`에 설명된 캡처 지식 베이스이며, p1044/p1045의 로컬 front matter는 2026-07-09 캡처다. 반면 prime이 이번 인수 과정에서 실제 온라인 페이지를 열어 확인한 shell metadata는 p1045 `2026-08-18`, p1044 `2026-08-20`, UserDataStorage `2026-03-25` 갱신 표시였다. 온라인 상세 본문은 각각 제목/탐색/갱신 정보 수준만 회수되었으므로, 아래 수치 계약은 최신 native 계약이 아니라 **ARCHIVED_MODEL**로만 사용한다.

## 3. ARCHIVED_MODEL — DataStorage 용량과 Credit 모델

아래 표는 로컬 보존 p1044/p1045의 공식 본문을 옮긴 운영 모델이다. 최신 온라인 본문이 더 새로우므로 native gate에서 재확인이 필요하다.

### 3.1 용량

근거: `Docs/MapleStoryWorldsOfficialDocs/docs/01-basic/p1045.md:179-190`.

| 항목 | ARCHIVED_MODEL |
|---|---:|
| DataStorage name | 1~64 UTF-8 bytes |
| key | 1~100 UTF-8 bytes |
| tag | 0~64 UTF-8 bytes |
| version | 0~64 UTF-8 bytes |
| `Update*` 새 값 | 0~50,000 UTF-8 bytes |
| `Set*` 값 | 0~300,000 UTF-8 bytes |

문자열 크기는 UTF-8 byte 배열 크기로 계산한다고 보존본에 명시되어 있다. 프로젝트의 checkpoint writer가 280,000-byte 내부 chunk 상한과 최대 8 chunks를 쓰는 것은 **프로젝트 안전 여유/프로토콜**이며, 플랫폼의 한 key 최대치가 280,000이라는 뜻이 아니다.

### 3.2 FunctionGroup별 세계 N 예산

근거: p1044 `274-304`, p1045 `191-203`. p1044 `275`는 월드의 **전체 월드 인스턴스를 한 번에 계산**한다고 설명한다. 여기서 `N`은 native 검증 보고에서 운영자가 기록하는 해당 월드의 접속자 수이며, 그룹을 합산한 하나의 총 예산으로 계산하지 않는다.

| FunctionGroup | 분당 지급 Credit | 최대 누적 | 요청 비용 |
|---|---:|---:|---:|
| Get | `100 + 10*N` | 분당 지급량의 2배 | 값마다 4,000 bytes당 1, 최소 1 |
| Set | `100 + 10*N` | 분당 지급량의 2배 | 값마다 4,000 bytes당 1, 최소 1 |
| Delete | `50 + 2*N` | 분당 지급량의 2배 | 요청당 1 |
| List Sorted | `50 + 2*N` | 분당 지급량의 2배 | 요청당 1 |
| List | `10 + 2*N` | 분당 지급량의 2배 | 요청당 1 |
| List DataStorage | `10 + 2*N` | 분당 지급량의 2배 | 요청당 1 |
| Delete DataStorage | `10 + 2*N` | 분당 지급량의 2배 | 요청당 1 |

FunctionGroup은 같은 그룹의 함수가 Credit을 공유하는 구분 기준으로 설명되어 있다(`p1044.md:279-301`). 따라서 v3 capacity 보고에서도 Get/Set, Delete/ListSorted, List/ListDataStorage/DeleteDataStorage를 서로 더해 하나의 예산과 비교하지 않는다.

### 3.3 4,000-byte, Batch, Transact

근거: p1045 `205-225`.

- 0~4,000-byte 값은 1 Credit이며 존재하지 않는 값 조회도 Credit을 소비한다고 보존되어 있다.
- Key/Tag/Version 크기는 Credit 산식에 포함하지 않는다고 보존되어 있다.
- Batch는 key/value 단위로 비용을 계산한다. 보존 예시는 2,000 + 2,000 bytes 두 값 = 2 credits, 4,000 + 4,500 bytes = 3 credits다.
- `BatchGetAndWait()` 50 keys 예시는 최초 25개 page와 다음 page 요청 시점에 나눠 Credit이 소모된다고 설명한다. `BatchSetAndWait()`는 전달한 key들을 즉시 요청한다고 설명한다.
- **Transact 계열은 대응 Batch 계열보다 2배 Credit**을 소모한다고 보존되어 있다.

### 3.4 함수 그룹 매핑

근거: p1044 `306-372`.

- `BatchGet*` → Get.
- `BatchSet*`, `TransactSet*`, `Update*`, Sortable `Increase*` → Set.
- `BatchDelete*`, `TransactDelete*`, `Delete*` → Delete.
- `GetPages*`, `GetVersions*` → List. Sortable `GetSorted*`/`GetPages*` → List Sorted.
- `DataStorageService.Get*DataStorage()` handle 획득은 None, storage 목록 page 조회는 List DataStorage, storage 자체 삭제는 Delete DataStorage.

## 4. ARCHIVED_MODEL — API surface에서 확인되는 것

`UserDataStorage` 보존본은 `p716--userdatastorage.md:13-29`에서 34개 method를 가진 ServerOnly 저장소로 식별된다. 핵심 method surface는 다음과 같다.

- `BatchGetAndWait`, `BatchSetAndWait`, `BatchDeleteAndWait`: `p716--userdatastorage.md:39-103`.
- 단일 `GetAndWait`, `SetAndWait`, `DeleteAndWait`: `111-169`.
- `TransactDeleteAndWait`와 `TransactSetAndWait`: `183-217`. 보존 API 설명은 한 번에 **최대 20 keys**를 조작한다고 명시한다.
- `UpdateAndWait(expectedValue,newValue)`: `219-241`. 보존 API 설명은 expectedValue 불일치 시 `UpdateApiFailed(2000000)`과 기존 값을 반환한다고 명시한다.
- `SortableDataStorage.IncreaseAndWait`: `p710--sortabledatastorage.md:171-181`은 delta만큼 증가시키고 결과 값을 반환한다고만 설명한다.
- `DataStorageService.GetUserDataStorage(userId)`: `p309--datastorageservice.md:265`의 보존 원문에서 p716 UserDataStorage 반환을 확인할 수 있다.

이 API surface만으로 timeout 이후 commit 여부, partial ACK의 내구성, old submitted write 수명, version retention을 추론하지 않는다.

## 5. 최신 native에서 반드시 미확인으로 남기는 계약

| 항목 | 현재 판정 | 확인 전 금지되는 해석 |
|---|---|---|
| p1044/p1045의 4,000-byte 단위와 FunctionGroup 예산 | `ARCHIVED_MODEL` | 2026-08 갱신 온라인 본문도 동일하다고 단정 금지 |
| 300,000 Set / 50,000 Update 제한 | `ARCHIVED_MODEL` | 최신 native hard limit이라고 단정 금지 |
| Transact 2× Credit | `ARCHIVED_MODEL` | 최신 계측 없이 production capacity를 이 값만으로 PASS 금지 |
| Batch 부분 성공/partial failure | `UNPROVEN_NATIVE` | nonzero code가 전체 미반영 또는 특정 subset 반영이라고 일반화 금지 |
| timeout/cancel/internal error | `UNPROVEN_NATIVE` | 호출자에게 실패가 반환되면 서버 작업도 취소됐다고 단정 금지 |
| `1000005` resource exhaustion | `UNPROVEN_NATIVE` | 다단계 흐름의 앞선 native write까지 미반영이라고 역추론 금지 |
| Delete missing-key / mixed-key 결과, 특히 `BatchDelete 1000002` | `UNPROVEN_NATIVE` | mixed keys 전체 삭제 성공으로 처리 금지 |
| `IncreaseAndWait` 동시성/timeout 의미 | `UNPROVEN_NATIVE` | 읽기-수정-쓰기와 동일/완전 원자라고 추정 금지 |
| 이미 제출된 native write의 플랫폼 내부 lifetime | `PLATFORM_RESPONSIBILITY` | 내부 취소/복제/fencing을 임의 추론하거나 자체 lease로 재구현하지 않는다. 동기 UserLeave API 사용과 불확실 결과 후 게임 저장 차단을 검사한다. |
| DataStorage version 보존 기간/개수 및 Set/Update/Delete/Transact와의 관계 | `UNPROVEN_NATIVE` | `GetVersions*` 존재만으로 특정 retention/rollback 계약을 가정 금지 |
| MSW admission 및 동기 UserLeave→재접속 경계 | `PLATFORM_RESPONSIBILITY / CURRENT_REPO_USAGE` | 현재 제품에는 custom durable lease와 instance-local owner table이 없다. 공식 문서의 UserLeave 사용 계약에 맡기며 플랫폼 내부 장애 실증을 일률적인 출시 조건으로 추가하지 않는다. 과거 `account-session:v1`은 읽거나 변경하지 않는다. |

## 6. CURRENT_REPO — account writer와 application-level session state inventory

이 절은 **현재 코드 연결만** 기록한다. 아래 연결이 native N07 fencing을 증명하지 않는다.

### 6.1 공통 상태와 일반 요청

현재 `PlayerDBManagerComponent`는 `RequestReady`, `UnsafeSession`, `LoadComplete`, `LoadSucceeded`, `IsLoading`을 저장한다. 이전 구현에 있었던 `SessionToken`/`SessionOwned`는 제거됐다. `PlayerSaveCoordinatorComponent`는 `WriteInProgress`, `OperationInProgress`, `Closing`을 가진다. 이 변경은 동시 진행된 별도 제품 작업이며 이번 DB 비용 측정이 그 안전성을 새로 보증한 것이 아니다.

- RPC queue는 `GameRequestBridgeSupportLogic.mlua:286-317`에서 account별로 직렬화되고, `manager.RequestReady`일 때 `coordinator:RunAccountOperation(...)`으로 들어간다.
- `RunAccountOperation`은 `PlayerSaveCoordinatorComponent.mlua:17-49`에서 기존 operation/write 종료를 기다리고 `Closing` 또는 `RequestReady=false`면 거절하며, callback 전체 동안 `OperationInProgress=true`를 유지한다.
- 일반 UoW `Begin`은 `PersistenceUnitOfWorkLogic.mlua:11-43`에서 `LoadComplete && LoadSucceeded`, coordinator 존재, `WriteInProgress=false`를 요구하고, 참가 component가 descriptor의 실제 owner인지 확인한다.
- UoW `Commit`은 `70-104`에서 변경된 domain만 dirty 처리하고 `SaveDomainsAtomicAndWait` 또는 paid receipt 경로로 한 번 저장하며 실패 시 participant payload를 rollback한다.
- coordinator atomic write는 `PlayerSaveCoordinatorComponent.mlua:249-266,318-422`의 `WriteInProgress` serialization, complete success-key 확인, uncertain 결과 시 `BlockUnsafeSaves`를 사용한다. `GetAtomicOwnerWriteWitness`는 같은 파일 `308-315`에 **server-local submission evidence, never a durable session fence**라고 명시되어 있다.

### 6.2 bootstrap/login

- 현재 `PlayerDBManagerComponent.LoadBootstrapStoragePayloads`는 `PersistenceBootstrapWriteBatchLogic.LoadBootstrapStoragePayloads`에 직접 위임한다. custom `Acquire`/`SessionToken` 설정 단계는 없다.
- **작업 도중 별도 작업에서 session 구현이 두 차례 바뀌었다.** 03:48:51 UTC의 35줄 instance-local admission은 과거 중간 관측이다. 04:17:31 UTC 수정본에서 `PersistenceSessionOwnershipLogic.mlua`는 5줄의 retired compatibility type이 되었고 상태·lifecycle·API가 없다. durable `account-session:v1`뿐 아니라 메모리 owner/token 표도 현재 실행 경로에 없다. 이 외부 변경을 partial-spill 최적화 성과로 합산하지 않는다.
- 후속 파일 읽기에서 확인한 `PlayerDBManagerComponent.LoadAndBootstrap:183-207`은 진입 시 UnsafeSession/Closing을 거절하고 `RequestReady/LoadComplete/LoadSucceeded=false`로 둔다. `SupportFinalizeBootstrapSuccess:334-382`는 로그인 훅 이후 entity와 load 상태를 재확인한다. **모든 yield 이후 재진입 방지가 증명됐다는 뜻은 아니다.** 확인한 파일에 없는 추가 guard 함수나 과거 다른 입력의 테스트를 현재 source 보호라고 기재하지 않는다.
- hydrate/reconcile/login hooks 성공 후에만 준비 상태를 연다는 의도와 실제 모든 late-completion 경계의 검증은 구분한다. 함수명 기준 근거이며 동시 수정 때문에 초기 문서의 line 번호를 현재 번호로 가정하지 않는다.

이전 `schemaVersion=2 / ownershipModel=INSTANCE_LOCAL_V1` probe와 그 15개 통과 기록은 위 중간 구현에 대한 이력이다. 현재 5줄 retired type의 증거로 재사용하지 않는다. 기존 session/backup probe 및 observation regression은 현재 소스와 다시 대조해야 한다. 이전 6회 native lease 비용, 중간 0회 local-admission 비용, 현재 엔진 의존 상태를 서로 덮어 부르지 않는다. Recovery backup 비용·참조 완전성 검사는 별도 경계다.

### 6.3 leave/release

- `PlayerBootstrapLogic.mlua:40-51`은 `UserLeaveEvent`에서 request state를 닫고 `coordinator:FlushOnLeave()`를 호출한다.
- 현재 `FlushOnLeave`는 `PlayerSaveCoordinatorComponent.mlua:53-81`에서 먼저 `Closing=true`, operation/write/load 경계를 최대 30초 drain하고 가능한 dirty save를 수행한 뒤 manager의 `RequestReady/LoadComplete/LoadSucceeded`를 닫는다.
- 현재 `PersistenceSessionOwnershipLogic.Release`는 존재하지 않는다. leave 경로에서 native Update, durable lease 삭제 또는 별도 custom owner 해제를 호출하지 않는다.

이 순서는 게임 업무의 신규 저장을 닫고 UserLeave 핸들러 안에서 저장을 끝내는 application-level 보호다. 이미 제출된 저장의 플랫폼 내부 순서는 MSW 계약에 맡긴다. 우리 코드가 해당 계약을 사용하는지 확인하는 N07과 플랫폼 내부 fencing 자체의 재증명을 혼동하지 않는다.

### 6.4 personal/general mail

- `PersonalMailDeliveryLogic.mlua:5-10`의 현재 poll/reconcile 값은 각각 **5초 / 30초**다.
- 온라인 자동 ingest는 `24-35`에서 `manager.RequestReady`를 요구한 뒤 `RunAccountOperation("PERSONAL_MAIL_INGEST", false, ...)`을 사용한다. mailbox 명시 refresh는 `52-64`에서 bridge가 이미 account operation을 소유했음을 `coordinator.OperationInProgress`로 확인한다.
- ingest는 `214-244`에서 GeneralMail UoW를 먼저 commit한 뒤 shared delivery queue ACK를 시도한다. ACK 실패 후 이미 commit된 mailbox를 rollback하지 않고 receipt/ACK를 deferred로 둔다(`245-269`).
- GeneralMail read/claim 자체도 `GeneralMailLogic.mlua:83-101,105-185`의 UoW를 통해 player domain을 저장한다.

### 6.5 paid purchase

- `CommerceApplicationLogic.mlua:347-371`은 paid callback 진입 전에 `LoadComplete && LoadSucceeded && RequestReady`를 요구하고 `RunAccountOperation("PAID_PURCHASE", true, ...)`로 직렬화한다.
- 실제 grant는 `399-445`에서 Resources + PlayerCore UoW를 만들고 `paidReceipt`를 commit option으로 넘긴다.
- UoW는 paid receipt가 있으면 `SavePaidCrystalAndWait`를 사용한다(`PersistenceUnitOfWorkLogic.mlua:91-99`). coordinator는 receipt를 별도 key로 같은 transaction에 넣고, Resources+PlayerCore+receipt 전체를 `TransactSetAndWait` participant로 구성한다(`PlayerSaveCoordinatorComponent.mlua:242-245,370-400`).

### 6.6 operator

- operator RPC는 `GameRequestBridgeFeatureLogic.mlua:175-209`에서 공통 `RunRequest`로 들어가므로 정상 loaded account에서는 위 `RunAccountOperation` 경계를 공유한다.
- 현재 Maker-only mutation 예인 tutorial reset과 league ticket recharge는 `OperatorCommandLogic.mlua:33-60,74-103`에서 published play를 거절하고 한 domain `SaveAtomicKeysAndWait`를 사용한다.

### 6.7 transfer market

- 시장 RPC들은 `GameRequestBridgeMarketLogic.mlua:11-105`에서 모두 공통 `RunRequest`로 들어간다.
- release reconciliation은 `TransferMarketApplicationLogic.mlua:96-129`에서 load 성공과 `WriteInProgress=false`를 요구하고 PendingJobs outbox ACK를 UoW로 저장한다.
- character release의 local commit은 `250-290`에서 Characters + PendingJobs + Resources를 한 UoW에 묶고, **commit 실패/불확실 시 listing을 취소하지 않는다**. 이후 activation 성공 뒤 outbox ACK가 별도 UoW로 진행된다(`302-350`).
- bid는 Resources에 server-owned intent/debit를 먼저 UoW commit하고, reconcile 결과와 ACK를 다시 UoW로 확정한다(`443-569`).

### 6.8 auto→manual handoff / live checkpoint owner

- 일반 live AUTO step/ACK는 `LiveAutoExplorationApplicationLogic.mlua:646-700`에서 PendingJobs 단일 UoW로 owner를 commit한 뒤에만 old checkpoint/replay를 정리한다.
- takeover는 `713-770`에서 PendingJobs + ActiveRun + Characters, league인 경우 League까지 participant에 넣어 UoW commit한다. cleanup은 commit 성공 뒤 `772-774`에서 실행한다.
- 현재 writer flags는 `PersistencePayloadCodecLogic.mlua:17` `EnableActiveRunV4Writes=true`, `LiveAutoExplorationApplicationLogic.mlua:7,9,11` `ReplaySegmentsEnabled=true`, `ReplayBodyReuseEnabled=true`, **`InlineSessionWritesEnabled=false`**다.

## 7. N02 writer 단계 — inline은 독립 flag

N02 호환성 검증은 기존 A/B/C/D를 유지하되 inline writer를 C에 묶어 자동 활성화하지 않는다.

| 단계 | EnableActiveRunV4Writes | ReplaySegmentsEnabled | ReplayBodyReuseEnabled | InlineSessionWritesEnabled |
|---|---:|---:|---:|---:|
| N02A reader-first | false | false | false | **false** |
| N02B v4 writer | true | false | false | **false** |
| N02C segmented/reuse writer | true | true | true | **false** |
| N02C-inline 격리 후보 | true | true | true | true |
| N02D compatible rollback writer | false | false | false | **false** |

N02C-inline은 별도 native gate다. 이 행의 성공 전 제품 default를 true로 바꾸지 않는다. D는 신형 decoder를 유지한 호환 build를 뜻하며 저장된 v4/segmented/inline 값을 읽을 수 있어야 한다. 구 실행 파일이나 운영 snapshot으로 되돌리는 시험은 하지 않는다.

## 8. Native execution gates N01~N12

모든 행의 현재 상태는 `UNPROVEN_NATIVE / NOT_RUN`이다. 이 문서는 실행 순서와 증거 형식만 준비한다.

| ID | native 실행 관문 | PASS에 필요한 증거 |
|---|---|---|
| N01 | 현재 source refresh/compile/play + 새/기존 account login | mLua compile/type 오류 없음. bootstrap/hydrate→login hooks 완료 전 `RequestReady`가 열리지 않음. 별도 session acquire/lease는 없음. partial/missing account를 빈 계정으로 덮어쓰지 않음. 실제 storage calls/코드/flags 기록. |
| N02A/B/C/D | 동일 격리 account의 writer 단계 호환성 | v3/v4/segmented/replay binding을 단계 전환 뒤 exact logical value로 복원. run/job/item/receipt/RNG/선택 배열 보존. A/B/C/D 실제 server flags를 각 run에 기록. |
| N02C-inline | **독립** inline writer 후보 | 시작 시 flag=false baseline 확인 후 별도 격리 run에서만 true. owner final bytes/credit, physical fallback, reader rollback을 기록. 성공해도 제품 default 변경은 별도 승인/관문. |
| N03 | 작은 전투 + 실제 큰 전투, MOVE/BATTLE/ACK/cold reconnect | no-battle step의 불필요 main write/delete가 제거되는지, battle replay/reference가 exact 유지되는지, ACK/cold read 비용과 추가 지급/피해/추첨 부재를 native calls로 측정. small/large를 분리 보고. |
| N04 | 포착한 유효 session의 native JSON / checkpoint 1~8 chunks | UTF-8 실제 bytes, 각 key 크기, 8-chunk manifest, page read와 exact JSON decode/array order/lastCombatReplay 복원을 기록. 7 closed segments를 넘는 consolidation 및 8 chunks 초과 거절을 별도 확인. 구성 입력은 실제 full play와 분리 표기. |
| N05 | 자동→수동 handoff 전투 ACK 전/후 + 응답 유실/reconnect | PendingJobs/ActiveRun/Characters/(League) 실제 transaction participant, 동일 run/bag/HP/gauge/lock/entry charge, replay/reportFacts 보존. 확정 전투 skip·중복 차감/지급 없음. |
| N06 | 지원되는 native error/partial/timeout/recovery | original native code, success keys/pages, 제출/응답/재접속 순서 기록. 불확실 결과 후 후속 save가 차단되는지 확인. 코드 주입 결과는 별도 host evidence일 뿐 native PASS로 사용 금지. |
| N07 | 동기 UserLeave 저장→정상 재접속과 불확실 결과 처리 | 실제 `OnUserLeave` 안에서 `FlushOnLeave`가 끝나고 새 로그인에서 같은 확정 도메인을 읽는지 확인한다. 분리된 비동기 퇴장 저장·자체 계정 lease/token·과거 lease 순회가 없어야 한다. 불확실 응답 후 후속 위험 저장 차단을 확인한다. 플랫폼 내부 서버 강제 종료/네트워크 분할/분산 fencing 재현은 일률적인 필수조건으로 요구하지 않는다. |
| N08 | personal/general mail same/cross instance hint, duplicate/out-of-order/lost hint, reservation, explicit refresh | 빈 queue의 30s reconcile, 5s read ceiling, due UTC와 throttle ElapsedSeconds를 확인. hint만으로 grant 없음. mailbox commit 후 shared ACK 실패 시 지급/receipt 보존. 기본 disabled 기능을 운영에서 임의 활성화하지 않음. |
| N09 | facility/energy deadline 직전/정확/지난 시각 + reconnect/retry | server UTC 기반 `completeAtUtcMs` 판정, CSV duration/cap 유지, duplicate completion/refund/heal 없음. host OS/운영 server clock 변경 금지. 오래된 fixture를 실제 장기 미접속이라고 표현하지 않음. |
| N10 | market release/bid/close/outbox ACK failure/recovery | server deadline/revision, local UoW와 shared CAS 순서, uncertain outbox retention, release payout/bid debit/refund idempotence. 실제 wallet/auction side effect를 확인한 범위를 분리 보고. |
| N11 | checkpoint/reference GC — replace/compact/delete failure/concurrent read/uncertain owner | live prefix 보존, incomplete delete ACK를 성공 처리하지 않음, owner session load failure 시 main 삭제 보류. `BatchDelete 1000002` mixed-key 의미와 late-write orphan은 native로 별도 확인. 자동 orphan 삭제는 승인되지 않음. |
| N12 | 기존 장비/성장 maintenance UI runtime | 정상 진입/scroll/click, 장비 8열×112 cell과 viewport/selection hit offset을 실제 runtime에서 확인. DB 작업 뒤 UI 회귀가 없음을 확인하되 source authoring/정적 hierarchy를 render PASS로 대체하지 않음. |

N09의 현재 코드 근거는 `FacilityJobApplicationLogic.mlua:76,178,296`의 server `DateTime.UtcNow.Elapsed` 전달과 `FacilityJobDomainLogic.mlua:152-208`의 `startedAtUtcMs/completeAtUtcMs` 비교다. N12의 현재 runtime 대상은 `ExpeditionMaintenanceGridPresenterLogic.mlua`의 `EquipmentGridView`, equipment refresh/selection 경로와 기존 `ui/ExpeditionMaintenanceUI.ui`이며, 이번 ledger에서는 UI를 수정하지 않는다.

## 9. R1 native evidence 기록 형식

각 native gate는 최소 다음 필드를 남긴다.

```text
case ID / source HEAD / dirty-input manifest or hashes
Maker/runtime SDK / isolated environment / account disposal scope
actual server writer flags (including InlineSessionWritesEnabled)
world-wide N used for archived-model comparison
native method / FunctionGroup / keys / final UTF-8 bytes per key
submit -> native response -> page/ACK -> reconnect order
native code / success keys / page state / version evidence
Get / Set / Delete / ListSorted / List / ListDataStorage / DeleteDataStorage separated
logical state before/after: run, job, inventory, rewards, receipts, RNG/IDs, replay refs
PASS / FAIL / NOT_RUN / UNPROVEN and exact reason
evidence log/file path
```

FunctionGroup 비용은 각 그룹별로 비교한다. 반복 dump나 서로 다른 observation generation을 합산하지 않는다. host probe의 `nativeDataStorageExecuted=false` 결과를 native evidence로 승격하지 않는다.

## 10. 운영 금지선과 R1 종료 조건

- 이번 인수는 운영 DB 쓰기/삭제, 실제 결제, 배포, production flag 변경, orphan 자동삭제를 승인하지 않는다.
- native 시험은 승인된 격리 Maker/비공개 환경과 폐기 가능한 계정에서만 진행한다.
- `InlineSessionWritesEnabled` 제품 기본값은 **false 유지**다.
- 실행하지 않은 native 게임 통합 검사는 `NOT_RUN`으로 남긴다. N07의 플랫폼 내부 소유권/장애 처리는 MSW 책임이며 별도 영구 미완료 자체-fencing 과제로 만들지 않는다. local queue·server-local owner witness를 플랫폼 내부 fencing 증명으로 사용하지 않는 원칙은 유지한다.
- p1044/p1045 최신 상세 본문을 회수하기 전에는 로컬 보존 숫자를 `ARCHIVED_MODEL` 이상으로 올리지 않는다.
- R1의 현재 완료 의미는 **native 실행 가능한 계약 ledger와 관문이 준비되었다**는 뜻이다. N01~N12 PASS를 의미하지 않는다.

## 11. 출처 인덱스

플랫폼/보존 문서:

- `Docs/MapleStoryWorldsOfficialDocs/README.md`
- `Docs/MapleStoryWorldsOfficialDocs/TASK_MAP.md`
- `Docs/MapleStoryWorldsOfficialDocs/KEYWORD_INDEX.md`
- `Docs/MapleStoryWorldsOfficialDocs/docs/01-basic/p1044.md`
- `Docs/MapleStoryWorldsOfficialDocs/docs/01-basic/p1045.md`
- `Docs/ApiReference/_meta/symbols.jsonl`
- `Docs/ApiReference/api/services/p309--datastorageservice.md`
- `Docs/ApiReference/api/misc/p708--globaldatastorage.md`
- `Docs/ApiReference/api/misc/p710--sortabledatastorage.md`
- `Docs/ApiReference/api/misc/p716--userdatastorage.md`

현재 코드 근거:

- `RootDesk/MyDesk/Shared/Persistence/PersistenceSessionOwnershipLogic.mlua`
- `RootDesk/MyDesk/Shared/Persistence/PlayerDBManagerComponent.mlua`
- `RootDesk/MyDesk/Shared/Persistence/PlayerSaveCoordinatorComponent.mlua`
- `RootDesk/MyDesk/Shared/Persistence/PersistenceUnitOfWorkLogic.mlua`
- `RootDesk/MyDesk/Player/Application/PlayerBootstrapLogic.mlua`
- `RootDesk/MyDesk/Shared/Networking/GameRequestBridgeSupportLogic.mlua`
- `RootDesk/MyDesk/Mail/Application/PersonalMailDeliveryLogic.mlua`
- `RootDesk/MyDesk/Mail/Application/GeneralMailLogic.mlua`
- `RootDesk/MyDesk/Season/Application/CommerceApplicationLogic.mlua`
- `RootDesk/MyDesk/Shared/Persistence/PaidCrystalReceiptStorageLogic.mlua`
- `RootDesk/MyDesk/Operator/Application/OperatorCommandLogic.mlua`
- `RootDesk/MyDesk/Market/Application/TransferMarketApplicationLogic.mlua`
- `RootDesk/MyDesk/Exploration/Application/LiveAutoExplorationApplicationLogic.mlua`
- `RootDesk/MyDesk/Facility/Application/FacilityJobApplicationLogic.mlua`
- `RootDesk/MyDesk/Facility/Domain/FacilityJobDomainLogic.mlua`
- `RootDesk/MyDesk/Expedition/Presentation/ExpeditionMaintenanceGridPresenterLogic.mlua`

이 ledger에 없는 native 동작은 빈 온라인 본문, 함수명, 현재 호스트 fixture, 코드 주석만으로 보충 추정하지 않는다.
