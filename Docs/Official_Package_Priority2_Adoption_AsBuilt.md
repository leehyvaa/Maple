# Official Package Priority 2 Adoption — As Built

작성일: 2026-08-10  
기준 계획: `Docs/Official_Package_Priority2_Adoption_Plan.md`

## 1. 완료 범위

2순위 공식 패키지 7종을 원본 그대로 병합하지 않고, DungeonExplorers의 기존 저장·요청·UI 경계에 맞춘 bounded context로 도입했다.

| 공식 패키지 | 프로젝트 도입 결과 |
|---|---|
| Game Event | UTC 밀리초 기준 Awaiting/Preview/Active/Grace/Close 5단계 스케줄러와 이벤트 보드 |
| Global Config | 운영용 타입 제한 플래그 7종, 공유 저장 어댑터, 운영 명령 변경 경로 |
| GM Message | 반복 예약 공지 스케줄러와 독립 ambient 상단 배너 |
| Quest & Achievement | `GameplayFact` 기반 퀘스트·업적 투영, 일일 초기화, 원자적 보상 수령 |
| Mail | 일반 우편 저장 도메인, 전역 캠페인·재접속 전달·회수, 일반/거래 우편 통합 셸 |
| Dialog | 서버 작성 대화 노드, 다음/선택지/초상화/`@Nick` 치환, 전용 대화 UI |
| Command | allowlist 명령 문법, 서버 권한 확인, 자동완성, 레이트리밋, 운영 감사 저장 |

공식 패키지의 `PlayerDBManager`, `AdminLogic`, `Util`, 직접 DataStorage 접근은 가져오지 않았다. 패키지 샘플 UI의 패널·탭·목록·상세·보상·대화 선택지 구조는 UIBuilder 기반 프로젝트 UI로 재구성했다.

## 2. 저장 구조

`PersistenceDomainData`는 8개에서 12개 도메인으로 확장됐다.

1. `QuestProgress` → `PlayerQuestProgressComponent`
2. `AchievementProgress` → `PlayerAchievementProgressComponent`
3. `GeneralMail` → `PlayerGeneralMailComponent`
4. `GameplayFactOutbox` → `PlayerGameplayFactOutboxComponent`

모든 도메인은 기존 `PersistenceDomainRegistryLogic`, `PlayerDBManagerComponent`, `PlayerSaveCoordinatorComponent`, `PersistenceUnitOfWorkLogic` 경로를 사용한다. 신규 계정과 기존 계정 모두 `BuildExpansionPayloads()`에서 누락 도메인을 생성한다.

`GameplayFactOutbox`는 사실을 먼저 단독 원자 저장한 뒤 퀘스트·업적에 투영하고, 퀘스트·업적·outbox 3개 도메인을 함께 저장한다. 적용 완료 receipt는 최대 256개로 제한한다.

현재 연결된 정본 producer는 다음과 같다.

- 로그인 → `LOGIN`
- 수동/자동 던전 정산 성공 → `DUNGEON_CLEAR`
- 장비 장착 저장 성공 → `EQUIPMENT_EQUIP`

## 3. 데이터셋

다음 7개 데이터셋을 추가했고 `.csv`와 `.userdataset`을 쌍으로 등록했다.

- `LiveOpsEventData`
- `OperationalFlagData`
- `GMMessageData`
- `ObjectiveDefinitionData`
- `GeneralMailTemplateData`
- `DialogScriptData`
- `CommandDefinitionData`

`DataSetManifestData`는 157행 exact 계약으로 갱신했다. `RequestRateLimitData`는 프로젝트의 모든 `@ExecSpace("Server") Request*` 95개와 정확히 1:1 대응한다.

## 4. UI와 화면 소유권

신규 UI:

- `LiveOpsEventBoardUI.ui`
- `GMMessageBannerUI.ui`
- `QuestAchievementUI.ui`
- `DialogUI.ui`
- `OperationsAdminUI.ui`
- `OperatorCommandConsoleUI.ui`

변경 UI:

- `MailboxUI.ui`: `일반 우편`/`거래 우편` 탭, 일반 우편 첨부 수령 추가

모든 구조 변경은 `build_priority2_ui_suite.cjs` 또는 기존 `build_mailbox_ui.cjs`를 통해 수행한다. 공식 패키지 샘플의 목록/상세/보상/탭 구성을 사용했고 동적 목록은 P1 `RecycleScrollView`를 사용한다. 신규 UI는 `TextGUIRendererComponent`만 사용하며 UI lint가 clean 상태다.

화면 진입은 다음 `UIScreenCoordinatorLogic` 액션으로만 수행한다.

- `OPEN_LIVEOPS`
- `OPEN_OBJECTIVES`
- `OPEN_DIALOG`
- `OPEN_OPERATIONS_ADMIN`
- `OPEN_OPERATOR_COMMAND`

`GMMessageBannerUI`는 exclusive modal이 아니라 ambient overlay이므로 화면 전환 중에도 독립적으로 동작한다.

## 5. 2026-08-11 구조 보강

- UTC 정책을 Unix epoch 밀리초 정본으로 통일하고 기존 저장 시각을 로드 시 정규화한다.
- LiveOps/Objectives/Mail/Dialog/Operator를 독립 카탈로그와 last-known-good revision으로 분리하고, 상위 `Priority2CatalogLogic`은 집계만 담당한다.
- 공개 기능 플래그는 서버 스냅샷을 통해 클라이언트 라우팅에 반영한다. 운영자 플래그와 권한은 공개 스냅샷에서 분리한다.
- 신규 RPC `RequestClaimAllObjectives`, `RequestGetPriority2Features`를 rate-limit 및 Logic 소유권 맵에 등록했다.
- Objective/Dialog/Operator 응답은 카탈로그·JSONDecode 내부 테이블을 직접 노출하지 않고 명시적 클라이언트 DTO로 인코딩한다.
- 운영 명령 후보, 이벤트, 메시지, 플래그, 캠페인, 감사 기록은 서버 권한 확인 뒤 실제 데이터 스냅샷으로 제공한다.
- 공유 저장소는 최대 64개 quarantine, last-known-good fallback, 비공개 환경의 GET/SET/CAS 장애 주입을 지원한다.
- P2 UI 빌더는 기존 `.ui`를 읽어 갱신하므로 UUID와 mLua 바인딩이 반복 실행에서 유지된다.

## 5. 요청·보안·운영

`GameRequestBridgePriority2Logic`이 10개 Priority-2 요청을 소유한다.

- LiveOps 조회
- 목표 조회/수령
- 일반 우편 조회/읽기/수령
- 대화 시작/진행
- 운영 명령 목록/실행

모든 요청은 기존 `GameRequestBridgeSupportLogic`의 read/mutation authorization과 rate limit 경로를 사용한다.

운영 명령은 `CommandDefinitionData` allowlist만 실행한다. 현재 서버 명령은 `notice`, `flag`, `mailglobal`, `mailrevoke`이며 임의 함수 등록이나 소스 실행은 없다. 모든 실행 시도는 `DE_OPERATOR_AUDIT_V1`에 기록된다.

Maker 비공개 플레이에서는 로컬 운영 검증을 허용한다. Published Play에서는 운영자 roster가 별도로 연결되기 전까지 `OperatorAuthorizationLogic`이 fail-closed 한다. 이는 권한 미구성 상태에서 관리자 기능이 노출되는 것을 막기 위한 의도된 배포 게이트다.

## 6. 재현 명령

```text
node tools/msw/builders/generate_priority2_datasets.cjs --publish
node tools/msw/builders/build_official_package_ui_suite.cjs
node tools/msw/audit_priority1_adoption.cjs
node tools/msw/audit_priority2_adoption.cjs
```

`build_official_package_ui_suite.cjs`는 P1 canonical suite를 먼저 재생성한 뒤 P2 suite를 적용한다. P1 미사용 UIComponent와 reference-only UI는 삭제하지 않는다.

## 8. 2026-08-11 최종 재검토 수정 결과

- Gameplay Fact는 원 도메인 저장 성공 뒤 별도 저장하지 않는다. 장비 장착·수동 정산·자동 정산 UoW에 `GameplayFactOutbox` participant를 포함하고, commit 전에 fact를 stage한 뒤 성공한 commit 이후 drain한다.
- Fact 계약은 `subjectProfileCode`, `dimensions`, `occurredAtUtcMs`, `sourceOperationId`, `sourceFactOrdinal`, `sourceVersion`을 보존하며 `EQUALS`, `AT_LEAST`, `IN_SET`, `HAS_DIMENSION`, `SUM_AMOUNT`, `DISTINCT_COUNT` 조건을 지원한다.
- 개인 우편 배달 큐는 schema 2의 pending/receipt 분리 구조다. 플레이어 `GeneralMail`을 먼저 UoW 저장한 뒤 shared queue CAS로 pending을 제거하므로, 중간 실패가 우편 유실로 이어지지 않는다. 온라인 플레이어는 주기 polling과 `GENERAL_MAIL/CHANGED` push로 재접속 없이 갱신된다.
- LiveOps event/announcement override는 `Priority2LiveOpsOverrideSupportLogic`이 SharedStorage CAS와 revision을 소유한다. Catalog는 DataSet 정본과 override를 병합하고 5초 revision poll로 다른 서버 인스턴스 변경을 반영한다.
- 운영 감사는 단일 bounded ledger를 잘라내지 않고 일별 immutable partition에 기록한다. mutation은 attempt audit 실패 시 실행하지 않는 fail-closed 정책이며 결과에 audit ID/state를 반환한다.
- P2 route 등록과 screen reset은 각각 `Priority2UIScreenRouteLogic`, `UIScreenSessionResetLogic`으로 분리했다. blocking overlay가 다른 화면 전환으로 중단되면 `AbandonIfInterrupted`가 이전 owner를 폐기한다.
- Quest/Achievement UI에는 카테고리 목록과 퀘스트 수락·포기·추적을 추가했다. Operations UI에는 persisted event/message schedule 편집, UTC 기준, 탭 선택 표시, 명시적 삭제 명령을 추가했다.
- Dialog는 sprite/avatar portrait를 모두 지원하고 portrait 누락 시 builder가 제공한 기본 sprite로 fallback한다. Space와 Return은 같은 advance 경로를 사용한다.
- package adoption manifest는 7개 P2 README SHA-256, 공식 sample surface, structure profile, RUID 활용 경계를 명시한다.
- UI 정본은 `build_priority2_ui_suite.cjs`이며 localization binding은 `generate_localized_ui_bindings.cjs --publish`로 현재 UIBuilder 경로에서 원자적으로 재생성한다.

## 7. 감사 기준

`audit_priority2_adoption.cjs`는 다음을 fail-closed 검증한다.

- 공식 7개 archive SHA-256
- 포함/제외/local patch 공개
- 신규 6개 UI와 통합 Mailbox 구조
- 레거시 `TextComponent` 부재
- 12개 persistence domain
- 서버 Request와 rate-limit 전수 일치
- 패키지 `AdminLogic` 누출 및 adapter 밖 직접 DataStorage 접근 부재
- 5개 canonical navigation route

Maker 검증은 `refresh → build logs → play → normal logs → Navigate 기반 화면 소유권 확인 → stop` 순서로 수행한다.
