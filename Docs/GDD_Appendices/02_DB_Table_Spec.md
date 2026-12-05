# 부록 02. 플레이어 데이터 모델과 저장 계약

레벨업 스킬 저장 계약(2026-10-13): Characters schema 1/2와 `pendingLevelUps={schemaVersion=1,count,offersById}`를 유지한다. 신규 `PENDING` 오퍼는 교관 전승에 성공할 때만 기존 offerId의 `SKILL_CHOICE`가 되며 `skillAcquisitionSource=INHERITED`를 기록한다. 무작위 몬스터 후보를 새로 만들지 않는다. 기존 미결 일반·전승 혼합 오퍼는 이전 호환 처리대로 분리하여 두 획득권을 보존하므로 `count`는 미결 처리 건수다. 장착·거절·재시도 영수증은 기존 offerId를 구분한다. 전승 오퍼의 빈 `generalSkillCandidates`는 생략하고 구형 reader의 빈 목록 기본값을 유지한다. `generalSkillId`·`generalSkillId2`는 신규 결과에서 빈 문자열이며, 기존 `skillFailStreak`는 삭제·재사용·초기화하지 않고 보존한다. 저장 키·코덱·스키마 버전은 바꾸지 않는다.

구형 미결 오퍼의 일반 후보 둘은 택일 권리를 보존하고 전승만 분리한다. 일반 오퍼의 `skillChoiceSplitOriginalResult`는 분리 직전 결과 원본, `skillChoiceSplitVersion=1`·`inheritedOfferId`는 분리 표식이며 자식의 `parentOfferId`·`skillAcquisitionSource=INHERITED`가 출처를 기록한다. 완료 기록·기존 장착·경험치·업무 영수증은 바꾸지 않는다. 재실행은 무변경이고 미지원 분리 버전·자식 ID 충돌은 저장을 진행하지 않는다. 텍스트 키 코덱 2/3은 미등록 추가 필드도 보존한다. 롤백은 표준 오퍼를 유지하며 완료된 일반 오퍼와 미결 전승 오퍼를 다시 합치지 않는다.

## 콘텐츠 확장 저장 (2026-09-23)

`SkillCompatibilityData`와 `SkillLegacyPoolData`는 구형 스킬 이관 규칙과 고정 후보 순서만 담는다. 라이브 풀이 늘어도 이 표를 다시 생성하지 않는다. 알 수 없는 소유 스킬 ID는 `CONTENT_REFERENCE_UNRESOLVED`로 로드를 멈추고 앞 대원 저장을 하지 않는다. `ItemUseData`는 사용 종류와 기존 정책 키만 가리키며 잔액은 기존 원장에 남는다. `ContentBuildData` 1행은 콘텐츠 묶음 id와 부분 동결 정책 id다. 진행 중 탐험에 버전이 없으면 `LEGACY_UNKNOWN`이며 현재 상수로 소급하지 않는다. `UniqueSkillEvolutionData`의 `behaviorKey`·`generationEnabled`, `MonsterSkillData`의 `acquisitionEnabled`는 정의 유지와 신규 획득을 분리한다.

## 문의 전용 저장 (2026-09-20)

선택적 클라이언트 첨부는 `diagnosticFormat=3`, `diagnosticsCompact`(500묶음 전체, 최대 420,000바이트), 교체/만료 수치 `diagnosticSummary`로 저장한다. 큰 문의는 전체 JSON 최대 650,000바이트를 40,000바이트 이하 조각과 18,000바이트 이하 목록 헤더로 나누어 네이티브 원자 저장한다. 구형 `diagnostics` 배열은 읽기 호환을 유지한다. 계정 조회는 기존 서버 지급/거래/우편 수령 자료와 별도 구매 ID의 영구 영수증 한 건을 읽을 수 있다. 문의 30일 보관을 게임 영수증 정리 규칙에 적용하지 않는다. Resources.supportReceipts 선택 필드를 기존 저장에 동봉하며 schemaVersion과 원자적 지급 경계를 유지한다.

`SupportInquiryStorageLogic`는 계정 도메인과 별도인 `DE_SUPPORT_INQUIRIES_V1`에 태그 `inquiry`로 단일 문의를 저장한다. 발신 ProfileCode는 서버가 인증한 플레이어에서 얻고 요청 GUID로 같은 문의 재시도를 식별한다. 동의 후 자동 첨부한 접속 기록은 허용 필드만 저장한다. 문의의 `incidentTime`은 선택 문자열(최대 240 UTF-8 바이트)이고, `clientCapturedAtUtcMs`는 첨부한 문의에만 기록하는 미검증 클라이언트 수집 시각이다. 두 필드는 생략 가능한 schemaVersion 1 확장이며 구버전 저장본을 재작성하지 않는다. 분할 저장 헤더/원문과 재시도에서도 보존한다. 30일 만료 시 조회에서 제외하고 실행 중 정리 타이머로 플랫폼 삭제를 수행한다. 저장/페이지/권한/삭제 지연 계약은 [문의 운영 문서](../Operations/Support_Inquiries.md)를 따른다. 문의 실패가 기존 계정 도메인 저장을 차단해서는 안 된다.

## 운영 계정 조회와 감사 기록 (2026-09-20)

운영 계정 조회는 `OperatorAccountInspectionLogic` → `SharedStorageLogic.ReadAccountInspectionKeys`로 지정된 9개 도메인(RunHistory 포함)의 저장본을 읽는다. 선택 구매 ID가 있으면 `PaidCrystalReceiptStorageLogic`로 해당 영구 지급 영수증 한 건을 추가 조회한다. `ACCOUNT_READ` 권한·감사 시작 기록 성공이 선행하며 누락/빈 값/미래 형식을 초기화·이관·저장하지 않는다. 조회 범위와 제한은 `Docs/Operations/Account_Inspection.md`를 따른다. 운영 감사의 새 쓰기는 일일 JSON CAS 대신 MSW 원자 증가 번호와 개별 불변 레코드(`day:<경계>:record:<번호>`, schemaVersion 2)를 사용한다. 기존 일일 schemaVersion 1 기록은 읽기 호환을 유지한다. 계정 저장 schemaVersion은 유지하며 선택적 supportReceipts 필드의 계약은 아래 진단 상세 절을 따른다.

## 탐험 결산 귀속 시각 (2026-09-20)

`settlement.settlementAtUtcMs`는 서버가 결산 보상을 처음 확정할 때 기록하는 Unix epoch 밀리초다. 수동은 `ActiveRun.run.settlement`, 자동은 중단 중 `PendingJobs` 작업의 `settlement`, 완료 후 `job.result.settlement`에 기존 UoW로 저장한다. 재개·중복 요청은 같은 값과 cargo를 사용한다. 자동 완료 시 임시 `job.settlement`는 제거해 중복 저장하지 않는다.

`DUNGEON_CLEAR` outbox의 `occurredAtUtcMs`와 RunHistory의 결산 시각·요약 시각도 같은 값을 사용한다. 저장 전 전부 롤백된 시도는 확정된 결산이 아니므로 다음 시도에서 새 시각을 정할 수 있다. 저장된 중간 결산은 날짜가 넘어가도 기존 시각을 유지한다. 구버전 미완료 결산에 시각이 없으면 첫 재개 시 한 번 기록하고, 구버전 완료 결산의 날짜·보상은 추정해 소급 변경하지 않는다.

> 기술 구현 최우선 계약: [부록 18](18_Technical_Design_Document.md)
> 이 문서는 현재 영구 데이터의 논리 구조와 호환 규칙을 정의한다. 실제 완료 상태는 저장·복구 테스트로 판정한다.

## 1. 저장 권위

```lua
local profileCode = self.Entity.PlayerComponent.ProfileCode
local storage = _DataStorageService:GetUserDataStorage(profileCode)
```

- ProfileCode는 플레이어 저장 컨테이너와 도메인 소유권 식별자다.
- UserId는 현재 접속자와 RPC sender 검증에 사용한다.
- DataStorage 호출은 ServerOnly 영역에서만 수행한다.
- UI와 Client는 저장소를 직접 읽거나 쓰지 않는다.
- 정적 캐릭터·스킬·장비·던전 정의는 UserDataSet에서 읽고 저장에는 ID와 시작 시점 snapshot만 둔다.
- Entity, Component, function, 전체 정적 테이블을 JSON에 직렬화하지 않는다.

## 2. 안정 key

key 이름은 서비스 중 유지하고 구조 변경은 payload 내부 `schemaVersion`으로 관리한다.

| key | 주요 내용 |
|---|---|
| PlayerCore | 최초 생성 상태와 계정 공통 식별·진행 정보. 원정대 공개 identity(`expeditionName`/`emblemId`/`ownedEmblemIds`)도 여기 있다 |
| Characters | 보유 대원, 성장, 부상, 성격, 원정대장 충성도와 외형 식별자 |
| Squads | 탐험용 3인 편성 프리셋 3개 |
| ActiveRun | 계정당 하나인 수동 탐험과 정산 대기 상태 |
| Resources | 재화, 차원 결정 상점·원정대 보급 편의권, 월정액·캐릭터 외형 소유 상태, 튜토리얼 `tutorialState`(flow/step/completed/skipped/grantGeneration/rewardGranted/seenCards), 계정 오디오 `audioSettings`(masterVolume/bgmVolume/sfxVolume), 계정 표시 `displaySettings`(schemaVersion/reducedMotion), 최초 인트로 대기 `introPending`, Maker 다음 탐험 침략 예약 `nextExplorationInvasion`, 월드샵 영수증/중복 지급 방지 기록, 던전 순차 개방 사실 `dungeonProgress{schemaVersion:1, bossClears{schemaVersion:1, <dungeonId>:{atUtcMs, contributionBp}}}`(2026-10-11), 무한의탑 진행 `infiniteTower{schemaVersion:1, highestClearedFloor, lastClearedAtUtcMs}`(2026-10-23) |
| Inventory | 장비·소모품·숙련의 돌 등 보유 상태 |
| PendingJobs | 소대별 자동 탐험과 스카우트·치료·승급·은퇴 작업. 치료 작업은 `lifecycle.jobs[jobId].clinicSlotIndex`(1~5)를 저장. 2026-10-15부터 수령·취소 시각 `claimedAtUtcMs`·`cancelledAtUtcMs`를 기록하고, 수령·취소가 이미 PendingJobs를 다시 쓰는 그 저장에서만 완료(CLAIMED/CANCELLED) 작업을 최근 `PersistenceRuntimePolicyData.LIFECYCLE_FINISHED_JOB_HISTORY_MAX`(20)건만 남긴다. 진행 중·미수령 작업, 방금 끝난 작업, 공적 기록이 아직 `retirementSnapshots`에 남은 은퇴 작업(Characters를 읽지 못하면 모든 은퇴 작업)은 지우지 않는다. 시각이 없는 구형 완료 작업이 먼저 정리된다. 정리된 작업의 재요청은 `JOB_NOT_FOUND`이며 재지급되지 않는다. 로그인 시점에는 정리하지 않는다. 교관 방출은 `lifecycle.instructors[id]`를 삭제하고 그 교관의 `assignments`와 대원의 `instructorId`를 같은 저장에서 비운다. 헤더가 없는 구형 `instructors`·`assignments` 맵은 마지막 항목을 지워도 빈 테이블(네이티브 JSONEncode 거부)이 되지 않도록 v1 헤더를 보충한다 |
| RunHistory | 최근 탐험 정산 기록 최대 20건, 저장 바이트 경고선(warnBytes) 이하 유지 |
| QuestProgress | 공식 퀘스트 진행·주기·보상 수령 상태 |
| AchievementProgress | 업적 진행·주기·보상 수령 상태 |
| GeneralMail | 일반·전역 우편과 읽음·수령 상태 |
| GameplayFactOutbox | 사실 전달·중복 방지용 bounded gameplay fact outbox. 자동 정산은 보상과 동일 commit에 반영 가능 |
| League | 원정대 리그 시즌·순위·고정 상대 로스터·진행권·열린 경기 계약 |
| retiredcareer:v1:<archiveId>:<n> | 로그인 도메인이 아닌 은퇴 공적 기록 쪽 보관함(§5.1). Characters 포인터가 가리킬 때만 존재·조회 |

표시 설정 오류 완화(2026-10-19): `PlayerResourceMigrationSupportLogic`은 알려진 형식의 `Resources.audioSettings`·`displaySettings` 손상에 한해 잘못된 음량/접근성 필드를 기본값 또는 범위 안의 값으로 보정한다. 정상 필드와 추가 필드는 유지하며, 현재 스키마의 경제 영수증 정리를 이 보정 때문에 실행하지 않는다. `AccountMigrationLogic`의 `quarantineKeys`를 받아 `PersistenceBootstrapWriteBatchLogic.AddQuarantineCopies`가 `quarantine:presentation:<GUID>:<physicalKey>`에 정확한 원문을 추가한다. 원문 사본과 보정 계정은 하나의 bootstrap 원자 저장이며 두 ACK가 모두 있어야 로드를 연다. Resources가 PlayerCore와 묶여 있으면 묶음 원문 전체를 보관한다. 복사할 원문이 없거나 키/크기 한도를 넘으면 덮어쓰지 않는다. 일반 계정은 사본을 추가하지 않고 정상 재로드도 다시 보정하지 않는다. 미래 스키마와 경제 데이터 손상은 이 완화 대상이 아니다.


로그인 시 PlayerDBManagerComponent가 구형 키를 포함한 위 13개 논리 도메인 주소를 한 BatchGet으로 조회하고, 저장 묶음을 확장해 메모리 cache를 만든다. 모든 migration과 교차 검증이 끝난 뒤에만 load gate를 연다.

### 계정 저장 묶음 (2026-09-24)

`PersistenceAccountLayoutLogic`이 컴포넌트·registry·UoW의 13개 논리 도메인 계약을 실제 저장 값으로 변환한다. 변환 완료 계정의 권위 있는 루트는 10개다.

| 물리 키 | 포함하는 논리 도메인 |
|---|---|
| `PlayerCore` | `PlayerCore`, `Resources` |
| `QuestProgress` | `QuestProgress`, `AchievementProgress`, `GameplayFactOutbox` |
| 나머지 8개 키 | 각 도메인을 독립 저장. `PendingJobs`도 독립 유지 |

묶음은 schema 1의 `ACCOUNT_BUNDLE_1`이며 각 도메인의 기존 저장 JSON을 내부에 보존한다. 4000바이트 단위 비용이 감소할 때만 `ACCOUNT_BUNDLE_PACKED_8191_1` 압축을 사용한다. 도메인별 schema·검증·쓰기 크기 한도와 묶음 wire/압축 해제 후 원문 280000바이트 상한은 유지한다. `RESILIENCE_TOLERANT_READ_ENABLED`가 켜져 있으면 현재 쓰기 한도만 넘은 기존 멤버는 이 고정 상한 안에서 해독해 반환한다. bootstrap은 해당 영역과 물리 키·업무 의존 영역의 쓰기를 차단하고 `DOMAIN_ISOLATED`로 보고한다. 해독 불가 묶음이나 플래그 OFF는 기존 묶음 전체 격리를 유지한다. 운영 읽기는 확인된 멤버 원문을 열람할 수 있지만 `Prepare`의 쓰기 한도는 완화하지 않으며 부분 저장·기본값 대체·원문 수정은 하지 않는다. 정상 한도 이내 경로는 추가 정책 조회나 DB 호출이 없다. 숫자 원문·null·빈 배열/객체·알 수 없는 필드를 보존한다.

부분 원자 저장이 QuestProgress·AchievementProgress·GameplayFactOutbox 중 하나를 선택하면 PlayerSaveCoordinatorComponent.IncludeBufferedExploration이 나머지 dirty 사실 도메인도 선택해 진행과 ACK를 함께 확정한다. 그 밖의 선택하지 않은 멤버는 마지막 저장 성공본으로 채운다. 관련 없는 미확정 메모리를 같이 저장하지 않는다. 물리 키 성공 ACK는 그 요청에서 선택한 논리 도메인에만 매핑하고, generation이 같은 경우만 dirty를 해제한다. 영수증·opsjournal은 묶음 밖에서 기존 원자 저장에 참여한다.

2026-10-20 미확정 쓰기 자동 복구: 제출 문자열·저널·변경 후 payload·세대를 메모리에 보존하고 전경 확인읽기/반복 wait를 제거했다. 서버 타이머가 10→30→60→300초 간격으로 회당 BatchGet 1회만 확인하며 총 회차 만료로 거래를 버리지 않는다. RequestReady/LoadComplete는 유지하고 제출 물리 키의 모든 논리 구성원만 쓰기 차단한다. 리그는 Resources·League와 묶음 형제, 다른 업무도 실제 참여 키 폐쇄 범위를 사용한다. 독립 영역의 최신 값·dirty·잔액은 유지한다. 완전 ACK 또는 저널을 포함한 모든 동결 값의 일치만 완료 증거다. 확정 뒤 자동 저장 타이머 재개 등 후처리에서 예외가 나면 `writeRecoveryHeld`를 유지하고 후처리만 재개한다. 이미 확인된 결과는 재조회·재전송하지 않는다. 최초 native 호출이 완료된 1000001, 또는 명확히 거절된1000005와 전 키의 이전 값/부재 증거가 모두 있을 때만 같은 문자열을 재전송한다. timeout/exception 뒤 이전 값 조회만으로 늦은 원래 쓰기가 취소됐다고 추정하지 않는다. 충돌·잘못된 조회·세대 변경은 해당 기능을 보호하고 운영 진단으로 보낸다. 퇴장은 타이머를 정리하고 보호 키를 제외한 저장을 UserLeave 안에서 끝낸다. 리그의 안정 저널 `opsjournal:<chest.grantOperationId>`와 선택적 `chestRecovery` 필드는 유지하며 새 로그인은 기존 수령 상태·영수증·저널을 대조하고 보상을 다시 계산하지 않는다. 정상 계정에 quarantine 조회를 추가하지 않는다.

핵심 7영역도 손상·미지원 형식·기존 계정의 누락을 빈 계정으로 만들지 않고 원문 보존/영역 격리한다. 묶음 anchor가 손상되면 구형 shadow 키로 대체하지 않는다. 경제 getter는 격리 중 nil이며 읽기용 항목 사본은 저장·보상 근거로 사용할 수 없다. 알려진 오디오/표시 설정만 규칙별 플래그 ON에서 원문 사본과 함께 수리하며, 기본OFF에서는 원문을 저장하지 않는다. 같은 세션 수리는 원인 revision과 이전 문자열을 다시 확인하고 다른 영역의 dirty·격리를 보존한다. 현재 호스트에서 a23 사본 재로드를 검증했으며 최종 Maker 교차 롤백 리허설은 별도 미실행이다.

`EnableBundleMigrations=true`인 bootstrap은 모든 도메인을 검증한 뒤 기존 물리 원본과 참조 본문을 `account-bundle-20260924` 복구 사본에 보관하고, 두 묶음을 같은 bootstrap 트랜잭션으로 확정한다. 구형 잔존 키는 삭제하지 않지만 묶음이 있으면 읽기 근거로 사용하지 않는다. 손상·알 수 없는 포맷·멤버 누락 시 이전 개별 키로 되돌아가지 않고 로드·저장을 차단한다. 로그인은 호환용 13주소 일괄 조회를 유지하므로 이 변경을 Get 절감으로 계산하지 않는다.

운영 조회·내보내기는 같은 확장 reader를 사용하며 조회 중 변환/저장은 하지 않는다. 원본 보관은 묶음을 풀어 다시 직렬화하지 않고 물리 바이트 그대로 복사한다. writer 플래그를 꺼도 기존 묶음의 reader와 writer는 유지한다. 배포·롤백 서버 모두 이 reader를 포함해야 하며 이전 개별 키를 읽는 구버전으로 되돌리지 않는다.

백업이 지연되면 같은 원본·사본 GUID 키·manifest 문자열과 최종 계정/quarantine/artifact 문자열을 메모리에 보존한다. 사본은 exact readback 뒤에만 완료로 인정하며, manifest 확인 전에는 계정 쓰기를 시작하지 않는다. 기존 계정은 해당 물리 키와 의존 영역만 읽기 전용으로 유지하고 독립 진행을 계속한다. 확정 후 전체 계정을 재로드하지 않으므로 독립 영역의 dirty 진행과 세대가 유지된다. 신규 계정은 이 부분 활성화를 사용하지 않는다. `recovery:account-bundle-20260924`와 schema 1의 기존 사본 형식은 바꾸지 않으며, 사본 충돌/해독 실패는 원문을 덮어써 수리하지 않는다.

### 2.1 영속성 도메인 레지스트리 유지보수

위 표의 실행 원본은 `RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv`다. `PersistenceDomainRegistryLogic`에는 디스크립터 행을 복사하지 않으며, 시작 시 이 데이터셋을 검증하고 내부 cache로 만든다. 기존 코드가 쓰는 `PlayerCoreKey` 등의 공개 프로퍼티는 하위 호환 별칭일 뿐, 순서·컴포넌트·스키마·용량 정책의 원본이 아니다.

| 열 | 의미와 수정 규칙 |
|---|---|
| `sortOrder` | 일괄 load/save 순서. 1부터 전체 행 수까지 중복과 빈 번호 없이 유지한다. |
| `domainKey` | 논리 도메인 PK와 구형 저장 주소. 출시 후 이름 변경·삭제·재사용하지 않는다. 물리 묶음 배치는 `PersistenceAccountLayoutLogic`이 담당한다. |
| `componentType` | `Entity:GetComponent`가 해석하는 `script.XxxComponent` FK. 실제 플레이어 모델에 같은 컴포넌트가 있어야 한다. |
| `schemaVersion` | payload의 현재 schema 버전. 대응 migration과 payload 기본값을 먼저 구현한 뒤 올린다. |
| `legacy` | 구형 일괄 저장 호환 key 여부. 문자열 `true`/`false`만 허용한다. |
| `validate` | hydrate 후 `ValidatePayload` 호출 여부. 문자열 `true`/`false`만 허용한다. |
| `warnBytes` / `maxBytes` | 도메인별 JSON 경고·차단 크기. 양의 정수이고 `warnBytes < maxBytes <= PersistenceRuntimePolicyCatalogLogic의 DataStorage set 상한`이어야 한다. 현재 플랫폼 상한 검증 범위는 30,720~300,000바이트이며 `ActiveRun`은 정상 수동 탐험 체크포인트 실측을 반영해 163,840/196,608바이트를 사용한다. |
| `codecId` | 저장 인코딩 식별자. 기존 TEXT_KEYS_3 alias를 재해석하지 않으며 신규 코덱은 이전 decoder와 함께 도입한다. |
| `lifecyclePolicy` | `PRESERVE`/`SELECTIVE`/`RESET`/`DRAIN`/`REVIEW` 중 필수 값. 향후 리셋 검토 분류이며 실행 명령이 아니다. 누락·오타는 등록 실패다. |
| `enabled` | 레지스트리 포함 여부. 기존 영구 key를 비활성화하려면 먼저 명시적 데이터 migration이 필요하다. |
| `maintainerNote` | 사람이 도메인 소유 범위와 변경 위험을 바로 판단할 수 있는 설명. 비워 두지 않는다. |

새 도메인을 추가할 때는 payload 컴포넌트와 migration·validation, 플레이어 모델 부착, 이 CSV 행, `DataSetManifestData.csv` 선언을 한 변경으로 적용한다. CSV의 `componentType`은 형식과 중복을 시작 시 검사하고, 실제 플레이어 엔티티 FK는 hydrate/collect 및 Play 검증에서 최종 확인한다.

ActiveRun의 현재 writer는 `ACTIVE_RUN_TEXT_KEYS_4`다. v3의 213개 별칭을 같은 순서로 복사하고 41개 필드/키를 추가한 254행 사전이며 논리 schema 1·warn/max 163840/196608바이트는 유지한다. 기존 v2 197행·v3 213행·다른 코덱의 원래 행은 변경하지 않는다. 다음 writer 후보 `ACTIVE_RUN_TEXT_KEYS_5`(268행) 사전도 이미 등록되어 reader가 읽을 수 있지만, `PersistencePayloadCodecLogic.EnableActiveRunV5Writes=false`라 아직 쓰지 않는다. 전체 `PersistenceCodecAliasData`는 1207행 EXACT다(v5를 뺀 939행 + v5 268행). v3 fingerprint 1628085858을 유지하며 v4는 407196009다. v3 저장본은 `CODEC_UPGRADE`, v2는 종전 `LEGACY_CODEC`로 읽고 부트스트랩의 검증된 배치에서 재작성한다. 기존 분할 체크포인트도 읽을 수 있으며 다음 정상 저장에서만 새 형식을 쓴다. 내용 생략·다시 시뮬레이션·보존 한도 축소는 없다. 새 writer 배포 전에 모든 운영 서버의 reader 호환을 확보하고, 롤백 버전도 v4를 읽을 수 있어야 한다.

## 3. 공통 payload 규칙

모든 도메인은 다음 원칙을 따른다.

- `schemaVersion`: JSON 구조 버전
- `dataVersion` 또는 도메인 `version`: 권위 mutation 순서
- `PlayerCore.dataVersion`은 `CoreSchemaLogic`의 양의 정확한 JSON 정수 범위에서만 승인한다. 파싱된 큰 유한 수가 정수처럼 보여도 증가를 표현할 수 없으면 로드 검증을 거절하고 원문을 보존한다.
- 서버 생성 string ID
- bounded action·operation 기록
- localization 문장 대신 안정 ID 또는 message key
- 순차 pure migration
- 잘못된 타입과 깨진 참조는 조용히 덮지 않고 load를 중단

payload는 DataStorage Credit 경계를 고려해 작게 유지한다. replay 전체 tick, 무제한 history, 공개할 필요가 없는 내부 판정값은 저장하지 않는다.

## 4. 최초 계정과 마이그레이션

초기 payload 생성은 `AccountInitializationLogic`, 구버전 변환은 `AccountMigrationLogic`, 기능별 로그인 후처리는 `AccountLoginHookRegistryLogic`이 소유한다. `PlayerDBManagerComponent`는 이들을 조정한다. PlayerCore schema 2의 `resetEpoch`·`paidCrystalLedger`와 별도 `PaidCrystalV1:*` 영수증의 이관·보존 규칙은 [아래 §4.3~4.7](#43-영구-결제-증거와-저장-확장)을 따른다.

### 4.1 최초 계정

시작 대원 변경(2026-10-19)은 신규 계정 생성 외형에만 적용한다. 기본 스탯은 기존 합계 42를 유지하며 `starterRosterRevision`·`starterStatsRevision`을 새로 기록하거나 해석하는 로그인 이관은 없다. 기존 `Characters`의 외형·스탯·성장분과 은퇴·양도 후의 부재 상태를 보존한다. 기존 저장에 선택 필드가 있으면 그대로 통과시키며 값을 추정하여 되돌리지 않는다.

- 시작 대원 3명을 한 번만 생성한다.
- `SquadRuleData`의 현재 정책에 따라 일반 소대 슬롯 1개를 만든다.
- 첫 활성 소대에는 현재 정책의 완성 인원인 시작 대원 3명을 편성한다.
- 나머지 소대는 빈 편성으로 시작할 수 있으며 안정 ID는 `SquadRuleCatalogLogic`이 순서대로 만든다.
- ActiveRun은 `NONE`, PendingJobs는 빈 상태로 시작한다.

### 4.2 기존 저장 호환

- 기존 1소대 저장은 2·3소대 슬롯을 보강한다.
- 기존 단일 자동 탐험은 해당 소대의 PendingJobs 항목으로 옮긴다.
- 구형 소대 ID는 load 시 현재 ID로 변환하되, 이미 진행 중인 Run의 소유 관계를 잃지 않는다.
- migration은 존재하는 캐릭터, 장비, 재화, 정산 결과를 초기화하지 않는다.
- 같은 payload에 migration을 반복 적용해도 두 번 생성하거나 두 번 지급하지 않는다.

### 4.3 영구 결제 증거와 저장 확장

- 기존 ProfileCode UserDataStorage의 13개 논리 도메인을 유지하며 물리 묶음 변환 뒤에는 10개 루트로 저장한다. PlayerCore의 결제 원장은 schema 1 → 2 이관으로 도입했다.
- `PlayerCore.resetEpoch`는 신규 계정에서 0이다. 계정 식별자·영구 결제 정보와 진행도를 구분할 기준이며, 이를 올리는 유일한 실행 경로는 운영자 계정 초기화(`OperatorAccountResetLogic`, 실행마다 +1)다. 초기화 전에 계획된 운영자 작업은 epoch 불일치로 실행되지 않는다. 계약은 [운영 콘솔 §계정 초기화](../Operations/LiveOps_Console.md#계정-초기화-2026-10-03)에 있다.
- `paidCrystalLedger`는 schema 1이다. `receiptCount`, `totalBaseQuantity`, `totalBonusQuantity`, `totalGrantedQuantity`에 구매 당시 확정된 수량을 누적한다. 초회 2배의 추가 지급량도 bonus/total에 포함된다. 무료 보상·현재 잔액·재지급 보상은 이 구매 누계에 합산하지 않는다.
- `Resources.paidDimensionCrystal`(정수, 없으면 0)은 `wallet.dimension_crystal` 총량 중 유료분이다. 무료 = 총량 − 유료이며 별도 저장하지 않는다. 모든 차감 경로와 저장 직전(`PrepareForPersistence`)에 `DimensionCrystalSplitLogic:Settle`이 유료분을 총량 이하로 맞추므로 일반 소비는 무료분부터 줄어든다. 유료분은 월드코인 충전·운영자 FROZEN 우편·현재 발송 기록에서 승인된 활성 전체 우편의 `GrantPaid`로만 늘고, 월정액·스타터 및 유료 전용 상품은 `SpendPaid`로 직접 차감한다. 스타터는 차원결정을 지급하지 않으며 `PlayerCore.starterPackage`에 구매 ID·구매 시각·지불한 유료 가격(`paidPrice`)·무기 수령 여부를 기록한다. 이 값은 구매 누계(`paidCrystalLedger`)와 별개이며, 운영자 유료 보상 우편은 누계에 더하지 않는다. 이 필드 도입 전 잔액은 모두 무료로 취급된다.
- 운영 회수/복원 자산 행에서 WALLET `dimension_crystal`은 무료분, `paid_dimension_crystal`은 유료분을 뜻한다(`DimensionCrystalSplitLogic:GradedBalance/DebitGraded/CreditGraded`). 유료 회수는 총량·유료분을 함께 줄이고, 무료 회수는 총량만 줄인다(무료분 이하만 허용). 운영 조회 요약 `resources.paidDimensionCrystal`도 함께 내려간다. 대량 우편 작업 데이터에는 `crystalGrade`(PAID/FREE/빈 값)와 `crystalAmount`가 저장된다.

- `benefitEpoch`와 `firstPurchaseClaims["product:" .. productId]`는 상품별 초회 수령 상태다. 신규 계정의 epoch는 0이며 운영자 계정 초기화에서 `결제 혜택` 영역을 고를 때만 +1 된다. 영구 영수증과 독립적이다. 향후 이벤트를 다시 열더라도 이전 영수증을 삭제해서는 안 된다.
- 신규 영수증은 `PaidCrystalV1:*` 건별 키로 영구 보존한다. 일반 autosave 목록과 `Resources.appliedOps` 정리 대상에 넣지 않는다. 건당 4,000 bytes, 키 100 bytes를 넘으면 저장 전에 거부한다.
- 영수증은 원래 `purchaseId`, `productId`, `ownerProfileCode`, `baseQuantity`, `bonusQuantity`, `grantedQuantity`, `firstPurchaseBonus`, `purchasedAtUtcMs`, `benefitEpoch`, `resetEpoch`를 보관한다. `purchasedAtUtcMs`는 플랫폼 주문 시간이 아니라 서버 지급 처리 시각이다(현재 콜백은 주문 시각을 제공하지 않음).
- 키는 V1 해시 두 개와 원본 ID 길이를 이용한 조회 인덱스다. 권위는 원본 ID/소유자/상품이 일치하는 영수증이며 해시가 충돌하거나 데이터가 손상되면 덮어쓰기·재지급 없이 거부한다. 키 생성 V1을 변경하거나 ID를 재사용하지 않는다.
- 빈 map도 MSW JSON에 저장할 수 있도록 `firstPurchaseClaims`와 `legacyReceipts`에 `schemaVersion=1` 표식을 둔다. 상품/영수증 키는 `product:`/`receipt:` 접두사를 사용해 메타데이터와 충돌하지 않는다.

### 4.4 이전 결제 증거 이관

`PaidCrystalLedgerLogic.MigrateCore`는 **Resources 마이그레이션/원장 정리 전에** 남아 있는 `worldshop-crystal:*` 영수증과 `worldshop-first:*` 표식을 읽는다. 영수증은 `PlayerCore.paidCrystalLedger.legacyReceipts`의 고정 보관분으로 복사한다. 신규 구매는 이 보관분을 늘리지 않는다. 알려지지 않은 기존 필드는 보존하며 같은 migration을 다시 실행해도 누계를 중복 합산하지 않는다.

이전 영수증의 수량이 손상되면 현재 상품 CSV로 추측하지 않고 로드를 중단한다. 새로 생성되는 계정은 `coverage=COMPLETE`, 기존 schema 1 계정은 `coverage=LEGACY_PARTIAL`이다. 기존 데이터에서는 과거 정리 과정으로 삭제된 영수증이 있는지 증명할 수 없기 때문이다. `LEGACY_PARTIAL`의 합계는 **확인 가능한 금액의 합계**이며 전체 과금액이라고 간주하면 안 된다. 이미 사라진 ID의 과거 중복 콜백도 현재 DB만으로는 판별할 수 없다. 출시 전/리셋 전 플랫폼 결제 로그와 대사해 누락된 증거를 복구하는 별도 운영 절차가 필요하다. 완전성 표식을 임의로 COMPLETE로 바꾸지 않는다.

PlayerCore의 64KiB 경고/128KiB 상한은 이전 30KiB 재화 원장에서 확장된 영수증 보관분을 수용하기 위한 한도다. 새 구매 이력은 별도 키로 증가하므로 PlayerCore에 전체 신규 이력을 모으지 않는다. 전체 영수증 내보내기는 같은 UserDataStorage의 키 목록에서 `PaidCrystalV1:*`를 수집하고 고정 legacy 보관분을 함께 합산한다. 자동 내보내기 도구는 미구현이다.

### 4.5 저장 순서와 실패 격리

계정 첫 조회의 부재 판정: `PersistenceBootstrapWriteBatchLogic`은 성공한 네이티브 BatchGet의 `Value=nil` 및 `KeyInfo.Version="*0"` 조합을 아직 저장되지 않은 키로 처리한다. 반환 목록에서 키가 생략되는 형식도 유지한다. 실제 저장된 빈 문자열·다른 타입·버전 정보 없는 nil은 계속 `ACCOUNT_DOMAIN_STORED_INVALID`로 거절한다. canonical/legacy 양쪽을 확인하며 일부 필수 도메인만 없는 계정은 신규로 만들지 않는다. 저장 키·형식·영수증과 저장 완료 ACK 조건은 바꾸지 않는다.

1. 로그인은 decode → 이전 결제 증거 보존 → domain migration → 모든 도메인 hydrate/의미 검증 → 최종 codec 인코딩 → 크기/20-key 제한 확인 → 변경 키의 단일 트랜잭션 순서다. 하나라도 실패하면 bootstrap 쓰기를 하지 않는다.
2. 일반 저장도 실제 payload의 스키마와 도메인 검증을 통과해야 한다. 일부 도메인의 `validate=false`라도 schemaVersion 일치는 필수다.
3. 구매 콜백은 RPC·월정액 타이머와 동일한 `RunAccountOperation` 경계 안에서 실행하고 영구 영수증을 먼저 조회한다. 첫 결제 성공은 Resources·PlayerCore를 담은 묶음, 영수증, opsjournal의 물리 3-key 트랜잭션으로 확정한다. 모든 키가 확인돼야 성공 ACK를 반환한다.
4. `WriteInProgress`는 실제 저장을, `OperationInProgress`는 외부 대기·UoW 종료까지의 계정 업무를 보호한다. 업무 중 autosave는 건너뛴다. hydrate의 LoadComplete/LoadSucceeded와 외부 요청의 RequestReady를 구분하고, 복구 저장·로그인 훅 이후에만 RequestReady를 연다. `UserLeaveEvent` 안에서 Closing으로 신규 작업을 막고 `FlushOnLeave`가 진행 중 작업을 최대 30초 기다린 뒤 dirty 집합을 재수집해 저장하고 gate를 닫는다. 자체 세션 토큰·소유권 확보/해제·계정 초기화 seed는 사용하지 않는다. MSW의 문서화된 퇴장 저장·재접속 경계를 따르며 플랫폼 내부 서버 관리는 [책임 경계](../Operations/MSW_Responsibility_Boundary.md)에 맡긴다. 게임 저장 실패 처리와 시장·우편 등의 공유 데이터 경합 방어는 유지한다.
5. 원자 저장의 오류·누락 ACK·예외는 저장 여부가 불확실할 수 있다. 검증된 리그 상자 경로는 영향 물리 영역만 보호하고 자동 확인/다음 로드 저널 대조를 사용한다. 그 밖의 미분류 경로는 `BlockUnsafeSaves`로 전체 저장과 로드를 닫는 terminal 처리를 유지한다. 오래된 메모리 rollback 상태를 다시 저장하지 않는다.

### 4.6 데이터 추가와 생명주기 분류

새 챔피언십 라운드 아카이브는 `ChampionsReplayArchiveStorageLogic.CreateRoundArchiveKey`가 계산 시도마다 만든 `CR:<32자리 GUID>` 논리 주소를 쓴다. 계획 해시가 충돌하거나 나중에 시즌 CAS에서 패한 시도의 저장이 먼저 확정된 리플레이를 덮어쓰지 않는다. 원 시즌/경기/라운드와 viewer는 기존 bundle에 유지하며, 물리 `championship-replay:`/part prefix·19-part 한도·원자 저장·코덱은 그대로다. 기존 해시 주소와 `BuildCacheKey` API는 계속 읽고 생성할 수 있으며 기존 기록을 재작성/삭제하지 않는다. CAS 패자의 미참조 아카이브는 남을 수 있고 자동 GC나 운영 DB 정리는 추가하지 않았다. 합성 명단 충돌 및 저장 포트 회귀이며 실제 네이티브 동시 실행의 실측은 아니다.

`ChampionsRewardDomainLogic.GrantChampionsRewardState`는 개인 시즌 완료 영수증을 신규 보상 등급 조회보다 먼저 확인한다. 이미 지급한 등급이 현재 카탈로그에서 퇴역해도 동일 시즌은 중복 완료이며 다시 지급·제목 추가·영수증 변경을 하지 않는다. 중복 응답의 선택적 reward 표시는 저장 영수증의 등급으로 조회하며 퇴역한 항목의 과거 수량은 추정하지 않는다. 아직 지급하지 않은 퇴역 등급은 기존 오류로 거절한다. 기존 Resources 기본값 검증·영수증 형식/보관 한도·신규 지급 원자 저장은 유지한다.

연맹의 저장 `status`는 기존 `ACTIVE`·`DISSOLVED`만 읽으며, 필드가 없는 구형 기록만 기존 ACTIVE 기본값을 보충한다. `ValidateStoredAlliance`가 알 수 없는 상태/손상 타입을 보정·활동 기록·업무 CAS 전에 거절하므로 false를 ACTIVE로 바꾸거나 미래 상태를 활동 가능한 연맹으로 취급하지 않는다. 실패 시 원문·금융 영수증·미수령 보상을 보존하고 별도 자동 상태 변환은 하지 않는다.

연맹 재생성은 기존 `OWNERSHIP_HISTORY_RETAINED` 한도 안에서 가장 최근 권한 변경 사건을 원래 순서로 독립 복사한다. 오래된 형식에 한도보다 많은 사건이 있어도 최신 사건을 먼저 버리지 않으며, 사건의 부가 근거·ownership revision과 기존 금융/주간/상점/전쟁 영수증을 보존한다. 사건 추가 시 오래된 항목부터 정리하는 기존 정책과 동일하며 한도·저장 키·스키마는 변경하지 않는다.

챔피언십 라운드의 `ChampionsMatchRosterDomainLogic.BuildPartyFromPlan`은 선택 명단의 dense 배열과 기존 정규 인원 수를 함께 확인한다. 길이 연산의 마지막 슬롯 뒤에 가려진 구멍이 `ipairs`에서 빠져 불완전한 파티를 확정하는 입력은 거절하며, SubmitRound와 자동 준비는 같은 명단 검증을 사용한다. 정상 3인 명단·동결된 원 대원 ID·중복 및 중상 제외 계약과 저장 스키마는 유지한다. 희소 명단 회귀는 호스트 Lua 입력이며 네이티브 JSON null 해석은 미확인이다.

챔피언십의 legacy `CompactId`·`OperationKey` hash와 기존 등록/영수증 key는 변경하지 않는다. `ChampionsSeasonDomainLogic.Register`는 압축 key를 참가자 신원의 증거로 사용하지 않으며, 기존 등록 key의 소유자와 완료 영수증에 연결된 정확한 owner·등록 ID·league를 확인한다. 다른 참가자의 충돌 key는 기존 `CHAMPIONS_OPERATION_KEY_COLLISION`으로 거절해 동결 명단·미수령 권리·처리 영수증을 덮어쓰거나 남의 완료를 새 참가자의 성공으로 처리하지 않는다. 같은 참가자의 정상 재요청과 기존 한도/기간 계약은 유지한다. 합성 GUID 충돌 입력의 회귀이며 실제 운영 계정의 충돌 발생을 관측한 것은 아니다.

`CHAMPIONS_REPLAY_CHUNKS_1` 아카이브 manifest는 `ReadChampionshipReplayOnce`에서 기존 19개 청크 한도와 payload byte 수·checksum의 유한 정수 계약을 먼저 검사한다. 손상 metadata를 청크 부재 같은 일시 오류로 해석해 추가 읽기를 반복하지 않으며, manifest/청크 원문을 삭제하거나 고치지 않는다. 정상 청크의 batch read·전체 byte/hash 비교·교체 경합 재시도와 구형 plain archive 읽기는 유지한다.

`CHAMPIONS_REPLAY_KEYS_1`의 field dictionary는 `ChampionsReplayArchiveStorageLogic.DecodeArchive`에서 dense 배열임을 먼저 확인한 뒤 모든 문자열·중복과 payload 참조를 검사한다. 희소 배열 뒤의 중복/비문자열 필드가 검사를 건너뛰어 값을 같은 key로 합치는 손상 입력은 nil로 거절한다. 정상 dictionary와 구형 plain archive의 읽기, 원본 필드·청크·checksum·저장 형식은 유지한다. 희소 배열 회귀는 호스트 Lua 입력이며 네이티브 JSON null 해석은 별도로 미확인이다.

챔피언십 시즌 청크 참조의 `count`·`bytes`·`checksum`은 `SharedEndgameStorageSupportLogic.SupportAppendSeasonPartKeys`에서 기존 CoreSchema의 유한 정수 계약으로 검사한 뒤 의존 key를 열거한다. 소수·비유한 수·누락 checksum은 저장소 읽기 전 `SEASON_PART_REF_INVALID`로 거절한다. 정상 참조의 prefix/key 형식·checksum 알고리즘·manifest codec·구형 flat season 및 원본 backup 형식은 유지한다. 비유한 수 입력의 호스트 검증을 네이티브 JSON 해석 실측으로 간주하지 않는다.

연맹 RPC DTO는 저장 레코드의 비공개 확장 필드를 통째로 복사하지 않는다. `AllianceProjectionDomainLogic`의 chat/notice/ownership-change/war-score 투영은 공개 계약 필드만 새 테이블로 구성한다. 보존된 ProfileCode·operation ID 같은 부가 저장 필드가 응답에 섞이지 않으며, 기존 메시지·공개 구성원 ID·점수/보스 가중치는 유지한다. 원본 기록에서 부가 필드를 삭제하거나 저장 스키마를 변경하지 않는다. 비구성원의 채팅·공지·전쟁 가시성 제한도 유지한다. `alliance_schema_preservation_regression.py`가 비공개 확장이 있는 대표 사본과 공개 필드·원본 보존을 확인한다.

연맹 구성원 보정 전 `EndgameAllianceCommandLogic.ValidateStoredAllianceMembers`가 수량 카운터와 공개 ID의 문자열·고유성 계약을 함께 검사한다. 손상 타입이 문자열 처리까지 전달되거나 같은 공개 ID가 두 구성원에게 연결된 기록은 읽기 실패로 처리하고 활동 CAS·권한 이전으로 저장하지 않는다. 과거 공개 ID 누락/빈 값은 기존 할당에 맡기고, 비어 있지 않은 기존 문자열 ID는 형식을 강제하거나 재발급하지 않는다. 구성원 ID·미수령 보상·주간/금융 영수증을 보존한다.

연맹 수동 권한 이전의 `AllianceOwnershipDomainLogic.TransferOwnershipByPublicId`는 원 요청의 공개 대상 ID로 기존 `TRANSFER_OWNER|allianceId|ProfileCode|publicId` fingerprint를 확인한 뒤 신규 요청의 현재 구성원 ID를 해석한다. 완료된 대상이 다른 구성원에게 권한을 넘기고 탈퇴한 뒤에도 같은 요청은 이전 영수증으로 중복 완료 처리하며 역할·revision·이력을 다시 쓰지 않는다. 같은 operation ID의 대상 변경은 충돌로 거절한다. 기존 private-member `TransferOwnership` facade와 수동/자동 승계의 역할 정책, 저장 schema·CAS·영수증 문자열은 유지한다.

`LeagueApplicationSupportLogic.ApplyMatchSettlement`는 기존 League 전체의 분리된 초안에서 라운드 점수·승강 완료·미수령 정산·입장 해제·실행 영수증을 계산하고 성공할 때 한 번 반영한다. 라운드나 승강 계산 실패는 기존 진행 중 경기와 점수/커서, 저장 원문 및 조회 캐시를 보존한다. 실패를 포기 경기로 처리하거나 부분 상태를 저장하지 않는다. 정상 경기와 명시 포기의 기존 보상 차이, 정산 ACK의 UoW 저장 경계는 유지한다. `league_settlement_transition_regression.py`가 실패 후 동일 완료 실행의 재시도와 저장·재로드를 확인한다.

리그 성과 수량의 `LeagueProjectionSupportLogic.ReadNumber`와 `LeagueMatchDomainLogic.ReadCount`는 기존 숫자 문자열·소수의 정수 내림을 유지한 뒤 `CoreSchemaLogic.IsFiniteInteger`로 0~9,007,199,254,740,991 범위의 표현 가능한 수량을 확인한다. 무한대·NaN·표현 범위 초과 값은 기존 잘못된 성과 입력과 같이 0으로 투영되어 직렬화 불가능한 점수가 되지 않는다. 원 정산·계정 저장값을 마이그레이션하거나 고치지 않으며, 정상 점수 계수·탈출/보스/포기 판정·지급 영수증은 유지한다.

챔피언십 리플레이의 `latestChampionshipReplayKeyByOwner`는 조회 힌트이며 접근 권위는 보존된 bundle의 참가자 viewer 기록이다. `ChampionsMatchDomainLogic.ResolveOwnerReplayRef`가 유효한 참가자별 기록 선택과 fallback을 담당하며 보존 정리도 같은 선택을 재사용한다. 인덱스가 다른 참가자의 bundle을 가리키면 자기 보존 기록으로 조회를 복구하며, 조회는 저장 인덱스나 리플레이를 변경하지 않는다. 기존 최신 참가자별 보존 및 구형 단일 bundle fallback은 유지한다.

공유 연맹·챔피언십 보정도 저장 실패 격리에 포함한다. `EndgameAllianceCommandLogic.ValidateStoredAlliance`는 읽은 저장소 ID와 루트·하위 스키마 및 기록 컨테이너를 보정 전에 검사하며, 연맹 재생성도 같은 읽기 경계를 사용한다. 미지원 버전·손상 기록은 빈 연맹이나 새 생성 대상으로 해석하지 않고 CAS를 차단한다. `ChampionsSeasonDomainLogic.ValidateSeasonForRepair`도 미지원 버전·불일치 ID·손상 등록을 수정 전에 거절한다. 호환되는 컬렉션 표식 보정은 등록 명단·진행 경기·대기열·`appliedOps`를 유지하고, 기존 일정·조건과 `legacyRegistrations`·`legacyRankings`·`bracket`을 삭제하지 않는다. 저장소 이름·안정 key·manifest codec은 유지한다. 기존 시즌 분할 저장은 단일 JSON 원문을 immutable legacy backup으로 보관한다.

연맹의 같은 원 저장값 경계는 `ValidateStoredAllianceCounters`로 금고·구성원 공헌도와 수량·시각 카운터도 검사한다. 루트·승계 기록·구성원은 동일한 선택 필드 정수 계약을 사용하며, 과거 필드 누락은 기존 보정에 맡긴다. 저장된 음수·소수·잘못된 타입을 0으로 바꾸거나 활동 기록 CAS로 다시 저장하지 않는다. `alliance_schema_preservation_regression.py`는 손상 공헌도의 조회 실패와 원문·미수령 보상·영수증 보존을 검사한다.

해산한 저장 키를 재사용하는 `AllianceMemberIdentityDomainLogic.Recreate`도 금융·지급 수명과 새 연맹 구성을 구분한다. `appliedOps`·`operationFingerprints`·`shopClaims`·`weeklyMissionClaims`·`missionWeekOrder`·`warDispatches`·`warOrder`는 명시적인 보존 컬렉션 목록에서 분리 복사한다. 연결 fingerprint만 남기고 상점의 미수령 `RESERVED`나 완료 권위 `DELIVERED` 기록을 삭제하지 않으며, 기존 owner·지급량·비용·grant fingerprint를 현재 카탈로그로 다시 계산하지 않는다. 주간 임무 완료 기록도 새 구성과 별개로 보존하므로 같은 주간·ProfileCode의 완료 재요청은 금고·공헌도를 다시 더하지 않는다. 같은 회귀의 v4 해산→재생성→저장→재로드→중복 생성 경로에서 상점·주간 임무·전쟁 기록 및 영수증을 확인한다.

연맹 전쟁 모집의 `AllianceWarDomainLogic.DispatchWarParty`는 분리한 후보 로스터의 시뮬레이션이 성공한 뒤 dispatch·새 warOrder 항목·처리 영수증을 게시한다. 점수 계산 실패는 기존 참가자/점수/이벤트나 신규 기록·인덱스를 부분 반영하지 않는다. `IsWarRosterLocked`가 시뮬레이션과 모집의 같은 확정 결과 잠금 계약을 소유하며, 기존 지급 claim을 먼저 보호한다. 기존 dispatch의 버전 표식은 진행 기록을 신규 전쟁으로 초기화할 권한이 아니다. v2 이외 기록의 모집 변경은 `WAR_SCHEMA_UNSUPPORTED`로 거절하고 원본을 보존하며, 기존 점수·claim의 수령 경로는 유지한다. `alliance_war_transition_regression.py`는 v2 대표 입력의 실패→재시도→재로드, 신규 게시·재실행 안정성과 v1 지급 claim/미수령 점수의 읽기→수령→저장 사본 재로드→중복 수령 보존을 호스트에서 검사한다. 전쟁 ID·스키마·seed salt·보상 수령 및 CAS 계약은 유지한다.

챔피언십 보정의 책임은 전체 저장값 검증→루트 버전 이관→`RepairSeasonCollectionHeaders`의 컬렉션 표식 보충→동결 조건/명단/리그 상태 보충 순서다. 컬렉션 생성과 표식 이관을 여러 보정 메서드에서 중복 수행하지 않으며, 등록 기본값은 명시한 필드 표에서 누락값만 채운다. 검증을 이미 통과한 등록을 다시 필터링해 삭제하는 경로와 호출 효과가 없는 정리 단계는 실행하지 않는다. 정수 스키마·수량 검사는 기존 `CoreSchemaLogic.IsFiniteInteger` 계약을 재사용한다. 동결 명단도 `IsDenseArray`로 정확한 연속 슬롯을 검증해 배열 길이 뒤에 숨은 구멍·미검사 행을 보정 전에 거절한다.

챔피언십 보상은 `ChampionsBracketDomainLogic.ResolveSettledReward`에서 미확정 계산과 확정 권리 읽기를 구분한다. 기존 `settledRewardTier`가 있으면 저장된 stage·placement·tier를 읽으며, 구형 `completedStages.SETTLED` 표식 누락이나 다른 참가자의 보충 정산 때문에 현재 정책으로 다시 덮어쓰지 않는다. 미확정 참가자만 현재 preview 정책으로 처음 확정한다. 원 저장값 검증도 이 세 필드의 선택 문자열/정수 계약을 확인해 손상된 권리를 보정·CAS로 다시 저장하지 않는다. `champions_frozen_reward_regression.py`는 v5 대표 사본의 재로드·누락 정산 표식 보충·정책 변경 후 재정산 및 기존 영수증 보존을 확인한다. 보상 ID·저장 필드·schema와 preview 호출 계약은 유지한다.

호스트 회귀 `champions_schema_preservation_regression.py`와 `alliance_schema_preservation_regression.py`는 v5/v6 시즌 및 v4 연맹의 대표 입력 사본에서 읽기→기본값 보충/보정→저장→재로드, 재실행 안정성, 미수령 상점·전쟁 보상과 영수증 보존을 확인한다. 시즌 원문 백업 바이트도 대조한다. 실제 출시 데이터 export 사본, 그 외 구형 구조의 전수 호환, 구버전 코드로의 롤백 실행, Maker 빌드와 네이티브 DB 런타임은 이번 정적 작업의 미확인 범위다. 이 검증만으로 출시 준비 완료를 선언하거나 연맹·챔피언십·플레이오프의 라이브 차단을 해제하지 않는다.

`PlayerLeagueComponent.GetData`는 `ValidateStoredRecord`로 원 저장값을 먼저 검사한다. 손상된 티켓 수량·충전 횟수·미확인 경기/정산·기록 컨테이너와 미래 하위 스키마를 빈 기본값으로 교체하지 않으며, JSON 파싱 실패도 원문을 보존한 로드 실패로 처리한다. 저장 수량·상자 수량/수령 시각은 9,007,199,254,740,991 이하의 정확히 표현 가능한 유한 정수로 확인해, 1을 차감하거나 더해도 값이 그대로인 거대한 수가 업무 카운터가 되지 않는다. 게임의 무료/유료 티켓 한도와 별개인 표현 범위이며 기존 정상 초과 보유분을 자르지 않는다. `ValidateStoredRewardChest`는 존재하는 확정 상자의 슬롯 배열·지급 영수증·수량·선택 위치를 같은 읽기 경계에서 검사하므로 손상 상자가 미지급 보상을 없애는 ACK로 진행하지 않는다. 상자가 없는 기존 정산은 그대로 허용하고, 이미 확정된 품목은 현재 카탈로그로 다시 해석하지 않는다. 기존 정수 숫자 문자열과 선택 필드 누락은 수용하고, 티켓의 추가 필드·미수령 정산·경기 영수증을 유지한다. `league_stored_shape_regression.py`는 schema 1 대표 입력의 읽기→보충→저장→재로드와 손상값의 저장/결제/ACK 차단을 확인한다. 저장 key·schemaVersion은 바꾸지 않는다.

`LeagueTicketPolicyLogic.RefreshRechargeCycle`은 유료 충전 주기 표식과 횟수의 책임을 소유한다. `RefreshDailyGrant`는 이 갱신을 함께 호출하되 무료 지급 표식이 뒤처졌다는 이유로 현재/이후 주기의 유료 충전 횟수를 0으로 덮지 않는다. 반대로 무료 지급이 이미 끝나 있어도 만료된 유료 주기는 갱신하고 changed를 보고해 조회·저장·충전이 같은 상태를 사용한다. `EvaluateRecharge`의 중복 주기 초기화는 제거했다. 기존 일일 제한·차원결정 비용·전체 묶음 지급·유료 초과 보유·영수증 및 DAY 문자열 형식은 유지한다. `league_ticket_cycle_regression.py`는 schema 1 사본의 서로 다른 두 주기, 기존 UTC 경계의 이후 표식 보호, 실제 충전 경계의 제한 보존과 재로드를 호스트에서 검사한다.

같은 경계에서 `seasonRewards`·`leagueMilestones`의 스키마와 누적/지급 커서, `seasonRewards.outbox`의 형식도 검사한다. 티켓·보상·업적의 정수 카운터는 동일한 명시적 필드 표로 검증하며 손상값을 0으로 바꾸지 않는다. `LeagueApplicationSupportLogic.Deliver`는 operationId/items가 손상된 동결 보상을 지급하거나 대기열에서 삭제하지 않는다. 성공한 지급만 기존 영수증과 함께 대기열에서 제거하며, 미수령 항목은 후속 정산·재접속 재시도를 위해 남는다. 해당 거절·보존 경로와 기존 시즌 rollover/ACK 회귀를 함께 검사한다.

리그 정규 시즌·플레이오프의 진행 판정은 `LeagueSeasonDomainLogic.GetMatchProgress`가 동결된 `rounds`와 커서에서 한 번 계산한다. `HasRemainingRound`·`HasRemainingPlayoffMatch`·`IsMatchAvailable`, 경기 반영과 승강 완료 판정이 같은 계약을 사용한다. 누락/빈/희소 일정이나 잘못된 커서는 완료를 뜻하지 않으며, `LeaguePromotionDomainLogic.ResolveCompletionIfDue`는 승강 결과를 만들기 전에 이를 거절한다. 누락 커서의 첫 경기 기본값과 기존 정수 숫자 문자열은 읽기만 정규화한다. `league_phase_progress_regression.py`는 기존 schema 1의 정규/플레이오프 경계, 미수령 보상·경기 영수증 보존 및 재로드 후 완료 재실행 안정성을 검사한다. 새 저장 필드나 스키마를 추가하지 않으며 플레이오프 라이브 차단은 유지한다.

정규 시즌 종료 전이도 필요한 플레이오프 일정 생성이 성공한 뒤 `finalStandings`·`finalRank`·`phase`·`outcome`을 함께 반영한다. 일정 생성 실패는 진행 중 시즌의 최종 순위 필드까지 바꾸지 않으며, 같은 종료 요청을 안전하게 재시도한다. 해당 실패→재시도 경로는 위 진행 회귀에 포함한다.

리그 순위 보상은 새로 확정하는 골드 이상 시즌의 모든 순위 구간에 영웅 각성석 1개를 추가한다. 기존 `seasonRewards.outbox.items`와 operationId·지급 영수증은 재계산하지 않는다. 각성석 최소 잠재력은 서버 정적 `SkillGradeEconomyData.awakeningPotentialMin`과 클라이언트 DTO `awakeningRules.potentialMin`에만 추가하며, 인벤토리/대원 저장 스키마·아이템 ID·기존 요청 grade 키와 보유량은 유지한다. 신규 각성 사용은 기존 potential/stats/ability와 인벤토리 사용 영수증을 원자 저장하며 기존 영수증에 소급 지급하지 않는다. 응답의 awakeningResult(이전/이후 스탯)는 새 성공 건의 연출 전용이며 DB와 캐시 스냅샷에 저장하지 않는다.

동결 일정의 참가자 해석은 `LeagueScheduleDomainLogic.ResolveSeasonRoundGroups`가 소유한다. 정규·플레이오프 점수 반영과 실제 던전 상대 주입은 같은 결과를 사용하며, 잘못된 토큰을 버리거나 소수 인덱스를 내림해 다른 팀으로 바꾸지 않는다. 정규 두 조는 저장된 팀 배열 전체를 중복 없이 나누고, 플레이오프 조는 플레이어를 포함한 동결 `teamIndexes`와 일치해야 한다. 과거 playoff teamIndexes 누락은 기존 인코딩된 조로 읽으며, `ResolvePlayoffTeams`가 모든 경기의 동결 참가자 일치를 확인해 점수표·최종 승격 판정에도 같은 명단을 공급한다. `playerTeamIndex`가 없으면 유일한 동결 `isPlayer` 행에서 읽기만 복원한다. `LeagueMatchDomainLogic.ReadPlayoffTotals`는 실제 플레이어 식별과 이미 진행한 경기의 완전한 비음수 정수 합산 점수를 검증한다. 누적 범위를 넘는 점수는 전체 반영 전에 거절하고, 실패 시 기존 원문·커서·미수령 보상·영수증을 보존한다. 현재 TEAM_COUNT·MATCH_TEAM_COUNT로 과거 동결 명단을 재해석하지 않으며, 손상된 조는 경기·순위·커서·보상 기록을 바꾸기 전에 거절한다. `league_round_membership_regression.py`가 schema 1 사본의 상대 주입/정산 일치, 중복·누락·손상 토큰의 원 상태 보존과 재로드를 검사한다. 저장 스키마·인코딩·경기 시드·feature gate는 유지한다.

`DiamondLeagueRosterStorageLogic.Query`의 공유 명단은 문자열 `publicOwnerId` 하나를 필터·중복 제거·정렬에 일관되게 사용한다. 강제 문자열 변환으로 검사만 통과하고 원래 숫자/boolean/table ID가 정렬에 남는 경로를 허용하지 않는다. 손상된 공개 명단은 후보에서 제외하고 저장 원문은 변경하지 않는다. `diamond_query_identity_regression.py`는 정상 문자열 ID의 순서·자기 제외·비공개/비활성 제외와 잘못된 타입의 공개 ID 처리를 호스트 I/O 대역으로 검사한다. 게시 저장소 이름·키·기존 문자열 ID와 명단 게시 순서는 유지한다.

개인의 `diamondRoster`도 원 저장값 검증에 포함한다. 미래 스키마·손상 컨테이너·상태 플래그·명단 배열은 보충/게시/재화 저장 전에 거절하며, 구형 미완료 표식의 누락·빈/부분 명단과 기존 등록 요청·영수증은 유지한다. `LeagueRivalRosterLogic.HasDiamondMemberIds`가 연속 슬롯·정확한 인원수·고유한 비어 있지 않은 문자열 ID 계약을 소유하고, 등록 필요 판정과 `DiamondLeagueRegistrationLogic.HasUsableMarker`가 재사용한다. 실제 소유/은퇴 여부는 등록 로직에서 확인한다. `diamond_marker_shape_regression.py`는 정상·미완료 schema 1 사본의 재로드·재선택 판정 및 미지원/손상 원문의 저장·결제 차단을 호스트에서 검사한다. 기존 marker/publication 키·스키마·등록 및 출시 gate는 유지한다.

연맹 상점은 기존 동결 `shopClaims`를 현재 판매 카탈로그보다 먼저 조회한다. 카탈로그 가격·활성 상태 검사는 신규 예약의 책임이며, 판매 중지 후에도 기존 예약의 지급량·공헌도·fingerprint를 재해석하지 않는다. `DELIVERED` 공유 기록은 완료의 권위이므로 개인의 bounded 지급 영수증이 정리된 뒤 재요청해도 다시 지급하지 않는다. 실패 처리도 `SupportFailShopGrant`가 같은 계약을 사용한다. 이전 시도의 지급 여부를 모르는 중복 예약은 취소·환불하지 않으며, 새 예약도 기존 coordinator의 제출 증거가 개인 저장의 미제출을 확인한 경우에만 취소한다. 제출 후 오류·누락 ACK·예외나 증거 부재는 `RESERVED`를 보존하고 재로드 후 영수증으로 복구한다. 이 증거는 서버 메모리의 저장 제출 관측값이며 계정 세션/lease가 아니다. 기존 저장 키·스키마·영수증 ID를 유지한다. `alliance_shop_commit_outcome_regression.py`가 판매 중지·재접속·중복 실패·개인 영수증 정리와 저장 실패 포트를 호스트에서 검사하며 네이티브/Maker 검증을 대신하지 않는다.

상점 claim의 상태도 지급 전 같은 도메인 경계에서 판정한다. 미지원 상태를 미지급 `RESERVED`로 해석하지 않으며, 과거 status 누락은 기존 `RESERVED` 의미로 읽는다. 현행 `alliance-shop:` 개인 `GRANTED` 영수증은 기존 `marketAckPending=true`로 공유 `SHOP_ACK`의 `DELIVERED` 전까지 개수 정리에서 보호한다. 아직 보존된 구형 영수증의 표식 누락도 보호하고 재요청 시 재지급 없이 표식만 보충한다. 공유 완료 재진입은 `SupportAcknowledgeAllianceShopGrant`가 Resources UoW로 남아 있는 개인 pin을 해제하며, 이미 정리된 완료 영수증은 무변경 성공이다. 해제 저장 실패는 재시도 가능한 실패로 반환하고 다시 지급하지 않는다. 미지원 영수증 header·잘못된 표식은 원문 보존·거절하며 기존 키·상태·금융 스키마 버전·기능 차단을 바꾸지 않는다. 이미 과거 코드가 정리한 영수증은 RESERVED만으로 안전하게 재구성할 수 없다. 구형 normalizer가 true pin을 읽는 것과 구형 작성자/호출자의 pin 생성·해제는 별도 경계이므로 혼합 버전·롤백 호환성 전체를 확인한 것으로 보고하지 않는다. 실제 출시 저장 사본·native DB/재접속과 최종 통합 검증도 미확인이다.

- 아이템·스탯·저장 키·codec alias ID를 삭제 후 다른 의미로 재사용하지 않는다. 새 필드 기본값은 과거 데이터 migration에 명시하고, 캐릭터의 외형·성격·고유특성처럼 기존 값은 복사해 유지한다.
- 실제 스키마 변경은 component validator와 registry schemaVersion, 순차 migration, 구형/현재형/미래형/손상형 fixture를 함께 갱신한다. 미래 버전은 다운그레이드하지 않는다.
- 기존 TEXT_KEYS_3 alias 사전은 fingerprint가 저장 데이터에 들어가므로 기존 사전을 고치면 과거 payload 해독이 실패한다. 새 필드는 원래 키로 저장하거나, 필요 시 새 codec ID와 과거 decoder를 함께 추가한다.
- `PersistenceDomainData.lifecyclePolicy` 누락/오타는 등록 실패다. 이 분류는 검토 계약이며 리셋 실행 명령이 아니다.

| 현재 도메인 | 정책 | 향후 처리 시 주의 |
|---|---|---|
| PlayerCore | PRESERVE | 계정 식별자·영구 결제 누계/증거 보존 |
| Characters | SELECTIVE | characterId·외형·성격·고유특성 보존; 성장·스킬·능력치 변환은 별도 규칙 필요 |
| Resources | SELECTIVE | 재화 외 설정·권리·진행 정보가 섞여 있으므로 통째 삭제 금지 |
| Inventory | RESET | 장비 참조를 가진 Characters/진행 중 선택 상태도 함께 처리해야 함 |
| PendingJobs | SELECTIVE | `lifecycle.instructors`와 관련 교관 메타데이터 보존; 작업/배치 상태 별도 처리 |
| ActiveRun / GameplayFactOutbox | DRAIN | 진행/보상/전달 중 작업을 먼저 종료 또는 정산 |
| Squads / RunHistory / QuestProgress / AchievementProgress / GeneralMail / League | REVIEW | 정책 확정 전 자동 삭제 불가 |

GeneralMail의 `REVIEW`는 계정 리셋 정책 분류다. 운영 중 저장 경계는 별도로 고정되어 있다. 활성 우편과 welcome/global campaign 배송 증거는 보존하고, 수령·만료·철회된 표시용 본문은 30일·최대 32건·GeneralMail 24,576바이트 경고 한도 안에서 가장 오래된 항목부터 정리한다. personal/frozen 로컬 배송 영수증은 공유 배송 큐에서 ACK되어 pending 목록에서 빠진 뒤에만 제거한다. 신규 우편이 표시 이력을 정리한 뒤에도 경고 한도를 넘으면 저장 전에 `MAILBOX_STORAGE_LIMIT`로 거절한다. 첨부 JSON의 최상위 `energy`·`leagueTicket`(0 이상 정수)은 운영자 발송 우편(FROZEN + 운영 작업 ID)에서만 지급하며, 그 밖의 우편에 있으면 수령을 `MAIL_ATTACHMENT_ITEM_INVALID`로 거절한다. `leagueTicket`은 League의 `ticket.balance`에 더하고, 수령 시 GeneralMail·Resources·League를 한 작업 단위로 저장한다(2026-10-10 추가, 저장 키·스키마 버전 변경 없음). 진행권 기록의 알 수 없는 필드는 보존한다. 전체 수령은 캠페인 상태 읽기 뒤 우편함을 다시 읽어 League 포함 여부를 정하고, 그 뒤 진행권 우편이 새로 보이면 `MAIL_STATE_CHANGED`로 전체를 되돌린다. 운영자 우편 배달은 보관 payload를 읽은 뒤 우편함 작업 사본을 만들어, 그 사이 확정된 수령 기록을 덮어쓰지 않는다. 우편 템플릿 CSV에 `leagueTicket`을 넣으면 카탈로그 로드가 실패한다.

GeneralMail의 v1 우편 행에는 유료 전체 우편을 새로 수령할 때만 `campaignPaidCrystalGranted`(양의 정수)를 보상·claimed 영수증과 같은 UoW에 추가한다. 기존 행은 읽기만으로 바꾸지 않는다. 이 필드가 없는 기수령 전체 우편은 과거 무료 지급 표시를 유지하며 잔액을 소급 보정하거나 재지급하지 않는다. 클라이언트용 `paidCrystalAttachment`는 서버 투영 필드로만 계산하고 DB에 저장하지 않는다. 우편함 요약과 보상 카드의 유료/무료 이름은 이 투영과 기존 FROZEN 승인 정보를 따른다.

전역 우편은 기존 `DE_GLOBAL_MAIL_V1/campaigns`의 v1 문서를 계속 읽고, 신규 행의 `templateSnapshot={schemaVersion:1, templateId, title, message, sender, retentionDays, attachmentJson}`으로 발송 내용을 고정한다. snapshot 없는 출시 행은 종전 템플릿 경로를 유지한다. 캠페인 배열·중복 ID·필드 타입·revision·사본을 검증하고 손상/미지원 문서의 배송·변경을 차단한다. 활성 캠페인 최대 64건 계산에서 회수된 행은 제외하며 해당 ID·본문·미지 필드를 삭제하거나 재사용하지 않는다.

회수 이력 때문에 다음 쓰기가 32,768바이트를 넘으면 직전 루트 원문 전체를 같은 저장소의 `history:<32자리 GUID>`에 먼저 보관하고, ACK 또는 정확한 최신 읽기 확인 후에만 루트를 CAS한다. 새 루트는 `schemaVersion=2`, 활성 행과 `historyPageKey`를 가진다. 이후 쓰기도 최근 행을 한도 내에서 유지하고 필요할 때 이전 루트를 연결하므로 루트의 참조 목록 자체가 누적되지 않는다. v2 루트에 없는 과거 행은 회수 상태로 투영한다. 이력 페이지는 불변이고 버전·배열·연결 revision을 검증하며, 읽기 실패·손상·순환은 변경/지급을 차단한다. 원문 페이지는 복구 근거로 남고 CAS 경합에서 참조되지 않은 페이지도 삭제하지 않는다. 계정 우편·배송/수령 영수증은 이 분할 대상이 아니다.

배포 경계: v1 문서는 조회만으로 변환하지 않는다. 분할 전에는 기존 선택 필드 보존 계약을 유지하지만, 구버전 배송은 사본/유료 지급 수정 동작과 다를 수 있다. 분할 후 v1 전용 reader/writer는 v2를 거절하며 로그인 `GLOBAL_MAIL` 훅도 실패하므로 정상 혼합 운영을 지원하지 않는다. 전체 우편 변경을 재개하기 전에 모든 서버에 v1/v2 호환 코드를 배포해야 한다. 롤백도 이 reader/writer를 포함한 버전으로만 수행한다. 과거 루트 원문을 덮어써 롤백하면 이후 발송/회수 기록이 소실되므로 금지한다.

### 4.7 향후 리셋 구현 과제 (미구현)

> 단일 계정을 운영자가 영역별로 기본값으로 덮어쓰는 **운영자 계정 초기화**는 구현되어 있다(이적시장 매물·입찰, 개인 우편 큐, 다이아 리그 명단 정리 포함). 아래는 전체 계정 일괄 리셋·성장 변환 규칙 같은 시즌 리셋 과제이며 여전히 미구현이다. 운영자 초기화 계약은 [운영 콘솔 §계정 초기화](../Operations/LiveOps_Console.md#계정-초기화-2026-10-03)를 따른다.

계정/도메인/이력 구분에 더해 `PersistenceRecoveryLogic`가 변경을 저장하는 로그인 마이그레이션 전에 릴리스별 원본을 보관한다. 원본 도메인과 참조 체크포인트·리플레이를 별도 키에 복사하고 재조회한 뒤 manifest를 마지막에 저장한다. 실패하면 계정 마이그레이션은 저장하지 않는다. 전체 계정·오프라인 계정 일괄 적용, 리셋 ID별 진행 원장, 중단 후 재개, 우편 재지급의 중복 방지는 별도 구현 대상이다. `ReadSnapshot`은 복구 검토용 원본을 반환하며, 결제·전역 시장·우편 기록을 대조하지 않고 과거 계정을 덮는 기능은 제공하지 않는다. 절차와 검증 범위는 `Docs/Operations/Live_Release_Hardening.md`를 따른다.

사용자가 제시한 잠재력 상한 90·어빌 총합 50 재분배·성장/스킬 초기화·외형/성격/고유특성/교관 보존은 향후 변환 규칙으로 적용한다. 새 스탯이 생겼을 때 분배 대상도 명시해야 한다. 과금 환급은 잔액 대신 검증된 누적 **실지급량**을 기준으로 계산하고, 환급 우편은 다시 과금 누계에 더하지 않는다.

계정의 13개 논리 도메인(묶음 계정은 물리 루트 10개)만 대상으로 삼으면 충분하지 않다. `TransferMarketStorageLogic`의 이적시장 보관·정산, `SharedEndgameStorageLogic`의 별도 개인/공용 스냅샷, `PersonalMailDeliveryLogic`의 배송 큐와 `GlobalMailCampaignLogic`의 전역 우편도 점검 대상으로 포함한다. 이전 우편/진행 작업이 리셋 뒤 재화를 되살리지 않도록 구 epoch의 보상 전달 정책을 먼저 확정해야 한다.

이 분류는 리셋 실행 승인이 아니다. 실제 적용 전 별도 구현·기획 확정·운영 검증이 필요하다. 저장 장애 대응은 [배포·복구 런북](../Operations/Release_Runbook.md#저장-장애), 게시 환경 검증은 [Private Release 매트릭스](../Operations/Private_Release_Verification.md)를 따른다.

## 5. 도메인 계약

### 5.1 Characters

- 신규 스카우트는 생성 시 `skillFailStreak = 0`, `skillFragments = 0`을 포함한다. 일반 수령과 즉시 뽑기는 동일한 생성 정책을 사용하며, 두 값은 Characters 저장 검증의 필수 음이 아닌 정수다.
- 이적시장 일일 NPC 대원도 생성 시 두 값을 포함한다. 시장에서 낙찰 대원을 들일 때(`SanitizeTransferCharacter`)는 누락된 수명주기 필드를 로드 백필과 같은 기본값으로 채운다(이미 있는 값은 유지). 이로써 두 값이 빠진 채 저장된 기존 매물도 받을 수 있다. 채운 뒤에도 대원 검증을 통과하지 못하면 대원 목록에 쓰지 않고 `MARKET_CHARACTER_INVALID`로 그 수령권만 보류하며(`ACQUISITION_HELD`, 미확인 상태 유지), 다른 환불·수령은 계속 진행한다.
- 낙찰 대원은 우편함에서 받을 때만 Characters에 들어온다(2026-10-10). 대기 중인 낙찰 우편은 공유 시장 레코드의 PENDING acquisition을 응답에서 우편으로 보여 주는 것이라 Characters·시장 저장 형식, 키, 영수증(`marketAcquisitionReceipts`) 구조는 바뀌지 않는다. 중복 방지는 기존 영수증과 `marketAssetId`가 맡는다.

- `characterId`는 계정 내에서 고유하다.
- 일반 고유스킬은 `uniqueSkillsByStage.stage1`~`stage5`에 정확한 단계 ID를 저장한다. 생성 시 1차, 승급 완료마다 다음 차수를 독립 추첨하며 기존 목록과 장착 선택을 보존한다. `uniqueSkillId`는 최초 1차 ID의 호환 필드, `uniqueSkillLevel`은 최고 획득 차수, `equippedUniqueSkillId`는 실제 보유 목록 중 장착 ID다. 서버/클라이언트 스냅샷과 거래 이전도 획득 목록을 보존한다. 구형 목록 부재는 고정 이관으로 채우고, 구형의 획득·장착·전승 정의까지 사전 검사하여 누락되면 저장/이관을 차단한다.
- 대원은 레벨, 경험치, 잠재력, 어빌리티, 6대 스탯, 스킬, 장비, 부상과 원정대장 충성도 상태를 가진다. 레벨은 승급과 무관한 연속 1~50이며 `levelVersion = 2`로 표시한다. 표식이 없는 구형 저장본(현역·`retiredCareers`·이적 대원)은 한 번 `레벨 + 10 × 승급`으로 변환하고 미결 레벨업 레벨도 같이 옮기며 `overflowExp`는 0으로 비운다(필드는 호환용으로만 유지).
- `appearance`는 생성 seed, 헤어·얼굴·복장 인덱스 및 `outfitMode(COAT_PANTS|LONGCOAT)`, 17슬롯 RUID를 저장한다. 피부·장식·귀 선택은 `bodyIndex`, `eyeAccessoryIndex`, `faceAccessoryIndex`, `earAccessoryIndex`, `earIndex`를 추가한다. 헤어·눈동자 색은 같은 스타일의 공식 변형에 대응하는 hairIndex·faceIndex에 저장한다. 구 RUID 저장과 추가 필드가 없는 schema 5 선택 코드도 수용하며, 기존 인덱스의 의미와 생성 시드 결과를 유지한다.
- 슬롯 스킬 숙련도는 `skillSlotMetadata[slotN] = {skillId, masteryLevel, masteryExp}`로 슬롯에 붙는다. 별도 top-level 필드를 두지 않는 이유는 슬롯 해금 재조정이 메타데이터를 스킬과 함께 옮기므로 "교체 시 숙련도 소멸"이 그 경로에서 자연히 성립하기 때문이다. `skillId`가 슬롯의 현재 스킬과 다르면 기록을 초기화한다 — [부록 13 §1.2.1](13_Skill_Equipment_Master_Data.md#121-슬롯-스킬-숙련도-lv110) 참조.
- 4차 승급 후 `slot5`에는 보유 고유스킬도 장착한다. `source=OWNED_UNIQUE`와 정확한 `stageSkillId`를 저장하고 획득 목록으로 검증한다. 교체는 숙련도 1·경험치 0으로 초기화하며 기존 숙련도 환급과 장착 상태를 Characters·Inventory UoW에서 함께 저장한다. 비동기 전투 스냅샷은 `ownedSlotUniqueSkillIds`와 `skillMastery.slot5`를 보존한다.
- 탐험·치료·승급·은퇴·방출 작업에 잠긴 대원은 충돌하는 mutation에 사용할 수 없다.
- 중상 시설 치료(기존 경상 작업 호환)·승급·은퇴 시작은 `PendingJobComponent.HasActiveJobForCharacter`로 미정산 자동 탐험의 snapshot 대원까지 검사하고, 점유 중이면 비용 소비·작업 생성 전에 `CHARACTER_BUSY`로 거절한다. 이미 성공한 시작 ID가 기존 `lifecycle.appliedOps`에 보존되어 있으면 이 점유 검사로 재전송을 거절하지 않고 기존 중복 처리를 유지한다.
- 다른 소대 탐험에서 사용 중인지는 저장 원본과 PendingJobs·ActiveRun으로 계산한다.
- 대원별 `loyalty`는 0~100의 정수이며 신규 대원은 0점이다. 탐험 완료 정산마다 참여 대원에게 +1점만 지급하고 같은 탐험은 중복 지급하지 않는다. `CharacterRelationshipRuleData`는 `EXPEDITION_LOYALTY_POINTS=1`, `LOYALTY_MAX_POINTS=100`과 활동 기록의 처리 이력 보존량을 관리한다. 별도 충성도 레벨·효과·대화·쿨다운은 없다. 이전 저장본의 `favorability.points`는 0~100으로 제한해 `loyalty`로 이관하고 기존 레벨·대화 상태를 포함한 `favorability` 객체는 제거한다. 현역 대원에게만 점수 이관을 적용한다. 교관은 충성도가 없으며, 은퇴기록과 은퇴 대기 스냅샷에도 `loyalty`·`favorability`를 저장하지 않는다. 기존 저장본에 남은 해당 필드는 정규화 시 제거하며 0으로 재생성하지 않는다. 은퇴 대기 중인 현역 원본의 충성도는 은퇴 확정 전까지 유지한다. 기존 압축 저장본을 읽기 위한 `PersistenceCodecAliasData`의 고정 별칭은 유지하며 새 저장본에는 충성도만 기록한다. 대원끼리의 관계 점수·레벨·특수 대사는 저장하거나 전송하지 않는다.
- 은퇴 대원의 공적 기록(현역의 활동 기록과 같은 항목)은 두 곳에 보관한다. 기존 `Characters.characterMeta.retiredCareers`의 `entries`·`order`는 이미 저장된 기록(명예의 전당 이전분 포함, 보너스 필드와 소수점 이월값은 폐기)을 그대로 유지·읽기만 한다. 2026-10-15 이후 새로 확정되는 은퇴 기록은 Characters 값을 키우지 않도록 별도 쪽 키 `retiredcareer:v1:<archiveId>:<쪽 번호>`에 쪽당 최대 8건(`RetiredCareerArchiveStorageLogic.PageCapacity`)으로 보관한다. 쪽 값은 `{schemaVersion=1, archiveId, page, entries}`이며 크레딧 구간이 낮아질 때만 `RETIRED_CAREER_PAGE_PACKED_8191_1` 압축을 쓴다. Characters에는 고정 크기 포인터 `retiredCareers.archive = {schemaVersion=1, archiveId, pages, count}`만 둔다. `archiveId`는 GUID에서 만든 영숫자(최대 40자)여서 운영 초기화·복원 뒤에도 이전 쪽을 덮어쓰지 않는다.
  - 포인터가 없는 계정(출시 계정 전부)은 쪽 키를 읽지 않으며 Characters 저장값도 바뀌지 않는다. 쪽 키는 로그인 시 읽는 13개 도메인에 포함되지 않고, 은퇴 확정·기록 조회 때 세션당 한 번 BatchGet으로 읽어 캐시한다.
  - 은퇴 확정은 바뀐 쪽만 Characters 포인터·PendingJobs 등과 같은 `TransactSetByInfo` 트랜잭션으로 쓴다. 쪽 읽기 실패·누락·다른 보관함 쪽·건수 불일치는 빈 보관함으로 취급하지 않고 확정을 `RETIRED_ARCHIVE_UNAVAILABLE`로 거절한다(작업은 READY 유지). 저장 실패 시 세션 캐시는 바뀌지 않는다.
  - 이미 CLAIMED인데 기록이 아직 대기 스냅샷(`retirementSnapshots`)에 남은 경우 `CharacterMetaApplicationLogic.RefreshOwner`가 보관함을 읽을 수 있을 때 같은 방식으로 옮긴다. 기존 in-value 기록에 같은 대원 ID가 있으면 그 자리에서 갱신한다.
  - UI 응답의 `retiredCareers`는 기존 기록 다음 보관함 기록 순으로 투영하며 편성 가능한 `characters` 목록과 분리한다. 보관함을 읽지 못하면 기존 기록만 보내고 `retiredCareersUnavailable=true`를 함께 보낸다.
  - 2026-10-15부터 메타 스냅샷의 `retiredCareers`는 응답 크기를 묶기 위해 첫 기록(은퇴 목록이 처음 여는 기록)과 보유 교관의 `sourceCharacterId`에 해당하는 기록만 담는다(교관 정원 20이면 최대 21건). 전체 건수는 `retiredCareerTotal`로 함께 보낸다. 저장된 기록은 줄이지 않으며 보관 위치·형식도 바뀌지 않는다.
- 자동 탐험의 중복 메타 반영을 막는 `Characters.characterMeta.lastSettledAutoRunIds`는 다음 자동 정산 메타 처리 때 현재 `PendingJobs.jobs`에 남은 jobId와 구형 슬롯 키의 표식만 보존한다. 완료 확인(ACK)으로 없어진 작업의 표식 정리는 새 메타 반영과 같은 저장 트랜잭션에 포함하며, 대원의 누적 활동 기록과 충성도는 보존한다.
- `CharacterMetaDomainLogic`은 디코딩된 aggregate만 변경하고, 엔티티 조회·권한 확인·저장과 rollback은 호출 Application의 `PersistenceUnitOfWorkLogic` 경계가 담당한다. 일반 메타 변경은 `CharacterMetaApplicationLogic`, 탐험 정산 메타 반영은 공유 컴포넌트 서비스인 `ExplorationSettlementServiceLogic`이 이 경계를 소유하고 `ExplorationSettlementApplicationLogic`은 기존 호출 표면을 유지한다.

### 5.2 Squads

- 일반 소대 슬롯 수·정원·완성 인원은 `SquadRuleData`가 소유하며 현재 값은 각각 3이다. 각 출전 편성의 대원은 서로 달라야 한다.
- 소대마다 독립 version을 가진다.
- 자동 탐험 상태는 소대 ID로 연결한다.
- 레이드와 챔피언십은 이 프리셋을 출전 편성으로 쓰지 않는다. 레이드는 출전 시 3인을 즉석 편성하고, 챔피언십 명단은 운영실 챔피언십 탭의 9인 스냅샷으로 저장한다.

### 5.3 ActiveRun

- ProfileCode당 진행 중 수동 Run은 하나다.
- Stage3 일반 정규 수동 탐험은 `runId`, 소유 ProfileCode, version, dungeonId, squad/member identity, 입장 operation, settlementId, origin/current mode, headerRevision 같은 **작은 `EPHEMERAL_RUN_V1` 헤더만** ActiveRun에 저장한다. 전체 squad snapshot·그래프·현재 노드·HP·보급·가방·XP·RNG·pendingBattle/replay는 같은 Player Entity RAM에만 둔다.
- legacy 저장본, writer-off, 현재 Stage3 대상 밖인 리그는 기존 full ActiveRun/checkpoint 저장 형식을 계속 읽고 쓴다.
- 진행 중 룰 변경의 영향을 막기 위해 필요한 rule version과 최소 snapshot을 고정한다.
- Client에는 미발견 노드, seed, 다른 사용자 식별자를 제거한 view만 보낸다.
- 차원 침략은 Run의 `environment`에 `invasionActive`, `invasionStartTick`, `invasionStartNodeId`, `invasionNextSpreadTick`, `erosionRevision`, `erodedNodes`를 저장한다. `erodedNodes[nodeId]`는 최초 침식 틱이며 0도 유효한 침식이다. 선택 필드 `invasionNextSpreadTick`이 없는 구형 Run은 현재 틱+40만 보충하며 기존 침식·보상·영수증을 보존한다. 키·스키마 버전·ID를 변경하지 않고 기존 TEXT_KEYS 및 packed 코덱을 사용한다. 원본 `frozenNodeLayout`은 유지하며 조회 시 침식된 노드는 `MONSTER`, 침략 중 미침식 일반 보스 노드는 `BOSS_GATE`로 투영한다.
- 보스 상태의 저장 키 `dimensionalBoss`와 전투 역할 `DIMENSIONAL_BOSS`는 호환을 위해 유지한다. Client projection에는 보스의 공개 상태를 `dimensionalInvader`로 전달한다. 과거 `collapseActive`·`suddenCollapseTriggered`는 침략 활성 상태로 이관하고 제거하며, 폐쇄 제한시간 `collapseTick`은 별도로 유지한다.
- 침식 지점에서 실패한 party에는 `invasionCargoLost=true`, `retainedRewardBp=0`을 기록한다. `SettlementLogic.BuildRewardCargo`가 이번 Run에서 회수한 지갑 재화·장비·아이템 전체에 유지율 0을 적용하며, 탐험 전에 창고에 있던 재산은 차감하지 않는다. 2026-10-22 이후 시작한 탐험(`nodeLootRuleVersion=1`)은 이 표식을 기록하지 않고 침식되지 않은 노드의 실패와 같이 정산한다(2026-10-23).

Maker의 `invasion` 예약은 다음 수동·자동 탐험 출발 트랜잭션에서 `Resources.nextExplorationInvasion=false`와 해당 탐험의 `environment.testForceInvasion=true`로 옮긴다. 첫 진행 틱에 침략을 발동하며, 출발 실패·중복 재전송은 예약을 새로 소비하지 않는다. 자동 탐험도 고정 snapshot에 같은 환경 필드를 보관한다. 게시 환경은 예약·소비 경로를 차단한다.

### 5.4 PendingJobs

- 자동 탐험은 소대별 항목으로 저장한다.
- Stage3 일반 정규 자동 탐험은 `jobId`, dungeon/squad/member identity, 지침, 시작 시각, entry operation, version, settlementId, origin/current mode, headerRevision과 `result.status=PENDING`만 가진 작은 `EPHEMERAL_RUN_V1` 헤더를 저장한다. ACTIVE header에는 `seed`, `liveCheckpoint`, fixed snapshot, `strategyPlan`, `nextStepUtcMs`, `pendingBattleId`, `lastLiveAction`, takeover 예약, 진행 가방/XP가 없어야 하고 `snapshotStorageKey`도 비어 있어야 한다. 전체 fixed snapshot/session/RNG/replay는 Player Entity RAM이 권위다.
- Stage3 일반 진행의 `AUTO_STEP`/ACK/LOAD와 30초·업무·퇴장 checkpoint는 PendingJobs 진행 본문을 쓰지 않는다. 같은 접속의 AUTO→MANUAL 인계는 RAM에 예약한 뒤 PendingJobs 작은 header 제거 + ActiveRun 작은 header + Characters 제한을 한 원자 저장으로 옮긴다. 전체 session 본문은 쓰지 않는다.
- 리그(`squad-league`)를 포함한 모든 탐험이 항상 `EPHEMERAL_RUN_V1` 헤더만 durable하게 남긴다. `EPHEMERAL_EXPLORATION_WRITER` 플래그와 리그 legacy 예외는 제거되었고, 로그인 시 알려진 미완료 ACTIVE/ACTIVE_WAITING_INPUT 또는 AUTO_EXPLORATION RUNNING 중 정산·draft·미지원 storageModel이 없는 판만 기존 이탈 정책으로 정리하고 해당 run lock을 해제한다. terminal·CLAIMED·미확인 형식·미수령 권리는 원문과 잠금을 보존한다. `LegacyTerminalMigrationLogic`은 검증 가능한 동결 정산만 원문 사본과 같은 원자 저장으로 이관하며 보상을 재계산하지 않는다. 변환할 수 없는 구형 기록은 원문 사본 `quarantine:terminal:<copyId>:<domain>`을 같은 원자 저장에 남긴 뒤 그 기록만 정리한다(ActiveRun은 `LEGACY_RUN_DISCARD` NONE 헤더, PendingJobs는 해당 AUTO 작업만 제거). 확정 후 SEV2 `LEGACY_TERMINAL_QUARANTINED`로 보고하며 미래 storageModel·레코드 손상은 격리한다. 정리 시 계정 키 `legacy-terminal-quarantine-index`(최대 64건)에 사본 포인터를 같은 원자 저장으로 남기며, 색인을 읽거나 쓸 수 없으면 정리하지 않고 격리한다. 변환기 예외(`LEGACY_TERMINAL_PLAN_EXCEPTION`)와 draft 조회 실패도 정리·로그인 실패가 아니라 격리한다. 변환한 영역이 쓰기 집합에서 빠지거나 로그인 transaction이 키 한도(20)를 넘으면 메모리를 원문으로 되돌려 격리하고, 로그인 후 범위 복구가 변환한다.
- 완료·수령·취소는 동일 action의 재요청으로 두 번 적용되지 않는다.
- 치료 `HEAL_LIGHT`·`HEAL_HEAVY`는 `RUNNING`·`READY` 동안 슬롯을 점유한다. `ClinicSlotPolicyLogic`이 최대 5개를 관리하고, 수령·취소로 빈자리를 만든다. 슬롯 번호가 없는 과거 작업은 `jobId` 순서로 빈자리에 배치하며 기존 작업을 삭제하지 않는다. 클라이언트가 지정한 자리와 서버 작업 생성 결과를 같은 PendingJobs 저장에 반영한다.
- 시설 시작 영수증이 보존된 요청은 작업 생성·비용 처리 전에 반환한다. 시작 영수증이 정리되어 신규 작업을 만드는 경우 비용은 서버 `jobId`별 `lifecycle-job-cost:<jobId>`로 차감해, 남아 있는 과거 요청의 비용 영수증이 신규 작업의 차감을 생략하지 않도록 한다. 신규 작업과 비용은 같은 트랜잭션에 저장한다.
- 시설 업그레이드는 기존 시설·최대 레벨 검사를 유지하며, 완료 요청의 lifecycle 영수증이 남으면 비용 차감 전에 반환한다. 새 업그레이드 비용은 `facility-upgrade-cost:<facility>:<targetLevel>`로 결합해 스카우트/치료소와 각 목표 레벨을 구분하고, 시설 레벨과 함께 저장한다. 재화 영수증과 lifecycle 영수증의 정리 시점 차이로 완료 비용이 재차감되거나 다음 단계 비용이 생략되지 않도록 한다.
- 마나 정제소(2026-10-26)는 lifecycle에 선택 필드 두 개만 더한다. `facilities.refinery`(정수 레벨, 없으면 1로 읽고 정규화 때 1로 보충)와 `manaRefinery{schemaVersion=1, slots{schemaVersion=1, "<칸 번호>": {resonatorId, sinceMs, stored}}, bank{schemaVersion=1, <마나석 id>: 수량}}`(첫 장착 때 생성). lifecycle `schemaVersion`은 5 그대로라 구버전 코드가 같은 기록을 읽을 수 있고, 구버전 정규화는 모르는 필드를 그 자리에서 보존한다. `manaRefinery`·`slots`·`bank`의 미래 schemaVersion, 음수/정수가 아닌 `facilities.refinery`, 알 수 없는 공명기·숫자가 아닌 `sinceMs`·음수 은행 수량은 로드·변경 전에 거절해 저장하지 않는다. 생산량은 저장하지 않고 서버 시각(`sinceMs`부터 지난 1시간 단위, 칸당 12개 상한)으로 계산한다. 판매(`mana-refinery-sell:<id>`)는 Resources에 메소를, 장착·해제(`mana-refinery-equip:`/`unequip:<id>`)는 Inventory 공명기 수량을 같은 UoW에서 바꾸고 lifecycle `appliedOps`에 요청 ID를 남긴다. 업그레이드 비용 영수증은 공용 `facility-upgrade-cost:refinery:<targetLevel>`이다.
- 시설 취소 환불은 서버 `jobId`별 `lifecycle-job-refund:<jobId>` 영수증으로 각 저장소에 반영한다. 다른 작업이 같은 요청 ID를 사용해도 환불이 합쳐지지 않으며, 이미 `CANCELLED`인 같은 작업은 환불 전에 반환한다. 취소 상태와 환불은 같은 트랜잭션에 저장한다.
- 은퇴 최초 수령은 `CLAIMED` 상태·대원 제거·교관 생성·시설 포인트 지급·소대/장비 연결 정리·귀속 장비 판매와 판매 대금 우편(`GeneralMail.mails["mail:retirement-sale:<jobId>"]`, 2026-10-10)·사실 outbox를 같은 UoW에 저장한다. 시설 포인트의 저장 키는 `retirementContributions.totalPoints`다. 완료 job의 중복 수령에서는 연결 정리를 다시 실행할 수 있지만 포인트를 다시 주지 않고 장비도 팔지 않는다(판매 기능 전에 은퇴한 대원의 창고 장비가 재수령으로 팔리지 않도록, 2026-10-10). 저장 실패로 UoW가 복원되면 미완료 job에서 최초 수령을 재시도한다.
- 신규 스카우트 수령 시 Inventory에 기본 힘·지능 기준 Lv1 검/스태프 1개와 공통 Lv1 방어구 1개 및 두 장착 연결을 생성하고 Characters·PendingJobs와 같은 트랜잭션으로 저장한다. 기존 Inventory.appliedOps의 `recruit-weapon:<characterId>` 키가 두 장비의 재지급을 막으며 장비는 canonical templateId로 저장한다. 두 칸 부족이나 어느 한 템플릿 오류는 부분 지급 없이 수령을 거절한다. 기존 지급 완료 영수증은 유지한다.
- 소대별 자동 탐험(전략·결과 DTO) 외에 스카우트·치료·승급의 시설 수명주기 Job, 이적시장 outbox, 멱등성 보장을 위한 appliedOperationIds를 함께 포함하며, 페이로드 한도는 `PersistenceDomainData.csv`에 따라 `warnBytes = 49152 (48KB)`, `maxBytes = 65536 (64KB)`로 관리된다.

### 5.5 Resources·Inventory·RunHistory

- 원한 서린 결정 반출 정리(2026-10-08): Inventory schema 1/2의 기존 `stackables.resentment_crystal`은 계정 로드 마이그레이션에서 0으로 바꾸고, 원래 수량은 선택 필드 `dungeonOnlyItemCleanup={schemaVersion=1,stackables,items}`에 보관한다. 과거 `items` 인스턴스 형식의 결정은 전체 행을 `dungeonOnlyItemCleanup.items[instanceId]`에 옮겨 활성 보유 목록에서 제외한다. 다른 재화·장비·영수증·미수령 작업과 진행 중 ActiveRun의 결정은 보존한다. 카탈로그 ID·저장 키·Inventory schema는 유지한다. 반복 로드는 수량을 다시 누적하지 않으며, 미지원 버전·잘못된 수량·백업 충돌은 원본 payload를 교체하지 않고 기존 계정 로드 실패/저장 차단으로 이어진다. 로그인 마이그레이션의 기존 저장 경로로 DB에 반영하므로 미접속 계정은 다음 로드 시 정리된다. 구버전 서버/롤백 코드는 반출 규칙을 모르므로 재반출 가능하며 새 버전 재접속에서 추가분만 보관·정리한다. 운영 DB 전체 일괄 수정은 실행하지 않았다.
- 꽃 보유량 정리 확장(2026-10-08): 사용자 요청으로 꽃 5종 `luminous_bloom_forest`·`luminous_bloom_lava`·`luminous_bloom_snow`·`luminous_bloom_ruins`·`luminous_bloom_underwater`도 위 계정 정리 대상에 추가한다. 각각의 스택 수량을 0으로 바꾸고 과거 인스턴스는 원본 행을 보관한다. 기존 `dungeonOnlyItemCleanup`에 원한 서린 결정 기록이 있으면 보존한 채 꽃 기록만 추가하며, 반복 로드로 재누적하지 않는다. 진행 중 Run의 꽃·약탈·제단 제물·다른 계정 아이템·미수령 보상과 영수증은 유지하고, 구버전 확정 cargo나 우편 보상도 꽃을 계정에 새로 추가하지 않는다. 비정상 꽃 수량은 다른 항목을 부분 정리하지 않고 전체 초안을 거절한다. 미접속 계정은 업데이트 후 다음 로드/기존 저장 경로에서 반영한다. 카탈로그 ID와 Inventory schema/저장 키/백업 schemaVersion 1은 유지한다.
- 꽃 확장 검증: 로컬 48개 검사에서 5종 채집/보스 강화 지급의 중복 방지·제단 수량·반출/긴급 탈출 슬롯 제외·구 cargo 재처리·단일/복수 지급 차단·schema 1/2 스택/인스턴스 원본 보관·정리 후 재로드·오류 시 원본 보존·6개 언어 CSV를 확인했다. Maker 접근 중단 지시 이전의 실제 검사에서는 재빌드 오류 0개, 기존 계정 로그인 `LOAD_OK`, 결정과 꽃 6종의 스택/인스턴스 12개 정리→JSON 저장 형식→재로드/반복 무변경(`DUNGEON_ITEM_CLEANUP_NATIVE_PASS`), 꽃 5종의 제단 수량 1·반출 0·반출 슬롯 제외(`FLOWER_RUN_ONLY_PASS`), 한국어 설명 5종(`FLOWER_DESCRIPTION_PASS`)을 확인했다. 이 12개 검사는 분리된 합성 데이터이며 실제 계정·DataStorage에 쓰지 않았다. 운영 DB 전체 일괄 수정·실제 출시 계정 사본 검증은 미실행이다. 당시 별도 창고 UI의 `WarehousePresentationLogic.ApplyWarehouseGeometry` nil 오류는 이 작업 범위에 포함하지 않았다. 사용자 지시에 따라 이후 Maker 도구 호출은 중단했다.
- MSW JSON 호환 수정(2026-10-08): `dungeonOnlyItemCleanup.stackables`·`items`는 빈 Lua 테이블 대신 `schemaVersion=1` 헤더를 가진 맵으로 생성한다. MSW `JSONEncode`는 빈 `items={}`에서 `LuaTableToJsonType.UnknownType`을 내므로 로드 중 정리 후 직렬화가 실패했다. 기존 빈 백업 맵을 읽은 경우에도 헤더를 보충하며 원본 수량·행은 유지한다. 헤더가 없는 구형 `Inventory.items`에서 마지막 결정·꽃 인스턴스를 제거하여 맵이 비는 경우에도 `schemaVersion=1`만 보충한다. 다른 아이템이나 확장 필드가 남은 맵은 그대로 유지한다. 이 수정은 Inventory 저장 키·schema와 지급 영수증을 바꾸지 않는다.
- 결정 수정 초기 검증: `dungeon_only_crystal_regression.py`는 출시 schema 1/2 형태의 합성 저장 사본으로 읽기→정리→직렬화→재로드, 원본 수량/인스턴스 보관·재실행·영수증/미수령 상태 보존·오류 시 원본 유지와 구 cargo 재처리를 검사한다. 빈 테이블을 거부하는 JSON 포트도 포함한다. 빈 백업 맵의 실패와 버전 헤더를 둔 맵의 직렬화 성공을 Maker에서 재현했고, 재빌드 오류 0개와 초기 로컬 검사 32개 통과를 확인했다. 이후 로그인과 정리→재로드의 실제 확인 결과는 위 꽃 확장 검증에 기록한다. 실제 출시 계정 사본 및 운영 DataStorage 저장은 미확인이다.
- 직렬화 회귀 보강: `independent_level_up_skill_regression.py`는 빈 테이블 거부 포트와 실제 `CharacterDataComponent.ReplaceData`로 신규/구형 교관 분리 후 저장 형식→재로드 및 독립 획득권·원본/영수증 보존을 확인한다. `dungeon_only_crystal_regression.py`는 schema 1/2의 헤더 없는 마지막 결정·꽃 인스턴스 6종과 확장 정보가 남는 경우를 검사한다. 관련 회귀 78건 통과이며 이번 보강의 Maker 및 실제 출시 계정/운영 DB 검증은 미실행이다.
- 재화와 수량은 0 이상의 integer다.
- 차원 결정 파편은 `Resources.wallet.dimension_crystal_fragment`에 저장한다. `ResourceLedgerData`의 `store=WALLET`, `category=MATERIAL`이며 `Inventory.stackables` 아이템으로 중복 저장하지 않는다. 차원 결정은 기존 `wallet.dimension_crystal`을 사용한다.
- 영혼석(2026-10-22, Inventory `soulStoneDataVersion` 1): 마법각인은 장비가 아니라 영혼석에 붙는다. `Inventory.soulStones[soulStoneId] = {soulStoneId, kind="SOUL_STONE", color=RED|BLUE|GREEN, slot=WEAPON|ARMOR|ACCESSORY, origin=MIGRATED|CRAFTED|STARTER, sourceItemInstanceId, boundCharacterId, locked, engravingSockets[1..3]}`, `Inventory.equippedSoulStonesByCharacter[characterId] = {red, blue, green}`(빈 값 `""`). 두 맵은 `schemaVersion=1` 헤더를 가진다. 계정 로드 마이그레이션(표식 없음 → `soulStoneDataVersion = 1`, `growthDataVersion`은 3 유지)은 점유 소켓이 있거나 보류 중인 혼돈 선택의 대상인 장비마다 `soul-migrated:<itemInstanceId>` 영혼석을 장착 해제 상태로 만들고(결정적 id라 재실행해도 1개), 장비 소켓은 빈 3칸으로 비우며 원래 소켓은 `soulStoneMigration.items[itemInstanceId] = {templateId, slot, equipmentLevel, soulStoneId, sockets}`에 보관한다. 보류 중인 혼돈 선택은 `itemInstanceId`를 새 영혼석으로, `targetKind="SOUL_STONE"`, `sourceItemInstanceId`를 원래 장비로 바꾼다. 슬롯을 알 수 없는 장비가 있으면 `SOUL_STONE_SLOT_UNKNOWN`으로 이전을 실패시켜 저장을 막는다. 이전 완료(`SoulStonePolicyLogic:IsMigrated`: 표식 1 또는 10-23 이전 빌드가 쓴 growthDataVersion 4) 계정만 장착 영혼석 소켓을 전투에 합산한다(장비 소켓은 이전 전에만). growthDataVersion 4 저장본은 이전을 다시 돌리지 않고 3 + 표식으로 1회 정규화한다. 라이브 24652947a는 growthDataVersion 0~3만 읽으므로 표식을 분리해 롤백 서버도 계정을 열며, 라이브는 모르는 루트 필드·영혼석 분기·`tg_*` stackable을 거부하지 않고 저장 때 그대로 남긴다(`storage/soul_stone_live_rollback_regression.py`). `soulStoneDataVersion`이 1이 아니면 `INVENTORY_SOUL_STONE_SCHEMA_UNSUPPORTED`로 저장을 막는다. 제작소 영혼석은 `soul-crafted:<receipt>:<n>` id로 영수증과 함께 지급하며, 2026-10-24부터 신규 계정 기본 인벤토리(`InventoryDefaultDataDomainLogic.GrantStarterSoulStones`)만 시작 대원마다 빈 `soul-starter:<대원 stem>-red|blue|green`(origin `STARTER`)을 만들어 장착한다. 스키마 1 이관은 기본값의 장비·장착 칸만 복사하므로 기존 계정에는 생기지 않고, 결정적 id라 재실행해도 늘지 않는다. 계정 보유 상한은 `SOUL_STONE_CAPACITY`다. 대원 방출 시 영혼석은 창고로 돌아가고, 운영 로스터 초기화는 영혼석을 남긴 채 장착만 해제한다.
- 전술장비(2026-10-22): 제작소에서 만든 `tg_heal_potion_1..3`·`tg_smoke_bomb_1..3`·`tg_scout_circle_1..3`·`tg_trap_kit_1..3`은 `Inventory.stackables[gearId]`에 저장한다(`ResourceLedgerData` `store=STACKABLE`, `category=CONSUMABLE`). Inventory schema·저장 키는 바꾸지 않으며 기존 계정은 schema-2 마이그레이션이 키가 없을 때만 0을 채운다. 제작 영수증은 `Inventory.appliedOps`·`Resources`의 원장 영수증(`workshop-craft:<clientActionId>:gold|wallet|stack:<gearId>`)을 사용한다. 정의는 서버 전용 `TacticalGearData.csv`이며 `gearId`는 출시 후 삭제·재사용하지 않는다.
- 노드 전리품·던전 장비 런 상태(2026-10-22): ephemeral 수동 런 RAM(자동 탐험은 고정 snapshot의 같은 런 구조)에만 있다. `manual.nodeLootRuleVersion=1`이 있는 런만 12칸 상한(`MANUAL_BAG_SLOT_LIMIT`)과 아래 필드를 쓴다. 노드 전리품은 `manual.nodeLoot[nodeId] = {recoveredResources, recoveredItems={rows}, cargoOrder}`(가방과 같은 형식, 런 종료 시 소멸). 파티별 착용 장비는 `party.memberEquipment = {schemaVersion=1, members={[characterId]={schemaVersion=1, WEAPON|ARMOR|ACCESSORY={templateId,itemLevel,sourceItemId,optimizedCharacterId}}}, startItemIds}`이며 `sourceItemId`는 계정 장비 인스턴스 id(던전에서 얻은 장비는 빈 문자열)다. 가방의 계정 장비 행은 `EQUIPMENT_ITEM:<sourceItemId>` 키로 개체마다 한 칸이다. 넘침 기록은 `party.lastBagOverflow`. 플레이어 소대가 본 주머니 기억은 `party.lootSighted = {[nodeId]=true}`(2026-10-25, 선택 필드, 비면 필드 자체를 지움)다. 명령·단계가 끝날 때마다 `NodeLootDomainLogic.ObservePlayerLoot`가 소대가 서 있는 노드만 갱신한다. 이 필드가 없는 진행 중 런은 기억이 빈 상태로 시작하며, 서 있는 노드의 주머니는 바로 보인다. 구 코드는 이 필드를 읽지 않는다. 정산 화물에는 `cargo.dungeonEquipment = {schemaVersion=1, members, startItemIds}`가 얼어 들어가고, `SettlementRewardSupportLogic.SupportGrantInventoryData`가 정산 op id의 `appliedOps` 영수증 하나로 최종 착용 장비 장착(새 장비는 `<op>:worn:<characterId>:<slot>` 인스턴스 생성)·가져온 출발 장비 장착 해제·회수 못 한 출발 장비 삭제(그 런 대원에게 장착됐거나 미장착인 것만)를 함께 처리한다. 배포 전 런·정산에는 이 필드가 없으며 없으면 기존 정산을 그대로 쓴다.
- 전술장비 런 상태(2026-10-22): 들고 간 장비는 계정 DB가 아니라 ephemeral 수동 런 RAM의 `party.tacticalGear{schemaVersion=1,slots,loadoutOperationId}`(자동 탐험은 고정 snapshot `tacticalGear`)에만 있고, 약탈 계획·정산 화물은 이 필드를 읽지 않아 빼앗기거나 계정으로 돌아오지 않는다(런 종료 시 소멸). 런 내 부가 상태는 `party.tacticalScoutReveal`·`party.tacticalRetreat`·`party.tacticalReceipts`·`party.sharedBossRetreatNotice`·`manual.tacticalTraps[nodeId]`·`manual.liveCombat.receipts/commands/retreat`, 공유 보스 원장 행의 `paidDamage`·`paidShareBp`, `encounter.retreatPaidUnits`다. 배포 전 런에는 모두 없으며 없으면 장비 없음으로 해석한다. 2026-10-24 힐링 포션은 전술장비 칸이 아니라 가방 아이템이다. 수동 탐험 시작 때 계정 stackable `healing_potion_1~3`을 빼서 `party.recoveredItems`에 `CONSUMABLE` 행(dropKey `carried-bag:<operationId>:<gearId>`)으로 넣고 `party.carriedBagItems{schemaVersion=1,operationId,items{gearId=수량}}`에 반입량을 남긴다(첫 행동 전 취소 환불은 가방에 남은 양까지만). AI 라이벌 시작 포션은 dropKey `rival-start-potion:<partyId>`로 같은 가방에 들어간다. 가방 행이라 약탈·패퇴 드롭·정산 귀환이 일반 아이템과 같고, 남은 포션은 정산 stackable로 계정에 돌아온다. 저장된 전술장비 칸의 옛 kind `HEAL_POTION`은 회복 마법진(`RECOVERY_CIRCLE`)으로 읽는다.
- 탐험 중 파편·결정은 party의 `recoveredResources`에 적재하고 탐험 정산에서 보존율을 적용한 뒤 지갑에 합산한다. 침략 보스 처치 경험치는 기존 보스 티어 성과 규칙을 따른다.
- 파편 교환은 `ResourceExchangeApplicationLogic` → `PlayerResourceComponent.ExchangeDimensionFragments` → `PlayerResourceSupportLogic.SupportExchangeDimensionFragments` 경로다. `Resources` UoW에서 100개 차감과 결정 1개 지급, `dataVersion` 증가, `appliedOps`의 `dimension-fragment-exchange:<clientActionId>` 기록을 함께 처리한다. 기존 bounded operation 기록을 사용하며 유료 구매용 영구 영수증은 만들지 않는다. 공개 RPC는 Character bridge 정책에 등록되어 있다. 저장 실패 시 두 잔액과 appliedOps를 함께 복구하며, 동일 요청 재시도는 현재 dataVersion으로 무변경 성공한다.
- 지급·소비 operation ID는 bounded 기록으로 중복 적용을 막는다.
- 장비 소유권과 장착 상태는 함께 검증한다.
- 계정 음량은 `audioSettings={masterVolume,bgmVolume,sfxVolume}`, 감소 모션은 별도 `displaySettings={schemaVersion,reducedMotion,mapLandmarks?}`이다. `mapLandmarks={BOSS,TREASURE,ALTAR}`(boolean, 2026-10-20)는 던전 지도 랜드마크 토글이며, 없으면 보스 켜짐·보물상자·제단 꺼짐으로 읽는다. schemaVersion은 1 그대로이고 구버전 코드는 이 필드를 그대로 보존한다. 접근성 값을 `audioSettings`에 섞지 않는다. 설정 변경은 분리된 Resources 초안에서 해당 필드만 갱신하여 알려지지 않은 기존 하위 확장 필드와 다른 자산·영수증을 보존한다.
- 계정 공용 외형 프리셋은 `Resources.appearancePresets` 선택 필드다. `schemaVersion=1`과 문자열 슬롯 키 `"1"`·`"2"`·`"3"`을 사용하고, 없는 슬롯은 비어 있는 상태다. 구 저장은 마이그레이션 없이 유효하다. 각 슬롯은 `selectionCode`(기존 11필드 뒤에 피부·눈 장식·얼굴 장식·귀걸이·귀 인덱스를 붙인 16필드; 구 11필드도 수용), `seed`, `appearanceStyle`, `bodyRuid`, `eyeAccessoryRuid`, `faceAccessoryRuid`, `wingCosmeticId`, `revision`을 저장한다. 세 RUID 필드는 구 프리셋 호환용이며 확장 선택을 덮어쓰지 않는다. 동일 외형 저장은 무변경 처리하며 덮어쓰기는 기대 revision이 일치할 때만 적용한다. 저장 버튼은 Resources를 dirty로 표시하고 기존 주기·UserLeaveEvent 저장으로 합쳐 처리하며 별도 키·조회·즉시 저장은 추가하지 않는다.
- RunHistory는 최근 최대 20건을 유지하고 저장 문장보다 결과 code와 요약 fact를 우선한다. `RunHistoryComponent.BuildBoundedPayload`가 실제 저장 코덱 적용 후 `PersistenceDomainData.warnBytes`(현재 24,576바이트, 유효하지 않으면 maxBytes 30,720바이트)도 검사한다. 경고선 기준으로 정리하므로 평상시 정산에서 PAYLOAD_SIZE_WARNING이 나지 않고 maxBytes는 저장 조정자의 최종 거부선으로 남는다. 초과 시 sequence가 오래된 완전한 기록부터 정리하며 최신 기록·보상 내역·기존 리플레이 삭제 영수증은 보존한다. 따라서 실측 계정(19건 저장 29,825바이트, 건당 약 1.6KB)에서는 약 15건, 큰 기록이 있으면 더 적게 보관된다. 삭제 대상 리플레이는 pendingReplayDeletes에 예약하고 기존 정산 트랜잭션 성공 뒤 기존 정리 경로에서 처리한다. 저장 실패 시 기록 정리도 UoW로 원복한다. 최신 1건과 영수증만으로 상한을 넘는 예외는 증거를 버리지 않고 기존 저장 검사가 거부한다. 계정 단위 REVIEW 정리 정책은 변경하지 않는다.

### 5.6 PlayerCore — 원정대 공개 identity

- 원정대 이름과 마크는 `PlayerCore` payload의 **선택 필드** `expeditionName`(string) · `emblemId`(string) · `ownedEmblemIds`(string 배열)다. 셋 다 없어도 유효한 payload이므로 `schemaVersion`을 올리지 않았고 migration도 필요 없다.
- 리그 저장 도메인에 두지 않은 이유는 이 값이 리그 전용이 아니기 때문이다. 친구 추가·랭킹·우편·이적시장·DIAMOND 고스트가 같은 값을 읽으므로 계정 프로필이 소유해야 도메인 경계가 맞는다.
- 공개·리그 와이어에는 `emblemId`만 흐르고 RUID는 흐르지 않는다. 단, 프로필 편집 DTO의 `options[]`는 선택 화면이 별도 카탈로그 결합 없이 렌더하도록 `emblemId`·`spriteRuid`·`unlocked`를 함께 보낸다. 서버는 id의 보유 여부를 검증하고, 다른 클라이언트 화면의 RUID 해석은 `LeagueEmblemData`가 담당한다(그래서 이 카탈로그는 `serveronly=false`다).
- 이름 정규화는 서버가 단독으로 한다: 앞뒤 공백 트림 → 2~12자(UTF-8 문자 수) → 제어문자/`<`/`>` 거부 → 금칙어(`CharacterReservedNameData` 재사용). 실패 코드는 `EXPEDITION_NAME_LENGTH_INVALID` / `EXPEDITION_NAME_CHARACTER_INVALID` / `EXPEDITION_NAME_RESERVED` / `EXPEDITION_EMBLEM_LOCKED` / `EXPEDITION_EMBLEM_UNKNOWN`이다.
- `ownedEmblemIds`는 이벤트 지급분만 담는다. `LeagueEmblemData.defaultUnlocked=true` 행은 저장하지 않고 카탈로그가 답하므로, 기본 개방 문장을 늘려도 저장 데이터를 손대지 않는다. 이벤트 전용 마크는 공개 RPC가 아니라 `EXPEDITION_EMBLEM` trusted entitlement만 지급하며, entitlement 중복 기록(`Resources`)과 보유 목록·`dataVersion`(`PlayerCore`)을 같은 UoW로 원자 저장한다.
- 리그 순위표의 플레이어 행은 이 값을 시즌 데이터로 복사하지 않고 live로 읽는다. 그래서 개명이 과거 라운드 행까지 즉시 반영된다.

### 5.7 League — 시즌·진행권·열린 경기 계약

- `League`는 `PlayerLeagueComponent`가 소유하는 schema 1 영속 도메인이다. `hasSeason`·`season`·`ticket`·`pendingMatch`·`pendingSettlement`·`lastAcknowledgedSettlementId`·최근 6개 `seasonHistory`를 저장하며, ActiveRun이나 자동 잡 본문은 복제하지 않는다.
- 2026-10-23 1:1 개편: 새 시즌은 `season.format="DUEL_V1"`·`phase="DUEL"`이고 `battleSize`·`roundsToWin`·`revealOpponents`, 대진 `schedule.rounds[]={roundIndex, pairs="a-b,..."}`, 다이아 판 사이 상태 `series={roundIndex, opponentTeamIndex, games[], lastActionId, startedAtUtcMs}`를 저장한다. 순위 행에는 `wins`·`losses`·`roundsFor`·`roundsAgainst`가 추가된다. 1:1 결산은 `pendingSettlement.format="DUEL_V1"`과 `won`·`points`·`playerResult`·`otherResults`를 담는다. 개편 전 시즌은 `legacySeasonArchive={schemaVersion=1, reason, archivedAtUtcMs, season}`에 한 번만 보관한다. 보관 시즌은 상대 로스터 본문 `teams[].members`를 빼고 `teams[].memberCount`·`membersOmitted=true`를 남긴다(저장 예산). 원 저장값 검증은 `season` 표가 없는 보관본을 거절한다. 개편 전 코드는 `phase="DUEL"`을 잘못된 시즌으로 보고 저장 없이 리그 처리만 실패한다.
- `pendingMatch`는 `phase`·`roundIndex`·`dungeonId`·`themeId`·`squadId`·`memberIds`·`clientActionId`·`startedAtUtcMs`·`progressMode`를 가진 열린 경기 계약이다. `progressMode`가 없는 기존 payload는 `MANUAL`로 읽어 schema를 올리지 않고 호환한다.
- `pendingSettlement`는 경기 정산 완료 후 클라이언트가 2단계 연출(매치 결산 → 12팀 순위 변동)을 확인하고 ACK할 때까지 유지되는 결산 상태 계약이다 (`active`, `settlementId`, `roundIndex`, `phase`, `standingsTransition` 등).
- `MANUAL`은 별도 `ActiveRun` key의 상태·소대·던전·대원·`startActionId`를 pendingMatch와 대조해 재개한다. `AUTO`는 ActiveRun을 만들지 않으며 전략 확정 뒤 생성되는 자동 잡은 `PendingJobs`가 소유한다.
- 정산은 pendingMatch의 모드와 같은 claim만 허용한다. 수동 `ClaimResult`(`RequestClaimResult`)와 자동 `ClaimAuto`(`RequestClaimAutoExploration`)가 각각 리그 정산 훅을 호출하고, 정산이 끝나면 pendingMatch를 해제하며 `pendingSettlement`를 기록한다. 클라이언트가 연출 완료 후 `RequestAcknowledgeLeagueSettlement`를 보내면 `pendingSettlement`가 해제된다. 이 리그 훅이 추가로 변경하는 영속 도메인은 `League`다.

## 6. 공유 데이터

다른 사용자와 경쟁하는 기능은 개인 저장과 분리된 GlobalDataStorage를 사용한다.

| 영역 | 저장 원칙 |
|---|---|
| 공개 소대 snapshot | 익명화·만료·크기 제한, 원본 캐릭터 소유권과 분리. 단 **팀 단위 identity(`expeditionName`/`emblemId`)는 의도적으로 익명 경계를 넘는다** — 다른 계정에 보여야 하는 값이기 때문이며, 대원 개인 식별자는 계속 익명화된다 |
| 연맹 | 구성원·공헌·공동 목표를 CAS 재시도 가능한 작은 payload로 관리 |
| 시즌 | 등록 snapshot과 결과를 주차별 key로 분리 |
| 이적시장 | 매물, 입찰 escrow, 마감, 낙찰, 우편 outbox를 서버 권위로 관리. GlobalDataStorage `DungeonExplorersTransferMarket`의 `market:v1` 논리 aggregate이며 Maker도 같은 경로를 쓴다. 작은 상태는 기존 v1 문서로 저장하고 한도를 넘으면 같은 key를 `MARKET_PARTS_1` CAS head와 불변 조각으로 전환한다(2026-10-13). 최초 생성은 SortableDataStorage `DE_MARKET_INIT_V1`의 `DungeonExplorersTransferMarket:market:v1` 번호 1을 받은 서버만 비어 있음을 다시 확인한 뒤 한 번 쓴다 |

방출 고정 보상은 캐릭터 육성도에 따른 시스템 지급이며 낙찰금과 연결하지 않는다. 2026-10-21부터 방출은 시장 매물을 만들지 않는다. 방출 저장(Characters·Squads·Inventory·Resources·GeneralMail·PendingJobs 한 unit of work)은 `Resources.appliedOps`의 `market-release-payout:release:<clientActionId>` 영수증을 함께 남기며, 같은 요청 재시도는 이 영수증과 대원 부재로 완료를 판정해 재지급하지 않는다. 새 저장 필드는 추가하지 않았다.

시장 정산은 기존 화면 진입 경로에 더해 `TransferMarketPeriodicLogic`가 서버마다 기본90초 간격의 REFRESH 한 번을 수행한다. `RESILIENCE_MARKET_SLOW_POLL_ENABLED`를 운영 화면에서 켜면 카탈로그의180초를 선택한다. 서버 고정 예산은 읽기1회3크레딧 가정으로90초2 Get/분,180초1 Get/분이며 유저별 변동 비용과 분리한다. 접속자0명은 건너뛰고 무변경은 저장하지 않으며, 주기 CAS 충돌은 재시도하지 않는다. 성공 결과는 서버 메모리에만 보관해 `MARKET_ACTIVITY` 배지를 계산한다. `BuildCountsJson`은 시장 DB를 조회하지 않는다. 실제 화면·입찰·수령은 계속 fresh read를 사용하며, 이 서버의 성공 CAS 결과로 배지 snapshot을 추가 읽기 없이 갱신한다. 이 변경은 영구 키·schema를 추가하지 않는다. 구버전 서버 혼합과 중복 정산 방지는 동일 CAS 계약으로 호스트 검증했으며 Maker 검증은 최종 통합 후 수행한다.

이적시장 재시도 기록은 다음과 같이 보존한다. 기존 논리 schema 1은 유지하고 해당 상태 필드를 선택적으로 보충한다. 분할 저장의 물리 envelope만 schema 2이다.

`TransferMarketStorageLogic.LoadState`는 도메인의 `NormalizeState` 기본값 보충 전에 루트·컬렉션·매물/입찰/계정별 레코드의 헤더와 타입, 시장 revision·일자 정수, dense 문자열 `listingOrder` 및 계정별 환불·영입·우편 배열을 검증한다. 미지원 버전·손상된 컬렉션은 `MARKET_STORAGE_INVALID`로 반환하여 CAS·보관·정산에 전달하지 않고 원문을 보존한다. 구형 누락 헤더·선택 컬렉션은 계속 보충할 수 있으며 기존 미수령 권리·입찰/방출 영수증·알 수 없는 확장 필드는 재해석하거나 삭제하지 않는다. 개별 매물·환불·영입 레코드의 업무 상태 검증과는 별도 경계다. 분할 reader는 알려진 코덱·8개 필드 참조·바이트 길이·체크섬과 논리 version 일치를 검사한다. 조각 누락/손상 시 head가 실제로 바뀐 경우만 새 head로 재시도하고, 현재 head의 실패를 빈 시장으로 저장하지 않는다. 최초 전환 전 원본 v1 문자열을 바이트 그대로 별도 조각에 보관하며 백업과 새 조각 전체의 ACK 뒤에만 head CAS를 실행한다. 부분 저장·CAS 불확실 결과는 원본과 거래 의도를 보존한다. 확정된 CAS 충돌은 해당 시도의 미게시 새 조각만 회수하며 재사용 조각·원본 백업은 지우지 않는다. 분할 후 구형 writer는 schema 2를 거절하므로 롤백에도 새 reader를 유지한다. 원본 백업은 복구 조사용이며, 이후 성립한 거래를 버리고 과거 원장으로 자동 복원하지 않는다.

`MarketCatalogLogic`의 NPC 생성 정수 필드와 선택 가중치 총합은 기존 `CoreSchemaLogic`의 정확한 JSON 정수 범위에서만 승인한다. 개별 값이 정수여도 합계가 표현 범위를 넘으면 readiness를 게시하지 않는다. 현재 CSV 값·가격·성장 정책과 저장된 매물의 확정 값은 바꾸지 않는다.

| 소유 위치 | 기록 | 보존 조건 |
|---|---|---|
| Resources.financialOps | market-bid:<clientActionId>, kind=MARKET_BID, profileCode/listingId/amount 지문, debit, 차감 전 확인한 marketVersion 및 새 의도의 listingVersion, 서버 operationId, DEBITED/COMMITTED/COMPENSATED, marketAckPending | DEBITED 또는 ACK 전 상태는 개수·바이트 정리에서 제외; 완료·ACK된 이력만 최근 64건 및 Resources 바이트 예산에 맞춰 FIFO 정리 |
| Global 시장 bidOperations | 서버 operationId별 계정·지문·성공/거절 결과 | 로컬 terminal 상태 저장 후 ACK_BID까지 유지; 매물 삭제와 독립 |
| Resources.appliedOps | refund:<entitlementId> → amount, marketAckPending | 전역 환불 ACK 전 개수/바이트 정리에서 제외; ACK 후 pin 해제 |
| PendingJobs.marketReleaseOutbox | 2026-10-21 이전 방출 저장이 남긴 활성화 의도(구형). 새 방출은 기록하지 않음 | 분기 형식은 계속 읽는다. 행은 게시 없이 로컬 ACK 저장이 확인되면 제거하고, 로드 실패·쓰기 진행 중에는 보존 |

`publishedAtUtcMs`는 구형 유저 매물이 공개될 때 기록했던 선택 필드다. 2026-10-21부터 REFRESH(`RetireLegacyUserListings`)는 `USER_RELEASE` 매물 중 `RELEASE_PENDING`과 입찰 없는 `LISTED`를 `DELETED`(`deletedReason=RELEASE_LISTING_DISCONTINUED`, 대원 스냅샷 제거)로 닫고 기존 보관 경로(`retired:`·판매자 `mr:` 기록)로 옮긴다. 입찰이 성립한 `BIDDING` 매물의 기한·가격·입찰은 그대로 유지해 마감 시 낙찰 영입·환불·알림을 만든다. `appliedOps`·`bidOperations`·환불·영입·우편 기록은 바꾸지 않으며 스키마 버전도 바꾸지 않는다. REFRESH는 더 이상 다른 계정의 PendingJobs를 읽지 않는다. MARKET 초기화는 미완료 입찰을 먼저 확정하여 공유 purge가 그 결과까지 처리하도록 한다.

구형 boolean 환불 기록은 남아 있는 항목만 재지급 없이 이관한다. fingerprint가 없는 구형 입찰 차감 기록으로 새 입찰을 실행하지 않는다. 내부 거래 원장은 공개 snapshot DTO에 추가하지 않는다. marketVersion은 구형 MARKET_BID 의도에는 없을 수 있으며 새 의도에는 양의 안전 정수로 저장한다. listingVersion도 선택 필드이며 새 의도에만 추가한다. 기존 의도는 원래 전역 버전 비교로 복구하고, 새 의도는 대상 매물 변경을 비교하되 전역 버전 역행 차단도 유지한다. 용량 부족의 환불은 확인된 CAS 버전 변경으로 과거 요청을 차단한 뒤에만 허용한다. 구형 RELEASE_PENDING 예약은 소유 계정과 무관하게 위 REFRESH 정리로 닫는다. 공용 Characters.lastActionId는 방출 중복 증거가 아니며 실제 제거와 이적 보상금 영수증으로 판정한다. 환불 일괄 수령은 기존 Resources 바이트 정책에 맞춘 여러 저장/ACK로 실행하고 새 스키마·영구 ID를 추가하지 않는다. 실패한 묶음만 되돌리고 앞서 확정된 지급은 보존한다.

### 6.1 연맹 정적 DB 유지보수

연맹의 GlobalDataStorage payload에는 선택 결과와 진행 상태만 저장한다. 운영 수치와 콘텐츠 정의는 아래 UserDataSet이 단일 원본이며 `AllianceLogic`에 ID별 조건문을 추가하지 않는다.

| 수정하려는 내용 | 단일 원본 | 핵심 열 |
|---|---|---|
| 인원·채팅·공지·기록·전쟁 제한 | `AllianceRuleData.csv` | `ruleId`, `valueType`, `numberValue`/`boolValue` |
| 연맹·시즌·챔피언 등이 공유하는 UTC 일·주 단위 | `CalendarRuleData.csv` | `ruleId`, `integerValue`, `sortOrder` |
| 일일·주간 임무 | `AllianceMissionData.csv` | `missionId`, `cadence`, `canonicalPrefix`, `score` |
| 공헌도 상점 | `AllianceShopData.csv` | `itemId`, `contributionCost`, `grantJson`, `grantVersion` |
| 문장·회관·트로피·기념물 | `AllianceIdentityData.csv` | `itemId`, `category`, 비용·업적 요구, `defaultOwned` |
| 전쟁 경로 목표와 난이도 | `AllianceWarObjectiveData.csv` | `objectiveId`, `difficultyMin`, `difficultyMax` |
| 전쟁 점수와 보상 환산 | `AllianceWarScoringData.csv` | `ruleId`, `numberValue` |

모든 `sortOrder`는 1부터 끊김 없이 유지한다. boolean은 소문자 `true`/`false`만 허용한다. 상점 `grantJson`의 key는 `ResourceLedgerData`에서 `store=WALLET`인 활성 `itemId`를 참조하며 수량은 양의 정수여야 한다. 연맹 공헌도 상점은 지갑 재화만 지급하므로 메소와 창고 아이템은 여기서 지급할 수 없다. 카탈로그는 `itemId`, `grantVersion`, 비용, key 정렬된 grant로 멱등성 fingerprint를 자동 생성한다. 비용이나 보상이 바뀌면 `grantVersion`도 올리고, 기존 `missionId`, `itemId`, `objectiveId`는 출시 후 다른 의미로 재사용하지 않는다.

아이덴티티는 `emblem`, `hallBackground`, `trophy`, `monument`마다 활성 `defaultOwned=true` 행이 정확히 하나 필요하다. 보스 가중치 세 항목의 합은 항상 100이어야 한다. 새 전쟁 목표는 점수 처리 방식도 필요하므로 데이터 행만 추가하지 말고 `AllianceLogic.SimulateWar`의 명시적 처리와 검증 allow-list를 함께 확장한다.

### 6.2 정적 DB 소유권과 Catalog 계약

운영 데이터의 전체 목록은 `RootDesk/MyDesk/Data/Catalogs/DataSetManifestData.csv`가 소유한다. 새 UserDataSet을 추가할 때는 같은 basename의 `.csv`와 `.userdataset`, 고유 UUID, manifest의 category·복합 PK·최소 행 수·설명을 한 변경으로 추가한다. manifest 자신의 `minRows`는 실제 manifest 행 수와 항상 같아야 한다.

| 영역 | 단일 원본 | 소비 경계 |
|---|---|---|
| 캐릭터 생성·대장 충성도·부상·승급·은퇴 | `Character*` (`CharacterRelationshipRuleData` 포함), `InjuryOutcomeData`, `PromotionProgressionData`, `Retirement*` | `CharacterGenerationCatalogLogic`, `CharacterRelationshipCatalogLogic`, `CharacterLifecycleCatalogLogic` |
| 일반 소대 프리셋 cardinality와 초기 소대 ID 생성 | `SquadRuleData` | `SquadRuleCatalogLogic` → `SquadDataComponent`, 최초 로그인 bootstrap |
| 계수 자원(재화·소모품·재료·창고 아이템·메소) 정의 | `ResourceLedgerData` | `ResourceLedgerCatalogLogic` → `ResourceLedgerDomainLogic`, `ResourceEconomyCatalogLogic`, `InventoryOperationCatalogLogic`, `AllianceCatalogLogic` |
| 상점·trusted entitlement 검증 | `ShopProductData`, `EntitlementProductData`, `EntitlementPolicyData`, `CommerceRuleData` | `MonetizationCatalogLogic` → `CommerceEntitlementDomainLogic` → `CommerceShopPurchaseSupportLogic` |
| 스킬 정의·구형 등급표(신규 추첨 미사용)·전투력 환산 | `SkillCatalogData`, `SkillGradeRollData`, `SkillPowerScoreData`, `SkillSystemRuleData` | `SkillCatalogLogic` 호환 파사드와 하위 typed catalog/policy |
| 수동 탐험 규칙 | `Exploration*Data` | `ExplorationRuleCatalogLogic` |
| 자동 탐험 결정 | `AutoExplorationScalarRuleData`, `AutoExplorationBandRuleData`, `AutoExplorationScoreRuleData` | `AutoExplorationPolicyCatalogLogic` |
| 비동기 상대 매칭·생성형 소대 | `SnapshotMatchRuleData`, `SnapshotBandScaleData`, `SnapshotBandSlotData`, `SnapshotNpcMemberData` | `SnapshotMatchCatalogLogic` → `AsyncSnapshotLogic` |
| 탐험 리플레이 배치·속도·타이밍·공통 popup/toast·몬스터 fallback 에셋·선택 색상 | `ExpeditionPresentationRuleData`, `ExpeditionUnitLayoutData`, `ExpeditionPresentationColorData` | `ExpeditionPresentationRuleCatalogLogic` → Formation/Motion/Cue/공통 UI presenter |
| 수동 탐험 화면 테마·배치·미니게임 패턴·연출 수치·색상 | `ManualPresentationRuleData`, `ManualThemeColorData`, `ManualActorLayoutData`, `ManualMiniGamePatternData`, `ManualStyleColorData` | `ManualExplorationPresentationCatalogLogic` → MapView/Activity presenter → `ManualExplorationUILogic` facade |
| 시설 화면 아바타 공개 대기·정찰 카운트다운 갱신 주기 | `FacilityPresentationRuleData` | `FacilityPresentationRuleCatalogLogic` → `FacilityManagementUILogic` |
| 맵 노드 파티 HUD 초상화·HP 슬롯 치수 | `PartyStatusHudPresentationRuleData` | `PartyStatusHudPresentationCatalogLogic` → `PartyStatusHudPresenterLogic`. 전투 리포트 얼굴 크롭은 같은 마스크·아바타 값을 `build_combat_report_member_row.cjs`가 행 폭에 맞춰 축소 저작한다 |
| 여러 화면의 로컬 타이밍·표시 행 수·빠른 실행 기본량·대화 초상화/타자 시간 | `UIPresentationRuleData` | `UIPresentationRuleCatalogLogic` → Dispatch/Auto/HQ/Maintenance/Character/Dialog UI facade |
| 현재 owner 화면 내부 딤 정책 | `UIScreenFocusPolicyData` | `UIScreenFocusPolicyCatalogLogic` → `UIScreenFocusPresenterLogic` → `UIMotionLogic:Spotlight()`. 미등록 화면은 `OpenExclusive()` 기본값 |
| UI 모션 preset 수치·모션 자체 색 | `UIMotionPresetData`, `UIMotionColorData` | `UIMotionPresetCatalogLogic` → `UIMotionLogic` / `UIMotionComponent` / Runner·Sequence·TransitionStyle·OverlayPresenter. 채널·easing 화이트리스트와 범위를 fail-closed 검증하며 코드가 참조하는 preset이 빠지면 publish를 거부한다 |
| 카메라 흔들림 키·강도·쿨다운 | `ScreenShakeData` | `ScreenShakeCatalogLogic` → `ScreenShakePresenterLogic`. 처치 일격 > 보스 충격 > 치명타 순 선택, 같은 키 쿨다운·낮은 우선순위 거부. 새 대원 봉투 개봉은 `RecruitRevealIntroPresenterLogic`·`RecruitRevealUILogic`이 보라 `RECRUIT_OPEN_RARE`·영웅 `RECRUIT_OPEN_HERO`를 쓴다 |
| 선택형 대화 좌·우 참여자 | `DialogParticipantData` | `DialogCatalogLogic`. 같은 `dialogId`의 LEFT·RIGHT를 모두 활성화해야 2인 모듈이 켜진다. 현재 `INTRO`는 둘 다 비활성이다. 대사의 화자 슬롯은 `DialogScriptData.speakerSlot` |
| 장비 판매 보상·인벤토리 작업 보존 정책 | `EquipmentDismantleRewardData`, `InventoryOperationRuleData` | `InventoryOperationCatalogLogic` → `PlayerInventoryComponent` |
| 전투 런타임·장비 투영·피해 공식·snapshot 기본 스탯·던전/월드 몬스터·월드 공격·역할 분류 | `CombatRuntimeRuleData`, `CombatRoleAliasData` | `CombatRuntimeCatalogLogic` → headless/world combat, equipment, dungeon catalogs |
| 챔피언십 일정·트랙·변이·점수·보상 | `Champions*Data` | `ChampionsLeagueCatalogLogic` → Policy/Domain |
| 원정대 리그 등급 사다리·승강 규칙·스칼라 규칙·상대 팀 이름 풀 | `LeagueTierData`, `LeagueRuleData`, `LeagueTeamNameData` | `LeagueCatalogLogic` → League Domain/Policy. `LeagueTierData`는 `nextTierId`/`prevTierId` 사다리 연결과 `tierOrder` 연속성을, 승강/플레이오프 순위 cell은 공통 parse loop에서 정확한 비음수 정수로 검증한다(기존 빈 cell만 0 보충). `LeagueRuleData`는 정확한 JSON 정수 범위의 필수 스칼라 행·양수 `MATCH_TEAM_COUNT`·`TEAM_COUNT = MATCH_TEAM_COUNT × 2`를 fail-closed 검증한다. 순위 점수 완전성은 선언된 canonical `PLACEMENT_POINT_<정수>` 행을 세어 확인하므로 거대한 인원 값이 검증 반복 횟수가 되지 않으며, `01` 같은 별칭은 누락된 `1`을 대체하지 않는다. 기존 정상 규칙·저장 시즌·기능 게이트는 변경하지 않는다 |
| 원정대 마크 목록·기본 개방 여부·활성 여부 | `LeagueEmblemData` | `LeagueEmblemCatalogLogic` → 서버는 `emblemId` 보유 검증, 클라이언트는 RUID 해석. `serveronly=false`이며 id/RUID 중복·RUID 길이(32자)·기본 개방 행 존재를 fail-closed 검증한다. **`sortOrder` 연속성은 `enabled=true` 행만 걸러낸 뒤 검사**하므로 비활성 행은 번호를 활성 행 뒤로 몰아야 한다 |
| 이적시장 시간·가격·입찰·NPC 생성 | `MarketRuleData`, `MarketNpcArchetypeData` | `MarketCatalogLogic` |
| 공용 에셋·플랫폼 변형 | `PresentationAssetData`, `PresentationAssetVariantData`, `*VisualData`, `AvatarPart*Data` | `PresentationAssetCatalogLogic` → `PresentationAssetVariantCatalogLogic`, 전용 visual catalog |
| 화면 전환·배지·BGM·온보딩 | `UITransitionRouteData`, `NotificationBadgeData`, `BGMTrackData`, `TutorialStepData`, `FeatureIntroCardData`, `HelpOverlayData` | `UIPresentationFeatureCatalogLogic` → Transition/Badge/BGM/Tutorial/FeatureIntroCard/HelpOverlay Logic. `TutorialStepData` title·body는 locale key, `targetKey=NONE`은 숨은 대기 단계(NAVIGATION 전용), `OBJECTIVES.CLAIM:`/`MANAGEMENT.CARD:`/`LOADOUT.STONE:`/`DISPATCH.DUNGEON:` 접두 대상은 행·카드·스킬석·던전 id를 받고, `MESSAGE:<고정 대상>`은 강조 없이 메시지만 그 대상에 붙인다(TARGET_CLICK 불가). `FeatureIntroCardData`(cardKey·screen·helpKey·enabled)는 화면당 카드 1개이며 `helpKey`가 가리키는 도움말 필름을 연다, screen이 `SCREEN:TRIGGER`(예: `MANUAL_DUNGEON:NODE_REST`)인 행은 그 화면이 트리거를 올릴 때 여는 카드다. `HelpOverlayData`(screenKey·order·rowKind ANCHOR/NATIVE_BUTTON/CALLOUT/ACTION/COVER/LIGHT/FRAME/NOTE/TAG·targetPath·titleKey·bodyKey·enabled)는 화면별 ? 버튼 기준점과 강조 대상을 정의한다. 2026-10-10 추가 종류: LIGHT(테두리·글 없는 밝은 구멍, title·body 비움)·FRAME(글 없는 테두리, title·body 비움)·NOTE(구멍 없이 글+화살표)·TAG(대상 바로 아래 한 줄 제목, bodyKey 비움). 한 화면 안의 `order`는 엄격히 증가해야 한다. loadingMode의 NONE/DATA/SCENE은 호환 계약이며 일반 등록 화면은 로컬 페이드가 우선한다 |
| 도움말·SFX cue·상황 조언 | `HelpTopicData`, `ContextHelpBindingData`, `AudioCueData`, `ContextAdviceData`, `RuleCodexEntryData` | `AutoBattlerAdoptionCatalogLogic` → RuleCodex/AudioCue/ContextAdvice. `RuleCodexEntryData`는 규칙 도감 게임 데이터 분류용 생성 데이터셋(`generate_rule_codex_data.cjs`)이며 `RuleCodexCatalogLogic`이 읽는다. AudioCueData의 soundCategory·sourceLabel은 청음 분류·원본 표시용이다. 전투 리포트는 서버 결과만 투영한다 |
| 최초 실행·탐험 일러스트 및 팁 | `LoadingScreenData`, `LoadingTipData` | `IllustratedLoadingLogic` → 5개 테마에 고유 이미지 3장(숲10·빙하8·유적10, 화산·협곡은 유적10 임시 공유); 원본 `ruid`·`phoneRuid`·`tabletRuid`로 원본/720p/540p를 자동 선택. COMMON/테마별 팁 50:50 선택. 예전 전환 presenter의 팁 카탈로그 경로는 호환용이다 |
| UI 문구·번역 | `Locale*Data` 8개(도메인별 분할), `ContentLocaleKeys` | 네이티브 키 컴포넌트 / ClientOnly `PresentationCopyCatalogLogic` |
| 서버 생성 문구 | `SystemTextData` | `SystemTextCatalogLogic` |
| 공유·이적시장 GlobalDataStorage 이름, 상태 key·안전 한도 | `SharedStoragePolicyData` | `SharedStoragePolicyCatalogLogic` → `SharedEndgameStorageLogic`, `TransferMarketStorageLogic` |
| 자동 저장·로드 retry/polling·자동 탐험 snapshot 보존 | `PersistenceRuntimePolicyData` | `PersistenceRuntimePolicyCatalogLogic` → server persistence와 client-safe retry DTO |
| 캐릭터 이름 금칙어 | `CharacterReservedNameData` | `CharacterGenerationCatalogLogic` |

`EquipmentDismantleRewardData.rewardId`는 활성 `ResourceLedgerData`의 `gold`(`store=GOLD`)만 허용합니다. 장비 판매는 메소만 지급하며 다른 보상 ID는 로드 단계에서 거부합니다. 기존 데이터셋·요청·영수증 식별자는 이전 완료 요청의 중복 지급을 방지하기 위해 유지합니다.

### 6.3 계수 자원 원장

세는 자원은 종류를 가리지 않고 `ResourceLedgerData.csv` 한 표가 소유한다. `store`는 물리 저장 위치(`GOLD` 스칼라 / `WALLET` 맵 / `STACKABLE` 맵)이고, `category`는 기능·운영·UI가 묶어 보는 의미 태그다. 세 저장소는 통합하지 않았다 — 유료 재화의 2단계 결제와, 장비 인스턴스를 함께 담은 Inventory payload의 쓰기 증폭 때문이다. 통합한 것은 **분류와 API**다.

| 계층 | 클래스 | 책임 |
|---|---|---|
| CATALOG | `ResourceLedgerCatalogLogic` | 표 로드·검증, `itemId → store/category` 조회, store별·category별 정렬 목록, 저장소별 기본값 |
| DOMAIN | `ResourceLedgerDomainLogic` | 유일한 지급/소모 진입점. `Grant`/`Spend`(영수증 포함, 컴포넌트 핸들)와 `ApplyToPayloads`(외부 영수증 아래, raw payload), 미등록 ID 거부 |

`store=GOLD` 행은 정확히 하나여야 한다. 메소를 지갑 맵 재화로 이관하지 않은 이유는 `Resources.schemaVersion` 상향과 `snapshot.gold` 독자 전체 수정이 한 변경에 겹치기 때문이며, 원장은 메소를 특수 store로 격리해 분류만 통합한다.

`ShopProductData.grantKind=ITEM`의 `grantItemId`, `EquipmentDismantleRewardData.rewardId`(단 `gold`·`store=GOLD` 한정), 우편 첨부 `{"items":{...}}`의 key는 모두 이 표를 향하는 FK이고 각 소비 카탈로그가 로드 시점에 검증한다. `skill_stone.<skillId>`만 예외로, 스킬 마스터에서 생성되는 동적 계열이므로 행을 만들지 않는다. 이 접두사는 `ResourceLedgerCatalogLogic.DynamicStackablePrefix`가 소유하고, `Contains`/`GetStore`가 행 없는 이 계열까지 답하므로 소비 카탈로그는 접두사를 직접 알지 않는다 — CATALOG는 DOMAIN을 호출할 수 없어서(`role_dependencies.csv`) 접두사가 도메인에 있으면 각 카탈로그가 리터럴을 복제하게 된다.

`EntitlementProductData.walletKey`도 `store=WALLET`만 허용한다. 이 열이 `walletDefaults`를 만들고, 그 `walletDefaults`가 다시 시즌·챔피언십 보상 행의 FK 기준이 되므로, 여기서 다른 store의 ID를 통과시키면 아무도 읽지 않는 `wallet.<itemId>` 키가 생기고 보상 행이 그 키로 지급하게 된다(웰컴메일 `wallet.gold`와 같은 실패의 한 단계 위).

지갑 맵 writer(`SupportAddWalletOnce`/`SupportSpendWalletOnce`)는 원장이 다른 store로 판정한 ID를 `WALLET_KEY_INVALID`로 거부한다. 원장이 모르는 ID는 통과시킨다 — 원장보다 먼저 저작된 맵이 남아 있어 거부하면 동작 변경이 되기 때문이다.

`CharacterGenerationRuleData`는 캐릭터 생성 확률·스탯·용량뿐 아니라 외형 성향의 남성적/여성적 선택 가중치, 동일 성향/중성 파츠 선택 가중치, 외형과 스카우트 생성 단계별 `*_SALT`, `*_SEED_OFFSET`, 확률 분모, 이름 suffix modulus, 명시 outfit index stride를 typed 정수 rule로 소유한다. 각 행은 `minValue`, `maxValue`, `ruleKind`를 가지며 잠긴 schema/호환 행은 min=value=max여야 한다. Catalog는 필수 행·정수 타입·범위·확률 상한·`DETERMINISTIC_GENERATION_VERSION`과 정렬된 `COMPATIBILITY_LOCKED` payload fingerprint를 원자 검증한 뒤 게시한다. `AvatarPartPoolData`의 각 행은 `presentationTag`와 선택적 `outfitSetId`를 가지며, Catalog는 태그 enum·세트 ID 형식·각 성향의 생성 가능 후보 존재를 게시 전에 검증한다. 현행 풀 버전은 `6`이며 기존 선두 100개 인덱스를 보존한 채 현재 MSW 아바타 카탈로그에서 재확인된 항목만 사용한다. 제공 수량은 `hair` 7,232, `face` 3,436, `cap` 3,125, `coat` 622, `longcoat` 2,411, `pants` 460, `glove` 476, `shoes` 959, `cape` 633개다. 추가 파츠는 수동 분류 전까지 `NEUTRAL`, 빈 `outfitSetId`, `enabled=true`를 사용한다. seed mixer 자체의 계수와 modulus는 저장 replay를 위한 versioned 알고리즘 계약이므로 versioned deterministic strategy에만 있으며 운영 DB에서 조정하지 않는다.

이적시장의 `MARKET_MAX_CAS_RETRIES`는 운영 조정값이지만 `MARKET_STORAGE_NAME`과 `MARKET_STATE_KEY`는 영구 주소·스키마 계약이다. 후자 둘을 출시 후 변경하려면 기존 GlobalDataStorage 데이터를 새 주소로 이관한 뒤 같은 배포에서 정책 행을 교체한다. `SharedStoragePolicyCatalogLogic`은 필수 key, 정확한 행 수와 `sortOrder`, 문자열/정수 타입, 저장소 이름 중복, `namespace:version` 형태의 시장 상태 key를 원자적으로 검증한다. 점검용 DTO는 방어적 복사이며, `TransferMarketStorageLogic`과 `MarketCatalogLogic` 사이에는 참조가 없다.

Catalog는 전체 표를 임시 table에 먼저 읽어 필수 열, 엄격한 타입, PK·FK, `sortOrder`, 확률 합, min/max를 모두 검증한 뒤 cache를 한 번에 교체한다. 실패한 부분 로드는 이전 정상 cache를 오염시키지 않는다. getter는 재귀 복사한 DTO만 반환하며 소비자가 내부 cache를 수정할 수 없다. UI와 Domain은 `_DataService`를 직접 호출하지 않고 Catalog/Repository를 통해서만 읽는다.

수동 탐험 presentation DB는 모두 `serverOnly=false`인 클라이언트 안전 데이터다. 각 PK는 `ruleId`, `themeId`, `(layoutId, slotId)`, `(patternId, itemOrder)`, `styleId`이며, Catalog는 필수 행·범위·RGBA·우선순위·연속 순서·경로 중복을 전부 검증한 뒤 다섯 cache를 한 번에 게시한다. 공통 avatar motion 값은 `ExpeditionPresentationRuleData`를 위임 조회하고, 포트·침식·보급 같은 도메인 기본값은 서버 projector가 채우므로 presentation 표에 복제하지 않는다.

시설 presentation DB는 `serverOnly=false`이며 화면 전용 reveal settle과 countdown refresh 두 값만 소유한다. `FacilityPresentationRuleCatalogLogic`은 정확한 필수 행·엄격한 boolean·범위·정수 여부를 모두 검증한 뒤 cache를 원자 교체한다. 정찰 선호 해금 레벨·선호 순서·소요 시간·잠재력 구간·확률은 기존 server-only 시설/정찰 Catalog가 단독 소유하고 snapshot projector가 typed DTO로 내린다. 시간·basis-point 표시 단위도 DTO에 포함하므로 클라이언트 표나 UI에 도메인 숫자를 복제하지 않는다.

파티 HUD presentation DB도 `serverOnly=false`이며 마스크·아바타·HP 슬롯 치수를 `ruleId`로 소유한다. `PartyStatusHudPresentationCatalogLogic`이 필수 행·범위·정수를 검증한 뒤 cache를 게시한다. 전투 리포트 대원 행은 이 표의 마스크·아바타 값만 행 폭에 맞춰 축소 저작하고, HP 슬롯 규칙은 맵 노드 HUD 전용이다.

공용 UI presentation DB도 `serverOnly=false`이지만 화면 표시·모션·대기 시간·전투 타격감을 위한 143개 값을 소유한다(2026-10-22 CSV 실측; manifest는 최소 46행을 검증). `UI_MOTION_PORTRAIT_SECONDS`와 `UI_MOTION_TYPEWRITER_SECONDS`는 대화 초상화·타자 간격이다. 소대 인원은 `snapshot.squadRules`, 입찰 증가율은 market listing DTO, 은퇴 최소 레벨은 `skillRules`, 수동 미니게임 점수 상한은 `ActiveActivity.displayUnits`, 챔피언십 예선 수는 season DTO가 제공한다. 이 서버 규칙은 `UIPresentationRuleData`에 복제하지 않는다. 밀리초·분·시간·일과 basis-point 변환은 조정값이 아닌 측정 단위 계약이므로 `PresentationUnitConversionLogic` 한 곳에 이름 있는 연산으로 둔다.

정적 감사 `node tools/msw/audit_release.cjs`는 CSV 열 수, wrapper/CSV pair, UUID·declared name, manifest 등록·PK·최소 행 수, LocaleDataSet key, 문구 key의 누락·고아, 코드의 한국어 문자열 리터럴과 클래스 의존 방향을 검사한다. 단순히 검사를 통과시키기 위해 `minRows`를 낮추거나 기존 안정 ID를 삭제하지 않는다. 이미 기획상 제거한 행 때문에 `MINIMUM` 하한을 밑도는 경우에만 남은 유효 행과 참조를 확인하고 해당 하한·`maintainerNote`를 함께 갱신한다. 전술행동 통합으로 `GUARDED_REST`·`WATCH_REST`를 제거한 `ExplorationActionRuleData`는 29행·최소 29행을 사용한다. 실제 시작 검증 메서드와 전체 CSV의 계약은 `tools/msw/tests/storage/content_manifest_startup_regression.py`가 `core`·`storage`·전체 호스트 검사에서 보호한다.

## 7. 저장 절차

1. setter가 실제 변경을 비교한다.
2. 변경된 도메인만 dirty 처리하고 generation을 증가시킨다.
3. 저장 호출마다 key별 generation snapshot을 만든다.
4. 성공 key이면서 저장 중 추가 mutation이 없을 때만 dirty를 해제한다.
5. 실패·부분 성공 key는 dirty를 유지한다.

- 중요한 checkpoint는 event-driven save 대상이다.
- autosave는 dirty 데이터가 있을 때만 수행한다.
- UserLeaveEvent에서는 완료를 기다리는 저장과 errorCode 확인이 필요하다.
- OnUpdate, 전투 step, 짧은 UI timer에서 DataStorage를 호출하지 않는다.
- load 실패 상태에서 빈 default로 기존 저장을 덮어쓰지 않는다.

## 8. 검증 기준

- 최초 계정에 대원 3명과 소대 슬롯 1개가 한 번만 생기는지 확인한다.
- 구형 1소대·자동 탐험 저장이 손실 없이 변환되는지 확인한다.
- 수동 Run 하나와 소대별 자동 탐험이 재접속 후 각각 복구되는지 확인한다.
- 중복 action, stale version, 부분 저장 실패가 이중 지급이나 진행 초기화를 만들지 않는지 확인한다.
- 로그에 ProfileCode, 전체 payload, seed와 개인정보가 출력되지 않는지 확인한다.

### 임무 활동 누적 필드 (2026-09-10)
QuestProgress의 `activityDay`는 한국 04:00(UTC 19:00) 게임일의 Unix 시작 시각(ms), `facts`는 오늘 사실별 횟수이다. AchievementProgress의 `facts`는 평생 횟수, `counterSchema=1`은 기존 업적 진행도에서 최소 확인 누적을 이관했음을 뜻하고 `lastAttendanceDay`는 마지막 출석 날짜다. 기존 업적 행의 수령 상태는 유지한다. 과거 저장에 존재하지 않는 영입·은퇴·승급 전체 이력은 추측해 복구하지 않으며 새 확정 이벤트부터 누적한다. 저장 키는 추가하지 않는다.

`ObjectiveProgressLogic.ApplyCycleReset`은 각 도메인의 `cycleReset.DAY/WEEK`를 따로 비교하여 지난 주기의 행과 marker만 갱신한다. 일반 dirty 저장은 키별 부분 성공을 허용하므로 두 도메인의 marker가 다를 수 있다. 다른 도메인의 오래된 marker 때문에 현재 주기의 진행·`CLAIMED`를 지우거나 최신 marker를 과거로 돌리지 않는다.

**무한의탑 진행 `Resources.infiniteTower`(2026-10-23)**: 깬 최고 층 번호(`highestClearedFloor`)와 보상을 지급한 최고 층(`rewardedThroughFloor`)을 저장한다. 필드가 없으면 0층으로 읽으며 로드 시 채우지 않는다(마이그레이션 없음, 기존 계정의 저장 바이트·`dataVersion`이 그대로다). 필드는 첫 승리 때 생기고 승리마다 한 층씩만 오른다(`InfiniteTowerProgressDomainLogic.RecordClear`, 다음 층이 아니면 거부). 값이 표가 아니거나 두 층 값이 음수·비정수이거나 미래 버전(>1)이면 Resources 로드 검증(`PlayerResourceMigrationSupportLogic`)이 거부하고 원본을 보존한다. 승리 저장은 Resources+Inventory 한 UoW에서 층 기록 → 원장 키 `tower-clear:<층>`의 보상 지급 순서로 묶어 함께 커밋·롤백하므로, 재전송·재접속으로 같은 층 보상이 두 번 지급되지 않는다. 보상은 `rewardedThroughFloor`보다 높은 층을 처음 깰 때만 지급하고 그 값을 올린다. 운영자 계정 초기화의 PROGRESS 범위는 `highestClearedFloor`만 0으로 되돌리고 `rewardedThroughFloor`는 유지한다(`InfiniteTowerProgressDomainLogic.ResetProgress`). 그래서 초기화 뒤 다시 깬 층은 진행만 오르고 보상은 다시 지급되지 않는다. 원장 수령 기록은 오래되면 잘려 나가므로 이 보장에 쓰지 않는다. `rewardedThroughFloor`가 없는 블록은 깬 층까지 지급된 것으로 읽는다. 롤백 시 구 코드는 이 필드를 모른 채 그대로 통과시키므로 보존된다.

**던전 순차 개방 `Resources.dungeonProgress`(2026-10-11)**: 저장하는 것은 "어느 던전의 MAIN 보스를 기준 기여도 이상으로 처치하고 정상 탈출했는가"라는 사실뿐이며, 열린 던전 목록은 저장하지 않고 카탈로그 순서와 이 사실로 매번 계산한다(`DungeonUnlockPolicyLogic`). Resources 스키마 버전(4)은 올리지 않는다. 마이그레이션은 필드가 없을 때만 빈 맵 `{schemaVersion:1,bossClears:{schemaVersion:1}}`을 채우고 다른 필드·영수증·`dataVersion` 외 값은 건드리지 않는다. 기존 계정도 첫 던전부터 시작하며(과거 기록 소급 없음) 재실행해도 변경이 없다. 값이 표가 아니거나 미래 버전이면 로드를 거부하고 원본을 보존한다. 기록은 정산 `GRANT_RESOURCES` 단계에서 골드·지갑 지급과 같은 작업 사본에 들어가므로 함께 저장·롤백되고, 이미 있는 사실은 덮어쓰지 않아 단계 재시도·중복 수령에도 한 번만 남는다. 진행 중 탐험·자동 작업·정산 수령·재개는 잠금 검사를 받지 않고 새 시작(수동·연습·자동)만 `DUNGEON_LOCKED`로 막는다. 일반 던전의 새 자동탐험은 같은 사실에서 그 던전 자체의 기록을 추가로 요구한다(`AUTO_CLEAR_REQUIRED`, 2026-10-18). 이 조건은 저장 형식을 바꾸지 않고 기존 기록을 읽기만 하므로, 이전에 기록된 클리어는 그대로 자동탐험 자격이 된다. 롤백 시 구 코드는 알 수 없는 필드를 그대로 통과시키므로(`SupportValidatePayload`는 미지 필드를 거부하지 않음) 구 코드가 저장해도 `dungeonProgress`는 보존되고, 구 코드 동안에는 잠금이 적용되지 않는다(그 사이 깬 보스는 기록되지 않음).

**통합 던전 해금 승계(2026-10-24)**: 저장 형식은 그대로다. 사슬은 출정 가능한 통합 던전 15개(`dispatchable=true`)이고, 기존 20개 행(`dispatchable=false`)은 별도 구 사슬로 계산만 한다. `ComputeServerUnlockedSet`은 (1) 통합 던전 자체 기록 또는 그 안쪽 원본(같은 보스)의 기록을 그 통합 던전의 처치로 보고(`IsEffectivelyCleared`) 새 사슬을 열고, (2) 구 사슬에서 열려 있던 던전을 바깥 원본으로 쓰는 통합 던전도 연다. 파생 계산일 뿐 `bossClears`를 다시 쓰지 않는다. 통합 던전의 처치는 통합 ID로 기록하고, 진행 중이던 구 던전 판의 처치도 구 ID로 계속 기록한다(`IsGatedDungeon`). 구 던전의 새 출정은 일반 분대에서 `DUNGEON_RETIRED`로 거부한다(리그 면제). 롤백 시 구 코드는 통합 ID 기록을 미지 ID로 무시하므로 구 사슬 진행에는 영향이 없다.

**통합 던전 런 필드(2026-10-24)**: 런 메모리에만 있고 durable 헤더에는 들어가지 않는다. `party.wave`(`ADVANCE`/`REAR`), `run.waves{schemaVersion=1,playerWave,rearEntered,rearEntryTick}`(2026-10-25부터 새 판은 `schemaVersion=2`에 소대별 진입 틱 `entryTicks[partyId]`·마지막 진입 틱 `lastEntryTick`이 더해지고 `rearEntryTick`은 가장 이른 진입 틱, `rearEntered`는 모든 후발대가 들어온 뒤 true; schema 1 판은 예전대로 한꺼번에 진입), 대기 중 후발대 `party.state=STANDBY`, `environment.midBosses[nodeId]{remainingBp,defeated,defeatedByPartyId,defeatedTick}`(2026-10-26부터 키는 자리 노드이고 순찰 상태 `nodeId`(지금 선 노드, 없으면 자리)·`lastNodeId`·`actionGauge`·`actionIndex`·`targetPartyId`·`mode`(`PATROL`/`CHASE`/`RETURN`)가 더해지며, 중간보스 전투 `party.pendingNodeBattle.midBossSeatId`가 없으면 `nodeId`를 자리로 읽는다), `environment.midBossPorts[nodeId]=true`, 노드 레이아웃 `depthBand`·`midBossPort`, 처치 드롭 출처 `dungeonGradeOrder`. 모두 없으면 구형 동작이며 구형 런에는 생기지 않는다.

**중앙 보스 자리 지키기 필드(2026-10-26)**: 런 메모리에만 있고 durable 헤더에는 들어가지 않는다. `environment.bossGuard{schemaVersion=1,nodeId,lastNodeId,actionGauge,actionIndex,targetPartyId,mode}`(`mode`는 `GUARD`/`CHASE`/`RETURN`)는 보스가 자리를 떠나 있거나 쫓을 탐험대가 있는 동안에만 있고, 자리로 돌아오면 지운다. 없으면 보스는 `graph.bossNodeId`에 있다고 읽으므로 이 필드가 없는 진행 중 런은 그대로 이어진다. 공용 보스전 `environment.bossEncounters[*].nodeId`는 메인 보스도 대기(`IDLE`) 상태에서 다음 합류 노드로 갱신된다.

**선택형 업적과 첫 탐험(2026-09-17, 2026-10-02 고정 보상으로 개편)**: `ObjectiveDefinitionData`의 선택 열은 `eligibilityKey`와 `rewardChoicesJson`이다. 현재 `ACH_FIRST_NORMAL_ESCAPE`(첫 탐험)는 `rewardChoicesJson=[]`, `rewardJson={"items":{"skill_stone.skill_monster_mon_lava_fire_stone_ball":1,"gold":1000,"expedition_token":100,"promotion_speed_ticket_free":1}}`인 고정 보상이며(즉시완료권 `promotion_speed_ticket_free`는 2026-10-10 추가, 이미 수령한 계정에 소급 지급하지 않음) 자격은 결과와 무관한 첫 STANDARD 정산에서 저장하며, 2026-10-16부터 첫 STANDARD 탐험을 던전 안에서 취소·포기해도 그 포기 저장에 함께 저장한다(튜토리얼 업적 전용, 이미 자격·수령 기록이 있으면 Resources를 쓰지 않음). 고정 보상 수령 시 `rewardClaims.firstNormalEscapeSkillId`에는 지급한 스킬석의 skillId를 기록한다. 첫 탐험 자격은 공통 정산에서 `Resources.objectiveEligibility.FIRST_NORMAL_ESCAPE=true`로 저장하며, `ACH_FIRST_NORMAL_ESCAPE`는 이를 같은 계정의 일회성 업적으로 투영한다. 기존 `pendingRewards.firstNormalEscape=PENDING`은 미수령 자격으로, `rewardClaims.FIRST_NORMAL_ESCAPE=true`는 기수령 증거로 인정한다. 수령 시 Inventory의 선택 스킬석, AchievementProgress의 CLAIMED/selectedChoiceId, Resources의 자격 제거·기존 수령 flag/선택 ID를 하나의 UoW로 저장한다. 새로운 영구 저장 key는 만들지 않는다. 수령 기록을 다시 여는 경로는 운영자 계정 초기화 하나뿐이다: PROGRESS·CURRENCY·INVENTORY·ROSTER 범위를 모두 초기화할 때만 Resources의 수령 기록·자격을 함께 지운다(2026-10-10 Maker 전용 `tutorialreset` 명령은 폐기했다).


### 메이플노트 클래식 무기 원본 카탈로그 (2026-09-09)

- `WeaponSourceData.csv`: 요청된 16분류의 무기 478개. 원본 아이템 ID·이름·분류·요구 레벨·요구 조건 JSON·능력치 표기 JSON·상세 조회 상태·출처 URL을 보존합니다.
- `WeaponSourceVisualData.csv`: 같은 `sourceItemId`로 연결되는 avataritem RUID·슬롯·아이콘·검색어·매칭 상태 478행입니다. 419행은 리소스를 확인했으며 59행은 `NOT_FOUND`입니다. 미확인 행의 RUID·아이콘·슬롯은 비워 둡니다.
- `WeaponSourceCatalogLogic`이 두 표의 PK·FK·레벨·JSON·RUID 형식을 검증하고 복사본을 조회합니다. `ProjectReadinessLogic`에 로딩 검증을 연결했습니다.
- 원본 478종 중 90제 이하 한손검 10종·스태프 10종·활 10종을 선별해 출시 무기로 등록했습니다. `EquipmentCatalogData`는 총 82종(출시 무기 30·기존 호환 무기 20·방어구 15·장신구 17)이며, 기존 무기는 `dropEnabled=false`로 일반 드롭에서 제외합니다. 나머지 원본은 자동 합류하지 않으며 원본 요구 레벨·공격속도 표기는 게임 내 장비 Lv·초 단위 공격 간격과 별개입니다.
- 원본 목록의 레벨 `-`는 빈 셀, 상세 페이지가 제공되지 않는 14개는 `DETAIL_UNAVAILABLE`와 빈 JSON으로 보존합니다. 0 또는 추정 능력치로 대체하지 않습니다.
- 리소스 조회는 MSW 공식 `searchAvatarItems`와 전체 avataritem 목록 대조, `getResourcesBatch` 상세 확인으로 수행했습니다. 한글 공백 차이는 정규화하고, 영문으로만 등록된 레이븐·크림슨·스톰시어와 원본 ID로 영문을 확인한 항목 등 26개는 `TRANSLATED_NAME`으로 구분합니다. 동일 이름에 한손/두손 후보가 있으면 원본 무기 분류에 맞는 슬롯을 우선합니다.
- 추가·수정 후 `node tools/msw/audit_weapon_sources.cjs` 및 전체 데이터 감사를 실행합니다. 미확인 항목은 정확한 자산 확인 후 RUID·슬롯·아이콘·매칭 상태를 함께 갱신합니다.
- 분류별 수와 미확인 목록: `Archive/Operations/20260911/Weapon_Source_Import_20260909.md`.


## 원본 스킬트리 카탈로그 (2026-09-09)

- `SkillSourceData.csv`: 전사·도적·궁수·마법사·해적 12개 직업 분기, 스킬트리 357행. 원본 이름·ID·최대 레벨·레벨별 수치를 보존한다. 숫자 ID가 없는 원본 5행은 빈 ID와 안정적인 로컬 키를 사용한다.
- `SkillSourceVisualData.csv`: 스킬별 리소스 패키지·아이콘 RUID·이름/ID 일치 상태·애니메이션 확보 상태 357행.
- `SkillSourceAnimationData.csv`: 찾은 패키지의 모든 animationclip 역할/변형 694행, 고유 RUID 501개.
- `SkillSourceCatalogLogic`은 원본 `SkillSourceData`의 ID·종류·레벨별 사실을 엄격히 검증하고, `SkillSourceVisualData`·`SkillSourceAnimationData`의 연출 관계 및 `SkillSourcePresentationFallbackData`의 대체 연출은 각각 별도로 검증한다. 연출 검증에 실패하면 해당 연출만 생략하고 부분 행은 게시하지 않는다. `ProjectReadinessLogic`의 `PRESENTATION` 제한과 `CATALOG_INVALID` 보고는 유지하되 편성·출정·정산·시장 요청은 연출표 오류만으로 차단하지 않는다. 원본 스킬·경제 검증과 기존 계정 키·값·영수증은 바꾸지 않는다. `Get`, `GetAll`, `GetAnimations`, `GetPresentationFallback`은 복사본을 반환하며 서버·클라이언트 조회가 가능하다.
- 기존 전투용 `SkillCatalogData` 57행과 분리된 원본 카탈로그다. 신규 일반 캐릭터의 고유스킬 지급은 `UniqueSkillEvolutionData.csv`의 차수별 독립 후보를 사용하며, 이 원본 스킬트리에서 파생한 `unique_first_job_*` 29종은 기존 저장 호환과 회귀 검증을 위해 보존한다. 29종의 전투 효과·툴팁 수치는 `SkillSourceCatalogLogic:GetCombatRule`에서 정의하며 기존 18종 고유 스킬도 저장 호환으로 유지한다. 원본 CSV는 출처 자료이며 우리 게임 환산 수치와 분리한다. 이름 또는 ID가 다른 리소스 후보는 자동으로 전투 스킬에 연결하지 않는다. 미확인 140행, 패키지 내 클립 없음 41행을 명시한다.
- 상세 결과와 재검토 대상: `Archive/Operations/20260911/Skill_Source_Import_20260909.md`. 데이터 회귀 검증: `node tools/msw/audit_skill_sources.cjs`.

### 수동 탐험 기록과 발자국 관측

플레이어 party의 `explorationJournal`은 `sequence / nodeId / turn / kind / details` 행을 시간순 보존하며 `journalSequence`가 증가합니다. `details.rows`는 실제 자원·아이템·식량의 부호 있는 증감입니다. `knownFootprints`는 상대/발견 노드/생성 틱/이동 구간으로 구분한 서버 전용 관측 사전입니다. 클라이언트에는 상대 식별자 없이 `noticeId / nodeId / tier / freshness`와 감지한 통과 구간의 실제 `fromNodeId / toNodeId / directionKnown`, 허용 등급의 `ageTicks`를 투영합니다. 기존 `segmentFromNodeId / segmentToNodeId`는 호환용으로 유지하지만 방향 추정에 사용하지 않습니다. 방향이 비어 있는 구형 관측은 동일 키의 살아 있는 원본 흔적에서 방향만 읽어 투영하고 관측·과거 기록을 다시 쓰지 않습니다. 원본이 없거나 끝점이 없는 흔적의 방향은 추정하지 않습니다. 상대 식별자는 전달하지 않습니다. 기존 저장본의 누락 필드는 빈 목록으로 취급하며, 고정 압축 별칭 순서는 변경하지 않습니다. 활동 기록은 ActiveRun 저장 성공과 함께 확정되고 실패한 명령은 기록하지 않습니다.

복수 흔적 발견은 한 노드 해석당 기록 하나의 `details.traces`에 공개 정보의 스냅샷을 저장합니다. 단일 흔적과 기존 기록은 평평한 `details` 형태를 유지합니다. `footprintSequence`는 묶음 기록의 `journalSequence`와 독립적으로 `noticeId`를 발급하며, 기존 저장본에서는 현재 `journalSequence` 이상에서 시작하고 등급 상승 시 기존 ID를 유지합니다. 새 원본 흔적은 createdTick/expiresTick을 사용하고 합성 키의 생성 시점은 T<틱>으로 구분합니다. 구형 원본은 최초 처리 시 남은 턴과 경과 턴을 10틱 단위로 한 번 환산하되 legacyKeyBirth/createdTurn/expiresTurn 원본을 보존해 기존 관측 키를 유지합니다. 정확한 구형 생성 틱을 복원하는 것은 아니며 legacyTickEstimate로 구분합니다. 표식의 존재·수명은 원본 `run.traces`와 합성 키로 대조하므로 예전 저장본의 만료 복사값이 낡았어도 삭제된 흔적을 재표시하지 않습니다. 관측 당시 체력·부상 및 기록은 재계산하지 않습니다. `rivalIntelByPartyId[*].trace.sourceTraceKey`와 `lastTraceIntel.sourceTraceKey`는 수명 동기화를 위한 서버 전용 참조이며 클라이언트에 보내지 않습니다. 선택적 `multipleParties` 불리언만 발견된 유효 흔적들이 여러 탐험대에서 왔는지 전달하고 탐험대 식별자·대원·정확한 전력은 추가 공개하지 않습니다.

2026-10-13 방향 조건 폐지 검증: 기존 tick 형식과 createdTurn/expiresTurn 형식의 합성 저장 사본을 실제 ExplorationJournalCodecLogic의 Pack→JSON→Unpack→Apply로 재로드하고 두 번 재저장했다. 원래 관측 키·noticeId·journalSequence·과거 일지·진행 중 작업·영수증과 기존 등급 ID를 보존했다. 빈 방향은 동일 원본에서 읽기 전용으로 보충하며, 구형 시각만 같은 서로 다른 구간은 방향을 추정하지 않는다. 저장 스키마·압축 별칭·키 변경이나 일괄 마이그레이션은 없다. 호스트 회귀 82건 통과, Maker 서버에서 감지 경계 8개·실제 관측/투영·구형 2형식/4회 재로드를 확인했고 운영 DB 쓰기는 0건이다. Maker 네이티브 UI에서 8방향/66개 이미지와 정·역방향 구분·표식 정리를 확인했다. 최종 build Error 0 / Warning 0, 최종 서버 검증 구간 normal Error 0이다. 운영 서버의 실제 계정 저장·재접속 및 모바일 픽셀 검증은 포함하지 않는다. 임시 실행 코드와 로그 발췌는 시스템 임시 폴더의 de-footprint-direction-server.lua, de-footprint-direction-client.lua, de-footprint-direction-evidence.json에 보관한다.

### 발자국의 과거 체력·부상 정보

흔적 생성 시 `ExplorationJournalDomainLogic.CaptureCondition`이 `condition.health`(HEALTHY/WORN/EXHAUSTED/UNKNOWN)와 `condition.injuryEvidence`를 저장합니다. 기존 HP 집계의 대원별 HP 비율 평균으로 70% 초과/30% 초과/이하를 분류합니다. `DIRECTION_AGE_AND_INJURY`에서만 `knownFootprints`와 탐험 기록에 대략적인 과거 상태를 공개합니다. 전력·정확한 HP·대원 정보는 공개하지 않습니다. 부상 징후는 노드 표식의 `BloodDrop`과 툴팁에 표시하며 간선에는 표시하지 않습니다. 생성 당시 정보가 없는 기존 흔적은 상태 미상입니다. 문구는 `ui.manual.journal.health.*`와 `ui.manual.journal.injury`를 사용합니다.

### 기존 마나석 지갑 정리 (2026-09-14)

`PlayerResourceMigrationSupportLogic.SupportMigrateResourceEnergyWallet`은 Resources 로드 시 `wallet.low_mana_stone/mid_mana_stone/high_mana_stone`을 0으로 정규화한다. 메소나 대체 보상은 지급하지 않으며 다른 잔액은 이 정리에서 변경하지 않는다. 실제 잔액이 바뀐 경우에만 기존 migration changed 경로로 저장하며 재로드 시 같은 정리로 추가 변경을 만들지 않는다. 진행 중 탐험의 카고는 이 지갑 정리 대상이 아니고 기존 정산의 메소 환산을 그대로 적용한다.

### 정산 기록의 표시용 요약 (2026-09-14)

SettlementRewardSupportLogic.SupportUpdateHistory는 기존 기록 필드와 reportFacts에 선택적 summary(schemaVersion=1)를 추가한다. BuildHistorySummary는 정산 시각(Unix UTC ms), 던전 ID/이름/등급, 수동/자동 및 보상 모드, 종료 턴, 참가자의 ID/이름/당시 레벨, 최종 메소·대원별 경험치·보존율·점수·아이템·지갑 보상·마나 환전·메소 보너스를 기록한다. 자동 정산 run에도 job의 던전 ID/이름을 전달한다. 전체 시뮬레이션은 복사하지 않으며 기존 UPDATE_HISTORY 단계와 최근 기록 보관 한도/중복 방지를 그대로 사용한다. 추가 DataStorage 쓰기는 없다. summary가 없는 기존 기록은 마이그레이션 없이 reportFacts로 표시한다.

RunHistory의 summary는 빈 보상 하위 테이블을 생략하는 JSON-safe 형태로 저장한다.

수동 탐험의 별도 재생 기록은 사용자 저장소의 `manual-replay:<runId>` 키에 schemaVersion=1·replayKind=MANUAL 형식으로 저장한다. `ExplorationSettlementServiceLogic.LoadManualReplay`는 기존 스키마·배치 지문 검증 후 본문의 `runId`를 요청 ID와 대조한다. 유효한 다른 탐험 기록이면 `MANUAL_REPLAY_ID_MISMATCH`를 반환하고 재생 본문을 게시하지 않는다. 이 조회는 저장 원문·정산·RunHistory를 수정하지 않으며 기존 스키마/지문 오류 코드는 유지한다.

4000바이트를 넘는 수동 재생 기록은 평문 Packed8191(`MANUAL_REPLAY_PACKED_8191_1`)과 무손실 구조 사전 포장(`EXPLORATION_RECORD_PACKED_8191_1`) 중 작은 쪽을 크레딧 구간이 낮아질 때만 저장한다. 구조 사전 포장은 저장 전에 복원한 결과가 원본과 같을 때만 채택한다. `LoadManualReplay`와 운영 문의 조회 `SupportCaseReplayLogic`은 `PersistenceRecordShapeCodecLogic.DecodeManualReplay`로 checksum을 검증하고 원래 본문으로 복원한 뒤 기존 검증과 `runId` 대조를 수행한다. 이전 평문 Packed8191 기록도 그대로 읽으며, 알 수 없는 코덱과 변조는 실패로 닫는다. 실측 계정의 최근 6건은 평균 9.2→6.8크레딧(전투 필드 삭제 없음)이다.

순수 수동 실행의 콜론 없는 ID와 자동→수동 인계에서 유지된 `auto:<guid>` ID를 모두 조회한다. `auto:` 뒤 식별자는 비어 있거나 추가 콜론을 포함할 수 없고, 다른 콜론 접두사는 기존처럼 거절한다. 인계 시 ID를 다시 발급하거나 기존 `manual-replay:auto:<guid>` 저장 키를 바꾸지 않는다.

`SaveManualReplayArchive`의 저장 호출이 실패 결과를 반환하면 같은 실행 ID를 `LoadManualReplay`로 한 번 확인한다. 선행 정산 시도의 아카이브가 남아 있고 기존 스키마·배치 지문·실행 ID 검증을 통과하면 그 키를 사용해 `replayAvailable=true`를 유지한다. 본문이 없거나 조회·검증에 실패하면 원래 저장 오류를 유지하고 `ClaimManual`은 `replayAvailable=false`와 빈 `replayStorageKey`를 기록한다. 확인 중 해석 예외도 원래 저장 실패로 처리한다. 단일 값 정상 저장에는 추가 조회가 없으며, 저장 전 스키마 거절이나 이미 완료된 정산의 중복 요청에는 이 재확인을 추가하지 않는다.

압축 후보 선택 뒤에도 UTF-8 300,000바이트를 넘으면 `SaveLargeManualReplay`가 기존 `ExplorationCheckpointStorageLogic`에 완전한 본문을 분할 저장한다(조각당 280,000바이트 이하, 최대 8조각). 모든 조각의 저장 성공 뒤 같은 `manual-replay:<runId>` 키에 `schemaVersion=1`, `storageCodec=MANUAL_REPLAY_CHECKPOINT_1`, `replayKind=MANUAL`, `runId`, `detailCheckpoint={prefix,count,bytes}`를 기록한다. 큰 기록의 재시도는 먼저 기존 기록을 조회·검증해 재사용하며, 오류·미지원 형식은 덮어쓰지 않는다. 조각 누락·길이 불일치·본문 식별자 불일치는 실패로 닫는다. 소유 기록의 저장 결과가 불확실하면 조각을 보존한다. 응답 유실 뒤 늦게 확정될 수 있는 기록의 의존성을 지우지 않으며, 소유 기록이 끝내 게시되지 않은 조각의 자동 정리는 추가하지 않는다. `DeleteManualReplayArchive`는 삭제 예약의 조각 정리가 성공한 뒤에만 소유 기록을 지우며, 실패한 예약은 재시도한다. 문의 진단과 마이그레이션 백업도 같은 분할 참조를 읽는다. 기존 평문·Packed8191·구조 사전 기록을 재작성하거나 보상·영수증을 변경하지 않는다. 구버전 서버는 새 코덱을 읽을 수 없으므로 롤백 때 이 읽기·삭제 호환 코드를 유지해야 한다.

`RunHistory.pendingReplayDeletes`는 최근 기록에서 퇴거된 수동 리플레이의 삭제 예약이다. 수동 비중복 정산은 새 기록 추가 전에 이전에 저장된 예약을 처리하고, 성공한 삭제의 예약 해제를 같은 정산 commit에 포함한다. 삭제 실패 예약은 유지하며 정리 예외는 정리 전 payload로 복원한다. 후속 정산 저장 실패로 복원된 예약은 이미 없는 본문에도 멱등 재시도한다. 현재 정산이 새로 만든 예약은 commit 전에 실행하지 않는다. 기존 기록 조회도 예약을 처리한다. 저장 코덱은 `RUN_HISTORY_ROWS_1`이며 최대 30720바이트 한도를 유지한다. 계속 실패하는 삭제 예약의 폐기·유실 보정 정책은 추가하지 않는다.

RunHistory는 `RUN_HISTORY_TEXT_KEYS_1`의 68개 고정 속성 별칭을 재사용한다. 현재 `RUN_HISTORY_ROWS_1` 저장은 reportFacts·summary.items의 반복 행 설명과 숫자 값을 분리한 `rowFormat=1`과 별칭만 적용한 `rowFormat=0` 중 작은 쪽을 선택한다. 논리 schemaVersion=1·최근 기록(최대 20건, 보관 정리로 경고선 이하)·summary와 전체 reportFacts·삭제 예약은 그대로 유지하며 클라이언트에는 복원된 논리 JSON을 전달한다. 기존 별칭 없는 JSON은 DecodePayloads/HydrateLogical 경로에서 `UNWRAPPED`, 기존 TEXT_KEYS_1 wrapper는 `CODEC_UPGRADE` 재작성 대상으로 분류한다. 새 형식의 행 참조·별칭 지문·논리 크기 검증에 실패하면 부트스트랩은 상태 반영·저장 배치 진행 전에 중단한다. 새로운 저장은 코덱 적용 후 크기로 경고 24576/최대 30720바이트를 검사하며, 여전히 한도를 넘는 내용은 생략하지 않고 저장 실패와 기존 UoW 복원으로 처리한다. 이 코덱은 가능한 모든 보상 조합의 크기 상한을 보장하지 않는다.

### 계정 도메인의 무손실 압축

`PersistencePayloadCodecLogic.EnableAccountPacked8191Writes=true`는 Inventory / Characters / AchievementProgress / PendingJobs의 기존 저장 문자열을 공용 Packed8191 엔진으로 압축한다. 저장 키·논리 schema·registry의 public codecId는 유지하고, 실제 `ceil(UTF8Bytes/4000)` 값이 감소할 때만 각각 `INVENTORY_PACKED_8191_1` / `CHARACTERS_PACKED_8191_1` / `ACHIEVEMENT_PROGRESS_PACKED_8191_1` / `PENDING_JOBS_PACKED_8191_1` 포장을 선택한다. Characters는 기존 별칭 JSON을, 나머지는 기존 원문 JSON을 압축한다. 추가 키·읽기·트랜잭션 분할은 없다.

Reader는 도메인과 내부 코덱·schema를 대조하고 기존 Packed8191의 필드·체크섬·Base64·크기/작업 제한을 유지한다. 다른 도메인, 재귀 포장, 손상 입력은 로드 실패로 처리한다. Writer를 끄더라도 새 값을 계속 읽으며, 포장 유무만으로 로그인 재작성을 요구하지 않는다. 기존 데이터는 정상적인 dirty 저장 시에만 새 표현으로 바뀐다. 운영 조회·복구도 공용 DecodePayload 경로를 사용한다.

### 탐험 전투 재생과 분할 체크포인트

Stage3 일반 정규 탐험의 최신 저장 계약은 `EPHEMERAL_RUN_V1`이다. 이 writer는 일반 진행에서 아래 checkpoint/record writer를 호출하지 않는다. ActiveRun/PendingJobs의 durable 값은 작은 identity/entry/settlement fence이고 current run 본문은 Player Entity RAM에만 있다. 접속 종료 시 ACTIVE run은 0보상·입장비 미환불로 정리하며 재접속에서 이어하지 않는다. 이미 terminal인 상태만 `manual-settlement-draft:<runId>` 또는 `auto-settlement-draft:<jobId>`에 exact 정산 입력을 임시 보존할 수 있다. 이 draft는 ACTIVE resume snapshot이 아니며 정산 완료 뒤 best-effort 삭제한다. 정상 자동 완료 상세은 기존 `auto-snapshot:*` retention/archive를 사용한다. 리그(`squad-league`)를 포함한 모든 탐험이 이 계약을 따르며 별도 writer 플래그나 리그 예외는 없다.

`PersistenceUnitOfWorkLogic.Commit`은 `commitOptions.deferKeys`를 받아 해당 변경 키를 dirty로만 표시하고, 실제 영속화는 10분 주기 dirty flush(`PERIODIC_5M_SERIALIZED`, `AUTOSAVE_INTERVAL_SECONDS=600`, 비트랜잭션 `BatchSetByInfoAndWait`, 경제 이력 `opsjournal` 동봉) 또는 `UserLeave` flush가 수행한다. 수동 파견(`MANUAL_DISPATCH`: ActiveRun 헤더·Characters 잠금·Resources 입장비)과 자동 파견(`AUTO_DISPATCH`: PendingJobs 헤더·Resources)은 전부 defer한다. draft 없는 세션 내 수동 정산(`SETTLEMENT_ACK`, 9개 도메인)과 자동 정산(`AUTO_SETTLEMENT`)도 전부 defer하며, draft 기반 claim은 draft 삭제 전 원자 commit을 유지한다. `FACT_OUTBOX_APPEND`/`FACT_OUTBOX_DRAIN`, 부스터 없는 `GROWTH_LEVEL_UP`도 defer한다. 퇴장 이탈 정리(`EPHEMERAL_LEAVE_ABANDON`)는 defer 후 `USER_LEAVE` 원자 저장 한 번에 실린다. 주기 batch가 부분 실패(1000006 등)하면 성공한 키만 ACK하고 나머지는 dirty로 남겨 다음 flush에서 재시도하며 세션 저장을 막지 않는다. MSW 서버 비정상 종료로 퇴장 저장이 실행되지 못하면 flush 전 변경(보상과 입장비 모두)이 사라질 수 있고 중복 지급은 생기지 않는다. 유료·운영 영수증, 부스터, 상점·우편·거래소·장비 조작 commit은 defer 대상이 아니다. 수동 리플레이 보관본(`manual-replay:*`)은 파티별 `lastCombatReplay`를 제외해 저장한다(보관본 reader가 쓰지 않음).

`PlayerRunStateComponent.BuildPersistenceData`는 호환 직렬화 경로에서 `run.manual.parties[*].lastCombatReplay.cues`만 복사본에서 제외한다. 승패·HP/MP·보상·RNG 결과와 준비 preview·미해결 라이벌 전투·별도 replay 원문은 보존한다. `EncodeData`는 EPHEMERAL_RUN_V1의 RAM 게시에는 이 축소를 적용하지 않아 다음 명령 이후에도 전체 cue를 보존한다. 현행 Stage3 Ephemeral 진행 본문은 Entity RAM에 남으므로 일반 명령마다 이 본문을 ActiveRun에 저장하지 않는다. 기존 196608바이트 상한은 늘리지 않는다.

`EnableRecordShapeWrites=true`는 확정된 `EXPLORATION_RUN_RECORDS_V1`, 자동 전투 묶음, 수동 단일 전투 본문의 반복 속성 구조·문자열을 본문 내부 사전에 저장한다. `PersistenceRecordShapeCodecLogic`의 `EXPLORATION_RECORD_SHAPES_1`과 그 Packed8191 포장 `EXPLORATION_RECORD_PACKED_8191_1`을 기존 표현과 비교하여 크레딧 구간이 낮아질 때만 사용한다. 공용 ActiveRun Reader에서 원래 JSON으로 복원한 뒤 기존 job/run binding과 상태 검증을 수행한다. 일반 진행·고정 입력·계정 상태에는 구조 사전을 적용하지 않는다.

JSON 문법은 네이티브 파서로 검증하고, 사전 변환은 원문 토큰으로 수행하여 미등록 필드·이벤트 순서·숫자 표기·문자열 escape·null·빈 배열/객체를 보존한다. 입력/출력 최대 280000바이트, 최대 80000노드, Reader 깊이 64/Writer 깊이 60, 512개 구조, 구조별 256개 키, 키 토큰 1024바이트, 공유 문자열 4096개로 제한한다. 사전 인덱스·키 중복·필드 수·펼친 크기·최종 기록 종류를 검사하며 제한 초과 Writer는 기존 표현을 유지한다. 새 Reader는 writer 플래그를 꺼도 유지한다. 이 절의 30초 checkpoint 빈도는 legacy/J2 저장 경로에만 해당하며 Stage3 Ephemeral ACTIVE 진행은 저장하지 않는다. 보상 원자성·영수증과 불확실 저장 차단은 두 경로 모두 유지한다.

`BufferExplorationEnabled=true`는 legacy/J2 진행에서 기존 30초/업무/UserLeaveEvent 저장을 유지하는 호환 설정이다. Stage3 Ephemeral writer의 신규 일반 정규 탐험은 그보다 강한 정책으로 일반 수동/자동 진행을 RAM only로 두며 ActiveRun/PendingJobs 진행을 dirty로 만들지 않는다. 출정 비용·정상 terminal 정산·실제 AUTO→MANUAL header 이동은 즉시 저장한다. ACTIVE 접속 종료는 checkpoint를 추가로 남기지 않고 0보상·미환불 정리한다.

`FixedSessionWritesEnabled=true`는 자동 세션의 `EXPLORATION_FIXED_RUN_V1` 본문을 별도 불변 청크에 저장한다. graph·동결 레이아웃/정의·파티 순서/스냅샷·normalized 중 현재 값과 정확히 같은 필드만 `fixedRunOmissions`로 표시한다. 달라진 값과 알 수 없는 필드는 진행 본문에 남긴다. 읽기는 jobId/형식/참조를 검증하고 저장 원문으로 복원하며, 누락 시 재생성하지 않고 실패한다. 수동 ActiveRun의 전체 진행 본문은 기존 코덱을 유지한다. writer를 꺼도 V2·고정 본문 reader는 유지한다.

기존 저장 및 journal 용량 초과 전환 경로에서 `RunRecordWritesEnabled=true`와 버퍼 진행이 켜져 있으면 `runRecordManifest`가 `EXPLORATION_RUN_RECORDS_V1` 불변 본문을 참조한다. 각 구간은 `jobId`, `firstTraceIndex`, 새 `decisionTrace` 행, 변경된 파티 `lastCombatReplay`를 보존한다. 저장된 앞부분과 정확히 같은 경우에만 재사용하며, 기존 행 변경·최대 8구간/총 8청크 초과 시 전체 기록을 새 독립 본문으로 합친다. trace는 dense 배열 최대 16384행, 파티 binding은 최대 64개이며 누락·다른 job·잘못된 순서·중복 prefix는 복원 전에 차단한다. 서버 전용 `_runRecordSnapshot`은 영속 본문·클라이언트 응답에서 제외한다. 내용 축약·재시뮬레이션은 없으며 수동 인계 시 전체를 복원한다. 새 본문 → 소유 체크포인트 성공 뒤 이전 참조 차집합을 삭제하고, 저장 응답이 불확실하면 양쪽을 남긴다. writer를 꺼도 V3 reader는 유지한다.

출정 직후 steps=0·기록 최대 1행·완료 파티 리플레이 없음·이전 기록 참조 없음이면 시작 기록을 초기 main에 유지해 별도 키의 최소 1크레딧을 쓰지 않는다. 다음 진행 저장부터 분리할 수 있다. 빈 선택 필드의 생략은 기존 `CopyJsonSafe` 계약을 따르며 보존 비교는 그 저장 대상 논리값을 기준으로 한다.

`CompactSettledCheckpointsEnabled=true`는 AUTO_SETTLEMENT Transact에서만 완료 inline 본문을 외부화한다. 본문 1회 저장 비용보다 최종 PendingJobs의 2배 과금 절감량이 큰 경우에만 기존 물리 참조로 바꾼다. 본문은 그대로이며, 소유 저장 전에 실패하면 미게시 본문만 정리하고 소유 저장 결과가 불확실하면 복구용으로 보존한다. `CombineAutoFactsEnabled=true`는 QuestProgress·AchievementProgress를 자동 정산 UoW에 포함해 `PrepareDrain`의 진행도·중복 영수증을 보상과 한 트랜잭션에 저장한다. 정산 재요청의 재지급 방지와 다른 업무의 별도 Drain은 유지한다.

자동 정산은 이미 저장된 전체 전투 구간을 `liveReplayManifest`로 재사용한다. 직접 기록은 schemaVersion=4이며 큰 기록의 schemaVersion=3 manifest에도 같은 참조를 보관한다. `LoadArchive`는 기존 schemaVersion=2 논리 결과를 복원한다. 정산 owner commit과 `replayArchiveOwnsLiveChunks` 인계를 함께 확정하고, 이후 live SETTLEMENT는 archive 소유 이력에 의존하지 않는다. 일반 ACK는 전투 청크를 남기며 기존 7일 보존 종료에 archive가 정리한다. 삭제 실패 시 manifest를 보존한다.

`PersistencePayloadCodecLogic.EnableActiveRunPacked8191Writes=true`가 현재 기본값이다. ActiveRun의 기존 v4 별칭 JSON을 무손실 압축하되 실제 4000바이트 단위 크레딧 구간이 낮아질 때만 `ACTIVE_RUN_PACKED_8191_1`을 선택한다. 작은 값·압축 이득이 없는 값·작업량/크기 상한을 넘는 값은 기존 형식을 유지한다. 입력 상한 280000바이트, 탐색 창 8191바이트, 후보 4개와 작업량 1000000 제한을 유지한다. 읽을 때 envelope 필드·길이·체크섬·Base64·내부 코덱을 검증하고 중첩 포장이나 다른 도메인으로의 사용을 거부한다. 체크섬은 손상 검출용이며 권한 판정을 대신하지 않는다. writer를 끄더라도 이미 저장된 packed 값을 읽는 reader는 유지한다. v4 writer는 유지하고 v5 writer는 비활성 상태다.

`PersistenceTextKeyCodecLogic.EncodePayload`는 JSON·schema 검증을 마친 원문에서 별칭 키를 치환한다. 모든 값을 Lua로 재직렬화하는 중복 작업을 없애되 알 수 없는 필드·문자열·숫자·배열을 보존한다. ASCII Unicode escape에 숨은 별칭 접두사는 별도의 검사 문자열에서 확인하며 저장 원문의 escape는 바꾸지 않는다. 저장 시점·확정 순서·RNG·화물·중복 명령 영수증은 이 최적화로 변경하지 않는다.

압축 검색은 가능한 구간에서 `string.byte`로 8바이트를 함께 읽고 기존 순서대로 비교한다. 첫 불일치에서 멈추며 바이트별 비교 횟수·작업량 상한·출력 형식은 기존과 같다. 구간 끝 또는 작업량 한계 부근은 기존 1바이트 경로를 사용한다. 사전의 최대 크기 집계는 단순 비교로 처리하여 반복 `math.max` 호출을 줄인다.

체크섬도 8바이트씩 합산하고 Base64 인코딩은 한 번에 3바이트를 읽어 64개 문자 표를 재사용한다. 복원기는 256개 바이트 문자를 재사용하며 512바이트마다 Adler 합을 나머지 연산으로 줄인다. 정수 정밀도·기존 체크섬·압축 바이트열·오류 검사는 유지한다. `DecodePayload`는 현재 writer의 정확한 헤더인 경우 payload JSON 구간을 따로 파싱해 검증한 뒤 그 원문에서 별칭을 복원하여 스칼라마다 다시 직렬화하는 비용을 줄인다. 비표준 헤더·추가/중복 envelope 필드·Unicode escape가 있는 저장본은 기존 `EncodeJsonTable` 경로로 처리한다.

legacy 수동 전투의 `ActiveRun.run.pendingBattle`은 battleId와 서버 전용 storageKey를 보관하고 `battle-replay:<battleId>` 원문을 먼저 저장한 뒤 참조와 전투 결과를 확정한다. Stage3 Ephemeral 수동 전투는 같은 구조적 battleId를 사용하되 replay 원문과 pendingBattle을 Player Entity RAM에만 보관하여 일반 진행 DataStorage를 만들지 않는다. replay staging 실패 시 명령 전 runtime을 복원한다. ACK는 두 경로 모두 피해·화물 변경을 반복하지 않는다.

`ExplorationBattleReplayPersistenceLogic.Load`는 플레이어 엔티티의 `PlayerRunStateComponent._T.pendingBattleReplay` 한 항목에 읽기·schema/runId/battleId 검증을 통과한 불변 기록을 보관한다. ProfileCode·runId·battleId·storageKey가 모두 일치하는 재조회만 DB 읽기를 생략하며 결과는 항상 분리 복사한다. 실패는 재조회하고, `RestorePayload`가 ACK·재수화·롤백 때 캐시를 제거한다. 동일 JSON 복원도 제거 대상이며 제거 전 시작된 읽기가 뒤늦게 캐시를 복원하지 않는다. 캐시는 영속 데이터가 아니며 기존 키·크기 한도·보상 계약은 유지한다. 별도 `_T.bufferedBattleReplay`도 동일한 신원 대조를 거쳐 응답하며 저장 시 선저장한다.

`JournalStartsEnabled=true`의 `LIVE_JOURNAL_V1`은 legacy/J2 신규 시작 또는 Stage3 writer-off/리그 호환 경로에서 사용한다. 출발 snapshot과 초기 진행을 한 기준본으로 저장하고 이후에는 서버가 확정한 변경 값·새 기록만 불변 본문에 추가한다. 최대 8구간/총 8청크, 30초/업무/퇴장 저장, 새 본문 성공 → PendingJobs 참조 확정 → 이전 참조 차집합 정리, 엄격 reader와 fallback 규칙은 그대로 유지한다. Stage3 writer ON인 일반 정규 탐험은 이 journal을 ACTIVE 진행에 만들지 않으며, 이미 저장된 journal Reader/정리는 플래그와 무관하게 계속 지원한다.

`LIVE_JOURNAL_V1` head는 `{kind, jobId, prefix, firstSequence, sequence, parts}`이며 `parts`는 `{prefix,count,bytes}`의 평평한 배열이다. 개수·연속 sequence·중복 prefix·합계 8청크를 검증하고 한 BatchGet으로 읽는다. 본문은 `EXPLORATION_JOURNAL_V1` envelope에 작업 ID·이전 sequence·기준본 여부와 구조 사전 packet을 담는다. 서버 전용 `_journalReference`와 codec cache는 클라이언트에 투영하지 않는다. 논리 JSON 최대 2240000바이트/250000방문/깊이 64, 사전 최대 1024구조(각 512키)/8192문자열/8192노드·노드 원문 합계 16MiB로 제한한다. 빈 사전 목록/빈 구조는 MSW JSON 직렬화를 위해 명시적 `false` 표식을 사용한다. 저장되는 변경분은 결과 값·삭제·배열 변경/추가이며 RNG나 과거 게임 연산을 다시 실행하지 않는다. 복구 snapshot 수집도 사전과 모든 선행 본문을 검증·보존한다.

> **제거됨:** 아래 분할 체크포인트 writer(`LiveExplorationCheckpointStorageLogic`, PendingJobComponent의 checkpoint-session API, `liveCheckpoint` 기록)와 inline 형식은 코드에서 삭제되었다. 로그인 시 구형 terminal·기수령·정산 참조는 원문을 보존하고, 미지원 storageModel은 해당 영역을 보호한다(변환 불가 구형 기록은 원문 사본을 남긴 뒤 정리한다). 알려진 미완료 ACTIVE/RUNNING 중 terminal 증거가 없는 판에만 기존 이탈 정책을 적용한다. 검증된 동결 정산의 형식 이관은 별도 `LegacyTerminalMigrationLogic`이 맡으며 진행을 다시 시뮬레이션하지 않는다. `ExplorationJournalStorageLogic`/codec은 정상 자동 완료 아카이브 압축(`AutoSnapshotRetentionLogic`)에만 남는다. 아래 서술은 폐기된 legacy 저장본 형식의 역사적 참고로만 둔다.

기존 분할 저장의 자동 진행은 `PendingJobs`의 소대별 job에 있는 `liveCheckpoint`에 `{prefix, count, bytes}` 참조를 보관했다. `ExplorationCheckpointStorageLogic`은 `exploration-checkpoint:` 접두사의 불변 레코드에 UTF-8 경계를 지킨 280000바이트 이하 청크를 최대 8개 저장했다. 새 본문 저장 성공 후 소유 aggregate의 참조를 commit하며, 조회는 청크 개수·누락·총 바이트 수·코덱을 검증했다. 교체된 참조는 commit 뒤 정리했다. 저장 도중 서버가 비정상 종료되어 어떤 aggregate도 참조하지 않는 임시 레코드는 남을 수 있었다. 이 레코드는 탐험 복원·보상 판정에 사용하지 않는다.

inline 형식은 정확히 두 필드인 `{kind="LIVE_INLINE_V1", "LIVE_INLINE_V2" 또는 "LIVE_INLINE_V3", body=<ActiveRun codec 원문 문자열>}`이다. V2는 별도 고정 입력, V3는 별도 진행 기록도 참조하며 V1은 기존 전체 본문이다. `InlineSessionWritesEnabled=true`, `InlineSessionBodyLimitBytes=49152`가 소스 기본값이다. reader 상한은 49152바이트로 고정하고 writer 상한만 낮출 수 있다. 배포 대상의 reader는 49152바이트까지의 LIVE_INLINE_V1/V2/V3를 지원해야 하며 writer 롤백 중에도 reader를 유지한다. 원문은 1~49152 UTF-8 바이트, 복원 논리 JSON은 196608바이트 이하이고 jobId/runId·schema·요약 카운터·전투 확인/구간/참조·마지막 본문 binding을 검증한다. 클라이언트에는 inline 원문과 물리 참조를 모두 보내지 않는다. PendingJobs의 warn/max(49152/65536B)는 늘리지 않는다. 최종 owner의 다른 작업·영수증과 JSON 문자열 escape를 포함해 저장 비용/크기를 비교하고 적합하지 않으면 기존 물리 main을 쓴다. 실제 허용 본문은 최종 owner 메타데이터가 차지하는 만큼 reader 상한보다 작다.

다른 시설·스카우트 등의 저장이 owner 경고/최대 한도를 넘기면 coordinator/독점 bootstrap 안에서 inline 본문들을 불변 main으로 준비하고, 준비 중의 원래 PayloadJson이 바뀌지 않았을 때만 owner 초안을 교체한다. 소유 저장을 시도하지 않았고 현재 초안이 정확히 준비한 초안인 경우에만 원문 복원 후 새 main을 정리한다. 소유 저장 결과가 불확실하거나 후속 변경이 있으면 준비 본문을 보존한다. 단일 양성 validation memo는 동일 kind·raw body·jobId에서만 decode를 재사용하며 형식 검사는 매번 수행한다. 복구 snapshot은 V1/V2/V3 inline body 내부의 고정 입력·전투·진행 기록 참조까지 따라간다. 오프라인 inventory는 지원하지 않는 V2/V3/codec 입력을 발견하면 후보를 보류하며 삭제를 허가하지 않는다. writer를 끄더라도 inline reader는 제거하지 않는다.

`ExplorationCheckpointStorageLogic.Delete`는 삭제 키를 만들기 전에 참조 테이블·접두사·키 길이·청크 수·총 바이트를 검사한다. `prefix`는 `exploration-checkpoint:`로 시작하는 98바이트 이하 문자열, `count`는 1~8의 정수, `bytes`는 1~count×280000의 정수여야 한다. 잘못된 필드는 false를 반환하고 삭제 요청을 보내지 않는다. BatchDelete 성공 코드도 요청한 전체 키의 ACK를 확인하며 불완전 ACK는 정리 실패다. nil 참조와 기존 부재 코드의 멱등 처리, 상세 정리 실패 시 manifest 보존은 유지한다. bytes 형식 검사는 특정 탐험의 소유권 증명이 아니다. `DeleteSession`은 소유 세션 로드/검증이 실패하면 main 삭제도 보류한다.

청크 재조립 뒤 코덱·JSON 해석에서 예외가 발생하면 `Load`는 `CHECKPOINT_INVALID`를 반환하며 본문이나 참조를 삭제하지 않는다. 코덱이 명시적으로 거절한 경우는 기존 `PERSIST_CODEC_*` 오류를 그대로 반환한다. 진행 세션·별도 전투 이력은 실패 후보를 캐시에 게시하지 않고, 분할 정산 상세 조회는 실패를 기존 nil 결과로 전달하며 manifest와 청크를 보존한다.

자동 진행 체크포인트에는 `battleReplayCheckpoint`와 `savedBattleReplayCount`를 저장한다. 작은 이력은 `{schemaVersion=1, jobId, replays}` 누적 본문을 유지한다. `ReplaySegmentsEnabled=true`일 때 이전 본문이 12000바이트 이상이면 완료된 prefix를 `battleReplaySegments`의 `{firstReplayIndex, replayCount, reference}` 행으로 재사용하고 새 전투만 tail에 기록할 수 있다. tail은 선택적 `firstReplayIndex`를 보관한다. 닫힌 구간 최대 7개와 tail을 합쳐 **리플레이 전체 청크 합계 최대 8개**다. 합계 상한을 넘으면 전체 이력을 새 누적 본문으로 합치며 기록을 자르지 않는다. main 세션 청크 한도 8개는 별개다.

복원은 main 조회 후 모든 리플레이 참조를 검증하고 한 BatchGet으로 읽는다. dense 구간·첫 index·누적 개수·중복 prefix·청크 합계를 I/O 전에 검사하고, 본문의 schema/job/index/개수와 UTF-8 총 바이트·코덱을 확인한 뒤 전체 논리 이력을 복원한다. 잘못된 후보는 캐시에 게시하지 않는다. 영속화는 새 replay → 새 main 성공 → PendingJobs commit → 저장 캐시 갱신 → 이전 참조 차집합 삭제 순서이며, 계속 사용 중인 prefix는 삭제하지 않는다. main 저장 전 실패한 새 준비 본문만 별도로 정리하고, owner commit 결과가 불확실하면 참조를 추측해 삭제하지 않는다.

`ReplayBodyReuseEnabled=true`는 player의 `lastCombatReplay`와 마지막 player replay가 정확히 같은 경우에만 main의 중복 본문 대신 `playerLastCombatReplayIndex`를 저장한다. 비교는 깊이 32/방문 100000 상한이며 다르거나 상한에 도달하면 원문을 인라인 유지한다. 복원은 index/소유 party/이력 개수/인라인 충돌을 검증하고 독립 복사본의 `lastCombatReplay`를 되살린 뒤 저장 전용 index를 제거한다. 게임 상태·후속 행동·수동 인계에는 전체 원문이 전달된다. 해시·seed·현재 규칙 재시뮬레이션으로 본문을 대체하지 않는다.

세그먼트와 중복 본문 writer 플래그를 꺼도 decoder는 유지한다. 기존 누적·인라인 이력을 계속 읽으며, 기존 구간 이력의 다음 새 전투는 누적 형식으로 저장할 수 있다. 단순 플래그 전환이 기존 모든 저장본을 즉시 구형으로 바꾸지는 않는다.

reader-first 릴리스는 `PersistencePayloadCodecLogic.EnableActiveRunV4Writes=false`와 위 두 writer 플래그 false를 함께 사용한다. registry의 ActiveRun descriptor/CSV는 v4로 유지하되 내부 writer만 고정 v3 사전을 사용하고 v3를 반복 재작성하지 않는다. v4 저장본도 계속 읽는다. public API의 v3 descriptor 쓰기는 여전히 거절된다. 모든 구 reader가 정리되고 실제 호환 검증이 끝난 뒤 v4·구간·중복 본문을 단계적으로 켠다. 롤백은 이 decoder를 유지한 빌드로 수행하며 과거 고정 키·과거 재산을 부활시키지 않는다.

`tools/msw/probes/credit_checkpoint_inventory.py`는 계정의 전체 논리 root·보조 manifest·청크 export와 준비/불확실/읽기 pin을 받아 참조를 추적하는 오프라인 도구다. 누락/불완전/모순 입력이면 후보를 보류하고, 출력은 항상 `deletionAuthorized=false`다. 운영 API나 삭제 기능은 없다. namespace 전체 inventory와 보조 manifest 조회 비용은 별도 계측하며, 늦은 native 쓰기·진행 중 읽기가 없다는 사실은 export 플래그만으로 증명되지 않는다. 자동 고아 GC는 도입하지 않았다.

자동 정산 상세가 290000바이트를 넘거나, `CompressArchiveWritesEnabled=true`에서 압축 본문과 manifest의 합계 크레딧이 직접 저장보다 작으면 `auto-snapshot:*` 키에 `{schemaVersion=3, explorationId, storageKey, purgeAtUtcMs, detailCheckpoint}` manifest를 저장한다. `ArchivePacketWritesEnabled=true`에서는 `ExplorationJournalStorageLogic.EncodeArchive`의 `EXPLORATION_ARCHIVE_PACKET_V1` 독립 사전 본문도 비교해 기존 체크포인트 후보보다 크레딧이 작을 때만 선택한다. reader는 두 형식을 모두 읽고 작업 ID·storageKey binding을 유지한다. 사전 본문에는 동일한 `{schemaVersion=1,archive=<전체 상세>}` 논리 값이 들어가며 진행 journal에 의존하지 않는다. 기존 공유 리플레이 형식과 7일 보관·정리 실패 시 manifest 보존은 유지한다. 신규 journal의 출발 snapshot은 기준본에 포함하고 기존/용량 전환 작업의 출발 snapshot은 종전 별도 키를 사용한다. 청크는 각각 280000바이트 이하·최대 8개이며 전투 원문은 크기 검사 전에 JSON-safe 정규화한다.

`ClaimAutoFinalizeResponse`가 별도 정산 상세에서 리플레이를 보충할 때는 직접·분할 저장 모두 복원한 `explorationId`가 현재 작업의 `jobId`와 같고 `storageKey`가 작업에서 선택한 조회 키와 같은지 확인한다. 불일치하거나 식별자가 없으면 그 리플레이만 응답에 붙이지 않는다. 완료된 정산·요약과 저장 원문/참조는 이 검사로 변경하지 않는다. 출발 snapshot도 사용하는 공통 `LoadArchive`에 정산 상세 스키마를 일괄 강제하지는 않는다.

manifest의 `detailCheckpoint`가 존재하지만 테이블이 아니면 체크포인트 메서드를 호출하지 않는다. 상세 조회는 nil, 보존 기간 정리는 기존 `AUTO_ARCHIVE_CHUNK_DELETE_FAILED`를 반환하며 원본 manifest와 청크는 그대로 둔다. 필드가 없는 기존 직접 기록과 출발 snapshot의 처리 방식은 유지한다.

`TaggedArchiveWritesEnabled=true`의 완료 상세 압축 본문(4,000바이트 초과)은 청크 키·값을 유지하면서 새 prefix를 native Tag로 함께 저장한다(`BatchSetByInfoAndWait`, Version=""). manifest에는 선택 필드 `taggedDetail=true`를 추가하되 직렬화 후 Set 과금 구간이 증가하면 생략한다. 표식이 있으면 동일 prefix의 `GetPagesAndWait` 한 페이지를 사용하고, 정확한 키·태그·빈 버전·재조립 크기와 기존 코덱을 검증한다. List 오류·불완전 조회는 같은 `detailCheckpoint`의 기존 BatchGet으로 대체하며 오래된 참조나 기본값을 사용하지 않는다. 기존 manifest와 태그 메타데이터가 없는 원본 복구 사본도 읽을 수 있다. 과거 기록을 다시 쓰는 마이그레이션은 없으며 만료 시 manifest 조회·청크 삭제·manifest 삭제 계약과 영수증 보관은 유지한다. List 요청은 값 크기에 따른 Get 비용과 구별해 별도로 계측한다.

신규 치료 작업은 `instantGoldCost`를 등록 시 고정한다. 기존 작업은 누락된 견적만 현재 대원 기준으로 계산하며 저장된 비용·종료 시각은 보존한다. 즉시완료는 `Resources`·`PendingJobs`·`Characters`와 사실 outbox를 같은 UoW에서 처리한다. 새 탐험의 `combatDefeatPolicy`는 `schemaVersion=3`, `algorithm=player-combat-injury-v3`, 원인별 `severeChanceBp`를 동결한다. 기존 v1/v2 디코딩·실행은 유지한다.

### 진단 상세·경제 증거 연결 (2026-09-20)

문의 format 3는 오류 코드, 요청/업무 ID, 처리 단계·시간, 화면/일부 탭, 빌드·콘텐츠·밸런스 버전을 통합 동의 후 자동 첨부한다. 2시간/500묶음의 수집 범위와 통합 동의 opt-in을 유지하며 보유한 모든 묶음을 분할 전송·저장한다. 개별 요청 기록은 합치지 않으며 TIMEOUT 이후의 성공도 LATE_RESPONSE로 보존한다. 운영 조회의 선택 입력에 구매 ID 또는 `ref:요청ID`/`ref:업무ID`를 사용할 수 있다. RunHistory를 포함한 9개 도메인을 읽되 게임 상태 변경은 하지 않는다.

Resources의 선택 필드 `supportReceipts`는 상점/우편의 당시 처리 요약(최대 20건, JSON 3,500바이트)을 기존 저장에 동봉한다. 계정 마이그레이션·기본값 생성·별도 저장 호출은 추가하지 않는다. 누락된 과거 기록은 재구성하지 않는다. 이 보조 필드는 지급/중복 방지 판정에 사용하지 않는다. 저장 실패 시 기존 UoW와 함께 롤백된다. 상세 계약과 빌드 ID 생성 절차는 문의 운영 문서의 format 3 절을 따른다.


### 2026-09-20 결산 문의 근거 연결

`ExplorationSettlementServiceLogic.RecordClaimEvidence`는 기존 RunHistory 행에 최초 수령 요청 ID와
`claimEvidenceVersion=1`/`claimState=COMPLETE`를 보상과 동일 UoW로 저장한다. 실패 시 함께 복원되며 중복 요청은 갱신하지 않는다.
신규 이력은 실행에 존재하는 시드·던전·규칙/콘텐츠/밸런스 버전과 자동 탐험 아카이브 참조/만료 시각도 보관한다.
모두 선택 필드이며 schemaVersion·코덱 ID·보관 한도를 변경하지 않는다. 과거 이력의 누락값을 추정하지 않는다.
운영 조회 reportVersion 3은 중첩 결산 ID, 중단 단계, 당시 보상 항목과 재현 자료 참조를 읽기 전용으로 표시한다.
예정 cargo는 지급 증명이 아니며 완료/중단/단순 보관 기록을 구별한다. 재현 본문 로드·자동 보상·추가 저장 호출은 없다.


### 문의 조사 근거 동봉 (2026-09-21)

기존 문의 schemaVersion=1에 선택적 `serverEvidence`(4,000바이트), `serverResponses`(최근 2시간의 보유 128행 전체), noticeVersion=6(기존 5 호환)과 `discord` 알림 발송 상태를 보관한다. 첨부 동의와 요청/업무 참조가 있으면 관련 계정 저장본을 조회해 문의의 기존 Write에 동봉한다. 참조가 없으면 NO_REFERENCES로 표시해 불필요한 디코딩을 생략한다. 새 계정 도메인/자동 복구/행동별 저장 호출은 없다. 문의 전체 최대 650,000바이트·30일 보관을 적용하며 조회 크레딧은 추가될 수 있다. 운영 CASE 수동 페이지 자료는 5분 세션 캐시이며 Oracle 내보내기는 최대 1시간의 제한된 메모리 작업으로 유지한다. 접수 근거와 현재 근거는 동일 시점의 원자 스냅샷이 아니다. 상세 계약은 `Docs/Operations/Support_Inquiries.md` 참조.

## 운영 분석 전용 보존 키 (2026-09-21)

같은 ProfileCode UserDataStorage에 `opsjournal:<GUID>`(tag=opsjournal), `opsactivity:<UTC day>`(tag=opsactivity)를 추가한다. 13개 canonical 계정 도메인/기존 schemaVersion과 별개다. opsjournal은 일반 업무 원자 저장에 동봉하고 저장된 재화 숫자 경로의 순증감을 남긴다. opsactivity는 일별 접속·활동을 기록하며 기존 가입일을 추정하지 않는다. 외부 수집 ACK 후 전용 자료만 정리하고 게임 영수증은 삭제하지 않는다. 추가 키·바이트/일별 읽기·쓰기 비용이 있으며 수집기 비활성 시 이력이 누적된다. [세부 계약](../../tools/msw/liveops/README.md).


### 문의 직접 알림 (2026-09-21)

문의 안내 버전 7은 통합 동의 후 게임 기록 자동 첨부, 운영자 Discord 알림, 통합 기록의 개발자 관리 서버 보관을 알린다. 기존 버전 5·6 문의의 알림 재시도도 계속 지원한다. 새 문의는 MSW 저장본의 discord 필드에 PENDING/SENDING/SENT/RETRY/BLOCKED 및 시도 횟수를 보존한다. SupportDiscordStorageLogic은 서버 전용 `config.webhook`으로 알림 채널에 문의 내용을 발송하며 전체 진단 로그는 포함하지 않는다. 접속 장애는 같은 알림 채널로 오류 번호·프로필 코드·시각·초기화 단계 등 제한된 진단 요약을 별도 전송한다. 첨부에 동의한 noticeVersion=7 저장 문의의 통합 기록은 `SupportInquiryArchiveStorageLogic`이 접수 당시 자료만 고정한 format1 본문으로 LiveOps HTTPS 수집기에 자동 보관한다. 기존 v7 inline/blob 저장본도 같은 조건으로 재발견하며 v5/v6는 자동 보관 동의로 추정하지 않고 원본 읽기·수동 내보내기를 유지한다. 운영자의 명시적 수동 내보내기도 계속 제공한다.

경로 분리: `config.webhook`은 Discord 문의 알림 전용이고, 통합 기록은 LiveOps HTTPS 설정으로 Oracle에 보관한다. 신규 내보내기에 `exportWebhook`·Discord 봇·로그 채널은 사용하지 않는다. PC 다운로드 토큰은 ingest·분석 반출 토큰과 분리한다.

기존 문의 키·schemaVersion·quota·분할 원본·blob manifest와 30일 보존은 유지한다. 작은 `archive` 헤더 메타데이터에 schemaVersion=1·formatVersion=1·exportId·worldId·environment·state·attempts·nextAttemptAtUtcMs·120초 claim을 보존하고 헤더 CAS는 동시 Discord 및 알 수 없는 필드를 유지한다. 원본 본문을 별도 거대 사본으로 다시 저장하지 않는다. CAS 헤더 상한 50,000바이트를 넘는 구형 inline 원본이나 알 수 없는 형식·진단·상태는 보존하고 자동 변경하지 않으며 기존 수동 접근을 유지한다. 자동 ID는 `support-auto-v1-` 범위 이름공간으로 최대 256자, 수동 ID는 기존 80자 제한이다. 고정 format1은 현재 계정·현재 빌드/시각·전체 엔진 로그를 포함하지 않으며 본문 길이·체크섬 지문 변경은 BLOCKED로 보존한다. 지원 요청 실패로 기존 게임 도메인 저장·영수증을 변경하지 않는다.


## 활동 경험치 장부와 정산 (2026-09-22)

수동·자동의 논리 탐험 파티에 선택적 `dungeonExperience={schemaVersion=1,total,mining,monster,boss,appliedKeys}`를 저장합니다. 활동 확정과 누적·중복 방지 키는 같은 기존 작업 사본·체크포인트·UoW로 저장합니다. 별도 저장 호출은 추가하지 않습니다. 기존 JSON·텍스트 키·압축 코덱은 미등록 키를 그대로 보존하므로 기존 사전 슬롯을 변경하지 않습니다.

`DungeonExperienceLogic.ReadSupportedLedger`는 활동 누적과 정산 투영이 공유하는 읽기 경계입니다. 기존 장부는 schemaVersion 1, total·mining·monster·boss의 유한 비음수 정수와 비어 있지 않은 활동 ID→true의 appliedKeys를 검증합니다. 손상·미지원 장부는 원본을 보존하고 실패하며, 실제로 장부가 없는 경우만 신규 활동에서 초기화합니다. 장부가 없는 이전 진행 중 탐험은 새 규칙 이후 발생한 활동부터 0에서 누적합니다. 과거 전리품·드롭·보스 플래그로 소급 생성하지 않습니다. 이미 확정된 settlement cargo는 기존 금액·버전을 유지해 재시도하며 재산정하지 않습니다. 새 cargo 버전은 `settlement-v9-emergency-bag`, 내역은 `experienceSettlement={schemaVersion=1,ruleVersion,accumulated,mining,monster,boss,retainedBp,granted,lost}`입니다. 기존 settlement ID의 중복 지급 방지와 레벨업·숙련도 처리를 유지합니다.

누적 경험치는 가방 약탈로 이전되지 않으며 최종 종료 사유의 보존율을 적용합니다. 보스 처치 전에 이탈한 참가자는 적립 대상에서 제외하고 일반/강화·히든·차원 보스의 중복 방지는 각각 독립입니다.

### 리그 고정 로스터와 다이아 공개 주력

개인 `League` 도메인은 시즌 고정 상대·`rivalPolicyVersion=LEAGUE_LOADOUT_V3`·`rivalAnchorPower`·`rosterGrowthFrozen`과 `diamondRoster`를 소유한다. 마커는 `memberIds`(개편 전 3개; 1:1 시즌은 판별 편성의 서로 다른 대원 합집합, 5~15개)와 판별 편성 `formations[1..3] = {memberIds[5], cells[5]}`(2026-10-23, 판마다 그 판에 쓴 편성으로 갱신, 편성 없는 마커는 재등록 대상), `version`, `setupComplete`, `publicationPending`, `publishedTier`를 저장한다. AI 대원은 레벨·승급·기본 스탯·장비/스킬 ID와 `frozenEquipmentBonuses`·`frozenPowerBreakdown`으로 저장 후 복원한다. 개편 전 시즌의 유저 고스트는 전투 스냅샷을 팀에 보존했지만, 1:1 시즌(2026-10-23)의 유저 팀은 `snapshotId`(=`snapshot:diamond:<publicOwnerId>`)·이름·마크·생성 시 전투력과 대체 AI 소대(`members`)만 저장하고 매 경기 공유 저장소 `DE_DiamondLeagueRoster_V1`에서 현재 소대·배치를 읽는다(서버 메모리 캐시 `DUEL_GHOST_CACHE_SECONDS`). 읽은 기록이 없거나 강등·비활성·판별 편성 불일치면 대체 AI가 싸우고(대체 AI는 5명과 `registeredCell`을 시즌에 고정 저장), 읽기 실패는 경기를 시작하지 않는다. 시즌 크기는 등급과 무관하게 약 137KB(실측)이며 League warn/max는 196608/262144 bytes다(2026-10-23 상향, 공식 Set 한도 300000). 상향 전 코드로 되돌리면 단독 키 League는 그대로 읽지만, 196608을 넘은 League가 저장 대상에 들면 그 원자 저장 묶음 전체가 `PAYLOAD_LIMIT_EXCEEDED`로 거절되므로 롤백 전에 큰 계정 유무를 확인한다. 다이아 공개 기록은 `formations[판]={slots,cells}`를 함께 싣고 크기 상한은 `DIAMOND_ROSTER_MAX_BYTES`(98304, 15명 실측 약 52KB, 공용 `MAX_PAYLOAD_BYTES` 32768 대신)다. 구버전 코드는 이 기록을 3명 불일치로 후보에서 빼고, 판별 편성 마커를 재등록 대상으로 본다(덮어쓰기 없음). 공개 전투 소대는 확정된 modifiers(몬스터 패시브 포함)·성격과 적용 여부·피해 감소·회피·상태 저항·치명타·속성·방어 보정을 복사한다. 원래 없던 선택 수치는 추가하지 않고 명시적 0은 유지하며, 전투력·스탯을 재산정하거나 개인 대원 ID를 공개하지 않는다. 기존 저장본에 없던 보정은 소급 추정하지 않고 다음 발행부터 반영한다.

`DE_DiamondLeagueRoster_V1` GlobalDataStorage는 `snapshot:diamond:<publicOwnerId>`에 익명 주력 3명의 실제 전투 정보를 저장한다. `:PowerIndex`는 이 전용 저장소에서만 현재 다이아 활성 여부 1/0을 인덱싱한다. 조회는 활성 1만 최대 20건 읽고 BatchGet으로 본문을 조회해 본인·중복 소유자·다른 등급을 제외한다. 강등은 활성 0으로 갱신한다. 주력 삭제·은퇴는 다음 리그 조회에서 setupComplete를 해제하고 publicationPending을 설정하며, 개인 저장 후 active=false·빈 combatants·빈 leagueTierId와 활성 인덱스 0을 발행한다. 실패 재시도는 같은 version을 사용하고 비활성 발행 완료 후 반복 조회는 추가 저장하지 않는다. 개인 시즌·발행 대기를 먼저 forceSave한 뒤 공개 소속을 갱신하며 저장 실패 시 발행하지 않는다. 안정 키의 인덱스 실패는 본문을 삭제하지 않고 publicationPending으로 재시도한다. 회원 마킹은 게임 소속 데이터이며 플랫폼 세션·lease·잠금과 무관하다.


휴식 도착 호환 필드: Run party의 선택 필드 `restArrival={nodeId,sequence}`는 해당 진입의 회복 적용 여부와 클라이언트 안내 순번이다. 필드가 없는 구형 Run은 다음 휴식 도착 처리에서 생성하고, 실제 노드 변경 때 nodeId만 비워 재진입을 허용한다. 기존 `restNodeCooldowns`는 원형만 유지한다. `restSupplyClaimed[nodeId]=true`는 2026-10-19부터 다시 "이 소대가 이 휴식 노드에서 보급을 마침"을 뜻하며(소대별 기록, 같은 키·스키마 재사용), 이전에 기록된 노드도 보급을 마친 노드로 읽는다. 클라이언트에는 같은 내용이 `restSuppliedNodes`로 투영된다. 읽기 시 기존 보유량·영수증·진행 상태를 덮어쓰지 않으며 저장 스키마 버전과 키는 바꾸지 않는다.

### 선택적 경제 영역 격리 (2026-10-20)

GeneralMail·League·RunHistory·QuestProgress·AchievementProgress·GameplayFactOutbox의 로드 오류는 원문을 보존하고 해당 기능만 unavailable로 연다. 목표 3영역은 함께 보호하고 우편 외 격리는 ActiveRun/PendingJobs 변경도 보류한다. 격리 자체의 추가 영구 키·저장 바이트·크레딧은 0이다. 표시 설정 보정의 quarantine 사본과는 별개다. 핵심 7개 자체 오류와 미분류 예외의 전체 저장/로드 차단은 남아 있다. [검증 범위](../Operations/Live_Release_Hardening.md)를 따른다.
