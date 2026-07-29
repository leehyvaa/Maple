# DungeonExplorers 전수 아키텍처 감사 보고서

이 문서는 현재 프로젝트의 객체 책임, 의존 방향, 영속성, 정적 DB, 디자인 패턴과 사람이 직접 관리할
콘텐츠·에셋 경로를 전수 감사한 결과입니다. 구현 규칙은 `Architecture_Guide.md`, 실제 편집 절차는
`Asset_Management_Guide.md`와 `RootDesk/MyDesk/Data/Catalogs/{DATA,ASSET}_EDIT_HERE.md`를 기준으로 합니다.

## 1. 감사 범위와 판정 방법

- `RootDesk/MyDesk/**/*.mlua`의 모든 사용자 클래스와 정적 호출 관계
- UI → Bridge → Application → Domain/Policy → Catalog/Repository/Storage 방향
- 직접 상호참조, Tarjan SCC 순환, Application peer 호출, facade 역참조
- 플레이어 aggregate, Unit of Work, 공유 저장소 CAS, saga/outbox와 operation idempotency
- 모든 UserDataSet/LocaleDataSet의 pair, UUID, manifest, PK, 최소 행, FK와 방어적 복사
- 코드의 표시 문구, RUID, 콘텐츠 ID 목록, 수치·확률·시간·비용·좌표 하드코딩
- 클래스 줄 수·메서드 수·fan-in/fan-out과 God object 재발 가능성
- 스킬·장비·몬스터·아바타·던전·월드 맵 에셋을 사람이 찾고 교체하는 절차

숫자는 네 종류로 분류했습니다.

1. **라이브 튜닝값**: 확률, 시간, 비용, 상한, 좌표, 색상, 속도, 가중치. typed CSV가 소유합니다.
2. **검증 계약**: CSV 값의 허용 범위, 필수 행 수, FK와 정렬 연속성. Catalog 코드가 보호합니다.
3. **구조·프로토콜 계약**: `schemaVersion`, 배열 index, MSW DataStorage 결과 코드, 영속 ID 포맷입니다.
4. **결정론 알고리즘·fixture**: hash/mixer와 readiness 표본입니다. 밸런스값으로 위장해 DB에 넣지 않고
   공통 Strategy 또는 명시적 테스트 계약으로 유지합니다.

`hardcode_inventory.cjs`도 이 구분을 별도 집계하므로 스키마 버전을 밸런스 후보로 오인하지 않습니다.

## 2. 최종 구조 판정

### 2026-07-28 실측 (현행 정본)

5차 개선 계획 F1~F15와 후속 W1~W15가 전부 종결됐다. 두 계획서는
[`Archive/`](../Archive/README.md)로 보관했고, **이 절이 지표의 정본**이다.

```text
node tools/msw/audit_release.cjs
  ok=true  failures=0  warnings=5
```

| 축 | 실측 | 계약 |
|---|---:|---|
| classes / edges(stripped) | 269 / 1,167 | — |
| `mutual` / `scc` | 0 / 0 | 실패 규칙 |
| `applicationPeerEdges` / `layerViolations` / `facadeBackReferences` | 0 / 0 / 0 | 실패 규칙 |
| `oversizedClasses` | 0 | 실패 규칙 |
| `ROLE_DEPENDENCY` 위반 / `TOPIC_ROLE_CROSSING` | 0 / 0 | 실패 / 경고 |
| `augmentedEdges` / `augmentedMutual` / `augmentedScc` | 1,186 / 2 / 1 | 경고 (선재 부채) |
| `selfInjectionParam` / `Write` / `AnyWrite` | 0 / 0 / 0 | 실패 규칙 (raw 53 / 695는 dataset 파라미터 허용목록) |
| `methodLineBudgetMax` / `over80` | 80 / 0 | 예산 80 |
| `hotPathCatalogLookup` | 36 | ≤50 |
| `uiEntityMax` / `manualExplorationUiEntities` | 173 / 123 | ≤300 |
| `facadeOrServiceRoleCount` (역할 폴백) | 0 | 실패 규칙 |
| `tuningNumberCandidates` | 139 (기준선 151) | 초과 시 실패 |
| `master/` 선언 파일·계약 / `driftedCsv` | 10 · 13 / 0 | 실패 규칙 |
| `.mlua` / `.codeblock` | 269 / 269 (쌍 일치) | 실패 규칙 |
| `.ui` / UserDataSet / LocaleDataSet / CSV / manifest 행 | 16 / 145 / 1 / 146 / 145 | 실패 규칙 |
| Server RPC | 79 | rate limit 등록 확인 대상 |

역할 분포 269클래스: CATALOG 39 · DOMAIN 48 · PRESENTATION 36 · SUPPORT 30 · POLICY 23 ·
APPLICATION 13 · UI 13 · FACADE 9 · BRIDGE 9 · COMPONENT 8 · STORAGE 7 · UTIL 7 · LOADER 6 ·
REPOSITORY 5 · **CODEC 4** · UISHELL 4 · AGGREGATE 3 · FIXTURE 2 · VALIDATOR 2 · REGISTRY 1.

> CODEC이 7 → **4**로 줄어든 것은 2026-07-28 레거시 persistence 코덱 sunset 결과다(§9 참조).

잔여 경고 5건은 전부 선재 부채이며 기준선으로 덮지 않고 노출만 한다.

| 경고 | 대상 |
|---|---|
| `AUGMENTED_MUTUAL_DEPENDENCY` 2 | `CharacterDetailUILogic`↔`UIScreenStateLogic`, `ExpeditionCombatSessionOrchestratorLogic`↔`UIPresentationEventBusLogic` |
| `AUGMENTED_DEPENDENCY_SCC` 1 | UI/Presentation topic 경유 체인 |
| `MASTER_POSITIONAL_SELECTOR` 2 | `master/skills.json`의 `BACKMOST_ENEMY`, `FRONTMOST_ENEMY` (role=`reference`라 재생성 보장 대상 아님) |

<details>
<summary>이전 회차 기록 (2026-07-25 ~ 2026-07-26)</summary>

> **2026-07-26 갱신 (Phase 4–5)**: `audit_release.cjs` **ok=true**, `combat_regression.cjs` **ok=true**. `hotPathCatalogLookup` **5** (목표 ≤50). `ManualExplorationUI.ui` **123** 엔티티 (이전 799, 목표 ≤300). UI 풀: `NodePrefab`/`EdgePrefab`/`RivalPrefab` + `ManualExplorationMapPresenterLogic` 런타임 `Clone`. 게이트 승격: `UI_STATIC_SLOT_BUDGET`>300 **실패**, `UI_SESSION_RESET_MISSING` **실패**. `selfInjectionParam` 82건 — 승격 기준(0) 미달로 리포트 유지.

> **2026-07-25 갱신**: 7/15 감사 이후 게이트가 36건 실패로 회귀했으나, [3~4차 계획서](../Archive/Architecture_Improvement_Plan_old.md) Phase 0~4 전체 실행으로 `audit_release.cjs` **ok=true** 복구 완료.

</details>

프로젝트 업무 클래스는 사용자 정의 상속 계층 없이 MSW 엔진의 `Logic`/`Component` 생명주기만
상속합니다. 기능 재사용은 상속이 아니라 작은 Domain/Policy/Catalog와 DTO 조합을 사용합니다.

의존 방향은 다음 한 방향입니다.

```text
UI / Bridge
    -> Application Service
        -> Domain / Policy / Rules
        -> Unit of Work / Aggregate
        -> Storage Port
    -> Projector / Presenter

Domain / Policy -> Catalog / Repository -> UserDataSet
Storage Port -> MSW DataStorageService
```

하위 Domain/Catalog/Presenter/Storage가 자신을 사용하는 facade·UI·Application을 참조하는 경로는
release audit가 실패시킵니다. 현재 직접 상호참조, 크기 2 이상 SCC, Application peer edge,
레이어 역방향, facade back-reference는 모두 0을 목표 계약으로 둡니다.

## 3. God object 분해 결과

기존 공개 API와 `.ui` UUID 계약은 facade에 남기고 실제 책임은 leaf 서비스로 분리했습니다.

| 기존 집중 클래스 | 분해 후 facade | 내려간 책임 |
|---|---:|---|
| `ManualExplorationLogic` 1,926줄 | 420줄 | run, party, node, encounter, activity, environment, boss, command, simulation Domain |
| `MasterDataRepositoryLogic` 1,015줄 | 321줄 | calendar, progression/lifecycle, auto policy, combat definition, dungeon content/combat Repository |
| `HeadlessCombatLogic` 972줄 | 311줄 | loadout, target, effect, action, result, runtime catalog |
| `AutoExplorationLogic` 923줄 | 360줄 | trace, combat, encounter, simulation, pathfinding, party identity |
| `FacilityLogic` 790줄 | 251줄 | state, job, scout, training Domain/Policy, promotion catalog |
| `AllianceLogic` 885줄 | 200줄 | identity, economy, social, war, projection Domain과 aggregate policy |
| `ChampionsLeagueLogic` 845줄 | 275줄 | registration, season, simulation, reward와 typed league catalog |
| `ManualExplorationUILogic` 1,661줄 | 900줄 이하 | map policy/presenter, activity presenter, request view policy |
| `ExpeditionPresentationUILogic` 1,416줄 | 858줄 | formation, replay motion/cue presenter와 presentation rule catalog |
| `ExpeditionMaintenanceUILogic` 1,376줄 | 768줄 | roster/growth policy, presenter, action controller |
| `ExpeditionDispatchUILogic` 926줄 | 805줄 | selection policy와 roster presenter |

release gate에는 역할별 줄·메서드 예산이 있습니다. 호환 facade 세 곳의 좁은 명시 예외 외에는 새
예외를 만들지 않고 책임을 leaf로 내립니다.

## 4. 적용된 패턴과 실제 실패 경계

- **Facade**: 저장된 호출자와 `.ui` 바인딩을 깨지 않고 새 모듈로 위임합니다.
- **Application Service**: 한 유스케이스의 권한, load gate, mutation 순서를 소유합니다.
- **Unit of Work**: 여러 플레이어 aggregate 변경을 한 commit으로 묶고 실패 시 메모리 snapshot을 복원합니다.
- **Saga + Outbox**: 개인 재화와 GlobalDataStorage가 함께 바뀌는 시장·연맹 흐름을 reserve/commit/ack
  또는 compensate로 처리합니다.
- **Repository/Catalog**: typed UserDataSet을 임시 cache에 전부 검증한 뒤 원자적으로 게시하고 getter는
  재귀 복사 DTO를 반환합니다.
- **Ports and Adapters**: Storage는 raw JSON, opaque token, CAS만 알며 alliance/market 업무 명령을 모릅니다.
- **Strategy/Policy**: 성장, 성격, 탐험, 전투 선택과 결정론 random 정책을 교체 가능한 작은 역할로 둡니다.
- **Observer/Event Bus**: UI 응답은 sequence polling 대신 topic+operation id를 구독합니다.
- **Projector/Presenter**: aggregate나 Entity를 Client로 넘기지 않고 화면에 필요한 DTO만 만듭니다.
- **Registry**: 저장 domain key·component·schema·크기 정책은 `PersistenceDomainData.csv`가 소유합니다.

### 등록 경계와 공통 단위 감사

MSW `Logic`은 `.mlua`와 Maker가 생성한 `.codeblock` 쌍이 있어야 런타임 singleton으로 등록됩니다.
따라서 `.mlua`만 있던 과도기 Catalog를 별도 서비스나 호환 alias로 남기지 않고, 이미 등록된 가장 가까운
소유자에 책임을 흡수한 뒤 미등록 파일을 제거했습니다.

| 제거된 과도기 명칭 | 최종 등록 소유자 | 흡수 근거 |
|---|---|---|
| `InventoryCatalogLogic` | `InventoryOperationCatalogLogic` | 기본 stackable, inventory operation rule, 장비 분해 보상은 같은 인벤토리 연산·검증 경계입니다. |
| `RequestRateLimitCatalogLogic` | `PersistenceRuntimePolicyCatalogLogic` | 요청 제한과 load/save/retry 정책은 bootstrap이 소비하는 서버 런타임 정책이라는 같은 변경 이유를 가집니다. |
| `SettlementRewardCatalogLogic` | `ResourceEconomyCatalogLogic` | 지갑·보상 선택·정산 등급과 지급 계산은 하나의 재화·보상 경제 경계입니다. |

이 구조는 미등록 singleton 호출과 중복 cache 생명주기를 없애고, 이 세 책임에서 소비자 → 등록 Catalog
방향만 남깁니다.
등록 Catalog는 자신을 사용하는 Component/Application/Domain을 역참조하지 않으며, 제거된 명칭을 향하는
호환 wrapper도 두지 않습니다.

`EquipmentCatalogLogic`은 별도의 데이터 오류가 아니라 **Maker active registry가 stale한 등록 문제**도 실제로 겪었습니다. 당시 디스크의 `.mlua`/`.codeblock` 쌍과 metadata는 정상이었고 build Error/Warning도 0이었지만, 런타임의 `_EquipmentCatalogLogic`이 `nil`이어서 `OnBeginPlay` positive log가 나오지 않았습니다. 해결할 때 기존 property와 method 이름·signature·`@ExecSpace`를 그대로 보존하고, 52개 인라인 장비 정의만 `EquipmentCatalogData`/`EquipmentAliasData` 로더로 바꾼 뒤 Maker Stop → Refresh Workspace로 codeblock을 재등록했습니다. `.codeblock`은 직접 편집하지 않았습니다. 최신 Play에서는 `DE-GDD09 EQUIPMENT_DATA_OK templates=52 weapons=20 armor=15 accessories=17 source=EquipmentCatalogData+EquipmentAliasData`가 확인되어 singleton 등록과 실제 데이터 로드를 함께 입증합니다.

이 사례를 release 규칙으로 고정했습니다. method body만 바꾸고 선언 표면을 유지한 변경은 기존 등록 identity를 보존하는 body-only 변경이며 정상 Refresh로 충분합니다. property/method 추가·삭제·rename, 타입·signature·`@ExecSpace`, script 종류·상속 변경은 공개 표면 변경이므로 Maker가 해당 `.mlua`를 다시 import해 `.codeblock`을 재등록한 뒤 실제 조회·호출 로그를 확인해야 합니다. 디스크 pair 존재만으로 등록 성공이라 판정하지 않습니다.

프로젝트 공통 basis-points 분모는 하위 Catalog끼리 서로 참조해 맞추지 않습니다. 상위 composition root인
`ProjectReadinessLogic`이 모든 대상의 load 성공 뒤
`_CombatDefinitionRepositoryLogic:GetCombatInteger("BASIS_POINTS")`를 canonical로 읽고, Resource Settlement의
`BASIS_POINTS`, Exploration의 `BASIS_POINTS_FULL`, Champions League와 Snapshot
Match의 `BASIS_POINTS_DENOMINATOR`를 비교합니다. canonical이 유효하지 않으면
`BASIS_POINTS_CANONICAL_INVALID`, 값이 다르면 `BASIS_POINTS_MISMATCH_<SOURCE>`로 준비도를 닫습니다. 따라서
공통 convention 검증을 추가해도 하위 Catalog 상호참조나 순환 의존은 생기지 않습니다.

## 5. DB·데이터 구조 판정

정적 DB는 한 표당 한 책임을 지며 `DataSetManifestData.csv`가 전체 디렉터리 역할을 합니다.
새 표는 CSV와 동일 basename의 UserDataSet, 고유 UUID, manifest 행, strict Catalog, readiness gate를
동시에 추가해야 합니다.

주요 소유 경계는 다음과 같습니다.

| 변경 종류 | 단일 진실 원천 |
|---|---|
| 캐릭터 이름·외형·생성·관계 레벨 | `CharacterNamePoolData`, `CharacterGenerationRuleData`, `CharacterRelationshipLevelData`, `AvatarPart*Data` |
| 성장·스킬 | `Growth*Data`, `SkillCatalog/Presentation/Visual/SystemRuleData` |
| 공용 UTC 일·주 단위 | `CalendarRuleData` |
| 장비 | `EquipmentCatalog/Visual/AliasData`, 분해는 `EquipmentDismantleRewardData` |
| 던전·탐험 | `Dungeon*Data`, `Exploration*Data`, `AutoDirectiveData`, `AutoExploration*Data` |
| 전투 | `CombatFormulaData`, `CombatRuntimeRuleData`, `CombatSkill/EffectData` |
| 시설·생명주기 | `Lifecycle*Data`, `CharacterLifecycleRuleData`, 승급·은퇴 typed data |
| 플레이어 저장 런타임 정책 | `PersistenceRuntimePolicyData` |
| 공유 저장 정책 | `SharedStoragePolicyData` |
| entitlement·상점·시장 | `Entitlement*Data`, `ShopProductData`, `Market*Data` |
| 클라이언트 화면 튜닝 | `UIPresentationRuleData`, `FacilityPresentationRuleData`, `ManualPresentation*Data`, `ExpeditionPresentation*Data` |
| UI·서버 문구 | `LocaleData`, `SystemTextData`, `ContentLocaleKeys` |
| RUID | `*VisualData` 또는 `PresentationAssetData` |

코드에 있던 정찰/전투/탐험/시설/시즌/연맹/시장/정산/캐릭터 수치와 프레젠테이션 좌표·색상은
도메인별 typed rule로 이동했습니다. basis-point와 percent 단위처럼 persisted schema를 정의하는 행은
`min=max`와 exact 검증으로 잠가 일반 밸런스 조정과 구분합니다.

장비·인벤토리 경계도 다음과 같이 정리했습니다.

- `EquipmentCatalogData`가 52개 canonical 장비를, `EquipmentAliasData`가 구버전 alias → `templateId` 호환 FK를 소유합니다. 조회 결과는 alias로 접근해도 항상 canonical `id`를 유지하므로 저장 payload에 호환 alias가 새로 기록되지 않습니다.
- `InventoryStackableData`는 인벤토리 내부 stackable 24종과 최초 수량만 소유합니다. 장비 분해 산출물은 이 표의 stackable이 아니라 지갑 재화입니다.
- 기존 `EQUIPMENT_DISMANTLE_REWARD_DATA_INVALID`의 원인은 `EquipmentDismantleRewardData.rewardId`를 stackable ID로 검증한 잘못된 FK였습니다. 현재 `InventoryOperationCatalogLogic`은 `_ResourceEconomyCatalogLogic:GetWalletDefinition(rewardId)`로 `WalletCurrencyData.walletKey`를 검증하고, 레벨 1~10의 연속성·동일 reward 집합·레벨별 양수 보상·복합 key 중복도 함께 검사합니다. 최신 Play의 `DE-DATA INVENTORY_OPERATION_CATALOG_READY dismantleLevels=1-10 stackables=24 source=UserDataSet`가 수정 후 원자 로드를 입증합니다.

성장방침 저장 계약은 CUSTOM을 **주력 1개 + 서로 다른 보조 2개**로 고정했습니다. 구버전 payload가 여러 주력/보조를 갖거나 중복·무효 stat을 포함하면 `CharacterDataComponent.MigrateToCurrent()`가 모든 지원 schema에서 `CharacterDomainLogic.BackfillCharacter()`를 호출합니다. `GrowthPolicyRulesLogic.NormalizeCustomPolicy()`는 유효한 기존 주력의 첫 값을 주력으로 보존하고, 남은 기존 주력 → 기존 보조 → canonical stat 순서로 보조 2개를 결정론적으로 채워 초기화나 무작위 재선택 없이 이관합니다. 실제 이관 시 `DE-GROWTH CUSTOM_POLICY_MIGRATED character=<id>`를 남깁니다.

MSW의 `LuaTableToJsonType.UnknownType`은 완전히 빈 중첩 `{}`가 배열인지 객체인지 encoder가 추론하지 못할 때 발생했습니다. ActiveRun·PendingJob·Bridge 저장/전송 경계는 JSON primitive, 순수 dense array, string-key object만 재귀 복사하고 비어 있는 optional branch와 engine value를 생략하며, reader가 `or {}`로 복원합니다. 공유 공개 snapshot은 `SharedEndgameStorageLogic.NormalizePublicJsonValue()`가 같은 정규화를 수행하면서 mixed/sparse table, 순환, 비정상 number, 깊이 초과를 명시적으로 거부하고 `pcall(JSONEncode)` 뒤에만 게시합니다. 따라서 이전처럼 원시 aggregate를 곧바로 JSON encoder에 넘기지 않습니다.

최종 diff의 계약 회귀도 함께 수정했습니다. 장비 read-model은 Catalog의 canonical 필드 `name`을 Client DTO의 `displayName`으로 투영하고 저장 aggregate에는 표시 필드를 섞지 않습니다. 소유권 이관은 `CharacterDomainLogic.SanitizeTransferCharacter()`에서 `pendingLevelUps`와 구버전 단수 필드 `pendingLevelUp`을 모두 제거합니다. 자동 정산은 `SETTLEMENT + result.status=COMPLETE`만 terminal/중복 완료로 취급합니다. 일반 실패는 Unit of Work를 rollback하고 작업을 `CLAIMABLE`로 복원해 재시도하며, `BLOCKED_USER_CHOICE`만 이미 만든 경험치·선택지 checkpoint를 보존한 채 선택 완료 후 재청구하게 합니다. 과거에 저장된 `SETTLEMENT + BLOCKED` 작업은 개별 호출자가 해석하지 않고 `PendingJobComponent.RefreshAutoExploration()`에서 transition/result를 정리해 `CLAIMABLE`로 중앙 이관합니다.

PRESENTATION 전수 감사에서는 대상 10개 UI facade의 라이브 튜닝 후보를 0으로 만들었습니다. 화면 값은 client-safe typed catalog가, 서버 업무 규칙은 snapshot/listing/activity/season DTO가 소유합니다. 남아 있는 `3`/`4`는 고정 버튼·후보 위치 계약, smoothstep의 `3-2t`는 수학식, 시간 단위는 공용 변환 계약으로 별도 분류되어 밸런스 데이터와 섞이지 않습니다.

## 6. 사람이 직접 하는 콘텐츠·에셋 유지보수

- `node tools/msw/inventory/data_inventory.cjs --summary`: 표 이름, category, PK, 실제/최소 행과 설명
- `node tools/msw/inventory/skill_inventory.cjs --summary`: 스킬 등급·종류별 개수와 Definition/Presentation/Visual 문제
- `node tools/msw/inventory/skill_inventory.cjs --id=<skillId>`: 한 스킬의 수치·별칭·액션·RUID·전투 연결
- `node tools/msw/inventory/asset_inventory.cjs map01 --summary`: 맵 모델 사용량, RUID 개수와 가장 많이 쓰는 10개
- `node tools/msw/inventory/asset_inventory.cjs map01 --ruid=<RUID>`: 정확한 entity path와 사용처

현재 `map01`은 MapleTile(`TileMapMode=0`)입니다. `.map`/`.ui`/`.model` JSON은 직접 수정하지 않고
MapBuilder/UIBuilder/ModelBuilder 또는 Maker를 사용합니다. 코드에는 32자리 raw RUID를 허용하지 않으며
release audit가 발견 즉시 실패합니다.

## 7. 의도적으로 코드에 남는 값

- payload `schemaVersion`과 migration 분기
- DTO 배열 index와 empty/identity 값
- MSW DataStorage 결과 코드 `1000002`(미존재), `2000000`(CAS 충돌)
- 출시된 영속 ID의 prefix·길이 호환 계약
- hash/mixer의 결정론 알고리즘 상수와 테스트 fixture
- Catalog가 데이터 오염을 막는 안전 범위

이 값은 운영자가 밸런스처럼 바꾸면 저장 호환이나 replay 결정론이 깨집니다. 주석과 문서로 이유를
남기고, 반복 알고리즘은 공통 Strategy로 모읍니다.

## 8. 검증 완료 조건

정적 완료 조건:

1. `audit_release.cjs` 결과 `ok=true`
2. mutual/SCC/application-peer/layer/back-reference/oversized 전부 0
3. manifest 미등록·행 부족·PK 중복·UUID 중복 0
4. 한국어 코드 문구, raw RUID, UI 직접 DataService, Application UoW 우회 0
5. 각 도메인 결정론·공개 계약 회귀 mismatch 0

런타임 완료 조건:

1. Maker Stop → Refresh Workspace
2. build error 0
3. Play 후 runtime error 0
4. `ProjectReadinessLogic:EnsureReady()` 성공
5. 주요 신규 Catalog load, 방어적 복사, UoW/CAS와 대표 UI 흐름 probe 성공

2026-07-15 12:49 최신 통합 Play의 직접 근거는 다음과 같습니다.

- build: Error 0, Warning 0; runtime: Error 0, Warning 0
- `DE-GDD09 EQUIPMENT_DATA_OK templates=52 weapons=20 armor=15 accessories=17 ...`
- `DE-DATA INVENTORY_OPERATION_CATALOG_READY dismantleLevels=1-10 stackables=24 ...`
- `DE-ARCH PROJECT_READY source=MANIFEST_AND_TYPED_CATALOGS`
- `DE-PH10 CONTENT_OK datasets=141 rows=5789 ... refs=true ruids=true actionLayers=true`
- `DE-PH3 LOAD_OK keys=8 migratedKeys=0 schemaMigrated=0 ...`
- 동일 로그 버킷에서 `LEA-3001`, `LuaTableToJsonType.UnknownType`는 0건

증거 범위도 과장하지 않습니다. 이 로그인 프로필은 `migratedKeys=0`이므로 CUSTOM 레거시 이관 branch를 이번 Play에서 직접 실행한 것은 아니며, 전용 `DE-GROWTH CUSTOM_POLICY_MIGRATED` 로그가 회귀 증거입니다.

**2026-07-27 W5 갱신 — `DomainFixtureData` + `TestingFixtureRunnerLogic` 직접 계약 fixture로 §8 미증명 항목을 회귀 고정했다.**

| 계약 (§8 미증명 목록) | fixtureId | 검증 방식 |
|---|---|---|
| 장비 표시 투영 | `EQUIP_DISPLAY_PROJECT` | `PlayerClientSnapshotProjectorLogic:ProjectInventory` → catalog `displayName` |
| 양쪽 pending 필드 제거 | `AUDIT_DUAL_PENDING_CLEAR` | command + move from/to 동시 클리어 |
| 자동 정산 `COMPLETE` | `SETTLEMENT_RESUME_COMPLETE` | `SettlementLogic:ResumeAll` terminal state |
| 자동 정산 일반 실패 | `SETTLEMENT_RESUME_FAIL_GENERIC` | `BLOCKED_INVENTORY` → `INVENTORY_FULL` |
| `BLOCKED_USER_CHOICE` | `SETTLEMENT_RESUME_BLOCKED_CHOICE` | blocked choice terminal state |
| 레거시 `SETTLEMENT+BLOCKED` | `SETTLEMENT_LEGACY_JOB_BLOCKED` | `JOB_NOT_READY` gate |
| 공개 snapshot publish | `PUBLIC_SNAPSHOT_PUBLISH` | `SharedEndgameStorageLogic:PublishSnapshot` (maker-local) |

`MINIGAME_RESOLVE_SITE` 1건도 같은 회차에 추가했다.

> **2026-07-28 갱신**: fixture는 **54건 / failed 0**이다. 2026-07-27의 58건에서 4건이 줄어든 것은
> W13 sunset으로 레거시 코덱 왕복 fixture(`ITER_CODEC_*`)를 제거했기 때문이다 — 검증 대상 코드가
> 사라졌으므로 fixture도 함께 은퇴시켰다. Play 로그 마커: `DE-TEST DOMAIN_FIXTURE_OK cases=54 failed=0`.

레거시 fixture 로그인과 실제 수동 탐험 dispatch/publish도 최종 회귀 시나리오에 유지합니다. 정적 감사만 통과하고 “실행된다”고 결론 내리지 않습니다.

### 2026-07-28 sunset 후 런타임 근거

- build: Error 0 (전량 Info 383건); runtime: Error 0, Warning 0 (normal 170건)
- `DE-ARCH PERSISTENCE_CODEC_READY pattern=Strategy characters=TEXT_KEYS_2 activeRun=TEXT_KEYS_2`
  — 이전의 `legacy=PACKED_1,PACKED_3` 절이 소멸했다
- `DE-PERSIST CODEC_PROFILE_CENSUS state=REWRITE_COMPLETE keys=8 legacy=0 unwrapped=0 clean=8`
- `DE-PH3 LOAD_OK keys=8 migratedKeys=0 schemaMigrated=0 storage=ProfileCode owner=ProfileCode` — 세이브 유실 0
- `DE-DATA PERSISTENCE_CODEC_ALIASES_READY characters=103 activeRun=197` (별칭 CSV 300행 무변경)
- `DE-ARCH PROJECT_READY source=MANIFEST_AND_TYPED_CATALOGS`

## 9. 미결 항목(구조·운영 후속)

구조 개선 계획서는 전부 [`Archive/`](../Archive/README.md)로 보관됐다(3~4차 / 5차 F1~F15 / 후속 W1~W15).
출시 전 확인은 `Docs/Operations/Release_Runbook.md`와 연동한다.

**하드 실패로 남은 구조 부채는 없다** (`failures=0`). 아래는 경고 수준의 관찰 항목이다.

| 항목 | 상태 | 관리 주체 |
|---|---|---|
| 확장 그래프 순환 (`augmentedMutual` 2 / `augmentedScc` 1) | 경고 유지. topic 경유 런타임 도달성이며 토큰 그래프는 `mutual=0 scc=0` | 해소는 구독자 이동 또는 topic 재지정. 기준선으로 덮지 않는다 |
| `master/skills.json` 위치 선택자 2건 | 경고 유지. `role=reference`라 재생성 보장 대상이 아니고, 선택자 교정은 콘텐츠 저작 판단이므로 게이트가 추측하지 않는다 | `MASTER_POSITIONAL_SELECTOR` |
| `silentValidationBail` 106 / `diagnostics` 129 | 게이트 판정 대상은 `silentValidationBailGap`(=0)이다. 절대값은 참고 지표 | `audit_baseline.json`의 Gap 계약 |
| `tuningNumberCandidates` 139 vs 기준선 151 | 여유 12건. 기준선을 실측으로 내리면 회귀 방어가 다시 조여진다(값을 **올리는** 커밋만 거부 대상) | `Docs/Hardcode_Tuning_Exceptions.md` |
| `CombatDeterminismFixtureLogic`의 `PATROL_BEGIN`/`PATROL_STEP` 분기 | 발화측 0건이라 도달 불가. "patrol cue가 다시 생기지 않음"을 지키는 회귀 가드로 존치 | 삭제하면 재도입을 잡을 곳이 없어진다 |

### 종결된 항목 (이력)

| 항목 | 종결 |
|---|---|
| 레거시 persistence 코덱 물리 제거 | **완료 (2026-07-28)**. `LEGACY_CODEC_SUNSET_ENABLED=1`, 레거시 디코더 3파일(697줄) + `.codeblock` 쌍 제거, `codec_sunset_status.cjs` → `operationalGate="SUNSET_COMPLETE"`. 집행 근거는 [`Archive/Codec_Sunset_Execution_Plan_20260728.md`](../Archive/Codec_Sunset_Execution_Plan_20260728.md) |
| `PlayerResource` 에너지·지갑 행위 로직 이관 | **완료 (2026-07-27)**. 판정: Component(163행)는 payload 캐시·`GetData`/`Hydrate`·Support 위임만 담당하고 행위는 이미 `PlayerResourceSupportLogic`에 있어 추가 이관 불필요. `any owner` 15건을 `table data` in / `payloadJson` out으로 전환해 self-injection 엣지 0 |

## 2026-07-26 전투 전환 감사

서버 권위 x축 콜라이더와 cue-only 클라이언트로 전환했다. 전투 소스와 전투 CSV의 구형 위치 순서 선택자 검색 결과는 0건이다. 결정론 게이트는 실제 mLua 메서드/CSV 계약 및 Maker 지문 로그를 대조한다.
