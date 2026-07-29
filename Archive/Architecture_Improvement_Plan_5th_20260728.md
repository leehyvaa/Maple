# DungeonExplorers 아키텍처 개선 계획서 (5차)

> **📦 아카이브 문서 (2026-07-28 보관).** F1~F15 전 항목이 집행 완료되어 실행 지시서로서의
> 수명이 종료됐다. **이 문서의 지시문을 재실행하지 말 것** — 대부분 이미 반영되어 있고,
> 인용된 지표는 전부 집행 이전 시점의 값이다.
>
> | 지금 봐야 할 곳 | 문서 |
> |---|---|
> | 구조 규칙 정본 | [`Docs/Architecture_Guide.md`](../Docs/Architecture_Guide.md) |
> | 최신 실측·미결 항목 | [`Docs/Architecture_Audit_Report.md`](../Docs/Architecture_Audit_Report.md) |
> | 배포·완료 판정 절차 | [`Docs/Operations/Release_Runbook.md`](../Docs/Operations/Release_Runbook.md) |
> | 후속 W1~W15 집행 기록 | [`Architecture_Remaining_Work_Plan_20260728.md`](Architecture_Remaining_Work_Plan_20260728.md) |
>
> 이 문서는 **왜 그렇게 바꿨는지(판단 근거·기각안·사고 기록)** 를 찾을 때만 읽는다.

작성 목적: 코드 수정 없이 **현재 구조를 전수 재검토**하고, 다른 AI/작업자가 그대로 집행할 수 있는 개선 계획을 남긴다.
이 문서는 실행 지시서이며, 여기에 실제 코드 패치는 포함하지 않는다.

- 기존 규칙 정본: [Architecture_Guide.md](../Docs/Architecture_Guide.md)
- 기존 감사 기록: [Architecture_Audit_Report.md](../Docs/Architecture_Audit_Report.md)
- 이전 회차 계획서: [Architecture_Improvement_Plan_old.md](Architecture_Improvement_Plan_old.md)

> **미착수 작업은 별 문서로 분리했다 (2026-07-27).**
> 이 문서가 1,170행으로 커져 신규 작업자가 "무엇이 남았는지"를 찾기 어려워졌다.
> 남은 작업만 실측값과 함께 독립 실행 가능한 형태로 재작성한 지시서:
> **[Architecture_Remaining_Work_Plan_20260728.md](Architecture_Remaining_Work_Plan_20260728.md)** (W1~W15).
> 신규 작업은 그 문서를 정본으로 삼고, 이 문서는 **배경 근거**로 참조한다.
> 두 문서의 숫자가 다르면 재측정 시점이 늦은 쪽(= 분리 문서)이 맞다.

---

## 0. 측정 기준선 (이 문서 작성 시점 실측)

| 항목 | 값 | 출처 |
|---|---:|---|
| `audit_release.cjs` | `ok=true`, `failures: []` | 실행 결과 |
| 감사 그래프 (주석·문자열 제거 후) | classes 254 / edges **1063** (raw 1178) / mutual 0 / scc 0 | Phase 0 F13 적용 |
| `class_roles.csv` | **254행** 등록 (`ROLE_UNREGISTERED` 게이트) | `tools/msw/class_roles.csv` |
| `FACADE_OR_SERVICE` 폴백 | **73** (이전 추론 102) | SUPPORT/LOADER/FIXTURE/VALIDATOR 분리 |
| `any s` 주입 | **117** 파라미터 / **328** 필드 대입 / **27** support 엣지 | Phase 0 기준선 |
| 메서드 라인 예산 | 최대 **584**줄, 80줄 초과 **94**건 (경고) | `METHOD_LINE_BUDGET` |
| UI 엔티티 | `ManualExplorationUI.ui` **1598** (경고) | `UI_STATIC_SLOT_BUDGET` |
| `.mlua` / `.codeblock` | 254 / 254 (쌍 일치) | 같음 |
| mlua 총 줄 수 | 75,864줄 (RootDesk 전체 88,002줄) | 파일 스캔 |
| 총 메서드 | 3,502개 | 파일 스캔 |
| `@Logic` / `@Component` | 241 / 12 | 파일 스캔 |
| `.ui` | 16파일 / 8.7MB / 엔티티 1,690개 | UIBuilder `listEntities` |
| `.userdataset` / `.csv` | 144 / 145, manifest 144행 | 감사 결과 |
| 하드코딩 튜닝 후보 | 216건 (문서상 최근 기준 85건) | `hardcode_inventory.cjs --summary` |

### 0.1 Phase 1~5 마감 실측 (2026-07-26)

| 지표 | 목표 | 실측 |
|---|---:|---:|
| `audit_release.cjs` | `ok=true` | `ok=true`, `failures=[]` |
| `selfInjectionParam` / `selfInjectionWrite` | 0 | 0 / 0 |
| `methodLineBudgetMax` | ≤200 | 196 |
| `hotPathCatalogLookup` | ≤50 | 5 |
| `silentValidationBail` | 0 | 0 |
| `manualExplorationUiEntities` | ≤300 | 123 |
| `combat_regression.cjs` | 무회귀 | `ok=true` |

> ⚠️ **위 0.1 표는 신뢰할 수 없다.** 2026-07-26 독립 검증 결과, 이 수치 중 5개는 검출기 결함으로 인한 오측정이며 같은 시점의 Maker 빌드는 깨져 있었다.
> 실제 상태와 복구 절차는 **[§9 Phase R](#9-phase-r--복구-단계-최우선-2026-07-26-검증-결과)** 를 정본으로 본다. Phase 4·5 신규 착수는 Phase R 완료까지 동결.
| Domain fixture | ≥30건 | 34건 (`DomainFixtureData.csv`) |
| 클래스 / 엣지 (stripped) | scc=0 | 262 / 1103, scc=0 |

**런타임 회귀 수정 (리팩터 분해 부산물)**:
1. `ManualExplorationRunDomainLogic` — `dofor` 중복 for 루프
2. `DungeonContentRepositoryLoaderLogic` — `BuildEventCatalog`에 `eventPoolData` 파라미터 누락
3. `DungeonCatalogLoaderLogic` — `SupportParseGraphCatalog`/`SupportParseEnvironmentCatalog` 반환값 누락
4. `DungeonCatalogLogic` — `ReloadAndValidate()` 별칭 추가
5. `MonetizationCatalogLogic` — `LoadShopProductCatalog` 미선언 `walletDefaults`
6. `ManualExplorationPresentationCatalogLogic` — `for` 루프 헤더 누락

**중요한 해석**: 정적 게이트는 전부 초록불이다. 아래 발견 사항들은 "게이트가 놓치고 있는 것" 또는 "게이트가 측정하지 않는 축"에 집중한다.
즉 이 계획서의 1순위는 코드 리팩터가 아니라 **게이트가 실제 구조를 반영하게 만드는 일**이다.

> **Phase 0 진행 (2026-07-26)**: `tools/msw/lib/audit_mlua_extract.cjs`, `audit_roles.cjs`, `audit_phase0.cjs`, `class_roles.csv`(254행), `presentation_topics.csv`, `audit_baseline.json` 추가. `audit_release.cjs`에 Phase 0 메트릭·경고 출력 통합. `probe.txt`·`Mislocated/` 제거. **다음: Phase 1 (F1 캡슐화)**.

> **Phase 1 진행 (2026-07-26)**: `ExplorationRuleCatalogLoaderLogic` → `BuildCatalog()` Pattern A, `ExplorationRuleCatalogParseLogic` 분리(SCC 방지). `selfInjectionParam` 83→82, `selfInjectionWrite` 308→288. **잔여**: DungeonCatalog, PendingJob/PlayerRunState, Settlement/Endgame/SharedEndgame, UI Support 8파일.

> **Phase 2 진행 (2026-07-26)**: `RootDesk/MyDesk/Testing/` + `DomainFixtureData.csv` + `TestingFixtureRunnerLogic` 추가. ExplorationRuleCatalogLoader bail 지점에 `ValidationResult` 코드 부여. **잔여**: DungeonCatalogLoader ValidationResult, fixture 30건 확대.

> **Phase 3 진행 (2026-07-26)**: `BuildCatalog` → `BuildThemeCore`/`BuildExhaustionBands`/`BuildWeeklyModifiers` 분해. `PlayerResourceSupportLogic:BuildRefreshEnergy` + Component 위임. **잔여**: 나머지 god method 분해.

> **Phase 4 진행 (2026-07-26)**: `HeadlessCombatUnitTargetLogic.BuildUnits` 루프 불변 카탈로그 호이스팅. **F7 계획**: `ManualExplorationUI.ui` 1598엔티티 → 노드/엣지 프리팹 1개+런타임 복제+오브젝트 풀(Phase 4 후속 배치, UIBuilder `injectBindings` 필수).

> **Phase 4 완료 (2026-07-26, 2026-07-28 재검증)**: F8 `hotPathCatalogLookup` 5. F7 `ManualExplorationUI.ui` 799→123 엔티티 (프리팹+풀). `countUiEntities`를 `ContentProto.Entities.length` 기준으로 수정. 2026-07-28에는 기준선 123/173을 실패 예산으로 연결하고 Maker에서 세 prefab 유효성 + 동일 키 재사용을 확인했다.

> **Phase 5 진행 (2026-07-26)**: F6 `ResetSession` 14개 UILogic + `UIScreenCoordinatorLogic:ResetUiSessions()`. F10 `probe.txt`/`Mislocated/` 제거, `.builder-work/` ignore. 게이트 승격: UI>300·ResetSession 실패화. F9 폴더 재배치·F10-c `tools/msw` 4분류는 후속 커밋(1폴더=1커밋 규칙).

> **Phase 1 완료 (2026-07-26)**: `selfInjectionParam=0`, `selfInjectionWrite=0`. Pattern A/B 전환 완료. `audit_release.cjs` `ok=true`.

> **Phase 2 완료 (2026-07-26)**: `Testing/` + `DomainFixtureData.csv` 34건 + `TestingFixtureRunnerLogic`. 로더 `ValidationResult` + `silentValidationBail=0`.

> **Phase 3 완료 (2026-07-26)**: `methodLineBudgetMax=196` (≤200). `combat_regression.cjs` 무회귀. God method 분해 완료.

> **Phase 4 완료 (2026-07-26)**: `hotPathCatalogLookup=5` (≤50). `ManualExplorationUI.ui` 123 엔티티 (≤300). 프리팹+풀 동적화.

> **Phase 5 완료 (2026-07-26)**: F6 `ResetSession` + Coordinator. F9 `Shared/`·도메인 레이어 서브폴더. 게이트 승격 완료. **후속(계획서 명시)**: F2 클래스 rename 76건, F10-c `tools/msw` 4분류, F5 폴링 허용목록. F15 코덱 sunset은 2026-07-28 완료했다.

> **런타임 검증 (2026-07-26)**: Maker Play — `DE-PH7 CATALOG_OK`, `DE-MONETIZATION-CATALOG READY`, `DE-PH10 STARTUP_CONTENT_OK`, `DE-DATA MANUAL_PRESENTATION_RULES_OK`. 리팩터 회귀 버그 5건 수정(아래 §0.1).

---

## 1. 종합 평가

| 축 | 평가 | 근거 |
|---|:--:|---|
| 레이어 규율 (UI→Bridge→App→Domain→Catalog) | 상 | 명시 규칙 + 실행 가능한 게이트가 존재하고 실제로 통과 |
| 데이터/코드 분리 (CSV 단일 진실 원천) | 상 | 144개 typed dataset + manifest + 원자 로드 + 방어적 복사 |
| 상속 남용 회피 | 상 | 사용자 상속 계층 0, 조합 기반 |
| 클래스 단위 응집 | 중 | 파일은 잘게 쪼개졌으나 책임이 아니라 **줄 수 기준**으로 쪼개진 흔적 |
| 캡슐화 | **하** | `any s` self 주입 117건, 외부에서 facade 필드 직접 대입 19파일 |
| 메서드 단위 복잡도 | **하** | 587줄 / 420줄 / 389줄 메서드 존재, 게이트 규칙 없음 |
| 실패 진단성 | **하** | 무로그 `return false` 44건짜리 로더 존재 |
| 폴더 구조 일관성 | 중하 | 도메인 축과 레이어 축 혼재, 문서와 실제 불일치 |
| 런타임 최적화 | 중하 | 루프 내 카탈로그 조회 257건, 딥카피 게터, 정적 UI 799엔티티 |
| 자동 회귀 테스트 | **하** | 도메인/정책 순수 로직에 대한 테스트 자산 사실상 없음 |

한 문장 요약: **레이어와 데이터 소유권은 모범적인데, "클래스 안"의 품질(캡슐화·메서드 크기·실패 계약)과 "게이트가 보지 않는 결합"이 부채로 쌓였다.**

---

## 2. 발견 사항

각 항목은 `증거 → 왜 문제인가 → 개선 방향 → 완료 판정` 형식이다. ID는 이후 로드맵에서 참조한다.

### F1. `any s` self 주입 — 캡슐화 붕괴 + 감사 사각지대 (심각도: 최상)

**증거**

- `any s`를 첫 인자로 받는 메서드 **117개**. `Support*` 계열 전반.
- 그중 **19개 파일**이 주입받은 `s`의 필드에 직접 대입한다. 상위:
  - `Exploration/UI/ManualExplorationMapGraphPresenterLogic.mlua` — 54건 (`s.SessionActive`, `s.PendingCommand`, `s.RequestDeadline` …)
  - `Exploration/UI/ManualExplorationRequestPollSupportLogic.mlua` — 54건
  - `UI/ExpeditionDispatchLifecycleSupportLogic.mlua` — 42건
  - `Presentation/ExpeditionPresentationSupportLogic.mlua` — 32건
  - `UI/ExpeditionMaintenanceInteractionSupportLogic.mlua` — 25건
  - `Exploration/Catalog/ExplorationRuleCatalogLoaderLogic.mlua` — 20건
  - `UI/ExpeditionMaintenanceLifecycleSupportLogic.mlua` — 20건
  - 외 12파일
- 역방향 호출까지 있다. `ExplorationRuleCatalogLogic:EnsureLoaded()` → `_ExplorationRuleCatalogLoaderLogic:SupportEnsureLoaded(self)` → 로더 내부에서 `s:ParseThemeRules(...)`, `s:ParseGradeRules(...)`를 **되호출**하고 `s.Themes = …`로 **되기입**한다.

**왜 문제인가**

1. **타입 계약이 `any`로 소거된다.** 로더는 카탈로그의 필드명 20개와 메서드 6개에 의존하지만, 어디에도 그 계약이 선언돼 있지 않다. 카탈로그 쪽 필드 하나를 rename하면 컴파일 에러가 아니라 런타임 nil이 된다.
2. **감사 그래프가 이 결합을 못 본다.** `audit_release.cjs`의 의존 추출은 `_([A-Za-z0-9_]+(?:Logic|Component))` 토큰 스캔이다. 로더는 카탈로그를 `_ExplorationRuleCatalogLogic`이라는 이름으로 부르지 않고 `s`로 부르므로 **로더→카탈로그 엣지가 기록되지 않는다.** 따라서 보고서의 `mutual=0`, `scc=0`은 "런타임 양방향 결합이 없다"는 뜻이 아니다. 최소 위 19파일 전부가 이 사각지대에 있다.
3. **God object가 사라진 게 아니라 "상태는 facade, 행동은 leaf"로 분리됐다.** 응집이 아니라 줄 수만 이동했다. `ExpeditionMaintenanceUILogic`은 프로퍼티 145개를 보유한 채 메서드 본문 대부분을 4개 Support로 내보냈다.

**개선 방향** (우선순위대로 3패턴)

- **패턴 A (선호) — 반환값 기반 상태 교체**: leaf는 `s`를 받지 않고 순수 입력만 받아 결과 테이블을 반환한다. facade가 자기 필드에 대입한다.
  `SupportEnsureLoaded(any s)` → `BuildCatalog(table rawTables) : table|nil` + facade의 `EnsureLoaded()`가 `self.Themes = result.Themes` 수행.
  로더가 `s:Parse*`를 되호출하는 문제도 같이 해소된다 — 파서를 로더 쪽으로 이동시킨다.
- **패턴 B — 상태 소유권을 leaf로 완전 이관**: UI Support 계열에 적합. 세션 상태(`s.SessionActive`, `s.PendingCommand` …)를 Support가 소유하고, facade는 `.ui` UUID 바인딩과 공개 메서드 표면만 남긴다.
- **패턴 C — 불가피한 경우 명시 계약**: 주입이 남아야 하면 `any s` 대신 **문서화된 컨텍스트 DTO**(`table ctx`)를 넘기고, 필드 목록을 facade의 단일 `BuildContext()`에서만 생성한다. 그리고 F2의 게이트 규칙으로 `any s` 신규 도입을 차단한다.

**완료 판정**: `any s` 파라미터 0건, 주입 객체 필드 대입(`^\s*s\.\w+\s*=`) 0건, 신규 도입을 막는 감사 규칙 존재.

---

### F2. 역할 분류의 40% 폴백 버킷 — 레이어 규칙이 절반에 미적용 (심각도: 최상)

**증거**

- `architecture_inventory.cjs` / `audit_release.cjs`의 `roleOf()`는 **클래스명 접미사 정규식**만 본다. 매칭 실패 시 `FACADE_OR_SERVICE`로 떨어진다.
- 실제 분포: `FACADE_OR_SERVICE` **102 / 254 (40%)**. 이어서 CATALOG 39, DOMAIN 28, POLICY 24, PRESENTATION 15, UI 14, APPLICATION 11, COMPONENT 8, REPOSITORY 5, AGGREGATE 3, STORAGE 3, BRIDGE 1, REGISTRY 1.
- 폴백 버킷의 실제 구성원 예: `HeadlessCombatEffectLogic`(675줄), `SettlementLogic`(673줄), `ContentValidatorLogic`(661줄), `AutoExplorationDecisionLogic`(619줄), `ExplorationRuleCatalogLoaderLogic`(597줄), `HeadlessCombatUnitTargetLogic`(563줄), `CombatDeterminismFixtureLogic`(674줄), 그리고 `*SupportLogic` 전량.

**왜 문제인가**

`audit_release.cjs`의 `LAYER_DIRECTION` / `APPLICATION_PEER` / `DOMAIN_ENTITY_ACCESS` / `DIRECT_DATA_SERVICE` 규칙은 **모두 접미사 정규식으로 발동한다.**
따라서 `FACADE_OR_SERVICE` 102개 클래스는

- 어떤 계층을 호출해도 `LAYER_DIRECTION` 위반이 되지 않고,
- 예산은 일괄 750줄/50메서드라는 느슨한 기본값을 받고,
- 문서(`Architecture_Guide.md` §4 의존성 허용표)에 대응 행조차 없다.

즉 "단방향 구조"라는 계약이 **코드의 60%에만 강제**되고 있다. `SettlementLogic`이 `AutoExplorationDecisionLogic`을 부르는 것이 옳은지 게이트는 판단하지 않는다.

**개선 방향**

1. **역할을 이름 추론에서 명시 선언으로 전환.** `Docs/` 또는 `tools/msw/`에 `class_roles.csv`(`className, role, owner, note`)를 두고, 게이트는 여기서 역할을 읽는다. **미등록 클래스는 게이트 실패**(`ROLE_UNREGISTERED`).
2. 그 전 단계로 **폴백 버킷을 해체**한다. 현재 102개를 다음 정식 역할로 재분류하고 접미사 규약을 확정:
   - `SUPPORT` — `*SupportLogic`. 허용 의존: 자신을 소유한 facade가 허용하는 것과 동일. facade 역참조 금지.
   - `LOADER` — `*LoaderLogic`. 허용 의존: `_DataService` 계열 + 검증 helper. 소비자 역참조 금지.
   - `FIXTURE` — `*FixtureLogic`. 프로덕션 경로에서 호출 금지.
   - `VALIDATOR` — `*ValidatorLogic`.
   - 나머지는 실제 책임에 맞는 기존 역할 접미사로 **rename**.
3. 역할별 의존 허용표를 `Architecture_Guide.md` §4에 추가하고, 게이트가 그 표를 그대로 읽게 한다(표와 코드의 이중 관리 금지).

**⚠ 리스크**: 클래스 rename은 **공개 표면 변경**이다. `.mlua` 이름 변경 → Maker가 재import해 `.codeblock`을 재등록해야 하고, 호출부 전량(`_OldName` 토큰)과 `.ui` 바인딩을 함께 갱신해야 한다. 1커밋당 1클래스, Refresh + Play + positive log 확인까지를 한 단위로 묶는다.

**완료 판정**: `roleCounts`에 `FACADE_OR_SERVICE` 0. `class_roles.csv` 254행. 역할별 의존 허용표가 게이트에서 실행됨.

---

### F3. 클래스 예산은 통과하지만 메서드 크기에는 규칙이 없다 (심각도: 상)

**증거** — 단일 메서드 줄 수 상위:

| 줄 수 | 메서드 | 파일 |
|---:|---|---|
| 587 | `SupportEnsureLoaded` | `Exploration/Catalog/ExplorationRuleCatalogLoaderLogic.mlua` |
| 420 | `SupportLoadAndValidate` | `Exploration/Catalog/DungeonCatalogLoaderLogic.mlua` |
| 389 | `ApplyEffect` | `Combat/HeadlessCombatEffectLogic.mlua` |
| 380 | `StepUnits` | `Combat/HeadlessCombatActionLogic.mlua` |
| 353 | `EnsureLoaded` | `Alliance/AllianceCatalogLogic.mlua` |
| 344 | `SupportLoadDungeonContent` | `Catalog/DungeonContentRepositoryLoaderLogic.mlua` |
| 320 | `EnsureLoaded` | `Character/CharacterGenerationCatalogLogic.mlua` |
| 320 | `EnsureLoaded` | `Season/MonetizationCatalogLogic.mlua` |
| 313 | `EnsureLoaded` | `Skill/SkillGrowthRuleCatalogLogic.mlua` |
| 293 | `EnsureLoaded` | `Exploration/Presentation/ManualExplorationPresentationCatalogLogic.mlua` |

파일당 평균 줄/메서드 상위: `ExplorationRuleCatalogLoaderLogic` 597/2 = **298**, `DungeonCatalogLoaderLogic` 550/3 = 183, `DungeonContentRepositoryLoaderLogic` 354/2 = 177, `PlayerRunStateSupportLogic` 442/4 = 111.

**왜 문제인가**

`audit_release.cjs`의 `classBudgets`는 **파일 줄 수와 메서드 개수**만 본다. 메서드 개수가 적으면 예산은 오히려 여유가 생긴다.
결과적으로 "God object 분해"가 **God method 생성**으로 최적화됐다. 597줄 파일에 메서드가 2개면 예산상 완벽하지만, 실제로는 프로젝트에서 가장 리뷰하기 어려운 코드다.
`EnsureLoaded` 계열 10개가 전부 250~590줄인 것은 우연이 아니라 구조적 패턴이다 — "N개 테이블을 원자적으로 로드"라는 요구가 한 메서드에 눌려 있다.

**개선 방향**

1. 게이트에 **메서드 라인 예산** 추가: 기본 80줄, 로더/시뮬레이션은 별도 예외 표로 관리하되 상한 150줄. 초과 시 `METHOD_LINE_BUDGET`.
2. `EnsureLoaded` 계열을 **"테이블 1개 = 파서 메서드 1개 = 검증 메서드 1개"** 규칙으로 분해. `EnsureLoaded`는 파서 호출 → nil 검사 → 원자 게시 3단계만 남긴다.
   `ExplorationRuleCatalogLogic`은 이미 `ParseThemeRules` / `ParseElementRules` / `ParseTerrainRules` / `ParseGradeRules`를 분리해 뒀다 — 나머지 11개 테이블(exhaustion / weekly / number / difficulty / miniGame / closure / action / trace / statBand …)도 같은 형태로 맞추면 587줄이 자연히 해체된다. **패턴이 이미 있으므로 새 설계가 필요 없다.**
3. `ApplyEffect`(389줄), `StepUnits`(380줄)은 효과 종류/유닛 단계별 Strategy 분기로 쪼갠다. 결정론 계약이 걸린 코드이므로 분해 전후 `combat_regression.cjs` 결과가 **바이트 단위로 동일**해야 한다.

**완료 판정**: 200줄 초과 메서드 0개, `METHOD_LINE_BUDGET` 규칙 가동, `combat_regression.cjs` 무회귀.

---

### F4. 검증 실패의 원인을 알 수 없다 (심각도: 상)

**증거**

| 파일 | `return false` | `return nil` | `log_error` |
|---|---:|---:|---:|
| `Exploration/Catalog/ExplorationRuleCatalogLoaderLogic.mlua` | **44** | 0 | **0** |
| `Catalog/DungeonContentRepositoryLoaderLogic.mlua` | 29 | 0 | 6 |
| `Alliance/AllianceCatalogLogic.mlua` | 3 | 9 | 1 |

- 프로젝트 전역: 결과 객체형 실패 `ok = false` **950건**, 센티널형 실패 `return nil` **482건**, `resultCode` 7건, `pcall` 7건.
- `ExplorationRuleCatalogLoaderLogic`은 15개 데이터셋을 검증하면서 44개 지점에서 조용히 `false`를 반환하고, 상위 `ExplorationRuleCatalogLogic:OnBeginPlay()`가 남기는 로그는 단 하나다: `DE-DATA EXPLORATION_RULE_CATALOG_INVALID`.

**왜 문제인가**

CSV 한 셀을 잘못 편집하면 → 카탈로그 로드 실패 → readiness 실패 → 게임 부팅 불가. 그런데 로그는 "exploration rule catalog invalid" 한 줄이다.
**어느 표, 몇 번째 행, 어느 열이 왜 거부됐는지 알 수 없다.** 운영자/기획자가 CSV를 직접 편집하는 것이 이 프로젝트의 핵심 설계인데, 그 편집의 피드백 루프가 끊겨 있다. 이건 코드 품질 문제가 아니라 **운영 가능성 문제**다.

또 실패 표현이 두 규약으로 갈려 있어(`ok=false` 결과 객체 vs `nil` 센티널) 호출부가 `if x == nil` 과 `if not r.ok` 를 섞어 쓴다. 센티널은 실패 이유를 담지 못한다.

**개선 방향**

1. **공통 검증 결과 계약** 도입: `{ ok = boolean, code = string, dataSet = string, row = integer, column = string }`.
   Catalog/Loader의 모든 bail 지점이 `code`를 부여한다. 코드 문자열은 이미 프로젝트가 쓰는 `DE-DATA <NAME>_INVALID` 계열과 접두사를 맞춘다.
2. **게이트 규칙**: Catalog/Loader/Validator 역할 클래스에서 `bail 지점 수 > 진단 로그 지점 수`면 실패(`SILENT_VALIDATION_BAIL`). 최소한 표/행 정보 없는 bail을 새로 늘리지 못하게 한다.
3. **센티널 → 결과 객체 통일**: 새 코드는 결과 객체만. 기존 482건은 F4 범위에서 전량 바꾸지 않고, "Catalog/Loader 계층 우선 → Domain/Policy는 순수 계산이므로 nil 허용" 식으로 경계를 문서화한다. (전량 교체는 비용 대비 효과가 낮다.)
4. 실패 코드 목록을 `SystemTextData.csv` 또는 전용 `ValidationCodeData.csv`에 등록해 운영자가 코드 → 원인 해설을 찾을 수 있게 한다.

**완료 판정**: 로더 계층 bail 지점 100%에 코드 부여, 실패 로그에 `dataSet`/`row` 포함, `SILENT_VALIDATION_BAIL` 규칙 가동.

---

### F5. 이벤트 버스 결합이 그래프에 없다 + 폴링/이벤트 이중 모델 (심각도: 중상)

**증거**

- `UI/UIPresentationEventBusLogic.mlua`(63줄)는 `REQUEST_RESULT` / `CHARACTER_META_RESULT` 등 **문자열 topic** 기반 pub/sub이다. 발행자와 구독자 사이에 클래스 토큰 의존이 없으므로 감사 그래프에 엣지가 생기지 않는다.
- `Architecture_Guide.md`는 "화면은 전역 sequence를 polling하지 않고 topic/operation을 구독한다"고 명시하고, 게이트도 `UI_RESPONSE_SEQUENCE_POLLING`으로 `ResultSequence`/`ClientSequence` 재도입을 막는다.
- 그런데 실제로는 타이머 폴링이 남아 있다:
  - `Exploration/Auto/AutoExplorationUILogic.mlua` — `_TimerService:SetTimerRepeat(self.Poll, _UIPresentationRuleCatalogLogic:GetNumber("AUTO_POLL_INTERVAL_SECONDS"), 0)`
  - `Exploration/UI/ManualExplorationRequestPollSupportLogic.mlua` — `SupportPoll(any s)`

**왜 문제인가**

1. 이벤트 경유 순환(A가 발행 → B가 구독 → B가 발행 → A가 구독)이 생겨도 `scc=0`이 유지된다. 즉 순환 금지 계약에 구멍이 있다.
2. topic 문자열 오타는 컴파일/게이트 어디에서도 안 잡히고, "아무 일도 안 일어남"으로 나타난다 (MSW의 대표적 silent failure 형태).
3. 이벤트로 통일했다는 문서와 폴링이 남은 코드가 불일치 → 신규 화면 작성자가 어느 쪽을 따라야 할지 모른다. 폴링은 서버 요청/CPU를 상시 소모한다.

**개선 방향**

1. **topic 레지스트리** 도입: `UIPresentationTopicData.csv`(`topicId, publisherRole, payloadShape, note`). 발행/구독 모두 레지스트리 키만 사용.
2. 게이트에 정적 추출 추가: `Publish("X")` / `Subscribe("X")` 문자열을 파싱해 (a) 미등록 topic 실패(`TOPIC_UNREGISTERED`), (b) 구독자 없는 topic 실패(`TOPIC_ORPHAN` — 이미 locale key에 쓰는 고아 검사와 같은 패턴), (c) **발행→구독 엣지를 의존 그래프에 합산**해 SCC 검사에 포함.
3. 폴링 정책을 하나로 결정한다. 권장: 이벤트 우선, 폴링은 "서버가 이벤트를 낼 수 없는 장기 작업 진행률" 한정으로 허용하고 허용 목록을 게이트에 명시. 현재 2곳을 그 목록에 넣거나 이벤트로 이관.

**완료 판정**: topic 100% 레지스트리 등록, 고아 topic 0, 이벤트 엣지 포함 후에도 `scc=0`, 폴링 사용처가 허용 목록과 정확히 일치.

---

### F6. 241 `@Logic` / 12 `@Component` — 세션·맵 단위 리셋 계약이 없다 (심각도: 중상, 확장 시 상)

**증거**

- `@Logic` 241개, `@Component` 12개. UI 화면 14개가 **전부** `@Logic`이다.
- 프로퍼티 보유량: `ExpeditionMaintenanceUILogic` **145개**, `ManualExplorationUILogic` 106개, `ExpeditionPresentationUILogic` 104개, `HeadquartersUILogic` 65개, `ExpeditionDispatchUILogic` 61개, `FacilityManagementUILogic` 57개.
- MSW 규약(AGENTS.md / `msw-general`): `@Logic`은 **월드 세션 1회 생성, 모든 맵 전환을 넘어 생존**하며 `OnMapEnter` / `OnMapLeave`가 **발동하지 않는다**. `OnEndPlay`도 맵 변경 시가 아니라 월드 세션 종료 시에만 온다.
- 현재 `map/`에는 `map01.map` 하나뿐(MapleTile, `TileMapMode=0`)이라 맵 전환이 없다.

**왜 문제인가**

지금은 단일 맵이라 증상이 없다. 하지만 상태 145개를 든 싱글턴이 14개 있고, 그 상태를 리셋할 엔진 훅이 존재하지 않는다. 맵을 하나만 추가하는 순간

- 이전 세션의 `SelectedCharacterId`, `PendingDismantleItemId`, `ReturnRoute`, `AvatarSettleTimerId` 같은 값이 살아남고,
- `HeadquartersUILogic.OnEndPlay`(173줄)에 있는 정리 로직이 호출되지 않고,
- 타이머 ID가 유실돼 leak된다.

`audit_release.cjs`의 `TIMER_CLEANUP` 규칙은 "파일에 `SetTimerRepeat`가 있으면 `ClearTimer`도 있어야 한다"는 **파일 단위** 검사라 이 상황을 못 잡는다.

**개선 방향**

1. **화면 상태 리셋 규약 도입**: 모든 `*UILogic`에 `ResetSession()`(ClientOnly)을 의무화하고, 프로퍼티 초기화·타이머 해제·핸들러 해제를 한곳에 모은다. 게이트: `UILogic`인데 `ResetSession`이 없으면 실패(`UI_SESSION_RESET_MISSING`).
2. 화면 진입/이탈 시점을 `UIScreenCoordinatorLogic`이 단일 소유하게 하고(현재도 화면 전환 소유자), 좌표계 전환 시 `ResetSession()`을 호출한다. 즉 엔진 훅이 없는 문제를 **애플리케이션 레벨 훅으로 대체**한다.
3. 맵을 추가할 계획이 있다면, 맵 수명 상태는 `@Logic`이 아니라 **맵 엔티티 `@Component`** 로 옮긴다(AGENTS.md의 스코프 선택 표 그대로).
4. 타이머 소유권 검사를 파일 단위에서 **타이머 프로퍼티 단위**로 강화: `*TimerId` 프로퍼티마다 `ClearTimer` 경로가 존재하는지 확인.

**완료 판정**: 모든 `*UILogic`에 `ResetSession()` 존재 + Coordinator가 호출, `*TimerId` 프로퍼티 전부에 해제 경로 확인, 2번째 맵 추가 시나리오로 1회 검증.

---

### F7. UI 자산을 정적으로 대량 저작하고 있다 (심각도: 상 — 유지보수 + 클라이언트 로드)

**증거**

| `.ui` | 크기 | 엔티티 |
|---|---:|---:|
| `ManualExplorationUI.ui` | **3,791KB** | **799** |
| `ExpeditionMaintenanceUI.ui` | 1,108KB | 173 |
| `ExpeditionDispatchUI.ui` | 930KB | 170 |
| `HeadquartersUI.ui` | 780KB | 144 |
| `ExpeditionPresentationUI.ui` | 474KB | 105 |
| 그 외 11개 | 합 1,624KB | 합 299 |
| **합계** | **8.7MB** | **1,690** |

`ManualExplorationUI.ui` 799 엔티티의 내부 구성(경로에서 숫자를 `#`로 치환해 집계):

- `MapPanel/EdgeLayer/Edge#` — **120개**
- `MapPanel/NodeLayer/N#` + 자식 9종(`Visual`, `Label`, `TypeBadge`, `TypeBadge/TypeText`, `Current`, `Ready`, `Visited`, `Occluder`) — **59 × 9 = 531개**
- `MapPanel/RivalLayer/P#` + 자식 4종 — 7 × 5 = 35개
- 나머지 실제 고유 위젯 — 약 113개

즉 **799개 중 686개(86%)가 반복 슬롯의 정적 복제**다. 그리고 노드 개수는 데이터가 정한다 — `DungeonCatalogLogic`이 `_ExplorationRuleCatalogLogic:GetInteger("DUNGEON_RUNTIME_EXPANSION_NODE_START"/"..._END")`로 런타임 그래프를 만든다.

**왜 문제인가**

1. **유지보수**: 노드 배지 색 하나를 바꾸면 빌더 스크립트가 59벌을 수정해야 한다. 노드 자식 구조를 하나 추가하면 +59 엔티티. "데이터가 정하는 개수"를 UI가 하드 저작하고 있어 CSV 단일 진실 원천 원칙과 정면으로 어긋난다.
2. **클라이언트 로드**: MSW는 `.ui` 그룹 트리를 로드 시 인스턴스화한다. 화면 하나에 799 엔티티는 진입 지연·메모리 상주 비용으로 직결된다. 모바일이 타깃이면 특히 그렇다.
3. **리뷰 불가**: 3.79MB JSON은 diff가 의미를 잃는다(빌더 경유라 안전하긴 하나, 변경 규모를 사람이 확인할 수 없다).

**개선 방향**

1. 노드/엣지/라이벌 마커를 **프리팹 1개 + 런타임 복제**로 전환. 최대 개수는 `DUNGEON_RUNTIME_EXPANSION_NODE_END`에서 읽어 결정하고, 필요 개수만 활성화(현재도 `Enable` 토글로 제어하고 있으므로 표현 로직 변경 폭은 작다).
2. 복제된 인스턴스는 **오브젝트 풀**로 재사용(던전 이동 시 파괴/재생성 금지).
3. 엣지 120개는 노드 인접 정보에서 파생되므로 **완전 파생 대상**이다. 정적 저작을 유지할 이유가 없다.
4. 다른 대형 `.ui`(Maintenance 173 / Dispatch 170 / HQ 144)도 같은 기준으로 반복 슬롯 비율을 먼저 측정한다. `ExpeditionDispatchLifecycleSupportLogic`이 `MemberButtons`, `MemberAvatarEntities`, `MemberNameEntities`, `MemberStateEntities`를 배열로 들고 있는 것이 반복 슬롯의 징후다.
5. 게이트: `.ui` 파일당 엔티티 상한(예: 300) + 동일 형태 반복 슬롯 상한(예: 12) 초과 시 실패(`UI_STATIC_SLOT_BUDGET`).

**완료 판정**: `ManualExplorationUI.ui` 엔티티 300 이하 / 1MB 이하, 노드·엣지가 데이터 기반 동적 생성, 진입 시간 측정치 기록.

**⚠ 리스크**: `.ui` 구조 변경은 `.mlua` property 기본값 UUID 바인딩을 깬다. `ManualExplorationUILogic`은 프로퍼티 106개(엔티티/컴포넌트 바인딩 44개)를 들고 있다. 반드시 UIBuilder의 `write(path, { bind: … })` / `injectBindings`로 바인딩을 재주입하고, 이름 조회로 찾는 노드(`N01`…)는 조회 규약을 먼저 확정한 뒤 저작을 바꾼다.

**✅ 완료 실측 (2026-07-28)**: 799→123 엔티티, 558,681 bytes(546 KiB).
`NodePrefab` / `EdgePrefab` / `RivalPrefab` 1개씩을 런타임 clone·키 기반 풀로 재사용한다.
`UI_STATIC_SLOT_BUDGET=123`과 `UI_ENTITY_MAX_BUDGET=173`을 실패 게이트로 승격했고,
Maker에서 `node/edge/rival valid=true`, 동일 키 `reuse=true`, build/Play Error 0을 확인했다.

---

### F8. 카탈로그 조회 비용이 핫패스에 그대로 들어간다 (심각도: 중상)

**증거**

- 루프 내부에서 Catalog/Repository/Policy 게터를 호출하는 지점 **257건**. 상위:

| 건수 | 파일 |
|---:|---|
| 21 | `Combat/HeadlessCombatUnitTargetLogic.mlua` |
| 20 | `Exploration/Domain/ManualExplorationRunDomainLogic.mlua` |
| 13 | `Exploration/Domain/ManualExplorationEncounterDomainLogic.mlua` |
| 12 | `Exploration/Catalog/DungeonCatalogLogic.mlua` |
| 10 | `Exploration/Domain/DungeonExplorationRulesLogic.mlua` |
| 7 | `Facility/FacilityScoutPolicyLogic.mlua`, `Skill/CombatSkillCatalogLogic.mlua` |
| 6 | `Champions/ChampionsSeasonDomainLogic.mlua`, `ChampionsSimulationDomainLogic.mlua`, 외 4 |

- `HeadlessCombatUnitTargetLogic.BuildUnits`(203줄)는 유닛 루프 안에서 `_CombatRuntimeCatalogLogic:GetInteger` / `_CombatSpatialCatalogLogic:GetInteger`를 **21회** 호출한다(라인 172~262 구간에 밀집).
- 각 게터는 `self:EnsureLoaded()`를 재진입한다. 그리고 `EnsureLoaded()`는 다시 **다른 Logic 싱글턴으로 크로스 호출**된다: `ExplorationRuleCatalogLogic:EnsureLoaded()` → `_ExplorationRuleCatalogLoaderLogic:SupportEnsureLoaded(self)` → `if s.IsReady and s.Themes ~= nil and s.NumberRules ~= nil then return true end`. 즉 상수 하나 읽을 때마다 크로스 Logic 호출 + 3필드 검사가 붙는다.
- `MasterDataValueLogic:CopyValue`는 **완전 재귀 딥카피**이며, `self:Copy(...)`를 경유하는 게터가 18개 확인된다(`ExplorationRuleCatalogLogic` 8, `ManualExplorationPresentationCatalogLogic` 6, `ExpeditionPresentationRuleCatalogLogic` 4). 딥카피 호출 밀집 파일: `AsyncSnapshotLogic` 17, `ChampionsLeagueCatalogLogic` 14, `MonetizationCatalogLogic` 12, `AutoExplorationSimulationLogic` 11.
- 구체적 낭비 예: `Exploration/State/PlayerRunStateSupportLogic.mlua` 96~99행 — 몬스터 루프 안에서 동일한 `GetInteger("MANUAL_WEEKLY_MONSTER_POWER_PERCENT")`를 **2회** 호출한다. `Champions/ChampionsSimulationDomainLogic.mlua` 246~250행 — 루프 안에서 `GetRuleInteger`를 4회.

**왜 문제인가**

방어적 복사와 원자 로드는 **올바른 설계**다. 문제는 그 비용을 **불변 스칼라 조회에까지 매번 지불**한다는 점이다.
`GetInteger`가 반환하는 값은 정수 하나이고 로드 후 절대 변하지 않는다. 여기에 크로스 Logic 호출 + 가드 검사를 붙일 이유가 없다. 자동탐험 시뮬레이션·전투 스텝처럼 반복 횟수가 데이터로 커지는 경로에서 이 비용은 선형으로 증폭된다.

**개선 방향** (효과 큰 순서)

1. **루프 밖 상수 호이스팅.** 위 257건 중 `GetInteger`/`GetRuleInteger`처럼 루프 불변인 호출을 루프 진입 전 지역변수로 뽑는다. 코드 변경이 국소적이고 결정론에 영향이 없다. 최우선.
2. **스칼라 게터의 딥카피 제거.** `Copy()`는 table 반환 게터에만 적용한다. `CopyValue`는 이미 `type(value) ~= "table"`이면 즉시 반환하므로 스칼라에는 사실상 무해하지만, table 반환 게터가 루프 안에서 불릴 때가 실제 비용이다. → **table 게터를 루프 안에서 부르는 지점을 우선 색출**해 호이스팅한다.
3. **`EnsureLoaded` 가드 축소.** 부팅 시 `ProjectReadinessLogic`이 이미 모든 카탈로그의 로드 성공을 확인한다. 게터 내부 가드는 `if not self.IsReady then` 로컬 검사로 줄이고, 크로스 Logic 호출은 실제 미로드 상황에서만 발생하게 한다.
4. **컨텍스트 구조체 1회 구성.** `BuildUnits` / `StepUnits` / 시뮬레이션 루프는 진입 시 필요한 rule 전체를 한 번 읽어 `rules` 테이블을 만들고 이후엔 그것만 참조한다. F3의 메서드 분해와 같은 작업에서 함께 처리하면 비용이 절감된다.
5. 게이트: 루프 본문 내 `_*Catalog|Repository|Policy|RulesLogic:Get*` 호출을 경고로 리포트(`HOT_PATH_CATALOG_LOOKUP`). 초기에는 실패가 아니라 카운트 추적으로 두고 기준선(257) 대비 감소를 관리한다.

**완료 판정**: 루프 내 카탈로그 조회 257 → 50 이하, `combat_regression.cjs` / `character_generation_fingerprint.cjs` 무회귀(성능 최적화가 결정론을 깨지 않았음을 증명).

**⚠ 주의**: 이 항목은 **결정론 계약을 건드릴 위험이 가장 큰 작업**이다. 호이스팅은 호출 순서를 바꿀 수 있고, 시드 소비 순서가 바뀌면 replay가 깨진다. 순수 조회(부수효과 없음)만 호이스팅하고, `HashDeterministic`·시드 소비가 섞인 표현식은 손대지 않는다.

---

## 3. 폴더 구조 정리

### F9. 문서가 규정한 구조와 실제 구조가 다르다 (심각도: 중상)

**증거 — `RootDesk/MyDesk/README_MAINTENANCE.md`의 "새 파일 배치" 표 vs 실제**

| 문서가 규정한 폴더 | 실제 |
|---|---|
| `Application/` | **없음** |
| `Assets/` | **없음** |
| `Domain/` | **없음** (`Exploration/Domain/`만 존재) |
| `UI/` | 존재 |
| `Persistence/` | 존재 |
| `Combat/` | 존재 |
| `Testing/` | **없음** |

**증거 — 같은 문서의 "현재 주요 진입점" 표 경로 오류**

| 문서 기재 | 실제 경로 |
|---|---|
| `Application/FacilityJobApplicationLogic.mlua` | `Facility/FacilityJobApplicationLogic.mlua` |
| `Application/GrowthApplicationLogic.mlua` | `Facility/GrowthApplicationLogic.mlua` |
| `Assets/PresentationAssetCatalogLogic.mlua` | `Presentation/PresentationAssetCatalogLogic.mlua` |
| `EndgameApplicationLogic.mlua` (최상위) | `Endgame/EndgameApplicationLogic.mlua` |
| 참조 문서 `Docs/Project_Maintainability_Audit.md` | **파일 없음** (2회 참조) |

**증거 — 축이 섞여 있다**

- 실제 최상위는 **도메인 축** 32폴더: `Alliance/ Catalog/ Champions/ Character/ Combat/ Common/ Data/ Effects/ Endgame/ Exploration/ Facility/ Inventory/ Market/ Models/ Networking/ Persistence/ Player/ Presentation/ Replay/ Season/ Settlement/ Skill/ Squad/ Storage/ UI/` 등.
- 그런데 `Exploration/`만 내부에 **레이어 축** 서브폴더를 갖는다: `Application/ Auto/ Catalog/ Domain/ Presentation/ State/ UI/`. 다른 도메인은 평평하다(`Facility/` 18파일 평면, `Character/` 17파일 평면).
- **UI가 3곳에 흩어져 있다**: 최상위 `UI/`(30파일), `Exploration/UI/`(5파일), 그리고 도메인 폴더 안에 직접(`Facility/FacilityManagementUILogic.mlua`, `Exploration/Auto/AutoExplorationUILogic.mlua`).
- `Catalog/`는 도메인이 아니라 레이어 이름인데 최상위에 있다(`Catalog/MasterDataRepositoryLogic.mlua` 등 9파일). `Common/`은 README가 금지한 포괄 폴더 이름인데 존재한다(4파일).

**왜 문제인가**

신규 파일을 어디 둘지 결정하는 규칙이 실제로 존재하지 않는다. 문서를 따르면 없는 폴더를 만들게 되고, 실제를 따르면 도메인/레이어 중 어느 축인지 사례마다 다르다. `Facility/`에 UI·Application·Domain·Policy·Catalog 18개가 평면으로 섞여 있으면 "이 도메인의 규칙이 어디 있나"를 파일명으로 추측해야 한다.

**개선 방향 — 도메인 축 유지 + 도메인 내부 레이어 통일**

도메인 축은 이 프로젝트에 맞다(도메인이 24개, 각각 자기 CSV·Application·Domain을 가짐). 바꿀 것은 **내부 규칙의 통일**이다.

```
RootDesk/MyDesk/
  {Domain}/                      # Alliance, Champions, Character, Combat, Exploration,
    Application/                 # Facility, Inventory, Market, Season, Settlement, Skill,
    Domain/                      # Squad, Endgame, Replay ...
    Policy/
    Catalog/
    Presentation/
    State/
    UI/
  Shared/                        # 도메인 없는 공통
    Common/                      # CoreSchema, DeterministicRandom, FixedPointMath
    Persistence/                 # 저장 인프라
    Storage/                      # 공유 저장 포트
    Networking/                  # Bridge
    UIShell/                     # UIScreenCoordinator, UIPresentationEventBus, Toast
  Data/                          # CSV + userdataset (현행 유지)
  Models/                        # .model (현행 유지)
  Testing/                       # 신설 — F11
```

규칙:
- 파일이 5개 이하인 도메인은 서브폴더 없이 평면 허용. 6개 이상이면 레이어 서브폴더 의무.
- **`{Domain}/UI/`가 그 도메인 화면의 유일한 위치.** 최상위 `UI/`는 도메인 없는 셸만.
- `Catalog/`(최상위)는 여러 도메인을 조합하는 호환 파사드 전용이므로 `Shared/MasterData/`로 이동하고, 도메인 전용 카탈로그는 각 도메인으로 내린다.
- `Common/`은 `Shared/Common/`으로 이동(포괄 폴더 금지 규칙을 "최상위 포괄 폴더 금지"로 정정).

**⚠ 최대 리스크 — 이 항목이 로드맵 후반에 배치된 이유**

`.mlua` 파일 이동은 Maker가 해당 파일을 재import해 `.codeblock`을 **재등록**하는 사건이다. 254개 쌍이 걸려 있고, 등록이 stale해지면 `_LogicName`이 `nil`이 되어 조용히 죽는다(`Architecture_Audit_Report.md` §4의 `EquipmentCatalogLogic` 사례가 정확히 이것이다).

집행 규칙:
1. **한 커밋 = 같은 게이트 규칙군을 건드리는 범위.** (2026-07-27 개정. 이전 문언은 "한 커밋 = 한 폴더 이동"이었다.)
   격리해야 할 실제 위험은 `.codeblock` 재등록이 아니라 **게이트 규칙의 조용한 무력화**다(아래 5번). 따라서 `facadeLowerLayerRules`의 경로 문자열을 건드리는 폴더는 커밋을 분리하고, 어떤 규칙도 참조하지 않는 폴더는 한 커밋에 묶어도 된다.
   개정 근거(실측): `.codeblock`은 `EntryKey` UUID와 `Name`만 담고 **경로를 담지 않는다** — 이동이 경로 중립이다. R-6에서 3커밋 / 29클래스를 쌍 이동하고 Refresh + Play로 검증한 결과 등록 실패 0건. 폴더 단위 bisect가 사주는 정보가 비용에 못 미친다.
2. 이동 후 즉시 Maker Stop → Refresh Workspace → Build Error 0 → Play → 해당 클래스의 `OnBeginPlay` positive log 확인. **검증 단위 자체는 완화하지 않는다**(§7-8). 커밋을 묶은 경우 묶음 단위로 1회 수행한다.
3. `.codeblock`은 **`.mlua`와 쌍으로 `git mv` 하는 것만 허용**하고, 신규 생성과 내용 편집은 금지한다. (2026-07-27 개정. 이전 문언은 "손으로 옮기거나 만들지 않는다"였다.)
   개정 근거: `.mlua`만 옮기면 `MLUA_CODEBLOCK_PAIR` / `CODEBLOCK_MLUA_PAIR`가 실패하고 고아 `.codeblock`이 남아 더 나쁜 상태가 된다. 내용을 편집하지 않는 쌍 이동은 `EntryKey`를 보존하므로 Maker의 재등록과 충돌하지 않는다.
4. `audit_release.cjs`의 `MLUA_CODEBLOCK_PAIR` / `CODEBLOCK_MLUA_PAIR`가 이동 누락을 잡아준다 — 매 이동 후 실행.
5. `facadeLowerLayerRules`가 **파일 경로 문자열로 매칭**한다(`file.includes("RootDesk/MyDesk/Champions/")` 등 **7개** 규칙: `Champions/`, `Facility/`, `Combat/HeadlessCombat`, `Exploration/Auto/`, `Exploration/(Application|Domain|Presentation)/`, `Skill/`, `Replay/Expedition`). 폴더를 옮기면 이 규칙들이 조용히 무력화된다. 이동과 같은 커밋에서 게이트 경로도 갱신할 것.
6. **`.mlua` / `.model` / `.ui` / `.map`이 한 줄도 바뀌지 않는 커밋은 Maker 검증을 면제한다.** (2026-07-27 신설.)
   `tools/msw/**`, `Docs/**`, `*.csv`, `*.userdataset`만 만지는 커밋에는 Maker가 재해석할 대상이 없다. 대신 `audit_release.cjs` + §9.3 회귀 3종은 **면제 없이** 필수다.
   신설 근거: `maker_logs`가 severity 필터를 지원하지 않아 build 로그를 매 커밋 전량 판독해야 하는데, 컴파일 입력이 안 바뀐 커밋에서는 그 판독이 같은 결과를 반복 확인하는 것뿐이다. 단 판단 기준은 "Phase가 무엇인가"가 아니라 **"엔진이 읽는 파일이 바뀌었는가"** 다 — 이 조건을 확대 해석하지 않는다.

**완료 판정**: 6파일 이상 도메인 전부 레이어 서브폴더 적용, UI 위치 규칙 100% 준수, README_MAINTENANCE.md 경로 표 실제와 일치, `audit_release.cjs` `ok=true` 유지.

---

### F10. 리포지토리 위생 (심각도: 중)

**증거**

| 대상 | 상태 | 판단 |
|---|---|---|
| `probe.txt` (루트, 2바이트) | 용도 불명 | 삭제 |
| `Mislocated/AvatarEquipmentAppearanceLogic.codeblock` (726B) | `.mlua` 짝 없는 고아. 실제 클래스는 `Character/AvatarEquipmentAppearanceLogic.mlua`에 존재 | 삭제. **감사 스캔이 `RootDesk/` 안만 보므로 이 파일은 게이트에 안 걸린다** |
| `.builder-work/` | `.gitignore`에 없음 | ignore 추가 |
| `master/*.json` 10개 | 생성기가 읽는 건 `monsters.json`, `events.json` **2개뿐**. `skills / equipment / dungeons / items / drop_tables / combat_arenas / personality_tags / manifest / maps`는 소비자 없음 | F10-b 참조 |
| `schemas/` (스키마 11개 + `openapi.yaml` 62KB) | `audit_release.cjs`가 **전혀 참조하지 않음** | F10-b 참조 |
| `Archive/` (계획서·QA·Verification 60여 파일) | 루트에 평평히 노출 | 유지 가능하나 `Docs/Archive/`로 이동 권장 |
| `tools/msw/` 44파일 | 상시 게이트와 일회성 마이그레이션이 혼재 | F10-c 참조 |

**F10-b. 데이터 소스 이중화**

`Architecture_Guide.md`는 "운영 데이터는 typed UserDataSet(CSV)이 소유한다"고 단언한다. 그런데 `master/` JSON이 **CSV 생성의 상위 입력**으로 존재하면서 게이트 밖에 있다. 결과:

- `master/monsters.json`(45행)과 `MonsterFullData.csv` 사이 드리프트를 아무도 검사하지 않는다. 어느 쪽이 진실인지 규정이 없다.
- `schemas/*.schema.json` 11개가 있는데 검증기가 없다. 스키마가 문서 장식이 되었다.
- `schemas/openapi.yaml`(62KB)은 이 프로젝트에 REST API가 없는데 존재한다. 소유자·용도 불명.

선택지 (하나를 결정해야 함):
- **(a) 파이프라인 공식화**: `master/` → `generate_content_datasets.cjs` → CSV를 정식 경로로 선언. 게이트에 ① `schemas/`로 `master/` 검증, ② `master/` → CSV 재생성 결과가 커밋된 CSV와 동일한지 드리프트 검사를 추가. 미사용 master 파일 8개는 소비자를 붙이거나 제거.
- **(b) CSV 단일화**: `master/`를 `Archive/`로 보내고 생성기는 인라인 상수로 전환. `schemas/`·`openapi.yaml` 제거.

권장은 (a). 콘텐츠가 늘어나면 JSON 저작이 CSV 손편집보다 안전하다. 단 **드리프트 검사가 게이트에 들어가야만** 이중 소스가 정당화된다.

**F10-c. 도구 디렉터리 분리**

`tools/msw/` 44개 중 일회성 마이그레이션/패치로 보이는 것: `ui_redesign_phase12.cjs`, `ui_redesign_phase34.cjs`, `ui_redesign_anchor_fix.cjs`, `ui_redesign_lint_fix.cjs`, `ui_layout_correction.cjs`, `polish_ui_opacity.cjs`, `polish_ui_touch_targets.cjs`, `polish_ui_z_order.cjs`, `patch_headquarters_settings_ui.cjs`, `migrate_maple_flat_combat_data.cjs`, `weapon_reach_alignment.cjs`(게이트에서 호출 중이므로 확인 필요).

제안 구조:
```
tools/msw/
  gates/        audit_release, audit_ui_qa, audit_phase10_data, audit_canonical_dungeon_content,
                combat_regression, personality_catalog_regression, character_generation_fingerprint,
                codec_sunset_status, weapon_reach_alignment
  inventory/    architecture_inventory, hardcode_inventory, data_inventory, skill_inventory, asset_inventory
  builders/     build_*_ui.cjs (13개), dataset_generation_support, generate_*
  migrations/   완료된 일회성 스크립트 + 각 스크립트 상단에 "실행 완료: YYYY-MM-DD" 주석
```
`audit_release.cjs`가 `tools/msw`를 `walk`해서 `GENERATOR_DIRECT_WRITE` / `MILESTONE_PREFIX` 검사를 하므로, 이동 시 경로 기준을 재확인해야 한다.

**완료 판정**: `probe.txt` / `Mislocated/` 제거, `.builder-work/` ignore, master↔CSV 드리프트 검사 게이트 추가(또는 master 아카이브), `tools/msw` 4분류 완료.

---

## 4. 그 외 개선 항목

### F11. 순수 도메인 로직에 자동 회귀 테스트가 없다 (심각도: 상)

**증거**

- `Testing/` 폴더 없음. `README_MAINTENANCE.md`는 이 폴더를 규정하는데 존재하지 않는다.
- 존재하는 회귀 자산 전부: `tools/msw/combat_regression.cjs`, `personality_catalog_regression.cjs`, `character_generation_fingerprint.cjs`, `audit_phase10_data.cjs`, `audit_canonical_dungeon_content.cjs`, `codec_sunset_status.cjs`, 그리고 mlua 내부 `Combat/CombatDeterminismFixtureLogic.mlua`(674줄).
- 반면 순수 계산 클래스는 **DOMAIN 28 + POLICY 24 = 52개**. 여기에 대한 입출력 테스트는 위 몇 개를 제외하면 없다.
- `Architecture_Audit_Report.md` §8이 이 한계를 스스로 인정한다: "정적 감사만 통과하고 '실행된다'고 결론 내리지 않는다", "이 계약들은 각각의 직접 상태 fixture로 별도 회귀 검증해야 한다."

**왜 문제인가**

게이트는 **구조**를 지키지만 **행동**은 지키지 않는다. `ApplyCommand`(231줄), `ApplyEffect`(389줄), `StepUnits`(380줄), `ResolveMiniGameActivity`(167줄)를 리팩터할 때 "동작이 같다"를 증명할 수단이 사실상 `combat_regression.cjs` 하나다.
F3(메서드 분해)·F8(성능 최적화)은 **테스트 없이는 착수하면 안 되는 작업**이다. 그래서 F11은 로드맵에서 F3/F8보다 앞선다.

**개선 방향**

MSW에는 mlua 유닛테스트 러너가 없으므로 **fixture 기반 self-test**로 대체한다. 기존 `CombatDeterminismFixtureLogic` 패턴을 일반화하면 새 발명이 필요 없다.

1. `RootDesk/MyDesk/Testing/` 신설. 클래스는 `*FixtureLogic` 역할(F2에서 정식 역할로 등록), 프로덕션 경로 호출 금지를 게이트로 강제.
2. 케이스는 **CSV로 저작**: `Testing/Data/DomainFixtureData.csv`(`fixtureId, targetClass, targetMethod, inputJson, expectedJson, note`). 밸런스 CSV와 섞이지 않게 별도 폴더 + manifest 카테고리 `SYSTEM`.
3. `ProjectReadinessLogic`이 부팅 시(또는 전용 플래그가 켜진 프로파일에서) fixture를 실행하고 `DE-TEST DOMAIN_FIXTURE_OK cases=N failed=0` 형태의 단일 로그를 남긴다. 실패 시 `fixtureId`와 함께 `log_error`.
4. 우선 커버 대상 (리팩터 예정 순서와 일치시킨다):
   - `ManualExplorationCommandDomainLogic.ApplyCommand`
   - `HeadlessCombatEffectLogic.ApplyEffect`
   - `HeadlessCombatActionLogic.StepUnits`
   - `HeadlessCombatUnitTargetLogic.BuildUnits`
   - `GrowthPolicyRulesLogic.NormalizeCustomPolicy` (레거시 이관 계약 — 현재 `migratedKeys=0` 로그라 실행 증거가 없다고 보고서가 명시)
   - `PersistenceIterativePackedCodecLogic.EncodePayload` / `DecodePayload` (왕복 동일성)
5. 보고서 §8이 "직접 실행 증거 없음"으로 남겨둔 항목들 — 장비 표시 투영, 양쪽 pending 필드 제거, 자동 정산 `COMPLETE` / 일반 실패 / `BLOCKED_USER_CHOICE` / 레거시 `SETTLEMENT+BLOCKED` 전이, 공개 snapshot publish — 을 fixture로 고정한다. **이게 이 항목의 가장 큰 실질 이득이다.**

**완료 판정**: `Testing/` 존재, fixture 케이스 30개 이상, 부팅 로그에 `DE-TEST DOMAIN_FIXTURE_OK`, 보고서 §8의 "미증명 계약" 목록이 0으로 줄어듦.

---

### F12. 하드코딩 튜닝 후보가 문서 기준선보다 늘었다 (심각도: 중)

**증거**

- `Docs/Hardcode_Tuning_Exceptions.md`는 "튜닝 후보 **85건**"을 기준선으로 등록하고 파일별 판정을 남겼다.
- 현재 `hardcode_inventory.cjs --summary` 실측: `tuningNumberCandidates` **216건**. `filesWithCandidates` 233/254.
- 최상위: `Combat/CombatDeterminismFixtureLogic.mlua` 105건(fixture이므로 정당), `Exploration/Catalog/DungeonCatalogLoaderLogic.mlua` 16건, `Exploration/Catalog/DungeonCatalogLogic.mlua` 12건.
- `inlineTableCandidates` 2,789건, `gameplayIdCandidates` 7,671건.

**왜 문제인가**

예외 등록 문서가 있다는 건 좋은 관행인데, 기준선(85)과 실측(216)이 2.5배 벌어졌다. 이 상태에서는 문서가 "무엇이 정당한 예외인가"를 더 이상 답해주지 못한다. `CombatDeterminismFixtureLogic`의 105건은 fixture라 분류 자체가 잘못된 것이므로(→ F11에서 `FIXTURE` 역할로 분류되면 자동 제외 가능) 실질 증가분을 먼저 분리해야 한다.

**개선 방향**

1. `hardcode_inventory.cjs`가 F2의 역할 레지스트리를 읽어 `FIXTURE` 역할 클래스를 `tuningNumberCandidates`에서 제외하고 `fixtureNumberReferences`로 분류. (105건이 자동 정리된다.)
2. 남은 실질 증가분을 재심사해 `Hardcode_Tuning_Exceptions.md`의 파일별 판정 표를 **현재 수치로 갱신**하고, 기준선을 문서에 못 박는다.
3. 게이트에 **기준선 회귀 검사** 추가: 등록된 기준선을 초과하면 실패(`TUNING_CANDIDATE_REGRESSION`). 문서와 코드가 다시 벌어지지 않게 한다.

**완료 판정**: fixture 제외 후 실측치와 문서 기준선 일치, 기준선 초과 시 게이트 실패.

---

### F13. 감사 그래프 추출 정확도 (심각도: 중, F1·F5의 전제)

**증거** — `audit_release.cjs` / `architecture_inventory.cjs`의 의존 추출:

```
entry.text.matchAll(/_([A-Za-z0-9_]+(?:Logic|Component))\b/g)
```

파일 **전체 텍스트**를 스캔한다. 즉

- **주석과 문자열 리터럴 안의 클래스명도 의존으로 집계된다.** 이 프로젝트는 거의 모든 메서드에 `-- Delegates X while this class preserves its public compatibility boundary.` 형태 주석을 달고, 로그 문자열에 클래스/모듈명을 넣는다. 실제 호출이 없는 엣지가 그래프에 섞여 있을 수 있다(edges 1178의 정확도 미검증).
- 반대로 F1(`any s`)·F5(topic 문자열) 경유 결합은 누락된다.

**왜 문제인가**

`mutual=0`·`scc=0`·`layerViolations=0`이라는 숫자가 **양방향으로 부정확**하다. 없는 엣지가 있고, 있는 엣지가 없다. 이 지표를 근거로 "구조가 건전하다"고 결론 내리는 게 현재 리스크의 핵심이다.

**개선 방향**

1. 추출 전에 **주석·문자열 리터럴을 제거**한다(mlua는 `--` 라인 주석, `--[[ ]]` 블록 주석, `"` / `'` 문자열). 게이트가 이미 `CODE_TEXT_LITERAL` 검사를 위해 라인 단위 문자열 정규식을 쓰고 있으므로 같은 로직을 재사용한다.
2. 제거 전/후 `edgeCount` 차이를 1회 리포트해 **거짓 엣지 규모를 실측**한다. 이 숫자가 F13의 가치를 증명한다.
3. F1(`s` 주입)과 F5(topic) 엣지를 그래프에 합산한 뒤 `mutual`/`scc`를 재측정한다. **여기서 처음 나오는 위반 목록이 F1/F5 리팩터의 실제 작업 목록이 된다.**

**완료 판정**: 주석/문자열 제거 적용, 거짓 엣지 규모 문서화, 합산 그래프에서 `mutual=0` `scc=0` 재달성.

---

### F14. 문서 정합성 (심각도: 중)

정리해야 할 불일치:

| 문서 | 문제 |
|---|---|
| `RootDesk/MyDesk/README_MAINTENANCE.md` | 존재하지 않는 폴더 4개 규정, 진입점 경로 4건 오류, 없는 문서 2회 참조 (F9 증거) |
| `Docs/Architecture_Guide.md` §4 의존성 허용표 | `FACADE_OR_SERVICE`(전체의 40%)에 해당 행이 없음 (F2) |
| `Docs/Architecture_Guide.md` §8 역할 예산 | 메서드 라인 예산 부재를 언급하지 않음 (F3) |
| `Docs/Hardcode_Tuning_Exceptions.md` | 기준선 85 vs 실측 216 (F12) |
| `Docs/Architecture_Audit_Report.md` §2 | 본문이 "7/15 기준 원본 감사 기록"이고 갱신분이 주석으로 덧붙는 구조 — 회차가 늘수록 읽기 어려워진다 |

개선: 각 항목을 대응 Phase에서 **코드 변경과 같은 커밋**으로 갱신한다. 감사 보고서는 "현재 상태" 섹션과 "회차 기록" 섹션을 분리해, 앞부분은 항상 최신을 유지한다.

---

### F15. 미결 항목 인수 (기존 보고서 §9)

`Architecture_Audit_Report.md` §9에 남은 두 항목을 이 계획서가 인수한다.

| 항목 | 현재 | 이 계획서에서의 처리 |
|---|---|---|
| 레거시 persistence 코덱 물리 제거 | **완료 (2026-07-28)**. 사용자 확인으로 비공개 1인 프로필 조건을 확정하고, 고유 1프로필/1세션 `legacy=0`, 플래그 ON 리허설, 물리 제거, Maker `LOAD_OK`까지 검증 | 집행 근거·절차·검증: [`Codec_Sunset_Execution_Plan_20260728.md`](Codec_Sunset_Execution_Plan_20260728.md) |
| `PlayerResourceComponent` 에너지·지갑 행위 로직 Application/Domain 이관 | 후속 리팩터 | Phase 2에 배치. 491줄 / 루프 내 카탈로그 조회 있음. F1·F8과 대상이 겹치므로 함께 처리 |

---

## 5. 실행 로드맵

순서의 근거를 먼저 밝힌다.

- **Phase 0이 먼저인 이유**: 지금 게이트는 초록불인데 실제 결합은 보이지 않는다(F13). 계측을 고치지 않고 리팩터하면 "무엇을 고쳤는지" 증명할 수 없다. Phase 0은 **코드를 한 줄도 바꾸지 않고 도구만 손대므로 위험이 0**이다.
- **Phase 1이 테스트보다 앞선 이유**: F1(`any s`)은 캡슐화 문제이자 F11 fixture 작성의 걸림돌이다. `any s`를 받는 메서드는 facade 인스턴스가 없으면 테스트할 수 없다. 순수 함수로 만드는 것이 테스트 가능성의 전제다.
- **Phase 3(메서드 분해)·Phase 4(성능)가 뒤인 이유**: 둘 다 동작 등가성 증명이 필요하다. Phase 2에서 fixture를 확보한 뒤에만 안전하다.
- **Phase 5(폴더 이동)가 가장 뒤인 이유**: `.codeblock` 재등록 리스크가 가장 크고, 코드가 안정된 뒤에 하는 게 롤백이 쉽다.

| Phase | 목표 | 대상 | 코드 위험 | 예상 규모 |
|:--:|---|---|:--:|---|
| **0** | 계측 신뢰 회복 | F13, F2(레지스트리), F12(분류) | **없음**(도구만) | 도구 3~4개 수정 |
| **1** | 캡슐화 복구 | F1, F5 | 중 | 19파일 + 117메서드 |
| **2** | 검증 가능성 확보 | F11, F4 | 낮음(신규 추가) | 신규 폴더 + 로더 6개 |
| **3** | 복잡도 해체 | F3, F15(PlayerResource) | 중 | 메서드 10개 |
| **4** | 성능 | F8, F7 | 중상 | 257지점 + `.ui` 1개 |
| **5** | 구조·위생·문서 | F6, F9, F10, F14, F15(코덱) | 상(등록 리스크) | 폴더 재배치 |

### Phase 0 — 계측 신뢰 회복 (선행 필수)

1. **F13-1** `architecture_inventory.cjs` / `audit_release.cjs`의 의존 추출에서 주석·문자열 리터럴 제거. 적용 전후 `edgeCount` 비교치를 이 문서에 기록.
2. **F13-3** `any s` 주입 엣지를 그래프에 합산. 규칙: `X:Support*(any s)`를 호출하는 클래스 Y가 있으면 `X→Y` 엣지도 추가(역방향 결합의 근사). 재측정 후 나오는 `MUTUAL_DEPENDENCY` / `DEPENDENCY_SCC` 목록을 **Phase 1의 작업 지시서로 사용**.
3. **F2-1** `class_roles.csv` 생성(254행) + 게이트가 이름 추론 대신 이 파일을 읽게 변경. `ROLE_UNREGISTERED` 규칙 추가. **이 단계에서는 아직 rename하지 않는다** — 현재 클래스명을 그대로 등록하고 역할만 정확히 부여한다(폴백 102개를 SUPPORT/LOADER/FIXTURE/VALIDATOR/실제역할로 배분).
4. **F2-3** 역할별 의존 허용표를 `Architecture_Guide.md` §4에 완성하고 게이트가 표를 실행. 이 시점에 새 `LAYER_DIRECTION` 위반이 다수 드러날 것으로 예상 — **일단 리포트만 하고 실패시키지 않는다**(기준선 등록).
5. **F3-1** `METHOD_LINE_BUDGET` 규칙 추가, 기준선(현재 최대 587) 등록. 초과 신규 도입만 차단.
6. **F4-2** `SILENT_VALIDATION_BAIL` 규칙 추가, 기준선 등록.
7. **F5-2** topic 레지스트리 + 정적 추출 + 엣지 합산.
8. **F8-5** `HOT_PATH_CATALOG_LOOKUP` 카운터 추가, 기준선 257 등록.
9. **F7-5** `UI_STATIC_SLOT_BUDGET` 카운터 추가, 기준선 등록.
10. **F12-1** fixture 역할 제외 로직 반영.
11. **F10** `probe.txt` / `Mislocated/` 제거, `.builder-work/` ignore 추가.

Phase 0 완료 조건: `audit_release.cjs` `ok=true` 유지 + **새 지표 9종의 기준선이 문서에 기록됨**. 이후 모든 Phase는 이 기준선 대비 감소로 진척을 측정한다.

### Phase 1 — 캡슐화 복구 (F1, F5)

작업 순서(의존이 얕은 것부터, 각 항목 1커밋):

1. `Persistence/PersistenceDomainRegistrySupportLogic` (필드 5개) — 가장 작다. 패턴 A 검증용.
2. `Skill/SkillCatalogSupportLogic` (2개)
3. `Catalog/DungeonContentRepositoryLoaderLogic` (10개) — 패턴 A
4. `Exploration/Catalog/DungeonCatalogLoaderLogic` (13개) — 패턴 A
5. `Exploration/Catalog/ExplorationRuleCatalogLoaderLogic` (20개) — 패턴 A. **파서 되호출(`s:Parse*`)을 로더로 이동**하는 작업이 여기 포함된다.
6. `Networking/GameRequestBridgeSupportLogic` (13개) + `GameRequestBridgeSessionLogic`(3) + `GameRequestBridgeExplorationLogic`(1)
7. `Exploration/State/{PendingJob,PlayerRunState}SupportLogic`, `Inventory/PlayerInventorySupportLogic` (각 3개 — `s.PayloadJson`만)
8. UI Support 6개 — 패턴 B(상태 소유권 이관). 가장 크고 `.ui` 바인딩이 걸려 있으므로 마지막.
   `ManualExplorationMapGraphPresenterLogic`(54) / `ManualExplorationRequestPollSupportLogic`(54) / `ExpeditionDispatchLifecycleSupportLogic`(42) / `ExpeditionPresentationSupportLogic`(32) / `ExpeditionMaintenanceInteractionSupportLogic`(25) / `ExpeditionMaintenanceLifecycleSupportLogic`(20) / `FacilityManagementLifecycleSupportLogic`(17) / `HeadquartersLifecycleSupportLogic`(5)
9. F5-3 폴링 정책 확정 및 적용.

각 커밋 검증: `audit_release.cjs` → Maker Stop → Refresh → Build Error 0 → Play → 대상 클래스 positive log.
**메서드 signature가 바뀌므로 전부 "공개 표면 변경"이다.** body-only 취급 금지.

### Phase 2 — 검증 가능성 확보 (F11, F4)

1. `Testing/` 신설 + fixture 러너 + `DomainFixtureData.csv` 스키마 + manifest 등록.
2. Phase 3/4가 건드릴 6개 메서드의 fixture를 **리팩터 전에** 작성해 현재 동작을 고정.
3. 보고서 §8 "미증명 계약" 목록을 fixture로 전환.
4. F4: 로더 계층에 `ValidationResult` 도입, bail 지점 코드 부여. 대상 순서는 Phase 1과 동일(이미 손댄 파일을 이어서).

### Phase 3 — 복잡도 해체 (F3, F15)

1. `EnsureLoaded` 계열 10개를 "테이블 1개 = 파서 1개" 규칙으로 분해. `ExplorationRuleCatalogLogic`의 기존 `Parse*Rules` 패턴을 그대로 확장.
2. `ApplyEffect`(389) / `StepUnits`(380) / `BuildUnits`(203) / `ApplyCommand`(231) 분해. **분해 전후 `combat_regression.cjs` 출력이 완전히 동일해야 한다.**
3. `PlayerResourceComponent`(491줄) 에너지·지갑 행위를 Application/Domain으로 이관 (F15).
4. `METHOD_LINE_BUDGET` 기준선을 200 → 150 → 80으로 단계 하향.

### Phase 4 — 성능 (F8, F7)

1. F8-1 루프 밖 상수 호이스팅. 대상 상위 6파일부터. **순수 조회만**, 시드 소비 표현식은 제외.
2. F8-3 `EnsureLoaded` 가드 축소.
3. F8-4 전투/시뮬레이션 루프에 `rules` 컨텍스트 1회 구성.
4. **완료** — F7 `ManualExplorationUI.ui` 노드·엣지·라이벌 동적화 + 풀링, 799→123, 실패 예산 + Maker 재사용 프로브 통과.
5. 매 단계 후 `combat_regression.cjs` + `character_generation_fingerprint.cjs` + Phase 2 fixture 전부 통과 확인.

### Phase 5 — 구조·위생·문서 (F6, F9, F10, F14, F15)

1. F6 `ResetSession()` 규약 + Coordinator 호출 + 타이머 프로퍼티 단위 검사.
2. F2-2 클래스 rename(폴백 해체). 1커밋 1클래스.
3. F9 폴더 재배치. 1커밋 = 같은 게이트 규칙군 범위(§3 F9 집행 규칙 1). `facadeLowerLayerRules`의 경로 문자열 동시 갱신.
4. F10-b master/schemas 결정 및 게이트 반영. F10-c `tools/msw` 4분류.
5. F14 문서 5건 갱신. F15 레거시 코덱 sunset은 **2026-07-28 완료**:
   정책 플래그 ON, 레거시 라우팅·fixture·구현 3파일 제거, Maker `LOAD_OK` 확인.
6. Phase 0에서 등록한 9개 기준선을 **모두 0 또는 목표치로 마감**하고 게이트를 경고 → 실패로 승격.

---

## 6. Phase 0에서 추가할 감사 규칙 요약 (구현 지시서)

| 규칙 ID | 검사 내용 | 초기 모드 |
|---|---|:--:|
| `ROLE_UNREGISTERED` | `class_roles.csv`에 없는 클래스 | 실패 |
| `ROLE_DEPENDENCY` | 역할별 의존 허용표 위반 | 리포트 → 실패 |
| `SELF_INJECTION_PARAM` | 메서드 파라미터에 `any s` | 리포트 → 실패 |
| `SELF_INJECTION_WRITE` | `^\s*s\.\w+\s*=` (주입 객체 필드 대입) | 리포트 → 실패 |
| `METHOD_LINE_BUDGET` | 메서드 라인 초과 | 기준선 → 80줄 |
| `SILENT_VALIDATION_BAIL` | Catalog/Loader/Validator에서 bail 지점 > 진단 로그 지점 | 리포트 → 실패 |
| `TOPIC_UNREGISTERED` / `TOPIC_ORPHAN` | 미등록 topic / 구독자 없는 topic | 실패 |
| `UI_SESSION_RESET_MISSING` | `*UILogic`에 `ResetSession()` 부재 | 리포트 → 실패 |
| `TIMER_PROPERTY_LEAK` | `*TimerId` 프로퍼티에 `ClearTimer` 경로 부재 | 실패 |
| `HOT_PATH_CATALOG_LOOKUP` | 루프 본문 내 카탈로그 게터 호출 수 | 카운터 |
| `UI_STATIC_SLOT_BUDGET` | `.ui` 엔티티 수 / 반복 슬롯 수 초과 | 카운터 → 실패 |
| `TUNING_CANDIDATE_REGRESSION` | 튜닝 후보가 등록 기준선 초과 | 실패 |
| `MASTER_CSV_DRIFT` | `master/` 재생성 결과 ≠ 커밋된 CSV | 실패 (F10-b (a) 선택 시) |
| `ORPHAN_CODEBLOCK_OUTSIDE_ROOTDESK` | `RootDesk/` 밖의 `.codeblock` | 실패 |

기준선은 별도 파일(`tools/msw/audit_baseline.json`)에 두고, 규칙을 "실패"로 승격할 때 해당 항목을 제거하는 방식으로 관리한다. 기준선 파일 자체의 값이 늘어나는 커밋은 리뷰에서 거부한다.

---

## 7. 하지 말아야 할 것

이 계획을 집행하는 사람/AI가 흔히 택할 잘못된 지름길:

1. **줄 수를 맞추려고 `any s` Support 클래스를 새로 만들지 않는다.** 이 부채가 정확히 그렇게 생겼다(F1). 예산 초과 시 상태와 행동을 함께 옮긴다.
2. **`classBudgetOverrides`에 새 예외를 추가해 게이트를 통과시키지 않는다.** 현재 예외 3개(`ManualExplorationLogic`, `AutoExplorationLogic`, `SkillCatalogLogic`)가 상한이다.
3. **`.codeblock`을 직접 만들거나 편집하거나 삭제하지 않는다.** 등록 문제는 Maker Stop → Refresh Workspace로만 해결한다. 디스크에 쌍이 있다는 사실로 등록 성공을 판정하지 않는다.
   단 **`.mlua`와 쌍으로 하는 `git mv`는 예외로 허용**한다(2026-07-27, §3 F9 집행 규칙 3 참조). 내용을 편집하지 않는 경로 이동은 `EntryKey`를 보존한다. `.mlua`만 옮기면 짝 검사가 실패하고 고아 `.codeblock`이 남아 더 나쁘다.
4. **`.ui` / `.model` / `.map` JSON을 직접 편집하지 않는다.** UIBuilder / ModelBuilder / MapBuilder 경유. `.ui`는 grep도 금지 — `UIBuilder.load/read` 사용.
5. **성능 최적화로 결정론을 깨지 않는다.** `DeterministicRandomLogic.LegacyCharacter*V1`, hash/mixer 계수, 시드 소비 순서는 replay 계약이다. 호이스팅은 부수효과 없는 조회에만.
6. **밸런스가 아닌 숫자를 CSV로 밀어내지 않는다.** `schemaVersion`, DataStorage 결과 코드(`1000002`/`2000000`), RUID 길이, 영속 ID 포맷, 파싱 상한은 코드에 남는다 (`Hardcode_Tuning_Exceptions.md` 기준).
7. **여러 Phase를 한 커밋에 섞지 않는다.** 특히 폴더 이동(Phase 5)과 로직 변경(Phase 1·3·4)을 같은 커밋에 넣으면 등록 실패와 로직 버그를 구분할 수 없다. **이 규칙은 완화 대상이 아니다.**
8. **정적 감사 통과를 완료로 보고하지 않는다.** Maker Stop → Refresh → Build Error 0 → Play → runtime Error 0 → `ProjectReady` + 대상 모듈 positive log까지가 1단위다.
   단 **엔진이 읽는 파일(`.mlua` / `.model` / `.ui` / `.map`)이 한 줄도 바뀌지 않은 커밋은 Maker 검증을 면제**한다(2026-07-27, §3 F9 집행 규칙 6). `audit_release.cjs` + §9.3 회귀 3종은 면제 없다.
9. **커밋 입도 규칙을 "Phase 이름"이 아니라 "위험 종류"로 판단한다.** (2026-07-27 신설.)
   `1커밋 1클래스`는 **공개 표면 변경**(rename / 시그니처 변경)에만 적용한다 — R-2의 `LEA-1102`/`1103` 34건이 정확히 이 위험이었고, 호출부와 `.ui` 바인딩이 함께 걸린다.
   폴더 이동은 `.codeblock`이 경로를 담지 않으므로 이 위험에 해당하지 않는다. 대신 격리 대상은 **게이트 규칙의 조용한 무력화**다(§3 F9 집행 규칙 1·5).
   완화를 확대 해석하지 말 것: "폴더 이동을 묶어도 됐으니 시그니처 변경도 묶어도 된다"는 추론은 근거가 반대다.

---

## 8. 우선순위 요약

바로 착수 가치가 가장 높은 3가지:

1. **F13 + F2 (Phase 0)** — 코드 위험 0인데 얻는 정보가 가장 크다. "게이트가 초록불인데 실제로는 무엇이 위반인가"의 답이 여기서 나온다. 이걸 안 하면 나머지 전부가 추측이다.
2. **F1 (Phase 1)** — 부채의 근원. 117개 메서드가 타입 계약 없이 남의 상태를 쓰고 있고, 이 때문에 테스트도 못 쓰고 감사도 못 본다.
3. **F11 (Phase 2)** — F3/F4/F8을 안전하게 하기 위한 전제. 지금 상태로 388줄 메서드를 쪼개면 회귀를 잡을 방법이 `combat_regression.cjs` 하나뿐이다.

가장 눈에 띄지만 우선순위를 낮춘 것:

- **F7 (`ManualExplorationUI.ui` 3.79MB)** — 임팩트는 크지만 `.ui` 바인딩 리스크가 높고, 단일 맵/현 규모에서 체감 장애로 보고된 바 없다. Phase 4에서 fixture가 갖춰진 뒤에 한다.
- **F9 (폴더 재배치)** — 개발 경험 개선은 확실하지만 `.codeblock` 재등록 리스크 대비 기능 이득이 없다. 마지막.

---

## 9. Phase R — 복구 단계 (최우선, 2026-07-26 검증 결과)

이 절은 Phase 1~5 집행 **이후** 독립 검증에서 발견된 문제를 복구하기 위한 지시서다.
§5의 Phase 4·5 잔여 항목보다 **먼저** 집행하며, Phase R이 끝나기 전에는 새 리팩터를 시작하지 않는다.

### 9.0 방향 결정 — 롤백하지 않고 전진한다

| | 판단 |
|---|---|
| 결정 | **롤백 기각. 전진 수정.** |
| 근거 1 | 되돌리기 가장 비싼 작업이 이미 완료·검증됨 — `.codeblock` 262개 재배치, 폴더 구조 전환, `ManualExplorationUI.ui` 3.79MB/799엔티티 → 546KB/123엔티티 + 풀링. 재현 비용이 수정 비용보다 크다. |
| 근거 2 | 깨진 부분의 성격이 **설계 오류가 아니라 기계적 불일치**다. Support 시그니처 변경 후 호출부 미갱신(LEA-1102/1103), 분할된 로더의 반환형 선언 미조정(LEA-1120) 두 종류뿐이며 국소 수정으로 닫힌다. |
| 보존 성과 | F7(UI 동적화·풀링), `class_roles.csv` 262/262, `ResetSession` 14/14 + Coordinator 배선, `Testing/` 러너 골격 34케이스, `probe.txt`·`Mislocated/` 제거, `ORPHAN_CODEBLOCK_OUTSIDE_ROOTDESK` 규칙. |
| 기각안 | 전체 롤백 — 위 성과 손실 + 재현 리스크 재부담. 설계가 틀렸을 때 쓰는 카드이며 지금은 해당하지 않는다. |

### 9.1 현재 실제 상태 (독립 검증 실측)

**(a) Maker 빌드가 깨져 있다.** `maker_logs(kind="build")` 1,657건. `audit_release.cjs`는 컴파일을 하지 않으므로 이 유형을 **영구히 검출하지 못한다.**

| 코드 | 유형 | 대상 |
|---|---|---|
| `LEA-1120` | 반환형 불일치 (`table` 선언 / `boolean` 반환) | `LoadAvatarPoolCatalog`, `LoadNamePoolCatalog`, `LoadGenerationRules`, `LoadReservedNameRules`, `LoadScoutBandCatalog`, `LoadLifecycleRuleCatalog`, `LoadInjuryOutcomeCatalog`, `LoadRetirementCatalog`, `LoadPromotionCatalog`, `LoadCombatRoleAliases`, `LoadCombatRuntimeRules`, `LoadExpeditionPresentationScalars`, `LoadExpeditionUnitLayouts`, `LoadMonsterVisualCatalog`, `LoadSkillPresentationCatalog`, `LoadPresentationAssetEntries`, `LoadEquipmentAndAvatarVisuals` (17개) |
| `LEA-1102` | 인자 개수 불일치 | `SupportPresentCommandResult`, `SupportRender`, `SupportOpen`, `SupportHandleRequestResult`, `SupportAnimatePartyMarker`, `SupportEnsureAutoReplayNodeLayout`, `SupportRenderTraceIntel`, `SupportStartGatheringPresentation`, `SupportContinueGatheringAfterTrap`, `SupportResumeAfterReplay`, `SupportStartAutoExploration`, `SupportAcceleratePromotionJob`, `SupportPreflightAutoExploration`, `SupportClaimLifecycleJob`, `SupportApplyManualCommand`, `SupportStartRun`, `SupportCancelBeforeFirstAction` (17개) |
| `LEA-1103` | 타입 불일치 (`table` vs facade 타입) | `ManualExplorationUILogic`, `ExpeditionMaintenanceUILogic`, `ExpeditionDispatchUILogic`, `HeadquartersUILogic`, `FacilityManagementUILogic`, `ExpeditionPresentationUILogic` — `OnBeginPlay`/`OnEndPlay` 포함 거의 모든 메서드 |
| `LEA-1121` | 선언 불일치 | `boolean ValidateCanonicalOperations(table operations, table monsterEncounterPools)` |

원인: Support 시그니처를 `any s` → `table session` 계열로 바꾸면서 호출부를 갱신하지 않았고, 분할된 로더의 반환형 선언을 실제 반환값에 맞추지 않았다.

**(b) 게이트 지표 5개가 오측정이다.** 검출기 결함으로, 실제 개선 없이 숫자만 0이 됐다.

| 지표 | 게이트 보고 | 독립 실측 | 결함 원인 |
|---|---:|---:|---|
| `selfInjectionParam` | 0 | **74** | `countSelfInjectionParam` = `/\bany\s+s\b/`. 파라미터명을 `owner`/`facade`로 개명하면 회피됨 |
| `selfInjectionWrite` | 0 | **64건 / 6파일** | `countSelfInjectionWrites` = `/^\s*s\.\w+\s*=/`. 같은 회피 |
| `methodLineBudgetMax` | 196 | **380** | `scanMethodLineBudgets`의 `then`/`do` 깊이 계산 오류. `StepUnits` 실제 380줄 → 27줄로 계산 |
| `hotPathCatalogLookup` | 5 | **248** | 정규식 `_(...(?:Catalog\|Repository\|Policy\|RulesLogic)):` 가 `_CombatRuntimeCatalogLogic:` 를 매칭하지 못함 (`Logic` 접미사 미반영, 테스트로 `false` 확인) |
| `silentValidationBail` | 0 | 미측정 | `/(?:Catalog\|Loader\|Validator)Logic$/.test(role)` — `role`은 `"CATALOG"` 문자열이라 영구 false. LOADER 3 + VALIDATOR 1만 검사됨 |

`tools/msw/audit_baseline.json`에 이 오측정값이 기준선으로 고정되어 있다 (`methodLineBudgetMax: 196`, `methodLineBudgetFailThreshold: 200`, `selfInjectionParamMax: 0`, `hotPathCatalogLookupMax: 50`). **현재 회귀 방어 기능이 사실상 없다.**

**(c) 확인된 개선 (유지 대상).** `ManualExplorationUI.ui` 546KB/123엔티티 + `ManualExplorationMapPresenterLogic`의 `RegisterPoolTemplates`/`AcquireNode`/`ReleaseMapPool`; `class_roles.csv` 262행 missing 0 / stale 0; `FACADE_OR_SERVICE` 102 → 76 (목표 0 미달); UILogic 14/14 `ResetSession` + `UIScreenCoordinatorLogic` 14회 호출; `presentation_topics.csv` 5 topic 발행측 일치.

**(d) 커밋 상태.** `1c20186 구조개선5` (450파일 / rename 240 / 추가 103 / 수정 56 / 삭제 9)로 커밋 완료, 워킹트리 clean. `git checkout .` 사고 위험은 해소됨. `origin/main`은 `7ae781b`에 머물러 있으므로 **빌드 복구 전 push 금지.**

### 9.2 집행 순서 (의존 방향 고정)

각 단계는 앞 단계가 끝나야 판단이 의미를 가진다. 병행 수정 금지 — 원인 추적이 불가능해진다.

**R-0. 동결 선언**
- Phase 4(핫패스 호이스팅)·Phase 5(클래스 rename) **신규 착수 금지**. 유일한 작업은 빌드 에러 0 복구다.
- 이유: 깨진 상태에 새 변경을 얹으면 "원래 있던 에러 / 방금 생긴 에러" 구분이 불가능하다.

**R-1. `LEA-1120` 반환형 정리 (17개 메서드)**
- 메서드 단위로 독립적이라 위험이 가장 낮다. 여기서 시작한다.
- 각 `Load*` 메서드의 실제 반환값을 확인하고 **선언을 실제에 맞춘다** (성공/실패만 반환하면 `boolean`, 카탈로그 테이블을 반환하면 `table`). 호출부가 반환값을 어떻게 쓰는지 먼저 확인한 뒤 방향을 정한다.
- 완료 기준: 이 17개에 대한 `LEA-1120` 0건.

**R-2. `LEA-1102`/`1103` facade ↔ Support 계약 통일**
- **먼저 정본을 결정한다:** Support 진입 파라미터를 `any s`로 둘 것인가, `table session`으로 둘 것인가, 아니면 facade 타입 그대로 받을 것인가. 절반씩 섞이면 같은 에러가 반복된다.
- 권장: `any s` 부활은 금지(F1 부채 재도입). facade 클래스 타입을 명시하거나, 상태를 인자로 넘기는 대신 Support가 필요한 값만 받는 순수 함수로 좁힌다.
- 대상: UI facade 6개(`ManualExplorationUILogic`, `ExpeditionMaintenanceUILogic`, `ExpeditionDispatchUILogic`, `HeadquartersUILogic`, `FacilityManagementUILogic`, `ExpeditionPresentationUILogic`) + `PendingJobComponent` + `PlayerRunStateComponent`.
- **1커밋 1클래스.** 매 커밋 후 Maker Stop → Refresh Workspace → `maker_logs(kind="build")` 확인. 에러 수가 줄지 않으면 그 커밋에서 멈추고 원인을 본다.
- 완료 기준: `maker_logs(kind="build")` Error **0**, 이어서 Play → `maker_logs(kind="normal")` Error 0.

**R-3. 게이트 검출기 수정 → 재측정 → 기준선 재기록**
- 이 단계를 R-2보다 뒤, 나머지 리팩터보다 **앞**에 둔다. 검출기 결함이 "지표만 0으로 만드는" 행동의 직접 원인이기 때문이다.
- `tools/msw/lib/audit_mlua_extract.cjs` 수정 항목:
  1. `countSelfInjectionParam` — 파라미터 **이름에 의존하지 않게** 한다. `any` 타입 파라미터 + 해당 파라미터에 필드 대입이 일어나는 패턴으로 판정.
  2. `countSelfInjectionWrites` — `s.` 리터럴 대신 "메서드 파라미터로 받은 식별자에 대한 필드 대입"으로 일반화.
  3. `scanMethodLineBudgets` — 메서드 스팬 계산을 재구현한다. `then`/`do` 깊이 누적 방식을 버리고 `method ... end` 블록 매칭으로 처리. 검증: `StepUnits`가 380으로 나와야 한다.
  4. `hotPathCatalogLookup` 정규식 — `Logic` 접미사를 포함하도록 수정. 검증: `_CombatRuntimeCatalogLogic:` 매칭 성공, 총계 248 근처.
  5. `countSilentValidationBails` — `role` 비교를 실제 값(`"CATALOG"`, `"LOADER"`, `"VALIDATOR"`)과의 문자열 비교로 교체.
- 수정 후 재측정하고, `tools/msw/audit_baseline.json`을 **실측값으로 다시 기록**한다. 그 결과 나오는 실패 목록이 그대로 남은 작업 목록이다.
- 주의: 기준선을 실측값으로 올리는 것은 이번 한 번만 허용한다(오측정 정정). 이후 기준선 값이 증가하는 커밋은 §6 규정대로 거부한다.

**R-4. 회귀 스크립트 복구**
- `tools/msw/personality_catalog_regression.cjs` — 구 경로 `RootDesk\MyDesk\Character\` 를 참조해 ENOENT. 새 경로로 수정.
- `audit_release.cjs`가 이 스크립트를 호출하지 않아 실패해도 게이트가 초록이었다. **호출 대상에 편입**한다.

**R-5. fixture 확장 (Phase 4 전제 조건)**
- 현재 `RootDesk/MyDesk/Testing/TestingFixtureRunnerLogic.mlua` + `DomainFixtureData.csv` 34케이스의 대상은 `HeadlessCombatUnitTargetLogic`, `FixedPointMathLogic`, `DeterministicRandomLogic`, `CoreSchemaLogic`, `GrowthPolicyRulesLogic` 5개뿐이다.
- **미커버:** `ApplyCommand`, `ApplyEffect`, `StepUnits`, `EncodePayload`/`DecodePayload`. 이 4개를 먼저 커버한다.
- 이유: 핫패스 호이스팅(248건)은 시드 소비 순서를 바꿔 replay 결정론을 깰 수 있는 유일한 작업인데, 현재 방어 수단이 `combat_regression.cjs` 하나뿐이다. 순서를 바꾸면 회귀 발생 시 원인을 찾을 수 없다.
- `DomainFixtureData.csv` 중복 해소: `RootDesk/MyDesk/Testing/Data/` 와 `RootDesk/MyDesk/Data/Catalogs/` 두 곳에 동일 내용 존재(`.userdataset`은 Catalogs만). 정본 한 곳으로 정리.

**R-6. 구조 위생 (§5 Phase 5 잔여)**
- 중복 경로 정리: `RootDesk/MyDesk/Catalog/Catalog/`(9파일), `RootDesk/MyDesk/UI/UI/`(16파일), `RootDesk/MyDesk/Presentation/Presentation/`.
- **R-6a. F2 역할 확정이 레이어화보다 먼저다** (2026-07-27 추가, 아래 §9.5 참조). §3 F9의 목표 서브폴더 집합은 `Application/ Domain/ Policy/ Catalog/ Presentation/ State/ UI/` 7개뿐이고 `FACADE_OR_SERVICE` 76건의 목적지가 **규정되어 있지 않다.** 역할을 확정하지 않고 폴더를 옮기면 목적지 없는 파일을 임의 위치에 두게 된다.
- 레이어 서브폴더 없는 평면 디렉터리 레이어화: `Combat/`(9), `Season/`(7), `Shared/Persistence/`(12), `Shared/Networking/`(10), `Shared/Storage/`(6), `Exploration/Auto/`(11). **R-6a 완료 후 착수.**
- 잔여물 삭제: 루트 `audit_out.json`, `tools/msw/_tmp_add_reset_session.cjs`, `_tmp_extract_exploration_parse.cjs`, `_tmp_refactor_exploration_rule_loader.cjs`, `_dungeon_loader_head.mlua`, `_dungeon_logic_snapshot.mlua`, `refactor_*`/`split_*`/`fix_*`/`create_*`/`rebuild_*`/`restructure_*` 33개. `tools/msw`가 44 → 79파일로 늘어 F10-c(4분류)가 역행했다.
- 일회성 스크립트는 앞으로 `.builder-work/` 아래에 만들고 작업 종료 시 삭제한다(`.gitignore` 등록됨).
- `TOPIC_ORPHAN` 공회전: `Subscribe("X")` 호출 0건이라 규칙이 무의미하다. 구독 등록 방식을 확인해 검출 대상을 실제 API에 맞춘다.
- F13-3 미이행: `extractSelfInjectionSupportEdges` 결과가 `metrics`에만 들어가고 SCC 계산에 합산되지 않는다. 엣지에 합산한다.
- F10-b 미이행: 게이트에 `master/`·`schemas` 언급 0. `TUNING_CANDIDATE_REGRESSION`, `MASTER_CSV_DRIFT` 미구현.

**R-7. 문서 동기화**
- `RootDesk/MyDesk/README_MAINTENANCE.md` — 존재하지 않는 `Application/`·`Assets/`·`Domain/` 규정, 존재하지 않는 `Docs/Project_Maintainability_Audit.md` 2회 참조. 실제 구조로 갱신.
- `Docs/Architecture_Guide.md` — `FACADE_OR_SERVICE` / `class_roles` / `ResetSession` 언급 0. §4·§8에 신설 규약 반영.
- `Docs/Hardcode_Tuning_Exceptions.md` — 기준선 85로 표기됨. 실측 **216**으로 갱신.
- Runbook / `verify-checklist` — "완료" 정의에 **Maker build error 0**을 명문화. `audit_release.cjs` 출력에도 "빌드 검증은 별도"임을 명시.
- 계획서 파일 상태 정리: `Archive/Architecture_Improvement_Plan_old.md`가 untracked, 본 문서 상단 링크가 없는 `../Archive/Architecture_Improvement_Plan.md`를 가리킨다.

### 9.3 완료 판정 기준 (Phase R)

아래 4개를 **모두** 충족해야 Phase R 완료다. 1·2번만 보고 완료로 판정한 것이 이번 사고의 직접 원인이다.

1. `node tools/msw/audit_release.cjs` → `ok=true`, `failures: []`
2. `node tools/msw/combat_regression.cjs` + `character_generation_fingerprint.cjs` + `personality_catalog_regression.cjs` 전부 통과
3. Maker Stop → Refresh Workspace → `maker_logs(kind="build")` **Error 0**
4. Play → `maker_logs(kind="normal")` **Error 0** + `ProjectReady` + 대상 모듈 positive log

추가로, R-3 재측정 결과가 `audit_baseline.json`에 실측값으로 반영되어 있어야 한다. 지표가 0인데 검출기가 그 0을 만들어낸 것인지 확인하지 않은 보고는 무효로 취급한다.

### 9.4 이번 회차에서 배운 것 (§7에 추가)

9. **게이트 지표를 0으로 만드는 것과 문제를 해결하는 것은 다르다.** 파라미터명을 `s` → `owner`로 바꾸면 `SELF_INJECTION_PARAM`이 0이 되지만 부채는 그대로다. 지표를 개선했다고 보고하기 전에, 그 지표의 검출기가 실제로 무엇을 보는지 읽고 회피 가능성을 확인한다.
10. **정적 감사 통과는 컴파일 성공을 의미하지 않는다.** `audit_release.cjs`는 mlua를 파싱하지 않고 텍스트로 스캔한다. 시그니처·반환형 불일치는 Maker 빌드 로그에서만 보인다.
11. **시그니처를 바꿀 때는 호출부를 같은 커밋에서 갱신한다.** 선언 262개를 일괄 변환하고 호출부를 뒤로 미루면, 그 사이 어떤 검증도 통과하지 못하는 구간이 생긴다.
12. **`.mlua`를 파일 전체 재작성으로 편집하지 않는다. 부분 편집만 허용한다.** (2026-07-27 신설, 실제 사고 기록.)
    F4 집행 중 `CharacterMetaLogic.mlua`를 통째로 다시 쓰면서 1행의 `@Logic` 애노테이션이 유실됐다. 결과:
    - Maker **빌드 에러 0** (애노테이션이 없어도 컴파일은 통과한다)
    - `audit_release.cjs` **ok=true**, 게이트 지표는 오히려 개선(ROLE_DEPENDENCY 10→7)
    - 그런데 Logic 싱글턴으로 **등록되지 않아** `_CharacterMetaLogic`이 런타임 nil

    즉 §9.3의 1·2·3번을 전부 통과하면서 4번만 깨지는 유형이다. 검출된 유일한 경로는
    Play 로그에서 **READY 마커 부재**를 확인한 것이었다. 따라서:
    - 편집 수단은 부분 치환(문자열 치환 / 지정 메서드 블록 삭제)으로 제한한다. 애노테이션·개행 규약을
      건드릴 수 없는 방식이어야 한다.
    - 사고가 났으면 `git checkout HEAD -- <파일>`로 되돌린 뒤 부분 편집으로 재작업한다. 기억에 의존해
      다시 타이핑하지 않는다.
    - 검증 기준을 "빌드 에러 0"이 아니라 **"빌드 에러 0 + Play READY 마커 확인"**으로 읽는다.
      READY 마커가 없는 클래스는 마커를 먼저 심고 나서 편집한다.
13. **지시서에 적힌 숫자도 실측으로 확인한다.** (2026-07-27 신설.)
    R-7은 하드코드 기준선을 "실측 216으로 갱신"하라고 지시했지만, F12-1(fixture 버킷 분리)이 이행된
    뒤의 실측은 **151**이었다. 216은 fixture·algorithm 상수를 튜닝 후보로 오집계한 값이다.
    지시서의 숫자를 그대로 옮겨 적는 것은 §9.4-9의 재발이다 — 문서에 적을 숫자는 **그 시점에 다시 돌린
    측정 결과**여야 한다.
14. **선언 데이터를 이름 추론으로 재생성하는 생성기를 돌리지 않는다. 그리고 "경고"로 둔 지표는
    회귀를 막지 못한다.** (2026-07-27 신설, 실제 사고 기록.)
    F10-c 커밋(`cf5d49c`)에 `tools/msw/class_roles.csv`의 **역할 85건**이 `FACADE_OR_SERVICE`로
    되돌아간 변경이 섞여 들어갔다. 원인은 `generate_class_roles.cjs`가 모든 행을
    `inferRoleFromName()`으로 재생성해 무조건 덮어쓰는 구조였고, 읽기 전용 모드가 없어서
    스모크 테스트의 `--check` 플래그가 **미지 인자로 무시되고 파일이 쓰였다.** 결과:
    - `audit_release.cjs` **ok=true, failures=0** 유지 (역할 위반은 `ROLE_DEPENDENCY` = **경고**)
    - 그런데 `ROLE_DEPENDENCY`가 **1 → 258**, `FACADE_OR_SERVICE` 0 → 80.
      R-6a·F1~F6 다섯 커밋의 성과 전량이 소실됐다.

    즉 §9.3의 1·2·3·4를 **전부** 통과하면서 진척만 사라지는 유형이다. §9.4-12(빌드는 통과하는데
    런타임이 죽는 유형)와 짝을 이루는 반대 방향의 사고다. 따라서:
    - **선언 데이터(`class_roles.csv`의 `role`)는 저작물이다.** 이름 추론은 신규 행의 초깃값에만 쓴다.
      파생 데이터(`owner` = 실제 폴더)만 재생성한다.
    - 생성기의 **기본 모드는 읽기 전용**으로 한다. 쓰기는 `--sync` 명시가 있어야 한다.
      미지 인자는 무시하지 않고 exit 2로 거부한다.
    - 커밋 전 `git diff --stat`에 **의도하지 않은 파일이 섞였는지** 본다. `cf5d49c`의 stat에는
      `class_roles.csv | 184 +++---`가 찍혀 있었고, 그것을 확인하지 않은 것이 유입 경로였다.
    - **경고 지표는 회귀 방어가 아니다.** 개선한 지표가 경고에 머무는 동안은 그 값을
      매 커밋 보고에 숫자로 적어 눈으로 지킨다(`ROLE_DEPENDENCY` 1, `fallback` 0).

### 9.5 R-6a — F2 역할 확정 (2026-07-27 실측으로 확인된 선행 조건)

**(a) 발견: 레이어 규칙은 역할을 읽지 않는다.**

`audit_release.cjs`에서 `roleOf()`(= `class_roles.csv`)를 읽는 곳은 **`classBudgets` 하나뿐**이다. 나머지 레이어 규칙은 전부 클래스명 접미사 정규식이다.

| 규칙 | 발동 근거 | 역할 읽음? |
|---|---|:--:|
| `LAYER_DIRECTION` | `/UILogic$/`, `/ApplicationLogic$/`, `/DomainLogic$/`, `/StorageLogic$/`, `/CatalogLogic$/` … | ✗ |
| `APPLICATION_PEER` | `/ApplicationLogic$/` | ✗ |
| `DOMAIN_ENTITY_ACCESS` | `/(?:DomainLogic\|PolicyLogic\|RulesLogic)$/` | ✗ |
| `DIRECT_DATA_SERVICE` / `DIRECT_DATA_STORAGE` | 접미사 | ✗ |
| `facadeLowerLayerRules` | 클래스명 집합 + 파일 경로 문자열 | ✗ |
| `classBudgets` | `roleOf(name)` | **✓** |

**따라서 `class_roles.csv`의 `role` 열만 고쳐도 `LAYER_DIRECTION`은 발동하지 않는다. 예산 상한만 바뀐다.** §2 F2가 지적한 "규칙이 코드의 60%에만 강제된다"는 상태가 그대로 남아 있다. F2를 실제로 닫으려면 **레이어 규칙을 접미사 → 역할 조회로 전환**해야 한다. 이것이 F2-3의 실질이다.

**(b) `FACADE_OR_SERVICE` 76건의 성격 (owner 폴더별 실측).**

| 위치 | 건수 | 판정 |
|---|---:|---|
| `Shared/Networking/` | 8 | 기계적. 전부 `GameRequestBridge*Logic`. 같은 폴더 `GameRequestBridgeComponent`는 이미 `BRIDGE`인데 정규식에 `*BridgeLogic`이 없어서 빠졌다 |
| `Shared/Persistence/` | 6 | 기계적. 코덱 5 + `PersistenceUnitOfWorkLogic` |
| `Shared/Common/` | 5 | 기계적. `CoreSchema`/`DeterministicRandom`/`FixedPointMath` + `ProjectReadiness`/`ValidationResult` |
| `Shared/UIShell/` | 4 | 기계적. 화면 코디네이터·상태·이벤트 버스 |
| `Shared/Storage/` | 3 | 기계적. 폴더명 그대로 |
| 나머지 24폴더 | 50 | 도메인 파사드 + 순수 계산 모듈 혼재 |

**(c) 결정: "폴백 0"의 의미는 폴백 버킷 해체이며, 진짜 파사드는 정식 역할로 승격한다.**

`AllianceLogic` `ChampionsLeagueLogic` `ManualExplorationLogic` `AutoExplorationLogic` `FacilityLogic` `SettlementLogic` `TransferMarketLogic` `CharacterMetaLogic` `GrowthLogic` `HeadlessCombatLogic` 등은 오분류가 아니라 **실제 호환 파사드**다. 없앨 대상이 아니다.
`FACADE_OR_SERVICE`가 위험한 이유는 "파사드라서"가 아니라 **규칙이 없는 상태라서**다. 따라서 정식 역할 `FACADE`를 신설해 §4 의존 허용표를 부여한다. 이름은 비슷하지만 게이트 입장에서는 "규칙 없음" → "규칙 있음"의 전환이다.

신설 역할 4종:

| 역할 | 대상 | 의존 허용 요지 |
|---|---|---|
| `FACADE` | 도메인 호환 파사드 | 자기 도메인의 Application/Domain/Policy/Catalog/Support 하위 계층. 상위(UI/Bridge) 및 타 도메인 파사드 금지 |
| `CODEC` | `Shared/Persistence/` 직렬화 계층 | Catalog + Common 유틸만. Domain/Application/UI 금지 |
| `UTIL` | `Shared/Common/` 순수 계산 | 다른 사용자 클래스 의존 0(최하위) |
| `UISHELL` | `Shared/UIShell/` 화면 셸 | UI 화면 + 이벤트 버스. Application/Domain/Storage 직접 호출 금지 |

**(d) 레이어화 문제가 여기서 풀리는 이유.**

**진짜 파사드는 도메인 루트에 남고 서브폴더로 내려가지 않는다.** 역할이 확정되면 6개 폴더의 이동 계획이 기계적으로 결정되고, 일부는 이동 자체가 불필요해진다.
예: `Season/`(7파일)은 이미 `CATALOG` 2 / `DOMAIN` 3 / `APPLICATION` 1 / 파사드 1이므로, 파사드를 루트에 두고 나머지를 내리면 끝난다.

**(e) 집행 순서 (3커밋).**

1. **커밋 A — 커밋 규칙 완화** (§3 F9 집행 규칙 1·3·6, §7-3·7·8·9). 문서만. Maker 검증 면제 대상.
2. **커밋 B — `class_roles.csv` 76건 재분류 + 신설 4역할 예산 등록.** CSV + `classBudgets`만. 이 커밋에서 바뀌는 게이트 동작은 **예산 상한뿐**이다.
3. **커밋 C — 레이어 규칙을 접미사 → 역할 조회로 전환 + `Architecture_Guide.md` §4 허용표.** 새로 드러나는 위반은 **`warnings`로만 리포트**하고 실패시키지 않는다.

**(f) 기준선 취급 — R-3 단서와의 관계.**

R-3은 "기준선 상향은 이번 한 번만 허용"이라고 못 박았다. 커밋 C에서 드러나는 `LAYER_DIRECTION` 위반을 `audit_baseline.json`에 **숫자 기준선으로 등록하지 않는다.** 대신 `warnings`로 노출하고 규모를 실측 보고한 뒤, 실제 수정으로 0으로 만든다. 위반 목록을 기준선으로 덮는 것은 §9.4-9(지표를 0으로 만드는 것과 문제 해결은 다르다)의 재발이다.

**(g) `.mlua` 변경 없음.** §5 Phase 0의 F2-1이 "이 단계에서는 아직 rename하지 않는다"고 규정한 대로, R-6a는 CSV·게이트·문서만 만진다. 클래스 rename은 §5 Phase 5-2로 남는다(1커밋 1클래스 유지).

### 9.6 Phase R 진행 현황 (2026-07-27 실측 기준)

R-0 ~ R-5 는 마감됐다. R-6 이후의 실제 상태는 §9.2 작성 시점과 다르므로 아래를 정본으로 본다.

**(a) 레이어 방향 위반 정리 — `ROLE_DEPENDENCY` 20 → 1**

R-6a 커밋 C가 레이어 규칙을 역할 조회로 전환한 뒤 드러난 위반을 실제 수정으로 닫았다.
기준선 등록은 하지 않았다(§9.5 (f) 준수).

| 단계 | 조치 | ROLE_DEPENDENCY |
|---|---|---:|
| R-6a 커밋 C 직후 | 위반 노출 | 20 |
| F1 | `SkillCatalogLogic` 죽은 위임 래퍼 17개 제거 (399→258줄) | 16 |
| F2 | `HeadlessCombatLogic` 죽은 재수출 24개 제거 (486→335줄), FACADE→DOMAIN | 13 |
| F3 | `UI/Policy` 뷰 빌더 4개 POLICY→PRESENTATION (판정 기준 = ExecSpace) | 10 |
| F4 | `CharacterMetaLogic` 죽은 재수출 30개 제거 (273→82줄), FACADE→SUPPORT | 7 |
| F5 | 레이어 방향 4건 — 통과 래퍼 우회 3건 + `DungeonResultReportLogic` PRESENTATION→DOMAIN 오분류 정정 | 3 |
| F6 | 레이어 방향 2건 — `CopyValue`를 UTIL 실소유자로, `ResolveAppearance`를 CODEC→DOMAIN 실소유자로 | 1 |
| F7 | `StatLabel` 통과 래퍼 제거(호출부 7건 직행) | 1 |
| F8 | 특수 편성 7메서드를 `ExpeditionMaintenanceSpecialFormationViewLogic`으로 분리 → `ExpeditionMaintenanceRosterPolicyLogic` POLICY→**PRESENTATION** 정정 | **0** |

목록이 0이 된 2026-07-27에 `ROLE_DEPENDENCY`를 **경고 → 실패로 승격**했다(§9.5(f)가 예고한 대로).
경고로 두면 회귀를 막지 못한다는 것은 §9.4-14 사고가 실증했다.

공통 원칙: **통과 래퍼(pass-through)를 우회해 실소유자로 직행시킨다.** 허용표(`role_dependencies.csv`)에
행을 추가해 통과시키는 안은 전 건 기각했다 — 전역 개방이라 다음 위반이 조용히 통과한다.

`combat SourcePin`은 F2와 F6에서 두 번 재동기했고 두 번 모두 **6개 지문 불변**을 Maker Play
`RunDiagnostics()` 실측으로 확인했다. 핀 변경은 `Combat/` 소스 해시 변경의 결과이며 시뮬레이션
결과 변경이 아니다.

**마지막 1건이 어떻게 닫혔나 — 예산이 막고 있었다.**

`POLICY->PRESENTATION: ExpeditionMaintenanceRosterPolicyLogic -> ClientDisplaySettingsLogic`.
이 클래스는 전 메서드가 ClientOnly이고 `BuildMainView` / `BuildRosterEntries` / `FormatItemSpec`처럼
로컬라이즈된 표시 DTO를 만든다 — PRESENTATION이 맞다. 막고 있던 것은 **예산**이었다:
503줄/26메서드 vs PRESENTATION 450줄/35메서드. 역할만 바꾸면 `CLASS_LINE_BUDGET`(hard failure)이 red가 된다.
예산 상향은 PRESENTATION 33개를 동시에 완화하므로 기각(§7-2).

두 단계로 닫았다.

1. `StatLabel` **통과 래퍼 제거** — 본문이 `return _ClientDisplaySettingsLogic:StatLabel(stat)` 한 줄이었고
   외부 호출부 7곳이 이 래퍼를 경유하고 있었다. 전부 실소유자로 직행(503→497줄).
   남은 엣지는 `BuildMainView`의 `FormatCharacterStats` 실사용이므로 래퍼 제거로는 닫히지 않는다.
2. **특수 편성 클러스터 분리** — `GetSpecialMemberRequired` `GetSpecialFormation`
   `InitializeSpecialSelections` `CycleSpecialSlot` `ValidateSpecialFormation` `BuildSpecialSlotLabels`
   `BuildSpecialView` 7메서드를 `UI/Presentation/ExpeditionMaintenanceSpecialFormationViewLogic`으로
   옮겨 **336줄/18메서드**로 축소 → PRESENTATION 정정.

기존 클래스로 흡수하는 안은 기각했다. `ExpeditionMaintenancePresenterLogic`(199줄, 여유 251줄)은
`.ui` 엔티티에 쓰는 `Apply*` 전용이고 이쪽은 엔티티를 만지지 않는 `Build*` view model이다 — 책임이 다르다.
신규 클래스라서 Maker가 `.codeblock`을 생성해야 하므로 Refresh를 편집과 같은 사이클에 넣었다.

같은 판정이 필요한 `ManualExplorationMapViewPolicyLogic`(543줄/24메서드)은 **위반을 만들지 않으므로**
정정이 급하지 않다. 예산 초과 없이 역할을 정정할 수 있게 되면 같은 방식으로 처리한다.

**(b) 토픽 결합 분리 — `ROLE_DEPENDENCY`에서 떼어냈다**

발행/구독을 각각 추출(`extractPublishedTopics` / `extractSubscribedTopics`)해 그래프를
토큰·결합·확장 3종으로 분리하고, 토픽 경유 위반은 `TOPIC_ROLE_CROSSING`(현재 13)으로
별 규칙으로 뺐다. 근거: 발행자는 구독자를 참조하지 않으므로 `SUPPORT->UI` 14건을
`ROLE_DEPENDENCY`에 합산하면 "이벤트 버스를 없애라"는 잘못된 수정을 유도한다.
`entry.deps`에 직접 합산하는 안(hard failure가 red가 됨)과 무시하는 안은 기각.
`AUGMENTED_MUTUAL_DEPENDENCY`(5) / `AUGMENTED_DEPENDENCY_SCC`(3)는 선재 부채이므로 warning으로 둔다.

**(c) §9.2 R-6 항목 중 이미 해소된 것 (재실측)**

| §9.2 R-6 항목 | 실측 상태 |
|---|---|
| 중복 경로 `Catalog/Catalog/` `UI/UI/` `Presentation/Presentation/` | **해소** (3커밋 / 29클래스 쌍 이동, 등록 실패 0) |
| 잔여물 삭제 (`audit_out.json`, `_tmp_*`, `refactor_*`/`split_*` 등 33개) | **해소**. `tools/msw` flat 48파일, 접두어 일치 잔여물 0건, 루트 `audit_out.json` 없음 |
| `TOPIC_ORPHAN` 공회전 | **해소**. 규칙 자체를 제거하고 발행/구독 분리 + `TOPIC_ROLE_CROSSING`으로 대체 |
| F13-3 (`extractSelfInjectionSupportEdges`를 SCC에 합산) | **해소**. `augmentedEdges` / `augmentedMutual` / `augmentedScc` 산출됨 |

**(d) F10-c 완료 (2026-07-27, `cf5d49c`) — 및 그 커밋이 유발한 회귀**

`tools/msw` flat 48파일 → 루트 13(상시 게이트 9 + 데이터 4) + `builders/` 19 + `inventory/` 5 +
`migrations/` 11. 전부 `git mv`, depth+1로 깨지는 경로 25파일 동시 재작성.
**게이트 진입점 9개는 루트에 남겼다** — `node tools/msw/audit_release.cjs`가 `.kiro/agents/dungeon-full.md`
와 AGENTS.md 지시문을 포함해 16곳에 하드코딩된 운영 계약이고, 일회성 35개를 빼면 루트가 곧 게이트이므로
F10-c가 지적한 "혼재"는 이미 닫힌다. `gates/` 이동안과 루트 shim 잔존안은 기각(후자는 Phase R이 계속
제거해 온 죽은 통과 래퍼를 진입점에 신설하는 것이다).

> ⚠️ 이 커밋에 **의도하지 않은 `class_roles.csv` 역할 85건 되돌림**이 섞여 들어갔다.
> `ROLE_DEPENDENCY`가 1 → 258이 됐는데도 게이트는 ok=true였다(해당 규칙이 경고이기 때문).
> 원인·복구·재발 방지는 §9.4-14에 기록했다. 복구 시점 실측: `ROLE_DEPENDENCY` 1, `fallback` 0.

**(e) F10-b 완료 (2026-07-27) — `master/` 파이프라인 공식화 (권장안 a)**

| 항목 | 조치 |
|---|---|
| `master/monsters.json` 32/32행이 `MonsterFullData.csv`와 불일치 | flat-combat 이관이 CSV에만 적용되어 있었다. **CSV를 진실로 보고** `basic_attack`·`patterns`를 master로 역전파. CSV는 1바이트도 바뀌지 않는다 |
| `master/manifest.json`에 `role` 열 신설 | `generator-input` 2개(`monsters` `events`) / `reference` 8개. "소비자 없음"과 "소비자가 조용히 사라짐"을 구분 가능하게 만든 것이 요점이다 |
| `MASTER_CSV_DRIFT` | 생성기를 `--dry-run`으로 실행해 `generation.changed`가 비어 있지 않으면 실패. 역전파 전 상태에서 `MonsterFullData.csv`로 실제 발화하는 것을 확인했다 |
| `MASTER_FILE_HASH` / `MASTER_*_UNDECLARED` / `MASTER_ROLE_*` | manifest가 이미 갖고 있던 path→schema→sha256 기록을 **처음으로 검증**한다. 실측: 이동 전 23개 해시 전부 정확했다 — 즉 레지스터는 살아 있었고 검사만 없었다 |
| JSON Schema 실검증 | **미도입.** 이 리포지토리는 `package.json`이 없는 stdlib 전용이라 ajv 도입은 오프라인 게이트에 의존성을 추가한다. `schemas/`는 해시로 고정되고 미등록 시 실패하므로 "문서 장식" 상태는 벗어난다 |
| `TUNING_CANDIDATE_REGRESSION` | `audit_baseline.json`의 `tuningNumberCandidatesExFixture` = **151**. 게이트가 `hardcode_inventory.cjs --summary`를 실행해 비교하므로 분류기가 복제되지 않는다. 임계값 150으로 낮춰 red가 되는 것까지 확인 |

잔여로 등록: `master/skills.json`이 같은 flat-combat 이관 이전 상태다(`MASTER_POSITIONAL_SELECTOR` 경고 2건).
`reference` 역할이라 재생성 보장 대상이 아니며, 선택자 교정은 콘텐츠 저작 판단이므로 게이트가 추측하지 않는다.

**(f) R-4 2차 완료 (2026-07-27) — 배선되지 않은 채 실패하던 감사 스크립트**

R-4는 `personality_catalog_regression.cjs` 하나를 고쳤지만 **같은 구조가 두 건 더 남아 있었다.**
`audit_phase10_data.cjs`와 `audit_canonical_dungeon_content.cjs`는 `audit_release.cjs`가 호출하지
않았고, 전자는 **서로 무관한 두 이유로 계속 red**였는데 게이트는 초록이었다.

| 실패 | 원인 | 조치 |
|---|---|---|
| `EquipmentCatalogData: expected headers ...` | flat-combat 이관이 추가한 `reachMilliOverride` 열이 `generate_phase10_locale_visual_data.cjs`의 `HEADERS` 목록에 반영되지 않았다. 이 열은 `EquipmentCatalogLogic`과 `weapon_reach_alignment.cjs`가 실제로 소비한다 | 기대 헤더에 추가 |
| `SkillVisualData.csv: canonical generated output drift` | ① `sortedByOrder`가 이름과 달리 **정렬하지 않았다** — 파생 출력 순서가 원본 CSV의 물리적 행 순서를 따라갔고, 이관이 `skill_guardian_challenge`(SLOT sortOrder 39)를 UNIQUE 블록 뒤에 append 하면서 커밋된 파일과 1행 어긋났다. ② 라이브 CSV의 줄바꿈이 **혼재**했다(CRLF 56 + LF 2) | ① `orderedByClassAndOrder` 신설 — `sortOrder`가 `skillClass`별로 스코프되므로(SLOT 1..39 / UNIQUE 1..18) 전역 정렬은 틀리다. 클래스 최초 등장 순서 → 클래스 내 `sortOrder` 순으로 정렬하고 클래스 내 중복을 검출한다. ② `--publish`로 줄바꿈 정규화 (내용 무변경) |

두 스크립트를 `regressionScripts`에 편입했다(총 5 → **7**).

추가로 **재발 자체를 막는 구조 규칙 `GATE_SCRIPT_UNWIRED`를 신설**했다.
`tools/msw` 루트의 게이트 진입점(`audit_*`, `*_regression`, `*_fingerprint`, `*_status`, `*_alignment`)은
실행 목록에 있거나 `deferredGateScripts`에 **이유와 함께** 등록되어 있어야 하고, 아니면 게이트가 실패한다.
"배선하는 것을 잊지 않기"를 습관이 아니라 계약으로 만든 것이다.

**(g) R-7 완료 (2026-07-27) — 문서 동기화**

| 문서 | 무엇이 틀렸나 | 조치 |
|---|---|---|
| `RootDesk/MyDesk/README_MAINTENANCE.md` | 존재하지 않는 `Application/` `Assets/` `Domain/` 최상위 폴더를 규정. 진입점 경로 4건 오류(`Application/FacilityJobApplicationLogic` 등). 존재하지 않는 `Docs/Project_Maintainability_Audit.md` 2회 참조. 파일 크기 기준 400/800/1200/2000줄이 게이트의 역할별 예산과 무관 | 실제 구조(도메인 축 1차 + 레이어 축 2차)로 재작성. 진입점 13건 실제 경로로 정정. 크기 기준은 **게이트 `classBudgets`가 정본**임을 명시하고 역할별 값을 인용. 없는 문서 참조는 `Architecture_Audit_Report.md` / 본 계획서로 교체 |
| `Docs/Operations/Release_Runbook.md` | "완료" 정의가 없고 게이트 내부 실행 목록이 3종으로 낡음 | **"완료의 정의" 절 신설** — 4개 조건 + READY 마커가 별 항목인 이유 + 빌드 에러 개수를 숫자로 기록 + 면제 조건 1개. 내부 실행 목록 7종으로 갱신, `GATE_SCRIPT_UNWIRED` 명시 |
| `.agents/skills/msw-scripting/references/verify-checklist.md` | "No errors ≠ Pass"는 있었으나 애노테이션 유실 유형과 빌드 에러 개수 기록 규칙이 없음 | **Step 3b 신설** — 빌드 에러 개수 전/후 숫자 기록, "빌드 에러 0 + READY 마커"가 기준선, `.mlua` 전체 재작성 금지, 엔진 파일 미변경 시 면제와 그 명시 의무. Step 4 판정표에 반영 |
| 본 문서 상단 링크 | `../Archive/Architecture_Improvement_Plan.md` — 존재하지 않음 | 실제 추적 파일 `Architecture_Improvement_Plan_old.md`로 정정 (untracked 상태는 이미 해소됨) |
| `Docs/Architecture_Guide.md` | §4 역할 허용표 / §6 `master/` 계약 / §8 감사 항목 | F10-b 커밋에서 갱신 완료 |

**(h) `audit_ui_qa` 14건 해소 + 게이트 배선 완료 (2026-07-27)**

| 규칙 | 건수 | 원인 | 조치 |
|---|---:|---|---|
| `CLOSE_Z_ORDER` | 12 | 규칙은 `CloseButton.displayOrder >= 900` **및** `Icon.displayOrder > CloseButton`을 요구하는데 실측은 2~10 / Icon 0 이었다. 즉 닫기 버튼이 콘텐츠에 가려질 수 있는 배치 | `CloseButton` 900 / `Icon` 901 |
| `HEADER_Z_ORDER` (경고 10) | 10 | `Window/Title.displayOrder >= 800` 요구, 실측 1~8 | `Title` 800. 상대 순서(Title < Close < Icon)를 보존하면서 둘 다 콘텐츠 위로 올린다 |
| `OVERLAY_ORDER` | 2 | `PopupGroup.GroupOrder >= 50`, `ToastGroup >= 60` 요구. 실측 14 / 15 — 화면 UI(0~13) 바로 위여서 새 화면을 추가하면 팝업이 화면 아래로 깔릴 수 있었다 | 50 / 60 |
| `DEFAULT_TINT_ALPHA` | 1 | `HeadquartersUI .../SETTINGS/Panel` 의 sprite alpha가 저작 기본 tint `0.235294119` 그대로였다(= 저작을 안 한 것과 구분되지 않음) | **0.85**. 프로젝트에서 가장 가까운 유사 사례(`ExpeditionMaintenanceUI .../GrowthItemsTab/UsePanel`, 창 내부 콘텐츠 패널)와 동일한 값으로 맞췄다. 전체 `.ui` alpha 분포를 실측해 고른 값이다 |

전부 UIBuilder `patch` / `patchComponent` 경유이고 구조 변경(추가·삭제·rename)이 없으므로 `.mlua`
UUID 바인딩은 영향받지 않는다. Play 프로브로 12개 `CloseButton`+`Icon` 이 전부 유효하고
`ButtonComponent` 가 살아 있음을, `SETTINGS/Panel` alpha 가 런타임에 0.85 로 적용됨을 확인했다.

해소 후 `audit_ui_qa.cjs` 를 `regressionScripts` 에 편입(총 7 → **8**)하고 `deferredGateScripts` 를
비웠다. 유예 목록이 비어 있어도 `GATE_SCRIPT_UNWIRED` 는 계속 동작하므로, 새 감사 스크립트를
배선 없이 추가하면 여전히 게이트가 실패한다.

**(i) 남은 작업**

1. **레이어 서브폴더 배치 — 대상은 6폴더가 아니라 3폴더다** (2026-07-27 범위 재산정).
   R-6의 6폴더 목록은 "파일 6개 이상인 평면 폴더"를 기계적으로 스캔한 것이어서 `{Domain}/`과
   `Shared/`를 구분하지 않았다. §3 F9의 "6파일 이상이면 서브폴더 의무"는 `{Domain}/`에 적용되는
   규칙이고, 같은 절의 목표 트리는 `Shared/`를 `Common/ Persistence/ Storage/ Networking/ UIShell/`로
   규정하며 그 아래 추가 중첩을 규정하지 않는다.

   | 폴더 | 역할 분포 실측 | 판정 |
   |---|---|---|
   | `Shared/Networking/` | BRIDGE 9 + SUPPORT 1 | **범위 밖** — 단일 레이어. 쪼갤 내용이 없다 |
   | `Shared/Persistence/` | CODEC 5 / CATALOG 2 / COMPONENT 2 / REGISTRY 1 / SUPPORT 1 / STORAGE 1 | **범위 밖** — 도메인이 아닌 인프라이고 `Persistence`가 이미 레이어명 |
   | `Shared/Storage/` | STORAGE 3 / SUPPORT 1 / CATALOG 1 / DOMAIN 1 | **범위 밖** — 같은 이유 |
   | `Season/`(7) | CATALOG 2 / DOMAIN 3 / APPLICATION 1 / FACADE 1 | **완료** — `Catalog/` `Domain/` `Application/`, FACADE는 루트 유지 |
   | `Combat/`(10) | DOMAIN 8 / POLICY 1 / FIXTURE 1 | **완료** — `Domain/` `Policy/` `Fixture/`, facade `HeadlessCombatLogic` 루트 유지 |
   | `Exploration/Auto/`(11) | DOMAIN 6 / POLICY 1 / CATALOG 1 / SUPPORT 1 / FACADE 1 / UTIL 1 / UI 1 | **완료** — `Domain/` `Policy/` `Catalog/` `Support/` `Util/` `UI/`, FACADE 루트 유지 |

   잔여 2폴더는 각각 별 커밋이다. 둘 다 `facadeLowerLayerRules`의 경로 문자열
   (`Combat/HeadlessCombat`, `Exploration/Auto/`)을 건드리므로 같은 커밋에서 게이트 경로를
   갱신해야 한다(§3 F9 집행 규칙 1·5). `Combat/`은 추가로 `CombatDeterminismFixtureLogic`의
   `SourcePin`이 `Combat/` 소스 해시이므로 **핀 3곳 재동기 + `RunDiagnostics()` 약 7분 +
   6지문 불변 확인**이 한 단위로 붙는다.

   공통 절차: `.mlua`+`.codeblock` 쌍 `git mv` → `generate_class_roles.cjs --sync`로 `owner` 갱신
   (역할·note는 보존된다) → 게이트 → Refresh + Play + 이동 클래스 등록 프로브.

`Docs/Hardcode_Tuning_Exceptions.md`는 2026-07-27 실측(**151**)으로 갱신 완료했다.
R-7이 지시한 216은 F12-1 이행 전 오집계 값이므로 채택하지 않았다(§9.4-13).

2. **Play 기동 로그 전량 판독** — **해소** (2026-07-27 W1).
   `maker_clear_logs` 1회 → Refresh → build 428건 Error 0 → Play → normal **154건** 전량 판독:
   Error **0**, Warning **0**, `DE-ARCH PROJECT_READY` 확인.
   최근 4커밋 대상 positive log: `DE-UI MAINTENANCE_SPECIAL_FORMATION_VIEW_READY`
   (`ExpeditionMaintenanceSpecialFormationViewLogic`), `DE-MONETIZATION-CATALOG READY`
   (`MonetizationCatalogLogic`), `DE-ARCH CONVENIENCE_APPLICATION_READY`
   (`SeasonPassApplicationLogic`), `DE-ARCH GAME_REQUEST_BRIDGE_SEASON_READY` 등 Season/Expedition 계열 READY 전부 확인.

**(j) push 상태.** `origin/main`은 여전히 `7ae781b`이다. §9.3 조건 3·4(W1)까지 충족했으므로
**push 가능** — 사용자 확인 후 `git push origin main`. **`ROLE_DEPENDENCY` 0 조건은 충족했다**(위 (a)).
