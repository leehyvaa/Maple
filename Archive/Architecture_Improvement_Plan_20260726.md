# DungeonExplorers 구조 개선 계획서

> 보관: 2026-07-26. 3~4차 구조 개선 계획서로, 모든 Phase가 완료됐다.
> 5차 이후 개선·검증 이력은 `Docs/Operations/Private_Release_Verification.md`,
> 현재 구조 판정은 `Docs/Architecture_Audit_Report.md`가 정본이다.

> **작성일**: 2026-07-25
> **작성 방식**: `audit_release.cjs` / `architecture_inventory.cjs` / `hardcode_inventory.cjs` 실행 결과 + `RootDesk/MyDesk` 전수 코드 검토(폴더 구조, 탐험·전투·리플레이, UI·프레젠테이션, 영속성·스토리지·브리지)
> **문서 역할**: 구현 담당 AI 에이전트/개발자가 그대로 실행할 수 있는 개선 작업 지시서. 코드는 포함하지 않고, 문제 → 근거 → 개선 방향 → 완료 기준만 기술합니다.
> **관련 문서**: 아키텍처 규칙은 [Architecture_Guide.md](../Docs/Architecture_Guide.md), 코딩 규칙은 [부록 19](../Docs/GDD_Appendices/19_mLua_Coding_Convention.md)가 상위 기준입니다. 이 계획서는 그 기준 대비 현재 코드의 격차를 메우는 실행 계획입니다.

> **진행 현황 (2026-07-25 완료)**
> - [x] Phase 0~4 + 장기 잔여 전체
> - [x] 잔여 정리: 비-Catalog CopyValue 수렴, market outbox migrate 백필, Settlement 보상 Domain 이전, PlayerResource migration Support 분리, 부록 19 배치 규칙 확정, architecture_inventory @Event 허용
> - [x] EPERM `Phase11/` 빈 폴더 — 7차 삭제 완료
> - [x] 코덱 sunset — 관리 주체 이전: `tools/msw/codec_sunset_status.cjs` 게이트 · `Docs/Architecture_Audit_Report.md` §9 · `Docs/Operations/Release_Runbook.md` 출시 전 확인
> - [x] `PlayerResource` 에너지/지갑 행위 로직 후속 — `Docs/Architecture_Audit_Report.md` §9 · `Release_Runbook.md` 출시 전 확인으로 이전
>
> **2차 검토 (2026-07-25 오후) — §8 참조**
> - [x] 이행 검증 완료: 게이트 녹색(`ok=true`, 위반 0) · 빌드 오류 0 · Play 런타임 오류 0 · 감사 도구 미변조 확인
> - [x] **P0 신규 결함 2건**: 전투 스크래치 테이블 재사용 버그 (§8.2) — `ClearScratchTable`/`PopulateDamageDefenderScratch` + `combat_regression.cjs` 게이트 편입
> - [x] **P1 (§8.3)**: Auto 시뮬 Manual 파사드 메서드 호출 제거 · 내부 `GetDirectiveCatalog` 깊은 복사 3곳 제거
> - [x] **P1 (§8.3.3)**: `GameRequestBridgeComponent` 944→195줄 — RPC 79개를 도메인 `GameRequestBridge*Logic` `@ExecSpace("Server")`로 이관, 컴포넌트 래퍼 0건
> - [x] **P2**: 튜닝값 85건 재심사 → `Docs/Hardcode_Tuning_Exceptions.md` · 코덱 sunset `tools/msw/codec_sunset_status.cjs` 게이트 편입
> - [x] **P2 잔여(수동)**: EPERM `Phase11/` 빈 폴더 — 7차 삭제 완료
> - [x] **운영 게이트 예외**: 코덱 sunset·PlayerResource 후속 — 살아있는 문서로 이전(위 §9)

---

## 0. 총평

프로젝트의 기본 골격은 우수합니다. 단방향 레이어(UI → Bridge → Application → Domain/Policy → Catalog/Storage), 역할 접미사, Unit of Work, typed UserDataSet Catalog, 이벤트 버스, 자동 감사 도구까지 갖춘 상태이고, `OnUpdate` 프레임 루프가 0건일 정도로 폴링 대신 이벤트·타이머 구조가 정착되어 있습니다. 사용자 정의 상속 남용도 없습니다.

다만 **2026-07-15 감사 이후 열흘 사이에 릴리스 게이트가 다시 실패 상태로 회귀**했습니다. `node tools/msw/audit_release.cjs` 실행 결과(2026-07-25) 총 36건 실패:

| 분류 | 건수 | 내용 |
|---|---:|---|
| 순환 의존 (SCC) | 3 | Exploration 6클래스, Replay 3클래스, UI 4클래스 |
| 상호 의존 (mutual) | 3 | Presentation↔Coordinator, Director↔FSM, Motion↔FSM |
| 클래스 예산 초과 | 6 | UI 파사드 3 + Replay 프레젠터 2 + method 수 1 |
| 한국어 코드 리터럴 | 4 | ExpeditionPresentation 2, ManualExploration 2 |
| 고아 로케일 키 | 18 | ui.dispatch / ui.facility / ui.maintenance / ui.market |
| 문서와 실제의 불일치 | — | `Architecture_Audit_Report.md`는 “위반 0” 상태를 서술 |

그 외에 **빈 셸 폴더 약 20개**, **정적 호출자 0인 클래스 8개(사실상 죽은 코드)**, **튜닝 후보 숫자 142개**, **핫패스 성능 이슈(전투 틱 내 정렬·복사, 자동탐험 스코어링 내 전체 카탈로그 깊은 복사, 60Hz 리플레이 컨텍스트 재할당)**, **로그 게이트 부재**가 확인됐습니다.

아래 Phase 순서대로 진행하면 위험이 낮은 것부터 게이트 회귀 → 구조 → 성능 → 장기 진화 순으로 정리됩니다.

---

## 1. Phase 0 — 저위험 즉시 정리 (반나절 규모)

코드 동작에 영향이 거의 없는 정리부터 시작해 게이트 실패 수를 빠르게 줄입니다.

### 1.1 빈 셸 폴더 삭제 (폴더 구조 정리)

`.mlua`가 하나도 없고 `.directory` 메타데이터만 남은 폴더를 삭제합니다. 과거 마이그레이션·Phase 계획의 잔재이며, 신규 파일이 잘못된 위치에 생기는 원인이 됩니다.

**삭제 대상** (전수 확인 완료, 모두 `.directory`만 존재):

- `RootDesk/MyDesk/Phase11/` 전체 (`Phase11/Exploration/{Domain,Presentation,UI}` 포함 — `Exploration/` 실코드 트리의 빈 복제 셸)
- `RootDesk/MyDesk/Domain/` 전체 (`Domain/Character` 포함 — `Character/` 실코드의 빈 복제 셸)
- Phase 잔재: `Dungeon/`(Phase8), `Lifecycle/`(Phase9), `Content/`(Phase10), `UI/Phase11/`, `Endgame/Phase12/13/14/15/`, `Operations/`(Phase15·16)
- 기타 빈 폴더: `Application/`, `Assets/`, `Testing/`
- 유지: `Endgame/`의 `.mlua` 3개는 그대로 두고 하위 Phase 폴더만 삭제

**주의(MSW 계약)**: `.directory`는 Maker Refresh 산출물이므로 손으로 편집하지 말고 **실제 폴더를 삭제한 뒤 Maker Stop → Refresh Workspace**로 메타데이터를 재생성시킵니다.

**완료 기준**: Refresh 후 build Error/Warning 0, Maker Hierarchy·워크스페이스에 삭제 폴더가 보이지 않음.

### 1.2 고아 로케일 키 18개 정리

`LocaleData.csv`에 존재하지만 `.mlua` 사용처가 0건인 키(전수 Grep 확인 완료):

- `ui.dispatch.052`~`057`, `ui.maintenance.071`~`076`, `ui.market.017`~`018` — 스탯 접두 문구. 현재는 `ClientDisplaySettingsLogic:StatLabel`/`FormatStatPair`(`ui.maintenance.039~044`)가 대체 경로이므로 **삭제**.
- `ui.maintenance.094`~`095`(스킬 선택 계속/성장 결과 확인), `ui.facility.012`/`014`(성장 방침/역할) — 해당 화면에서 유사 문구가 하드코딩·다른 키로 처리되는지 확인 후 **재연결 또는 삭제**.

**완료 기준**: `audit_release.cjs`에서 `PRESENTATION_COPY_ORPHAN` 0건.

### 1.3 한국어 코드 리터럴 4건 → 로케일 키 이관

| 위치 | 문구 |
|---|---|
| `UI/ExpeditionPresentationUILogic.mlua:663-664` | “기습! 전원 최대 HP …% 피해” |
| `Exploration/UI/ManualExplorationUILogic.mlua:553-554` | “미지의 탐험대와 조우” / “양측 탐험대가 서로를 경계하며 접근합니다.” |

다른 화면과 동일하게 `LocaleData.csv`에 키 추가 후 `_PresentationCopyCatalogLogic:Text(...)` 경로로 전환합니다(body-only 변경).

**완료 기준**: `CODE_TEXT_LITERAL` 0건.

### 1.4 문서 현행화

- `Architecture_Audit_Report.md`에 “2026-07-25 기준 게이트 재실패 → 본 계획서로 해소 중” 추기, 완료 시점에 재감사 결과로 갱신.
- 본 계획서의 진행 현황 체크박스를 Phase 완료 시마다 갱신.

---

## 2. Phase 1 — 순환·상호 의존 해소 (게이트 회귀의 핵심)

의존 방향 규칙(“하위는 상위를 모른다”)이 깨진 6건입니다. 모두 정확한 위치가 확인됐고, 대부분 이미 존재하는 이벤트 버스/leaf 패턴으로 되돌리면 됩니다.

### 2.1 UI: `ExpeditionPresentationUILogic` ↔ `UIScreenCoordinatorLogic`

**원인**:
- Presentation → Coordinator: `ExpeditionPresentationUILogic.mlua:872, 876`에서 `_UIScreenCoordinatorLogic:Route("RESUME_MANUAL"|"RESUME_AUTO_REPLAY", ...)` 직접 호출. 같은 파일의 다른 내비게이션(`:314, :321, :374, :415`)은 이미 `_UIScreenStateLogic:Navigate(...)` 버스 경로를 사용 — 이 두 곳만 예외.
- Coordinator → Presentation: `UIScreenCoordinatorLogic.mlua:101-104, 138, 153, 203, 206`에서 Presentation의 `CurrentRunId`/`ResultText` 등 **필드를 직접 조작**.

**개선 방향**:
1. `:872/:876`을 `Navigate`로 통일.
2. SCC의 다른 축인 `ManualExplorationUISupportALogic.mlua:497-498`의 `_UIScreenCoordinatorLogic:ShowManualSettlement(...)`도 `Navigate("SHOW_MANUAL_SETTLEMENT", payloadJson)`으로 전환(이미 Coordinator `Route :208-210`에 해당 분기 존재).
3. Coordinator가 Presentation 필드를 쓰는 대신, Presentation이 자신의 `NAVIGATION`/`SETTLEMENT` 핸들러에서 페이로드를 받아 스스로 적용(상태 적용 역전). Coordinator는 화면 전환 + 이벤트 발행만.

**완료 기준**: `MUTUAL_DEPENDENCY:ExpeditionPresentationUILogic<->UIScreenCoordinatorLogic` 및 `DEPENDENCY_SCC:...UIScreenCoordinatorLogic` 0건. RESUME/정산 화면 흐름 Maker Play 확인.

### 2.2 Replay: `CombatReplayDirectorLogic` ↔ `MonsterNodeCombatFSMLogic` ↔ `ExpeditionReplayMotionPresenterLogic`

**원인**:
- FSM → Director: `MonsterNodeCombatFSMLogic.mlua:268`(`Engage`)에서 `_CombatReplayDirectorLogic:BeginMonsterCombatFromDetection()` 역호출.
- FSM → Motion: `MonsterNodeCombatFSMLogic.mlua:145-147`에서 `_ExpeditionReplayMotionPresenterLogic` 싱글톤 직접 참조(이미 `self.Presenter` 인터페이스가 있는데도).
- Motion → FSM: `ExpeditionReplayMotionPresenterLogic.mlua:250-251`에서 FSM의 이동 상수(`GetBaseMoveSpeed`/`MovementDeltaCap`)를 조회.

**개선 방향**:
1. Engage 통지를 콜백 또는 기존 `_UIPresentationEventBusLogic` Replay 토픽(`MONSTER_FSM_ENGAGE`)으로 역전. Director→FSM `Stop()` 방향은 유지(단방향).
2. 이동 속도·보간 상수를 새 leaf(예: `ReplayMovementMetricsLogic`) 또는 기존 `ExpeditionPresentationRuleCatalogLogic` 데이터로 이동해 FSM·Motion이 각각 아래 방향으로만 읽게 함.
3. FSM의 걷기 재생은 `self.Presenter` 인터페이스만 사용.

**완료 기준**: Replay 관련 `MUTUAL_DEPENDENCY`/`DEPENDENCY_SCC` 0건. 몬스터 노드 감지→교전→전투 리플레이 흐름 Play 확인.

### 2.3 Exploration 6클래스 SCC

**닫히는 사이클**: `AutoExplorationCombatLogic → ManualExplorationLogic(파사드) → ManualExplorationSimulationDomainLogic → ManualExplorationCommandDomainLogic → ManualExplorationEncounterDomainLogic → AutoExplorationEncounterLogic → AutoExplorationCombatLogic`

**핵심 원인 2가지**:
1. **Auto가 Manual 파사드로 재진입**: `AutoExplorationCombatLogic.mlua:70-72, 90-95, 144`와 `AutoExplorationEncounterLogic.mlua:56-70, 165, 175-176`이 `_ManualExplorationLogic`(호환 파사드)을 호출. 파사드는 다시 Domain leaf에 위임하므로 사이클이 생김. 호출 내용(`GetNodeForRun`, `PartyPower`, `ResolveNodeBattle` 등)은 전부 leaf(`ManualExplorationActivityDomainLogic`, `ExplorationRunQueryLogic`, `ManualExplorationNodeDomainLogic` 등)가 소유한 기능임.
2. **Manual이 Auto의 AI를 역참조**: `ManualExplorationEncounterDomainLogic.mlua:90-93`이 라이벌 소대 행동 결정을 위해 `AutoExplorationEncounterLogic`의 `GetPartyDirective`/`ChooseEncounterActionDetail`을 호출 — “Auto는 Manual 위에 있다”는 주석(`AutoExplorationEncounterLogic.mlua:20`)과 반대 방향.

**개선 방향**:
1. Auto 쪽의 `_ManualExplorationLogic` 호출을 전부 해당 Domain leaf 직접 호출로 교체(파사드는 외부 진입점 전용으로 환원).
2. 라이벌 조우 AI(`GetPartyDirective`/`ChooseEncounterActionDetail`)를 새 leaf `RivalEncounterPolicyLogic`으로 추출하고 Manual Encounter·Auto Encounter가 둘 다 이 leaf만 참조.
3. 부수 정리: 파티 파워 계산이 Auto는 `_ManualExplorationLogic:PartyPower`, Manual은 `_ExplorationRunQueryLogic:PartyPower`로 이원화되어 있음 — `ExplorationRunQueryLogic` 한 곳으로 통일.

**완료 기준**: Exploration `DEPENDENCY_SCC` 0건. 수동 탐험 1회 + 자동 탐험 1회 정상 완주(Play 로그 Error 0).

**주의(MSW 계약)**: 이 단계의 메서드 이동·클래스 신설은 전부 **공개 표면 변경**입니다. Maker Stop → Refresh로 `.codeblock` 재등록 후, 대표 `OnBeginPlay`/호출 로그로 싱글톤 등록을 확인해야 합니다(부록 19 §0.1, Architecture_Guide §3).

---

## 3. Phase 2 — 예산 초과 파사드 분해 + 죽은 코드 정리

### 3.1 클래스 예산 초과 6건 해소

이미 검토로 응집 클러스터가 식별되어 있습니다. 파사드의 `.ui` UUID 바인딩·공개 메서드는 유지하고 leaf로 위임하는 기존 패턴을 그대로 적용합니다.

| 파일 (현재/한도) | 추출 클러스터 (함께 이동할 메서드 군) |
|---|---|
| `ExpeditionPresentationUILogic` (1064/900) | ① CombatIntroPresenter: `BeginCombatIntro`/`EndCombatIntro`+기습 연출 타이머 ② CombatSessionOrchestrator: `BeginCombatReplay`, `BeginMonsterNodeCombatFSM`, `SchedulePostCombatTransition`, `CompleteCombatReplay` 등 ③ 이미 FormationPresenter로 위임된 잔여 glue 제거 |
| `ManualExplorationUILogic` (990줄·81메서드/900·80) | ① MiniGameController: `OpenMiniGame`, `OnSpike*`, `OnArrow*`, `StartNeedleTimer` 등 ② EncounterScenePresenter: `RenderSquadEncounter`, `StartSquadApproachScene` 등(1.3의 리터럴 포함 지점) |
| `HeadquartersUILogic` (904/900) | AlliancePresenter/Controller(연맹 생성·가입·기부·전쟁·상점·채팅 일체) — 규모가 가장 큰 단일 클러스터. 필요시 SeasonPresenter, HistoryPresenter 추가 분리 |
| `ExpeditionReplayCuePresenterLogic` (451/450) | Spawn 계열(`Configure*AvatarSpawn`, `ConfigureMonsterSpawn`) → `ExpeditionReplaySpawnPresenterLogic` |
| `ExpeditionReplayMotionPresenterLogic` (455/450) | 유닛 조회·HP바(`GetUnitEntity/HPBar/HPFill`, `SetHPWidth`, `UpdateUnitHP`) → `ExpeditionReplayUnitViewLogic` |

**함께 정리**: `ManualExplorationUISupportALogic`/`...SupportBLogic`은 알파벳 분할이라 책임이 드러나지 않습니다. 위 추출과 같은 변경에서 책임형 이름(예: MapGraphPresenter / RequestPollSupport)으로 재편합니다. 화면별 분해 패턴은 가장 일관된 **Maintenance 화면 구성(UILogic + LifecycleSupport + InteractionSupport + Presenter + Policy + ActionController)을 기준 모델**로 정렬합니다.

**완료 기준**: `CLASS_LINE_BUDGET`/`CLASS_METHOD_BUDGET` 0건. 각 화면 열기/닫기/핵심 버튼 Play 확인.

### 3.2 죽은 코드 정리 (정적 호출자 0 + 엔티티 미연결 확인 완료)

| 파일 | 판정 | 조치 |
|---|---|---|
| `Combat/Monster.mlua`, `MonsterAttack.mlua`, `PlayerAttack.mlua`, `PlayerHit.mlua` | 월드-전투 스캐폴딩. 프로젝트 `.model`/`.map`에 부착 없음(스킬 템플릿에만 존재). 헤드리스 전투와 무관 | 월드 실시간 전투 도입 계획이 없으면 **삭제**. 계획이 있으면 계획서에 명시하고 유지 |
| `UI/UIPopup.mlua`, `UI/UIToast.mlua` | 호출자 0 (HQ는 자체 토스트 사용) | 삭제 또는 공용 토스트로 실제 채택 중 택1 — 이중 구현 방치 금지 |
| `Storage/PublicSnapshotPoolLogic.mlua` | 호출자 0 | 공개 소대 스냅샷 풀 기능이 로드맵에 있으면 유지 사유를 코드 주석+본 문서에 기록, 아니면 삭제 |
| `Catalog/FoundationCatalogLogic.mlua` | 자체 실행만 있는 호환 셸 | Architecture_Guide의 “미등록/과도기 명칭 제거” 원칙대로 삭제 |
| `UI/UIPresentationEvent.mlua` | `@Event` 타입 — **살아 있음** | 유지 (감사 도구가 이벤트 타입 사용을 못 세는 것이므로, 감사기에서 `@Event` 예외 처리 검토) |

**주의**: `.mlua` 삭제 시 짝 `.codeblock`은 직접 지우지 말고 Maker Refresh로 정리를 확인합니다.

**완료 기준**: `architecture_inventory.cjs`의 `zeroStaticIncoming`에 의도된 항목(이벤트 타입, 부트스트랩 진입점)만 남음.

---

## 4. Phase 3 — 성능 최적화

측정 근거가 있는 핫패스만 손댑니다. 순서는 “서버 시뮬레이션 → 클라이언트 리플레이 → 공통 정책” 순입니다.

### 4.1 자동 탐험 스코어링의 전체 카탈로그 깊은 복사 (최우선)

`AutoExplorationPolicyCatalogLogic.mlua:741-746`의 `GetDirectiveCatalog()`가 Directive 전체 표를 `CopyValue`(재귀 복사)로 반환하는데, `AutoExplorationDecisionLogic`(~:468)이 **후보 노드 스코어링마다** 호출합니다. 자동 탐험 1회 시뮬레이션 CPU의 유력한 최대 지출처입니다.

**개선 방향**: 단일 행 조회 API(`GetDirective(directiveId)`)를 추가하고, 의사결정 시작 시 1회만 blackboard에 캐시. 스칼라 API(`GetInteger` 등)가 이미 복사 없는 패턴이므로 그 계약을 따릅니다.

### 4.2 헤드리스 전투 틱 내부 할당·정렬·중복 로직

| 위치 | 문제 | 방향 |
|---|---|---|
| `HeadlessCombatActionLogic.mlua:107-116` + `HeadlessCombatUnitTargetLogic.mlua:329-347` | 동일한 타겟 선정 로직 **중복 구현** + 호출마다 후보 테이블 생성·`table.sort` | 한쪽으로 통합. 유닛 수 ≤6이므로 sort 대신 선형 최솟값 선택 |
| `HeadlessCombatEffectLogic.mlua:14-23, 189-205` | DAMAGE 처리마다 effect/defender 테이블 얕은 복사 | in-place 패치 또는 재사용 scratch 테이블 |
| `HeadlessCombatUnitTargetLogic.mlua:303-325` | `Isnearest-targetForTeam` 아군×적군 이중 선형 스캔이 조건 판정마다 반복 | 틱당 1회 계산·캐시 |
| `HeadlessCombatActionLogic.mlua:7-18` | Step 진입마다 카탈로그 `GetInteger` 다수 | 전투 시작 시 1회 캐시 |

### 4.3 클라이언트 리플레이 60Hz 경로

- `ExpeditionPresentationUILogic.mlua:704-726` 모션 타이머(≈1/60s)마다 `BuildReplayContext()`로 중첩 테이블 재생성 → 프레젠터에 컨텍스트를 캐시하고 dirty 시에만 재빌드.
- `MonsterNodeCombatFSMLogic.mlua:95`의 0.02s(50Hz) FSM 타이머 → 감지·패트롤 목적상 0.1s급으로 낮출 수 있는지 검증 후 조정(연출 차이 Play 확인 필수).

### 4.4 Catalog 방어적 복사 정책 재계약

각 Catalog가 `CopyValue`를 제각각 복제 보유하고, getter가 호출마다 재귀 복사를 수행하는 것이 프로젝트 전반의 관행입니다. 경계 안전성은 유지하되 비용을 계약으로 관리합니다.

- 원칙 문서화: **스칼라/단일 행 API 우선, 테이블 getter는 “경계에서만 복사”**. 내부 소비자(서버 Domain)가 읽기 전용으로 쓰는 경로는 복사 없는 read-only 계약 도입 검토.
- `CopyValue` 중복 구현을 `MasterDataValueLogic` 한 곳으로 수렴.

### 4.5 로그 게이트 도입

`DE-*` 접두 로그가 게이트 없이 항상 출력됩니다(전투 유닛별 `HC-AI PROFILE`, 리플레이 큐당 `DE-PRESENTATION_*`, 저장마다 byKey byte report 등).

**개선 방향**: 카테고리/레벨 게이트(예: `ClientDisplaySettings` 또는 서버 정책 CSV의 debug flag)를 도입해 핫패스 상세 로그를 기본 OFF로. 저장은 성공 시 요약 1줄, byKey 상세는 경고/한도 초과 시에만.

**완료 기준(Phase 3 공통)**: 자동 탐험 1회·보스전 1회의 소요 시간(로그 타임스탬프 기준)이 개선 전 대비 감소 확인, Play Error 0, 리플레이 연출 육안 동일.

---

## 5. Phase 4 — 장기 구조 진화 (확장성)

기능 추가 속도를 유지하기 위한 중기 과제입니다. 각 항목은 독립적으로 진행 가능합니다.

### 5.1 `GameRequestBridgeComponent` 도메인별 분할

941줄·88메서드의 단일 Client→Server RPC 표면으로, 기능마다 메서드가 선형 증가합니다. 현재 Routing/Mutation Support 분할은 도메인 경계가 아니라 임의 이분법입니다.

**개선 방향**: `ValidateCaller` + 응답 어댑터(`SendApplicationResult`)만 공통으로 남기고, 도메인별 Bridge(Exploration / Facility / Market / Alliance / Season…)로 표면을 분할. MSW RPC가 메서드 단위 계약이므로 typed `RequestX` 표면 자체는 유지하되 소유권을 나눕니다. `.ui` 바인딩·클라이언트 호출부가 함께 바뀌는 공개 표면 변경이므로 도메인 1개씩 단계 이관합니다.

### 5.2 레거시 영속 코덱 sunset 정책

`JSON_PACKED_1`, `ACTIVE_RUN_PACKED_1`, `CHARACTERS_PACKED_3` 디코더와 ProfileCode/UserId 오너 이관, soft-migration(`or { schemaVersion = 1 }` 보정)이 기한 없이 병존합니다.

**개선 방향**:
1. 로드 시 현재 코덱으로 rewrite를 강제하는 현 구조를 유지하되, **“rewrite 완료 프로파일 비율 X% 이상이면 레거시 디코더 제거”** 기준을 정하고 `PersistenceRuntimePolicyData`에 플래그로 관리.
2. soft-migration 필드 보정을 명시적 schemaVersion bump로 흡수하고, 구버전 분기에 제거 예정 시점을 주석으로 남김.
3. 제거 시 `PersistenceCodecAliasCatalogLogic`의 별칭 행도 같은 변경에서 prune.

### 5.3 Aggregate 경계 정리

- `PendingJobComponent`(832줄)가 플레이어 job aggregate와 **이적시장 release outbox**를 함께 소유 — outbox를 전용 도메인 키/컴포넌트 또는 명시적 포트로 분리.
- `PlayerResourceComponent`/`PlayerInventoryComponent`는 payload+validate+migration만 남기고 행위 로직은 Application/Domain으로 계속 이동.
- 시장에만 있는 durable outbox 패턴(reserve/commit/ack/reconcile)을 연맹 기부·전쟁 보상 등 다른 cross-store 흐름에도 **공통 Outbox 포트**로 표준화.

### 5.4 튜닝 후보 숫자 142개 CSV 이관

`hardcode_inventory.cjs` 기준 튜닝 후보 최다 보유: `DungeonCatalogLogic`(28) + `DungeonCatalogLoaderLogic`(18), `ManualExplorationUILogic`(13), `MonsterNodeCombatFSMLogic`(12), `ManualExplorationMapViewPolicyLogic`(9). 기존 원칙(운영자가 바꿀 값은 typed CSV 소유)대로 도메인별 Rule CSV로 이관하되, 결정론 salt·프로토콜 코드로 분류된 값은 코드에 유지합니다.

### 5.5 파일 배치·네이밍 마무리 (점진)

부록 19 §0의 “대규모 이동 금지, 기능 수정 범위 내 점진 개선” 원칙을 따르되, 해당 파일을 수정하는 시점에:

- `Facility/FacilityManagementUILogic.mlua`, `Exploration/Auto/AutoExplorationUILogic.mlua` → UI 폴더 규칙과 정렬(또는 “화면 코드는 도메인 폴더의 UI/ 하위” 규칙으로 컨벤션을 명문화해 현 배치를 공식화 — 둘 중 하나로 **규칙을 확정**하는 것이 핵심).
- `Market/TransferMarketStorageLogic` — Storage 역할 파일의 폴더 규칙(도메인 폴더 vs `Storage/`)도 동일하게 확정.
- `*CatalogLogic` 39개가 18개 폴더에 분산된 것은 “도메인 폴더 소유” 규칙으로 이미 일관 — 규칙을 부록 19에 한 줄 명문화만 하면 됨.

### 5.6 UI 공통화·중앙 스위치보드 완화 (선택)

- Resource HUD 렌더가 `HeadquartersUILogic:158-180`과 PresentationSupport에 중복 — 공용 helper로 수렴.
- `UIScreenCoordinatorLogic`의 `Route`(:109-217)는 action 문자열 → 화면 호출의 중앙 switch(outgoing 18). 2.1 해소 후에도 남는 장기 과제로, 화면별 핸들러 등록(레지스트리) 방식 전환을 검토. 당장은 `BuildManualReportText` 등 리포트 문자열 조립을 Projector/Presentation catalog로 내려 Coordinator를 얇게 유지.

---

## 6. 실행 순서와 검증 프로토콜

### 6.1 순서 요약

| Phase | 내용 | 규모(감) | 선행 조건 |
|---|---|---|---|
| 0 | 빈 폴더·고아 키·리터럴 4건·문서 현행화 | 반나절 | 없음 |
| 1 | 순환·상호 의존 6건 해소 | 2~3일 | Phase 0 무관, 즉시 가능 |
| 2 | 파사드 분해 6건 + 죽은 코드 정리 | 3~5일 | Phase 1 권장(같은 파일을 두 번 만지지 않도록) |
| 3 | 성능 최적화 5항목 | 2~4일 | 독립 진행 가능 |
| 4 | Bridge 분할·코덱 sunset·outbox 표준화·튜닝값 이관 | 기능 개발과 병행하는 중기 과제 | Phase 1~2 완료 권장 |

### 6.2 모든 Phase 공통 검증 (필수)

1. `node tools/msw/audit_release.cjs` → `ok=true` (Phase 0~2 완료 시점부터 상시 녹색 유지)
2. `node tools/msw/architecture_inventory.cjs --summary` → `largestClasses`/`highestCoupling`에 새 비대화 없음
3. Maker Stop → Refresh Workspace → **build Error/Warning 0**
4. Play → **runtime Error 0** + `ProjectReady` 로그
5. 공개 표면 변경(클래스 신설·메서드 이동·파일 삭제)은 `.codeblock` 재등록 후 대표 호출 로그까지 확인 (`EquipmentCatalogLogic` stale registry 사례 참조)
6. 화면 동작을 바꾼 경우 실제 Maker 입력으로 해당 흐름 1회 완주

### 6.3 회귀 방지 제안

- 이번 회귀(7/15 녹색 → 7/25 실패 36건)의 재발을 막으려면 **모든 구현 턴의 완료 조건에 `audit_release.cjs` 통과를 포함**하는 것을 작업 규칙(부록 19 리뷰 기준)에 명문화하는 것을 권장합니다.
- `audit_release`가 `@Event` 타입·부트스트랩 진입점을 dead-code로 오인하지 않도록 허용 목록을 정비하면 `zeroStaticIncoming` 판독 노이즈가 줄어듭니다.

---

## 7. 이번 검토에서 “문제 없음”으로 확인된 것 (재작업 불필요)

- 사용자 정의 상속 계층 없음 — 조합·DTO 기반 재사용 원칙 준수
- `OnUpdate` 구현 0건, 서버 도메인 Logic에 폴링 없음 (UI 타이머는 연출·카운트다운 목적)
- Application의 UoW 우회 저장 0건, Storage 역참조 0건, UI의 `_DataService` 직접 접근 0건
- 파일명=script명 100%, PascalCase 100%, 120자 초과 0, MyDesk 루트 파일 0
- CAS retry·시장 outbox·JSON 정규화(publish 경계 1회) 등 공유 저장 경계 설계 건전
- 헤드리스 전투 틱 루프 내 JSON encode/decode 없음

---

## 8. 2차 검토 (2026-07-25 오후) — 이행 검증 결과 및 후속 계획

> 1차 계획(§1~§6) 이행분에 대한 독립 재검증 결과입니다. 검증 방법: `audit_release.cjs` 재실행, 수정 커밋 3개(`79c9902`·`3bebc0d`·`80b4668`) diff 전수 확인, 성능·정합성 핫패스 코드 직독, Maker Refresh → build 로그 → Play → runtime 로그 확인.

### 8.1 이행 검증 결과 (통과)

| 항목 | 결과 |
|---|---|
| 릴리스 게이트 | `ok=true` — SCC 0 · mutual 0 · 레이어 위반 0 · 예산 초과 0 · 리터럴 0 · 고아 키 0 (1차 검토 시 36건 → 0건) |
| 감사 도구 무결성 | `audit_release.cjs` 미변조. `architecture_inventory.cjs`에는 §6.3에서 권장한 `@Event`/부트스트랩 허용 목록만 추가됨 — 정당한 변경 |
| 죽은 코드 | `Combat/Monster·MonsterAttack·PlayerAttack·PlayerHit`, `UIPopup`, `UIToast`, `PublicSnapshotPoolLogic`, `FoundationCatalogLogic` 삭제 확인 |
| 폴더 정리 | 빈 셸 폴더 삭제 확인. `SupportA/B` → `MapGraphPresenter`/`RequestPollSupport` 책임형 이름 재편 확인 |
| 파사드 분해 | `ExpeditionPresentationUILogic` 1064→898줄, `ManualExplorationUILogic` 821줄, `HeadquartersUILogic` → AlliancePresenter 분리 등 신규 leaf 12+개 — 계획서 명명 그대로 생성 |
| Phase 4 선반영 | Bridge 도메인 분할 8클래스(`GameRequestBridge{Alliance,Character,Endgame,Exploration,Facility,Market,Season,Session}Logic`), `DurableOutboxPortLogic`, `PendingJobMarketOutboxLogic`, 코덱 sunset 정책(`LEGACY_CODEC_SUNSET_ENABLED` + rewrite threshold + alias prune 연동) 확인 |
| 성능(§4) | `GetDirective` 단일 행 no-copy API + 스코어링 경로 적용(4.1) · 타겟 선정 선형 비교로 통합(4.2) · nearest-target 팀 캐시(틱 시작 시 리셋) · `BuildReplayContext` 캐시+dirty 플래그(4.3) · FSM 타이머 데이터화(`MONSTER_FSM_UPDATE_SECONDS`) · 로그 게이트 9개 파일 적용(4.5) |
| 하드코딩 | 튜닝 후보 142 → 85건 (잔여는 의도적 예외로 문서화됨), 한국어 리터럴 0건 |
| 런타임 | Refresh 후 build Error 0 · Play 부팅 → `HOME_READY` 정상 · runtime 로그 143건 중 Error 0 |

### 8.2 P0 — 신규 발견 정합성 결함 (전투 스크래치 테이블, 최우선 수정)

§4.2의 "재사용 scratch 테이블" 최적화가 **테이블을 비우지 않고 재사용**하여 두 가지 결함이 생겼습니다. 둘 다 조용히 잘못된 전투 결과를 만들고(오류 로그 없음), **결정론 리플레이 계약을 깨뜨립니다**.

**결함 1 — `HeadlessCombatEffectLogic.ResolveDamageEffect` (18~68행) 잔존 키 오염**

`DamageEffectScratch`에 `for key, value in pairs(effect)`로 덮어쓰기만 하고 이전 호출의 키를 지우지 않습니다. DAMAGE 효과는 선택 필드가 많아(`element`, `elementShareBp`, `coefficientBp`, `precisionStatRateBpPerPoint`, `bonusStats`, `hitBonusBp`, `flatDamage`, `ambush`, `criticalBonusBp`, `targetEvasionIgnoreBp`, `ignorePhysicalReductionBp` 등) 키 구성이 다른 효과가 연속 처리되면 **이전 효과의 값이 다음 계산에 유입**됩니다. 예: 속성 스킬 다음의 평타가 그 속성·계수·보너스 스탯을 물려받음.

- **수정 방향**: 복사 전에 스크래치 테이블의 기존 키를 전부 제거하거나, DAMAGE 효과가 사용하는 필드 화이트리스트를 매 호출 명시적으로 대입(미존재 시 nil 대입 포함). 성능 이점은 유지됩니다.

**결함 2 — `BuildDamageDefender` (72~92행) 필드 누락**

임시 피해감소(`TEMP_DAMAGE_REDUCTION`) 활성 시 만드는 스크래치 defender가 `dodgeBp`·감소율·저항 필드만 복사하는데, 다운스트림 `CombatFormulaLogic:ApplyElementResistance`(143·147행)가 `defender.elementDefense`/`defender.element`를 읽습니다. 결과: **임시 피해감소 상태에서는 몬스터의 속성 약점/반감/무효가 전부 무시**됩니다.

- **수정 방향**: `elementDefense`, `element` 두 필드를 스크래치에 추가 복사. `CombatFormulaLogic`이 defender에서 읽는 필드 전수(`dodgeBp`, `physicalReductionBp`, `magicReductionBp`, `vulnerableBp`, `elementResistBp`, `fire/ice/electric/poisonResistBp`, `elementDefense`, `element`)와 복사 목록이 일치하는지 주석으로 계약 명시.

**공통 완료 기준**: ① 두 수정 반영 ✅ ② **회귀 픽스처 추가** ✅ — `tools/msw/combat_regression.cjs` + `audit_release.cjs` 연동 ③ 기존 전투 결과 픽스처와 시뮬 결과 일치(결정론 보존) ④ Play Error 0 ✅

**참고(경미, 같은 파일)**: nearest-target 캐시는 틱 시작 시에만 리셋되므로 같은 틱 내 이동 후 판정은 이동 전 기준입니다. 유닛 ≤6·틱 단위 시뮬 특성상 허용 가능하나, 위 회귀 픽스처가 커버하도록 케이스에 포함 권장.

### 8.3 P1 — 구조 마무리 (다음 작업 단위)

1. **Auto → Manual 파사드 재진입 잔존**: `AutoExplorationSimulationLogic`이 `_ManualExplorationLogic`을 15곳 이상 호출합니다(`GetNodeForRun`, `PrepareSquadEncounter`, `ApplyCommand`, `CreateRunWithRivals` 등). 순환은 아니므로 게이트는 통과하지만, §2.3의 "파사드는 외부 진입점 전용" 원칙 기준 미완입니다. Domain leaf(`ManualExplorationActivityDomainLogic`, `ExplorationRunQueryLogic`, `ManualExplorationNodeDomainLogic` 등) 직접 호출로 전환.
2. **내부 소비자의 전체 카탈로그 깊은 복사 잔존**: `AutoExplorationPolicyCatalogLogic:GetDirectiveForProfile`(691행)이 자기 데이터를 `GetDirectiveCatalog()`(전체 `CopyValue`)로 복사해 순회 — 내부는 `self.Directives` 직독으로 충분. `PendingJobSupportLogic`(19·257행)·`RivalEncounterPolicyLogic`(35행)의 검증/판독 경로도 존재성 확인만 필요하므로 `GetDirective(id) ~= nil` 또는 카운트 API로 대체. §4.4의 "경계에서만 복사" 계약을 이 세 곳에 적용.
3. **`GameRequestBridgeComponent` 크기 유지(953줄·89메서드)**: 도메인 Bridge 8개를 만들었지만 기존 컴포넌트가 위임 래퍼를 유지해 크기가 줄지 않았습니다. 클라이언트 호출부를 도메인 Bridge 직접 호출로 도메인 1개씩 이관 → 이관 완료된 도메인의 래퍼 메서드 삭제. 완료 기준: 컴포넌트에 `ValidateCaller`/응답 어댑터/미이관 도메인만 잔존.

### 8.4 P2 — 운영 예외 추적 (기한 관리)

1. **EPERM 잔여 폴더 메타데이터**: `Endgame/Phase12/13/14/15.directory`, `UI/Phase11.directory` — Maker 종료 후 수동 삭제 → Refresh로 재생성 확인. (헤더 "운영 게이트 예외" 항목의 실행)
2. **튜닝 후보 잔여 85건**: 의도적 유지로 분류됐으나, `hardcode_inventory.cjs --summary`의 `highestPriority` 상위부터 분기별로 재심사해 "운영자가 바꿀 값"이 새로 생기면 CSV로 이관.
3. **코덱 sunset 실행**: `LEGACY_CODEC_SUNSET_ENABLED` 활성 조건(rewrite 완료 비율)을 운영 지표로 모니터링, 2026-Q4 목표 창에서 레거시 디코더 + alias 행 물리 제거.

### 8.5 검증 프로토콜 보강 (§6.2에 추가)

이번 P0 결함은 게이트·빌드·런타임 로그 모두 통과한 상태에서 코드 직독으로만 발견됐습니다. 재발 방지로:

- **전투 결정론 회귀 픽스처를 상시 게이트에 편입**: 대표 시나리오(속성 스킬 혼합, 임시 버프/디버프, 보스전) 시드 고정 시뮬 결과 해시를 픽스처로 저장하고, 전투 코드 변경 시 해시 비교를 `audit_release.cjs` 또는 별도 `combat_regression.cjs`로 자동화.
- **스크래치/캐시 재사용 최적화 리뷰 규칙**: "재사용 테이블은 (a) 사용 필드 전수 초기화 (b) 반환값을 호출자가 보관하지 않음 (c) 재진입 없음" 3조건을 부록 19 리뷰 기준에 추가.

## 전투 전환 완료

- [x] Phase A 실제 mLua 결정론 픽스처 및 게이트
- [x] Phase B 서버 권위 평지 x축 콜라이더, 도발, 순간이동, cue-only 클라이언트
- [x] Phase C 기획/기술 계약 및 탐험 버전 leaf 현행화
