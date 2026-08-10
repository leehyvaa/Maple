# Official Package Priority 2 Adoption — As Built

작성일: 2026-08-10  
기준 계획: `Docs/Official_Package_Priority2_Adoption_Plan.md`

## 1. 완료 범위

2순위 공식 패키지 7종을 원본 그대로 병합하지 않고, DungeonExplorers의 기존 저장·요청·UI 경계에 맞춘 bounded context로 도입했다.

| 공식 패키지 | 프로젝트 도입 결과 |
|---|---|
| Game Event | UTC 밀리초 기준 Awaiting/Preview/Active/Grace/Close 5단계 스케줄러와 이벤트 보드 |
| Global Config | 운영용 타입 제한 플래그 3종, 공유 저장 어댑터, 운영 명령 변경 경로 |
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

`DataSetManifestData`는 157행 exact 계약으로 갱신했다. `RequestRateLimitData`는 프로젝트의 모든 `@ExecSpace("Server") Request*` 91개와 정확히 1:1 대응한다.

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
