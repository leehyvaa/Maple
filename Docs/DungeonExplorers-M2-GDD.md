# DungeonExplorers — M1 이후 전체 구현 순서 로드맵

> 🔖 **재개 시 주의**: 다음 구현 세션은 먼저 `msw-planning` resume 흐름으로 `Archive/As-built.md`와 이 문서를 대조한 뒤, 현재 Phase의 상세 계획만 만들어 진행한다. 문서 체크 상태만 보고 구현 완료를 추정하지 않는다.
>
> 최종 갱신: 2026-07-11  
> 현재 단계: M1 playable vertical slice Maker 검증 완료, M1 durability 마감 게이트 일부 남음  
> 기술 최우선 원본: `Docs/GDD_Appendices/18_Technical_Design_Document.md`

## 1. 문서 목적

이 문서는 이미 구현된 M1을 다시 기획하지 않고, 현재 TDD와 GDD에 정의된 전체 게임을 **의존성 순서대로 구현하기 위한 M2 이후 단일 상위 로드맵**이다.

상세 수치와 게임 규칙은 기존 부록을 그대로 사용한다. 이 문서는 다음만 결정한다.

- 무엇을 먼저 구현해야 다음 시스템을 안전하게 만들 수 있는가
- 각 Phase의 최소 플레이 가능한 vertical slice는 무엇인가
- 어느 시점에 UserDataSet, DataStorage, MSWPackages, UI, 아트와 운영 검증을 붙이는가
- 어느 검증을 통과해야 다음 Phase로 넘어갈 수 있는가

상태 표기:

- ⬜ 미착수
- 🟡 구현됨(미검증)
- ✅ 검증됨

## 2. 기준 문서와 충돌 우선순위

1. 현재 Maker 상태와 실제 workspace 파일
2. `AGENTS.md`와 해당 turn의 MSW Foundation/domain Skill
3. `18_Technical_Design_Document.md`
4. `01_MVP_Scope.md`, `02_DB_Table_Spec.md`, `03_API_List.md`, `15_Dungeon_Map_Data_Spec.md`, `16_UI_Implementation_Spec.md`, `17_Runtime_Implementation_Contract.md`
5. `GameDesignDocument.md`와 나머지 게임 규칙·마스터 데이터 부록
6. 본 로드맵

본 로드맵이 상위 원본과 충돌하면 상위 원본을 먼저 고친 뒤 이 문서의 순서와 체크리스트를 갱신한다.

## 3. 현재 기준선

### 3.1 확인된 Maker 상태

| 항목 | 현재 값 |
|---|---|
| World ID | `ce68c2b7c6484eaa9b7651ffbf40fccb` |
| 현재 맵 | `map01` |
| Maker mode | edit |
| TileMapMode | `0` MapleTile |
| 동적 Body | `RigidbodyComponent` |
| 맵 구조 | Static Map, 공식 Ellinia 101000000 import, 208 entities, 359 footholds |

### 3.2 현재 구현 증거

- ✅ M1 UserDataSet 5종과 LocaleDataSet
- ✅ Player Entity 기반 5개 저장 도메인과 Player Bridge
- ✅ `ProfileCode + runId` 소유권 격리 구조
- ✅ N01 → N02 → N03 수동 Run
- ✅ ServerOnly 20Hz 결정론 headless 전투
- ✅ bounded compact cue와 ClientOnly replay
- ✅ Home/Squad/Node/Result 4화면
- ✅ 재화 1종 멱등 claim과 재접속 복구
- ✅ Maker E2E `Home → Squad → Node → Replay → Result → Home`
- 🟡 화면 가독성, replay 체감 속도와 손맛은 제작자 최종 확인 대기

현재 Maker runtime에는 `DATASET_OK`, `COMBAT_DETERMINISM_OK`, `LOAD_OK`, `SAVE_OK`, `RUN_RESTORED`, `UI_FLOW_COMPLETE`, `REPLAY_COMPLETE` positive log가 존재한다.

## 4. 변경하지 않는 기술 기준

| 영역 | 고정 결정 |
|---|---|
| 권위 | 피해, 이동 가능 여부, 전투 결과, 보상, 성장, 작업 완료는 ServerOnly |
| M1 계열 전투 | 20Hz headless 판정 + Client replay |
| 기본 상대 확장 순서 | NPC 1팀 → NPC 7팀 → 마지막에 실제 유저 snapshot |
| Run 소유권 | Player Entity 또는 `ProfileCode + runId` Server registry |
| 공유 Static map-root | 사용자별 Run, RNG, HP, 보상, version 소유 금지 |
| 저장 | UserId 기반 UserDataStorage, payload 내부 `schemaVersion` |
| 정적 데이터 | `.userdataset + .csv`; 런타임 Markdown/JSON master 금지 |
| RPC | Player Entity Bridge, `clientActionId`, `expectedVersion`, 대상 Client 응답 |
| UI | `.ui` + UIBuilder + ClientOnly controller |
| 구조화 파일 | `.model`, `.map`, `.ui`는 해당 Builder만 사용 |
| 외부 인프라 | OpenAPI, 외부 DB, 별도 C# 서버를 핵심 런타임으로 사용하지 않음 |

## 5. 전체 의존성

```text
Phase 2  M1 durability 마감
  ↓
Phase 3  저장·스키마·패키지·테스트 기반 확장
  ↓
Phase 4  캐릭터·인벤토리·장비·재화 도메인
  ↓
Phase 5  공통 headless 전투 엔진 확장
  ↓
Phase 6  드롭·정산·경험치·부상·리포트
  ↓
Phase 7  21노드 수동 던전 + NPC 7소대
  ↓
Phase 8  자동 탐험 AI + deadline 작업
  ↓
Phase 9  스카우트·치료·승급·교관·은퇴
  ↓
Phase 10 초기 콘텐츠 전체 데이터화와 밸런스
  ↓
Phase 11 전체 17화면·내비게이션·접근성·리플레이
  ↓
Phase 12 실제 유저 비동기 snapshot 경쟁
  ↓
Phase 13 연맹과 연맹 대항전
  ↓
Phase 14 주간 변이·챔피언스 리그·BM
  ↓
Phase 15 출시 보안·성능·운영·Private Release
```

### 5.1 순서를 바꾸지 않는 이유

- 저장 migration과 멱등 정산 전에 인벤토리·성장 콘텐츠를 늘리면 데이터 손실 복구가 불가능해진다.
- 공통 headless 전투 수식 전에 몬스터 32종과 스킬 56종을 입력하면 잘못된 구조를 대량 복제하게 된다.
- 21노드 수동 Run이 안정되기 전에 자동 탐험을 만들면 AI와 Run 오류를 분리해 진단할 수 없다.
- NPC 7소대 격리가 검증되기 전에 실제 유저 snapshot을 섞으면 소유권·개인정보·매칭 오류가 게임 규칙 오류와 함께 발생한다.
- 서버 도메인/RPC가 안정되기 전에 17개 UI를 먼저 완성하면 화면을 반복 폐기하게 된다.
- 일반 경제와 공정성 규칙이 안정되기 전에 리그·BM을 붙이면 경쟁 무결성을 검증할 수 없다.

## 6. 마일스톤 요약

| Phase | 결과물 | 다음 Phase 진입 게이트 |
|---:|---|---|
| 2 | M1 durability 마감 | 2-user 격리, Private Release 저장, Credit 확인 |
| 3 | 확장 가능한 저장/데이터/패키지 기반 | migration·partial save·validator 회귀 통과 |
| 4 | 캐릭터/장비/인벤토리/재화 최소 성장 루프 | 장착·소비·잠금·저장·재접속 통과 |
| 5 | 스킬/상태/다중 적 공통 headless 전투 | 동일 seed golden, budget, cue cap 통과 |
| 6 | 복합 보상·성장·부상·리포트 | 중복/중단/재개 정산 통과 |
| 7 | 하급 숲 21노드 수동 완주 | NPC 8팀 격리, 모든 node handler, boss/escape 통과 |
| 8 | 자동 탐험과 결과 claim | 수동/자동 공통 core 결과 규칙 통과 |
| 9 | 전체 캐릭터 생애주기 | 모든 deadline job 재접속/claim 통과 |
| 10 | 초기 마스터 콘텐츠 전체 | ID 참조, 자산, 밸런스 자동 검증 통과 |
| 11 | 전체 17화면 제품 UX | 전 플로우·모바일·locale·cleanup 통과 |
| 12 | 실제 유저 비동기 경쟁 | snapshot privacy, 혼합 매칭, 정산 격리 통과 |
| 13 | 연맹/연맹 대항전 | 다중 사용자 partial failure·기여도 통과 |
| 14 | 엔드게임/BM | 리그 공정성·시즌·상점 정책 통과 |
| 15 | 출시 후보 | 보안·성능·장시간 soak·복구·운영 체크 통과 |
| 16 | 이적시장·우편함·방출 생애주기 | 7일/24시간 마감, escrow 환불, 소유권 인계, 메일 알림 통과 |

## 7. Phase별 상세 구현 순서

### Phase 2 — M1 durability 마감

**목표**: M1을 “한 계정에서 돌아가는 데모”가 아니라 다음 시스템이 의존할 수 있는 안전한 저장/권위 기준선으로 닫는다.

현재 상태:

- ✅ login BatchGet, load gate, dirty + generation save
- ✅ UserLeave `BatchSetAndWait`와 재접속 ActiveRun 복구
- ✅ duplicate `clientActionId` no-op
- ✅ stale `expectedVersion` 거절과 snapshot 복구
- ⬜ 같은 Static map의 실제 두 사용자 Run 미혼합 검증
- 🟨 DataStorage Credit 측정과 partial success 재현 — payload/CAS/partial 자동 probe 완료, 실제 Release Credit 계측 필요
- ⬜ Private Release 신규/기존 계정 저장 분리 검증
- ✅ Maker의 `PlayerEntityAuthorityCheck` 활성 상태 확인
- 🟡 제작자 화면 가독성·replay 속도·손맛 확인

구현/검증 순서:

1. 두 계정 또는 Private Release 환경에서 서로 다른 `ProfileCode + runId`를 동시에 만든다.
2. 한 계정의 노드 이동·claim이 다른 계정의 version, HP, 보상에 영향을 주지 않는지 확인한다.
3. DataStorage Credit, key별 payload byte, `successKeys`, generation log를 수집한다.
4. load 실패와 partial save에서 save gate와 dirty 상태가 유지되는지 확인한다.
5. Maker/Release 저장소 분리를 확인하고 복구 절차를 `Archive/As-built.md`에 기록한다.

완료 기준:

- 위 항목이 모두 ✅가 되기 전에는 Phase 3의 저장 key를 추가하지 않는다.
- 제작자 감각 항목은 자동 검증으로 대체하지 않으며 사용자 확인 전 🟡로 유지한다.

### Phase 3 — 확장 저장·스키마·패키지·테스트 기반

**목표**: Post-M1의 모든 기능이 공통으로 사용할 데이터 계약과 실패 복구 기반을 먼저 만든다.

의존성: Phase 2 완료.

구현 순서:

1. 공식 package README를 한 번에 하나씩 평가한다.
   - PlayerData: 현재 5-key generation 계약을 유지하는 편이 안전한지 비교
   - Inventory: 다중 캐릭터 장착/binding 확장 가능성 확인
   - Resource: 보상 충전과 operation ID 확장 가능성 확인
   - DropTableResolver: custom integer PRNG adapter 가능성 확인
2. package 채택/비채택 결정을 TDD §28과 본 문서 revision log에 기록한다.
3. stable key를 확장한다.
   - `Inventory`
   - `PendingJobs`
   - `RunHistory`
   - 필요 시 `Settlement:<runId>`
4. 각 payload의 `schemaVersion`과 순차 pure migration을 만든다.
5. 공통 ID allow-list, number/boolean parser, enum validator, referential validator를 만든다.
6. pure test harness를 만들고 다음 회귀를 고정한다.
   - migration
   - invalid row 차단
   - deterministic sort/PRNG
   - dirty generation race
   - CAS stale/duplicate
7. DataSet catalog를 feature 폴더 구조로 정리하되 M1 데이터는 호환 상태로 유지한다.

체크리스트:

- ✅ package별 README와 충돌표
- ✅ 새 stable key와 migration chain
- ✅ partial success/dirty generation 회귀
- ✅ 공통 DataSet validator
- ✅ pure TestRunner와 golden fixture
- ✅ save payload size/Credit 예산표

검증 게이트:

- 구버전 M1 save를 새 코드로 load하고 값 손실 없이 다시 저장한다.
- 손상 payload는 기본값으로 덮어쓰지 않고 save를 차단한다.
- Maker build/runtime와 Private Release migration을 모두 통과한다.

### Phase 4 — 캐릭터·인벤토리·장비·재화 도메인

**목표**: 한 캐릭터를 실제로 성장시키고 장비를 바꾼 뒤 다음 Run snapshot에 반영되는 최소 영구 루프를 만든다.

의존성: Phase 3의 저장/migration/package 결정.

구현 순서:

1. `CharacterData`를 6대 스탯, 레벨 1~10, 잠재력, 스킬 슬롯, 부상 상태까지 확장한다.
2. `PlayerInventoryComponent`와 Inventory key를 만든다.
3. 장비 3슬롯과 소유권·요구조건·잠금·binding 검증을 만든다.
4. 재화와 보상 충전 4/4, UTC 6시간 회복을 ServerOnly로 만든다.
5. 소대 편성에서 중상·작업 중·다른 Run 잠금·중복 캐릭터를 차단한다.
6. 장비/스탯을 `CombatantSnapshotData`로 복사하고 Run 중 원본 변경을 막는다.
7. 최소 UI vertical slice를 추가한다.
   - 캐릭터 목록
   - 캐릭터 상세
   - 장비 관리
   - 성장방침 표시/설정 최소형

체크리스트:

- ✅ Character payload 확장과 migration
- ✅ Inventory add/remove/simulate/apply
- ✅ 장비 장착/해제/binding/각인 1칸 기반
- ✅ Resource/보상 충전과 operation ID
- ✅ Squad eligibility와 Run lock
- ✅ 캐릭터·장비 UI 최소 흐름

검증 게이트:

- 장비 변경 전후 동일 캐릭터 snapshot의 스탯 차이가 서버 계산과 일치한다.
- 중복 요청, 재접속, 인벤토리 가득 참, 잘못된 소유자, 작업 중 캐릭터를 검증한다.
- UI preview 수치는 권위가 아니며 서버 응답 후에만 확정 표시한다.

### Phase 5 — 공통 headless 전투 엔진 확장

**목표**: M1 기본공격 전투를 전체 스킬·장비·몬스터가 공유할 수 있는 결정론 엔진으로 승격한다.

의존성: Phase 4의 Combatant snapshot.

구현 순서:

1. `CombatFormulaLogic`을 부작용 없는 integer/fixed-point 함수로 분리한다.
2. 전투 상태를 `IDLE → MOVING/WINDUP → RESOLVING → RECOVERY`, `STUNNED`, `DEAD`로 확장한다.
3. 타기팅 규칙을 구현한다.
   - `NEAREST`, `LOWEST_HP`, `HIGHEST_THREAT`, `RANDOM_STABLE`, `SELF`, `ALLY_LOWEST_HP`
4. 명시적 effect handler를 구현한다.
   - Damage, Heal, AddShield, ApplyStatus, SpawnProjectile, Move, Repeat, Sequence, Conditional
5. 상태이상 5종과 shield stack/expiry를 단일 combat step에서 처리한다.
6. 물리/마법/속성 피해, 회피, 치명타, 기습, 상태 지속 감소를 구현한다.
7. 3인 대 다중 몬스터와 일반/엘리트/보스 timeout을 지원한다.
8. replay event를 TDD §26 catalog까지 확장하되 bounded cap을 유지한다.
9. 대표 스킬/몬스터만 먼저 통과시킨다.
   - 근접 단일 피해
   - 원거리/논리 projectile
   - 회복
   - shield
   - 상태이상
   - 광역 boss pattern

체크리스트:

- ✅ 공통 전투 수식과 fixed-point rounding
- ✅ target/effect/status/shield pipeline
- ✅ 다중 전투원과 stable order
- ✅ 일반 90초/보스 120초 budget
- ✅ expanded compact replay cue
- ✅ 대표 전투 golden case

검증 게이트:

- 같은 snapshot/seed/simRuleVersion의 승패, tick, 핵심 event가 반복 실행에서 같다.
- 한 frame에 무제한 catch-up하지 않고 최대 step/cue/entity 예산을 지킨다.
- Client replay pause/speed/skip이 결과와 보상에 영향을 주지 않는다.

### Phase 6 — 드롭·복합 정산·경험치·부상·리포트

**목표**: 전투와 탐험 결과가 인벤토리·재화·캐릭터 성장에 중복 없이 반영되는 완전한 결과 루프를 만든다.

의존성: Phase 4 도메인 + Phase 5 전투 결과.

구현 순서:

1. DropTable package 또는 custom adapter로 ServerOnly `RewardCargoData`를 만든다.
2. 탈출/비상탈출/리타이어/전멸 retention을 적용해 `RunResultDraftData`를 만든다.
3. 재개 가능한 per-user settlement state machine을 구현한다.
   - APPLY_RETENTION
   - GRANT_INVENTORY
   - GRANT_RESOURCES
   - GRANT_EXPERIENCE
   - CREATE_LEVELUP_OFFERS
   - APPLY_INJURIES
   - UPDATE_HISTORY
   - COMPLETE
4. 여러 레벨 상승과 `PendingLevelUps`를 구현한다.
5. 스킬 슬롯 만석 시 교체/파편화 선택에서 정산을 `BLOCKED_USER_CHOICE`로 멈춘다.
6. 부상 fact를 CharacterData에 반영한다.
7. 서버는 문장이 아닌 report fact/messageKey를 저장하고 Client projector가 LocaleDataSet으로 출력한다.
8. 인벤토리 overflow가 확정되면 Mail package를 이 시점에만 평가한다.

체크리스트:

- ✅ RewardCargo와 retention
- ✅ multi-domain idempotent settlement
- ✅ XP/level-up offer
- ✅ injury/history
- ✅ report fact/projector
- ✅ overflow 정책

검증 게이트:

- 각 settlement 단계에서 강제 중단 후 재접속해도 중복 없이 완료된다.
- 같은 settlement/action을 반복 claim해도 Resources, Inventory, Characters가 한 번만 변한다.
- 손실과 부상의 원인이 결과 리포트 fact로 설명된다.

### Phase 7 — 하급 숲 21노드 수동 던전, NPC 8팀

**목표**: 실제 유저 snapshot 없이 플레이어 소대 1개와 서버 NPC 소대 7개로 전체 수동 던전 규칙을 완주한다.

의존성: Phase 5 전투 + Phase 6 정산.

구현 순서:

1. `DungeonMapData`, `DungeonNodeData`, `DungeonEdgeData`, `DungeonEncounterData` 정식 계약으로 승격한다.
2. 하급 숲 21노드/44간선을 중앙 원점 UI 좌표로 변환한다.
3. 연결성, 시작점, 보스 최단 거리, 휴식 노드 거리, 모든 참조를 validator로 검증한다.
4. Run command allow-list를 단계적으로 구현한다.
   - MOVE_PARTY, SCOUT_NODE, USE_NODE, REST, WAIT
   - REMOVE_TRACE, ENCOUNTER_CHOICE, EVENT_CHOICE
   - EMERGENCY_ESCAPE, OPEN_REST_PORTS, CLOSE_DUNGEON, RESOLVE_BOSS_TICK
5. node handler를 Monster → Farming/Trap → Rest/Port → Event → Boss 순으로 추가한다.
6. 보급, knowledge, trace, 감지, 기동력 gauge, 폐쇄 경고, 간선 폐쇄, 붕괴를 추가한다.
7. NPC 7소대는 실제 사용자 데이터 없이 deterministic snapshot 생성기로 만든다.
8. 조우의 공격/협력/후퇴와 임시 alliance를 NPC-only로 검증한다.
9. `AdvanceUntilStop`을 bounded chunk로 실행하고 사용자 선택/replay/정산에서 멈춘다.
10. 수동 노드맵, encounter, boss, settlement 최소 UI를 함께 연결한다.

체크리스트:

- ✅ 21노드/44간선 DataSet과 validator
- ✅ 모든 node handler
- ✅ 보급/기동력/knowledge/trace/environment
- ✅ NPC 7소대와 8개 시작점
- ✅ encounter/retreat/alliance
- ✅ boss/escape/closure/retire
- ✅ 수동 던전 E2E UI
- ✅ GDD 기준 방사형 21노드/44간선 가독성 재배치와 현재 연결 간선 강조
- ✅ 소대 대표 캐릭터의 노드 마커·간선 이동·도착 후 즉시 노드 연출
- ✅ 수동 미니게임 4종과 자원 채집/함정/이벤트 노드 연출

검증 게이트:

- 같은 seed에서 8팀 시작점, 명령열, 최종 상태가 같다.
- 각 팀의 RunPartyState가 stable partyId로 분리되고 공유 map-root에 사용자 상태가 없다.
- 보스 처치, 포트 탈출, 비상 탈출, timeout, retire를 각각 완주한다.

### Phase 8 — 자동 탐험 AI와 deadline 작업

**목표**: 수동 Run과 같은 pure core를 렌더링 없이 실행하고, 현실 시간 대기 후 사용자가 결과를 claim한다.

의존성: Phase 7 전체 Run core.

구현 순서:

1. 자동 탐험 지침 4종과 Blackboard를 구현한다.
2. 강제 우선순위 → 목표 점수 → Dijkstra 경로 비용 → 동점 처리 순서로 `RunAiLogic`을 만든다.
3. AI 결정마다 compact `DecisionTrace`를 남긴다.
4. 자동 파견 시작 시 squad/dungeon/directive/reward mode snapshot과 `completeAtUtcMs`를 저장한다.
5. online timer는 표시만 담당하고 login/query/claim에서 lazy READY 전이를 수행한다.
6. 완료 버튼에서만 bounded headless simulation을 실행한다.
7. 수동/자동이 같은 combat, reward, injury, settlement core를 사용하도록 회귀한다.
8. 자동 파견/대기/완료 UI를 연결한다.

체크리스트:

- ✅ 4개 directive AI
- ✅ Dijkstra/score/forced priority
- ✅ bounded DecisionTrace
- ✅ DISPATCHED → CLAIMABLE → SIMULATING → SETTLEMENT
- ✅ 재접속 lazy completion
- ✅ 자동 탐험 3화면 흐름

검증 게이트:

- Timer가 꺼져 있어도 UTC deadline 뒤 로그인/조회로 완료된다.
- 같은 snapshot/seed/directive의 결정열과 결과가 같다.
- 자동 탐험 동안 DataStorage를 tick마다 호출하지 않는다.

### Phase 9 — 스카우트·치료·승급·교관·은퇴

**목표**: 캐릭터 획득부터 성장, 부상 회복, 승급, 은퇴 자산화까지 장기 생애주기를 완성한다.

의존성: Phase 3 PendingJobs + Phase 4 Character/Inventory + Phase 6 settlement.

구현 순서:

1. 공통 `PendingJobComponent` state machine과 UTC deadline/claim을 만든다.
2. 스카우트 건물 Lv1~10, 슬롯, 잠재력/초기 어빌/성장방침 선호를 구현한다.
3. 치료소의 경상/중상 치료 시작·취소·완료를 구현한다.
4. 승급 비용·기간·조건·잠재력 상승·레벨 초기화·고유 스킬 Lv 상승을 구현한다.
5. 성장방침 프리셋/커스텀, 레벨업 +2 분배와 확률표를 구현한다.
6. 교관 성향·등급·배정·보너스 스탯·전승 스킬 판정을 구현한다.
7. 은퇴 → 교관 전환과 허용 스킬 선택을 구현한다.
8. 시설/작업별 UI를 연결한다.

체크리스트:

- ✅ 공통 deadline job
- ✅ 스카우트와 시설 레벨
- ✅ 치료
- ✅ 승급
- ✅ 성장방침/레벨업 — 프리셋·커스텀 확률표 편집, 일반/전승 스킬 판정, 스킬 교체/파편화 UI
- ✅ 교관/전승/은퇴 — 은퇴·등급·성향·단일 배정·전승 획득 판정과 전승 원본 선택 UI
- ✅ 관련 UI 전체 — 시설·스카우트·치료·승급·은퇴·취소·교관 배정·커스텀 방침·전승 원본·스킬 교체/파편화

검증 게이트:

- 모든 job은 start 비용을 한 번 차감하고 claim 효과를 한 번 적용한다.
- 작업 중·중상·Run 잠금 캐릭터를 다른 작업/소대에 중복 투입할 수 없다.
- 재접속과 deadline 경계값에서 상태가 뒤로 돌아가지 않는다.

### Phase 10 — 초기 콘텐츠 전체 데이터화와 밸런스

**목표**: 검증된 handler 구조 위에 기존 기획의 초기 콘텐츠 전체를 입력하고, 참조·자산·밸런스를 자동 검증한다.

의존성: Phase 4~9의 schema와 handler가 더 이상 크게 바뀌지 않는 상태.

입력 순서:

1. 대표 행 1개로 schema/handler 검증
2. 등급별 대표 묶음으로 난이도 곡선 검증
3. 전체 행 입력
4. RUID/Locale/reference validator
5. 자동 전투·탐험 대량 회귀와 밸런스 조정

전체 목표 수량:

| 콘텐츠 | 수량 |
|---|---:|
| 일반 슬롯 스킬 | 38종 |
| 고유 스킬 | 18종 |
| 무기/방어구/장신구 | 20 / 15 / 17종 |
| 일반/엘리트/보스 몬스터 | 32종 |
| 이벤트 | 18종, 선택지 22행 |
| 완성 샘플 던전 | 하급 숲 1개, 21노드/44간선 |
| 자동 탐험 지침 | 4종 |

아트/리소스 순서:

1. `msw-search`로 프로젝트 등록 가능 resource pack, sprite, animation, sound, avatar item을 찾는다.
2. 실제 RUID를 DataSet 또는 Builder 값으로 기록한다.
3. 월드 renderer와 UI renderer의 RUID 적용 방식을 구분한다.
4. 적합한 resource가 없을 때만 `msw-painter` 또는 image generation을 사용한다.
5. 출시 Entity의 빈 SpriteRUID와 누락 animation action을 validator로 차단한다.

체크리스트:

- ✅ 전체 skill/equipment/monster/event 행
- ✅ 모든 Locale key
- ✅ RUID/action sheet/avatar mapping
- ✅ 참조 무결성 validator
- ✅ 자동 전투/탐험 batch regression
- ✅ 부록 08 밸런스 목표와 조정 순서 반영

검증 게이트:

- 데이터 행 추가만으로 기존 handler가 작동하며 새 kind를 임의 reflection으로 만들지 않는다.
- 같은 레벨 대표 장비·소대의 성능 편차가 기획 허용 범위에 들어온다.
- 하급 숲 신규 계정의 첫 정상 탈출과 이후 성장 루프가 막히지 않는다.

### Phase 11 — 전체 17화면과 제품 UX

**목표**: 각 Phase에서 만든 최소 화면을 하나의 일관된 제품 내비게이션과 상태 체계로 통합한다.

의존성: Phase 4~10의 RPC와 payload 안정화.

구현 순서:

1. `NavigationUILogic`과 UIGroup order를 확정한다.
2. 공통 `CLOSED/LOADING/CONTENT/EMPTY/ERROR/SUBMITTING` 상태를 모든 화면에 적용한다.
3. 다음 화면을 기능 의존성 순서로 완성한다.
   - UI-01 탐험대 홈
   - UI-02 캐릭터 목록
   - UI-03 캐릭터 상세
   - UI-05 성장방침
   - UI-07 장비 관리
   - UI-06 소대 편성
   - UI-09 던전 선택
   - UI-12 수동 노드맵
   - UI-13 조우 선택
   - UI-14 전투/미니게임 replay
   - UI-15 복합 정산/레벨업
   - UI-16 결과 리포트
   - UI-10 자동 탐험 파견
   - UI-11 자동 탐험 대기/완료
   - UI-04 스카우트
   - UI-17 치료소
   - UI-08 교관/승급 관리
4. 큰 목록에만 RecycleScrollView package를 평가한다.
5. replay browser는 bounded 최근 기록만 제공한다.
6. SafeArea, 모바일 88×88 touch target, BestFit/Ellipsis, 색 외 상태 표현을 적용한다.
7. 모든 Button/Event/Timer/Tween 연결과 해제를 검증한다.

체크리스트:

- ✅ 17화면 기능/상태 완성
- ✅ 전역 Navigation/Popup/Toast/Modal
- ✅ LocaleDataSet 전체 문구
- ✅ PC/모바일 layout
- ✅ 빈 상태/오류/재시도/stale 복구
- ✅ bounded replay/report browser

검증 게이트:

- UIBuilder validate/write/auto-lint/preview를 통과한다.
- 실제 Maker 입력으로 신규 유저, 수동, 자동, 성장, 치료/교관 플로우를 각각 완주한다.
- 시각 가독성, 터치감, focus order 같은 AI 미검증 항목은 제작자 확인 전 🟡로 남긴다.

### Phase 12 — 실제 유저 비동기 snapshot 경쟁

**목표**: 서버 NPC-only 8팀에서 검증된 던전 규칙에 실제 유저 소대 snapshot을 안전하게 섞는다.

의존성: Phase 7 NPC 8팀 격리 + Phase 10 밸런스 + Phase 11 UX.

구현 순서:

1. 공개 가능한 immutable squad snapshot schema와 만료/version 정책을 정의한다.
2. 개인 저장과 공개 snapshot pool을 분리하고 private field를 제거한다.
3. 매칭 전투력과 후보 필터를 ServerOnly로 계산한다.
4. 실제 유저 snapshot 1개 + NPC 6개부터 시작해 단계적으로 4개 유저 + 3개 NPC 목표로 확장한다.
5. 상대 유저는 현재 접속 Entity가 아니라 복사된 snapshot record로만 시뮬레이션한다.
6. 상대 저장소를 직접 변경하지 않고 각 사용자 보상은 독립 claim으로 정산한다.
7. snapshot stale, 탈퇴, 삭제, 중복 매칭, 자기 자신 매칭을 처리한다.
8. privacy와 부정행위 방지를 위해 seed, 미발견 정보, 전체 장비 내부값을 Client에 노출하지 않는다.

체크리스트:

- ✅ 공개 snapshot schema/pool
- ✅ version/expiry/privacy
- ✅ 1→4 실제 유저 snapshot 단계 확장
- ✅ 4 user + 3 NPC 매칭
- ✅ 사용자별 독립 settlement
- ✅ SortableDataStorage/Ranking package 평가

검증 게이트:

- 같은 snapshot 세트/seed에서 결과가 결정적이다.
- 다른 사용자의 UserDataStorage를 ACID로 묶는다고 주장하지 않는다.
- snapshot pool 장애나 stale 데이터가 개인 저장을 손상시키지 않는다.

### Phase 13 — 연맹과 연맹 대항전

**목표**: 개인 탐험 루프를 손상시키지 않는 소셜 그룹과 비동기 공동 콘텐츠를 만든다.

의존성: Phase 12의 실제 유저 snapshot/독립 정산.

구현 순서:

1. 연맹 생성/가입/탈퇴/역할/공지/출석 최소 기능을 만든다.
2. 연맹 공헌도, 미션, 기부, 공동 보상을 operation ID로 처리한다.
3. 연맹 채팅/공지의 운영·신고·rate limit 정책을 붙인다.
4. 연맹 상점은 일반 개인 경제와 분리된 재화/한도를 사용한다.
5. 연맹 대항전의 공유 던전 snapshot과 파견 제한을 만든다.
6. 연맹 전체 성과와 개인 기여도를 분리해 계산한다.
7. 여러 사용자 claim은 독립적으로 재시도하며 전역 exactly-once를 주장하지 않는다.
8. ranking/mail/game-event package를 기능별로 한 번에 하나씩 평가한다.

체크리스트:

- ✅ 연맹 CRUD/역할/가입
- ✅ 출석/미션/기부/공헌도
- ✅ 연맹 상점/보상
- ✅ 연맹 대항전 파견/공유 결과
- ✅ 개인 기여도와 partial failure
- ✅ 운영/rate limit/report 정책

검증 게이트:

- 연맹 탈퇴·해산·중복 claim·일부 사용자 저장 실패를 복구한다.
- 연맹 버프가 공정 경쟁 콘텐츠에 유입되지 않는다.
- 개인 핵심 성장은 연맹 가입 여부에 과도하게 종속되지 않는다.

### Phase 14 — 주간 변이·챔피언스 리그·BM

**목표**: 안정된 일반 게임 위에 시즌 운영, 공정 경쟁, 편의/외형 중심 BM을 추가한다.

의존성: Phase 10 밸런스 + Phase 12 경쟁 + Phase 13 소셜.

구현 순서:

1. GameEvent 또는 별도 Server schedule로 주간 변이 규칙/version을 관리한다.
2. 변이 규칙은 Run 시작 snapshot에 고정하고 진행 중 변경하지 않는다.
3. 챔피언스 리그 등록 snapshot과 메이저/마이너 리그를 만든다.
4. 예선 → 승자조/패자조 → 결승 상태 기계를 ServerOnly로 만든다.
5. advanced ranking/SortableDataStorage를 평가한다.
6. 리그에서는 월정액·연맹 버프·과금 전투 이점을 제거한다.
7. 개인 거점과 꾸미기 재화를 별도 cosmetic domain으로 만든다.
8. 상점/BM은 shop/worldshop package와 MSW 정책을 확인한 뒤 구현한다.
9. 월정액, 편의, 슬롯, 외형, 꾸미기만 우선하고 직접 경쟁 우위는 금지한다.

체크리스트:

- ✅ 주간 변이 schedule/snapshot
- ✅ Champions registration/bracket/result
- ✅ advanced ranking/season reset
- ✅ 경쟁 공정성 rule strip
- ✅ 개인 거점/cosmetic
- ✅ shop/worldshop/BM 정책 검토

검증 게이트:

- 시즌 경계, 중복 등록, 중단된 bracket, ranking 재계산을 복구한다.
- 과금/연맹 버프가 Champions simulation snapshot에 들어가지 않는다.
- 가격·지급·구매 횟수는 ServerOnly와 operation ID로 검증한다.

### Phase 15 — 출시 보안·성능·운영

**목표**: 전체 기능을 Release 환경에서 장시간 운영 가능한 출시 후보로 만든다.

의존성: 출시 범위로 승인된 모든 앞 Phase.

구현 순서:

1. 모든 RPC의 sender/ownership/state/version/rate limit을 재감사한다.
2. 모든 payload schema migration과 rollback/복구 runbook을 작성한다.
3. DataStorage Credit, payload size, CAS retry, partial success를 부하 조건에서 측정한다.
4. headless simulation chunk, server update, Entity, Timer/Tween, @Sync, memory 예산을 profiler로 확인한다.
5. Private Release에서 신규/기존/손상/중복/재접속/장시간 idle 계정을 검증한다.
6. locale key, 빈 RUID, 누락 model/action, UI binding, DataSet 참조를 자동 검사한다.
7. PC/모바일 해상도, SafeArea, 입력, 글자 넘침, 색각 의존을 수동 검증한다.
8. 보안 log에서 ProfileCode, seed, token, 전체 save JSON을 제거한다.
9. 장애 복구, 시즌 운영, 데이터 수정, 사용자 문의 대응 절차를 문서화한다.
10. 최종 clean `refresh → build → play → positive logs → stop`과 장시간 soak를 통과한다.

체크리스트:

- ✅ security/rate-limit audit
- ✅ migration/recovery runbook
- ✅ Credit/payload/CAS budget
- ✅ profiler/soak
- 🟨 Private Release matrix — 문서/자동 probe 완료, 실제 다중 계정 확인 필요
- ✅ content/UI/localization validators
- 🟨 PC/mobile 제작자 QA — PC Maker 실화면 QA 완료, 실제 모바일 기기 QA 필요
- ✅ 운영 문서와 출시 체크

최종 합격:

- build/runtime Error 0만으로 완료 처리하지 않는다.
- positive lifecycle, storage, ownership, settlement, simulation, cleanup log가 있어야 한다.
- AI가 확인할 수 없는 시각·조작감·접근성 항목은 제작자 확인 전 🟡다.

### Phase 16 — 이적시장·우편함·캐릭터 방출

**목표**: 성장한 캐릭터를 서버 권위 경매로 순환시키되, 방출자와 낙찰자 사이의 직접 자본 이동은 차단한다.

고정 결정:

1. 캐릭터 생애주기 선택은 `은퇴`와 `방출`로 나뉜다. 은퇴는 기존처럼 교관으로 전환하고, 방출은 로스터·소대·장비 바인딩·작업 연결에서 캐릭터를 제거한다.
2. 방출 즉시 지급되는 금액은 캐릭터 육성도 기반의 시스템 고정 보상이다. 경매 시작가·입찰가·낙찰가와 무관하며, 낙찰금은 방출자에게 지급되지 않는다.
3. 유저 방출 매물은 최초 7일 동안 대기한다. 첫 유효 입찰이 들어온 시점부터 고정 24시간 경매가 시작되며 이후 입찰은 마감을 연장하지 않는다.
4. 7일 동안 입찰이 없으면 캐릭터는 영구 삭제된다. 낙찰되면 승자의 탐험대에 새 로컬 캐릭터 ID, 무장비 상태로 인계한다.
5. 입찰금은 시스템 escrow로 선차감한다. 상위 입찰에 밀린 금액은 전역 환불 entitlement로 보관했다가 해당 유저 접속/조회 시 멱등 지급한다. 낙찰금은 시스템에 귀속된다.
6. 매일 UTC 날짜 기준 5명의 성장형 시스템 캐릭터를 결정적으로 생성한다. 하급~상급 스킬을 보유할 수 있고 장비는 없으며, 24시간 무입찰이면 다음 일일 풀로 교체된다.
7. 낙찰 완료 시 방출자 우편함에 `"캐릭터명"가 "낙찰자 탐험대명" 탐험대로 이적했습니다.` 알림을 넣는다. 우편은 읽음 상태와 30일 만료를 가진다.
8. 전역 market state는 Published 환경에서 CAS로 갱신하고 Maker에서는 메모리 fallback을 사용한다. 플레이어 저장과 전역 저장 사이에는 reserve→로컬 저장→activate saga, 환불·획득·우편 outbox를 사용한다.

구현 결과:

- ✅ 원정대 운영실의 이적시장·우편함 메뉴와 독립 화면
- ✅ 시설·직업 화면의 방출 견적·확인 단계(은퇴 흐름 유지)
- ✅ 유저 방출 7일, 첫 입찰 후 24시간, 일일 생성 24시간
- ✅ escrow·상위 입찰 환불·소유권 인계·seller mail
- ✅ UI 계약 17→19화면, RPC rate limit, 서버 권위 probe
- ✅ Maker `M2-MARKET CORE_OK`, `M2-PH11 NAV_OK screens=19`, 실제 empty mailbox·release quote 검증

세부 구현 기록은 `Docs/DungeonExplorers-M2-Phase16-TransferMarket.md`를 따른다.

## 8. UI는 기능과 함께 구현한다

기존 17개 UI는 Phase 11에서 제품 수준으로 통합했고, Phase 16의 이적시장·우편함을 더해 전체 화면 계약은 19개다. 각 도메인 Phase에서 최소 기능 UI를 함께 구현한다.

| 구현 시점 | 먼저 붙일 화면 |
|---|---|
| Phase 4 | 캐릭터 목록/상세, 성장방침, 장비 |
| Phase 6 | 복합 정산, 레벨업, 결과 리포트 |
| Phase 7 | 던전 선택, 수동 노드맵, 조우, boss/replay |
| Phase 8 | 자동 탐험 파견, 대기, 완료 |
| Phase 9 | 스카우트, 치료소, 교관/승급 |
| Phase 11 | 공통 Navigation, 전체 상태, responsive/accessibility 통합 |
| Phase 13~14 | 연맹, 리그, 거점, 상점 후순위 UI |
| Phase 16 | 이적시장, 우편함, 방출 확인 UI |

## 9. 데이터·콘텐츠 제작 원칙

1. schema와 handler를 먼저 만든다.
2. 대표 행 1개로 runtime을 검증한다.
3. 등급별 대표 행으로 밸런스 곡선을 검증한다.
4. 전체 마스터 데이터를 입력한다.
5. ID/Locale/RUID/action/reference를 자동 검증한다.
6. bulk content를 넣은 뒤에도 기존 golden case를 유지한다.

하드코딩은 회귀 probe와 M1 compatibility에만 제한하고, 조정 가능한 수치와 콘텐츠 목록은 UserDataSet을 원본으로 한다.

## 10. 공통 MSW 구현 매핑

| 시스템 | MSW 구현 |
|---|---|
| Player 영구 도메인 | Player Entity `@Component` + UserDataStorage |
| 전역 pure 계산 | ServerOnly `@Logic` |
| 사용자별 Run | Player Entity Component 또는 `ProfileCode + runId` registry |
| 정적 마스터 | UserDataSet + CSV |
| 문구 | LocaleDataSet + ClientOnly LocalizationService |
| UI | UIBuilder `.ui` + ClientOnly UI Logic |
| 월드 model/map | ModelBuilder/MapBuilder |
| 저장 | load/cache/dirty/generation/CAS/Wait logout |
| 통신 | Player Bridge Server/Client RPC |
| replay | bounded server event + ClientOnly ReplayDirector |
| 장기 작업 | UTC deadline + lazy query/claim |
| ranking | SortableDataStorage 또는 검토된 Ranking package |
| 순간 Room 상태 | RoomSharedMemory/WorldInstanceSharedMemory; durable 원본 금지 |

## 11. 모든 Phase의 공통 검증 루프

구현 항목은 아래 순서로 상태를 바꾼다.

1. 파일 작성 직후 🟡 구현됨(미검증)
2. Maker가 play 중이면 stop
3. `maker_refresh_workspace`
4. build log 확인과 오류 수정
5. `maker_play`
6. positive runtime log로 lifecycle, ownership, state, version, storage, 결과 확인
7. 필요한 경우에만 keyboard/mouse/script 입력
8. `maker_stop`
9. 자동으로 확인 가능한 항목만 ✅ 검증됨
10. Phase 완료 시 `Archive/As-built.md`를 실제 파일/결정/gotcha 기준으로 갱신

추가 검증:

- DataStorage, 다중 사용자, 시즌/랭킹은 Private Release가 필수다.
- UI 감각, 모바일 터치, 접근성은 제작자 수동 확인이 필수다.
- structured file은 Builder validate/lint/preview도 통과해야 한다.
- pure simulation은 Maker play만이 아니라 동일 seed golden/batch regression을 유지한다.

## 12. 단계별 출시 지점

| 지점 | 포함 Phase | 의미 |
|---|---|---|
| Solo Alpha | 2~7 | 수동 하급 숲을 NPC 8팀으로 완주 가능 |
| Solo Beta | 8~11 | 자동 탐험, 전체 성장/작업, 초기 콘텐츠, 기존 17화면 완성 |
| Async Beta | 12 | 실제 유저 snapshot 경쟁 가능 |
| Social/Endgame RC | 13~14 | 연맹, 대항전, 리그, 주간 변이, BM 포함 |
| Launch Candidate | 15 | Release 보안·성능·복구·운영 승인 |
| Market Beta | 16 | 방출·경매·우편·일일 생성 캐릭터 운영 검증 |

## 13. 다음 구현 세션의 시작점

Phase 16 로컬 구현과 Maker 단일 계정 검증은 완료했다. 다음 검증 우선순위는 **Published/Private Release의 실제 다중 계정 입찰 경쟁, 24시간 마감, 재접속 entitlement 수령, 방출자 우편 도착**이다.

## 14. 변경 이력

| 날짜 | 유형 | 변경 | 이유 | 영향 |
| 2026-07-13 | Add | Phase 16 이적시장·우편함·방출/은퇴 분기 추가 | 성장 캐릭터 순환과 유저 간 직접 자본 이전 차단 | 전체 UI 계약 19화면, 전역 CAS·saga·entitlement 검증 추가 |
| 2026-07-13 | Modify/Add | Phase 7 지도를 부록 15 방사형 구조로 맞추고 4종 미니게임, 자원 채집 중 함정, 이벤트 팝업 연출을 추가 | 노드 간선 오인과 노드 도착 후 표현 부족을 해소 | 기존 Phase 7 UI/노드 처리 항목을 재검증하며 새 항목은 구현 전 ⬜로 추가 |
|---|---|---|---|---|
| 2026-07-11 | 신규 | M1 이후 Phase 2~15 전체 구현 순서 작성 | TDD의 Post-M1 backlog를 실제 의존성/검증 게이트로 분해 | 다음 세션은 Phase 2 durability 마감부터 시작 |
| 2026-07-11 | 결정 | 공식 package 4종 README 평가 | 기존 5-key·다중 캐릭터·결정적 PRNG 계약과 충돌 확인 | 자동 설치하지 않고 필요한 개념만 독립 구현 |
| 2026-07-12 | 제거 | 조건부 native live 직접 조작 전투 Phase 삭제 | 현재 게임은 노드 선택 + ServerOnly headless 판정 + Client replay를 최종 전투 구조로 사용 | 연맹/엔드게임/출시를 Phase 13/14/15로 재번호화 |
