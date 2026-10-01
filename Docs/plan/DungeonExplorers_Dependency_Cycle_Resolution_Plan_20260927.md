# DungeonExplorers 의존 순환(DEPENDENCY_SCC·MUTUAL_DEPENDENCY) 해소 계획서

- 작성일: 2026-09-27 (KST)
- 상태: **계획서 v1.1 — 결정 D1~D5 확정(§6), 재검토 반영(§7).** 작성·검토 과정에서 `.mlua`·`.ui`·CSV·감사기·상태 JSON을 바꾸지 않았다. Maker 실행 없음.
- 선행 문서: [증분 감사 보수 계획 §17](DungeonExplorers_Incremental_Audit_Repair_Plan_20260925.md), [Architecture Guide §1·§2](../Architecture_Guide.md), [DB 크레딧 구조 개편 계획](DungeonExplorers_DB_Credit_Structural_Redesign_Plan_20260925.md), [MSW 책임 경계](../Operations/MSW_Responsibility_Boundary.md), [`any` 파라미터 규정](../Operations/Any_Parameter_Migration.md)
- 목표: 순환을 "간선 땜질"이 아니라 **역할이 한 방향으로만 흐르는 구조**로 바꿔 없앤다. 동시에 **분당 DB 크레딧 사용량을 한 건도 늘리지 않는다.**

---

## 0. 결론 요약

1. 현재 강한 순환은 **6개, 178개 클래스, 내부 간선 714개, 상호 참조 쌍 73개**다(§1). 상태 JSON의 "282-class·47건"은 옛 값이다.
2. 원인은 네 가지 반복 패턴이다(§2).
   - 상위 조정자가 하위를 부르고, 하위가 다시 조정자를 부른다(UI 셸↔화면, 저장 조정자↔애그리거트).
   - 화면 본체가 자기 전체(`self`)를 Support/Presenter에 넘기고, 그쪽이 본체 타입을 다시 안다.
   - 같은 역할끼리 서로 부른다(Domain↔Domain 180개).
   - **역할 허용표 자체가 순환을 허용한다.** `role_dependencies.csv`는 이번 순환과 관련된 UI↔UISHELL, PRESENTATION↔UISHELL, DOMAIN↔POLICY, APPLICATION↔COMPONENT를 서로 허용한다(전체 목록은 §3).
3. 해법은 영역마다 한 가지 원칙이다: **아래 층은 위 층을 모른다. 아래 층은 값을 돌려주고, 위 층이 적용한다.** 여러 구현을 골라 불러야 하는 곳은 **조립 지점(composition root) 한 곳**이 구현을 알고, 아래 서비스에는 콜백(포트)을 꽂아 준다. 구현이 스스로 등록하는 방식은 쓰지 않는다(§2.3 A1, 초기화 순서 위험).
4. 순서는 위험이 낮고 독립적인 것부터다: 2클래스 두 개 → 서버 요청 브리지(9) → UI 셸 역전(74의 핵심) → 화면별 부품 계약 → 탐험·전투 도메인(61) → 저장 계층(30, 크레딧 위험 최대) → 역할표를 엄격한 DAG로 승격.
5. **DB 크레딧 불변식(§4)을 모든 단계의 완료 조건으로 건다.** 순환 해소는 호출 구조만 바꾸고, DataStorage 호출 수·크기·묶음·시점은 바꾸지 않는다. 순환 안에 있는 DataStorage 직접 호출은 3곳뿐이고(§1.3), 이 3곳은 이동만 허용하고 추가·분할은 금지한다.

---

## 1. 실측 현황 (2026-09-27, 현재 작업트리)

측정 방법: `audit_release.cjs`와 같은 `extractDependencies`(`tools/msw/lib/audit_mlua_extract.cjs`)로 RootDesk `.mlua` 682개 클래스 그래프를 다시 만들고 Tarjan으로 SCC를 구했다. 결과는 `audit_release.cjs` 실제 출력의 `DEPENDENCY_SCC`·`MUTUAL_DEPENDENCY`와 일치한다.

### 1.1 강한 순환(hard failure)

| # | 크기 | 내부 간선 | 영역 | 구성 역할 | 중심 클래스 |
|---|---:|---:|---|---|---|
| S1 | 74 | 271 | 클라이언트 UI 전체 | UI 32, PRESENTATION 19, SUPPORT 13, UISHELL 8, FIXTURE 2 | `UIScreenCoordinatorLogic`, `ManualExplorationUILogic`, `UIScreenDismissLogic`, `ExpeditionMaintenanceUILogic`, `HeadquartersUILogic`, `UIScreenHistoryStateLogic` |
| S2 | 61 | 318 | 탐험·전투 도메인 | DOMAIN 43, SUPPORT 9, POLICY 7, PRESENTATION 1, FACADE 1 | `DungeonExplorationRulesLogic`, `ExplorationRunQueryLogic`, `ManualExplorationActivityDomainLogic`, `ManualExplorationRunDomainLogic`, `ManualExplorationNodeDomainLogic` |
| S3 | 30 | 102 | 플레이어 저장·영속 | COMPONENT 15, SUPPORT 6, APPLICATION 5, DOMAIN 3, FACADE 1 | `PlayerSaveCoordinatorComponent`, `ExplorationSettlementApplicationLogic`, `PlayerResourceComponent`, `PendingJobComponent`, `PlayerDBManagerComponent` |
| S4 | 9 | 19 | 서버 요청 브리지 + 리그·탐험 애플리케이션 | BRIDGE 3, SUPPORT 3, APPLICATION 3 | `GameRequestBridgeComponent`, `GameRequestBridgeExplorationLogic`, `GameRequestBridgeSupportLogic` |
| S5 | 2 | 2 | 각인 UI | UI 2 | `EngravingInheritanceUILogic`↔`MagicEngravingUILogic` |
| S6 | 2 | 2 | 페이지 넘김 위젯 | COMPONENT 2 | `UIPagination`↔`UIPaginationItem` |

- 상호 참조 쌍 73개는 모두 위 6개 안에 있다.
- 보조 그래프(`AUGMENTED_*`, 경고)는 self 주입 support 간선과 이벤트 토픽 간선까지 더한 것이다. SCC 173/61/30/2, 상호 참조 91쌍이다. 이 계획의 완료 기준은 강한 그래프지만, 보조 그래프 수치도 늘면 안 된다(§5 P7).
- 그리디 feedback-arc 추정(Eades)으로 모든 순환을 끊는 데 필요한 간선 수 상한은 62/25/16/4/1/1 = **109개**다. 714개 전부를 고치는 작업이 아니다.

### 1.2 영역별 간선 역할 분포 (위험 신호만)

| SCC | 문제 간선 | 수 | 의미 |
|---|---|---:|---|
| S1 | UISHELL→UI | 55 | 셸(라우팅·뒤로가기·히스토리·배치)이 각 화면을 직접 부른다 |
| S1 | SUPPORT→UI, PRESENTATION→UI | 20, 14 | 화면 부품이 화면 본체 타입을 다시 안다(`method X(HeadquartersUILogic view)` 등) |
| S1 | UI→UI | 50 | 화면끼리 직접 부른다(`CharacterDetail→MaintenanceDetailLayout:Back`, `Warehouse→Maintenance.CurrentTab`) |
| S1 | UISHELL→FIXTURE | 5 | 셸이 시험 화면(`MiniGameTestUILogic`, `SkillShowcaseUILogic`)을 이름으로 안다 |
| S2 | DOMAIN→DOMAIN | 180 | 노드 처리 ↔ 특수 콘텐츠(히든보스·차원 침공·공유 보스) 상호 호출 |
| S2 | SUPPORT/POLICY→DOMAIN | 21, 13 | 규칙·정책 계산기가 도메인 변경 함수를 직접 부른다(`RulesSupport→ResourceDelta:SetSupply`) |
| S3 | 애그리거트·UoW→`PlayerSaveCoordinatorComponent` | 5 | 애그리거트 4곳과 `PersistenceUnitOfWorkLogic`이 저장 조정자를 `GetComponent("script.…")`로 찾아 다시 부른다 |
| S3 | COMPONENT→APPLICATION | 4 | 저장 조정자·DB 매니저가 애플리케이션(`ClaimManual`, `AccountInitialization`, `AccountMigration`, `OperatorPlayerDirectory`)을 부른다 |
| S4 | BRIDGE 하위 로직→`GameRequestBridgeComponent` 타입 | 3 | 하위 로직 파라미터가 브리지 컴포넌트 자체 타입이다 |
| S4 | PRESENTATION 지원→BRIDGE | 2 | `LeagueProjectionSupportLogic`이 브리지 디코더·컴포넌트를 역참조한다 |

### 1.3 DataStorage 직접 호출 위치

- 저장소 전체 `.mlua`의 DataStorage 호출 지점은 **72곳**이다(Get/Set/Batch/Transact/Delete/List/Sorted 계열 전체를 셌다).
- 이 중 순환 안에 있는 것은 **3곳**뿐이다: `PlayerDBManagerComponent` 1곳, `PlayerSaveCoordinatorComponent` 2곳.
- 나머지 순환 해소 작업은 DataStorage를 직접 건드리지 않는다. 크레딧 위험은 "저장을 부르는 **시점과 횟수**"가 바뀌는 간접 경로에서 생긴다(§4.2).

---

## 2. 원인 패턴과 목표 구조

### 2.1 공통 원칙 (모든 영역)

| 원칙 | 내용 |
|---|---|
| 한 방향 | 위 층은 아래 층을 부르고, 아래 층은 위 층의 **이름도 타입도** 모른다 |
| 값 반환 | 아래 층은 계산 결과·명령 목록(DTO)을 돌려준다. 상태 적용·저장·화면 갱신은 위 층이 한다 |
| 전체 view 전달 금지 | `self`(화면·브리지·매니저 전체)를 넘기지 않는다. 필요한 엔티티·값·콜백만 넘긴다(Architecture Guide "Support 분리 원칙") |
| 조립 지점 + 포트 | 여러 구현을 골라 불러야 하는 곳은 조립 지점 한 곳만 구현을 안다. 조립 지점은 최상위이고 **누구도 조립 지점을 부르지 않는다.** 아래 서비스는 조립 지점이 꽂아 준 콜백(포트)만 부른다. 포트와 등록 내용은 감사기가 읽는 목록 파일에 남기고 보조 그래프에 간선으로 넣는다(§6 D1). 반환값이 필요한 호출에만 쓴다 |
| 같은 역할 간 호출 | 같은 역할 안에서도 하위 순서(sub-rank)를 정해 한 방향으로만 부른다 |

### 2.2 금지하는 우회 (감사 속이기)

- `any`·`table`로 파라미터 타입을 바꿔 간선을 숨기는 것. `any` 파라미터 규정 §4에 따라 게이트 판정도 바뀌고 의미상 부채만 숨긴다. 구체 타입이 필요한 곳은 구체 타입을 쓰되, 그 타입이 **아래 층**이어야 한다.
- `self[methodName]`·문자열 메서드명 디스패치, `_G` 조회.
- 명령(반환값이 필요한 호출)을 이벤트 버스로 바꾸는 것. 버스는 "일어났다" 알림 전용으로만 쓴다(Architecture Guide "공용 UI 프레젠테이션 계층"의 기존 설계와 같음).
- 클래스를 FIXTURE·FACADE_OR_SERVICE 역할로 재분류해 허용표를 우회하는 것.
- `audit_baseline.json`·역할 허용표 완화, 파일 면제.
- 한 줄 pass-through 추가로 간선만 옮기는 것, 두 클래스를 합쳐 God object로 만드는 것(`classBudget` 초과).

### 2.3 S1 — 클라이언트 UI (74)

**목표 층 (위→아래)**

0. 조립 지점: `UIScreenCoordinatorLogic`. 이미 소스 주석이 "composition boundary"라고 밝히고, 모든 화면의 등록(`RegisterScreenLifecycles`)과 액션 handler 표를 한 곳에서 만든다. S1 안에서 이 클래스를 부르는 곳은 `UIScreenHistoryStateLogic:105`(`RouteImmediate`) 하나뿐이다. 이 한 곳만 없애면 순수 최상위가 된다. 조립 지점은 화면을 알아도 된다.
1. 화면 facade `*UILogic`: 입력·화면 상태 소유, 자기 부품 조합.
2. 화면 부품(`*SupportLogic`·`*PresenterLogic`·`*LayoutLogic`·`*ControllerLogic`): 입력 값·엔티티를 받아 그리고 결과를 돌려준다. facade 타입을 모른다.
3. 셸 서비스(`UIScreenDismiss/History/HistoryState/Route`, `UILargeScreenLayout`, `UISafeContentLayout`, `IllustratedLoading`): 화면이 부르는 공용 기능이다. 화면 이름·속성을 모른다. 화면별 차이는 조립 지점이 꽂아 준 포트로만 처리한다.
4. 화면 상태·전환·등록부(`UIScreenStateLogic`, `UITransitionLogic`, `UIScreenRegistryLogic`, 이미 순환 밖), 공용 표현·카탈로그·클라이언트 브리지.

**작업**

- **A1. 셸 서비스가 화면을 모르게 한다(셸→화면 간선 55 + FIXTURE 5 중 조립 지점 몫 제외).**
  - 조립 지점이 화면마다 기술자를 만들어 `UIScreenRegistryLogic`에 넣는다. 항목은 open(payload), resetSession, back(), canDismiss(), captureHistory()/restoreHistory(state), prepareLayout(), 로딩에 필요한 값 제공자다. 기존 `Register(screen, rootPath, resetCallback)`을 확장한다.
  - 셸 서비스는 기술자를 키로 꺼내 호출한다. 대상:
    - `UIScreenDismissLogic`: 화면별 우선 처리(`ShopUILogic.PurchaseInFlight`, `LeagueEntryUILogic.PendingActionId`, `ExpeditionDispatchUILogic.RequestPhase`, `WarehouseItemDialogLogic:Back`, `FacilityClinicUILogic:CloseDialog`, `DungeonDialogUILogic:Close`, 미니게임)
    - `UIScreenHistoryStateLogic`: 화면별 상태 캡처·복원 18곳. `RouteImmediate` 직접 호출은 "다시 열 액션"을 돌려주고 조립 지점이 실행하는 방식으로 바꾼다
    - `UIScreenRouteLogic`의 open 분기 8곳
    - `UILargeScreenLayoutLogic`·`UISafeContentLayoutLogic`·`IllustratedLoadingLogic`의 화면 속성 직접 읽기(`MemberRecycler`, `SnapshotJson`, `PrepareDetailGeometry`)
  - 화면이 스스로 등록하는 방식은 쓰지 않는다. `@Logic`끼리의 `OnBeginPlay` 순서는 보장되지 않는다. 등록 전에 라우팅이 오면 `DE-UI ROUTE_UNKNOWN` 경고만 남고 조용히 무시되므로(AGENTS.md 런타임 UI 규칙), 기존처럼 조립 지점 한 곳에서 한 번에 등록한다.
  - **부팅 완전성 검사를 추가한다.** 조립 지점이 등록을 마친 직후, 액션 handler 표의 모든 화면 키에 기술자가 있는지 확인한다. 빠지면 `log_error`로 실패를 드러낸다. 호스트 테스트도 같은 목록을 정적으로 대조한다.
  - 시험 화면(MiniGameTest·SkillShowcase)은 조립 지점만 알고, 셸 서비스·화면에서는 이름을 없앤다. 현재의 Maker 전용 가드(`UIScreenRouteLogic:15`의 `IsMakerPlay`/`IsPublishedPlay`)는 유지한다(D3).
  - 액션 이름·`Navigate` 공개 계약·`TRANSITION_DONE` 로그·`OpenExclusive`/`HideModalRoots` 동작은 바꾸지 않는다.
  - 포트 콜백은 함수 값이라 파라미터가 `any`다. 기존 `Register(..., any resetCallback)`와 같은 형식이며, `any` 규정 §4의 self 주입 쓰기 판정에는 해당하지 않는다. 이 `any`는 포트 목록 파일에 등록한 것만 허용한다.
- **A2. 부품의 facade 역참조 제거(SUPPORT→UI 20, PRESENTATION→UI 14).**
  - `RegisterView(session, self)`로 facade 전체를 등록받는 구조를 없앤다. 부품이 소유할 상태(타이머·요청 serial·선택값)는 부품으로 옮기고, facade는 필요한 엔티티·값만 넘긴다.
  - 화면 단위로 한 번에 처리한다. 대상 묶음:
    - 본부: `HeadquartersNavigation/Settings/Lifecycle`, `HeadquartersLeague/Champions`, `HeadquartersEnergyPurchase`, `HeadquartersExplorationEntry` ↔ `HeadquartersUILogic` (상호 6쌍)
    - 정비: `ExpeditionMaintenanceActionController/Interaction/Lifecycle`, `MaintenanceDetail/Instructor/AppearanceLayout`, `WarehouseItemDialog`, `WarehousePresentation` ↔ `ExpeditionMaintenanceUILogic` (상호 9쌍)
    - 출정: `ExpeditionDispatchLifecycle/RosterView` ↔ `ExpeditionDispatchUILogic`
    - 수동 탐험: `ManualExplorationBag/EventPresentation/RequestPoll`, `EncounterScene/MapGraphRequest` 프레젠터 ↔ `ManualExplorationUILogic`
    - 배치 전투 표현: `PlacementCombat/Drag/Effects`, `ManualCombatOutcome`, `ExpeditionFormation`, `ExpeditionCombatSessionOrchestrator` ↔ `ExpeditionPresentationUILogic`
    - 시설: `FacilityClinic`, `FacilityManagementLifecycle` ↔ `FacilityManagementUILogic`
    - 운영자: `OperationsAdmin`, `OperatorWorkspace`, `OperatorPlayerManagement`, `OperatorWorkspaceViewSupport` (상호 5쌍)
    - 기타: `StrategyPlanSelectionLogic`(인코딩 함수가 `AutoExplorationUILogic`·`HeadquartersUILogic` 타입을 받음 → 필요한 값만 받게), `CharacterDetail`↔`CharacterAppearanceSelectionSupport`·Maintenance 레이아웃
- **A3. 화면↔화면 직접 호출 제거(UI→UI 50).**
  - 다른 화면을 여는 것은 `Navigate(action, payload)`만 쓴다.
  - 두 화면이 같이 읽는 상태(예: 정비 탭·선택 대원)는 둘 중 아래에 있는 소유자 하나로 모으거나 payload로 넘긴다. `LiveAutoExplorationUILogic`→`ManualExplorationUILogic` 같은 위임은 공용 부품으로 내린다.
- **A4. 화면→셸 서비스(`UIScreenDismissLogic:Back()`, `IllustratedLoadingLogic:Begin` 등)는 정방향이라 유지한다.** 단 `IllustratedLoadingLogic:Begin`은 나중에 화면 속성을 다시 읽지 않도록, 필요한 값(스냅샷·리사이클러 정보)을 호출 시점에 받는다.

### 2.4 S2 — 탐험·전투 도메인 (61)

**목표 층 (위→아래)**

1. facade: `ManualExplorationLogic`.
2. 오케스트레이터: 시뮬레이션 루프(`ManualExplorationSimulationDomainLogic`), 전투 엔진(`HeadlessCombatLogic`), 자동 탐험 결정(`AutoExplorationDecisionLogic`).
3. 콘텐츠 모듈: 히든보스·차원 침공·공유 보스·보물상자·라이벌.
4. 애그리거트 조작 도메인: Run, Party, Node, Activity, Encounter, ResourceDelta, Journal.
5. 규칙·정책: 순수 계산. 도메인 변경 함수를 부르지 않는다.
6. 카탈로그·코덱·유틸.

**작업**

- **B1. 규칙·정책을 순수 계산으로 만든다.**
  - `DungeonExplorationRulesSupportLogic`은 `ExplorationResourceDeltaDomainLogic:SetSupply`, `HiddenBossAltarDomainLogic:PlaceAltar`를 부르는 대신 새 값·배치안을 돌려준다.
  - `SharedBossCombatPolicyLogic`의 `SharedBossEncounterDomainLogic` 조회, `PlacementCombatGridLogic` 타입 파라미터는 필요한 값 전달로 바꾼다.
  - `PlayerRunStateClientProjectionSupportLogic`→`DungeonEventLogic`도 같다.
- **B2. 노드 처리 ↔ 특수 콘텐츠 상호 호출 해소.**
  - `ManualExplorationHidden/DimensionalBossDomainLogic`이 `ManualExplorationNodeDomainLogic:SupportHandle…Node`와 `AutoExplorationCombatLogic`을 부르고, 반대로 노드·활동 도메인이 콘텐츠를 부르는 구조다.
  - 오케스트레이터가 노드 종류에 따라 콘텐츠 모듈을 부른다. 콘텐츠 모듈은 결과(효과 명령 목록: 자원 변화·알림·전투 요청)를 돌려주고, 오케스트레이터가 아래 도메인으로 적용한다.
  - 노드 종류가 계속 늘어나는 확장점이면 노드 기능 표를 등록 포트로 둔다(결정 D1).
- **B3. 전투 엔진 파이프라인 한 방향화.**
  - 순서: TargetSelection → DamageResolution → HitPipeline → Effect/VitalEffect → Action → Engagement → Engine. `MonsterSkillCombat`·`UniqueSkillEvolutionCombat`·`PlacementCombatMana`는 Effect 아래 규칙으로 둔다.
  - `_X ~= nil` 가드(`HeadlessCombatLogic:64`, `SharedBossClockSupportLogic:79`, `ManualProgressionCargoSupportLogic:431` 등)는 순환 때문에 생긴 로드 순서 방어일 가능성이 있다. 착수 시 도입 이력과 호출 시점을 확인한다. 순환 때문이면 순환을 푼 뒤 제거하고, 선택적 기능 가드이면 유지한다.
- **B4. 불변식: 결정성.**
  - RNG 호출 순서와 횟수를 바꾸지 않는다.
  - 효과 명령 목록은 일시 객체다. run payload에 저장하지 않으므로 저장 바이트가 늘지 않는다.

### 2.5 S3 — 플레이어 저장·영속 (30) — 크레딧 위험 최대

**목표 흐름 (Architecture Guide §1 그대로)**

`Application(유스케이스) → PersistenceUnitOfWork/SaveCoordinator → Aggregate Components → Storage(DBManager) → DataStorageService`

**작업**

- **C1. 애그리거트→저장 조정자 역참조 제거.**
  - 대상: `PendingJobComponent:647`, `PlayerRunStateComponent:1039`, `PendingJobSupportLogic:103`, `ExplorationBattleReplayPersistenceLogic:44`, `PersistenceUnitOfWorkLogic:17`의 `GetComponent("script.PlayerSaveCoordinatorComponent")`.
  - 애그리거트는 자기 dirty 플래그와 세대만 올린다(이미 쓰는 패턴, datastorage.md §8).
  - 원자 저장이 필요한 곳은 그 변경을 요청한 Application이 UoW를 커밋한다. 이는 Architecture Guide가 이미 정한 Application 책임이다.
  - 조정자는 flush 시점에 등록된 애그리거트의 dirty·세대만 읽는다. 새 타이머·새 flush 계기를 만들지 않는다.
  - **착수 전에 대응표를 만든다.** 현재 조정자를 부르는 5곳마다 ① 호출 시점(RPC 처리 중·퇴장·자동 탐험 틱 등) ② 부르는 메서드와 AndWait/Async 여부 ③ 묶는 키 ④ 새 소유자(어느 Application·어느 상위 흐름)를 적는다. 옮긴 뒤에도 같은 시점에 같은 횟수로 같은 키 묶음이 저장되는지를 이 표로 대조한다. Application이 없는 경로(예: 자동 탐험 틱에서 컴포넌트가 스스로 부르는 경우)는 그 틱을 소유한 상위 흐름을 새 소유자로 정한다. 새 Application을 억지로 끼우지 않는다.
- **C2. 저장 조정자→애플리케이션 호출 제거.**
  - 대상: `ExplorationSettlementApplicationLogic:ClaimManual`(`:113`), `OperatorPlayerDirectoryLogic:NoteAccountChanged`(`:598`).
  - 퇴장 처리 순서(정산 확인 → 운영자 디렉터리 기록 → flush)는 `UserLeaveEvent`를 받는 한 곳의 상위 흐름이 소유한다. 조정자는 순수 flush만 한다.
  - 퇴장 저장은 `UserLeaveEvent`에서 끝낸다는 규칙을 유지한다. 퇴장 flush의 `AndWait`·키 묶음은 같다.
- **C3. 부트스트랩 역전.**
  - `PlayerDBManagerComponent:694/706`이 `AccountInitializationLogic`·`AccountMigrationLogic`을 부른다.
  - 로그인 흐름(Load → Migrate → Initialize → Hydrate → Commit)은 위 층 부트스트랩 하나가 조립한다. DBManager는 raw load/commit 원시 기능만 제공한다.
  - BatchGet은 로그인당 1회(+페이지)로 유지한다.
- **C4. 스냅샷 프로젝터↔DBManager 상호 참조 제거.**
  - `PlayerClientSnapshotProjectorLogic.BuildCachedClientSnapshotJson(PlayerDBManagerComponent manager)`는 필요한 payload·세대 값을 받게 한다.
  - 스냅샷 캐시(`CLIENT_SNAPSHOT_CACHE`) 적중 동작은 유지한다.
- **C5. 기타 역방향.**
  - `GameplayFactOutboxLogic`→`ObjectiveProgressLogic`: 사실 적용은 같은 flush 안에서 상위 흐름이 소유하고, 사실마다 저장하지 않는다.
  - `PendingJobSupportLogic`/`PlayerRunStateSupportLogic`→`CommerceEntitlementLogic`: 필요한 수정치를 호출자가 넘긴다.
  - `StarterPackageDomainLogic`→`PlayerInventorySupportLogic`: 소켓 보장을 인벤토리 도메인 쪽 순수 함수로 내린다.
  - `ExplorationBattleReplayPersistenceLogic`↔`PlayerRunStateSupportLogic`: 리플레이 확인은 값을 돌려주고 상위가 적용한다.
- **C6. 경계.**
  - 계정 lease·세션 토큰·잠금 같은 MSW 책임 영역은 새로 만들지 않는다.
  - 로드 실패 후 저장 차단, 영수증 중복 방지, 마이그레이션 원본 보관은 제거하지 않는다(프로젝트 책임).

### 2.6 S4 — 서버 요청 브리지 (9)

- **D1.**
  - `GameRequestBridgeSessionLogic`·`GameRequestBridgeExplorationLogic`·`GameRequestBridgeSupportLogic`의 메서드가 `GameRequestBridgeComponent` 타입을 받는 구조를 바꾼다.
  - 하위 로직은 호출자 식별 값·엔티티·요청 문맥을 받아 결과를 돌려주고, 컴포넌트(facade)가 결과 동기화를 적용한다.
  - `IsCallerBridge`/`AuthorizeMutation` 권한 검사는 컴포넌트에서 한 번만 하고, 하위 로직에 검사 결과를 넘긴다. 검사를 복제하지 않는다.
- **D2.**
  - `GameRequestBridgeSupportLogic:252`의 Maker 시작 점검(`RequestStartupSmokeAfterLoad`)은 호출자(컴포넌트)가 부른다.
  - `LeagueProjectionSupportLogic`의 `DecodeRequestJson` 사용은 브리지 밖 코덱/유틸로 내린다. `GetComponent("script.GameRequestBridgeComponent")`는 필요한 값을 애플리케이션이 넘기게 해 제거한다.
- 요청 1건당 서버 RPC 수, 응답 캐시 적중(`DISPATCH_CACHE`) 동작은 바꾸지 않는다.

### 2.7 S5·S6 — 2클래스

- **E1 각인.**
  - `MagicEngravingUILogic:315`가 `EngravingInheritanceUILogic:Install()`을 부르고, 계승 창이 `_MagicEngravingUILogic` view를 다시 읽는다.
  - 계승 창은 열릴 때 필요한 값을 받고, 결과는 콜백으로 돌려준다.
- **E2 페이지 넘김.**
  - `UIPaginationItem.ParentPagination`(부모 타입 속성)과 `UIPagination.OnPaginationItemClick(UIPaginationItem)`이 서로를 안다.
  - 부모가 항목에 클릭 콜백(인덱스 포함)을 설정하는 합성 패턴으로 바꾼다.
  - Architecture Guide "Support 분리 원칙"의 해당 서술(`UIPaginationItem`이 `UIPagination.OnPaginationItemClick`으로 전달)을 함께 고친다.

---

## 3. 역할 허용표를 엄격한 순서로 (감사 규칙)

현재 `tools/msw/role_dependencies.csv`는 서로를 허용하는 역할 쌍이 있어, 역할 게이트를 통과해도 순환이 생긴다. 2026-09-27에 감사기 로더(`loadRoleDependencies`)로 전수 확인한 서로 허용 쌍은 11개다.

| 서로 허용 중인 쌍 | 이번 순환 관련 | 목표 방향 |
|---|---|---|
| UI ↔ UISHELL | S1 | UI → UISHELL만. 조립 지점은 별도 역할(아래) |
| PRESENTATION ↔ UISHELL | S1 | 클라이언트 PRESENTATION → UISHELL만 |
| DOMAIN ↔ POLICY | S2 | DOMAIN → POLICY만 |
| APPLICATION ↔ COMPONENT | S3 | APPLICATION → COMPONENT만 |
| COMPONENT ↔ VALIDATOR | 없음 | P7에서 실제 사용 방향을 확인해 한쪽으로 |
| CATALOG ↔ CODEC/LOADER/REPOSITORY/REGISTRY, LOADER ↔ REPOSITORY/VALIDATOR (6쌍) | 없음 | 현재 순환은 없다. P7에서 실제 간선 방향을 조사해 위반 0이 확인된 방향만 남긴다 |

- **조립 지점 역할을 새로 둔다**(예: `UI_COMPOSITION`). `UIScreenCoordinatorLogic`만 이 역할을 갖는다. UI·UISHELL·PRESENTATION·BRIDGE를 부를 수 있지만, **어떤 역할도 이 역할을 부를 수 없다.** 한 방향이 역할표에서 보장된다.
- **포트 가시성(D1):** 조립 지점이 셸 서비스에 꽂는 포트는 `tools/msw/` 아래 목록 파일로 남긴다(서비스, 키, 구현 클래스). 감사기는 이 목록을 "서비스 → 구현" 간선으로 보조 그래프(AUGMENTED)에 더한다. 콜백으로 숨은 순환도 검출하기 위해서다. 목록에 없는 `any` 콜백 등록은 실패로 처리한다.
- 같은 역할 안의 호출(DOMAIN→DOMAIN, UI→UI, COMPONENT→COMPONENT)은 역할표만으로 막을 수 없다. 영역별 하위 순서표(§2.3–2.5의 층 번호)를 `class_roles.csv` 옆에 두고 감사기가 검사하게 한다.
- 승격 방식은 **래칫**이다(D2). 한 영역이 끝나면 그 영역의 규칙만 실패로 올린다. 전체를 한 번에 올리지 않는다. 완화·기준선 상향이 아니라 조이는 방향이다.
- 감사기 변경은 P0에서 한다. 변경 전후 기존 실패 목록을 비교해, 새 규칙이 추가만 됐고 기존 판정은 그대로인지 확인한다.

---

## 4. DB 크레딧 불변식 (모든 단계의 완료 조건)

### 4.1 기준 수치

- 분당 부여량은 FunctionGroup별로 따로다. Get·Set은 `100 + 10×동시접속`, Delete·ListSorted는 `50 + 2×N`, List 계열은 `10 + 2×N`. 요청당 4,000바이트마다 1 크레딧이고, Transact는 Batch의 2배다(datastorage.md §2, `storage_credit_report.cjs` `GROUP_BUDGETS`).
- 순환 해소의 목표는 **크레딧 변화 0**이다. 줄이는 작업은 [DB 크레딧 구조 개편 계획](DungeonExplorers_DB_Credit_Structural_Redesign_Plan_20260925.md)이 따로 한다. 이 계획은 그 작업과 섞지 않는다(원인 분리).

### 4.2 순환 해소가 크레딧을 늘릴 수 있는 경로와 금지 규칙

| 위험 경로 | 예 | 금지 규칙 |
|---|---|---|
| 저장 계기 증가 | 애그리거트가 조정자를 못 부르게 되자 변경마다 즉시 저장 | 새 flush 계기·새 타이머·`OnUpdate` 저장 금지. dirty+세대만 올린다 |
| 묶음 분할 | 원자 키 묶음을 도메인별로 나눠 Transact 여러 번 | Transact/Batch 선택과 키 묶음 구성 동일 |
| 캐시 소실 | 프로젝터가 매니저 캐시를 못 봐서 다시 Get | 메모리 캐시·스냅샷 캐시 적중 동작 동일. 새 Get 금지 |
| 존재 확인 조회 | 분리된 부트스트랩이 "있나?" Get 추가 | 로그인 BatchGet 1회(+페이지) 유지, 존재 확인 Get 금지 |
| 버스 fan-out | 알림 구독자가 각자 저장 | 구독자에서 DataStorage·flush 요청 금지 |
| 요청 증가 | 화면 부품이 제각각 브리지 요청 | Navigate 1회당 브리지 요청 수·캐시 적중 동일 |
| payload 증가 | 효과 명령·포트 정보가 run에 저장 | 저장 payload 바이트 동일(일시 객체만) |

### 4.3 검증 게이트

1. **정적**
   - P0에서 DataStorage 호출 지점 목록(파일·메서드·API 이름·AndWait/Async)을 fixture로 고정하고, 이 목록이 늘지 않는지 검사하는 호스트 테스트를 둔다. 작성 시점 수는 72곳(순환 내부 3곳)이다. 이 72는 계획 작성용 임시 정규식으로 센 값이다. P0 fixture가 생성되면 fixture 값을 기준으로 삼는다.
   - 이동은 목록 대조로 확인한다. `Transact*` 호출 지점도 같은 방식으로 대조한다.
2. **회귀 테스트**
   - `tools/msw/tests/storage/`의 크레딧 계열: `storage_credit_*`, `*_credit_regression`, `persistence_architecture_regression`, `bootstrap_load_retry_regression`, `login_hook_failure_regression`, `transient_memory_lifecycle_regression`.
   - `tools/msw/tests/tooling/credit_*_regression.py`, `storage_credit_report.test.cjs`.
   - 단계에 닿는 사례만 exact selector로 실행한다(증분 감사 규칙).
3. **실측 (P0 기준선 → 각 단계 후 같은 시나리오)**
   - Maker에서 `DiagnosticLogLogic.ReportStorageMetrics` 출력을 `node tools/msw/storage_credit_report.cjs --users N`으로 집계한다.
   - 비교 대상: FunctionGroup별 호출 수·바이트·분당 추정치.
   - 시나리오: 로그인, 퇴장, 수동 탐험 1판, 자동 탐험 1판(고정 BOSS 표본), 정비 조작, 리그 1경기.
   - **모든 그룹에서 기준선 대비 증가 0.** 감소가 나오면 원인을 확인해 기록한다(순환 작업이 의도치 않게 저장을 빠뜨린 것일 수 있다).
4. **데이터 무결성**: 저장 payload 바이트 동일, 세대·dirty 해제 규칙 동일(datastorage.md §8), `IsLoadSuccess` 게이트 동일.

---

## 5. 단계별 실행 계획

각 단계는 **완료 조건을 모두 증거로 확인한 뒤** 다음 단계로 간다. 커밋은 사용자 지시가 있을 때만 한다.

| 단계 | 범위 | 끊을 간선(추정 상한) | 핵심 작업 | 추가 완료 조건 |
|---|---|---:|---|---|
| **P0** 기준선 | 전 영역, 코드 동작 변경 없음 | — | ① 현재 SCC·간선 목록을 fixture로 고정하고 "영역별 간선 수가 늘지 않는다" 래칫 테스트 추가 ② DataStorage 호출 지점 fixture와 검사(§4.3-1) ③ 크레딧 실측 기준선(§4.3-3, N=1·10·50) ④ Navigate 경로 기준 로그 ⑤ 전투·리플레이 결정성 기준 fingerprint를 Maker에서 새로 수집(D4). 현재 상태표의 `COMBAT_REGRESSION`은 통과 상태지만, 리팩터 뒤 비교할 기준값이 필요하다 ⑥ 감사기 변경(§3: 조립 지점 역할, 포트 목록의 보조 그래프 반영, 하위 순서표는 경고부터) ⑦ 상태 JSON의 `DEPENDENCY_SCC`/`MUTUAL` 항목은 증분 검토 도구로 현재 6개/73쌍 exact 재평가만 한다(승격·수동 수정 없음) | 기준선 파일·로그 확보. 기존 실패 목록 불변 |
| **P1** 2클래스 | S5·S6 | 2 | E1·E2 | 두 SCC 소멸, 해당 MUTUAL 2쌍 PASS. 각인·페이지 넘김 화면 Navigate 실측 |
| **P2** 브리지 | S4 | 4 | D1·D2 | S4 소멸. 요청 1건당 RPC 수·캐시 적중 동일. 크레딧 게이트 |
| **P3** UI 셸 역전 | S1의 셸 부분 | 약 25 | A1 | 셸 서비스 7개 클래스에서 화면·FIXTURE 이름 0, `UIScreenCoordinatorLogic`으로 들어오는 간선 0. 부팅 완전성 검사 통과(`log_error` 0). 전 액션 Navigate 회귀(`Runtime_UI_Verification.md` §0 목록) TRANSITION_DONE·소유권 로그 일치, `ROUTE_UNKNOWN` 0 |
| **P4** 화면별 부품 계약 | S1 나머지 | 약 37 | A2·A3. 화면 하나씩(본부 → 정비 → 출정 → 수동 탐험·배치 전투 → 시설 → 운영자 → 기타) | 화면마다 그 화면 SCC 간선 0, 해당 Navigate 경로 실측, 빌드 Error 0 |
| **P5** 도메인 | S2 | 25 | B3(전투 엔진) → B1(규칙 순수화) → B2(콘텐츠 모듈) | S2 소멸. 전투 fingerprint·자동/수동 탐험 리플레이 결정성 byte-identical. 저장 payload 동일 |
| **P6** 저장 계층 | S3 | 16 | C4 → C5 → C1 → C3 → C2 (위험 낮은 순) | S3 소멸. **§4 전 항목, 특히 로그인·퇴장·주기 저장의 그룹별 호출 수·바이트 기준선과 동일.** 저장 실패·부분 실패 회귀 테스트 통과 |
| **P7** 승격·마감 | 전 영역 | — | §3 엄격 역할표 전면 적용, 보조 그래프(AUGMENTED) 수치 보고, Architecture Guide·상태 JSON 정리 | 강한 SCC 0, MUTUAL 0. 보조 그래프 SCC·상호 참조는 P0 대비 증가 0 |

- 간선 수는 그리디 추정 상한이다. 실제 작업은 패턴 단위로 하며, 수를 맞추려고 간선을 옮기지 않는다.
- 단계 도중 다른 SCC가 새로 생기거나 커지면 그 단계는 실패다(순환 이동 금지).

### 5.1 단계마다 공통 절차

1. 대상 파일을 읽고 호출부 전체를 `Grep`한다. 호출 사슬 전체를 함께 바꾼다(`any` 규정 §5).
2. `.mlua` 수정 전 `msw-scripting` 규칙과 `verify-checklist.md`를 적용한다.
3. 파라미터 타입을 바꿀 때는 `any` 규정 §3에 따라 빌드 에러 델타를 실측한다.
4. 새 클래스·새 역할이 생기면 `RootDesk/MyDesk/<기능 폴더>/` 아래에 두고, `class_roles.csv`에 역할을 등록한다. Support는 `support_contracts.csv`에 계약을 등록한다(누락 시 `SUPPORT_CONTRACT_MISSING`으로 실패). `classBudget` 예산을 넘지 않게 나눈다.
5. Maker refresh → build 로그 Error 0 → play → Navigate 경로 → normal 로그 → stop.
6. `audit_release.cjs` exact selector로 해당 `DEPENDENCY_SCC`/`MUTUAL_DEPENDENCY`/`LAYER_DIRECTION`/`ROLE_DEPENDENCY`를 재검사한다.
7. §4.3 크레딧 게이트를 확인한다.
8. 구현이 바뀌면 같은 작업에서 기획·아키텍처 문서를 고친다(AGENTS.md 문서 동반 규칙).

---

## 6. 결정 사항 (2026-09-27 사용자 승인: 권장안대로 진행)

| # | 질문 | 결정 |
|---|---|---|
| D1 | 포트(조립 지점이 셸 서비스에 콜백을 꽂고, 서비스가 키로 호출)를 정당한 역전으로 인정할지 | **인정.** 조립 지점은 `UIScreenCoordinatorLogic` 한 곳이고, 구현의 자기 등록은 쓰지 않는다. 포트는 목록 파일에 남겨 보조 그래프로 검사하고, 반환값이 필요한 호출에만 쓴다(§3) |
| D2 | 역할 허용표를 엄격한 순서로 조이는 것(§3)과 영역별 래칫 승격 | **승인.** 영역이 끝날 때마다 해당 규칙만 실패로 승격한다 |
| D3 | 시험 화면(MiniGameTest, SkillShowcase)의 운영 라우트 | **현재 Maker 전용 가드를 유지**한다. 조립 지점만 이름을 알고 셸 서비스·화면에서는 이름을 없앤다 |
| D4 | 전투·리플레이 결정성 기준 증거를 새로 수집하는 Maker 실행 | **실행한다.** P0에서 기준값을 수집하고 P5 뒤 같은 입력으로 비교한다 |
| D5 | 크레딧 실측 보고의 동시접속 N 가정 | **N = 1·10·50.** 측정 호출 수·바이트는 N과 무관하고, N은 분당 예산 비교에만 쓴다 |

---

## 7. 재검토 기록 (v1.0 → v1.1, 2026-09-27)

| # | 발견한 문제 | 조치 |
|---|---|---|
| R1 | 역할 허용표의 서로 허용 쌍에 "BRIDGE↔COMPONENT", "PRESENTATION↔BRIDGE"를 적었으나, 감사기 로더로 전수 확인하니 없는 쌍이었다. 실제로는 11쌍이다 | §0·§3 표 정정 |
| R2 | A1이 "각 화면이 `OnBeginPlay`에서 자기 등록"이었다. `@Logic` 간 `OnBeginPlay` 순서는 보장되지 않고, 미등록 액션은 `ROUTE_UNKNOWN` 경고만 남기고 무시되므로 조용한 화면 진입 실패 위험이 있었다 | 조립 지점(`UIScreenCoordinatorLogic`)이 한 곳에서 등록하는 방식으로 바꿈. 부팅 완전성 검사와 P3 완료 조건(`ROUTE_UNKNOWN` 0) 추가 |
| R3 | 조립 지점을 셸 안의 한 클래스로 취급해, 셸 전체를 화면보다 아래로 두려다 보니 등록 주체가 모호했다. 실측상 S1에서 조립 지점으로 들어오는 간선은 `UIScreenHistoryStateLogic:105` 하나뿐이다 | 층 0으로 분리하고 새 역할을 두어 역할표에서 한 방향을 보장(§2.3·§3) |
| R4 | 포트 콜백은 감사기 그래프에 간선으로 잡히지 않아, 콜백 경유 순환이 숨을 수 있었다 | 포트 목록 파일을 보조 그래프에 반영하고, 목록 밖 `any` 콜백 등록은 실패로 처리(§3) |
| R5 | P0에 "현재 `COMBAT_REGRESSION` BLOCKED"라고 적었으나, 현재 상태표의 비통과 목록에 없다(통과 상태) | 기준값 수집 목적으로 서술 정정 |
| R6 | 저장 계층 C1이 "Application이 UoW를 커밋"으로 일반화돼 있어, 호출 시점·횟수가 바뀌어 크레딧이 변할 위험이 있었다 | 5개 호출부의 시점·방식·키·새 소유자 대응표를 착수 전 작성하도록 추가 |
| R7 | 정적 크레딧 게이트의 72곳은 계획 작성용 임시 정규식 값이었다 | P0에서 호출 지점 목록 fixture와 검사 테스트를 만들어 기준으로 삼도록 변경 |
| R8 | `_X ~= nil` 가드를 근거 없이 "순환의 증상"으로 단정했다 | 착수 시 이력·호출 시점을 확인해 판정하도록 완화 |
| R9 | 새 클래스의 역할 등록·Support 계약·예산 의무가 빠져 있었다 | §5.1 절차 4에 추가 |
| R10 | Architecture Guide 참조를 줄 번호로 적었다 | 절 이름으로 정정 |

재검토 후에도 남는 확인 필요 사항:
- 각 영역의 목표 층 배정은 이름·역할·근거 줄 기준이다. 착수 시 파일 전체를 읽어 확정한다.
- 조립 지점 기술자에 넣을 항목(§2.3 A1)은 현재 셸 서비스의 화면별 분기를 전수 대조해 P3 착수 시 확정한다.

---

## 8. 이번 작성의 근거와 한계

- 확인한 것
  - 강한 그래프 재구성 결과가 `audit_release.cjs` 실제 출력과 일치한다(SCC 크기 74/61/30/9/2/2, 상호 참조 73쌍).
  - 간선마다 첫 근거 줄과 종류(싱글턴 호출·타입 참조·`GetComponent` 문자열)를 추출했다.
  - 역할 허용표 원문과 Architecture Guide §1·§2를 읽었다.
  - DataStorage 호출 지점 72곳 중 순환 내부 3곳을 셌다.
- 하지 않은 것: 코드 수정, Maker 실행, 크레딧 실측. 목표 층 배정은 이름·역할·근거 줄 기준의 설계안이며, 각 단계 착수 시 해당 파일 전체를 읽어 확정한다.
- 임시 분석 산출물(간선 목록 JSON 등)은 저장소 밖 임시 폴더에 두었고 저장소에 추가하지 않았다.


---

## 9. 진행 기록

> 이 계획서 파일은 착수 시점(2026-09-27 19:45 KST) `git status`에서 **미추적(??)** 이었다. 사용자 지시("시작 시점에 이미 수정·미추적인 파일은 병행 작업이니 커밋에 넣지 마")에 따라 진행 기록은 이 파일에 계속 추가하되 **커밋하지 않는다.** 단계별 커밋에는 코드·감사기·테스트·Architecture Guide 등 이 작업이 바꾼 파일만 넣는다.
>
> 착수 시점 병행 변경(커밋 제외 대상): `tools/msw/balance/power_balance_candidate_round.py`, `tools/msw/balance/power_skill_survey.py`, `tools/msw/probes/stage3_integration_completion_probe.py`(수정), 이 계획서, `tools/msw/probes/ev_pipeline/` 7개 파일(미추적). HEAD `f5e3a79b`.

### 9.1 P0 기준선 — 완료 (2026-09-27)

**재측정(§1 방법).** `tools/msw/lib/dependency_graph.cjs`(신규, `audit_release.cjs`와 같은 클래스 선언·extends·`extractDependencies`)로 682클래스·간선 4,050개 그래프를 만들고 Tarjan으로 SCC를 구했다. 결과 S1 74/271, S2 61/318, S3 30/102, S4 9/19, S5 2/2, S6 2/2(크기/내부 간선), 상호 참조 73쌍. 같은 시각 `audit_release.cjs` 전체 실행의 `DEPENDENCY_SCC` 6건·`MUTUAL_DEPENDENCY` 73건과 일치. 보조 그래프 SCC 4(173/61/30/2)·상호 91.

**① SCC·간선 래칫.** `tools/msw/fixtures/dependency_cycle_baseline.json`(p0 상한 + current), `tests/tooling/dependency_cycle_ratchet.test.cjs`(6사례 통과). 현재 SCC는 P0 영역의 부분집합이어야 하고, 영역별 내부 간선이 늘면 실패, 줄면 같은 변경에서 `probes/dependency_cycle_snapshot.cjs --write`로 조이지 않았다는 이유로 실패한다. 상호 참조 쌍은 기록된 current와 정확히 같아야 한다.

**② DataStorage 호출 지점.** 계획서 §1.3의 72곳은 임시 정규식 값이었다. 문자열·주석을 지운 원문에서 `:(Batch|Transact)?(Get|Set|Delete|Increase|Update)(ByInfo|Sorted|Pages|Versions)?(AndWait|Async)(` 전체를 센 결과 **91곳**(15개 API, 전부 AndWait)이며 이것을 기준으로 삼았다(`fixtures/data_storage_call_sites.json`). 순환 내부는 계획서와 같은 3곳: `PlayerDBManagerComponent.CommitBootstrapWrites`(TransactSetAndWait), `PlayerSaveCoordinatorComponent.WriteAtomicKeysAndWait`·`WriteDirtyAndWait`(BatchSetAndWait). 현재 목록은 fixture와 정확히 같아야 하고(이동은 diff로 검토), API별 합계는 P0를 넘을 수 없다.

**③ 크레딧 기준선.**
- 호스트: `credit_full_flow_probe.py --actual-lifecycle --sorted-host-json` 2회 실행이 FunctionGroup 합계·단계별 호출 수·논리/공개 응답/정산 원문 digest까지 동일. 합계 Get 133 / Set 8,587 / Delete 188 / ListSorted 3 / List 1(모델 크레딧). 요약 `tools/msw/fixtures/dependency_cycle_credit_P0.json`. 이후 단계는 `probes/dependency_cycle_credit_gate.cjs <단계>`로 같은 항목 전체를 비교한다(자체 점검 `P0-check` 동일).
- Maker 로그인 창(기존 로컬 계정, 부팅 직후 `ReportStorageMetrics`, 28.96초): Get 19회/62cr/155,153B(공유 Get 13, 부트스트랩 BatchGet 1회 44cr 150,542B, LiveOps Get 5), List 3회/3cr, Set·Delete·ListSorted 0. `tools/msw/fixtures/dependency_cycle_maker_login_credit_P0.json`. N=1·10·50 분당 예산 비교는 이 수치가 변하지 않는 한 결론이 같으므로 차이가 생길 때만 계산한다.
- 계획서의 시나리오 중 수동 탐험 1판·정비 조작·리그 1경기의 Maker 실측은 P0에서 수집하지 못했다(상점·정산 등 실제 저장 거래를 일으키는 조작이라 이번 기준선에서 제외). 해당 경로를 바꾸는 단계(P5·P6)에서 호스트 connected 회귀(`tests/tooling/credit_connected_*`)와 이 게이트로 대신 비교한다.

**④ Navigate 기준.** `tests/maker/ui_navigate_regression_runtime.lua`(신규, maker 카탈로그 등록)로 36단계(액션 33종 + 뒤로가기)를 `Navigate`만으로 열고 전환 idle 후 layer/screen을 기록. 결과 `tools/msw/fixtures/dependency_cycle_navigate_P0.json`의 `baselineSet`(정렬 다중집합). Error 1건은 기존 결함(`SkillShowcaseUILogic.Select` jobLine nil, Maker 전용 시험 화면), `DE-UI ROUTE_UNKNOWN` 0, `OWNER_INVARIANT_FAIL`·`ROOT_MISSING`·`TRANSITION_ROUTE_FAILED` 0. 스니펫 끝의 JSONEncode 요약은 LEA-3001로 실패해 `table.concat`으로 고쳤다(STEP 36줄은 정상 기록).

**⑤ 전투 결정성.** Maker 서버 `_CombatDeterminismFixtureLogic:RunDiagnostics()` — 6시나리오×2회 전부 `match=true`, 계약 28종 true, `SUMMARY ok=true`. 지문 6개는 커밋된 `fixtures/combat_determinism_runtime.log`와 동일. `tools/msw/fixtures/dependency_cycle_combat_P0.json`. (`combat_regression.cjs`의 `SOURCE_PIN_PROPERTY_STALE`은 HEAD 소스가 로그 뒤에 바뀐 기존 상태이며 지문 값 자체는 같다.)

**⑥ 감사기.** `role_dependencies.csv`에 `UI_COMPOSITION` 역할 행 추가(누구도 이 역할을 허용하지 않음). **클래스 배정은 P3로 미룬다** — 지금 `UIScreenCoordinatorLogic`에 배정하면 `UIScreenHistoryStateLogic→UIScreenCoordinatorLogic` 간선이 새 `ROLE_DEPENDENCY` 실패가 되고 조립 지점의 FIXTURE 실패 2건이 사라져 "기존 판정 불변"을 깨므로, 그 간선을 없애는 P3에서 함께 배정한다. 포트 목록 `tools/msw/ui_composition_ports.csv`와 하위 순서표 `tools/msw/role_subranks.csv`(둘 다 헤더만), 판정 `lib/audit_ports.cjs`(포트 행→보조 그래프 간선, 미등록·비조립 지점 등록·stale 행은 실패, 하위 순서 역행은 `SUBRANK_DIRECTION` 경고)를 `audit_release.cjs`에 연결. 변경 전후 전체 감사의 failures·warnings 집합 차이 0(추가·삭제 모두 0).

**⑦ 상태 JSON.** 증분 상태표(`ReviewEvidence/2026-09-25/de-incremental-review-20260925/incremental-review-state.json`, Git 제외)에서 현재 6 SCC + 73쌍만 `--check` exact 재평가. 34쌍은 입력 불변 FAIL_OPEN이라 도구가 재실행을 거절(설계대로), 13쌍 FAIL_OPEN 갱신, 26쌍·SCC 6개 신규 FAIL_OPEN. 현재 위반인데 과거 PASS로 남은 6쌍은 `NEEDS_RECHECK`+영향 근거로 표시해 재평가 → FAIL_OPEN. 결과: 79개 전부 FAIL_OPEN. 옛 282클래스 SCC 항목은 건드리지 않았다(승격·수동 판정 없음).

**Maker 빌드(P0 시점, 코드 변경 전).** build 로그 1,170건: Error 0, Warning 54, Info 1,116.

**남은 SCC·간선:** 6개 / 178클래스 / 내부 714, MUTUAL 73(변화 없음). **크레딧:** 해당 없음(코드 동작 변경 없음). **미확인:** 수동 탐험·정비·리그 Maker 실측(위 ③), `tests/run_architecture_review.cjs --suite tooling --list`는 병행 작업의 미등록 테스트 `exploration/unique_stage5_design_regression.py` 때문에 실패하므로 신규 테스트는 `node --test`로 직접 실행했다.

**증거 위치:** 비교 기준 요약 4개는 `tools/msw/fixtures/dependency_cycle_{credit,maker_login_credit,navigate,combat}_P0.json`(커밋 대상). 실행 원본 보고서는 시스템 임시 폴더. **커밋:** 아래 P0 커밋.

### 9.2 P1 2클래스 순환 — 완료 (2026-09-27)

**E1 각인(S5).** `EngravingInheritanceUILogic`이 `_MagicEngravingUILogic`을 읽던 4곳(Snapshot·RequestSession·SelectedItemId·GetEquipmentList·CloseActionView·GetBridge)을 없앴다. 소유 화면이 방문마다 `Install(snapshotProvider, requestSession, openHandler, selectionHandler)`로 값·콜백을 꽂는다. 계승 창은 열기 버튼에서 `openHandler`만 부르고(화면이 CanRequest·장비 목록·액션 뷰 닫기 후 `Open(sourceId, equipmentList)` 호출), 렌더 때마다 `snapshotProvider()`로 **현재** 인벤토리를 읽어 기존의 실시간 읽기와 같다. 요청 추적·브리지 호출·두 번 클릭 확인은 계승 창에 그대로 남겼고, 성공 후 선택 변경만 `selectionHandler`로 돌려준다.

- 계획서와 다르게 한 점: 처음에는 제출 단계까지 화면으로 올렸으나 `MagicEngravingUILogic`(이미 `CLASS_LINE_BUDGET` 1006>900 실패)이 +33줄 커져, 요청 단계를 계승 창에 남기고 세션 테이블을 값으로 받는 방식으로 바꿨다. 화면 증가는 +10줄(1006→1016, 기존 실패 유지). 같은 원칙(아래가 위를 모름·값/콜백 주입) 안의 선택이다.

**E2 페이지 넘김(S6).** `UIPaginationItem.ParentPagination`(부모 타입 속성)과 `SetParent`를 없애고 `SetClickHandler(index, clickHandler)`로 바꿨다. `UICenteredPagination`이 항목 생성 시 `function(pageNumber) self:OnPaginationItemClick(pageNumber) end`를 꽂고, `UIPagination.OnPaginationItemClick`은 `integer pageNumber`를 받는다. 콜백 `any`는 기존 `Register(..., any resetCallback)`과 같은 형식이고 `any` 쓰기 판정 대상이 아니다.

**검증.**
- 그래프: SCC 6→4(S1 74/271, S2 61/318, S3 30/102, S4 9/19), MUTUAL 73→71, 보조 그래프 SCC 4→3·상호 91→89. 전체 감사 차이: 위 4건(MUTUAL 2·SCC 2)과 보조 경고 3건 제거, `CLASS_LINE_BUDGET:MagicEngravingUILogic` 수치만 1006→1016. 그 밖의 failures·warnings 변화 0. 상태표 exact 재평가 4건 PASS_NEW.
- 래칫 fixture를 `--write`로 조임, 래칫 6/6 통과. `ui/loading_resolution_regression.py::WidgetInputOwnershipRegression.test_scroll_item_and_pagination_callback_use_their_authored_types`를 새 계약(`SetClickHandler`, 항목이 부모 타입을 모름)으로 고쳐 통과.
- Maker: refresh 후 build 1,170건 Error 0. Play에서 `Navigate(OPEN_MANAGEMENT→OPEN_MAGIC_ENGRAVING)` 완료 로그 확인 후, 계승 창 버튼의 `ButtonClickEvent`(Install이 연결한 실제 콜백)로 열기→다음→확인 1회(무장만, 두 번째 클릭·서버 변경 없음)→닫기: `opened panel=true candidates=2`, `armed=true`, `closed panel=false`, 화면 이탈 후 주입값 해제(`snapshot=false session=false`). 상점 `OPEN_SHOP`에서 페이지 항목 Default/Selected 버튼 클릭 → `UIPaginationItemClickedEvent` 2건(page=1) 수신. 두 실행 모두 Error·Warning·ROUTE_UNKNOWN·OWNER_INVARIANT_FAIL 0. 상점이 1페이지뿐이라 다른 페이지로의 이동은 관찰하지 못했다.
- 크레딧: `dependency_cycle_credit_gate.cjs P1` identical(호스트 전 항목 동일). 이 단계는 클라이언트 UI만 바꿔 DataStorage 호출 지점 목록도 불변(래칫).

**문서:** Architecture Guide "Support 분리 원칙"의 페이지 클릭 서술을 새 방식으로 고치고 중첩 대화상자 주입 규칙을 추가.

**남은 SCC·간선:** 4개 / 174클래스 / 내부 710, MUTUAL 71. **미확인:** 각인 계승 실제 실행(두 번째 확인·서버 응답)은 저장 거래라 수행하지 않았다. **커밋:** 아래 P1 커밋.


### 9.3 P2 서버 요청 브리지(S4) — 진행 중, 미커밋 (2026-09-27 21:37 중단)

> **다음 세션 재개 지점.** 마지막 커밋 `bc71c0f6`(P1). P2 변경은 작업트리에만 있다(아래 목록). 커밋 전 남은 검증은 "남은 일"에 순서대로 적었다.

**설계 결정(계획서 D1과 다름, 이유).** 계획서는 `GameRequestBridgeComponent`를 facade(최상위)로 두고 하위 로직이 컴포넌트 타입을 모르게 하라고 했다. 실제로는 RPC 모듈 25개(Character 153곳, Feature 114곳 등)가 모두 `GameRequestBridgeComponent bridge`를 받아 `_GameRequestBridgeSupportLogic`에 넘기고 `bridge:SendTrackedResult`로 응답한다. 이 방향을 뒤집으려면 수백 곳을 바꾸거나 `Component`/`any`로 타입을 숨겨야 하므로(금지) 채택하지 않았다. 대신 **컴포넌트를 맨 아래의 "플레이어별 요청 채널"로 두고**, Support·Session·Exploration 및 나머지 RPC 모듈이 그 위에 있도록 **컴포넌트의 위쪽 호출만 제거**했다. 원칙(아래 층은 위 층을 모름·조립 지점 하나)은 같다.

**작업트리 변경(미커밋, 이 세션 소유):**
- `GameRequestBridgeComponent.mlua`: Session/Support/Exploration 호출 전부 제거.
  - 클라이언트 포트 3개 속성(`LoadPort`·`ResultPort`·`MailChangedPort`, `any`)과 `RegisterLoadPort/RegisterResultPort/RegisterMailChangedPort(any callback)`, `RunWhenWired`(포트 설치 전 호출은 `_T.pendingPortCalls`에 보관 후 설치 시 순서대로 재생), `RequestLoadThroughPort`, `DeliverResult` 추가.
  - `OnBeginPlay`·`RequestLoadCached`(miss)·`ScheduleLoadRetry` 타이머 → `RequestLoadThroughPort`. 캐시 hit·`Receive*Result` → `DeliverResult`. `NotifyGeneralMailChanged` → `MailChangedPort`.
  - `ObserveDispatchResult`를 Session에서 컴포넌트로 이동(디스패치 캐시 `_T` 상태 소유자가 컴포넌트). `OnEndPlay`에서 `pendingPortCalls` 비움.
  - `SendApplicationResult`의 즉시 정산(claimRequest) 블록 제거, 서버 `ReleaseRequestState()` 메서드 제거.
- `GameRequestBridgeExplorationLogic.mlua`: 즉시 정산 블록을 `ResolveImmediateAutoClaim(bridge, result)`로 옮겨 두 StartAuto RPC의 invoke 안에서 호출(시작 직후·응답 직전, 이전과 같은 순서·같은 요청 안). `claimRequest`는 이 두 RPC만 만든다(`FacilityJobApplicationLogic` 확인).
- `GameRequestBridgeSessionLogic.mlua`: `ObserveDispatchResult` 삭제(`RequestCachedDispatch`는 그대로 `_T`를 읽음).
- `GameRequestBridgeSupportLogic.mlua`: `ApplyResult` 끝의 Maker `RequestStartupSmokeAfterLoad` 호출 삭제(Support→Session 간선 제거).
- 신규 `GameRequestBridgeClientCompositionLogic.mlua`(ClientOnly `OnUpdate`): 로컬 플레이어 컴포넌트를 찾으면 한 번만 포트 3개를 꽂는다. `ResultPort` = `Support:ApplyResult` 후 `operation=="Load" and ok and IsMakerPlay()`이면 `Session:RequestStartupSmokeAfterLoad`(기존 트리거 조건과 동일). 로그 `DE-PH1 BRIDGE_PORTS_WIRED`. 초기 Load는 최대 1프레임 늦어질 수 있음(RPC 수 동일).
- `PlayerRequestBridgeBootstrapSupportLogic.Release`: `bridge:ReleaseRequestState()` → `_GameRequestBridgeSupportLogic:ReleaseRequestState(playerEntity)`(브리지 존재 시만, 동작 동일).
- `LeagueProjectionSupportLogic.DecodeRosterIds`: `_GameRequestBridgeSupportLogic:DecodeRequestJson` → `_RequestPayloadCodecLogic:DecodeRequestJson`(Support가 위임하던 대상, 동일). `SendLeagueTicketRechargeResult`의 `GetComponent("script.GameRequestBridgeComponent")`는 더 이상 순환이 아니고 PRESENTATION→BRIDGE는 역할표 허용이라 유지(값 전달로 바꾸면 운영자 Application이 브리지를 알게 되어 더 나빠짐).
- 감사: `role_dependencies.csv`에 `BRIDGE_COMPOSITION` 행, `class_roles.csv`에 새 클래스 등록, `ui_composition_ports.csv`에 `GameRequestBridgeComponent` Load/Result/MailChanged 3행. `lib/audit_ports.cjs`: 인스턴스 수신자(`bridge:Register<Key>Port(...)`, 키=Register와 Port 사이 이름) 인식, 서비스는 같은 키의 유일한 행으로 해석, 등록자 역할은 `*_COMPOSITION`. 래칫 테스트에 인스턴스 포트 사례 추가.
- 테스트: `ui/ui_entry_loading_regression.py`(bridge에 컴포넌트 metatable·포트 연결, `bridge:ObserveDispatchResult`), `storage/persistence_architecture_regression.py`(`_prepare_load_bridge`에 LoadPort 연결).
- `fixtures/dependency_cycle_baseline.json`은 `--write`로 조였다(S4 제거 상태).

**확인된 것.**
- 그래프: SCC 4→3(S1 74/271, S2 61/318, S3 30/102), MUTUAL 71→67, 683클래스. 래칫 6/6 통과(인스턴스 포트 사례 포함).
- 호스트 테스트: 수정한 두 파일과 `takeover_cancel`·`dimensional_invasion_review`·`consumable_use_catalog`·`dungeon_catalog_extension`·`login_hook_failure`·`review2_request_lifecycle`의 실패 목록이 HEAD 워크트리(`%TEMP%/de_cycle/headwt`, bc71c0f6)와 **테스트 ID까지 동일**(모두 기존 실패: `_UIPresentationBridgeSupportLogic` nil 등 이번 작업과 무관). `ui_entry_loading`의 디스패치 캐시 4사례는 수정 후 통과.

**Maker 빌드 문제와 원인(해결 중).** 첫 refresh에서 `GameRequestBridgeComponent.mlua`가 `[LEA-3015] CannotLoad ... Sequence contains no elements`로 로드 실패 → 이 타입을 쓰는 모든 브리지에서 `LEA 4002`·`LEA 1118` 193건. 클래스 수준 주석 위치 변경으로는 안 풀렸다. **원인: 포트 등록 메서드의 파라미터명 `handler`가 mlua 예약어**(msw-scripting §13). `callback`으로 바꿨다(3곳). **이 수정 후 refresh·build 확인은 사용자 중단으로 아직 하지 못했다.**

**남은 일(순서대로).**
1. `maker_clear_logs` → `maker_refresh_workspace` → normal 로그에 LEA-3015 없음, build Error 0 확인(기준 1,170건·Error 0 근처, 새 클래스로 수가 조금 달라질 수 있음). 여전히 실패하면 컴포넌트 추가분을 반씩 되돌려 원인 격리.
2. Play → normal 로그에서 `DE-PH1 BRIDGE_PORTS_WIRED`, `DE-PH1 LOCALE_OK`, `DE-PH1 CLIENT_RESULT operation=Load ok=true`, `DE-PH1 HOME_READY`, Maker smoke 실행 로그, Error 0 확인. `tests/maker/ui_navigate_regression_runtime.lua`를 client로 실행해 STEP 36줄이 `fixtures/dependency_cycle_navigate_P0.json`의 `baselineSet`과 같은지(정렬 비교), `DE-UI ROUTE_UNKNOWN`·`OWNER_INVARIANT_FAIL` 0. 가능하면 정비 화면(`RequestLoadCached` hit/miss)과 출정 화면(`RequestCachedDispatch` 캐시 hit/join 로그 `DE-OPT DISPATCH_*`) 진입 확인.
3. Maker 로그인 크레딧 창: server_main에서 `_DiagnosticLogLogic:ReportStorageMetrics()` → `fixtures/dependency_cycle_maker_login_credit_P0.json`과 그룹별 호출 수·크레딧 비교(Get 19/62cr, List 3/3cr, Set·Delete 0).
4. stop → 전체 감사(`node %TEMP%/de_cycle/run_audit.cjs %TEMP%/de_cycle/audit_p2.json` 후 `audit_p1.json`과 failures·warnings 차이 비교; 예상: DEPENDENCY_SCC 1·MUTUAL 4 제거, 새 `PORT_*`·`ROLE_DEPENDENCY` 실패 0) → `node tools/msw/probes/dependency_cycle_credit_gate.cjs P2` identical → 상태표 exact 재평가(`audit_release.cjs --check DEPENDENCY_SCC|MUTUAL_DEPENDENCY --subject ... --state <상태표>`: S4 SCC와 `GameRequestBridgeComponent<->GameRequestBridgeExplorationLogic/SessionLogic/SupportLogic`, `GameRequestBridgeSessionLogic<->GameRequestBridgeSupportLogic`).
5. Architecture Guide 갱신: §4 허용표에 `BRIDGE_COMPOSITION` 행, §4.1 포트 서술에 브리지 포트(컴포넌트=맨 아래 채널, 조립 지점 `GameRequestBridgeClientCompositionLogic`) 추가. "서버 요청과 경제 보안 경계" 절 등에서 `ReleaseRequestState`/`ObserveDispatchResult`/즉시 정산 위치 서술을 Grep해 맞춘다. 이 절에 결과를 이어 적는다.
6. 커밋: 위 파일만 경로 지정 스테이징(공유 문서는 `%TEMP%/de_cycle/span_spec.cjs`+`stage_own.cjs`로 자기 hunk만), `git diff --cached --stat` 확인, 메시지 예 `refactor: 요청 브리지 컴포넌트를 최하위 채널로 두고 조립 지점 포트로 역전 (순환 해소 P2)`.
7. 정리: `git worktree remove --force %TEMP%/de_cycle/headwt`.

**P3 이후(미착수).** P3 UI 셸 역전: `UIScreenCoordinatorLogic`을 `UI_COMPOSITION`으로 `class_roles.csv` 배정하고 `UIScreenHistoryStateLogic:105`의 `RouteImmediate` 역참조 제거를 같은 변경에서 한다(P0 ⑥ 참고). 이어서 P4(화면별)·P5(도메인)·P6(C1 대응표 먼저)·P7.

**작업 도구 위치(시스템 임시 폴더 `%TEMP%/de_cycle/`, 재생성 가능).** `graph.cjs`(`--summary`, `--scc-containing <클래스>`), `run_audit.cjs <out.json>`, `stage_own.cjs <spec>`(HEAD+자기 편집만 스테이징), `span_spec.cjs <spans.json>`, `audit_p0_final.json`·`audit_p1.json`(비교 기준). 병행 세션이 `tests/README.md`·`test_catalog.json`·`probes/README.md`·`Architecture_Guide.md` 등을 동시에 고치므로 이 파일들은 반드시 자기 hunk만 스테이징한다. Maker 로그는 매우 커서 개수 세기·추출은 msw 서브에이전트로 한다.

#### 9.3.1 P2 재개 세션 기록 (2026-09-27 21:41~ KST)

- 착수 시 `git status`: 이 계획의 P2 파일 외에 병행 세션 변경이 늘었다 — `Docs/Architecture_Audit_Report.md`, `Docs/Hardcode_Tuning_Exceptions.md`, `Docs/Operations/Release_Runbook.md`, `Docs/Architecture_Guide.md`(592행 부근 hunk), `tools/msw/inventory/hardcode_inventory.cjs`, `tools/msw/lib/audit_release_select.cjs`, `tools/msw/tests/{README.md,test_catalog.json}`, `tools/msw/probes/README.md`, `tools/msw/tests/tooling/incremental_release_audit_execution.test.cjs`, 미추적 `Docs/plan/DungeonExplorers_Hardcode_Tuning_Cleanup_Plan_20260927.md`·`User_Simulator_EV_Handoff_20260927.md`·`tools/msw/fixtures/tuning_candidate_ledger.json`·`tools/msw/lib/retained_number_patterns.cjs`·`tools/msw/probes/tuning_candidate_ledger.cjs`·`tools/msw/tests/tooling/retained_number_patterns.test.cjs`. 전부 커밋 제외 대상이다(P2 커밋은 아래 "P2 파일"만).
- **Maker 빌드 재확인(`handler`→`callback` 수정 후).** refresh 뒤 build 1,364건 중 Error는 여전히 `LEA-4002`(브리지 Logic 25개가 `GameRequestBridgeComponent` 파라미터 타입을 못 찾음)와 `LEA-1118`(조립 지점 `OnUpdate`) — 즉 컴포넌트 로드 실패가 남아 있다. 이번 refresh의 normal 로그에는 LEA-3015 문구가 다시 찍히지 않았다(파일 변경이 없어 재변환이 없었던 것으로 보인다. 확인하지 못함). mLua LSP `diagnose`는 이 파일에 Error 0(Info 7건, 기존 동적 조회)이다. 따라서 "예약어 `handler`"는 원인이 아니었거나 유일한 원인이 아니었다.
- 원인 격리 1차(적용, 미검증): 새 코드에서 기존 코드에 없던 형태만 걷어냈다 — ① `ObserveDispatchResult` 여러 줄 파라미터 선언을 한 줄로 ② 속성 값을 바로 호출하던 `self.LoadPort(...)`/`self.ResultPort(...)`/`self.MailChangedPort(...)`를 지역 변수에 받은 뒤 호출(P1에서 검증된 `UIPaginationItem`과 같은 형태) ③ 파라미터·루프 변수명 `call`→`portCall`/`pendingCall`. 수정 전 원본은 `%TEMP%/de_cycle/GameRequestBridgeComponent.p2_full.mlua`.
- **Maker 사용 충돌.** 21:43 refresh 직후부터 병행 세션(DB SET Stage3 검증, `S3N ...` 로그, `MakerScript` 호출)이 Maker Play를 점유하고 있어 refresh가 거부된다(`Workspace refresh is disabled during Play Test`). 착수 직후 이 세션이 Play를 한 번 stop하고 normal 로그를 두 번 비웠는데, 그 Play가 병행 세션 것이었을 수 있다. 이후로는 Play를 건드리지 않고 edit 모드로 돌아오기를 기다린다. **주의: 현재 작업트리의 P2 컴포넌트는 Maker 로드에 실패하므로, 병행 세션이 refresh하면 브리지 RPC 계층 전체가 로드되지 않은 상태로 시험하게 된다.**
- 호스트 검증(이번 세션, 완료): 전체 감사 `audit_p2.json` vs `audit_p1.json` — failures 제거 5(S4 SCC 1·MUTUAL 4)·추가 0, warnings 제거 2(보조 MUTUAL)·추가 0. 683클래스·간선 4,046, SCC 3(74/61/30), MUTUAL 67, 보조 SCC 3(173/61/30)·보조 MUTUAL 87. `dependency_cycle_credit_gate.cjs P2` identical(Get 133/Set 8,587/Delete 188/ListSorted 3/List 1). 래칫 6/6. 상태표 exact 재평가 5건(S4 SCC + MUTUAL 4쌍) 모두 `PASS_NEW`.
- 문서(이번 세션): Architecture Guide 역할표에 `BRIDGE_COMPOSITION` 행, §4.1 포트 절에 인스턴스 포트 규칙과 요청 브리지 구조, 시작 검사·로그아웃 정리 서술 2곳. GDD 부록 17(2곳)·18(2곳)의 같은 서술. `audit_release_rules.cjs` `classBudgets`에 `UI_COMPOSITION`·`BRIDGE_COMPOSITION` = UISHELL과 같은 250줄/20메서드(조립 지점 역할이 예산 회피 수단이 되지 않게 조이는 방향).
- 남은 일: 위 §9.3 "남은 일" 1~3(Maker refresh→build Error 0→Play→Navigate 회귀→로그인 크레딧 창) → 전체 감사 재실행(예산 추가 반영) → 커밋. 1차 격리로 안 풀리면 추가분을 반씩 되돌려 격리한다.


#### 9.3.2 P2 Maker 원인 격리 결과 + P3 착수 (2026-09-27 23:00~2026-09-28 00:20, 미커밋, 사용자 중단)

- **P2 Maker 빌드 실패의 원인은 코드가 아니라 Maker 세션의 오래된 타입 등록으로 보인다(확정 아님).** 격리 순서: ① 1차 격리 수정(여러 줄 시그니처·속성 직접 호출·`call` 변수명 제거) 후 refresh → 여전히 `LEA-4002` 209 + `LEA-1118` 1(브리지 Logic들이 `GameRequestBridgeComponent` 타입을 못 찾음), normal 로그에 LEA-3015 없음. ② 컴포넌트만 HEAD 원문으로 되돌림 → `LEA-4002` 122 + `LEA-1103` 8 + `LEA-1118` 1. ③ 네트워킹 P2 파일 전부 HEAD 원문(`git diff --ignore-cr-at-eol` 차이 0) + 조립 지점 임시 제거 → **여전히 `LEA-1103` 24건(인자 `GameRequestBridgeComponent, GameRequestBridgeComponent`, 같은 이름 두 타입의 불일치)**. P1 커밋 시점 같은 소스는 Error 0이었으므로, 첫 refresh의 LEA-3015 이후 Maker 프로세스가 이 컴포넌트 타입을 이중으로 들고 있는 상태로 판단한다. **Maker 재시작 후 재측정이 필요하다.** P2 파일은 작업본으로 복원했고(`%TEMP%/de_cycle/p2_work/`에 사본), 복원 상태로 refresh 해 두었다.
- **P3 코드 변경(작업트리, 미검증·미커밋).** 셸 서비스가 화면·FIXTURE·조립 지점을 모르게 포트로 역전:
  - `UIScreenDismissLogic`: `RegisterDismissPort(key, cb)` + `RunBoolPort`. 키 `back.*`/`back.<screen>`/`fallback.<screen>`/`busy.<screen>`/`special.<action>`/`home.<screen>`.
  - `UIScreenHistoryStateLogic`: 화면별 capture/open/apply 본문을 제거하고 `RegisterHistoryPort(screen, adapter)` 레지스트리만 남김. `OpenVisit`→`PlanVisitOpen`(재오픈할 `{action,payload,after}` 반환). `UIScreenHistoryLogic:RestoreRoute`→`BeginRestoreRoute`/`EndRestoreRoute`, 조립 지점의 `RESTORE_L_HISTORY` 핸들러가 pcall 안에서 `RouteImmediate`를 실행(기존 `HISTORY_OPEN_FAILED` 처리 동일). **`UIScreenHistoryStateLogic→UIScreenCoordinatorLogic` 간선 제거.**
  - 어댑터 본문은 조립 지점 부품 `UIScreenHistoryExpeditionAdaptersLogic`(DUNGEON_EXPEDITION·MANAGEMENT·MEMBER_DETAIL·APPEARANCE·SQUAD)·`UIScreenHistoryHubAdaptersLogic`(PRODUCT_HOME·SHOP·TRANSFER_MARKET·LEAGUE_ENTRY·LIFECYCLE·LEAGUE 정산 2·OPERATIONS_ADMIN)로 옮김(원문 로직 그대로, `self:Copy`→`_UIScreenHistoryStateLogic:Copy`).
  - `UITransitionLogic`: 조립 지점 직접 호출 5곳 → `RegisterRoutePort("dispatch"|"known")`(조립 지점이 등록). 대기 조건 `waitDispatch`/`waitAdmin` → `fadeGate.<screen>` 포트({begin,pending,readyLog}), 진단 관찰 2곳 → `routeObserved` 포트.
  - `UILargeScreenLayoutLogic`(`prepare.MEMBER_DETAIL`), `UISafeContentLayoutLogic`·`IllustratedLoadingLogic`(`dispatchMemberRecycler`, `presentationSnapshotJson`), `UIScreenKeyboardRouterLogic`(`DIALOG`, `OPERATOR_COMMAND`) 포트화.
  - 새 부품 `UIScreenShellPortsLogic`: 위 포트 등록 + 부팅 완전성 검사 `VerifyComplete`(`DE-UI COMPOSITION_COMPLETE` / 실패 시 `log_error DE-UI COMPOSITION_INCOMPLETE`).
  - 역할: `UIScreenCoordinatorLogic`·`UIScreenRouteLogic`(루트의 라우트 표를 채우는 부품, 루트만 호출) + 새 부품 3개 = `UI_COMPOSITION`. 역할 행에 `UI_COMPOSITION` 자기 자신 허용 추가("조립 지점 역할 밖의 어떤 역할도 부를 수 없음", 부품은 루트를 부르지 않음). **계획서와 다른 점:** 조립 지점 역할을 루트 1개가 아니라 루트+부품으로 둠. 이유: 어댑터·포트 본문을 루트에 합치면 루트가 ~650줄 God object가 되어 §2.2 금지에 걸린다. 원칙(아래는 위를 모름, 조립 지점 한 곳에서 순서대로 등록, 누구도 루트를 부르지 않음)은 같다. `audit_release_rules.cjs`에 두 조립 역할 예산 250/20 추가.
  - `ui_composition_ports.csv` 43행, 래칫 테스트: SCC **개수** 상한 대신 클래스·내부 간선 상한 + 영역별 조각 합계 상한(분할은 진전), P3 정적 검사 1건 추가(포트·라우트 화면 전부 등록됨, UISHELL→UI/FIXTURE/UI_COMPOSITION 간선 0). 테스트 2건 갱신(`support_inbox_return`, `loading_resolution`).
- **P3 호스트 확인(작업트리 기준).** 강한 그래프 686클래스: SCC 7 = S2 61/318, S3 30/102, S1 조각 35/103·12/34·4/11·3/6·3/5(S1 내부 간선 271→159), MUTUAL 61. 셸 서비스 7개 + UITransition·KeyboardRouter 모두 UI/FIXTURE/조립 지점 참조 0, 조립 지점 유입 간선 0. 전체 감사 vs `audit_p2.json`: 실패 제거 21(MUTUAL 6·SCC 1·ROLE_DEPENDENCY 5(FIXTURE)·METHOD_LINE 2·CLASS_LINE 7), 추가는 S1 조각 SCC 5건과 이미 실패 중인 CLASS_LINE_BUDGET 수치 변경(Illustrated 465→482, UILarge 446→454, Coordinator 348→365(역할명 변경), Dismiss 282→285, UITransition 439→456, RequestPopup 83→82)뿐. `PlayerRunStateComponent` 1071→1079는 병행 세션 변경. 보조 MUTUAL 87→88(`UIScreenCoordinatorLogic<->UITransitionLogic`, 루트가 등록·전이 셸이 포트로 루트 호출 — 포트 가시화의 의도된 결과, P0 91 이하). 래칫 7/7. HEAD 워크트리 대비 관련 pytest 33개 파일 신규 실패 0.
- **LSP diagnose:** 새/수정 파일 대부분 clean. `UIScreenKeyboardRouterLogic` `KeyboardKey type is unavailable`은 HEAD에도 있는 기존 진단. **`UIScreenCoordinatorLogic` 26·180행 `'UIScreenCoordinatorLogic' type is unavailable` 2건은 HEAD에는 없다(HEAD clean) — 역할 변경과 무관한 LSP 쪽 원인일 가능성이 있으나 미확인. 다음 세션 첫 작업으로 원인 확인(파라미터 `UIScreenCoordinatorLogic coordinator`를 쓰는 두 메서드).** 같은 시점 Maker refresh 빌드에서 UI 셸·조립 지점 파일 Error는 0이었다(Error는 전부 브리지 타입 건).
- **재개 순서:** (1) 사용자에게 Maker 재시작 요청 → refresh → build Error 0 확인(브리지·UI 모두). (2) Coordinator LSP 2건 원인 확인·해소. (3) Play → `DE-PH1 BRIDGE_PORTS_WIRED`·`DE-UI COMPOSITION_COMPLETE`·`HOME_READY`, Navigate 회귀 36단계를 `dependency_cycle_navigate_P0.json` `baselineSet`과 대조, 로그인 크레딧 창 비교. (4) P2 커밋(P2 파일만) → P3 커밋(P3 파일만). 공유 문서 `Architecture_Guide.md`는 자기 hunk만. 병행 세션이 Maker Play를 쓰는 동안에는 stop/clear_logs 하지 않는다.


#### 9.3.3 Maker 재시작 후 (2026-09-28 00:30~)

- 사용자 Maker 재시작 → refresh: **build Error 0**(1,053건, Warning 40). §9.3.2의 LEA-1103/4002는 Maker 프로세스의 이중 타입 등록이었다(코드 원인 아님, 확정).
- 코디네이터 LSP 2건 원인: `return (coordinator.ActionHandlers or {})[action] ~= nil`(괄호식 인덱싱)이 mLua 파서를 혼동시켜 파일 전체의 자기 타입을 잃게 했다. 지역 변수로 바꿔 LSP clean. (변경 전 원본 `%TEMP%/de_cycle/coord_p3.mlua`)
- Play 1회: `DE-UI COORDINATOR_READY routes=56`, `DE-UI COMPOSITION_COMPLETE routes=56 portScreens=17`, `DE-PH1 BRIDGE_PORTS_WIRED`, `DE-PH1 LOCALE_OK`. `ROUTE_UNKNOWN`·`COMPOSITION_INCOMPLETE`·`OWNER_INVARIANT_FAIL`·`TRANSITION_ROUTE_FAILED`·`HISTORY_OPEN_FAILED`·`SCREEN_LIFECYCLE_MISSING` 0. 클라이언트 점검 `CHK2 ports load=true result=true mail=true lastOp=Load ... seq=1 pending=0` — Load 포트→서버 `RequestLoad`→`ReceiveVersionedResult`→`DeliverResult`→Result 포트→`ApplyResult`(`DE-PH1 CLIENT_RESULT operation=Load`) 경로가 실제로 돈다.
- **막힘: 로그인 Load 실패는 병행 세션 데이터 변경 때문.** `OperationalFlagData.csv`에서 `EPHEMERAL_EXPLORATION_WRITER` 행이 삭제된 상태(작업트리, 병행 세션 소유)라 readiness `ROW_COUNT_NOT_EXACT` → `LOAD_FAILED reason=CATALOG_NOT_READY` ×3 → `LOAD_TERMINAL` → `CLIENT_RESULT ok=false code=DATA_RULE_INVALID`. 이 파일은 되돌리지 않는다. 이 상태로는 `HOME_READY`·시작 검사·Navigate 회귀(P0 기준은 로드 성공 상태)·로그인 크레딧 창을 비교할 수 없다. 병행 세션이 데이터를 정리한 뒤 재측정한다.


#### 9.3.4 보류 결정 (2026-09-28 01:43, 사용자 지시)

- P2·P3의 **로드 의존 Maker 검증은 나중으로 미룬다**: `HOME_READY`·Maker 시작 검사, Navigate 회귀 36단계(`dependency_cycle_navigate_P0.json` 대조), 로그인 크레딧 창 비교. 재개 조건: 병행 세션이 `OperationalFlagData.csv`(`EPHEMERAL_EXPLORATION_WRITER` 행)와 readiness 행 개수 기대값을 정리해 로그인 Load가 성공할 것.
- 재개 시 할 일: refresh → build Error 0 → Play → `CLIENT_RESULT operation=Load ok=true`·`HOME_READY` → client에서 `tests/maker/ui_navigate_regression_runtime.lua` → STEP 다중집합을 `baselineSet`과 비교 → server_main `_DiagnosticLogLogic:ReportStorageMetrics()` → `dependency_cycle_maker_login_credit_P0.json`과 비교.
- 그 전까지 이미 확인된 것: build Error 0, LSP clean(기존 `KeyboardKey` 진단 제외), 부팅 로그(`COMPOSITION_COMPLETE`·`BRIDGE_PORTS_WIRED`), 포트 경유 Load 왕복, 호스트 크레딧 게이트 P2 identical, 전체 감사 신규 실패 종류 0, 래칫 7/7, 관련 pytest 신규 실패 0.


#### 9.3.5 P2·P3 커밋 (2026-09-28, 사용자 승인: 로드 의존 Maker 검증은 보류한 채 커밋)

- **P2 커밋 `4846fe42`**, **P3 커밋 `9cd53250`.** 각 커밋은 인덱스에 단계별 버전을 따로 올려 만들었다(P2 커밋 시점에는 P3 편집 제외). 각 커밋 트리를 임시 폴더로 내보내 래칫 테스트를 돌렸다: P2 트리 6/6, P3 트리 7/7. 래칫 fixture도 각 트리에서 생성했다.
- 제외한 병행 변경: `OperationalFlagData.csv`, `UIScreenDismissCatalogLogic.mlua`, `audit_release_select.cjs`, `test_catalog.json`, Architecture Guide 592행 부근 hunk 등.
- 작업트리의 `fixtures/dependency_cycle_baseline.json`은 병행 변경이 섞인 상태로 생성한 것이라 커밋본과 다르다(커밋본이 기준). 다음 단계 시작 시 `--write`로 다시 맞춘다.
- 남은 보류: §9.3.4(로그인 Load 복구 후 P2·P3 Navigate 회귀·로그인 크레딧 창). **다음 단계: P4 화면별 부품 계약(본부부터).**


### 9.4 P4 화면별 부품 계약 — 진행 중

- **순서 변경(이유).** 계획서 순서는 본부→정비→출정→수동 탐험→시설→운영자였으나, 2026-09-28 01:50 기준 병행 세션이 본부(`HeadquartersUILogic`·`HeadquartersLifecycleSupportLogic`·`HeadquartersExplorationEntryLogic`)·수동 탐험 표현(`ExpeditionPresentationUILogic`·`ExpeditionPresentationSupportLogic`·`LiveAutoExplorationUILogic`)과 저장·리그 파일 25개를 수정 중이다. 충돌을 피해 **겹치지 않는 시설 → 출정 → 운영자 → 정비**를 먼저 하고, 본부·수동 탐험은 병행 작업 종료 후 한다(사용자 승인 (가)).
- **병행 변경으로 생긴 새 순환(보고).** 작업트리에서 `PlayerSaveCoordinatorComponent→LeagueApplicationLogic/LeagueApplicationSupportLogic` 등이 추가되어 S3(30)가 브리지·리그·Endgame과 합쳐진 36클래스 SCC가 됐다(커밋 트리에는 없음). 이 계획의 커밋 트리 래칫은 통과하지만 작업트리 래칫은 실패한다.
- **시설 — 완료, 커밋 `80aad692`.** 부품 2개가 본체를 모르게 컨텍스트 주입(`Install`) + 순수 라벨을 정책 클래스로. 시설 SCC 3/5 소멸, MUTUAL 61→59(커밋 트리). LSP clean, 관련 pytest 신규 실패 0, 래칫 7/7. **보류:** Maker refresh·빌드와 `OPEN_LIFECYCLE`/`OPEN_SCOUT` Navigate 실측(병행 세션 Maker Play 점유 + 로그인 Load 실패).

- **출정 — 작업트리에 미완 편집 있음(미커밋, 2026-09-28 05:42 사용자 중단).** 서브에이전트가 `ExpeditionDispatchUILogic`(+38/-)·`ExpeditionDispatchLifecycleSupportLogic`(450줄 변경)·`ExpeditionDispatchRosterViewSupportLogic`(177줄 변경)를 수정하다 중단됨. 중단 시점 확인: 출정 SCC 없음(`graph.cjs --scc-containing` undefined), LSP 3파일 clean. **미확인:** self-injection 0, 메서드 줄 예산, 관련 pytest HEAD 대비, 동작 동일성 검토. 재개 시 이 4가지를 먼저 확인하고, 문제가 크면 세 파일을 HEAD로 되돌리고(이 세션 소유 편집이라 가능) 다시 한다.

- **작업 방식 변경(2026-09-28 05:45 사용자 지시).** Maker 조작(refresh·play·Navigate·크레딧 창)과 pytest는 마지막에 일괄 실행한다. 단위마다 정적 게이트(`%TEMP%/de_cycle/static_gate.cjs`: SCC·self-injection·메서드 줄 예산 vs HEAD)·LSP·코드 리뷰(별도 서브에이전트)만 하고 커밋한다. 커밋은 병행 세션이 인덱스에 올린 항목을 건드리지 않도록 비공개 인덱스로 만든다(`%TEMP%/de_cycle/commit_unit.cjs`, 커밋 트리에서 래칫 fixture 생성·래칫 7/7 확인 후 커밋).
- **출정 — 커밋 `4a03f4cc`.** 1차안(서브에이전트)은 본체를 `context.view`로 넣고 이름 디스패치(`view[name]`)를 써서 반려·폐기했다. 재작성: 본체가 리터럴 키 getter/setter·고정 핸들·명령 콜백만 담은 컨텍스트를 두 부품에 Install, RosterView의 Lifecycle 역호출은 콜백으로. 리뷰 결함 없음. 출정 SCC 3/6 소멸.
- **운영자 — 커밋 `e7da6e87`.** Admin→Workspace→PlayerManagement→ViewSupport 한 방향. 운영자 SCC 4/11 소멸. 리뷰 결함 없음.
- **정비 1차 — 커밋 `cb092939`.** 승급 성격 팝업의 대원 상세 직접 호출 제거(문구 표를 하위 Support로). 정비 SCC 12/34 → 11/32. 남은 32간선은 부품 3개(ActionController·Interaction·Lifecycle)와 레이아웃·창고·대원 상세가 본체 필드를 대량으로 읽는 구조라 컨텍스트 주입 대공사가 필요하다(본체 1233줄로 예산 초과 상태).
- 병행 세션이 `c29c9abe feat(storage): 탐험 저장 신형 단일화·이어하기 제거`를 커밋했다(P6 대상 영역 변경, S3 30/102 → 30/99, DataStorage 호출 지점 91 → 92). P6 착수 시 C1 대응표를 이 커밋 기준으로 다시 만든다.
- 현재 커밋 트리 SCC: S2 61/318, S3 30/99, S1 조각 25/79(수동 탐험·배치 전투)·11/32(정비)·10/21(본부), MUTUAL 48.


#### 9.4.1 2026-09-28 07:59~11:12 진행 기록 (사용자 지시: 보고 없이 코드 작업, 테스트·Maker는 마지막에 승인 후)

- **커밋.** 본부 `aa46618c`(본부 SCC 10/21 소멸, StrategyPlanSelection 인코더는 화면 타입 대신 selection·변이 난이도 값), 보정 `af8e1b21`(출정·본부 부품의 `any contextIn`+지역 재바인딩 → `table` 파라미터, `UIScreenCoordinatorLogic` OPEN_RUN_HISTORY의 `OpenHistory("default")` 호출부), 정비 2차 `08eb4e9f`(정비 SCC 11/32 → 6/16).
- **발견·교정한 우회 패턴.** 서브에이전트 산출물에 `method X(any contextIn) local context = contextIn` 형태가 75곳 생겼었다. `any` 규정 §4상 자기 주입 게이트를 회피하는 모양이라, 값이 실제 table(컨텍스트·`_T`·핸들러 표)인 파라미터를 `table`로 선언해 바로잡았다(`%TEMP%/de_cycle/retype_tables.cjs`). 검사 도구 `%TEMP%/de_cycle/rebind_scan.cjs [rev]`(P0 대비 파일별 증가 확인), `rebind_list.cjs <files>`. **any→table 변경의 Maker 빌드 에러 델타 실측(any 규정 §3)은 최종 검증 때 한다.**
- **정비 레이아웃 3차 — 작업트리에 미완 편집(미커밋·미리뷰, 11:12 사용자 중단).** 대상 edge 8개(CharacterAppearanceSelection→CharacterDetail, CharacterDetail→AppearanceLayout/DetailLayout, 레이아웃 3개→정비 본체, Instructor→Detail, Appearance→Detail). 중단 시점 상태: 파일 `ExpeditionMaintenanceUILogic`(+15)·`MaintenanceDetailLayoutLogic`(181줄 변경)·`MaintenanceInstructorLayoutLogic`(116)·`MaintenanceAppearanceLayoutLogic`(56)·`CharacterDetailUILogic`(200)·`CharacterAppearanceSelectionSupportLogic`(337)·`UIScreenHistoryExpeditionAdaptersLogic`(2) 수정. 정적 확인: 정비 SCC 없음(`scc=undefined`), self-injection 0, any 재바인딩 0, 메서드 줄 예산 증가 0. **미확인:** LSP, 컨텍스트 키 누락 검사, 코드 리뷰, 테스트 갱신(`tools/msw/tests/ui/skill_retirement_regression.py` 변경은 병행 세션 것으로 보임 — 확인 필요). 재개 시: LSP → 키 누락 검사 → 리뷰(서브에이전트 maint_layouts_review 프롬프트) → 테스트 갱신 → `commit_unit.cjs`로 커밋.
- **남은 순환(커밋 트리, 08eb4e9f 기준):** S2 61/318(탐험·전투 도메인), S3 30/99(저장), S1 25/79(수동 탐험·배치 전투 표현), 정비 6/16(위 작업트리 편집으로 해소 예정). MUTUAL 37.
- **병행 세션 주의.** 병행 세션이 Combat·Exploration 도메인·Settlement·Skill·Data·Shared/Presentation과 `ExpeditionDispatchRosterViewSupportLogic`(툴팁)을 수정 중이다. P5(S2)는 이 파일들과 겹친다. 병행 세션이 공유 인덱스에 파일을 올려 두는 경우가 있어 커밋은 반드시 `%TEMP%/de_cycle/commit_unit.cjs`(비공개 인덱스)로 한다.
- **다음 순서:** 정비 레이아웃 마무리·커밋 → 수동 탐험·배치 전투(S1 25/79) → P5 → P6(C1 대응표를 최신 HEAD 기준으로 새로 작성) → P7 → (사용자 승인 후) pytest·Maker 일괄 검증.


#### 9.4.2 2026-09-28 11:20~20:58 진행 기록

- **커밋.** 정비 3차 `63fe3692`(정비 SCC 소멸), 표현 A `a8cac599`(기지 표현·배치 전투 표현이 `ExpeditionPresentationUILogic`을 모름; 병행 세션의 보스 HUD 편집·주석 마커 변경은 커밋에서 제외).
- **수동 탐험(표현 B) — 작업트리, 미커밋.** 서브에이전트 4단계(B1 구현·리뷰, B2 구현·리뷰) 후, 부품들이 화면 본체를 `RegisterView(string, any view)`로 받아 계속 읽는 **타입 은닉**을 발견(RequestPoll 441곳, EventPresentation 94곳, CombatOutcome `context.GetView()`). 추가 서브에이전트가 명시 클로저 컨텍스트로 교체했고 리뷰는 결함 없음으로 보고. 작업트리 기준 순환: **S1 소멸**, 남은 SCC는 S2 61/318·S3 30/99, MUTUAL 17.
- **남은 은닉 부채(이 계획 이전부터 존재, 미해결).** `ManualExplorationMapGraphPresenterLogic`·`ManualExplorationViewRegistryLogic`의 `any view` 레지스트리를 `HiddenBossAltarPresenter`·`MiniGameTiming`·`NodeFunctionChoicePresenter`·`RewardSummaryHandoff/UI`가 읽는다(병행 세션 소유 파일 포함). P7에서 목록화한다.
- **운영 문제.** 서브에이전트 1회 실행이 매우 오래 걸렸다(사용자 보고: 한 서브에이전트가 약 9시간). 이후로는 작은 단위로만 실행한다.
- **재개 지점.** 수동 탐험 작업트리 18파일(RootDesk/MyDesk/Exploration/UI·Presentation·Auto/UI·Testing + 테스트 7개)을 정적 게이트·재바인딩 검사·LSP로 한 번 더 확인하고 병행 세션 편집을 제외해 커밋 → P5 → P6 → P7.

#### 9.4.3 2026-09-28 21:00~2026-09-29 02:45 진행 기록 (서브에이전트 없이 직접 작업)

- **P4 마무리 커밋.** 표현 B `9fb6a92d`(수동 탐험 부품 명시 클로저 컨텍스트, MiniGameTiming 설치형 컨텍스트), 표현 C `845f1cbe`(PartyStatusHud 이동력 문구 포트). S1 소멸(커밋 트리).
- **P5 도메인(S2) — 완료, 커밋 `a909e46e`·`f1e58082`.**
  - `a909e46e` 값 반환·순수화: RulesSupport 보급 감소는 `supplyAfter` 반환 → `ExplorationResourceDeltaDomainLogic.ApplyThemeActionResult`가 적용, `SharedBossCombatPolicyLogic`은 `cellResolver` 값만 받음, 클라이언트 탐험 투영 3메서드를 `PlayerRunStateClientProjectionSupportLogic`으로 이동, 제단 목표는 값 반환·`AutoExplorationDecisionLogic.ChooseAltarGoal`이 적용, Ledger·Cargo의 제단 소진·열쇠 판정 직접 읽기, 공유 보스 시계의 게이지 동결 판정을 `ManualExplorationPartyDomainLogic.IsGaugeFrozen`으로. S2 35/158 → 33/146.
  - `f1e58082` 조립 지점: 던전 틱 → 보스 출현 → 전투 → 던전 시계 재귀는 값 반환 시 실행 순서가 바뀌므로 포트 5개를 신규 `ExplorationDomainCompositionLogic`(역할 `EXPLORATION_COMPOSITION`)이 꽂는다. 포트 목록·역할표·Architecture Guide 갱신, 테스트 하네스가 같은 설치 메서드로 배선. **S2 소멸**, MUTUAL 8.
  - **발견(보고 대상).** 기존 `SharedBossClockSupportLogic`은 `_ManualExplorationLogic:IsGaugeFrozen(party)`를 불렀으나 이 메서드는 `ManualExplorationLogic`에 없다(런타임 nil 호출 위험). 권위 판정 `ManualExplorationPartyDomainLogic:IsGaugeFrozen(run, party)`로 바꿨다.
  - **남은 확인(최종 검증 때).** 신규 `ExplorationDomainCompositionLogic.mlua`의 `.codeblock`은 Maker refresh로 생성해야 한다(감사 `MLUA_CODEBLOCK_PAIR` 1건). 전투·리플레이 결정성 fingerprint, pytest(ApplyThemeAction·투영·제단·포트 관련 테스트 갱신분).
- **현재 작업트리 SCC:** S3 30/99만 남음. 다음: P6 C1 대응표 작성 → C4 → C5 → C1 → C3 → C2.- **P6 C4 — 커밋 `632fd78a` (03:24).** 스냅샷 캐시 비교·저장을 `PlayerDBManagerComponent`가 소유, 프로젝터는 Entity 기준 캐시 키·JSON만 만든다. 원정대 헤더는 프로젝터가 PlayerCore에서 직접 읽음. MUTUAL 8 → 7, S3 30/99 유지.
- **P6 범위 재평가(03:30, 보고 대상).** 계획서 C1(애그리거트 6곳→조정자)·C2(조정자→Application 2곳)·C3(DBManager→계정 초기화·이관 2곳) 10개 간선을 모두 끊어도 `%TEMP%/de_cycle/sim.cjs` 시뮬레이션상 **19/49 SCC가 남는다.** 남는 원인은 계획서 C1~C5 목록 밖이다:
  - 컴포넌트↔Support 타입 핸들 상호 참조: `PendingJobSupportLogic` 20개 메서드가 `PendingJobComponent pendingJobs`를, `PlayerRunStateSupportLogic` 10개 메서드가 `PlayerRunStateComponent runState`를 받음
  - `PlayerDBManagerComponent`↔`PlayerSaveCoordinatorComponent`(DBManager가 조정자를 14곳에서 호출), `PersistenceUnitOfWorkLogic`↔조정자
  - `PlayerResourceComponent`→`PendingJobComponent`/`PlayerRunStateComponent`(원장 pin 집합), `ResourceLedgerSupportLogic`↔인벤토리·재화 컴포넌트, 상거래 facade 사슬
  - 이 영역은 크레딧 위험 최대이며 §4.3 게이트(크레딧 프로브·Maker 실측) 없이 진행하면 정지 조건 1을 감지하지 못한다. 사용자 결정·검증 승인을 받고 진행한다.
#### 9.4.4 2026-09-29 05:10~07:50 P6(S3) 진행 기록 (사용자 지시: A안, 크레딧 거의 불변, 빠른 실측 병행)

- **빠른 크레딧 게이트.** `dependency_cycle_credit_gate.cjs`(full flow)는 P5 이전 커밋 `7357479c`에서도 `first login left unsaved domains`로 실패(병행 세션 영역, 로그인 후 Quest/Achievement/Outbox dirty). 대신 `credit_connected_bootstrap_probe`(첫 로그인·콜드 로그인·퇴장 등, 약 80초)의 FunctionGroup 합계·페이즈별 수치를 단위마다 비교했다(`%TEMP%/de_cycle/credit_fast.py`·`credit_diff.cjs`). 탐험 호스트 프로브는 `c29c9abe` 이후 폐기 상태.
- **커밋 `023f2f3c`** 영속 포트 허브(`PersistenceHooksLogic`/`PersistenceCompositionLogic`), 원장 pin 값 전달, 리플레이 확인 이동, 원장 misfiled 보고 도메인 이동, INVASION_NEXT 운영자 이동. S3 30/99 → 5/9+2/2+2/2. 크레딧 차이 0. **커밋 메시지 한글이 깨짐(인코딩)** — amend 금지 규칙으로 그대로 둠, 사용자 확인 필요.
- **커밋 `8fb9268a`** DBManager·UoW·ReplayPersistence의 조정자 접근 포트 12개, `PlayerRunStateSupportLogic` 명시 핸들. S3 → 2/2(PendingJob 쌍), MUTUAL 1. 크레딧 차이 0. 관련 테스트 12파일 새 실패 0(기존 실패 29건은 `7357479c`에서도 동일).
- **커밋 `f1b9a79f`** P4 `a8cac599`에서 놓친 `SkillShowcaseUILogic` 호출 7곳 수정(Maker 빌드 LEA 1102/1103의 원인). **커밋 `404322dc`** Architecture Guide 역할표.
- **남은 순환:** `PendingJobComponent`↔`PendingJobSupportLogic`(Support 20개 메서드가 컴포넌트 타입과 `_T` 휘발 상태를 직접 다루고 외부 호출 15곳이 컴포넌트를 넘김). 병행 세션이 이 파일을 편집 중이라 보류.

#### 9.4.5 2026-09-29 09:10~10:50 마지막 순환 해소·P7 (사용자 지시: 남은 작업 전부, 병행 세션 종료)

- **커밋 `42d043cb`** `PendingJobSupportLogic` 20개 메서드가 `table pendingJobs`(= `PendingJobComponent:BuildSupportHandle()`, `_T` 참조 공유)를 받음. 외부 호출 14곳 `pending:BuildSupportHandle()`. **강한 SCC 0, MUTUAL 0**(691클래스/3,998간선). PendingJob 관련 pytest 27파일 새 실패 0(기준 작업트리와 75 failed/12 errors 동일). 빠른 크레딧(HEAD+내 변경만의 작업트리) 29값 차이 0.
- **커밋 `13a4154d`** P7 역할표: 간선 0인 `LOADER→VALIDATOR`·`VALIDATOR→COMPONENT` 허용 제거. HEAD 전체 감사 failures·warnings 차이 0. 나머지 서로 허용 9쌍은 양방향 실간선이 있어 코드 이동 없이는 불가(POLICY→DOMAIN 31, COMPONENT→APPLICATION 7, UISHELL→PRESENTATION 7, UISHELL→UI 1, CATALOG/LOADER/REPOSITORY/CODEC/REGISTRY 사이 양방향). 역할 재분류는 금지라 보류.
- **보조 그래프(AUGMENTED, HEAD):** SCC 4개 32/2/17/176(합 227), 상호 30쌍. P0 173/61/30/2(합 266)·91쌍 대비 개수 동일·총 클래스 −39·상호 −61. 최대 성분은 173→176(+3): 포트 간선(D1)이 서로 다른 성분을 한 성분으로 묶은 결과.
- **`any` 뷰 레지스트리 부채(목록만):** `ManualExplorationViewRegistryLogic`·`ManualExplorationMapGraphPresenterLogic`·`ExpeditionPresentationViewRegistryLogic`의 `RegisterView(string, any view)`/`GetRegisteredView`. 외부 읽기: `ExpeditionPresentationSupportLogic`(9)·`PlacementCombatPresenterLogic`(2)·`HiddenBossAltarPresenterLogic`·`ManualExplorationNodeFunctionChoicePresenterLogic`·`ManualRewardSummaryHandoffLogic`·`RewardSummaryUILogic`·`PlacementCombatDragLogic`(각 1), MapGraphPresenter 내부 다수.
- **상태 JSON:** 증분 상태표의 DEPENDENCY_SCC·MUTUAL 126항목을 `audit_release.cjs --check` 재평가 → 전부 PASS(PASS_NEW 125, PASS_REUSED 1). 백업 `%TEMP%/de_cycle/incremental-review-state.backup.json`.
- **Maker 빌드(미해결):** refresh 2회 후에도 `LEA 1103 (PendingJobComponent, table)` 20건(5개 파일). 위치는 모두 `BuildSupportHandle()` 결과를 `table pendingJobs` 파라미터로 넘기는 호출. 소스 선언은 전부 `table`이고 같은 패턴의 `PlayerRunStateSupportLogic`은 에러 0 → §9.3.2와 같은 Maker 옛 시그니처 등록으로 추정(확정 아님). Maker는 다른 사용자가 Play 중이라 재시작·재확인 보류. **재개 조건:** Maker 재시작 → refresh → build Error 0 확인.
- 작업트리 동기화: `Docs/Architecture_Guide.md` 핸들 문장, `tools/msw/fixtures/dependency_cycle_baseline.json`(옛 scc 2 내용 → HEAD 내용).

#### 9.4.6 2026-09-29 Maker 재시작 후 확인·context 설치 버그 수정

- **Maker 빌드:** 재시작+refresh 후 LEA-1103 20건 소멸(§9.4.5 추정대로 옛 시그니처 등록). build 로그 Info/Warning만, Error 0.
- **버그(P4 `63fe3692` 유입):** 클라이언트 Logic `@ExecSpace("ClientOnly") OnInitialize`에서 설치한 context가 Play에서 전부 nil(probe CHK_CTX2: drag·effects·appearSel false, OnBeginPlay 설치분만 true). 증상: `MaintenanceDetailLayoutLogic.Render` `'view' nil`, `MaintenanceInstructorLayoutLogic` `'detail' nil`(LEA-2007).
- **커밋 `b1183ce5`** 설치를 소유자 OnBeginPlay로 이동(유지보수 UI·상세 레이아웃 `InstallDetailContext`·캐릭터 상세·배치 전투 presenter), 강사 레이아웃은 두 context가 모두 들어온 뒤 `EnsureWired`로 1회 배선. 자기 등록 아님(소유자가 하위에 설치).
- **검증:** CHK_CTX3 9개 전부 true, `Navigate("OPEN_MANAGEMENT")` TRANSITION_DONE screen=MANAGEMENT·갤러리 12, INSTRUCTOR 탭 wired=true, LEA-2007 없음. 그래프 695/4053 SCC 0·MUTUAL 0, static_gate selfInjection 0.
- **미실행:** 전체 감사 diff(사용자 지시로 생략), 공식 DB 크레딧 게이트, 결정성 지문, Navigate 전체 회귀.

## 2026-10-01 추가 순환과 전체 소유자 결합 정리

사용자의 전체 순환 정리 지시로 현재 작업트리를 다시 조사했다. 작업 시작에는 720클래스의 직접 그래프에 SCC 9개(61/6/4/4/4/4/2/2/2), 상호 참조 22쌍이 있었다. 이전 §9.4.5의 0개는 당시 버전에 대한 기록이며 이후 기능 추가의 순환까지 보장하지 않는다.

### 구조 변경

- 화면 전체를 등록하던 세 레지스트리를 `Install/GetContext/ClearContext`의 명시 컨텍스트로 바꿨다. 본부 동맹·챔피언십, 파티 HUD, 전략 선택, 시장 아웃박스도 전체 소유자 대신 실제 값·고정 기능만 받는다. 새 테스트는 Run·Snapshot·selection·HUD 세대가 재할당되어도 최신 값을 읽는지, 다른 세션을 지우지 않는지 확인한다.
- 프리셋 검증·장비 최적화 판정/표시·캐릭터 조회·스킬 편성 등급·스냅샷 매칭·탐험 이동력/보정·인벤토리 기본값/귀속/생성 장비 선택을 독립 소유자로 분리했다.
- 전투의 좌표·조회·피해 계산·영향 조건·사거리·기본 실행 기능·효과 상태를 분리했다. 실제 피해·재귀 효과·피해 후크·확정 이동 후크는 `CombatExecutionCompositionLogic`이 설치한다. 기존 전투 실행 순서와 파생 타격 구분은 유지한다.
- 이벤트 게시판은 값 입력만으로 투영하고 준비·운영 플래그 읽기는 알림 투영 경계에 남겼다. 자동 계정 보관은 `AccountArchiveCompositionLogic` → `AccountExportReadPort` → `AccountExportReadLogic`을 사용하며, 공유 보스 외부 틱은 탐험 조립 지점의 `ExternalBossStep` 포트로 연결한다.
- 전체 소유자 전달 검사에서 Support/Loader 접미사 제한을 제거했다. 모든 알려진 클래스의 호출, 단순 소유자·피호출자 지역 별칭, 괄호로 감싼 소유자 인자도 검사한다. 콜백·명시 기능 테이블·Entity 핸들을 전체 소유자로 오인하지 않는 회귀를 추가했다. 임의 테이블 내부·모든 동적 흐름까지 추적하는 분석은 아니다.
- `dependency_cycle_ratchet.test.cjs`에 직접/결합 그래프 비순환·전체 소유자 전달 금지 검사를 추가했다. `dependency_cycle_snapshot.cjs --write-cycles-only`는 순환 기준선만 좁히고 저장 호출 기준선을 승인하지 않는다.

### 최종 측정

| 검사 | 결과 |
| --- | --- |
| 직접 클래스 참조 SCC / 상호 참조 | 0 / 0 |
| 전체 소유자 전달까지 포함한 결합 SCC / 상호 참조 | 0 / 0 |
| 전체 소유자 전달 역방향 간선 | 0 |
| 확장 그래프 SCC / 상호 참조 | 4개(183/32/21/11) / 33쌍 |
| 포트 등록 목록 오류 | 0 |

마지막 정적 측정은 745클래스 작업트리다. 확장 그래프에는 이벤트 응답과 명시 설치된 재귀·후크의 실행 도달성도 포함된다. 확장 그래프를 0개로 만들었다고 보고하지 않는다. 하위 클래스는 위 구현 이름을 모르고 조립 지점이 연결하며, topic 100간선·포트 62간선을 계속 감사에 노출한다.

### 검증

- 호스트 회귀: 몬스터 V2 효과 19개(작성된 151개 효과 실행 포함), 공유 스킬 구조 6개, 알림 캐시 12개, 리그 라이벌 14개, 장비 최적화 8개, 운영자 내보내기 권한 8개, 프리셋 5개, 자동 가방 7개, 전략 선택 3개, 시장 아웃박스 9개, 출정 경계 3개, 정산 표현 8개, 전투 피드백 4개, 이벤트 상태 표현 13개, 정산 아카이브 재시도 12개, 새 컨텍스트 계약 5개, JournalResumeRegression 5개가 통과했다. 이벤트 상태 표현은 마지막 한 케이스의 현행 DTO/표시 계약 보정 후 해당 케이스를 재실행했다.
- 검사기 회귀 7개·스킬 효과 작성 계약 4개가 통과했다. 순환·포트·UI 조립 관련 래칫 6개를 선택 실행해 통과했다. 전체 래칫을 통과했다고 보고하지 않는다.
- Maker Refresh 후 빌드 Error 0(마지막 확인 1,307로그·Warning 71). 초기 전체 소유자 파라미터 변경 전후에도 Error 0이었다. 이후 병행 스킬 작업의 옛 `HasGeneralSkill` 시그니처 캐시 오류 1건은 최신 파일 재반영 후 소멸했다.
- Maker 긍정 로그: `DE-COMBAT EXECUTION_PORTS_READY`, `DE-LIVEOPS ACCOUNT_EXPORT_PORT_READY`, `DE-CYCLE SERVER_PORTS_READY combat=true sharedBoss=true accountExport=true`, `DE-CYCLE CONTEXTS_READY manual=true map=true expedition=true headquarters=true hud=true`. 합성 전투 값의 실제 `OperationDispatch` 호출은 MP 1과 cue 1을 확인해 `DE-CYCLE NATIVE_OPERATION_PASS`를 남겼다.
- 배치 전투 컨텍스트 반환 타입까지 `table`로 통일한 뒤 `DE-CYCLE FINAL_TYPED_CONTEXT_PASS`를 확인했다. 최종 화면 진입 점검은 `DE-CYCLE FINAL_CONTEXT_PASS` 뒤 `TRANSITION_DONE action=OPEN_MANAGEMENT layer=MODAL screen=MANAGEMENT`와 `OWNER_INVARIANT_OK ... modalCount=2`를 확인했다. 네이티브 상태 점검과 등록된 Navigate 경로이며 스크린샷의 작은 글자를 판독한 결과가 아니다.
- 이번 작업 전후 네이티브 DataStorage 호출 지점은 96개이고 클래스·메서드·API 목록도 동일했다. 실제 네이티브 크레딧 창 전체를 비교한 결과는 아니다.

### 남는 전역 검사와 한계

전체 release audit는 마지막 실행에서 595건으로 실패했다(역할·클래스/메서드 예산·로케일 등). 현재 직접 SCC·상호 참조·전체 소유자 전달·포트 목록은 모두 0이며, 이 결과를 전역 출시 감사 통과로 확대하지 않는다. 기존 DataStorage 래칫은 기준선 92지점에 대해 현재 96지점이라 실패한다. 추가 지점은 이번 순환 작업 시작 전에도 있었으며, 기준선을 올리지 않았다.

동맹 기부 회귀의 저장 실패는 작업 전 소스와 하네스로도 `DONATION_DEBIT_SAVE_FAILED`가 재현됐다. 전체 exploration_journal_regression의 별도 Footprint 케이스와 공유 보스 시계 일부 케이스도 전부 통과하지 못했으므로 위 통과 목록의 범위와 구분한다. 전체 몬스터 네이티브 QA의 완료 로그는 확보하지 못했으며 작성 효과 실행은 호스트 회귀 결과다. 이번 UI 검증에서는 잘못된 getter 이름을 쓴 첫 점검과 다른 검증이 화면 소유권을 바꾼 관찰에 assertion이 발생했고, 이를 제품 런타임 오류로 오인하거나 마지막 통과 실행에 섞지 않았다. 최종 합성 효과·컨텍스트·Navigate 실행 이후 새 Error는 없었다.

임시 조사 소스·전체 로그·원본 백업은 시스템 임시 폴더에 보관했다. Archive는 수정하지 않았다. 구조 문서는 Architecture_Guide와 GDD 부록 08·14·17·18의 구현 소유권 설명을 함께 최신화했다. 게임 규칙·저장 스키마·네이티브 플랫폼 책임은 변경하지 않았다.
