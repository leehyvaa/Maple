# 7차 아키텍처 개선 계획서 (2026-07-30)

> **보관 문서 — 2026-07-30 집행 완료**
>
> A-1~A-6, P-1~P-4, T-1~T-2, D-1~D-6의 판정과 검증이 끝난 기록이다.
> 이 문서의 지시문을 새 작업으로 재실행하지 않는다. 현행 구조 규칙은
> [`Docs/Architecture_Guide.md`](../Docs/Architecture_Guide.md), 최신 실측과 미결 경고는
> [`Docs/Architecture_Audit_Report.md`](../Docs/Architecture_Audit_Report.md), 완료 판정 절차는
> [`Docs/Operations/Release_Runbook.md`](../Docs/Operations/Release_Runbook.md)가 소유한다.

전수 재검토(구조·코드 품질·성능·폴더 구조) 결과를 바탕으로 한 개선 계획이다.
검토 시점 게이트 상태: `audit_release.cjs` **ok=true / failures=0 / warnings=3**, 273클래스 / 1,316엣지.

- 정본 규칙: [`Architecture_Guide.md`](../Docs/Architecture_Guide.md) (§9.1~§9.4 금지 규칙 포함)
- 지표 정본: [`Architecture_Audit_Report.md`](../Docs/Architecture_Audit_Report.md)
- 과거 종결 이력: [`Archive/`](README.md) — **이 계획서는 이미 완료·기각된 항목을 재제안하지 않는다** (§1 참조)

> 이 계획서는 "무엇을, 왜, 어떤 방향으로" 만 규정한다. 구현 코드는 포함하지 않는다.
> 각 항목의 실행자는 착수 전 반드시 §5(실행 규칙)와 Guide §9.1~§9.4를 읽는다.

---

## 0. 총평 — 잘 되어 있어서 건드리지 않는 것

이번 검토에서 아래 영역은 **의도적으로 개선 대상에서 제외**했다. 이미 잘 구현되어 있고,
건드리면 이득 없이 위험만 생긴다.

| 영역 | 판정 근거 |
|---|---|
| 의존 방향·순환·God object | 토큰 그래프 `mutual=0 scc=0`, 레이어 위반 0, 역할 게이트 실패 0. 5~6차에서 완결 |
| 클래스·메서드 크기 | 역할별 줄 예산 초과 0, 메서드 80줄 초과 0 |
| 영속성 계층 | DataStorage 호출 파일 5개로 격리, `Batch/Transact` 사용, dirty-only autosave, 로그인 write batch — 전부 양호 |
| 네트워크 동기화 | `@TargetUserSync` 2필드가 전부. 틱 단위 `@Sync` 쓰기 없음 |
| 프레임 틱 | **`OnUpdate` 사용 0건.** 전부 타이머 기반이며 짧은 간격 타이머에 무거운 작업 없음 |
| UI 부분 렌더 (기존분) | U-1(카운트다운 부분 패치)·U-2(활성 탭만 렌더)·스냅샷 시그니처 캐시 작동 확인 |
| 소형 도메인의 평탄 폴더 | Settlement(5)·Squad(4)·Inventory(4)·Player(5)·Endgame(4)은 규모상 평탄이 원칙적. **레이어 강제는 6차에서 기각된 항목** |
| `Shared/Common/` | 이름만 금지 패턴과 겹칠 뿐, 내용은 응집된 교차 유틸 7개 + readiness 게이트. 개명은 cosmetic이라 이동 비용 대비 손해 |
| 1파일 폴더 다수 | W3 레이어화의 부산물. 합치면 `.codeblock` 리스크만 늘어남 |
| Exploration ↔ Expedition 경계 | 실제 파일 배치가 Guide 어휘 경계와 일치. 큰 위반 없음 |
| Domain/Policy의 `nil` 센티넬 반환 | Guide §6이 명시한 의도된 계약 (Catalog만 ValidationResult 강제) |
| `self._T` 사용 | 실질 1건(로그 플래그) — 문제 없음 |
| 전투 시뮬 내부 마이크로 최적화 | **S-3~S-5는 6차에서 실측 근거(전투 6판 합 31ms)로 조건부 기각.** G-6 트리거 발동 전에는 재추진하지 않는다 |

## 1. 재제안 금지 목록 (과거 종결분)

새 세션이 이 계획서만 읽고 작업해도 사고가 나지 않도록, 이미 끝난 것을 명시한다.

- **완료**: 5차 F1~F15, 잔여 W1~W15, 6차 B·C(단 C-1 제외)·S-1/2/6·U-1~U-8·V-1~V-7·F-1~F-3·G-1/G-2 전부.
- **영구 포기**: C-1(로그인 경로 쓰기 통합 전/후 비교 — 개선 전 수치 미기록으로 재구성 불가).
- **기각(재제안 금지)**: 전면 클래스 rename(W12), `Expedition`→`Exploration` rename, flat 도메인 레이어 강제,
  Open/Close·list row·StatusText 전역 공통화, `PATROL_*` 도달 불가 분기 제거(회귀 가드로 존치), G-3(hotPath 예산 하향).
- **언어 제약으로 불가**: `UserDataSet` 타입 파라미터 선언(`LEA 4002`). `UserDataSet` 표면만 쓰는 파라미터는 `any`가 정답.
  `any`→구체 타입 전환 일반론은 Guide §9.4를 따른다 (§24 인용 시 §24.1까지).

---

## 2. 개선 항목 — Phase 1: 코드 유지보수성

게이트가 측정하지 않는 영역에서 실증된 중복·유령 표면이다. 이번 계획의 본론.

### A-1. Catalog 검증 스캐폴드 통합 — `FailCatalog` 37파일 / `GetDeclaredMinimum` 10파일 (우선순위: 최상)

**문제 (실측)**
- `method boolean FailCatalog(...)` + `method table ValidationFail(...)` 래퍼가 **37개 Catalog 파일**에 동일하게 복제되어 있다
  (전부 `_ValidationResultLogic:Fail`로 위임하는 동일 구조).
- `DataSetManifestData`에서 최소 행 수를 읽는 `GetDeclaredMinimum`이 **10개 파일**에 바이트급 복제
  (`AllianceCatalogLogic`, `MarketCatalogLogic`, `InventoryOperationCatalogLogic`, `ChampionsLeagueCatalogLogic`,
  `SquadRuleCatalogLogic`, `SharedStoragePolicyCatalogLogic`, `PersistenceRuntimePolicyCatalogLogic`,
  `SnapshotMatchCatalogLogic`, `PersonalityCatalogLogic`, `PersistenceDomainRegistryLogic`). `HasDeclaredRows`도 3곳 반복.
- 진단 계약이나 manifest 조회 규칙을 바꾸면 N곳을 손대야 하고, 한 곳만 어긋나도 조용히 분기된다.

**방향**
1. `GetDeclaredMinimum` / `HasDeclaredRows`를 공용 한 곳으로 통합한다. 소유자 후보는
   `_ValidationResultLogic`(UTIL) 또는 `MasterDataValueLogic`(UTIL) — **CATALOG→UTIL 의존은 허용표상 적법**이다.
   manifest도 UserDataSet이므로 `_DataService` 접근 규칙(Catalog/Repository/Registry/Validator/Policy만 허용)에
   저촉되지 않는 소유자를 고른다. UTIL이 `_DataService`를 읽는 것이 게이트에 걸리면 Registry
   (`PersistenceDomainRegistryLogic`이 아닌 manifest 전용의 기존 등록 소유자) 쪽으로 붙이되, **새 Logic 신설보다
   기존 등록 클래스에 흡수가 우선**이다 (Guide §3 "등록된 Catalog에 책임을 모으는 규칙").
2. `FailCatalog`/`ValidationFail` 래퍼는 **일괄 제거하지 않는다**. 각 파일의 로드 경로를 개별 확인하며
   `_ValidationResultLogic` 직접 호출로 바꾸고 래퍼를 지운다. `return false` 의미 4종 구분(Guide §9.2-1)과
   Fail 헬퍼 자기호출 확인(§9.2-2)을 파일마다 수행한다.

**위험·절차**
- 메서드 삭제는 **공개 표면 변경**이다 → 파일 단위 커밋 + Maker Stop → Refresh → build 0 → Play에서 해당
  Catalog의 `EnsureLoaded` positive log 확인. 37파일을 한 커밋에 넣지 않는다 (208파일 사고 `52b312e` 교훈).
- 권장 입도: 도메인당 1커밋 (Character 6파일, Skill 5파일 식으로 묶음).

**완료 기준**: `method boolean FailCatalog` grep 결과 1곳(공용 소유자) 이하, `GetDeclaredMinimum` 정의 1곳,
게이트 ok=true 유지, Play에서 `DE-ARCH PROJECT_READY` + 대표 Catalog READY 로그 확인.

---

#### ✅ A-1 완료 (2026-07-30)

**실측 정정**: `ValidationFail` 정의는 계획서의 37이 아니라 **41**이었다. `FailCatalog`는 37로 일치.
호출부는 계획서에 없던 수치로, `self:FailCatalog(...)` **172곳**(전량 `return` 문) /
`self:ValidationFail(...)` **160곳**. 두 래퍼 모두 **외부 호출 0건**(전부 파일 내 `self:`).

**계획서 지시에서 벗어난 판단 2가지 (의도적)**

1. **"FailCatalog 일괄 제거 금지"는 지켰으나, 방법이 달랐다.** 계획서는 "각 파일에서 `_ValidationResultLogic`
   직접 호출로 바꾸고 래퍼를 지운다"고 했다. 그러나 `FailCatalog`는 단순 위임이 아니라
   **`table` → `false` 타입 변환 어댑터**였다. `Fail`은 항상 truthy한 table을 돌려주므로,
   지시대로 `Fail`로 직결하면 `if not self:EnsureLoaded() then` 류 boolean 가드 **126곳이 조용히 뒤집힌다**
   (`52b312e`와 동형). → 소유자에 `FailFalse`(로그는 `Fail`과 동일, 반환은 boolean `false`)를 신설한 뒤 그쪽으로 직결했다.

2. **커밋 입도를 "도메인당 1커밋"이 아니라 "위험 종류당 1커밋"으로 잡았다.** Guide §9.1-8 기준.
   도메인으로 쪼개면 `ValidationFail`(안전) 제거와 `FailCatalog`(위험) 제거가 한 커밋에 섞여
   문제 발생 시 원인 분리가 불가능해진다.

**커밋 4건**

| 커밋 | 내용 | 규모 |
|---|---|---|
| `1c6b530` | A-1 전반 — `GetDeclaredMinimum`/`HasDeclaredRows`를 신설 `DataSetManifestCatalogLogic`으로 통합 | 14파일 -252줄 |
| `192bd01` | `FailFalse` 신설만 (동작 변화 0) | 1파일 +10 |
| `cfa2082` | `ValidationFail` 41개 제거, 호출 160곳 → `_ValidationResultLogic:Fail` | 44파일 -164줄 |
| `d7b910b` | `FailCatalog` 37개 제거, 호출 172곳 → `_ValidationResultLogic:FailFalse` | 40파일 -185줄 |

**소유자 결정**: 신규 클래스 없이 기존 `ValidationResultLogic`(UTIL, `Shared/Common`)에 `FailFalse`를 흡수.
`FailCatalog`는 `_DataService`를 쓰지 않아 `audit_release.cjs:499`의 접미사 판정과 무관하다.
(반면 `GetDeclaredMinimum`은 `_DataService`를 읽으므로 UTIL 불가 → CATALOG 신설이 불가피했다.)

**결정론 핀 재동기 2회**: 대상 파일 중 일부가 `combat_regression`의 `SourcePin` 해시 집합에 포함되어
핀이 두 번 이동했다(`be8b586f` → `dfccf6b9` → `d37be987`). 매번 정적 2곳 갱신 + **실제 Play에서
`RunDiagnostics` 재실행**으로 6개 시나리오 지문이 바이트 동일함을 확인했다. **지문 값 자체는 불변** —
기준선 완화가 아니라 실측 반영이다.

**최종 검증**: `FailCatalog` grep **0**, `GetDeclaredMinimum` 정의 **1**, `FailFalse` 정의 1 / 호출 172,
게이트 `ok=true failures=0`, build Error 0, Play `DE-ARCH PROJECT_READY` + `DOMAIN_FIXTURE_OK cases=61 failed=0`
+ 전 Catalog READY, `DE-COMBAT-FIXTURE SUMMARY ok=true scenarios=6`.

**총 순감**: 4커밋 합계 **-601줄**.

> **[A-1 전반 완료 2026-07-30 — `GetDeclaredMinimum`/`HasDeclaredRows` 통합. 단 계획서의 소유자 후보 2개는 모두 게이트에 막혔다.]**
>
> **소유자 선정 — 계획서 제안 전부 불가, CATALOG 신설로 해결 (사용자 결정)**
>
> | 후보 | `_DataService` 접미사 게이트 (`audit_release.cjs:499`) | CATALOG→해당역할 의존 허용표 | 판정 |
> |---|---|---|---|
> | `MasterDataValueLogic` (UTIL) | ❌ `ValueLogic` 불허 | ✅ UTIL 허용 | 불가 |
> | `ValidationResultLogic` (UTIL) | ❌ `ResultLogic` 불허 | ✅ | 불가 |
> | `ContentValidatorLogic` (VALIDATOR) | ✅ | ❌ CATALOG→VALIDATOR 행 없음 | 불가 |
> | **`DataSetManifestCatalogLogic` (CATALOG 신설)** | ✅ `CatalogLogic` 허용 | ✅ 동일 역할 | **채택** |
>
> 게이트는 `_DataService` 사용을 **클래스 이름 접미사**(`CatalogLogic|RepositoryLogic|RegistryLogic|ValidatorLogic|PolicyLogic`)로만
> 판정한다. 따라서 UTIL에 manifest 조회를 두는 계획서 §A-1 방향 1은 **구조적으로 불가능**했다. 기존 등록 REGISTRY는
> `PersistenceDomainRegistryLogic` 하나뿐이고 계획서가 명시적으로 이를 배제했으므로, "기존 클래스 흡수 우선" 규칙의
> 예외로 **CATALOG 신설**을 택했다.
>
> **실측 정정 — "바이트급 복제 10파일"은 부정확했다.** 실제로는 **4개 변종**이었다.
>
> | 변종 | 파일 | 시그니처 | 정수 검사 |
> |---|---|---|---|
> | 1 | `AllianceCatalogLogic` | `(string dataSetName)` | 인라인 `math.floor` |
> | 2 | 7파일 | `(string dataSetName)` | `_MasterDataValueLogic:IsInteger` |
> | 3 | `PersonalityCatalogLogic` | **파라미터 없음**(`"PersonalityData"` 하드코딩) | `IsInteger` |
> | 4 | `PersistenceDomainRegistryLogic` | **파라미터 없음**(하드코딩) | 인라인 `math.floor` |
>
> 계획서가 경고한 "조용한 분기"는 **이미 발생한 상태**였다(정수 검사 2종 · 시그니처 2종). 통합으로 변종 2를 정본화했다.
> `HasDeclaredRows` 3곳은 주석 외 완전 동일했다.
>
> **결과**: 정의 11곳 → **1곳**(`RootDesk/MyDesk/Shared/Catalog/DataSetManifestCatalogLogic.mlua`), 호출부 29곳 전량 전환.
> 파라미터 없는 2개 변종은 데이터셋명을 호출부에서 명시하도록 바꿨다. `tools/msw/class_roles.csv`에 CATALOG로 등록.
>
> **검증**: 게이트 ok=true / failures=0 · Refresh 후 build log 368건 **전량 Info**(LIA 1114/1115 오탐), Error 0 ·
> Play에서 `DE-ARCH PROJECT_READY` + 전환 10파일 전부 READY 로그 확인
> (`ALLIANCE_CATALOG_OK` / `CHAMPIONS_CATALOG_READY leagues=2` / `PERSONALITY_CATALOG_READY traits=6` /
> `INVENTORY_OPERATION_CATALOG_READY` / `MARKET_CATALOG_READY rules=37` / `SQUAD_RULE_CATALOG_READY` /
> `SNAPSHOT_MATCH_CATALOG_READY bands=7` / `SHARED_STORAGE_POLICY_READY` / `PERSISTENCE_RUNTIME_POLICY_READY` /
> `DE-PERSIST DOMAIN_REGISTRY_OK domains=8`) · `DE-TEST DOMAIN_FIXTURE_OK cases=61 failed=0`
>
> **남은 A-1 작업**: `FailCatalog`/`ValidationFail` 37파일 (계획서 방향 2 — 일괄 제거 금지, 도메인당 1커밋).

### A-2. `SkillCatalogLogic` 유령 파사드 정리 (우선순위: 상)

**문제 (실측)**: 외부 호출은 `ProjectReadinessLogic:EnsureLoaded()` **1건뿐**이다. `GetSkill` / `GetUniqueSkill` /
`CanonicalSkillId` / `GetGrowthStatIds` 등 다수 위임 메서드는 호출자가 없다. Guide도 "일반 호출자는 typed catalog
직접 사용"을 명시하는데, 이 클래스는 `classBudgetOverrides` 좁은 예외까지 차지하고 있어 신규 기여자가 잘못된
진입점으로 오인하기 쉽다.

**방향**: 내부 `self:` 호출 여부를 먼저 전수 확인한 뒤, 미사용 위임 메서드를 삭제하고
`EnsureLoaded`(+ 실제로 쓰이는 migration/projection 호환 기능)만 남긴다. 슬림화 후
`classBudgetOverrides`에서 이 클래스 예외를 축소·삭제할 수 있는지 확인한다 (예산 예외 축소는 게이트를 조이는
방향이므로 허용).

**위험·절차**: 공개 표면 변경 — Maker 재등록 + `SKILL_CATALOG_INVALID` readiness 경로가 계속 동작하는지 Play 확인.
파일 이동(T-1의 `Skill/Catalog/` 이동)과 **같은 커밋에 넣지 않는다** (Guide §9.1-8: 이동과 로직 변경 분리).

---

#### ✅ A-2 완료 (2026-07-30)

**실측**: 계획서가 "다수 위임 색인"이라고 한 것은 구체적으로 **32개 중 30개**였다.
메서드당 외부/내부 호출을 전수 집계한 결과:

| 메서드 | 외부 `_SkillCatalogLogic:` | 내부 `self:` | 판정 |
|---|---|---|---|
| `EnsureLoaded` | **1** (`ProjectReadinessLogic`) | 27 | 유지 |
| `ValidateLoadedCatalog` | 0 | 1 (죽은 `ValidateCatalog`에서만) | 삭제 |
| 나머지 30개 | **0** | **0** | 삭제 |

문자열 기반 동적 호출 0건, `.model`/`.ui`/`.map`/`.csv` 참조 0건도 확인했다.
**260줄 → 35줄**(-234), 메서드 32 → 2.

**`ValidateCatalog`도 삭제한 이유**: 실제 검증은 이밌 `EnsureLoaded` → `BuildEnsureLoaded` 안에서
`SkillCatalogIntegrityPolicyLogic:ValidateLoadedCatalog()`가 수행하므로, 이 다섬은 아무도 부를 지 않는
두 번째 경로에 지나지 않았다.

**계획서 지시에서 벗어난 판단 1가지 (의도적)**

계획서는 "`classBudgetOverrides`에서 이 클래스 예외를 **축소·삭제**할 수 있는지 확인"이라고 했다.
확인한 결과 **삭제하면 오혀려 느슬해진다**:

| | 예외(기존) | CATALOG 기본 | 실측 |
|---|---|---|---|
| lines | 400 | **850** | 35 |
| methods | 55 | 45 | 2 |

예외를 지우면 `role=CATALOG` 기본으로 폴백해 줄 상한이 400 → 850으로 **2배 상향**된다.
삭제 대신 **60/6으로 교재**해 예외를 래츣(ratchet)으로 바꿨다 — 지운 유령 표및이 조용하게 다시
자라나면 게이트가 먼저 잡는다. 일부러 20/1로 낮추어 `CLASS_LINE_BUDGET` /
`CLASS_METHOD_BUDGET` 실패가 뜨는 것을 확인해 **살아 있는 계약임을 실증**하고 원복했다.

`facadeLowerLayerRules`의 `SkillCatalogLogic` 항목(하위 모듈의 역방향 참조 금지)은 살려두었다.
그것도 조이는 방향의 가드다.

**커밋 2건** (위험 종류로 분리 — Guide §9.1-8)

| 커밋 | 내용 | 위험 종류 |
|---|---|---|
| `369a99e` | 공개 표면 30개 삭제 (-234줄) | 런타임 회기 |
| `7b21a31` | 게이트 예산 예외 조이기 | 도구 설정 |

**검증**: 게이트 `ok=true failures=0`, build 368건 전량 Info / Error 0,
Play `SkillCatalogLogic.OnBeginPlay → DE-GDD09 SKILL_DATA_OK version=MASTER_0.3.0`(남긴 `EnsureLoaded`가
실행되었다는 positive 증거) + `DE-ARCH PROJECT_READY` + `DOMAIN_FIXTURE_OK cases=61 failed=0`, Error 0.

**보류**: T-1의 `Skill/Catalog/` 파일 이동은 이 커밋에 포함하지 않았다(지시 준수).

### A-3. GameRequestBridge Character Meta 경로 통일 (우선순위: 중)

**문제**: 8개 도메인 브리지는 `DispatchMutation`/`DispatchJsonMutation`/`DispatchRead`로 인증·응답이 중앙화됐지만
(6차 V-4 성과), `GameRequestBridgeCharacterLogic`의 Character Meta 요청들(155~234행 부근)만
`Authorize → _CharacterMetaLogic:Handle*` 수동 템플릿 + 별도 결과 채널로 남아 있다. 브리지에 요청을 추가할 때마다
어느 패턴을 쓸지 판단해야 하고, 실패 응답 경로가 `REQUEST_RESULT` 일반 경로와 갈라진다.

**방향**: `GameRequestBridgeSupportLogic`에 Meta 계열용 dispatch 헬퍼 하나를 추가해 인증 + 핸들러 호출 +
`CHARACTER_META_RESULT` 발행을 묶는다. V-4와 동일한 성격의 마무리 작업이며, 완전 데이터 드리븐 RPC 테이블은
mLua 시그니처 제약상 비용 대비 이득이 없으므로 **하지 않는다**.

**완료 기준**: Character 브리지의 수동 템플릿 반복 제거, `RATE_LIMITS_READY functions=<n>` 불변, Meta UI 흐름 Play 확인.

#### ✅ A-3 완료 (2026-07-30) — 커밋 `209f3d1`

**실측**: 계획서가 "155~234행 부근"이라고 한 범위는 구체적으로 **7개 요잭**
(`Snapshot`/`Rename`/`Customize`/`Interact`/`Personality`/`InstructorTendency`/`InstantScout`).
같은 파일의 다른 16개는 이밌 `DispatchMutation` 한 줄이었다. **70줄 → 44줄**.

**새 헬프를 따로 만든 이유**(계획서 지시와 일치): 결과 채널이 다름.

| | 일반 요잭(16) | Meta 요잭(7) |
|---|---|---|
| 실패 발행 | `bridge:ReceiveResult` | `_CharacterMetaLogic:ReceiveMetaResult` |
| 이벤트 | `REQUEST_RESULT` | `CHARACTER_META_RESULT` |

기존 `DispatchMutation`을 그대로 쓸 수 없어 `DispatchMetaMutation`을 신설했다.
이 헬프는 **인증 게이트만 소유**하고, 성공 결과는 Meta 핸들러가 자기 채널로 발행한다(기존 유지).

**계획서에 없는 추가 조치 — 게이트 이름 화이트리스트 제거**

`audit_release.cjs`의 `RPC_AUTH` 검사는 Dispatch 헬프 4개 이름을 하드코딩하고 있었다.
새 헬프를 그 목록에 말없이 넣으면, 이후 **"인증을 임은 헬프"도 이름만 추가하면
통과**한다 — 게이트가 도장 찍는 기계로 전락된다.

그래서 목록을 지우고, 지원 Logic을 스캔해 **자기 몸통에서 `Authorize*`를 호출하는
`Dispatch*`만** 유효한 인증 경로로 인정하는 파생 관출로 바꿨다.
새 헬프에서 인증 5줄을 지워 보니 `RPC_AUTH` **7건이 실제로 실패**했다(원복 후 ok).

**검증**: 게이트 `ok=true`, build 368건 전량 Info / Error 0,
Play에서 `RequestCharacterMetaSnapshot` 직접 호출 →
`DE-GDD09 CLIENT_RESULT operation=Snapshot ok=true code=OK`
(인증 → 핸들러 → `CHARACTER_META_RESULT` 발행까지 완주했다는 positive 증거).
`RATE_LIMITS_READY functions=77` 불변, `PROJECT_READY` + `DOMAIN_FIXTURE_OK cases=61 failed=0`, Error 0.

---

### A-4. 죽은 메서드·산재 유틸 정리 (우선순위: 중)

**문제 (실측)**
- `GrowthLogic`의 `Contains` / `GetPreset` / `FindEmptySlot` / `GeneralSkillIndex`는 외부 호출이 없다
  (외부 사용은 `HasGeneralSkill`, `ResolvePendingOffer*` 3메서드뿐). 삭제 전 내부 `self:` 호출 전수 확인 필요.
- `Contains`(4곳), `Roll`(4곳), `ParseBoolean`(4곳+) 같은 소형 유틸이 도메인마다 재구현되어 있다.

**방향**
1. 죽은 메서드는 삭제한다 (공개 표면 변경 절차 준수).
2. 산재 유틸은 **일괄 이관하지 않는다**. Shared Common의 기존 UTIL(예: `MasterDataValueLogic`)에 공용 버전을 한 번
   추가하고, **신규 코드부터 공용 버전 사용을 규칙화**한다. 기존 사용처는 다른 이유로 그 파일을 열 때만 교체한다
   (6차 S-3 재개 조건과 같은 점진 규칙 — 가독성 단독 목적의 대량 수정 금지).
   단, `Roll`은 결정론 시드 소비 경로에 걸릴 수 있으므로 **시드를 만지는 Roll은 통합 대상에서 제외**한다 (Guide §9.1-7).

#### ✅ A-4 완료 (2026-07-30) — 커밋 `21b232d`

**도달성 실측 정정**: 계획서에 적힌 4개 외에 죽은 래퍼 2개가 더 있었다. 게이트의 정본 mLua 파서
(`collectMethodBlocks` / `stripMluaForScan`)로 `GrowthLogic` 전 메서드의 외부 `_GrowthLogic:` 호출과 내부
`self:` 호출 그래프를 다시 만들었다.

| 삭제 메서드 | 외부 호출 | 내부 호출 | 판정 |
|---|---:|---:|---|
| `GetPreset` / `Contains` / `FindEmptySlot` / `GeneralSkillIndex` | 0 | 0 | 계획서 기재 죽은 표면 |
| `RollGeneralSkill` | 0 | 0 | 죽은 래퍼 |
| `RollGeneralSkillAtLevel` | 0 | 1 | 위 죽은 래퍼만 호출하는 연쇄 사망 |

`RollGeneralSkillCandidatesAtLevel`은 이름이 비슷하지만 실제 정산 경로
`ResolvePendingOfferWithInheritanceBonus_ApplySkillOffers`가 호출하므로 **유지**했다. 삭제 후 외부 진입점
`HasGeneralSkill` / `ResolvePendingOffer` / `ResolvePendingOfferWithInheritanceBonus`에서 시작한 도달성 그래프는
남은 메서드 **17개 전부 도달 가능**이다. 결과는 메서드 23→17, **-57줄**.

**소형 유틸 판단**: 기존 `Contains`/`ParseBoolean` 사용처는 계획대로 일괄 이관하지 않았다. 이번 변경에서
호출자가 없는 공용 메서드를 먼저 추가하면 A-4가 새 유령 표면을 만드는 모순이므로, 공용 API 추가는 **최초 신규
소비자와 같은 변경에서** `MasterDataValueLogic` 등 기존 Shared UTIL에 두고 그 신규 코드부터 사용한다.
기존 복제는 해당 파일을 다른 이유로 수정할 때만 점진 교체한다. `Roll` 4종은 실제로 서로 다른 V1 결정론 전략과
도메인 seed 계약을 사용하므로 통합 대상에서 제외했다.

**검증**: 게이트 `ok=true failures=0`, 기존 augmented 경고 3건만 유지. Maker Stop→Refresh 후 build
**368건 전량 Info / Error 0**. Play에서 `DE-ARCH PROJECT_READY`,
`DE-TEST DOMAIN_FIXTURE_OK cases=61 failed=0`, `RATE_LIMITS_READY functions=77`을 확인했고,
서버 직접 호출로 `DE-A4 GROWTH_SURFACE_OK methods=17 roll=5512 chance=0`을 남겨 공개 표면 재등록과
살아 있는 `GrowthLogic` 실행을 증명했다. runtime Error/Warning 0.

### A-5. Application 공개 메서드 반환 계약 통일 (우선순위: 중)

**문제 (실측)**: 같은 Application 안에서 반환 계약이 혼재한다. 예 —
`ExplorationSettlementApplicationLogic`의 `ClaimManual`/`ClaimAuto`는 `{ ok, code, ... }` envelope인데
`ApplyManualCharacterMeta`는 `return false`만 반환해 호출부가 실패 원인을 알 수 없다.

**방향**: **Application의 공개(cross-role 호출) 메서드**는 envelope 반환으로 통일한다. Domain/Policy 내부
predicate의 `nil`/`false` 센티넬은 Guide §6 의도이므로 건드리지 않는다. 대상 선별은 Application 13클래스의
공개 메서드 중 `return false`/`return nil`로 끝나는 실패 경로만 조사해 확정한다 (일괄 치환 금지 — §9.2-1).

#### ✅ A-5 완료 (2026-07-30) — 커밋 `3908e99`

- 역할 카탈로그의 실제 Application은 **12클래스**, cross-role 공개 메서드는 **77개**였다. 계획서의
  13클래스 표기는 실측과 달라 이 완료 기록에서 정정한다.
- 공개 메서드 전수 조사 결과, 실패를 bare `nil`로 반환하던 메서드는
  `EndgameApplicationLogic.BuildOwnedPublicSnapshot` 1개뿐이었다.
- 이 메서드를 성공 `{ ok=true, code="OK", snapshot=... }`, 실패
  `{ ok=false, code="SQUAD_INVALID", snapshot=nil }` envelope로 통일하고 내부 소비자
  `PublishSnapshot`/`QueryEndgame`이 envelope를 해제하도록 함께 변경했다. 외부 호출자인
  `GameRequestBridgeComponent`는 envelope를 그대로 전달한다.
- 계획서 예시의 `ApplyManualCharacterMeta`와 짝 메서드 `ApplyAutoCharacterMeta`는 외부 호출 0건인
  내부 메서드이고, `false`가 실패뿐 아니라 정상적인 “변경 없음”도 뜻한다. 따라서 공개 계약 대상에서
  제외하고 유지했다. `FindOwner`/`FindCharacter`류 내부 탐색 센티넬도 Guide §6에 따라 유지했다.
- 변경 후 공개 Application 메서드의 bare `false`/`nil` 실패 반환은 **0건**이다.

검증: gate `ok=true`(기존 augmented warning 3건 유지), build 368건 전량 Info·Error 0,
Play severe 0, 직접 호출
`DE-A5 APPLICATION_ENVELOPE_OK ok=true code=OK snapshot=true`.

### A-6. 순수 pass-through Support 심 정리 + Support 패턴 문서화 (우선순위: 하)

**문제**: `AutoExplorationFacadeSupportLogic`은 한 줄 위임 2개(`BuildAppendAutoDecisionTrace`,
`BuildSimulateWithFrozenSnapshot`)만 가진 의존성 우회 심이다. 이름은 파사드지만 실체는 엣지 심이라 오해를 유발한다.
더 넓게는 UI↔LifecycleSupport / Component↔Support 분리가 self-injection 0을 달성한 대신 "한 기능 = 두 파일"의
인지 비용을 만들었는데, 이 트레이드오프가 문서에 없다.

**방향**
1. 순수 pass-through 심은 호출부를 실소유자로 직접 연결할 수 있는지 (역할 허용표 안에서) 확인 후 제거.
   허용표상 직접 연결이 금지라서 심이 존재하는 것이라면 **존치하고 파일 첫 주석에 존재 이유를 명기**한다.
2. `Architecture_Guide.md` §2 역할표 아래에 "Support 분리는 self-injection 부채 없이 줄 예산을 지키기 위한
   의도적 패턴이며, `sessionKey`/`view` 번들 계약으로 결합한다"는 근거 문단을 추가한다 (새 세션의 오판 방지).

#### ✅ A-6 완료 (2026-07-30) — 커밋 `5713da3`

- 호출자 `AutoExplorationLogic`은 `FACADE`, 실제 소유자
  `AutoExplorationTraceLogic`/`AutoExplorationSimulationLogic`은 `DOMAIN`이며 역할 허용표가
  `FACADE → DOMAIN`을 허용한다. 두 의존성은 같은 파사드의 다른 메서드에서도 이미 직접 사용 중이었다.
- 따라서 경계 보호 근거가 없는 `AutoExplorationFacadeSupportLogic`을 `.mlua`/`.codeblock` 쌍과
  역할 카탈로그에서 제거하고, 두 호출을 실제 소유자에게 직접 연결했다.
- `Architecture_Guide.md` §2에 Support 분리의 목적, `sessionKey`/`view` 번들 계약, 한 줄
  pass-through 제외 원칙을 문서화했다.

검증: gate `ok=true`(역할 위반 0, 기존 augmented warning 3건 유지), build 368건 전량
Info·Error 0, Play 직접 호출
`DE-A6 DIRECT_DOMAIN_OK trace=1 simOk=false simCode=DIRECTIVE_INVALID`, severe 0.

---

## 3. 개선 항목 — Phase 2: 성능

전투 시뮬 내부(S-3~S-5 기각 영역)를 제외한, 실측 가능한 프레젠테이션 경로다.
**모든 성능 항목은 착수 전 실측 → 착수 후 실측**으로 존폐를 판단한다 (6차 교훈: 등급은 실측으로 기각될 수 있다).

### P-1. 전투 리플레이 모션 틱의 컨텍스트 재할당 제거 (우선순위: 상 — per-tick)

**문제 (실측)**: `MOTION_TICK_SECONDS` 반복 타이머마다
`ExpeditionPresentationSupportLogic.BuildReplayContext()`(205~251행)가 중첩 테이블 ~10개를 새로 조립하고,
`ExpeditionReplayMotionPresenterLogic.GetReplayUnitIds()`(41~48행)가 매 호출 리스트를 복사한다.
전투 재생 내내 틱 단위 GC 압력이 생긴다.

**방향**: 리플레이 세션 시작 시 컨텍스트를 1회 조립해 재사용하고 틱에서는 스칼라 필드만 갱신,
`OrderedUnitIds`는 복사 없이 순회. **결정론과 무관한 프레젠테이션 경로**임을 착수 시 재확인한다.

**완료 기준**: 전투 재생 1회 기준 틱당 테이블 할당 횟수 감소를 로그/프로파일로 실측, 리플레이 연출 회귀 없음(Play 육안 + cue 로그 동일).

#### ✅ P-1 완료 (2026-07-30) — 커밋 `a2ee6d9`

- 착수 전 런타임 동일성 측정은
  `DE-P1 BEFORE contextReused=true idsReused=false ids=6`이었다. 계획서 작성 시점의 예상과 달리
  `BuildReplayContext()` 중첩 컨텍스트는 6차 커밋 `310c231`에서 이미 캐시되어 첫 생성 뒤 재사용되고
  있었으며, 남은 틱당 할당은 `GetReplayUnitIds()`의 caller-owned 배열 1개였다.
- 외부 호출자의 방어 복사 계약은 유지하고, `UpdateMotionInterpolation()` 내부 틱 순회만
  `EnsureCache()` 후 불변 `OrderedUnitIds`를 직접 사용하도록 바꿨다. 따라서 모션 틱 임시 테이블은
  **1개 → 0개**다.
- 이 경로는 엔티티 위치 보간만 수행하는 ClientOnly 프레젠테이션이며 전투 판정·결정론 데이터는
  변경하지 않는다.

검증: gate `ok=true`(기존 augmented warning 3건 유지), build 368건 전량 Info·Error 0,
Play에서 100틱 직접 실행
`DE-P1 AFTER contextReused=true tickScratchTables=0 ticks=100 ids=6 completed=true`, severe 0.

### P-2. 틱 경로의 `GetEntityByPath` 반복 조회 캐시 (우선순위: 상 — per-tick)

**문제 (실측)**
- `ManualExplorationUILogic.ApplyMapCamera`(450~458행): 마커 타이머 틱마다 맵 레이어 3개를 path 문자열 연결로 재조회.
- `ManualExplorationUILogic.GetArrowEntity`(738~741행): 화살 미니게임 틱마다 path 조회.

**방향**: 화면 Open/BeginPlay 시점에 엔티티 참조를 캐시하고 틱에서는 캐시만 사용. 화면 닫힘/세션 리셋 시 캐시
무효화가 §9.3(세션 리셋 ≠ teardown) 규칙과 충돌하지 않게 "일시 상태" 쪽으로 분류한다.

#### ✅ P-2 완료 (2026-07-30) — 커밋 `6a9cf66`

- 착수 전 Play 기준 `ApplyMapCamera`는 호출마다 path 조회 3회, 화살 타이머는 6개 화살 기준 틱마다
  path 조회 6회였다:
  `DE-P2 BEFORE mapPathLookupsPerCall=3 arrowPathLookupsPerTick=6 arrowCount=6`.
- 맵 레이어 3개는 BeginPlay/Open에 캐시하고 유효하지 않을 때만 복구하며, 화살은 라운드 시작의 기존
  초기 배치 루프에서 최초 1회씩 캐시한다. 두 틱 경로는 이후 캐시만 사용한다.
- 캐시는 권위 세션 상태가 아닌 일시 프레젠테이션 바인딩으로 분류했다. Close에서 명시적으로 비우고,
  다음 Apply/Open에서 재구성하므로 세션 리셋을 teardown으로 오인하지 않는다.

검증: gate `ok=true`(기존 augmented warning 3건 유지), build 368건 전량 Info·Error 0,
Play 100틱 직접 실행
`DE-P2 AFTER mapPathLookupsPerTick=0 arrowPathLookupsPerTick=0 mapStable=true arrowStable=true
cacheCleared=true cacheRebuilt=true ticks=100 arrows=6`, severe 0.

### P-3. 이펙트·프레젠테이션 상시 로그에 published 게이트 (우선순위: 중 — per-event, S-6 연장)

**문제 (실측)**: `PresentationEffectPlayerLogic`(74~88행)은 COMPLETE 로그만 `IsPublishedPlay` 가드가 있고
`DE-EFFECT PLAY` 등은 항상 발화한다. `ExpeditionCombatSessionOrchestratorLogic`의 `DE-PRESENTATION *` 계열도
가드가 없다. 전투 1판에 이벤트 수만큼 문자열 연결 + 로그가 쌓인다.

**방향**: 6차 S-6(251478b)과 동일 기준 — 이벤트성 로그는 `Environment:IsPublishedPlay()` 게이트 또는 제거.
단 회귀 fixture가 파싱하는 지문 로그는 제외 대상을 먼저 확인한다 (전투 지문 바이트 동일성 계약).

#### ✅ P-3 완료 (2026-07-30) — 커밋 `89e3e50`

- 두 대상 클래스의 로그 marker를 코드·게이트·문서 소비자와 대조했다. 자동 회귀 도구가 파싱하는 이벤트
  성공 로그는 0개였다.
- `PLAYER_READY`, `REPLAY_CUE_DISPATCH_READY` 준비 지문과 모든 실패/거부/타이머 오류 로그는
  상시 유지했다.
- 이펙트 재생·부착·정지와 전투 화면·전환·모션 시작 성공 로그 **11곳**은 문자열 조립까지
  `not Environment:IsPublishedPlay()` 내부로 옮겼다. 공개 환경의 이벤트 성공 로그 사이트는
  **11 → 0**이다.

검증: gate `ok=true`(기존 augmented warning 3건 유지), build 368건 전량 Info·Error 0,
비공개 Play에서 `STATIC_BOUND`/`STATIC_PLAY`/`MOTION_INTERPOLATION` 로그가 그대로 발화하고
`DE-P3 GATE_OK published=false effectOk=true timerStarted=true publishedEventLogSites=0`, severe 0.

### P-4. 수동 탐험 맵 dirty 부분 렌더 (우선순위: 하 — per-event, 선택)

**문제**: `ManualExplorationMapGraphPresenterLogic.SupportRender`(119~124행)가 명령/스냅샷 응답마다
노드→엣지→라이벌→인텔→인카운터 풀 패스를 돈다. per-frame이 아니므로 체감은 클릭 버스트 시점에 한정된다.

**방향**: U-1/U-2에서 쓴 시그니처 비교 패턴을 확장해 노드/포그/라이벌 dirty 시그니처로 부분 패치.
**착수 전 실측에서 렌더 1회 비용이 무시 가능하면 기각**하고 이 문서에 기각 근거를 남긴다.

#### ✅ P-4 완료 (2026-07-30) — 커밋 `5c539f9`

- 실제 `GRAPH_13_COMPACT` 화면에서 동일 상태 전체 렌더 20회를 측정한 결과
  `totalMs=12073.0`, **평균 603.65ms/회**로 기각할 수 없는 비용이었다.
- 맵 테마, 노드·포그·엣지, 라이벌·trace intel·encounter를 별도 시그니처로 분리했다. 원시 상태의
  시그니처를 먼저 비교하고 dirty일 때만 DTO 생성과 UI pool 패치를 수행한다.
- Open/Close에서 시그니처를 비워 새 세션의 첫 렌더는 항상 전체 적용한다. 현재 위치·이동 가능 노드,
  방문/발견 상태, active edge, 라이벌 위치/출처, trace/encounter 변경을 각각 시그니처에 포함했다.
- 1차 구현은 DTO를 만든 뒤 비교해 평균 452ms에 그쳤다. 프로파일
  `themeMs=1434, graphMs=3990, detailMs=1194`(각 20회)를 근거로 비교 순서를 원시 상태 우선으로
  바꿨고, 최종 동일 상태 렌더는 `totalMs=4452.0`, **평균 222.6ms/회**가 되었다.
  기준선 대비 **63.1% 감소**다.

검증: `DE-P4 SIGNATURE_OK graphDetects=true detailDetects=true`, gate `ok=true`
(method max 80, 기존 augmented warning 3건 유지), build 368건 전량 Info·Error 0,
Play severe 0.

### P-5. (조건부 — 지금 하지 않음) Catalog deep-copy 읽기 메모이즈

S-5 조건부 기각을 존중한다. `hotPathCatalogLookup` 36/50 여유가 있고 G-6 재평가 트리거(콘텐츠 규모 성장)가
발동하기 전에는 착수하지 않는다. 트리거 발동 시 대상은 "읽기 전용 + 동일 키 반복" 호출부의 세션 스코프
메모이즈로 한정하며 쓰기/변이 경계의 방어 복사는 유지한다.

---

## 4. 개선 항목 — Phase 3: 폴더·이름 정리 (소수만)

폴더 구조는 전반적으로 원칙적이다(§0). 이동은 **이름↔폴더 불일치가 검색·감사를 실제로 오도하는 소수**만 한다.
`.mlua`+`.codeblock` **쌍 git mv**(내용 미편집), 이동 커밋과 로직 커밋 분리, 이동 후 Maker Refresh + 등록 확인이 필수다.

### T-1. 이름↔폴더 불일치 이동 (우선순위: 중)

| 현재 | 이동 후 | 근거 |
|---|---|---|
| `Exploration/State/SnapshotMatchCatalogLogic.mlua` | `Exploration/Catalog/` | `*Catalog`가 State/에 있음 |
| `Exploration/Domain/RivalEncounterPolicyLogic.mlua` | `Exploration/Policy/` (신규 폴더) | `*Policy`가 Domain/에 있음 |
| `Skill/SkillCatalogLogic.mlua` | `Skill/Catalog/` | Catalog/ 형제가 있는데 루트 잔존. **A-2 슬림화 커밋과 분리해 이후 수행** |
| (선택) `Character/AppearanceCodeLogic.mlua`, `Character/AvatarEquipmentAppearanceLogic.mlua` | `Character/UI/` 또는 `Character/Presentation/` | 프레젠테이션 성격이 루트 잔존. 역할 선언(`class_roles.csv`)과 일치하는 쪽으로 |

이동하지 않는 것: 루트 facade들(의도적 배치), `ManualExplorationPresentationCatalogLogic`(Guide의 Presentation 경계
leaf 정의와 일치), `Replay/`의 `ExpeditionReplay*`(허용), Shared/Persistence·Networking 세분화(이득 < 비용).

#### ✅ T-1 완료 (2026-07-30) — 커밋 `5efffb5`, `fcd3fb1`

- `SnapshotMatchCatalogLogic` → `Exploration/Catalog/`,
  `RivalEncounterPolicyLogic` → `Exploration/Policy/`,
  `SkillCatalogLogic` → `Skill/Catalog/`로 이동했다.
- 세 대상 모두 `.mlua`/`.codeblock` 100% rename이며 내용 변경은 없다. 새 Policy 폴더의
  `.directory`는 Maker Refresh가 생성한 `CoreVersion=26.7.0.0` 메타데이터를 그대로 등록했고,
  `class_roles.csv` 경로도 동기화했다.
- 선택 대상은 이동하지 않았다. `AppearanceCodeLogic`은 `CODEC`,
  `AvatarEquipmentAppearanceLogic`은 `DOMAIN`이라 제안된 `UI/Presentation`으로 이동하면 역할 선언과
  불일치한다.

검증: 이전 경로 6개 없음·새 경로 `.mlua`/`.codeblock` 6개 존재, gate `ok=true`,
build 368건 전량 Info·Error 0, Play
`DE-T1 MOVE_REGISTRATION_OK snapshot=true skill=true directive=BALANCED`, severe 0.

### T-2. 역할-이름 불일치의 주석 고정 (우선순위: 하, rename 금지)

`CharacterMetaLogic`(이름은 Domain풍, 실제 SUPPORT 채널), `GrowthLogic`(Facility/ 아래 FACADE),
`DungeonResultReportLogic`(Presentation/ 아래 DOMAIN 역할) 등은 **rename하지 않는다** (W12 판정 존중).
대신 `class_roles.csv` 주석 방식대로 파일 상단/역할 CSV에 한 줄 근거를 고정해 오판을 막는다.

#### ✅ T-2 완료 (2026-07-30) — 커밋 `5f42638`

- `CharacterMetaLogic`은 bridge-facing `SUPPORT` 채널, `GrowthLogic`은 하위 Growth 소유자에 위임하는
  호환 `FACADE`, `DungeonResultReportLogic`은 `run.resultReport` 권위 상태를 만드는 `DOMAIN`이라는
  근거를 각 파일 상단에 고정했다.
- CharacterMeta/DungeonResultReport의 역할 CSV에는 이미 상세 근거가 있어 유지했고, 자동 등록
  문구만 있던 Growth의 CSV 근거를 보강했다. rename과 API 변경은 없다.

검증: gate `ok=true`(역할 위반 0, 기존 augmented warning 3건 유지), build 368건 전량
Info·Error 0, Play fixture 61건 통과·severe 0.

---

## 5. 개선 항목 — Phase 4: 게이트·문서 위생

### D-1. 문서-실측 드리프트 갱신 (우선순위: 상, 저비용)

> **[종결 2026-07-30]** 완료. 단 **계획서가 인용한 수치 자체가 낡아 있었다** — 실측으로 정정했다.
>
> | 항목 | 계획서 서술 | 2026-07-30 실측 |
> |---|---|---|
> | classes / edges | 273 / **1,316** | 273 / **1,202** (`edgeCountStripped`, D-4 반영) |
> | augmentedEdges | (없음) | 1,221 |
> | SUPPORT / STORAGE / UTIL / APPLICATION | 32 / 9 / 8 / 12 | **31 / 9 / 8 / 12** (A-6 반영) |
> | `hotPathCatalogLookup` | (Audit 문서 36) | **34** (계약 ≤36) |
> | `tuningNumberCandidates` | 142 → 139 하향 | **142 = 기준선 142** (D-2 참조) |
>
> `Architecture_Audit_Report.md` §2를 「2026-07-30 실측」으로 갱신하고 낡은 값(269 / 1,167 / 139)이
> 낡았다는 사실을 문서에 명기했다. 최종값 `silentValidationBail 70 / diagnostics 130`,
> `fillerComments 762(기준선 796)`까지 반영했다. `Hardcode_Tuning_Exceptions.md`는
> 최종 실측일·이력 표·본문 3곳(37·86·92행)을 142로 정정했다.

실측과 정본 문서가 어긋난 곳이 확인됐다. 문서만 갱신한다 (기준선 파일은 D-2에서 별도).

- `Architecture_Audit_Report.md` §2: 269클래스/1,167엣지 → **273클래스/1,316엣지**로 재실측 갱신
  (역할 분포도 SUPPORT 30→32, STORAGE 7→9, UTIL 7→8, APPLICATION 13→12 등 재집계).
- `Hardcode_Tuning_Exceptions.md`: "기준선 151" 서술 → 실제 `audit_baseline.json`은 이미 **142**.
  이력 표에 142 행을 추가하고 본문 숫자를 정정.

### D-2. tuning 기준선 142 → 139 하향 (우선순위: 상, 저비용)

> **[종결 2026-07-30 — "이미 달성됨". 전제가 틀렸다.]**
>
> 이 항목은 **139로 내릴 여유가 있다**고 전제했으나 실측은 **142 = 기준선 142(여유 0)**였다.
> 139는 2026-07-28 시점 값이고, 그 후 실측이 142로 **늘었다**.
>
> 기준선을 151 → 142로 내린 것은 **6차 `310c231`이 이미 수행**했다(`git log -S`로 확인).
> `Hardcode_Tuning_Exceptions.md`가 그 변경을 따라가지 못해 "기준선 151 / 여유 12건"이라는
> 낡은 서술이 남아 있었고, 이 계획서는 그 낡은 문서를 근거로 D-2를 세운 것이다.
>
> 따라서 **"1건만 늘어도 실패"는 이미 복원된 상태**이며 `audit_baseline.json`은 변경하지 않았다.
> 실측(142)보다 낮은 값을 적으면 그것은 하향이 아니라 **게이트를 즉시 red로 만드는 허위 기준선**이다.
> 더 줄이려면 숫자 조정이 아니라 튜닝 상수 3건의 CSV/Rule 실이관이 필요하고, 그것은 콘텐츠 저작
> 판단이므로 게이트 위생 커밋과 분리한다(사용자 결정: **142 유지 + 근거 기록**).

`Hardcode_Tuning_Exceptions.md`가 스스로 예고한 작업("다음 구조 작업에서 함께 조인다"). 실측 139로
`tuningNumberCandidatesExFixture`를 내려 "1건만 늘어도 실패"를 복원한다. **기준선을 내리는 커밋은 허용**이며
문서 갱신(D-1)과 별 커밋으로 한다. 하향 직전 재실측으로 139가 여전한지 확인.

### D-3. G-6 성능 기준선 민감도 재보정 — 사용자 결정 필요 (우선순위: 중)

미결 부채(Audit §9): `baselineWorstMs=80`은 7회 실측(85~164) 전부보다 작고, `warnThresholdMs=240`은 최대 관측
164보다 커서 **7회 모두 침묵**했다. 감시 장치가 재평가 트리거 역할을 못 한다.

옵션 (결정은 사용자):
1. warn 임계를 실측 분포 상단(예: p95≈170~180)으로 **내려** 민감도를 복원 — 임계 하향이므로 §9.1-5(기준선 상향
   금지)와 충돌하지 않음. baseline 80은 역사 기록으로 유지.
2. 분산 원인(머신/시드/코드 경로)을 먼저 특정하는 계측 추가 후 재보정.
3. 현상 유지 (트리거 민감도 낮음을 감수).

권장은 1 + 부팅 시 `worstRunMs` 기록을 회귀 로그로 남기는 것.

> **[종결 2026-07-30 — 사용자 결정: 선택지 3 현상 유지.]**
> `baselineWorstMs=80` / `warnThresholdMs=240` 둘 다 변경하지 않았다. 코드 변경 없음.
> **감시 민감도가 낮다는 부채를 의식적으로 지고 가는 선택**이며, 근거 데이터는
> `Architecture_Audit_Report.md` §「2026-07-29 실측」의 G-6 관측 표(7회 85~164)에 이미 있다.
> 재개 조건: 분산 원인(머신 / 시드 / 코드 경로)을 특정하거나 warn이 최초로 발화할 때.
> 이 항목은 P-계열처럼 실측으로 기각된 것이 아니다 — **사용자 정책 결정으로 보류**된 것이다.

### D-4. (선택) G-4 성격의 저장 호출 회귀 계약 신설 (우선순위: 하)

> **[완료 2026-07-30 — 커밋 `cf05987`]**
>
> C-1의 기존 로그인 write 예산 4개 시나리오에 C-2 dirty autosave 3개 시나리오를 더해
> `STORAGE_WRITE_BUDGET` 7개 fixture로 확장했다. 현재 실측 상한은 로그인
> `bootstrap ≤1 + reconcile ≤1`, autosave 1회 `write ≤1`이며, clean tick 0회도 정상 계약이다.
> `PlayerSaveCoordinatorComponent:SaveDirtyAndWait`가 실제 `BatchSetAndWait` 직전부터 호출 수를
> 계수하고 같은 예산 검사로 보고하므로 fixture를 통과해도 운영 경로가 분리되지 않는다.
> 검증용 DataStorage 호출은 추가하지 않았다.
>
> 검증: gate `ok=true`, build 368건 전량 Info·Error 0, Play
> `STORAGE_WRITE_BUDGET_OK cases=7 ... autosaveMax=1`,
> 실제 로그인 `LOGIN_WRITE_BUDGET calls=0 max=2 ok=true`, runtime severe 0.

C-1(전/후 비교)은 영구 포기됐지만, **앞으로의** 회귀 방어는 별개다. 로그인 bootstrap과 autosave 1회의
DataStorage 호출 수를 fixture로 계수해 상한 계약을 만든다. 기준선은 목표치가 아니라 **현재 실측값**으로 잡는다
(§9.2-5). 이득이 작다고 판단되면 스킵 가능.

### D-5. (관찰 유지) augmented 순환 경고 3건

> **[관찰 종결 2026-07-30 — 계획대로 유지.]**
> P-1은 replay context 재사용과 unit ID 캐시만 바꿨고 event topic·구독자는 건드리지 않아 mutual 경고가
> 자연 해소되지 않았다. 최종 gate는 토큰 그래프 `mutual=0 / scc=0`, augmented 그래프
> `mutual=2 / scc=1`, warning 3건으로 기존 부채와 정확히 같다. 억지 topic 재지정은 하지 않았다.

`CharacterDetailUILogic↔UIScreenStateLogic`, `ExpeditionCombatSessionOrchestratorLogic↔UIPresentationEventBusLogic`
mutual 2건 + UI/Presentation 41클래스 topic 경유 SCC 1건. 토큰 그래프는 clean이므로 지식 결합이 아니라 런타임
도달성 문제다. 해소 수단은 구독자 이동 또는 topic 재지정뿐이며, 억지 해소는 버스의 존재 이유를 해친다.
**이번 계획에서는 착수하지 않고 경고로 유지**한다. 단 P-1(Orchestrator 수정) 작업 시 topic 재지정으로 mutual 1건이
자연 해소되는지 곁눈으로 확인한다.

### D-6. 필러 주석 잔고 점진 감소 (우선순위: 하, 상시 규칙)

> **[이번 계획 적용 기록 2026-07-30]**
> 다른 작업으로 연 파일에서만 정리한다는 규칙을 지켰다. D-4가 연
> `PlayerSaveCoordinatorComponent`의 필러 9건을 세대 스냅샷·동시 변경·dirty-save 계약 설명으로 교체해
> 최종 잔고를 **771 → 762건**(기준선 796)으로 낮췄다. 일괄 치환은 하지 않았으며 이 항목은 이후에도
> 별도 일감이 아닌 상시 규칙으로 계속된다.

계획 수립 당시 잔고 786건(기준선 796). G-2 게이트가 신규 유입은 차단하므로, **다른 이유로 파일을 열 때만** 해당 파일의 필러
주석을 실제 의도 설명으로 교체하거나 삭제한다. 일괄 치환은 금지(V-1 판정 유지). 별도 작업 항목으로 잡지 않는다.

---

## 6. 실행 규칙 (모든 항목 공통)

1. **순서**: D-1·D-2(저비용 위생) → A-1(최대 항목, 도메인 단위 분할) → A-2 → P-1·P-2·P-3 → A-3~A-6 → T-1 →
   D-3(사용자 결정 후). P-4·D-4는 선택.
2. **커밋 입도**: 공개 표면 변경(메서드 삭제·시그니처 변경)은 1커밋 1클래스. 폴더 이동은 이동만 담은 커밋.
   문서와 기준선 파일은 별 커밋. 대량 일괄 치환 금지.
3. **검증 루프**: 커밋마다 `node tools/msw/audit_release.cjs` ok=true 확인 → Maker Stop → Refresh Workspace →
   build Error 0 → Play → runtime Error 0 + 해당 기능 positive log. **Play 없는 완료 판정 금지** (§9.2-6).
4. **금지 재확인**: `.mlua` 전체 재작성 금지, `.codeblock` 수동 조작 금지(쌍 git mv만 허용), `.ui`/`.model`/`.map`
   직접 편집 금지, 기준선 상향 금지, 결정론 계약(시드 소비 순서·mixer 계수) 불변, `return false` 일괄 치환 금지.
5. **성능 항목 존폐**: P-계열은 착수 전 실측을 먼저 남기고, 개선 후 실측으로 증명한다. 실측이 미미하면 항목을
   기각하고 본 문서에 기각 근거를 기록한다 (지표를 만들지 말고 문제를 해결할 것).
6. **이 문서의 수명**: 항목 종결 시 상태를 이 문서에 갱신하고, 전체 종결 후 실측 결과를
   `Architecture_Audit_Report.md`에 이관한 뒤 본 문서를 `Archive/`로 보관한다 (5~6차와 동일 절차).

## 7. 항목 요약표

| ID | 항목 | 우선순위 | 성격 | 위험 |
|---|---|---|---|---|
| A-1 | Catalog 스캐폴드 통합 (FailCatalog 37 / GetDeclaredMinimum 10) | 최상 | 중복 제거 | 공개 표면 변경 다수 — 도메인 단위 분할 필수 |
| A-2 | SkillCatalogLogic 유령 파사드 정리 | 상 | 죽은 표면 제거 | readiness 경로 회귀 확인 |
| A-3 | Bridge Character Meta 경로 헬퍼 통일 | 중 | 일관성 | 낮음 (V-4 연장) |
| A-4 | 죽은 메서드 제거 + 소형 유틸 점진 통합 | 중 | 정리 | Roll은 결정론 경로 제외 |
| A-5 | Application 반환 envelope 통일 | 중 | 계약 일관성 | 호출부 동시 수정 필요 |
| A-6 | pass-through Support 심 정리·문서화 | 하 | 인지 비용 | 낮음 |
| P-1 | 리플레이 모션 틱 컨텍스트 재사용 | 상 | per-tick 할당 제거 | 연출 회귀 육안 확인 |
| P-2 | 틱 경로 GetEntityByPath 캐시 | 상 | per-tick 조회 제거 | 캐시 무효화 시점 (§9.3 구분) |
| P-3 | 이펙트 로그 published 게이트 | 중 | per-event | 회귀 fixture 지문 로그 제외 |
| P-4 | 수동 탐험 맵 dirty 부분 렌더 | 하(선택) | per-event | 실측 후 존폐 |
| P-5 | Catalog deep-copy 메모이즈 | 조건부 보류 | — | G-6 트리거 전 착수 금지 |
| T-1 | 이름↔폴더 불일치 이동 3~5건 | 중 | 구조 위생 | 쌍 git mv + 이동 전용 커밋 |
| T-2 | 역할-이름 불일치 주석 고정 | 하 | 문서화 | 없음 (rename 금지) |
| D-1 | 문서-실측 드리프트 갱신 | 상 | 문서 위생 | 없음 |
| D-2 | tuning 기준선 142→139 하향 | 상 | 게이트 조임 | 하향 직전 재실측 |
| D-3 | G-6 민감도 재보정 | 중 | 감시 복원 | **사용자 결정 필요** |
| D-4 | 저장 호출 회귀 계약 신설 | 하(선택) | 회귀 방어 | 기준선은 실측으로 |
| D-5 | augmented 순환 경고 | 관찰 유지 | — | 착수 안 함 |
| D-6 | 필러 주석 점진 감소 | 상시 규칙 | — | 일괄 치환 금지 |
