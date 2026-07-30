# DungeonExplorers 6차 개선 계획서 — 정확성 · 비용 · 성능 · 폴더 정리 · 컨벤션

> **작성일**: 2026-07-28
> **성격**: 전수 재검토(코드 리뷰) 결과에 따른 실행 계획. 구현 지시서이며 코드는 포함하지 않는다.
> **선행 문서**: 규칙은 [Architecture_Guide.md](Architecture_Guide.md), 실측 정본은 [Architecture_Audit_Report.md](Architecture_Audit_Report.md). 이 문서는 두 문서가 다루지 않는 **게이트가 못 잡는 영역**의 개선 항목만 담는다.
> **검증 상태 표기**: `[검증]` = 이번 리뷰에서 파일을 직접 열어 확인함. `[리뷰]` = 독립 리뷰에서 발견되어 착수 시 해당 파일에서 재확인 후 진행.

---

## 0. 리뷰 방법과 실측 기준

- 2026-07-28 `node tools/msw/audit_release.cjs` 재실행: **ok=true, failures=0, warnings=5** — 감사 보고서의 주장과 실측이 일치함을 확인했다.
- 규모: `.mlua` 269파일 / 81,586줄, `.codeblock` 269쌍 일치, `.ui` 16, UserDataSet 145.
- 리뷰 방식: 게이트·인벤토리 도구 재실행 + 서버 코어 / UI·프레젠테이션 / 공유 인프라 3축 독립 코드 리뷰 + 고심각 항목 직접 검증.

### 총평

계층 구조, 의존 방향, God object 예산, 저장 경계(UoW/CAS/saga), 정적 데이터 소유권은 **이미 게이트가 자동으로 지키고 있고 실측도 깨끗하다**. 상속 남용 없음(엔진 생명주기만 상속), `OnUpdate` 사용 0건(전부 이벤트·타이머 구동), UI 폴링은 허용목록으로 관리됨. 따라서 이번 계획은 "구조를 다시 세우는" 작업이 아니라 다음 4종의 잔여 부채를 정리한다.

1. **정확성** — 죽은 호환 코드에 잠복한 버그, 침묵 실패 경로 (Phase 0)
2. **비용·성능** — DataStorage 과금 경로, 직렬화 왕복, 서버 시뮬 핫패스, UI 풀 리렌더 (Phase 1~3)
3. **폴더 구조** — 최상위 `UI/`·`Catalog/`·`Presentation/` 잡동사니 폴더와 도메인 우선 구조의 이원화 (Phase 4)
4. **컨벤션 형해화** — 자동 생성 필러 주석, 위임 전용 파사드 표면, 중복 유틸 (Phase 5) + 게이트 조이기 (Phase 6)

### 건드리지 말 것 (리뷰에서 확인한 모범 패턴)

구현 담당 AI는 아래를 **개선 대상으로 오인하지 말 것**. 회귀 시 게이트/fixture가 잡지 못하는 것도 있다.

- 전투 const scratch(`HeadlessCombatLogic.InitializeBattleState` → `SetCombatConstsScratch`), 이벤트 기반 틱 점프(`FindNextRelevantBattleTick`), `Damage*Scratch` 재사용 계약
- `DeterministicRandomLogic.LegacyCharacter*V1`, hash/mixer 계수, 시드 소비 순서 — **리플레이 계약. 성능 목적으로 절대 변경 금지** (Guide §9.1-7)
- dirty generation + dirty-only `BatchSetAndWait`(`PlayerSaveCoordinatorComponent`), UoW Begin/Rollback/Commit, 프로필 `BatchGetAndWait`
- `ResetSession` ≠ `OnEndPlay` 분리(전 UI 일관), `UIScreenCoordinatorLogic.ActionHandlers` 테이블 라우팅, `BuildReplayContext` 캐시 + `ReplayContextDirty`, Shop `PurchaseInFlight` 입력 잠금
- `GetDirective`류 참조 반환 + "diagnostics만 CopyValue" 식의 핫패스/진단 분리, `ValidationResultLogic`의 `FailCatalog` 계약

---

## 1. Phase 0 — 정확성·잠재 버그 (최우선, 소규모)

성능이 아니라 **행동 분기 위험**이므로 다른 Phase보다 먼저 처리한다.

| ID | 항목 | 위치 | 내용과 방향 | 심각도 |
|---|---|---|---|---|
| B-1 `[검증]` | 죽은 호환 전투 조건 API 제거 | `Combat/Domain/HeadlessCombatActionLogic.mlua:476-528` | `SelectActionSkill`/`IsSkillConditionMet`는 **외부 호출자 0건**의 호환 잔재이며, 511-512행 `desiredTeam`이 괄호 누락으로 `ALLY_LOWEST_HP`일 때 boolean `true`가 되는 잠재 버그를 품고 있다. 클로저 구현(`:77-111`)과 로직이 복제되어 있으므로 **죽은 표면을 제거**하고 조건 판정은 클로저 쪽 단일 구현만 남긴다. `StepUnit`(:470) 등 순수 위임 잔재도 호출자 확인 후 함께 정리. 공개 표면 변경이므로 Maker 재등록 절차 준수. | High |
| B-2 `[검증]` | `usableExit` 조건 괄호 명시화 | `Exploration/Auto/Policy/AutoExplorationDecisionLogic.mlua:406-407` | `A or B and (...)` 형태. **진리표는 의도와 동일함을 확인**했으므로 버그는 아니나, 읽는 사람마다 재검산해야 하는 위험 지점. 괄호를 의도대로 명시하고 로컬 boolean으로 분해. 동작 불변 확인은 자동탐험 fixture로. | Medium |
| B-3 `[리뷰]` | rate-limit 폴백 매핑 제거 | `Shared/Persistence/PersistenceRuntimePolicyCatalogLogic.mlua:346-395` | 미매핑 `Request*`가 `string.match("^Request")`로 Character Logic에 폴백 → 잘못된 Logic에 한도가 설정될 수 있다. 명시적 맵만 허용하고 미매핑은 부팅 실패(readiness)로 승격. | Medium |
| B-4 `[리뷰]` | 클라이언트의 Snapshot 직접 변조 제거 | `UI/ExpeditionDispatchLifecycleSupportLogic.mlua:350-394` | 카운트다운 만료 시 클라이언트가 `job.state = "CLAIMABLE"`로 로컬 스냅샷을 직접 바꾼다. 서버 권위 원칙 위반 소지 — 표시 전용 상태로 분리하거나 서버 갱신/만료 이벤트로 대체. (P3-1과 같은 파일이므로 같은 작업 묶음으로) | Medium |
| B-5 `[리뷰]` | 공유 스냅샷 부분 실패 보상 | `Shared/Storage/SharedEndgameStorageLogic.mlua:185-197` | Global snapshot 본문 저장 성공 후 PowerIndex 기록 실패 시 인덱스 누락 상태가 남는다. 보상 삭제/재시도 또는 기존 outbox 경계로 편입. | Medium |
| B-6 `[리뷰]` | 침묵 실패 경로 진단 부여 | `Settlement/SettlementLogic.mlua:43-48,82-92,119-124`, `Catalog/PersonalityCatalogLogic.mlua:130-155`, `Exploration/Auto/Catalog/AutoExplorationPolicyCatalogLogic.mlua:472-478`, `:81-88` | 카탈로그 미로드·풀 공백·scalar 부재가 `""`/`nil`/`0`으로 무로그 전파. `ValidationResultLogic`(`FailCatalog`) 계약으로 통일하고, boolean 시그니처의 `return nil`(`ValidateContinuousSort`)은 `false`로 교정. Guide §6의 ValidationResult 계약 및 §9.2-1(일괄 치환 금지 — **한 지점씩 의미 확인**) 준수. | Medium |

**완료 기준**: B-1 제거 후 build/Play 에러 0 + 전투 결정론 fixture 통과. B-3은 미매핑 Request가 존재하면 부팅 실패하는 negative 로그 확인. B-6은 해당 실패를 인위 유발해 `dataSet/row/column` 로그 확인.

---

## 2. Phase 1 — DataStorage 비용·직렬화 왕복 (운영비 직결)

`_DataStorageService`는 크레딧 과금이므로 이 Phase의 이득은 CPU가 아니라 **운영비와 로그인 지연**이다.

| ID | 항목 | 위치 | 내용과 방향 | 심각도 |
|---|---|---|---|---|
| C-1 `[리뷰]` | 로그인 경로 쓰기 통합 | `Shared/Persistence/PlayerDBManagerComponent.mlua:260-270,297` (`MigrateDomainPayloads`/`RewriteStorageCodecs`/`EnsurePublicOwnerIdPayload`) | 부트스트랩에서 마이그레이션·코덱 rewrite·publicOwnerId가 **각각 별도 `TransactSetAndWait`**. 변경분을 모아 한 번의 transact로 커밋하도록 재구성. reconcile 시 `SaveAllAndWait` 연쇄도 dirty 키로 제한. | High |
| C-2 `[검증]` | `SaveAtomicAndWait` dirty-only화 | `Shared/Persistence/PlayerSaveCoordinatorComponent.mlua:160-166` | dirty 여부만 검사한 뒤 **`GetStorageKeys()` 전체(8도메인)를 저장**하는 것을 직접 확인. atomic 범위를 UoW participant/dirty 키로 제한하고, 전 계정 스냅샷 저장은 명시적 별도 API로 분리. | High |
| C-3 `[리뷰]` | 코덱 인코딩 왕복 제거 | `Shared/Persistence/PersistenceTextKeyCodecLogic.mlua:41-66,94-102`, `PersistencePayloadCodecLogic.mlua:96-104` | 저장마다 `JSONDecode→JSONEncode→alias별 전체 문자열 gsub` 왕복. 논리 table 단계에서 alias를 적용(테이블 워크)하거나 인코딩 버퍼 재사용으로 O(페이로드×alias) 비용 제거. **주의**: 저장 포맷 자체(TEXT_KEYS_2)는 호환 계약이므로 바꾸지 않는다 — 산출 바이트가 동일함을 fixture로 증명할 것. | High |
| C-4 `[리뷰]` | 로드 시 이중/삼중 decode 제거 | `PlayerDBManagerComponent.mlua:252-280,500-504`, `PersistenceDomainRegistryLogic.mlua:260-275` | `DecodePayloads` → `MigrateDomainPayloads`(5도메인 Hydrate) → `Hydrate` 전 도메인 재실행 → `ValidatePayloadSchemas` 재decode. decode 결과 table을 한 번만 소비하도록 파이프라인 정리. | High |
| C-5 `[리뷰]` | aggregate `GetData()` 매호출 JSONDecode 제거 | `Inventory/PlayerInventoryComponent.mlua:13-18,788-817`, `Exploration/State/PendingJobComponent.mlua:13-18`, `PlayerRunStateComponent.mlua:50-55`, `Squad/SquadDataComponent.mlua:13-18` | 4개 컴포넌트가 같은 패턴: 메서드마다 전체 payload를 decode, 뮤테이션마다 전체 재encode. **공통 캐시 전략**(메모리 캐시 + dirty/dataVersion, 커밋 시 1회 encode)을 하나 정해 4곳에 동일 적용. `PendingJobComponent.mlua:127-129,241-247`의 "이중 JSONEncode로 동등성 비교"도 구조 비교/dirty 플래그로 대체. | High |
| C-6 `[리뷰]` | 공유 저장 CAS 재시도에 backoff | `Shared/Storage/SharedEndgameStorageLogic.mlua:137,272-274` + 호출부 `Endgame/EndgameApplicationLogic.mlua:139-160` | 충돌 시 `Get`+`Update` 연속 재시도, backoff 없음, 정책 상한 100. 포트에 jitter backoff 헬퍼를 제공하거나 정책 CSV로 상한·간격을 강제. | Medium |
| C-7 `[리뷰]` | 잔여 저장 API 위생 | `PlayerDBManagerComponent.mlua:763-765` (`MarkDirty` 전 도메인 dirty), `PlayerSaveCoordinatorComponent.mlua:259-266` (`SaveDirtyAsync`가 실제로는 동기) | deprecated `MarkDirty`는 제거 또는 하드 에러화. `SaveDirtyAsync`는 실명(實名)으로 rename(공개 표면 변경 절차 준수)하거나 진짜 비동기 큐로. | Low |

**완료 기준**: 로그인 1회당 DataStorage 쓰기 호출 수를 개선 전/후로 로그 계수해 비교(예: `DE-PH3 ATOMIC_SAVE_ATTEMPT` 및 transact 로그). 저장 바이트 산출 동일성 fixture(C-3) 통과. `DE-PH3 LOAD_OK keys=8` 및 세이브 유실 0 유지.

---

## 3. Phase 2 — 서버 CPU 핫패스 (자동탐험·전투 시뮬)

> **2026-07-29 실측 갱신 — S-3·S-4·S-5 기각.** 부팅 경로 실측(DE-S5A REALCOST) 결과: 전체 런 1회 66~80ms(worstSeed=4, 12런 합 810ms), 전투 6판 합 31ms/450틱(틱당 0.069ms), runReplayMatch=true. "자동탐험이 서버 CPU 최대 비용처"라는 아래 전제와 S-3(High)·S-4(Medium)·S-5(Medium) 등급은 **계측 없이 코드 리뷰만으로 매긴 것**이었고, 실측이 이를 기각한다. 전투 전체가 31ms인 이상 클로저 재생성 제거의 절감량은 수 ms 수준이며, 결정론 리플레이 계약이 걸린 코드를 그 이득으로 재구조화하는 것은 리스크·이득 역전이다. S-1/S-2 명목으로 이미 반영된 3개 커밋(acc2d85/5837028/2923f34)은 성능 근거는 무효였으나 알고리즘 중복 제거로서 정당하고 라우팅 불변이 152케이스로 증명되어 revert하지 않는다. **기각의 유효 범위는 현재 콘텐츠 규모**(13·18·21노드, 현행 매칭 규모)이므로 실측 기준선을 회귀 감시로 남긴다(G-6). Phase 2에서 유효하게 남는 항목은 S-6뿐이다.

| ID | 항목 | 위치 | 내용과 방향 | 심각도 |
|---|---|---|---|---|
| S-1 `[리뷰]` | 자동탐험 의사결정 Dijkstra 폭발 해소 | `Exploration/Auto/Policy/AutoExplorationDecisionLogic.mlua:385-418,595-603`, `AutoExplorationPathfindingLogic.mlua:239-293,312-323` | `ChooseTarget`가 전 노드 × (후보마다 Dijkstra + 라이벌마다 Dijkstra + 출구마다 Dijkstra). **턴당 파티별 단일 소스 다중 목적지 탐색 1회를 캐시**하고 경쟁/탈출 페널티는 캐시된 거리표 재사용. `GetCurrentRisk`(:399)도 후보마다가 아니라 턴당 1회(S-4). **결정론 주의**: 방문/완화 순서가 바뀌면 tie-break가 달라질 수 있으므로 기존 자동탐험 리플레이 fixture로 결과 동일성을 증명하고, 불가하면 순서 안정화(고정 nodeOrder)로 맞춘다. | High |
| S-2 `[리뷰]` | Dijkstra 구현 자체 개선 | `AutoExplorationPathfindingLogic.mlua:256-271,296-307,453,4-9` | 미방문 `pairs` 스캔 O(n²) → 고정 인덱스 배열/힙, 이웃 버퍼 재사용, `table.insert(route,1,…)` O(n²) → 뒤에 쌓고 reverse, 카탈로그가 이미 정렬한 이웃의 중복 `table.sort` 제거(정렬 책임 한쪽 고정). S-1과 같은 fixture로 검증. | High |
| S-3 `[리뷰]` | 전투 스텝 클로저/컨텍스트 배틀 수명 고정 | `Combat/Domain/HeadlessCombatActionLogic.mlua:13-24,52-249` | `StepUnitsCreateContext` + `Bind*Helpers`가 매 스텝 수십 개 클로저·ctx 테이블 재생성. 배틀 시작 시 1회 bind해 재사용. const 캐시(`CombatConstsScratch`)를 Effect/Collider/CreateContext(`HeadlessCombatEffectLogic.mlua:17-20,81-92`, `CombatColliderLogic.mlua:6-23`)까지 확장. | ~~High~~ **기각(실측)** |
| S-4 `[리뷰]` | 전투·탐험 미시 최적화 묶음 | `HeadlessCombatTargetSelectionLogic.mlua:72-98` (O(n²) 안정 선택), `HeadlessCombatActionLogic.mlua:136-145` (unitsById 인덱스 부재), `CombatColliderLogic.mlua:4-9,68-74` (히트박스 테이블 매회 할당), `HeadlessCombatEffectLogic.mlua:32-34` (dedupe 키 문자열 연결), `Settlement/SettlementLogic.mlua:145-156` (드롭마다 템플릿 전량 스캔), `Character/Application/CharacterMetaApplicationLogic.mlua:5-13` (전 유저 선형 스캔) | 각각 인덱스 사전 구축·scratch 재사용·튜플 키로 대체. **모두 시드 소비 순서를 바꾸지 않는 범위에서만** 적용(Guide §9.1-7). | ~~Medium~~ **기각(실측)** |
| S-5 `[검증]` | 카탈로그 방어적 deep copy 핫패스 축소 | `Catalog/MasterDataValueLogic.mlua:4-13` (`CopyValue` — 재귀 deep copy, fan-in 39), `Exploration/Catalog/DungeonCatalogLogic.mlua:367-372,452-462`, `AutoExplorationPolicyCatalogLogic.mlua:678-683`, `Skill/Catalog/SkillDefinitionCatalogLogic.mlua:323-328`, `Shared/Persistence/PersistenceDomainRegistryLogic.mlua:136-138` | 방어적 복사 원칙 자체는 유지하되, **런타임 반복 경로에는 `GetDirective` 스타일의 참조 반환 내부 API(또는 flat/shallow DTO)를 추가**하고 전체 트리 deep copy는 로더·도구 경로로 한정. `GetStorageKeys()`처럼 불변 키 목록의 매회 복사도 제거. 진행 후 게이트의 `hotPathCatalogLookup` 예산(현 36/≤50)을 실측으로 하향(Phase 6). | ~~Medium~~ **기각(실측)** |
| S-6 `[리뷰]` | 파라미터 목록·플래그 인자 정리 | `PendingJobComponent.mlua:356-374` (`StartAutoExploration` 10인자), `PlayerRunStateComponent.mlua:521-573`, `boolean forced`/`bossDrop`/`saveAll`/`includeReplay` 플래그들, `HeadlessCombatEffectLogic.mlua:14-57` (11인자) | `AutoStartRequest`/`ManualStartRequest`/`EffectContext`/`CommitOptions` 같은 **명명된 요청 DTO**로 묶어 공개 표면을 축소. 공개 표면 변경이므로 1커밋 1클래스 + Maker 재등록 + 호출부 전수 갱신. Phase 2 후반(성능 항목과 분리된 커밋)으로. | Medium |

**완료 기준**: (S-6만 잔존) 공개 표면 변경 절차 준수 + 결정론 fixture 및 `DE-TEST DOMAIN_FIXTURE_OK failed=0` 유지. S-3을 가독성 근거로 재개하려면 해당 파일을 다른 이유(버그 수정 등)로 열 때에 한해 재평가한다 — 결정론 계약 영역을 가독성 단독 근거로 재구조화하지 않는다.

---

## 4. Phase 3 — 클라이언트 UI 렌더·상태 정리

| ID | 항목 | 위치 | 내용과 방향 | 심각도 |
|---|---|---|---|---|
| U-1 `[리뷰]` | 파견 카운트다운 부분 패치화 | `UI/ExpeditionDispatchLifecycleSupportLogic.mlua:194-206,350-394,370-371` | 매초 `RenderSquadOverview` 전체 재실행(+ `FindAutoJob` 이중 호출). 초 단위로 변하는 텍스트만 패치하고 풀 렌더는 상태 전이 시에만. B-4(스냅샷 변조 제거)와 같은 작업 묶음. | High |
| U-2 `[리뷰]` | 정비 UI 활성 탭만 렌더 | `UI/ExpeditionMaintenanceInteractionSupportLogic.mlua:171-237` | `SupportRender`가 탭과 무관하게 전 패널 렌더, 활성 탭을 Enable 플래그로 추론. `CurrentTab` 명시 + 활성 탭(과 공유 레일)만 갱신. | High |
| U-3 `[리뷰]` | 자동탐험 폴링 타이머 분리 | `Exploration/Auto/UI/AutoExplorationUILogic.mlua:133-139,353-358,419-427,510-528`, 라벨 재생성 `:165-197` | countdown·replay가 한 타이머에 혼합, DISPATCHED가 아닐 때도 카탈로그·포맷 경로 실행. 상태별 타이머 분리(또는 deadline 기반), 폴링 내 카탈로그 `GetNumber`/라벨 map은 세션 캐시. **폴링 허용목록(`tools/msw/polling_allowlist.csv`) 계약 유지.** | High |
| U-4 `[리뷰]` | 요청 대기 상태를 phase enum으로 통합 | `Exploration/UI/ManualExplorationUILogic.mlua:137-161`, `ManualExplorationRequestPollSupportLogic.mlua:444-458`, `UI/ExpeditionDispatchUILogic.mlua:111-115,792-852` | `StartRequestPending`/`AwaitingLoadKind`/`PendingCommand`/`ConflictReloadPending`, `Awaiting*` 3종 등 산재 boolean을 화면별 단일 request-phase 필드(`IDLE|LOADING(kind)|COMMAND(cmd)|STARTING`)로 통합. 쓰기 RPC가 있는 다른 화면에는 Shop의 `PurchaseInFlight` 패턴을 선택적으로 복제(전역 강제 X). | High |
| U-5 `[리뷰]` | 타이머/렌더 위생 소항목 | `Facility/UI/FacilityManagementUILogic.mlua:367-384`(시계 tick마다 슬롯 풀 렌더), `Replay/Presentation/ExpeditionReplayCueSupportLogic.mlua:132-153`(fire-and-forget `SetTimerOnce` id 미저장), `Presentation/ExpeditionPresentationSupportLogic.mlua:191-194`(동일), `UI/CharacterDetailUILogic.mlua:558-605`(문자열 `..` 누적 → `table.concat`), `ShopUILogic.mlua:317-330`(매회 임시 테이블 → 상수), `Shared/UIShell/UIScreenCoordinatorLogic.mlua:205-206`(라우팅 로그 상시 on → `IsPublishedPlay` 게이트) | 각 파일 수정 시 함께 처리하는 저위험 묶음. 타이머 id는 context에 모아 `ClearAll*`에 포함(기존 `replayGeneration` 가드는 유지). | Medium |
| U-6 ~~`[리뷰]`~~ **검증 완료(2026-07-29)** | 네비게이션 시 전 화면 ResetSession 축소 | `Shared/UIShell/UIScreenCoordinatorLogic.mlua:174-216` | 매 라우트마다 14개 UI 세션 리셋. 라우트 대상과 충돌하는 화면만 리셋하도록 좁힌다. **과거 사고 영역**(Guide §9.3)이므로 변경 후 반드시 Play에서 라우팅 왕복 + 버튼 핸들러 생존 probe. | Medium |

#### U-6 검증 기록 (2026-07-29) — 코드 변경 없음, 미검증 상태만 해소

축소 자체는 이미 반영돼 있었고(`ResetConflictingUiSession`이 `CurrentLayer`/`CurrentScreen`으로
분기해 **소유 화면 1개 + AvatarAppearance 공용 프리로드만** 해제), 남아 있던 것은 **probe 미실시**였다.

**정적 확인 — 과거 사고의 재발 조건이 없음**
`ResetSession`을 가진 14개 UI Logic 전수에서 실제 `OnEndPlay()` / `:DisconnectEvent` 호출 **0건**
(전부 주석 언급만). 사고 원인은 `ResetSession`이 `OnEndPlay`를 불러 `ButtonClickEvent`를 끊고,
`OnBeginPlay`가 재실행되지 않아 영구히 죽는 것이었다 —
`ExpeditionMaintenanceUILogic:884-888`에 그 금지 사유가 주석으로 남아 있다.

**런타임 probe (Play, client 컨텍스트, 7회 라우팅 왕복)**
```
DE-U6PROBE BEGIN roster=30 open=true routes=29
MANAGEMENT → (STEP1 roster=30)
MANAGEMENT → PRODUCT_HOME → MANAGEMENT   (STEP2 roster=30)
→ SHOP → MANAGEMENT → CHARACTER_META → MANAGEMENT
DE-U6PROBE END routes=7 rosterBefore=30 rosterAfter=30 rosterSurvived=true
              openAlive=true handlerTableAlive=true routeHandlers=29
```
왕복마다 `DE-U6 SESSION_RESET`이 실제로 찍혔고(MODAL/PRODUCT_HOME → MANAGEMENT → SHOP →
CHARACTER_META), 그 뒤에도 로스터 버튼 핸들러 30개와 open 핸들러가 그대로 살아 있으며
라우트 핸들러도 29개 유지. 재진입 시 `DE-U2 ACTIVE_RENDER tab=CHARACTER`가 매번 정상 출력됐다.

**경계 판단 근거**: probe를 `UIScreenCoordinatorLogic`에 코드로 심으려 했으나 게이트가
`CLASS_LINE_BUDGET:UIScreenCoordinatorLogic:role=UISHELL:actual=275:limit=250`으로 막았다
(원본 249줄 = 여유 1줄). **예산을 올리지 않고** probe를 client 컨텍스트 임시 실행으로 대체했다 —
U-6가 요구하는 것은 시간 측정이 아니라 핸들러 생존 여부(boolean)이므로
`maker_execute_script`의 시간 왜곡이 결과에 영향을 주지 않는다.

**남은 사실**: 이 probe는 `ExpeditionMaintenanceUILogic` 한 화면의 핸들러만 셌다. 나머지 13개
화면은 정적 확인(`OnEndPlay` 호출 0건)까지만 했고 런타임 카운트는 하지 않았다.
| U-7 `[리뷰]` | UIShell 공용 헬퍼 (선별 추출) | 시간 포맷 복제: `ExpeditionDispatchUILogic.mlua:211-226`, `AutoExplorationUILogic.mlua:532+`, `TransferMarketUILogic.mlua:203-216`, `FacilityManagementUILogic.mlua:209-213` · 클릭 바인딩 보일러플레이트: 각 LifecycleSupport | **추출 가치 높음**: ① `FormatRemainMs(style)` ② `BindClick/UnbindAll`. **억지 공통화 금지**: Open/Close+Navigate 패턴, 화면별 list row 본문, StatusText 메시지는 화면별 유지(리뷰 결론). Toast 공통화는 선택. | Medium |
| U-8 `[리뷰]` | 문자열 디스패치 테이블화 | `Presentation/ExpeditionCombatSessionOrchestratorLogic.mlua:202-234`(cue 타입 if/elseif 체인), `UI/SkillChoiceUILogic.mlua:360-435,571-689`(Mode 분기 반복) | `cueType → handler` 맵(기존 `ActionHandlers` 패턴과 통일), SkillChoice는 mode별 디스패치 한곳으로. | Medium |

**완료 기준**: 대상 화면 Play에서 라우팅 왕복·버튼 생존·카운트다운 표시 정상 + `audit_ui_qa` 통과. U-1/U-2는 타이머 tick당 실행 경로가 축소되었음을 로그로 확인.

---

## 5. Phase 4 — 폴더 구조 정리

### 현황 진단 `[검증]`

도메인 우선 구조(`Alliance/`, `Character/`, `Combat/`, `Exploration/{Catalog,Domain,State,UI,...}`)가 정착돼 있으나, 세 개의 최상위 폴더가 역할 기반 잡동사니로 남아 이원화되어 있다.

| 폴더 | 내용물 | 문제 |
|---|---|---|
| `UI/` (18파일 + Catalog/Policy/Presentation) | Expedition 3화면 + Shop/Mailbox/SeasonPass/TransferMarket/CharacterDetail/SkillChoice/AvatarAppearance/Headquarters 등 | `Facility/UI/`, `Exploration/UI/`, `Exploration/Auto/UI/`는 도메인 안에 있는데 나머지 화면은 최상위 `UI/`에 있음 — 배치 규칙이 파일마다 다름 |
| `Catalog/` (11파일) | `DungeonContentRepository*`(탐험), `PersonalityCatalogLogic`·`Policy/GrowthPolicyRulesLogic`·`Policy/PersonalityPolicyLogic`(캐릭터), `SystemTextCatalogLogic`(공용), `MasterDataValueLogic`(유틸), `MasterDataRepositoryLogic`·`GameDataRepositoryLogic`(호환 파사드), `ContentValidatorLogic` | 서로 다른 도메인 소유물이 "카탈로그라서" 한 폴더에 모임 — msw-scripting §1.2가 금지하는 catch-all에 근접 |
| `Presentation/` (11파일) | Expedition 연출 4~5파일, `PlayerClientSnapshotProjectorLogic`, `ResourceHudPresentationLogic`, `ReportProjectorLogic`, 공용 Catalog 3파일 | Expedition 관련 클래스가 `UI/`·`Presentation/`·`Replay/` 세 폴더에 흩어짐. 도메인명(Exploration)과 화면명(Expedition)이 별개 어휘로 병존 |

또한 `Inventory/`(4) `Market/`(4) `Player/`(5) `Squad/`(4) `Settlement/`(5) `Endgame/`(4)은 층 하위 폴더 없이 flat인데, 파일 수가 적어 **문제 아님** — 억지로 하위 폴더를 만들지 않는다.

### F-1. 이동 원칙 (필수 준수)

1. **도메인 우선으로 통일**: 화면·카탈로그·프레젠테이션 파일을 소속 도메인 아래로 이동. 도메인이 없는 진짜 공용만 `Shared/` 아래로.
2. **`.mlua` + `.codeblock` 쌍 `git mv`** (내용 미편집 — `EntryKey` 보존, Guide §9.1-2). 클래스명·`script` 선언은 바꾸지 않는다(경로 이동은 등록 identity에 영향 없음, 사용자 `@Component` typename은 `script.<파일명>`으로 폴더 무관).
3. **폴더 이동 커밋에 로직 변경 금지** (Guide §9.1-8). 이동 → Maker Stop → Refresh → build 0 → Play 부팅 확인 → 다음 묶음. 한 커밋 = 한 도메인 묶음.
4. 이동 후 `tools/msw/class_roles.csv` 등 게이트 입력이 경로를 참조한다면 함께 갱신(같은 커밋에서 게이트 green 유지 — 게이트 규칙의 조용한 무력화 방지).

### F-2. 이동 매핑 (제안 — 착수 시 의존 그래프로 소속 확정)

| 현재 | 이동 제안 |
|---|---|
| `UI/Expedition{Maintenance,Dispatch,Presentation}*`, `UI/HeadquartersUILogic`+Support, `UI/PostSettlementGrowthQueueLogic`, `UI/Policy/*`, `UI/Presentation/*` | 신설 `Expedition/UI/`·`Expedition/Presentation/` (또는 화면 소유 도메인 기준 `Squad/UI/`·`Exploration/UI/` — **한 가지 기준을 정해 문서화**) |
| `UI/CharacterDetailUILogic`, `UI/AvatarAppearanceUILogic` | `Character/UI/` |
| `UI/SkillChoiceUILogic` | `Skill/UI/` |
| `UI/TransferMarketUILogic` | `Market/UI/` |
| `UI/ShopUILogic`, `UI/SeasonPassUILogic`, `UI/MailboxUILogic` | `Season/UI/` (우편 소유가 다르면 해당 도메인) |
| `UI/ClientDisplaySettingsLogic` | `Shared/UIShell/` |
| `Catalog/DungeonContentRepository*` | `Exploration/Catalog/` |
| `Catalog/PersonalityCatalogLogic`, `Catalog/Policy/{GrowthPolicyRules,PersonalityPolicy}Logic` | `Character/{Catalog,Policy}/` |
| `Catalog/MasterDataValueLogic`, `Catalog/ContentValidatorLogic`, `Catalog/SystemTextCatalogLogic` | `Shared/{Common,Catalog}/` |
| `Catalog/MasterDataRepositoryLogic`, `Catalog/GameDataRepositoryLogic` (호환 파사드) | 잔존 호출자 확인 후 `Shared/Compat/` 또는 현위치 유지 — 신규 참조 금지 유지 |
| `Presentation/Expedition*` | Expedition 화면과 같은 곳 (`Expedition/Presentation/`) |
| `Presentation/PlayerClientSnapshotProjectorLogic`, `ReportProjectorLogic`, `ResourceHudPresentationLogic`, `PresentationUnitConversionLogic`, `Presentation/Catalog/*` | 공용 투영은 `Shared/Presentation/`, 도메인 전속은 해당 도메인으로 |

### F-3. 어휘 정리 (문서만)

`Expedition`(화면/연출 어휘) vs `Exploration`(도메인 어휘)의 구분을 Architecture_Guide 용어 절에 한 문단으로 명문화한다. 코드 rename은 하지 않는다(공개 표면 대량 변경 대비 이득 없음).

**완료 기준**: 이동 후 `audit_release.cjs ok=true`(경로 기반 규칙 포함), Maker Refresh 후 build 0, Play 부팅 + `ProjectReady`, 고아 `.codeblock` 0. 최상위 `UI/`·`Catalog/`·`Presentation/` 폴더가 비거나 공용 전용으로 축소.

---

## 6. Phase 5 — 컨벤션·가독성·중복 정리

| ID | 항목 | 위치 | 내용과 방향 | 심각도 |
|---|---|---|---|---|
| V-1 `[검증]` | 필러 주석 일소 | 40+ 파일 수백 건 — `"Performs X within the script's declared authority."`, `"Returns count for the current caller."`, `"Returns whether the current state satisfies the X condition."` 등 | 메서드 첫 줄 설명 주석 규칙(부록 19)이 자동 생성 무정보 문구로 형해화됨. **일괄 치환 금지**(§9.2) — 파일을 만질 때마다 실제 의도·부작용 한 줄로 재작성하는 점진 방식 + Phase 6에서 알려진 필러 패턴의 신규 유입을 게이트로 차단. | Medium |
| V-2 `[리뷰]` | 주석 위치 규칙 위반 교정 | `PlayerDBManagerComponent.mlua:68-70,287-289,489-491`, `DurableOutboxPortLogic.mlua:20-22`, `GameRequestBridgeSupportLogic.mlua:29-31`, `CharacterMetaApplicationLogic.mlua:44-50`, `CombatColliderLogic.mlua` 다수, `ManualExplorationRunDomainLogic.mlua:105` | 설명 주석이 본문 첫 줄이 아닌 곳(local 선언 아래)에 있음. 해당 파일 작업 시 함께 이동. Collider는 reach/월드 단위 변환 계약 주석을 보강. | Low |
| V-3 `[리뷰]` | 중복 유틸 통합 | `ContainsEveryKey`(`PlayerDBManagerComponent.mlua:799` ↔ `PlayerSaveCoordinatorComponent.mlua:142`), `CopyJsonSafe`(`PendingJobComponent.mlua:44-88` ↔ `PlayerRunStateComponent.mlua:123-168` — 후자의 로컬 재귀 방식이 우수), BatchGet 페이지 루프(`PlayerDBManagerComponent.mlua:106-118` vs `128-140`), `IsInteger`류 파싱 헬퍼 반복 | 우수 구현 기준으로 `Shared/Common` UTIL에 단일화. UTIL은 최하위 계층이므로 역할표 위반 없음. | Medium |
| V-4 `[리뷰]` | Bridge RPC 템플릿 중복 축소 | `Shared/Networking/GameRequestBridge{Alliance,Season,Market,Facility,Character,...}Logic.mlua` — `Authorize* → app call → ReceiveResult(EncodeJsonSafe(...))` 복붙 | `DispatchMutation/DispatchRead(operation, auth, fn)` 헬퍼 1개로 위임(기존 `GameRequestBridgeSupportLogic` 확장). `EncodeJsonSafe`의 큰 DTO 재귀 복사(`GameRequestBridgeComponent.mlua:129-135`)는 app 산출물이 이미 JSON-safe인 경로에서 생략. | Medium |
| V-5 `[리뷰]` | 죽은/무정보 위임 표면 정리 | `Combat/HeadlessCombatLogic.mlua:361-375`(순수 위임 `CountAlive`/`PushCue`/`CountKeys`), `AutoExplorationSimulationLogic.mlua:5-7`, `ManualExplorationUILogic` 등 파사드의 1줄 위임 다수 | 호출처 없는 것은 제거, 있는 것은 파사드 상단에 위임 인덱스 주석으로 그룹화. 파사드 계약 자체(§ Facade 역할)는 유지. | Low |
| V-6 `[리뷰]` | 대형 컴포넌트 책임 분리 (예산 내라도) | `PlayerDBManagerComponent.mlua`(851줄 — bootstrap I/O·레거시 마이그레이션·스타터 생성·클라 프로젝션 캐시 혼재), `PlayerInventoryComponent.mlua`(865줄 — 장비 CRUD·각인·분해·마켓 detach 혼재), `PendingJobComponent.mlua`(839줄) | 게이트 예산은 통과하나 변경 이유가 여러 개다. C-1/C-4/C-5 작업이 이 파일들을 어차피 건드리므로 **그 커밋 흐름에서** BootstrapLoader/StarterFactory/ClientProjectionCache, EquipmentOps/EngravingOps 정도의 leaf 분리를 병행(기존 Support 패턴 연장, 새 `any self` 주입 금지 — §9.1-6). | Medium |
| V-7 `[리뷰]` | 스키마가 코드에만 있는 대형 리터럴 | `Exploration/Domain/ManualExplorationRunDomainLogic.mlua:52-150,305-360`, `AutoExplorationSimulationLogic.mlua:58-70`(`BuildBlackboard`가 가변 run/party 참조를 "immutable input"으로 포함) | run/environment/party 초기 DTO를 팩토리 메서드로 분리하고 필드 목록을 주석으로 계약화. Blackboard는 필요한 스칼라만 담거나 가변 참조를 `authority`로 명시 분리. | Low |

---

## 7. Phase 6 — 게이트 강화 (재발 방지)

이 계획의 수정 사항이 다시 늘어나지 않도록, 각 Phase 종결 시 게이트를 조인다. **기준선은 목표치가 아니라 실측으로만 갱신**(§9.2-5), 값을 내리는 방향만 허용.

| ID | 항목 | 내용 |
|---|---|---|
| G-1 | `tuningNumberCandidates` 기준선 151 → 실측(현 139)으로 하향 | `Hardcode_Tuning_Exceptions.md`가 이미 예고한 후속 조치. 별도 커밋. |
| G-2 | 필러 주석 신규 유입 차단 | `audit_release.cjs`에 알려진 필러 문구 패턴(V-1) 검출 추가. 기존 건수는 기준선(감소 전용)으로 두고 **신규 추가만 실패** 처리. |
| G-3 | ~~`hotPathCatalogLookup` 예산 하향~~ **취소** | S-5 기각(2026-07-29 실측)으로 전제 소멸. 현행 ≤50 유지. |
| G-4 | 저장 호출 계수 지표 추가 (선택) | C-1/C-2 효과를 지키기 위해 로그인 시나리오 fixture에서 DataStorage 호출 수 상한을 회귀 계약으로 추가. |
| G-6 | 자동탐험·전투 실측 기준선 회귀 감시 | 2026-07-29 실측(런 1회 66~80ms, 전투 6판 31ms)을 기준선으로 부팅 fixture에 경고 임계(예: worstRunMs > 기준선×3 → warn)를 추가. S-3~S-5 기각은 현재 콘텐츠 규모 조건부이므로, 던전 노드 수·매칭 규모 성장이 판정을 뒤집는 시점을 자동 검출한다. 하드 실패가 아닌 warn — 실측 재평가 트리거 용도. |
| G-5 | augmented 순환 경고 2건 해소 검토 | `CharacterDetailUILogic↔UIScreenStateLogic`, `ExpeditionCombatSessionOrchestratorLogic↔UIPresentationEventBusLogic` — 기존 방침대로 구독자 이동/topic 재지정으로 해소 가능한지 U-4·U-8 작업 중 함께 판단. 불가하면 경고 유지(기준선으로 덮지 않음). |

#### G-6 기준선 타당성 검토 (2026-07-29) — **80ms 유지 결정, 코드 변경 없음**

감시 장치(`TestingFixtureRunnerLogic:19-20`, `baselineWorstMs=80` / `warnThresholdMs=240`)는
이미 동작 중이다. 이번 검토 대상은 **기준선 값 80의 타당성**이었다.

**같은 날 6회 부팅 관측 (`DE-PERF AUTO_BASELINE_*`의 `worstRunMs`):**

| 시점 | worstRunMs |
|---|---:|
| 이전 세션 | 164 |
| 이전 세션 | 85 |
| V-5 검증 (`faf6d36`) | 99 |
| 그 직후 | 95 |
| V-2 검증 (`5a6a8fb`) | 88 |
| V-4 검증 (`bc8315a`) | 89 |

정렬: 85 / 88 / 89 / 95 / 99 / 164 · median 92 · mean 103.3

**판정: 80은 관측 6개 전부보다 작다.** 즉 6회 부팅 모두가 기준선을 초과했다. 80은 단일
측정으로 기록된 값이어서 실측 분포(85~99 구간에 5개 집중)를 대표하지 않는다.

**그럼에도 유지한 이유:** 기준선 상향은 Guide §9.1-5("기준선을 올려서 게이트를 통과시키지
않습니다")가 금지하는 형태와 외형이 동일하다. 이번 경우는 게이트 통과 목적이 아니고
(warn은 6회 중 한 번도 발화하지 않았다) 틀린 메모를 실측으로 교정하는 성질이지만,
그 구분을 작업자 판단으로 처리하지 않고 **사용자 결정에 따라 80을 유지**했다.

**따라서 남는 부채 (숨기지 않음):**

- 실제 정상 범위가 85~99인데 warn 임계가 240이므로 **약 2.4배까지 느려져도 조용하다.**
  G-6이 의도한 "콘텐츠 규모 성장이 S-3~S-5 기각 판정을 뒤집는 시점 검출"의 민감도가
  그만큼 낮다. 감시는 존재하지만 느슨하다.
- 164는 전후 5회가 85~99인 점에서 그 시점 머신 상태로 보이나 **원인을 특정하지 못했다.**
- 향후 상향을 재검토할 경우 근거는 이 표이며, 추가 표본 없이 단독 판단하지 않는다.
Phase 0 (B-1~B-6)          — 반나절~1일. 정확성 우선, 이후 작업의 기준선 확보
Phase 1 (C-1~C-7)          — 2~3일. 운영비 직결. C-5는 4컴포넌트 동일 패턴이므로 한 설계로
Phase 2 (S-6만 잔존)       — 반나절~1일. S-1/S-2 완료, S-3~S-5 실측 기각(2026-07-29)
Phase 3 (U-1~U-8)          — 2~3일. 화면 단위로 독립적, Phase 1·2와 병행 가능
Phase 4 (F-1~F-3)          — 1일. 로직 변경과 절대 같은 커밋에 넣지 않음 → 한가한 시점에 단독 수행
Phase 5 (V-1~V-7)          — 상시. 해당 파일을 만지는 커밋에 편승 (V-4, V-6은 독립 작업)
Phase 6 (G-1~G-5)          — 각 Phase 종결 직후 해당 항목만
```

### 커밋 입도 (Guide §9.1-8, §9.2 재확인)

- 공개 표면 변경(B-1, S-6, C-7 rename, V-6 분리)은 **1커밋 1클래스** + Maker Stop → Refresh → 등록 재확인 → 대표 호출 로그.
- 폴더 이동(Phase 4)은 이동만 담고, 게이트 입력 갱신을 같은 커밋에 포함.
- `return false` 등 일괄 치환 금지, `.mlua` 전체 재작성 금지, `.codeblock` 직접 조작 금지.

### Phase 공통 완료 판정

1. `node tools/msw/audit_release.cjs` → ok=true, 기준선 증가 0
2. Maker Stop → Refresh → build Error 0
3. Play → runtime Error 0, `DE-ARCH PROJECT_READY`, `DE-TEST DOMAIN_FIXTURE_OK failed=0`
4. 성능 항목(C·S·U)은 **착수 전 실측으로 항목 존폐를 먼저 판정**하고(절감 가능 절대량이 리스크 대비 무의미하면 기각 — S-3~S-5 선례), 진행 시 개선 전/후 수치(호출 수·프로파일 로그) 비교를 커밋 메시지 또는 본 문서 갱신으로 기록. 본 계획서의 성능 등급(High/Medium)은 계측 없는 코드 리뷰 등급이므로 착수 전 실측이 항상 우선한다.
5. UI 항목은 실제 라우팅 왕복 + 버튼 핸들러 생존 probe (정적 감사로 판정 불가 — §9.3)

### 하지 않기로 판정한 것 (검토 결과 기각)

- Open/Close+Navigate 패턴, 화면별 list row 렌더 본문, StatusText 메시지의 전역 공통화 — 화면별 payload·정책이 달라 억지 추상화가 됨
- flat 도메인 폴더(`Inventory/` 등)에 층 하위 폴더 강제 — 파일 4~5개 규모에서 이득 없음
- `Expedition` → `Exploration` 클래스 rename — 공개 표면 대량 변경 대비 이득 없음(문서 명문화로 대체)
- 결정론 알고리즘·시드 소비 순서를 건드리는 모든 성능 최적화
- S-3~S-5 (전투 클로저 수명 고정·미시 최적화 묶음·카탈로그 deep copy 축소) — 2026-07-29 부팅 경로 실측(전투 6판 합 31ms, 런 1회 66~80ms)이 성능 근거를 기각. 가독성 단독 근거의 재구조화도 하지 않음. 현재 콘텐츠 규모 조건부 기각이며 G-6 회귀 감시가 재평가 트리거
- `CombatDeterminismFixtureLogic`의 도달 불가 `PATROL_*` 분기 제거 — 재도입 감지 가드로 존치(감사 보고서 §9 기존 판정 유지)
