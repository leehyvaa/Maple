# DungeonExplorers — As-built log

> 세계의 실제 구현 상태를 세션 간 전달하기 위한 기록입니다. 원본 코드는 각 경로의 파일을 기준으로 합니다.

## Current state (by system)

| System | Built | Where (key files) | Notes / gotchas |
|---|---|---|---|
| MSW Foundation | CoreVersion 26.5.0.0, map01 MapleTile(0) 확인 | `Environment/config`(read-only), `map/map01.map` | 공식 `101000000 Ellinia` import, Gravity 1, Static Map, 208 entities, 359 footholds |
| M1 static data | UserDataSet 5종 + LocaleDataSet | `RootDesk/MyDesk/Data/M1/` | 3 characters, 3 nodes, 2 edges, 1 monster, 1 reward. ServerOnly validator가 참조와 숫자 변환 검증 |
| M1 monster resource | MSW classic Slime resource pack | `M1MonsterData.csv` | pack `mob/0210100.img`; stand/move/hit/die animationclip RUID 저장 |
| Foundation catalog | stable DataStorage key catalog + static validator | `RootDesk/MyDesk/Foundation/M1FoundationCatalogLogic.mlua` | Keys: PlayerCore, Characters, Squads, ActiveRun, Resources |
| Player ownership | Player Entity별 ProfileCode + probe runId scope | `RootDesk/MyDesk/Foundation/M1PlayerFoundationComponent.mlua` | ProfileCode 원문은 Client/log에 노출하지 않음. 공유 map-root 상태 없음 |
| Player bootstrap | UserEnter/Leave에서 domain Component 부착·성공 load만 flush | `RootDesk/MyDesk/Foundation/M1PlayerBootstrapLogic.mlua` | 저장소 선택은 UserId, 소유권은 ProfileCode |
| Player Bridge | 5 RPC + targeted Client result | `RootDesk/MyDesk/Player/GameRequestBridgeComponent.mlua` | sender/load/allow-list/owner/state/version/clientActionId guard |
| Phase 1 persistence | 5-key load/bootstrap/checkpoint | `RootDesk/MyDesk/Player/PlayerDBManagerComponent.mlua` | one BatchGet; no save before successful load |
| Phase 1 run/combat/replay | Player-owned 3-node Run + ServerOnly 20Hz + visible Client replay | `PlayerRunStateComponent.mlua`, `M1HeadlessCombatLogic.mlua`, `M1VisualReplayDirectorLogic.mlua` | schema v2/256 cue cap; melee rush, ranged kiting, delayed projectile damage; ClientOnly animation/projectile/death |
| Phase 1 UI | Home/Squad/Node/Result + Node 내부 replay stage | `ui/M1GameUI.ui`, `M1MVPUILogic.mlua`, `tools/msw/build_m1_ui.cjs` | UIBuilder 110 entities; real Ellinia world visible in combat, opaque panels, foot-tracked HP, 2 projectile sprites |
| Localization / display settings | 중앙 LocaleData 기반 한국어·영어, 정적 UI 607개와 동적 화면 12개 즉시 갱신 | `LocaleData.csv`, `ContentLocaleKeys.csv`, `LocalizedUIBindingData.csv`, `PresentationCopyCatalogLogic.mlua`, `ClientDisplaySettingsLogic.mlua` | UI는 locale key만 참조한다. 언어 추가는 LanguageOptionData 등록과 LocaleData 열 추가로 확장하며 `audit_localization.cjs`가 누락·원문 불일치를 차단한다. |

## Log
### 2026-07-11 — M1 Phase 0 complete

- World ID `ce68c2b7c6484eaa9b7651ffbf40fccb`, active map `map01` edit mode에서 시작했다.
- Maker refresh 후 새 `.mlua`의 `.codeblock`이 자동 생성됐다.
- Build error 0. 사용자 Logic/Component 교차 참조에 대한 LIA-1113/1115 Info 2건만 남았고 runtime 정상 동작으로 확인했다.
- Positive runtime evidence: `DATASET_OK`, `STORAGE_KEYS_OK`, `OWNER_READY`, `PLAYER_COMPONENTS_READY`, `LOCALE_OK`, `BRIDGE_AUTH_OK`, targeted `CLIENT_RESULT LOAD_NOT_READY`.
- Phase 1은 실제 UserId DataStorage load/bootstrap, Start→Monster→Exit, 20Hz headless combat, replay, claim, 4 UI를 구현해야 한다.


### 2026-07-11 — M1 Phase 1 technical vertical slice verified

- 공식 API 계약에 맞춰 UserDataStorage 선택자는 `PlayerComponent.UserId`로 정정했다. `ProfileCode`는 `ownerProfileCode + runId` 도메인 소유권 검증에만 사용한다.
- Player Entity에 `PlayerDBManagerComponent`, 5개 domain cache Component, 5개 RPC Bridge를 부착했다. 최초 계정은 고정 캐릭터 3명·소대 1개·5 key를 원자적으로 bootstrap하고, 다음 세션에서 한 번의 `BatchGetAndWait`로 재로드한다.
- `ActiveRun`은 Player Entity의 `PlayerRunStateComponent`가 소유한다. N01→N02→N03만 허용하고 sender, owner, state, expectedVersion, clientActionId를 mutation 전에 검사한다.
- ServerOnly 전투는 18.0 unit, 20Hz(`stepMs=50`), 최대 1800 tick, custom integer PRNG, fixed unit order로 구현했다. 동일 seed 회귀 서명은 `PARTY:135:16:3:0:44`로 두 번 일치했다.
- compact cue는 spawn/move/attack/damage/death/end만 포함하며 최대 256개다. 검증 전투는 44 cue였고 ClientOnly replay가 tick 135에서 완료됐다. pause, 0.5x/1x/2x, skip은 표시 cursor만 조작한다.
- UIBuilder로 `ui/M1GameUI.ui` 57 entity를 생성했다. style-3-wood RUID, MSW 검색 캐릭터/숲 리소스, 기존 슬라임 RUID를 사용했고 `ui_lint` clean을 확인했다.
- Maker mouse 입력으로 Home→Squad→Node(N01/N02/N03)→Result→Home 실제 버튼 흐름을 통과했다. loading/content/error/submitting 상태와 Player Bridge 연결을 확인했다.
- claim은 `settlementId = claim:{runId}` AppliedOps marker로 gold 100을 한 번 적용하고 5-key 체크포인트 저장한다. 동일 Run 재claim은 `CLAIM_DUPLICATE_OK` no-op였고, 재접속 후 gold 200/ActiveRun version 8이 복구됐다.
- 최종 Maker 상태: World `ce68c2b7c6484eaa9b7651ffbf40fccb`, map01, build Error 0, runtime Error 0, stop 후 edit mode.
- 화면 가독성, 캐릭터 초상 선택, replay 체감 속도와 손맛은 제작자 직접 확인 전까지 🟡다.
- 최종 clean restart에서 13개 runtime log가 모두 Info였고, 합성 아바타 Body/Face와 UseCustomEquipOnly를 재확인한 뒤 map01 edit mode로 정상 복귀했다.
### M1 제작자 플레이테스트 피드백 반영

- `map01`의 기본 전시용 `ChaseMonsterTemplate`·`MoveMonsterTemplate`·`StaticMonsterTemplate`을 MapBuilder로 제거했다.
- 전투 중 기존 맵과 파란 패널이 겹치지 않도록 BattlePanel을 fullscreen stretch 자연 무대로 교체했다. 공식 MSW 엘리니아 수관 배경 `22f1f95ae4f04565a8d11498320dc8c9`를 1920×1080으로 채우고, 공식 풀·흙 foothold `3fc86edffacf432a85746e8d5c920e1d` 6장을 발밑 기준선에 반복 배치한다. 초록 사각형 바닥과 시각 collider는 제거했다.
- Guardian·Scout·Mage·Slime의 UI pivot을 bottom-center로 통일하고 replay 이동의 발밑 기준선을 `BattleGroundY=-290`으로 고정했다. 체력바는 각 유닛 좌표의 38px 아래를 추적하며, 이동 시 `walk1`/slime move, 공격 시 목표 방향 FlipX와 24px lunge를 재생한다. 피격은 alert/slime hit만 0.12초 보여주고 위치 knockback·state stagger는 적용하지 않으며, 이미 시작한 몬스터 공격 애니메이션을 우선 보존한다.
- Server move cue는 1Hz에서 5Hz(`tick % 4`)로 늘리고 Client UI는 `_UtilLogic.ElapsedSeconds` 기반 60Hz 보간을 수행한다. 검증 전투 결정성 서명은 cue 증가를 반영해 `PARTY:135:16:3:0:71`이다.
- UIBuilder 108 entities. Ellinia 배경은 `Simple` fullscreen, 중앙 MainWindow는 항상 비활성화했다. Home은 edge HUD, Squad 전신은 설명 하단으로 분리했다. lint warning은 의도적 좌측 캐릭터 카드 군집과 파티/몬스터 HP 비균등 간격 2건뿐이다.

### 2026-07-11 — M1 visual vertical slice verified

- 리온·로빈·루미는 `CostumeManagerComponent.UseCustomEquipOnly = true`로 기본 Body, Hair, Face, Coat/Pants 또는 Longcoat, Shoes, 역할별 Weapon을 조립한다. Home은 원형 Mask 아래 동일 avatar의 얼굴 부분을 crop하고 Squad는 전신을 표시한다.
- UI는 공식 MSW blue window RUID kit와 Maple font로 재구성했다. top-level 화면은 Home/Squad/Node/Result 4개를 유지하고, Node 안에 route/replay panel을 전환한다.
- 전투 표현은 공용 full-body avatar 3개를 Squad와 replay가 재사용한다. 별도 월드 actor를 spawn하지 않으며 공용 skill effect Entity 1개만 검격·화살·마법 RUID로 교체한다.
- ServerOnly 44 cue/tick 135 결과를 Client가 move, 역할별 `swingO1`/`shoot1`/`swingO2`, 주기적 skill VFX, damage, HP width, hit, death로 재생했다. role attack count는 4/4/4, 슬라임 HP width 0과 death 적용을 확인했다.
- Maker 실제 입력으로 Home→Squad→Node→Replay→Result→Claim→Home을 통과했다. claim 후 Maker 계정 gold는 300이며 동일 Run 재claim은 `CLAIM_DUPLICATE_OK` no-op였다.
- negative guard는 임시 ActiveRun payload를 복원하는 방식으로 `NOT_OWNER`, `VERSION_CONFLICT`, version unchanged, restored=true를 확인했고 Bridge의 N99는 `NODE_NOT_ALLOWED`였다.
- build Error 0, UI lint clean. 기존 `M1GameUILogic`과 `M1ReplayDirectorLogic`은 Maker-managed codeblock 쌍을 보존하는 빈 compatibility shim이다.
### 2026-07-11 — M1 first-run/combat/lobby regression fix

- 최초 `gold == 0` Load에서 자동 진단 프로브가 `SetSquad → StartRun → N02 → N03`를 호출하던 코드를 production Load 경로에서 제거했다. 합성 신규 snapshot 검증은 `sequenceDelta=1 operation=Load autoProbe=false currentRunId=`였다.
- 전투 피격 로그는 `stagger=false knockback=0`, 공격 중 피격은 `animation=preserved`; `MONSTER_ATTACK_PRIORITY state=ATTACK staggerRemoved=true`를 확인했다.
- 이동 검증은 `MOTION_INTERPOLATION rate=60Hz sample=5Hz`, 최종 무대는 `mainWindow=false backdrop=true bgType=Simple`이었다.
- Home 최종 runtime 좌표는 header -330, card -650/-235, start 610, gold -340, 첫 ground -750이며 PC 예약 코너/캔버스 overflow 경고를 제거했다. Squad는 `avatarTop=10 < descBottom=24`로 텍스트 겹침이 없다.


### 2026-07-11 — M1 Ellinia combat presentation regression verified

- `map01`을 공식 MapleStory map `101000000 Ellinia`로 import했다. MapBuilder 결과는 MapleTile(0), Gravity 1, 208 entities, 359 footholds이며 전투 UI의 합성 backdrop/가짜 ground는 비활성화했다.
- UIBuilder는 110 entities, validation error 0이다. Header/Card/Route·Reward alpha를 0.97/0.94/0.95로 올리고 Home·Squad 텍스트와 NodeStatus 영역을 분리했다.
- ServerOnly `m1-20hz-v2`는 melee rush, ranged preferred range retreat, delayed projectile landing을 판정하고 animation API를 호출하지 않는다. 회귀 결과 `PARTY:133:15:3:0:77`, arrow 4, magic 4, Scout retreat 3이었다.
- ClientOnly replay는 동일 Y=-210에서 60Hz 보간, 목표 방향 FlipX, `walk1`, arrow/magic projectile, 피격 애니메이션을 재생한다. HP offset은 avatar 145, slime 72이며 death clip은 Onetime 뒤 본체와 HP를 숨긴다.
- Maker에서 Home, Squad, Route, paused Battle, death-hidden Battle, Result를 촬영했다. Build/runtime Error는 모두 0이고 `SERVER_HEADLESS`, `CLIENT_PRESENTATION`, `PROJECTILE_LOCAL`, `DEATH_ONCE_HIDE`, `DEATH_STATE hidden=true hpHidden=true`를 확인했다.

## M2 Phase 2 durability — 2026-07-11

- `PlayerDBManagerComponent`는 저장 시작 시 `DataGeneration`을 snapshot하고, yield 뒤에는 해당 generation까지만 `SavedGeneration`으로 확정한다. 저장 중 mutation은 dirty로 남는다.
- 5-key `TransactSetAndWait`는 반환 `successKeys` 전부를 확인한다. error 또는 누락 key면 `SavedGeneration`을 전진시키지 않는다.
- Maker 실제 계측: total 2126 bytes (`PlayerCore:82`, `Characters:530`, `Squads:239`, `ActiveRun:551`, `Resources:724`), successKeys 5, generation 1, dirty false.
- pure regression은 full success 허용, partial success 거절, error 거절, dirty generation 보존을 확인했다 (`M2-PH2 DURABILITY_PROBE_OK`).
- 공식 문서 기준 Maker와 Release DataStorage는 분리된다. 실제 두 계정/Private Release/Credit 수치는 Release 환경에서 별도 검증해야 한다.
- `Global/WorldConfig.config`의 `PlayerEntityAuthorityCheck`는 현재 `false`다. `Global`은 로컬 워크스페이스에서 읽기 전용이므로 사용자가 Maker의 Edit → WorldConfig에서 직접 활성화해야 한다.
- 검증 screenshot: `Archive/Verification/M2-2026-07-11/Phase2/01-Phase2-Home.png`. 로컬 이미지 뷰어는 Windows ACL 오류로 픽셀 검사를 수행하지 못했다.
## M2 Phase 3 foundation — 2026-07-11

- 공식 README를 기준으로 PlayerData, Inventory, Resource, DropTableResolver package를 평가했다. 기존 5-key manager, 다중 캐릭터 binding, operation ID saga, deterministic integer PRNG 계약과 충돌해 자동 설치하지 않았다.
- `M2CoreSchemaLogic`에 8-key catalog, integer/boolean/enum/ID/reference validator, 순차 migration harness, stable sort, Park-Miller/Schrage integer PRNG를 구현했다. 후보 3-key는 Phase 2 gate 전까지 실제 DataStorage에 연결하지 않는다.
- `M2PureTestLogic` golden은 migration 1→2→3, 손상 참조 차단, sort `ACB`, RNG `10:89:40`, final state `1647179239`를 확인했다.
- Maker build/runtime Error 0, `M2-PH3 PURE_TESTS_OK`, future schema version 거절을 확인했다.
- 현재 5-key payload 합계 2,126 bytes. planned domain은 key별 4,000-byte/1-Credit 구간을 우선 목표로 한다.
- screenshot: `Archive/Verification/M2-2026-07-11/Phase3/01-Phase3-Foundation.png`.
## M2 Phase 3 persistence integration — 2026-07-11

- `PlayerEntityAuthorityCheck=true`를 확인했다. ServiceAuthorityCheck/RestrictedPlayerEntitySync는 false이며 별도 보안 Phase 전까지 임의 변경하지 않았다.
- stable key를 5개에서 8개로 확장했다: `Inventory`, `PendingJobs`, `RunHistory`.
- 기존 5-key가 모두 존재할 때만 누락 expansion key를 `TransactSetAndWait`로 원자 보강한다. legacy key가 하나라도 누락되면 load/save gate를 닫는다.
- Maker 계정을 5→8 key로 migration했고 재접속에서 `migratedKeys=0` 복구를 확인했다.
- 8-key save: 2,514 bytes, successKeys 8, dirty false. 신규 key 크기: Inventory 182, PendingJobs 125, RunHistory 81 bytes.
- MSW `JSONEncode`는 빈 `{}`의 배열/객체 타입을 판별하지 못하므로 빈 collection은 `schemaVersion` marker가 있는 object로 저장한다.
- build/runtime Error 0. screenshot: `Archive/Verification/M2-2026-07-11/Phase3/02-Phase3-8Key-Migration.png`.
## M2 Phase 4 character/inventory/resource domain — 2026-07-11

- Characters/Resources/Inventory를 schema v2로 migration하고 8-key 저장에 통합했다.
- 장비 3슬롯, binding, 버전·operation ID, Run lock, 소대 eligibility, 수동 탐험 보상 충전 4/4 및 UTC 6시간 lazy recharge를 ServerOnly로 검증했다. 2026-07-17 기획 변경으로 자동 탐험은 충전을 소비·환불·검증하지 않고 소대 슬롯과 실시간 대기만 적용한다.
- Run 시작 시 장비 보너스를 포함한 Combatant snapshot을 고정한다. 장착 전후 power +3, Run snapshot power 45를 확인했다.
- style-3 wood 기반 43-entity 관리 UI를 UIBuilder로 생성했다. 캐릭터 전체상·상세, 장비, 성장방침 탭과 Client→Server RPC를 연결했다.
- UI에서 `starter-weapon` 장착과 `BALANCED→OFFENSE` 변경을 수행하고 재접속 후 모두 복원됨을 확인했다.
- 8-key save 4,999 bytes, migration 0, Maker build Error/Warning 0.
- 검증 화면: `Archive/Verification/M2-2026-07-11/Phase4/01`~`06-Phase4-*.png`.
- 최종 아트·문구·가독성은 제작자 시각 QA 대상으로 남긴다. 서버 응답 이전 preview 수치는 확정 상태로 취급하지 않는다.

## M2 Phase 5 common headless combat — 2026-07-11

- `CombatFormulaLogic`과 `M2HeadlessCombatLogic`을 `RootDesk/MyDesk/Combat/Phase5/`에 추가했다.
- 20Hz integer fixed-step, 7-state transition, 6 target rule, 9 explicit effect, 5 status, shield/projectile/다중 적/일반·보스 budget을 구현했다.
- 영구 characterId와 전투 세션 ID C01~C03을 분리해 실제 snapshot과 Client replay 표현 계약을 안정화했다.
- M1 replay director는 하위 호환을 유지하며 M2 대문자 cue, 512 cap, positions dictionary를 처리한다.
- 실제 Run RPC에서 m2-headless-20hz-v1, PARTY, 150 tick, 376 cues를 확인했다.
- Client pause/speed/skip 전후 서버 Run version/state/node가 변하지 않았다.
- `PlayerEntityAuthorityCheck=true`를 Global read-only 설정에서 확인했다.
- Maker build Error/Warning 0, 최종 replay runtime Error 0, claim 8-key save 성공.
- screenshot: `Archive/Verification/M2-2026-07-11/Phase5/01-Phase5-M2-Replay-Complete.png`.
## M2 Phase 6 settlement — 2026-07-11

- 공식 DropTableResolver의 float epsilon/load-order 계약은 fixed integer Run RNG와 맞지 않아 설치하지 않고 ServerOnly adapter를 구현했다.
- Mail package는 실제 overflow UX가 확정되는 Phase 11에서 재평가한다. 현재 overflow는 mutation 전 BLOCKED_INVENTORY다.
- retention→inventory→resources→XP→offer→injury→history→complete 8단계 정산을 ActiveRun에 저장한다.
- domain별 operation ID로 Inventory/Resources/Characters/RunHistory를 중복 없이 갱신한다.
- 실제 claim에서 gold +100, material +1 stack, 3인 EXP +45, history +1을 확인했고 duplicate claim은 no-op였다.
- report는 서버 messageKey/value fact만 저장하고 Client projector가 LocaleDataSet으로 한국어 문장을 만든다.
- 기존 ResultScreen을 정산 요약으로 재사용하고 다음 입력은 소대 재편성 화면으로 이어진다.
- reconnect에서 CLAIMED/COMPLETE와 report가 복원됐다. Build/runtime Error 0.
- screenshots: `Archive/Verification/M2-2026-07-11/Phase6/01-Phase6-Settlement-Report.png`, `02-Phase6-Return-To-Squad.png`.
## M2 Phase 7 manual dungeon core — 2026-07-11

- M2DungeonNode/Edge/Encounter DataSet과 validator를 추가했다: 21/44/9, start 8, boss distance 9.
- M2ManualDungeonLogic은 player 1 + server NPC 7 party를 Run 내부 stable partyId로 분리한다.
- 13 command, node handler, supply/mobility/knowledge/trace/detection, closure/collapse, encounter/alliance를 구현했다.
- port/emergency/retire/boss/timeout terminal과 bounded command trace를 Maker에서 검증했다.
- 수동 지도 UI와 Player-owned ActiveRun RPC를 통합했다. 저장 가능한 manual state, 21노드 지도, 3개 이동 선택, 정찰/휴식/비상 탈출, replay/settlement 라우팅을 제공한다.
- Maker에서 `SCOUT_NODE`와 `MOVE_PARTY(N02)`를 실행해 version 81→82→83, turn 0→1→2, knowledge 0→8, node N01→N02를 확인했다. Build/runtime Error 0.
- screenshots: `Archive/Verification/M2-2026-07-12/Phase7/01-Phase7-21Node-Manual-Map.png`, `02-Phase7-Manual-RPC-N02.png`.
## M2 Phase 8 automatic exploration — 2026-07-12

- 4 directive AI, forced/score/Dijkstra/stable tie-break, 128 trace cap을 구현했다.
- PendingJobs에 UTC deadline과 DISPATCHED→CLAIMABLE→SIMULATING→SETTLEMENT를 저장한다.
- 재접속 lazy READY, claim-only simulation, Phase 6 settlement, 3-state UI를 Maker에서 검증했다.

## M2 Phase 9~15 structural systems — 2026-07-12

- Phase 9 lifecycle job 6종, facility Lv10, growth/instructor/retire 구조를 결정론 probe로 검증했다.
- Phase 10 UserDataSet: skills 56, equipment 52, monsters 32, events 18/choices 22, locale keys 180.
- Phase 11 17-screen navigation/state shell과 자연스러운 Squad→Dungeon→Settlement→Squad 경로를 추가했다.
- Phase 12 public snapshot pool, expiry/privacy/stale guard, 4-user+3-NPC match 구조를 검증했다.
- Phase 13 alliance attendance/mission/shop/war partial recovery, Phase 14 season/reset/cosmetic fairness를 검증했다.
- Phase 15 static audit와 release/recovery runbook을 추가했다. 기존 MonsterAttack 반복 timer leak도 수정했다.
- final Maker refresh/build/play/stop: Build/runtime Error 0, MemoryLeak 0.
- visual evidence: `Archive/Verification/M2-2026-07-12/Phase11/01-Phase11-Product-Navigation.png`.
## M2 Phase 9 GDD reconciliation checkpoint — 2026-07-12

- 축약 lifecycle 규칙을 GDD 수치 기반 schema v2로 교체했다.
- 스카우트 건물 Lv1~10의 슬롯 1/2/3, 6/5/4시간, 60~90 잠재력 가중 분포와 초기 어빌 분포를 구현했다.
- Resources를 schema v3 복합 지갑으로 마이그레이션하고 초기 성장 재화 300, 스카우트권 2, 경상 치료제 1을 지급한다.
- 치료소 레벨별 45분/6시간 보정, 복합 재화 비용, 80% 취소 환불을 구현했다.
- 승급 Lv10/최대 3회 조건, 1차 즉시, 2차 24시간, 3차 72시간, 복합 재화, 90% 취소 환불, 잠재력 구간 상승을 구현했다.
- 은퇴 교관의 성향/등급 산출, 단일 배정/해제, 작업 claim idempotency를 Player Entity RPC와 연결했다.
- Phase 9 UI를 UIBuilder로 재작성해 시설, 재화, 캐릭터 선택, 스카우트, 경/중상 치료, 승급, 은퇴, claim/cancel, 교관 배정을 실제 payload와 연결했다.
- UI lint는 warning 0이며 모든 버튼은 88px 이상 터치 영역이다.
- Maker build Error 0, runtime Error 0, M2-PH9 LIFECYCLE_OK, M2-PH9 UI_OPEN_OK를 확인했다.
- 후속이던 커스텀 성장방침 편집, 일반/전승 스킬 판정, 교관 보너스, 은퇴 전승 원본 선택 UI까지 2026-07-12 최종 통합에서 완료했다.
## M2 Phase 9 skill-choice completion checkpoint — 2026-07-12

- Full skill bars now enter a server-owned SKILL_CHOICE state instead of deadlocking settlement.
- ResolveSkillChoice validates the candidate and slot, replaces one slot, converts the replaced and unselected skills to fragments, and is idempotent.
- M2SkillChoiceUI is an exclusive opaque modal built through UIBuilder with 88px touch targets and clean lint.
- Maker evidence: build Error 0, runtime Error 0, M2-PH9 SKILL_CHOICE_OK, M2-PH9 SKILL_UI_OPEN_OK.
- Visual evidence: Archive/Verification/UI-UX-Review/phase9-skill-choice-20260712.png.
## M2 GDD implementation completion and visual QA — 2026-07-12

- Phase 9 커스텀 성장방침 편집과 은퇴 전승 원본 선택을 실제 Player payload/RPC에 연결했다.
- Phase 10은 Locale 180, visual mapping 143, avatar 3, balance target 17, monetization policy 5를 포함해 런타임 validator를 통과했다.
- Phase 11은 17화면/6상태, 전역 독점 coordinator, 최근 20건 report browser를 완성했다.
- 보고서 본문 82px에 다중 행이 겹치던 결함을 전용 250px 레이아웃으로 수정하고 Maker 재촬영으로 확인했다.
- Phase 13 연맹과 Phase 14 시즌은 공유 저장소 CAS, Player Entity RPC, 실제 사용자 UI, partial retry/idempotency probe까지 연결했다.
- 최종 Maker build Error 0, runtime Error 0. `M2-PH9 LIFECYCLE_OK`, `M2-PH10 CONTENT_OK`, `M2-PH11 NAV_OK`, `M2-PH13 ALLIANCE_OK`, `M2-PH14 SEASON_OK`, `M2-PH15 AUDIT_OK`를 확인했다.
- 실화면 증거: `Archive/QA/phase16_home_20260712.png`, `phase16_management_growth_20260712.png`, `phase16_retirement_20260712.png`, `phase16_alliance_20260712.png`, `phase16_champions_20260712.png`, `phase16_report_fixed_20260712.png`.
- 공식 GDD의 마지막 단계는 Phase 15다. 사용자 요청의 Phase 16은 이 최종 통합/시각 QA 호칭으로 기록한다.
- 외부 잔여 게이트는 실제 Private Release 다중 계정, 실제 모바일 기기 QA, World Item 가격/지급량 결정과 발행이다.
- 30분 soak는 `M2-SOAK PASS minutes=30 heartbeats=32 payloadOk=true timerCleanup=true`, runtime Error 0으로 통과했다.
- 실제 UI RPC 회귀에서 빈 ranking {}가 LuaTableToJsonType.UnknownType로 실패하는 GetSeason 결함을 발견했다. 빈 ranking을 전송에서 생략하고 UTC Int64를 문자열 snapshot으로 정규화해 GetSeason ok=true, runtime Error 0으로 재검증했다.

### 2026-07-12 — Run lock/resume/manual settlement regression hardened

- ActiveRun을 캐릭터 runLockId의 canonical source로 고정했다. 로드 시 ACTIVE_WAITING_INPUT/FINISHED_UNCLAIMED는 현재 runId와 memberIds로 잠금을 복원하고, NONE/CLAIMED 및 고아 잠금은 제거한 뒤 8-key 저장으로 즉시 영속화한다.
- Home의 원정 버튼은 저장 상태에 따라 원정 계속하기/정산 계속하기로 바뀌며, 진행 중 Run에서는 소대 재편성 RPC를 보내지 않고 기존 Run을 복원한다.
- M1과 수동 원정의 replay owner를 분리했다. 수동 전투 리플레이 종료 시 N03으로 잘못 진행하지 않고 수동 탐험 화면으로 돌아간다.
- 수동 원정의 EMERGENCY_ESCAPE는 stopReason뿐 아니라 canonical run.state == FINISHED_UNCLAIMED로 정산 진입을 판정하며, 새 정산마다 SettlementShown과 버튼 상태를 초기화한다.
- MSW의 빈 table 직렬화 제약에 맞춰 Lifecycle의 빈 cost/refund 맵은 schemaVersion marker object로 저장하고 자원 루프가 marker를 무시한다. 무보상 정산의 빈 cargo item 목록도 marker object를 사용한다.
- Maker 회귀: Lifecycle 4회 진입/3회 이탈, 수동 N01→N02 전투 replay→수동 화면 복귀, 긴급 귀환→정산→재편성, 정상 3-node Run, 고아 잠금 저장→재접속 자동 복구를 통과했다. 최종 ActiveRun=CLAIMED, 세 캐릭터 lock empty, build Error 0, runtime Error 0, CHARACTER_RUN_LOCKED 재발 0이었다.
- QA screenshots: Archive/QA/manual-replay-after-lock-fix.png, Archive/QA/final-settlement-lock-regression.png.
### 2026-07-12 — Official guide implementation audit

- `MapleStoryWorldsOfficialDocs`와 `MapleStoryWorldsOfficialRef`를 현재 저장, RPC, combat, avatar, UI, timer, package 적용 상태와 대조했다.
- Effective DataStorage 가이드에 맞춰 필수 8-key load를 최대 3회 재시도하고 ResourceExhausted는 즉시 terminal 처리하며, 실패 시 published play kick, 5분 dirty autosave, UserLeave 저장, OnEndPlay timer cleanup을 적용했다.
- RateLimitService의 `tokenRefillPerSecond` 의미를 기준으로 Player bridge Server RPC 41개 전부를 등록했다.
- AvatarGUIRenderer의 part color API로 편성 초상화를 얼굴 중심으로 구성하고, TimerService 반환 ID 0 검사를 활성 반복 타이머에 추가했다.
- UIBuilder/lint 전수 검사로 PopupGroup 빈 ImageRUID 2건을 수정했다. 의도적 던전 분기 배치와 플랫폼 기본 UI 경고는 변경하지 않았다.
- Maker 검증: build Error 0, runtime Error 0, `LOAD_OK keys=8`, `RATE_LIMITS_READY functions=41`, autosave timer id 4. 운영 메뉴 반복 open/close 후 오류 0.
- 상세 근거와 유지/미도입 판단: `Docs/Operations/Official-Guide-Implementation-Audit-2026-07-12.md`.

### 2026-07-12 — DB hardcoding and dependency-direction completion

- 교관 등급/보너스/전승 확률, 잠재력 구간, 정산 보상, 초기 인벤토리, 전투 스킬·효과·조우·공식 계수를 8개 신규 UserDataSet으로 이전했다. 전투 효과는 CSV 셀 JSON 대신 부모/분기 기반 정규화 트리로 저장한다.
- `M2CharacterDomainLogic`을 추가해 Growth/Lifecycle 공통 정규화와 정책 조회를 하위 도메인으로 내렸다. 정적 사용자 스크립트 의존 그래프의 SCC는 0개다.
- M1 UI가 Manual UI 상태를 직접 읽던 형제 참조를 request context 계약으로 교체했다. M1/MANUAL/PROBE가 각자 context를 소유한다.
- 저장 구체 Component 8종은 `M2PersistenceDomainRegistryLogic`으로 격리하고, load/bootstrap은 `PlayerDBManagerComponent`, dirty/generation 및 flush 정책은 `PlayerSaveCoordinatorComponent`로 분리했다.
- 5분 flush는 dirty key `BatchSetAsync`, UserLeave는 dirty key `BatchSetAndWait`, 중요 전이는 8-key `TransactSetAndWait`를 사용한다. Maker server probe에서 단일 Resources 변경이 dirty key 1개만 만들고 동일 generation 응답만 clean 처리함을 확인했다.
- Bridge의 공유 엔드게임 use case는 `M2EndgameApplicationLogic`, Navigation의 기록 렌더링은 `M2RunHistoryPresenterLogic`, 전투 golden 입력은 `M2CombatGoldenFixtureLogic`으로 분리했다.
- 초기 DB load 경쟁은 `LOAD_NOT_READY` 제한 재시도로 보완했다. Maker 실동작에서 `RPC_OK operation=Load`, `CLIENT_RESULT ... OK`, `HOME_READY`를 확인했다.
- 전투 패널의 미사용 `Sky`/`Ground` 대형 sprite가 실제 엘리니아 맵 위에 흰 실루엣과 막대로 남던 원인을 UIBuilder snapshot으로 특정해 전투 진입 시 비활성화했다. 재촬영 `maker_play_20260712_111158_799.png`에서 대형 흰 오버레이가 제거됐다.
- 최종 검증: build Error 0, runtime Error/Warning 0, `MASTER_READY rules=24`, `CONTENT_OK`, `GOLDEN_OK`, `BUDGET_OK`, `GROWTH_OK`, `LIFECYCLE_OK`, `LOAD_OK keys=8`.

### 2026-07-21 — Energy currency + instant auto exploration

- Legacy `rewardCharge` (max 4 / 6h) migrated to `energy` (max 100, +1 / 6min, cost 10 per STANDARD expedition).
- Manual and auto starts spend energy; PRACTICE still skips. Maker-only refill keeps playtests unblocked.
- Auto no longer waits 60s: Start creates CLAIMABLE, Application chains ClaimAuto, client opens replay then settlement then `OPEN_DUNGEON_EXPEDITION`.
- Plan note: `Archive/DungeonExplorers-Energy-Auto-Revision.md`.
- 구조 개선 이력 — 3~4차는 `Archive/Architecture_Improvement_Plan_old.md`, 5차는 `Archive/Architecture_Improvement_Plan_5th_20260728.md`, 회차 검증은 `Docs/Operations/Private_Release_Verification.md`. 보관 목록은 `Archive/README.md`.

### 2026-07-30 — Central localization catalog and full display-copy migration

- `LocaleData`를 단일 번역 원본으로 고정하고 `ContentLocaleKeys`·`LocalizedUIBindingData`·`LanguageOptionData`가 각각 콘텐츠 키, 정적 UI 경로, 지원 언어를 선언하도록 구성했다.
- 정적 UI 607개와 동적 화면 12개를 locale 변경 이벤트에 연결하고, 던전·홈 장식·변형·함정·권리·이벤트·장비 52개·스킬 57개의 표시명을 키 기반 조회로 통일했다.
- `audit_localization.cjs`가 1,711개 키, 607/607 UI 바인딩, 6개 결정적 카탈로그 48행, 장비 52행, 명시 키 데이터셋과 한글 원문 일치를 검사하며 release gate에 포함된다.
- Maker build 378건은 전량 Info였다. Play에서 영어·한국어 각각 607개 적용/누락 0과 대표 콘텐츠·스킬·장비 번역을 확인했고, 최종 runtime Error/Warning 0 및 한국어 상태로 편집 모드에 복귀했다.
