# 부록 03. 네트워크와 Player Bridge 계약

> 기술 구현 최우선 계약: [부록 18](18_Technical_Design_Document.md)
> 이 문서는 현재 Client↔Server 요청 경계를 정의한다. API 이름의 존재만으로 기능 완료를 주장하지 않는다.

## 1. 통신 구조

```text
ClientOnly UI
→ Local Player의 GameRequestBridgeComponent 참조
→ GameRequestBridge*Logic의 @ExecSpace("Server") Request method
→ sender/Bridge·입력 제한·서버 rate limit·계정 큐
→ 보안 준비·load·도메인 소유권·version·멱등성 검증
→ ServerOnly domain mutation 또는 simulation
→ 대상 사용자 @ExecSpace("Client") result
→ Client cache와 UI 갱신
```

- UI Entity에 Server·ServerOnly·Sync mutation을 두지 않는다.
- 서버는 UI Entity를 참조하지 않는다.
- Client는 피해량, 보상, 가격, 완료 시각, seed, ProfileCode를 확정해 보내지 않는다.
- 가변 payload는 크기와 field allow-list를 검증한 JSON string으로 전달한다.
- 결과는 호출부 마지막 UserId로 소유 Client 한 명에게만 보낸다.

## 2. 공통 요청 규칙

| 값 | 용도 |
|---|---|
| requestId | 조회 응답 correlation |
| clientActionId | mutation 재시도 멱등 key |
| expectedVersion | Run·소대·인벤토리 등의 낡은 요청 차단 |
| characterId / squadId / runId / jobId | 서버 cache의 소유권과 allow-list 검증 |

같은 `clientActionId`와 같은 fingerprint의 요청은 기존 결과 의미를 반환한다. 같은 ID를 다른 operation에 재사용하면 거절한다.

클라이언트의 `GameRequestBridgeSupportLogic.MergeSnapshotStaticContent`는 정적 catalog 파싱 한 건과 부분 payload 병합 한 건을 bridge별 세션 메모리에 보관한다. 부분 payload·`CachedStaticContentJson` 원문이 모두 같을 때만 병합 JSON을 재사용하고, 화면에는 `UIPresentationBridgeSupportLogic.RememberSnapshot`·`DecodeObject`의 복사 경계를 통해 전달한다. 전체 catalog 수신·세션 시작/종료는 두 가공 캐시를 해제하고 `GameRequestBridgeComponent.InvalidateLoadSnapshot`은 병합 결과를 해제한다. `ApplyResult`의 응답 ID·도메인 스탬프·신선도 수용과 `RequestLoadCached(requireFresh=true)`의 서버 조회 계약은 유지한다. 중첩 `ClaimResult.snapshot`은 기존 재귀 병합 경로를 따른다.

### 화면별 조회 RPC (2026-09-08 통합 기준)

`GameRequestBridgeSessionLogic:RequestScreenData(bridge, scope, requestId)`는 실제 sender·소유 Bridge·입력 envelope를 검사하고 계정 FIFO와 read 인증을 거친다. 공용 입력 제한의 소유자는 `RequestPayloadCodecLogic`이며 Bridge의 검증 메서드는 호환 위임이다.

| scope | 응답 operation | 조회 범위 |
|---|---|---|
| `RESOURCE_HUD` | `GetResourceHud` | 갱신한 에너지·메소·지갑 |
| `ENGRAVING` | `GetEngravingData` | 메소·투영 인벤토리·skillRules |
| `DISPATCH_OVERVIEW` | `GetDispatchData` | 첫 소대의 대원 요약·편성·작업·던전·규칙 |
| `DISPATCH_MEMBERS` | `GetDispatchData` | 전체 대원 투영과 인벤토리·`combatDetails`를 포함한 선택 화면 데이터. 대원별 `practicalStats`·`derivedStats`와 전체 공통 `radarScaleMax`를 제공 |

`requestId`를 그대로 돌려주며 알 수 없는 scope는 처리하지 않는다. 부분 응답을 전체 `Load` snapshot으로 간주하지 않는다. 스카우트·시설은 별도 lifecycle 조회에서 `BuildScoutJson`/`BuildFacilityJson`을 사용한다. 공개 RPC를 새로 추가할 때는 `RequestRateLimitData`의 선언 Logic 매핑도 함께 갱신한다.

### 2.1 RPC 이름은 계약이다 — `RequestGetPriority2Features` 보존 기록

**서버 RPC 이름은 클래스 이름과 함께 바꾸지 않는다.** 이름 자체가 세 곳의 계약 키다.

P2-4에서 `GameRequestBridgePriority2Logic` → `GameRequestBridgeFeatureLogic`으로 클래스는 개명했으나
**RPC 이름 `RequestGetPriority2Features`는 의도적으로 보존했다.** 근거는 셋이다.

| 계약 | 위치 | 이름을 바꾸면 |
|---|---|---|
| rate limit 키 | `RootDesk/MyDesk/Data/Catalogs/RequestRateLimitData.csv:100` | 행 키가 어긋나 `RATE_LIMIT_MISSING` + `RATE_LIMIT_ORPHAN` |
| 런타임 정책 매핑 | `RequestRateLimitData.csv`의 `logicName` → `PersistenceRuntimePolicyCatalogLogic:GetRequestBridgeLogicName` | 선언 Logic과 매핑이 어긋나 제한 등록이 실패한다 |
| 클라이언트 호출 표면 | `Shared/Networking/GameRequestBridgeFeatureLogic.mlua:18`(선언) → `GameRequestBridgeLiveOpsLogic.mlua:22,23`(leaf + `DispatchRead` 키) · `Expedition/UI/HeadquartersUILogic.mlua:226,744,765`(호출 + `operation` 문자열) · `Expedition/UI/HeadquartersLifecycleSupportLogic.mlua:103`(호출) | 세 계약을 한 커밋에서 동시에 옮겨야 한다 |

**게이트는 이 패턴을 잡지 못한다.** `audit_release.cjs`의 `priorityTokenPattern`은
`(^|[^A-Za-z0-9_])priority\d+`로 토큰 경계를 요구하므로 `RequestGet`**`Priority2`**`Features`처럼
식별자 중간에 있는 토큰은 매치되지 않는다(앞 문자가 `t`). 따라서 **이 기록이 유일한 방어다** —
게이트 통과는 "규약에 맞다"는 뜻이 아니다.

⛔ **다음 사람에게**: 위 이름을 "P2-4 개명 누락"으로 보고 고치지 마라. 바꾸려면 CSV 키·정책 매핑·
클라이언트 호출 표면을 **같은 커밋**에서 함께 옮기고, `RequestRateLimitData` 행 교체와
`audit_priority2_adoption.cjs`의 rate-limit 대조를 함께 통과시켜야 한다. 이름만 바꾸면 세 계약이 깨진다.

**대조 — 계약이 아닌 식별자는 개명했다.** 같은 흐름에 있던 마일스톤 이름 식별자 2개는 정리를
마쳤다: `HeadquartersLifecycleSupportLogic`의 지역 변수 `priority2Actions` → `featureRouteActions`,
뷰 핸들러 키 `view.Handlers.priority2` → `view.Handlers.featureRoutes`(같은 파일 6곳, 커밋
`b99a076e`). 둘 다 그 파일 안에서만 쓰이고 파일 밖 참조가 0이라 계약이 아니다 — 그래서 위 RPC와
달리 안전하게 바꿀 수 있었다. **판정 기준은 "게이트가 잡는가"가 아니라 "파일 밖에 이 이름에
의존하는 소비자가 있는가"다.** 게이트는 두 경우 다 잡지 못한다.

## 3. 서버 검증 순서

1. 엔진 senderUserId, 실제 Player Entity 및 정확히 부착된 Bridge 검증
2. 입력 길이·테이블 크기·깊이·유한수·정수 검증
3. 총량/함수별 rate limit과 계정별 FIFO 입장; 실행 시 Bridge 소유권 재검증
4. SecurityReady 및 필요한 요청의 LoadComplete/LoadSucceeded/RequestReady 검증
5. action ID 형식과 중복 fingerprint
6. payload 크기, 타입, ID allow-list
7. 캐릭터·소대·Run·Job의 ProfileCode 소유권
8. expectedVersion
9. 현재 상태에서 operation 허용 여부
10. 재화, 편성 인원, 탐험·작업 lock
11. ServerOnly 처리
12. dirty generation과 결과 기록
13. 대상 Client 응답

실패한 단계가 있으면 뒤 단계의 mutation을 실행하지 않는다. 실제 도메인별 검증 순서는 각 handler가 소유하되, 공통 입력/소유권 경계는 모든 Server RPC에서 먼저 실행한다.

공개 Server RPC와 `RequestRateLimitData`의 functionName/logicName 집합을 `audit_security_hardening.cjs`가 대조한다. 고정 개수보다 실제 선언과 정책의 누락·중복 없는 일치가 계약이다. `RequestExchangeDimensionFragments`는 Character bridge의 정책에 등록되어 있다. Maker 시작 테스트 요청 `RequestStartupSmokeAfterLoad(bridge)`도 Session bridge에서 소유권·요청 경계·계정 직렬화를 거치며, 내부 `GameRequestBridgeMakerTestingSupportLogic.ScheduleStartupSmokeAfterLoad`는 ServerOnly다. `TestingFixtureRunnerLogic`의 동명 메서드는 호환 호출을 위임한다. 시작 검사는 SAFE와 BOSS 각 1회(총 2회)이며 출시 환경에서는 실행하지 않는다. 정책 미등록 요청은 공통 진입부에서 거절한다. 상세 검증 범위는 [차원 침략 작업 기록](../../Archive/Dimensional_Invasion_20260912.md)을 따른다. RequestPlacement는 GameRequestBridgeExplorationLogic의 Server RPC이며, GameRequestBridgeComponent:ApplyPlacement는 ServerOnly 내부 메서드다.

기본 예산은 총량 80회/초당 40회 충전과 CSV의 함수별 예산이다. 값은 token bucket 용량/충전율이며 동시 실행 개수나 분당 저장 크레딧을 뜻하지 않는다. native 등록과 서버 로컬 제한을 함께 사용하고 대기열은 계정당 16개로 제한한다.

준비된 계정의 RPC 실행은 `PlayerSaveCoordinatorComponent.RunAccountOperation`을 통과한다. 월정액·출석 타이머와 유료 구매 콜백도 같은 계정 작업 경계를 사용하며 외부 저장 대기와 롤백이 끝날 때까지 점유한다. 로그인 훅은 `RequestReady=false`인 bootstrap 구간에서 완료한다. 자동 저장은 작업 점유 중 실행하지 않는다.

저장 결과 재조회도 이 점유 안에서 수행하며 다른 경제 명령을 재전송하지 않는다. 튜토리얼 `RequestPersist`는 클라이언트에서 1개만 전송 중으로 두고 미전송 최신 진행만 합친다. 같은 확정 진행은 서버가 `ALREADY_SAVED`로 반환해 버전/저장을 추가하지 않는다. 실패/응답 유실은 같은 grantGeneration에서 최대 3회이며 초기화 세대 변경·종료 시 폐기한다. `AccountMaintenanceOverlayLogic.ReceivePersistence(incidentId, state)`는 서버→당사자 Client RPC로 CHECKING/TERMINAL/DONE을 전달하며 게임 요청 준비 여부와 독립적으로 안내한다.

## 4. 공통 결과

모든 기능 결과는 다음 의미를 제공한다.

| 필드 | 설명 |
|---|---|
| operation | 처리한 기능 이름 |
| ok | 성공 여부 |
| code | 기계 판독 결과 |
| messageKey | Client 번역용 key |
| payloadJson | 개인정보와 미발견 정보를 제거한 snapshot 또는 delta |
| currentVersion | 관련 도메인의 최신 version |

Server는 localized 문장을 저장하거나 조립하지 않는다. Client는 실패 시 code와 최신 snapshot을 기준으로 화면을 복구한다.

수동 탐험의 바깥 `payloadJson`은 공개 결과를 담는 JSON 문자열이다. 내부 Component 인계용 동명 필드에는 전체 ActiveRun 저장 문자열이 들어가므로, Application은 이를 공개 결과에서 제거한다. `StartRun` 결과의 바깥 `payloadJson`을 디코드하여 `run`을 읽는 계약은 유지한다.

새 `StartRun`은 사전 검증을 통과하면 이전 CLAIMED run의 미확인 리그 결산을 `PreserveClaimedRunBeforeDispatch`로 복구·저장한 뒤 run을 교체한다. 이 보존 저장이 실패하면 `SAVE_FAILED`이며 새 run 생성·탐험 에너지 차감으로 진행하지 않는다. 이미 ACK한 결산, AUTO 경기, 다른 시작 action의 새 리그 입장은 이전 수동 경기로 재정산하지 않는다.

## 5. 현재 operation 그룹

### 5.1 로드·편성

- 플레이어 cache 조회
- 일반 3인 편성 프리셋 저장
- 레이드는 출전 시 3인을 즉석 편성하고, 챔피언십은 운영실에서 A 또는 B 트랙 9인 명단을 제출
- 장비 장착·해제와 성장방침 변경

소대 저장은 보유 대원, 중복, 작업·탐험 lock, 소대 version을 다시 검사한다.

### 5.2 수동 탐험

- 선택한 소대와 dungeonId로 Run 시작
- 노드 이동·정찰·대기·조우 선택
- 전투 시작·배치 제출, 서버 확정 전투 재생 확인(`ACK_BATTLE_REPLAY`), 미니게임 결과 제출과 다음 정지점 진행
- 비상 탈출과 정산 결과 수령

침식된 현재 노드에서는 `EMERGENCY_ESCAPE`, `OPEN_REST_PORTS`, `USE_CENTRAL_GATE`를 서버가 모두 거절한다. 게이지 대기·시뮬레이션 중 차원 침략자 보스 전투가 열리면 대기 중 명령보다 `REPLAY` 정지점을 우선한다.

`RequestSharedBossReplayReady`는 전투 진행 요청이 아니라 수신 준비 신호다. Bridge 소유권·입력 길이·정수 combatId·기존 요청 큐/rate 정책·로드 완료 권한·run/boss/combat 일치를 모두 검증한다. 결과 채널이 없는 `AuthorizeRead` 경로는 `tools/msw/rpc_direct_auth_allowlist.csv`의 `NO_RESULT_CHANNEL`로 등록하며 인증·rate 검사 예외를 허용하지 않는다.

`RequestSharedBossPlaybackSpeed(bridge, runId, bossInstanceId, combatId, speed, requestSequence)`는 현재 참가 중인 LIVE 보스전의 배속 선택이다. 기존 Bridge 인증·계정 큐·rate 제한 뒤 같은 Run/보스/combat과 활성 참가를 재검증하고 카탈로그의 0.5/1/2만 허용한다. 서버 프레임의 새 경과 시간에만 배속을 적용하며 클라이언트 틱 수·피해·보상은 받지 않는다. 순서가 뒤처진 요청은 거절하고 중복은 멱등 처리한다. 결과는 기존 CHUNK의 `speedControl`, `speedRequestSequence`, `speedAccepted`로 돌려주며 이 ACK는 전투 진행으로 세지 않는다. 성공은 기존 수신 준비 신호도 해제한다. 클라이언트는 최신 미응답 선택만 1초 간격 재시도하고 해당 재생 종료 시 폐기한다. 기존 ready RPC 서명·저장 형식은 유지하며 배속 요청이 없는 구형 클라이언트는 서버 1배속을 사용한다.

`RETRY_SHARED_BOSS`는 기존 `RequestManualCommand`에서 같은 Run의 `pendingBattleId`를 argument로 전달한다. EPHEMERAL 수동 Run 소유권·expectedVersion·battle ID와 같은 LIVE 보스/combat을 검증하고 보관 재생과 제한된 RAM 재시도를 복구한다. 새 입장·보상 지급·저장·version 증가를 수행하지 않으며, 활성 전투의 미확정 END는 반환하지 않는다. 이미 확정된 종료 응답 유실은 terminal 보관본으로 복구한다. 복구 UI의 탐험 포기는 기존 확인 절차와 `ABANDON_RUN` 정책을 사용한다.

ProfileCode당 진행 중 수동 Run은 하나다. 다른 소대가 수동 탐험 중이면 새 수동 시작은 거절하지만 조건을 만족하는 자동 탐험 선택은 유지한다.

### 5.3 자동 탐험

- 소대별 파견 시작
- 소대별 상태 조회
- 행동별 진행·전투 재생 확인·수동 전환
- 종료된 탐험의 확정 결과 수령
- R1 팝업의 자동 탐험 취소: live 작업도 슬롯을 해제하며 저장 성공 후 체크포인트를 정리한다. live 시작 에너지는 환불하지 않고 기존 비-live 취소 환불 규칙은 유지한다.

자동 탐험은 시작 요청에서 고정 snapshot과 RUNNING Job을 저장한다. 인증된 RequestManualCommand에 AUTO_LOAD·AUTO_STEP·AUTO_ACK_REPLAY·AUTO_TAKEOVER를 보내 저장된 작업을 진행한다. CLAIMABLE 수령은 완료된 체크포인트만 정산한다. 신규 Job에는 예약 완료 시각 `completeAtUtcMs`가 없으며 현실 시간 대기 상품이 아니다. 결과와 정산 가능 여부는 서버가 확정한다.

이 명령은 `runId` 자리에 서버 job ID, `argument`에 `{squadId, battleId}` JSON, 기존 `expectedVersion`·`clientActionId`를 전달한다. `battleId`는 재생 확인 대상이며 그 외에는 빈 문자열을 사용한다. 서버는 소유자·작업·소대·버전과 전투 ID를 검증하고, 클라이언트가 보낸 HP·보상·시드·저장 참조를 진행 근거로 사용하지 않는다. `AUTO_LOAD`는 서버 메모리의 현재 상태 또는 저장본에서 복원한 상태를 조회하며, 인계 응답이 유실되어도 같은 ID의 수동 Run으로 복구한다. `AUTO_STEP`은 미확인 전투·종료 상태·서버의 다음 행동 허용 시각 이전에는 진행하지 않는다. 일반 진행은 메모리에 반영하고 주기 저장하며, 종료·수동 인계·계정 정산은 즉시 저장한다. `AUTO_TAKEOVER`는 미확인 전투가 있으면 예약하고, 확인 완료 후 미종료 탐험만 인계한다. 수동 전투 ACK도 서버의 대기 표시만 해제하며 피해·화물을 재적용하지 않는다.

### 5.4 대원·시설·성장

- 스카우트, 치료, 승급, 은퇴 작업
- 치료소 슬롯 지정은 기존 `RequestStartLifecycleJob(bridge, kind, characterId, clientActionId)`을 사용한다. `kind=HEAL_HEAVY:1`처럼 1~5 자리 번호를 전달하며, 접미사 없는 기존 요청은 첫 빈 슬롯을 선택한다. 서버가 부상·대원 점유·비용을 재검사하고 전체 만석은 `CLINIC_FULL`, 지정 슬롯 점유는 `CLINIC_SLOT_OCCUPIED`로 거절한다. 수령·취소는 선택 슬롯의 `jobId`로 기존 `RequestClaimLifecycleJob`·`RequestCancelLifecycleJob`을 호출한다.
- 각 시설 업그레이드는 `RequestUpgradeLifecycleFacility(bridge, facility, clientActionId)`의 `facility=scout/clinic`을 사용한다. 팝업 비용은 서버 `facilityRules.facilityUpgrades[facility][현재 레벨 문자열]`, 치료 무료 등록·기간은 `clinicRules[레벨 문자열].heavy`, 즉시완료 견적은 작업의 `instantGoldCost`를 표시한다. 서버가 비용·레벨·저장 성공을 확정한다.
- 제작소(2026-10-22): `GameRequestBridgeWorkshopLogic`의 `RequestGetWorkshop(bridge, requestId)`(읽기, `GetWorkshop`)와 `RequestCraftTacticalGear(bridge, gearId, quantity, clientActionId)`(쓰기, `CraftTacticalGear`)를 사용한다. 응답 payload는 `{schemaVersion=1, gear[{gearId,kind,tier,useContext,effectBp,radius,durationActions,moveCredits,revealTraps,iconRuid,craftable,owned,cost}], wallet{gold,low_ore,high_ore,rare_resource}, stackMax, craftMax, slotCount, clientActionId}`이다. 서버가 `TacticalGearData` 제작법×수량을 `ResourceLedgerSupportLogic:Spend`로 차감하고 같은 UoW에서 `Grant`로 지급한다(operationId `workshop-craft:<clientActionId>`). 같은 clientActionId 재요청은 인벤토리 영수증으로 판정해 다시 차감·지급하지 않고 현재 투영만 돌려준다. 실패 코드는 `GOLD_LOW`·`RESOURCE_LOW_<id>`·`TACTICAL_GEAR_STACK_FULL`·`QUANTITY_INVALID`·`TACTICAL_GEAR_DISABLED`·`TACTICAL_GEAR_INVALID`·`LOAD_NOT_READY`이다.
- 제작소 마력꽃(2026-10-26): `GetWorkshop`·`CraftTacticalGear` 응답의 `gear[].cost`와 `wallet`에 `mana_bloom_green`·`mana_bloom_blue`·`mana_bloom_violet`가 더해졌다(wallet 값은 인벤토리 보유 수량). 힐링 포션·회복 마법진·정찰 마법진은 광석 대신 이 꽃을 쓰며, 부족하면 `STACKABLE_LOW_<id>`로 거절한다.
- 마나 정제소(2026-10-26): `GameRequestBridgeRefineryLogic`의 `RequestGetManaRefinery(bridge, requestId)`(읽기, `GetManaRefinery`), `RequestEquipManaResonator(bridge, slotIndex, resonatorId, clientActionId)`(`EquipManaResonator`), `RequestUnequipManaResonator(bridge, slotIndex, clientActionId)`(`UnequipManaResonator`), `RequestSellManaStones(bridge, clientActionId)`(`SellManaStones`), `RequestUpgradeManaRefinery(bridge, clientActionId)`(`UpgradeManaRefinery`)를 사용한다. 처리는 `ManaRefineryApplicationLogic`이 한 UoW(PendingJobs + 장착·해제는 Inventory, 판매는 Resources)로 하고, 같은 clientActionId 재요청은 lifecycle `appliedOps` 영수증으로 판정해 현재 투영만 돌려준다. 업그레이드는 `FacilityJobApplicationLogic:UpgradeLifecycleFacility(owner, "refinery", id)`에 위임한다. 응답 payload는 `{schemaVersion=1, level, slotCount, maxSlots, slotCap, intervalMs, slots[{index,unlocked,resonatorId,stoneId,produced,nextMs}], pending{low_mana_stone,mid_mana_stone,high_mana_stone}, rates, pendingMeso, owned{mana_resonator_*}, gold, wallet{low_ore,high_ore,rare_resource}, points, expeditionLevel, upgrade{maxed,cost,pointCost,requiredLevel}, clientActionId}`이다. 실패 코드는 `MANA_RESONATOR_INVALID`·`MANA_REFINERY_SLOT_LOCKED`·`MANA_REFINERY_SLOT_OCCUPIED`·`MANA_REFINERY_SLOT_EMPTY`·`MANA_REFINERY_EMPTY`·`STACKABLE_LOW_<id>`·`ACTION_ID_REUSED`·`MANA_REFINERY_*_INVALID`/`SCHEMA_UNSUPPORTED`(저장 차단)과 공용 시설 업그레이드 코드(`FACILITY_MAX`·`GOLD_LOW`·`RESOURCE_LOW_<id>`·`FACILITY_POINTS_LOW`·`EXPEDITION_LEVEL_LOW`)다. 요청 한도는 `RequestRateLimitData`(조회 4/1초, 변경 3/0.5초).
- 노드 전리품·던전 장비 명령(2026-10-22, 기존 `RequestManualCommand`, `nodeLootRuleVersion=1` 런만): `LOOT_TAKE` argument `{nodeId, sourceKey, targetKey}`는 현재 노드의 전리품 한 종류를 가방으로 옮긴다(같은 종류는 합치고, 가방이 차 있으면 `targetKey` 칸과 맞바꾸며 없으면 `BAG_FULL`). `EQUIP_ITEM` `{characterId, sourceKey}`는 가방 장비 한 개를 착용하고 기존 장비를 가방에 넣는다(`EQUIPMENT_LEVEL_TOO_LOW`·`EQUIPMENT_OPTIMIZED_FOR_OTHER`·`BAG_ITEM_STALE`). `UNEQUIP_ITEM` `{characterId, slot}`은 착용 장비를 가방에 넣는다(`EQUIP_SLOT_EMPTY`·`BAG_FULL`). 셋 다 가방 명령과 같은 상태 조건(`BAG_STATE_INVALID`)이며 행동권·틱을 쓰지 않는다. 구버전 런은 `COMMAND_NOT_ALLOWED`. 클라이언트 투영에는 `manual.nodeLoot`(보이는 노드만)·`manual.bagSlotLimit`·플레이어 파티 `memberEquipment`·`lastBagOverflow`·`memberHud.rows[].characterId`가 추가됐다.
- 전술장비 사용(2026-10-22): 출발 로드아웃은 `RequestStartRun`의 마지막 인자 `tacticalLoadout`(쉼표로 이은 gearId, 빈 문자열=없음)와 자동 탐험 계획 JSON의 `tacticalGearIds`로 보낸다. 서버는 칸 수(`TACTICAL_GEAR_SLOT_COUNT`)·종류 중복·활성·보유를 검사하고 출발 UoW 안에서 1개씩 차감한다(영수증 `tactical-loadout:<clientActionId>`, 실패 코드 `TACTICAL_LOADOUT_TOO_MANY`·`TACTICAL_LOADOUT_KIND_DUPLICATE`·`TACTICAL_GEAR_UNKNOWN`·`TACTICAL_GEAR_DISABLED`·`TACTICAL_GEAR_NOT_OWNED`). 맵 장비(정찰·함정)는 `RequestManualCommand`의 `USE_TACTICAL_GEAR`(argument=칸 번호, 턴·게이지 미소모)를 쓴다. 힐링 포션(2026-10-24)은 수동 `RequestStartRun` loadout에 `healing_potion_<등급>*<개수>` 토큰으로 싣고(칸 수에 안 셈, 등급마다 1~`HEALING_POTION_CARRY_MAX`, 실패 `TACTICAL_BAG_COUNT_INVALID`·`TACTICAL_BAG_ITEM_DUPLICATE`·`TACTICAL_GEAR_COUNT_INVALID`), 사용은 `RequestManualCommand`의 `USE_BAG_POTION`(argument JSON `{sourceKey, characterId}`, 턴·게이지·보급 미소모; 실패 `BAG_STATE_INVALID`·`BAG_ITEM_INVALID`·`BAG_ITEM_STALE`·`BAG_ITEM_NOT_USABLE`·`BAG_POTION_NO_EFFECT`·`MEMBER_HP_UNKNOWN_CHARACTER`)이다. 전투 카드는 `GameRequestBridgeExplorationLogic.RequestUseTacticalGear(bridge, runId, battleId, slotIndex, clientActionId)`로 보내며 `battleId`는 라이브 스트림 id(`live:<runId>:<turn>:<commandIndex>`) 또는 공유 보스 인스턴스 id다. 결과는 `ReceiveSharedBossReplay`의 `tacticalGearResult{ok,code,slotIndex,clientActionId,kind,gearId}`로 돌아오고, 같은 clientActionId 재전송은 영수증(`liveCombat.receipts`·`party.tacticalReceipts`)으로 1회만 적용된다. 실패 코드는 `TACTICAL_GEAR_SLOT_INVALID`·`TACTICAL_SMOKE_NOT_ALLOWED`·`BATTLE_ALREADY_ENDED`·`BATTLE_REPLAY_ID_MISMATCH`·`TACTICAL_GEAR_UNAVAILABLE`이다. 연막 후퇴 이동권이 남은 동안 `MOVE_PARTY`·가방 명령·`ABANDON_RUN` 외 명령은 `TACTICAL_RETREAT_PENDING`으로 거절된다.
- 성장 선호는 스카우트 화면에서 `RequestSetScoutPreference`로 변경한다. `RequestAcceleratePromotionJob`은 RUNNING 승급에 시간가속기 1장을 소비해 완료 시각을 당기고 PendingJobs·Resources를 한 번에 원자 저장한다(보유 부족 시 무차감 거절). 교관 해제 API는 남아 있으나 치료소에는 해당 버튼이 없다.
- 승급 성격 선택 RPC(`RequestCharacterMetaPersonality`)는 2026-10-21에 제거했다. 성격은 생성 시 고정되며 승급은 후보를 만들지 않는다. 구버전 저장의 미결정 후보는 로그인 마이그레이션(`AccountMigrationLogic.CloseUnresolvedPromotionChoices`)이 기존 성격 유지로 종결한다.
- 보유 스킬 조회 및 슬롯 변경: `OPEN_CHARACTER_SKILLS` 화면 라우트로 `SkillLoadoutUI`를 열고, 일반 슬롯 스킬석 장착은 `RequestUseSkillStone(bridge, characterId, skillId, replaceSlot, expectedInventoryVersion, expectedCharacterVersion, clientActionId)`을 호출한다. 정비하기 대원 상세의 고유 슬롯 교체(무료)는 `RequestEquipUniqueSkill(bridge, characterId, skillId, expectedVersion, clientActionId)`을 호출하며, 전투 준비 화면의 고유 슬롯은 조회만 가능하다.
- 5번 슬롯의 보유 고유스킬 무료 장착은 `RequestEquipFifthSlotUniqueSkill(bridge, characterId, skillId, expectedVersion, clientActionId)`을 호출한다. 서버는 4차 승급·보유 여부·중복·버전·탐험/시설 작업 잠금을 검증하고 실제 교체만 숙련도를 초기화한다. 기존 환급은 Inventory와 Characters를 함께 저장하며 실패하면 함께 되돌린다.
- 원요청 결과 조회: `GameRequestBridgeObservedResultLogic.RequestObservedResult(bridge, operation, originalRequestId, queryId)`는 인증·요청 제한을 통과한 자기 요청의 확정 메타데이터만 반환한다. 계정 DB 조회·변경·보상 재생을 실행하지 않는다. 캐시 부재는 `Known=false`이며 완료/실패 추정 근거가 아니다. `PersistenceObservedResultEvent`의 원 operation·requestId·queryId를 함께 검증한다. 저장 확정 알림은 `PersistenceWriteConfirmedEvent`의 endpoint·storage reason까지 검증하며, 공유 업무 완료 알림과 구분한다.
- Maker 전용 스킬 시연실: `OPEN_SKILL_SHOWCASE` 라우트로 `SkillShowcaseUI`를 연다.
- 방출 견적과 방출 확정
- 이름·외형·성격·교관 성향 변경
- 스킬 선택/교체, 창고(소모품·재료·스킬석) 아이템 사용, 부상 치료
- 보상 칸 장비 툴팁 기본 성능 조회(2026-10-10, 읽기 전용): `GameRequestBridgeCharacterLogic.RequestGetEquipmentSpecs(bridge, templateIdsCsv, requestId)` → `DispatchTrackedRead` → `operation=GetEquipmentSpecs`. 쉼표로 구분한 장비 템플릿 ID 최대 32개(`[A-Za-z0-9_-]`, 64자 이하)를 받아 `EquipmentCatalogLogic.BuildInventoryItem`의 `slot`·`bonuses`만 `{"specs":{templateId:{slot,bonuses}}}`로 반환한다. 모르는 ID는 응답에서 빠지고 형식 오류·개수 초과는 `INVALID_PAYLOAD`다. 계정 데이터를 읽거나 쓰지 않으며 요청 제한은 `RequestRateLimitData` maxCalls=4/refillPerSecond=1이다. 클라이언트 `EquipmentSpecPresenterLogic`이 자기 요청 ID의 응답만 세션 캐시에 넣는다.
- 차원 결정 파편 교환: `GameRequestBridgeCharacterLogic.RequestExchangeDimensionFragments(bridge, clientActionId)` → `ResourceExchangeApplicationLogic.ExchangeDimensionFragments(owner, clientActionId)` → `operation=ExchangeDimensionFragments`. 클라이언트는 비용·지급 수량을 제출하지 않는다. 서버가 파편 100개를 차감하고 결정 1개를 지급하며, 부족하면 `DIMENSION_FRAGMENT_INSUFFICIENT`를 반환한다. `Resources` UoW와 `dimension-fragment-exchange:<clientActionId>` 기록으로 중복 적용을 막고 결과 snapshot으로 잔액을 갱신한다. 선택 캐릭터는 필요하지 않다. 재시도는 현재 자원 버전으로 무변경 성공하며 저장 실패 시 두 잔액과 영수증을 함께 복구한다.
- 영혼석(2026-10-22): `GameRequestBridgeCharacterLogic`의 `RequestEquipSoulStone(bridge, characterId, soulStoneId, expectedVersion, clientActionId)`(다른 대원이 낀 영혼석이면 대상의 같은 색 영혼석과 자리를 바꾼다)와 `RequestUnequipSoulStone(bridge, characterId, color, expectedVersion, clientActionId)`(쓰기, Inventory·Characters). 런에 묶인 대원은 `CHARACTER_RUN_LOCKED`. `GameRequestBridgeWorkshopLogic`의 `RequestCraftSoulStone(bridge, color, quantity, clientActionId)`(쓰기, Inventory·Resources)는 `SoulStoneRecipeData` 비용을 내고 빈 영혼석을 지급하며 같은 actionId 재시도는 다시 지급하지 않는다. 제작소 조회 응답에 `soulStones={recipes, owned, capacity}`가 추가됐다.
- 마법각인 대상(2026-10-22): 아래 각인 요청의 `itemInstanceId`는 Inventory 영혼석 이전(`soulStoneDataVersion` 1) 뒤부터 영혼석 id다. 장비 id는 `ITEM_NOT_FOUND`. 각인 계승(`RequestInheritEngraving`)은 `ENGRAVING_INHERIT_RETIRED`로 거절한다(이미 끝난 영수증의 재시도는 그대로 성공).
- 장비 3소켓 마법각인:
  - `RequestPrepareChaosEngraving(characterId, equipmentSlot, targetSocketIndex, clientActionId)`: 혼돈의 마법각인 주문서를 1개 소비하여 지정 소켓에 새로운 옵션·수치 후보를 추첨하고 서버에 임시 보관(Pending)합니다.
  - `RequestResolveChaosEngraving(decision, clientActionId)`: 보관 중인 혼돈 각인 후보에 대해 이전 옵션 유지(`KEEP`) 또는 새 옵션 적용(`APPLY`)을 확정합니다.
  - `RequestApplyTargetedEngraving`: 호환용 요청 식별자만 유지하며 `ENGRAVING_SCROLL_RETIRED`로 거절합니다. 각인 부여는 혼돈 prepare/choice 경로를 사용합니다.
  - `RequestApplyEngravingRefine(characterId, equipmentSlot, targetSocketIndex, protectDowngrade, clientActionId)`: 마법각인 정제석으로 기존 옵션을 유지한 채 9분위 수치를 다시 굴립니다. 기본 재설정은 10,000메소, `protectDowngrade=true`인 보호 재설정은 총 50,000메소를 소비합니다. 보호 재설정은 기존 수치보다 낮은 수치가 나오지 않도록 보장합니다.
  - 마법각인 및 정제는 100% 성공하며 장비 파괴가 없습니다. 혼돈 각인은 이전/신규 선택권이 주어지며, 정제석은 강등 방지 체크 시에만 하락 방지가 보장됩니다.
  - `EngravingInheritanceUILogic.Confirm`은 첫 확인에서 검토한 inventory dataVersion을 보관하고 두 번째 확인의 `RequestInheritEngraving`에도 같은 버전을 전달한다. 대기 중 새 snapshot이 와도 다른 버전의 장비를 자동 승인하지 않으며 기존 서버 VERSION_CONFLICT로 소모·덮어쓰기를 거절한다. 닫기·다른 대상 선택·새 preview는 확인 상태를 해제하고, 원본 소모·메소/영수증·UoW 및 저장 형식은 유지한다.

탐험 중인 대원은 충돌하는 변경을 거절한다.

이름 변경은 서버가 이름 검증을 통과한 뒤 `rename_token` 1개를 차감하고 Characters·Resources를 한 unit of work로 저장한다. 잔여 변경권이 없으면 `RESOURCE_LOW_rename_token`으로 거절한다. 외형 변경의 `appearance_token`과 동일한 멱등 규칙을 사용하므로 같은 `clientActionId` 재시도는 중복 차감하지 않는다.

### 5.5 이적시장·우편함

- 시장 명단 조회
- 캐릭터 방출(시장 등록 없이 로스터에서 제거·보상 지급, 2026-10-21)
- 입찰과 escrow 처리
- 마감 정산과 소유권 이전
- 우편 조회와 읽음 처리

방출자는 고정 방출 보상만 받고 낙찰금은 받지 않는다. 입찰·환불·낙찰은 서버 저장이 확인된 뒤 Client에 표시한다. 입찰은 clientActionId를 계정·매물·금액 지문에 결합하고 서버 발급 operationId로 전역 결정과 대조한다. 저장 응답이 불확실하면 미해결 상태를 유지해 로그인 또는 다음 시장/우편 조회에서 복구한다. 다른 매물·금액으로 같은 ID를 재사용하면 거절한다. 차감 전 용량 초과는 의도 생성 없이 MARKET_STORAGE_CAPACITY로 반환한다. 차감 후 시장 버전이 바뀌면 기존 전역 결정을 우선 대조하고, 결정이 없을 때 과거 CAS가 반영될 수 없음을 확인해 보상한다. 방출은 매물을 만들지 않는다(2026-10-21). 이전 빌드가 계정 outbox에 남긴 방출 항목은 게시하지 않고 확인 처리만 한다.

### 5.6 연맹·시즌

- 공개 snapshot 조회
- 연맹 가입·기여·공동 목표·대항전
- 시즌 등록·조회·보상

### 5.7 차원 결정 충전·차원 결정 상점·원정대 보급

- `RequestGetShop(requestId)`: 서버 카탈로그와 현재 `dimension_crystal`·`expedition_token`, 보유 편의 아이템을 조회합니다.
- `RequestPurchaseShopProduct(productId, orderQuantity, clientActionId)`: 상품 ID와 주문 수량을 받고, 가격·통화·단위 지급량·수량 상한은 서버 카탈로그로 검증합니다. 월드코인 상품의 실제 구매는 별도 플랫폼 결제 경계를 사용합니다.
- 구매는 sender/rate limit/action fingerprint/잔액/보유 상한을 검증하고 Resources·Characters 저장 성공 뒤에만 성공 응답을 보냅니다.
- 실제 출시 캐시 결제 영수증은 Client 구매 요청과 분리된 ServerOnly entitlement 경계에서 검증·지급합니다. Maker 테스트에서는 게시 월드 경제와 분리된 테스트 캐시만 사용합니다.

다른 사용자의 원본 저장이나 개인 식별자는 응답 payload에 포함하지 않는다.

### 5.8 계정 오디오·표시 설정

- `RequestSetAudioSettings(bridge, masterVolume, bgmVolume, sfxVolume, requestId)`: 세 음량을 `Resources.audioSettings`에 원자 저장한다. Client가 최종 믹스 결과를 보내지 않는다.
- `RequestSetDisplaySettings(bridge, reducedMotion, requestId, showBoss, showTreasure, showAltar)`: 감소 모션과 지도 랜드마크 토글(2026-10-20, 뒤 세 인자가 없으면 저장된 토글 유지)을 `Resources.displaySettings`에 저장한다. 접근성 값을 `audioSettings`에 섞지 않는다.
- 두 요청 모두 sender/rate limit/tracked `requestId`를 거친다. 현재 로컬 설정 효과는 유지하며 미확정 저장은 원요청 확정 증거를 조회한다. 늦은 응답으로 더 새로운 로컬 편집을 되돌리지 않고, 결과 불명인 쓰기를 자동 재전송하지 않는다.

### 5.9 원정대 리그

- `RequestGetLeague(requestId)`: 현재 리그 순위표 12팀 스냅샷, 진행권 잔액, 보유 상한, 남은 일일 충전 횟수, 경기 가능 여부, 미확인 정산 유무를 조회합니다.
- `RequestGetLeagueEntry(requestId)`: 1:1 시즌에는 배치판 준비 데이터 `duelBattle`(공개 등급은 상대 배치 재생, 카운트다운 3초, 제한 60초, 다이아는 판별 지난 편성 `savedFormations`)을 함께 돌려준다. 개편 전 시즌에는 출전 대원 3명 선택을 위한 후보 대원 목록과 상대 11팀의 고정 출전 로스터 정보를 조회합니다. `rivalRosters`의 다이아 유저 팀은 `liveRoster=true`이며 대원 목록이 비어 있습니다(실제 소대는 판마다 읽음). 열린 수동 경기와 일치하는 CLAIMED run·COMPLETE settlement cargo가 저장돼 있으면 시즌 처리 전에 리그 결산 대기를 복구하여 기존 정산 화면으로 연결합니다. 보상·진행권·run을 다시 만들지 않으며 HOME의 `RequestGetLeague`에는 이 복구가 없습니다.
- `RequestRechargeLeagueTicket(clientActionId)`: 보유 상한(10장, 충전 후 보유량 기준) 및 일일 충전 한도(3회)를 검증하고 그날 충전 횟수에 따른 차원 결정(1·2·3개)을 지갑에서 원자적으로 차감한 뒤 리그 진행권 5장을 추가 지급합니다.
- ~~`RequestStartLeagueMatch(rosterJson, autoProgress, clientActionId)`~~ (2026-10-23 제거, `RequestObserveLeagueEntry`도 함께 제거): 아래는 당시 계약 기록이다. 출전 대원 3명과 진행 스택(수동/자동)을 검증하고 새 경기일 때만 진행권 1장을 소모하며, `progressMode`를 포함한 `pendingMatch`를 저장합니다. 수동은 후속 `StartRun`으로 ActiveRun을 생성하고, 자동은 ActiveRun 없이 자동 파견 화면 계약을 반환합니다. 이미 열린 경기의 시작 재요청은 `LEAGUE_MATCH_ALREADY_OPEN`으로 거부하며 완료 정산의 복구·확인은 유지합니다.
- `RequestStartLeagueDuel(requestJson, clientActionId)` (2026-10-23): 1:1 시즌의 한 판을 치른다. `requestJson={memberIds, cells, expectedEntryVersion}`이며 인원은 시즌 `battleSize`, 칸은 내 진영의 서로 다른 칸이어야 한다. 첫 판에서만 진행권 1장을 쓰고, 경기가 결정되면 같은 라운드의 AI 경기·승점·결산·보상 상자를 League 도메인에 한 번에 반영한다(지연 저장). 응답은 전투 재생(`replay`)과 리그 화면 데이터를 담는다. 같은 action ID 재요청은 진행권·승점을 다시 반영하지 않는다. 다이아에서는 그 판에 쓴 편성을 같은 판 번호의 수비 편성으로 저장한다(바뀐 경우만, 발행은 지연). 다이아 유저 팀은 판마다 공유 저장소의 현재 기록에서 그 판의 편성을 읽으며(서버 캐시 600초), 읽기 실패는 `LEAGUE_RIVAL_READ_FAILED`로 아무것도 쓰지 않는다. 쓸 수 없는 소대는 시즌의 대체 AI가 싸운다.
- `RequestRegisterLeagueDuelRoster(requestJson, clientActionId)` (2026-10-23): 다이아 1:1 시즌의 수비 편성을 등록·공개한다. `requestJson={formations:[{memberIds[5], cells[5]} x 3판]}`이며 판마다 대원 5명·배치 칸이다. 진행권을 쓰지 않으며 저장·발행·재시도 경계는 기존 다이아 등록과 같다.
- `RequestPickLeagueRewardChest(settlementId, slotIndex, clientActionId)`: CoreSchema 정수 검증 후 동결 상자 하나를 원자 지급한다. 확정 선택의 재요청은 재지급하지 않는다.
- `RequestClaimResult(runId, expectedVersion, clientActionId)`: 성공·거절 모두 원래 ID로 응답한다.
- `RequestAcknowledgeLeagueSettlement(settlementId, clientActionId)`: 같은 settlement의 중복 ACK는 Store/commit 없이 현재 상태를 반환하며 빈 seasonRewards는 안전 JSON 변환을 거친다. 경기 완료 후 2단계 연출(매치 결산 → 12팀 순위 변동)이 끝난 정산 결과를 클라이언트가 확인(ACK)하고, `pendingSettlement`를 해제하며 시즌 종료 라운드일 경우 롤오버를 진행합니다.

### 5.10 운영자 관리 워크스페이스 및 고객 문의

`OperatorAuthorizationLogic.HasCapability`의 boolean 검사와 구조화된 권한 결과는 동일한 `ResolveCapability` 정책을 사용한다. `CanReadSupportCase`의 SUPPORT_READ·ACCOUNT_READ 조합은 현재 명부 한 번의 읽기에서 함께 성립해야 하며, 서로 다른 시점의 두 권한을 합치지 않는다. 호출 간 스냅샷을 캐시하지 않는다. `OperatorRosterStorageLogic.DecodeDocument`는 v2 프로필·승인 사전과 소비 필드 타입을 검사하고, `DecodeLegacyEntry`는 기존 v1 capability를 같은 `IsPermissionMap` 계약으로 검사한다. 배열을 사전으로 해석해 이관 프로필을 버리거나 잘못된 v1 권한을 v2에 저장하지 않으며, 거절한 원본은 재작성하지 않는다. 기존 boolean capability·ALL/v2 역할, 생략된 빈 승인 사전, 비활성 행과 확장 필드는 호환 유지한다.

- `RequestGetOperatorCandidates(prefix, requestId)`: 운영자 권한을 검증하고 등록된 허용 명령어 키워드 및 자동완성 후보 목록을 반환합니다.
- 운영 메뉴의 `OperatorCommandLogic.GetAccessSnapshot`·`CanOpenAdmin`·`CanOpenConsole`은 같은 `ResolveMenuAccess` 정책을 사용한다. 명부 확인 대기 뒤 현재 검증된 기능 플래그를 다시 읽으며, 단일 메뉴 확인은 다른 메뉴 때문에 명부를 추가 조회하지 않는다. 게시 콘솔 차단·명부 읽기 실패 시 미확인 상태·실제 권한 철회 시 거절의 기존 계약을 유지한다.
- 운영 워크스페이스의 전역 감사 목록은 `OperatorAuditStorageLogic.ReadLegacyRows`/`BuildSnapshot`에서 구버전 일일 기록과 v2 append의 읽기·파싱·지원 형식·UTC를 검증하고 실패 시 부분 이력을 공개하지 않는다. `GetAdminSnapshot`→`GetAuthorizedCandidates`→GetOperatorCommands(version2)은 감사만 실패하면 `admin.auditState=UNAVAILABLE`, `admin.auditErrorCode=AUDIT_UNAVAILABLE`, audit 생략으로 전달한다. 현재 OPERATOR_READ·기능의 초기/읽기 후/최종 검증을 모두 통과한 후보·ownRole만 별도로 성공할 수 있다. 성공한 빈 이력은 FRESH/audit=[], 정상 비어 있음과 조회 불가를 구분한다. 유효 v1/무버전 기록과 v2 append의 순서·UTC 변환·행수·false 값 및 원장/인덱스의 읽기 전용 경계는 유지한다.
- `RequestExecuteOperatorCommand(commandText, clientActionId)`: 운영자 권한을 검증하고 허용된 화이트리스트 명령어를 서버에서 실행합니다 (`intro`, `leagueticket` 등).
- `OperationsAdminUI` (L 화면) 워크스페이스 RPC:
  - 계정 디렉터리 및 상세: `RequestListOperatorPlayers(queryJson, requestId)`, `RequestGetOperatorPlayerDetail(payloadJson, requestId)`. 기존 읽기 RPC/version1의 JSON 요청에 `refreshMode=REUSE/AUTO/FORCE`(생략은 REUSE)를 사용하며 상세는 targetProfileCode/section/snapshotId/cursor를 함께 보낸다. 응답은 `refreshState`(LOADING/FRESH/STALE/PARTIAL/UNAVAILABLE), `hasData`, `dataUpdatedAtUtcMs`, `lastAttemptAtUtcMs`, `retryAfterSeconds`, `cacheHit`, `generation`, 선택 nativeCode/failureCode와 기존 coverage/sourceConsistency/row.observedAtUtcMs를 보존한다. dataUpdatedAtUtcMs는 표시 세대의 마지막 완전 성공 시각이며 원천 계정 관찰 시각과 다르다. 첫 부분/실패에는 성공 시각이 없고, ok=false 응답도 보관된 hasData=true 자료를 전달할 수 있다. REUSE는 원래 시각을 유지한다. FORCE/AUTO가 실행 한도·진행 중 읽기에 보류되면 RATE_LIMITED/LOADING/양수 retryAfterSeconds로 표시하며 새 성공·세대를 만들지 않는다. 실제 읽기 실패의 기존 오류·성공 시각은 보류로 덮지 않는다. 파생 요약의 `OperatorPlayerSummaryStorageLogic.WriteIfNewer`는 입력·기존 기록에 동일한 v1 envelope/profile/순서 필드 검증을 적용한다. 파싱 실패·미지원 형식·읽기 실패는 기존 원문을 보존하고 쓰기를 중단한다. 갱신은 `CanReplaceSummary`의 resetEpoch 우선·동일 epoch 내 관찰 시각 순서로 결정하며, 생략된 v1 epoch/시각은 기존 0 기본값을 유지한다. 네이티브 쓰기 성공 응답에만 SUMMARY_WRITE를 기록한다. 저장 키와 계정 원본은 변경하지 않으며 이 비교가 인스턴스 간 원자 갱신을 보장하는 것은 아니다.
  - 상세 diagnostic의 최종 공개는 `OperatorPlayerDirectoryLogic.ResolveReadAccessCode`에서 한 현재 명부 snapshot의 ACCOUNT_RAW_READ·ACCOUNT_READ(또는 ALL)와 읽기 뒤 directory feature를 함께 확인한다. 일반 `ReadAccessCode`도 같은 정책을 사용하며, 최종 읽기 중 전체 조회 권한·기능이 중단되면 diagnostic metadata를 공개하지 않고 해당 상세 snapshot을 제거한다. 일반 분류/페이지 REUSE는 같은 대상 스냅샷을 사용하고 수동 FORCE 성공은 실제 저장본을 다시 읽어 새 스냅샷/세대를 게시한다. 실패는 이전 행·성공 시각을 유지한다. 목록 AUTO는 기존 요약/확정 저장 알림과 제한된 미확인 계정 재시도이며 모든 계정의 원본 도메인을30초마다 재조회하지 않는다. 정확 ProfileCode의 차가운 조회는 해당 계정1개만 확인한다. 권한·원문·저장/영수증 경계는 유지한다.
  - `OperatorAccountPresenterLogic.Missing`은 실제 없는 값/nil marker를 조회 미확인 문구로 표시한다. gold의 READ 표시를 다른 wallet balance의0 근거로 사용하지 않는다. summary/public row가 생략한 지갑 필드는 missing filter와 같은 의미를 유지하며, 저장된0·빈 보유 목록의 실제0 count·숫자 grouping·기존 localization key와 호출 signature는 유지한다. 표시 수정은 계정 원문이나 요약 저장 형식을 바꾸지 않는다.
  - 자산 회수 미리보기 및 실행: `RequestPreviewOperatorAssetAction(payloadJson, requestId)`, `RequestCommitOperatorAction(payloadJson, clientActionId)`
  - 개인 보상 미리보기 및 발송: `RequestPreviewOperatorCompensation(payloadJson, requestId)`, `RequestCommitOperatorCompensation(payloadJson, clientActionId)`, `RequestGetOperatorCompensationStatus(payloadJson, requestId)`. 상태 요청은 `{targetProfileCode, deliveryId}`이며 `OperatorCompensationMailLogic.StatusForActor`가 프로필 조회와 큐 읽기 뒤 `GENERAL_MAIL_WRITE`·`OPERATOR_COMPENSATION_MAIL_ENABLED`를 다시 확인한다. 권한·기능 철회 뒤에는 배달 상태를 반환하지 않고 큐·영수증도 변경하지 않는다.
  - 자산 복원 미리보기 및 실행: `RequestPreviewOperatorRestore(payloadJson, requestId)`, `RequestCommitOperatorRestore(payloadJson, clientActionId)`, `RequestRestoreOperatorAssets(payloadJson, clientActionId)`
  - 작업 조회·취소·재개: `RequestGetOperatorOperation(operationId, requestId)`, `RequestCancelOperatorOperation(operationId, clientActionId)`, `RequestResumeOperatorOperation(operationId, clientActionId)` (재개 및 영수증 조정, RPC 158). 개별 작업·감사 상세·감사 목록은 `OperatorOperationLogic.ResolveAuditRead`의 같은 self/all 범위 판정으로 조회 전과 응답 전 현재 권한을 확인한다. 다른 행위자의 작업은 all 권한을 유지해야 한다. 참조 추가·삭제·최초 생성의 `OperatorOperationStorageLogic.ReadInbox`는 기존 `DE_OPERATOR_INBOX` v1의 대상과 연속 문자열 작업 ID 목록을 검증한다. 읽기 실패·미지원 버전·대상/목록 불일치는 원본을 보존하며 저장하지 않는다. 기존 writer가 생략한 빈 `operationIds` 분기는 호환 유지하고, 유효 v1의 나머지 필드·대기 작업·영수증 참조는 재저장 후 재조회에도 유지한다. CAS 충돌 재시도마다 최신 문서를 다시 검증한다.
  - 인박스 소비도 같은 `ReadInbox` 경계를 사용한다. `OperatorOperationRecoveryLogic`의 로그인/원격 hint와 `OperatorAccountResetLogic.FindOpenReset`·로그인 복구는 미지원·손상·대상이 다른 참조를 작업으로 해석하지 않는다. `OperatorOperationLogic.EnsureInbox`도 기존 id가 목록에 있다는 이유로 문서 검증을 건너뛰지 않는다. 초기화 로그인은 기존 FailLoad 경로를 유지하여 잘못된 인박스 뒤 저장/게임 요청을 열지 않는다. 기존 v1/빈 분기·기능 차단·업무 Busy·영수증/작업 본문은 보존한다. 일반 복구의 LOGIN_RECOVERY completed 로그는 pcall 실행 성공 여부를 나타내며, 각 작업의 저장 완료는 별도 작업/영수증 상태로 확인한다.
  - 작업 저장 경계의 `IsSupportedRecordForKey`는 `op:<id>`에 대해 기존 DE_OPERATOR_OPERATION v1 envelope와 저장 키/id 일치를 읽기·WriteNew·Transition에 공통 적용한다. 미지원 버전·다른 종류·키와 다른 id는 RECORD_INVALID로 거절해 원문을 작업으로 해석하거나 신규 저장/CAS하지 않는다. 유효 v1의 나머지 필드·진행 상태·영수증/보상 참조·확장 false 값과 중복 생성 확인은 유지한다. opmail·인박스 등의 문서는 기존 전용 코덱/검증 경계를 유지한다.
  - 감사 이력 조회: `RequestListOperatorAudit(queryJson, requestId)`, `RequestGetOperatorAuditDetail(auditId, requestId)`. 저장 경계 `OperatorAccountAuditStorageLogic.ReadOperationPhase`가 미존재·실패·검증된 기록을 구분하고, `ReadOperation`은 기존 schemaVersion 1의 INTENT·EXECUTION_PREPARED·RESULT(RECLAIM/RESTORE/QUEUE/MAIL_DELIVERED/RESET)을 조립한다. 목록의 `MergeOperationRecord`와 상세는 같은 `SelectOperationResult` 규칙을 사용한다. 보상 우편은 저장된 UNCONFIRMED→QUEUE_CONFIRMED→DELIVERED 증거를 선택하므로 페이지 순서나 UTC 시각 역전으로 전달 완료가 큐 등록으로 되돌아가지 않는다. QUEUE만 있으면 접수 상태이며 수령 완료를 추정하지 않는다. 작업별 실제 결과 키를 먼저 읽고 기존 결과 키 fallback도 유지한다. 선택 단계의 실제 미존재만 허용하며 계정 초기화의 기존 RESULT:RESET도 백업·영수증 참조를 포함한 완료 기록 그대로 반환한다. 읽기 실패·손상·미지원 형식·행위자/작업/단계 불일치는 `AUDIT_UNAVAILABLE`로 반환하고 부분 상세를 성공으로 표시하지 않는다. 읽은 원본과 저장 키·영수증은 변경하지 않으며, 읽기 뒤 감사 권한을 다시 확인한다.
  - 폼 실행 (이벤트·공지·우편·기능): `RequestExecuteOperatorForm(payloadJson, clientActionId)`. `OperatorCommandLogic.Finish`는 일괄 우편 `opsbulk list/status`의 마지막 결과 감사 대기 뒤 `GENERAL_MAIL_WRITE`를 재검증한다. 철회·인증 실패 시 작업 상세·목록을 제거하되 감사 식별자와 기록 상태는 보존하며, 이미 적용된 변경 작업의 확정 결과를 실패로 바꾸지 않는다.
  - 일괄 우편 step의 `OperatorBulkMailLogic.ResolveFrozenPayload`는 현재 템플릿과 승인된 사본의 일치·첨부·유료/무료 재분류를 대상 예약 전에 검증한다. 실패한 재분류를 원본 첨부로 대체하지 않으며 PENDING 작업 원문과 deliveryId를 유지한다. 검증된 payload만 기존 UNKNOWN CAS 예약→현재 권한/기능 확인→QueueFrozen→결과 CAS를 진행한다. 발송 ACK와 보존 증거 reconcile은 같은 `CompleteIfQueued` 불변조건으로 모든 대상이 QUEUED일 때만 COMPLETE로 바꾼다. 불확실 결과·영수증·재시도 계약 및 QUEUED와 수령 완료의 구분은 유지한다.
  - 문의 작업의 `OperatorCaseManagementLogic.Execute`는 저장 결과와 결과 공개권한을 구분한다. 읽기·목록은 권한 철회 후 반환하지 않는다. create/update의 저장 대기 중 권한이 철회되어도 ACK 또는 미확정 저장 결과를 권한 실패로 바꾸지 않으며, 보고는 감사 연결용 id·revision·status로 제한해 문의 원문을 공개하지 않는다. 기존 문의 v1 문서·history·CAS와 쓰기 직전 권한 검증은 유지한다.
  - 게임 업무 제한의 `OperatorRestrictionLogic.Load`는 `IsPolicyDocument`에서 공유 v1 profiles 사전 전체·정책 버전/revision·규칙 사전/만료 시각 타입을 검증한다. 배열을 사전으로 해석하거나 다른 계정의 손상 정책을 포함한 문서를 정리·CAS하지 않는다. 미지원/손상 원문은 보존하고 저장소 실패는 미존재로 초기화하지 않는다. 생략된 빈 profiles seed, 기존 유효 정책/확장 필드, 만료 정책 정리·캐시 전파·최초 선출/CAS·현재 권한 계약은 유지한다. MSW 접속/계정 세션에 제약을 추가하지 않는다.
  - 운영 연결 설정의 `OperatorConnectionStorageLogic.Read`는 `DecodeConfiguration`에서 빈 신규 설정과 기존 JSON 객체를 구분한다. 파싱 실패·잘못된 소비 필드 타입·명시된 미지원 버전은 CONNECTION_STORAGE_READ_FAILED로 중단하여 상태 확인·검증·저장에서 빈 설정으로 처리하지 않는다. 기존 무버전 설정을 유지하며 SAVE는 해당 객체의 소유 필드만 갱신해 확장 필드·false 값을 보존한다. 기존 고정 collector·HTTP 검증·SECURITY_ADMIN/기능 권한·감사·조건부 저장/재확인·비밀값 미공개 계약은 유지한다.
  - 계정 내보내기: `RequestBeginOperatorAccountExport(exportConfigJson, clientActionId)`, `RequestGetOperatorAccountExportPart(exportId, partIndex, requestId)`. `OperatorDataExplorerLogic.Run`은 일반 읽기와 archive 시작 모두의 요청 권한·사용자 읽기 간격·Busy·예외 정리·최종 권한 확인을 소유한다. Busy는 최종 명부 확인이 끝난 뒤 해제한다. 직접 `StartArchive`도 같은 진입점으로 위임하며 `PrepareArchive`는 기존 설정/공용 읽기 간격·scanId/한도 검증과 진행 정보 생성만 담당한다. 권한 철회·예외에는 새 보관 진행 정보를 폐기하고 공개하지 않는다. 기존 읽기 허용 범위·고정 scanId·진행 DTO·전송 ACK·계정 원문·기능 차단은 유지한다.
  - 계정 초기화 (`ACCOUNT_RESET`, SECURITY_ADMIN 전용): `RequestPreviewOperatorAccountReset(payloadJson, clientActionId)` — `{targetProfileCode, scopes[], reason, caseId}`로 영역별 영향만 계산(RPC 167), `RequestCommitOperatorAccountReset(payloadJson, clientActionId)` — `{previewId, confirmProfileCode, acknowledgeHighRisk}`, 재입력한 ProfileCode가 검토 대상과 같아야 작업을 기록하고 대상의 다음 로그인에 적용(RPC 168). 상태 확인·취소는 위 `RequestResumeOperatorOperation`·`RequestCancelOperatorOperation`이 RESET 작업을 `OperatorAccountResetLogic`으로 넘긴다.
  - `OperatorAccountResetPreparationLogic.RequireStoredActor`는 서버 작성 작업의 신원으로 현재 명부 권한을 확인하고, 명부 읽기 이후에도 초기화 기능 gate를 확인한다. 온라인 사전 백업·오프라인 재개·최종 계정 적용이 같은 verdict를 사용하므로 읽기 대기 중 중단된 기능으로 새 초기화를 적용하거나 실패 작업을 재개하지 않는다. 이미 저장된 영수증의 완료 복구·백업 ACK·UoW/CAS·기존 작업 형식은 유지한다.
  - 초기화 선택의 `OperatorAccountResetScopeLogic.Resolve`는 전체 입력이 연속 배열인지 먼저 확인하여 객체 필드·sparse/fractional scope를 일부 선택으로 해석하지 않는다. 잘못된 container는 RESET_SCOPE_INVALID이며, 기존 nil/빈 선택의 RESET_SCOPE_EMPTY·unknown ID 목록·중복 제거·ROSTER/INVENTORY 의존 추가·ALL 순서는 유지한다. invalid 선택은 preview의 계정/백업 읽기 전에 거절하고 선택 원문이나 저장 기록을 변경하지 않는다.
  - `OperatorOperationLogic.RequireStoredReclaim`은 저장된 회수 작업의 현재 기능 gate·명부 권한을 함께 확인하며 명부 읽기 뒤 gate도 재확인한다. `ApplyReserved`의 첫 검증과 실행 준비 감사 뒤 최종 검증에 같은 계약을 적용하므로 대기 중 중단된 기능으로 새 계정 효과를 적용하지 않는다. 이미 확정된 회수 영수증은 새 효과 없이 기존 완료 복구로 처리하며, 장착/작업 해제·환급 없음·UoW 롤백·감사/저장 계약은 유지한다.
  - `RequireReclaim`도 현재 인증 명부를 한 번 읽어 모든 품목 권한을 함께 확인한다. 복원/미리보기는 서로 다른 시점의 단일 품목 권한을 합치지 않으며 읽기 뒤 기능 gate를 확인한다. `CheckReclaimCapabilities`는 로컬·저장된 행위자의 동일한 품목별 정책을 담당하고 추가 명부 읽기를 하지 않는다. 기존 ALL·역할/legacy capability·공개 OPERATOR_FORBIDDEN 응답, 복원 영수증·혼합 자산 UoW/롤백은 유지한다.
  - `OperatorAssetMutationLogic.Apply`는 현재 detached copy에 대해 재검증한 plan의 changes로 효과를 적용하고 같은 changes를 영수증/UoW 호출자에 반환한다. 이전 plan의 다른 수량으로 효과를 적용하면서 검증 수량을 결과로 기록하지 않는다. 기존 일치하는 plan·0 수량 stack 제거·현재 잔액 shortfall 거절·실패 시 copy 보존·버전/영수증/저장/환급 정책은 유지한다.
  - 복원의 `ReadRestoreReceipt`는 `ReadEffectReceipt`가 파싱·binding 검증한 동일 기록을 사용하고, committed changes 전체가 한도 내 연속 배열인지 확인한 뒤 각 품목을 소비한다. sparse/object 변경 목록을 일부만 복원하지 않는다. 출시된 v1 dense 목록·혼합 품목·원본/확장 false·저장 실패/미존재 구분은 유지하며 읽기 검증은 원문을 재작성하지 않는다.
- 게임 내 고객 문의 접수 및 조회 (`SupportInquiryUI`):
  - `RequestSubmitSupportInquiry(category, content, incidentDetails, consentIntegration, clientActionId)`: 서버 유효성 및 호출 제한(계정당 30초, 분당 2회)을 검증하고 문의를 접수한다.
  - `RequestListSupportInquiries(requestId)`: 내 접수 문의 목록을 조회한다.
  - `RequestReadSupportInquiry(inquiryId, requestId)`: 특정 문의 상세 및 처리 상태를 조회한다.

### 5.11 무한의탑 (2026-10-23)

모두 `GameRequestBridgeInfiniteTowerLogic`의 서버 요청이며 결과는 `REQUEST_RESULT`(clientActionId 왕복, `payloadJson.data`)로 돌아온다.

- `RequestPrepareInfiniteTower(floor, squadId, requestId)`: 조회. `squadId`는 대원 선택에서 확정한 소대다(빈 값이면 활성 소대). 지금 깨야 할 층인지 확인하고 몬스터 배치만 담은 준비 리플레이를 돌려준다. 저장하지 않는다.
- `RequestStartInfiniteTower(floor, squadId, cellsJson, clientActionId)`: 변경. 지정 소대와 배치 칸(왼쪽 칸만, 중복 불가)을 검증하고 서버에서 전투를 시뮬레이션한다. 승리면 진행 기록과 층 보상을 한 UoW로 저장(`INFINITE_TOWER_CLEAR`)한다. 응답의 `rewards`는 실제로 지급한 보상만 담는다(진행 초기화 뒤 다시 깬 층은 빈 목록). 패배·시간 초과는 저장하지 않는다. 대표 거절 코드: `TOWER_FLOOR_ALREADY_CLEARED`·`TOWER_FLOOR_NOT_CURRENT`·`TOWER_FLOOR_NOT_OPEN`·`SQUAD_INVALID`.
- `RequestInfiniteTowerEditor(action LOAD|SAVE, payloadJson, requestId)`: Maker 플레이 전용 층 편집. 공개 플레이는 `EDITOR_MAKER_ONLY`로 거절하며 계정 데이터를 건드리지 않는다.


## 6. 오류와 복구

### 임무·업적 및 원정대 프로필 요청

- `RequestGetObjectives(requestId)`: 일일 점수·구간 보상·업적의 서버 진행도를 조회한다. 조회 중 출석 처리의 저장 장애로 계정 준비 상태가 해제되면 목표 스냅샷을 생성하지 않고 `LOAD_NOT_READY`를 반환한다.
- `RequestClaimObjective(objectiveId, clientActionId)`: 수령 가능한 개별 보상을 한 번 지급한다. 일일임무 자체의 점수 적립에는 수령 요청이 필요 없다.
- `RequestClaimObjectiveChoice(objectiveId, choiceId, clientActionId)`: 선택형 업적 보상을 개별 수령한다. 현재 선택형 업적은 없으며(첫 탐험 업적은 2026-10-02부터 고정 보상이라 `RequestClaimObjective`·일괄 수령으로 받고, 선택을 보내면 `OBJECTIVE_CHOICE_NOT_ALLOWED`) 데이터에 후보가 생기면 임무 행에서 고른다. 서버는 후보 ID·아이템·수량을 카탈로그로 검증하고 실제 지급과 업적·기존 수령 기록을 같은 UoW로 저장한다. 누락/허용되지 않은 선택은 `OBJECTIVE_CHOICE_REQUIRED`/`OBJECTIVE_CHOICE_INVALID`이며 클라이언트가 지급량을 정하지 않는다. 별도 첫 탈출 보상 팝업/RPC를 복구하지 않는다.
- `RequestClaimAllObjectives(kind, clientActionId)`: 현재 탭의 수령 가능 항목을 검증하고 성공분을 한 번의 UoW로 저장한다. 개별 검증 실패는 부분 성공으로 반환하지만 최종 저장 실패는 전체 롤백·수령 0건이다.
- `RequestMarkIntroCardSeen(cardKey, requestId)` (`GameRequestBridgeTutorialLogic`): 첫 진입 안내(그 화면의 도움말 필름)를 탭해 닫았음을 `Resources.tutorialState.seenCards[cardKey]=true`로 저장한다. 화면을 떠나 닫힌 경우에는 보내지 않는다(필름이 2.5초 이상 떠 있었으면 보낸다, 2026-10-12). 클라이언트는 서버가 확인할 때까지 하나씩 2.1초 간격으로 재전송하고 8초 무응답은 버려진 것으로 본다(카드당 최대 5번). `FeatureIntroCardData`에 없는 카드는 거부하고, 이미 저장된 카드는 `ALREADY_SEEN`으로 성공 응답한다. 결과 Action은 `TutorialIntroCard`이며 rate limit 행은 `RequestRateLimitData.RequestMarkIntroCardSeen`이다.
- 선택이 필요한 업적은 일괄 수령에서 건너뛰며, 자동으로 후보를 선택해 지급하지 않는다. 조회 DTO는 `rewardChoices`와 `selectedChoiceId`를 제공한다.
- `RequestGetExpeditionProfile(requestId)` / `RequestSetExpeditionProfile(...)`: 계정 이름·마크 조회와 변경이다.
- `RequestAcknowledgeExpeditionLevel(level, clientActionId)`: 서버가 이미 부여한 레벨의 안내 확인만 저장한다. XP·레벨·에너지를 추가 지급하지 않는다.
- `RequestPurchaseEnergy(bundles, clientActionId)`: `GameRequestBridgeSessionLogic` 소유. 1~1000묶음을 받아 묶음당 차원결정 `ENERGY_PURCHASE_CRYSTAL_COST`를 차감하고 에너지 `ENERGY_PURCHASE_AMOUNT`를 Resources UoW 한 번에 지급합니다. 보유 상한 `ENERGY_HOLD_MAX`를 넘는 수량은 `ENERGY_HOLD_LIMIT`(가능 묶음 `maxBundles` 포함), 차원결정 부족은 `RESOURCE_LOW_dimension_crystal`로 거절합니다. `energy-purchase:<clientActionId>` 영수증으로 재전송은 중복 지급하지 않으며, 응답 `hud`는 RESOURCE_HUD와 같은 gold·energy·wallet과 구매 규칙(`energyPurchase`)을 담습니다.

### 실패 응답과 무응답

| code 계열 | Client 처리 |
|---|---|
| AUTH / NOT_OWNER | mutation 중단, 소유 snapshot 재조회 |
| LOAD_NOT_READY | loading 유지 후 bounded 재조회(같은 ID 최대 2회·25초). 그 뒤 서버 준비 완료 알림이 오면 아직 계정 스냅샷을 받지 못한 클라이언트만 새 Load 1회를 보낸다 |
| RATE_LIMITED / 요청 무응답 | 응답이 있으면 실패 안내. 서버 admission·큐 초과는 무응답 종료도 가능하므로 공통 세션의 만료·재조회 복구로 처리 |
| INVALID_PAYLOAD / INVALID_ACTION | 현재 화면 유지, 서버 상태 재조회 |
| VERSION_STALE | 최신 version과 가능한 행동으로 다시 렌더링 |
| ACTION_DUPLICATE | 기존 결과 사용, 재적용 금지 |
| RUN_BUSY / JOB_BUSY | 중복 입력 차단 |
| STORAGE_UNAVAILABLE | 성공 표시 금지, 저장 상태 확인 후 재시도 |

timeout 뒤 mutation을 새 action ID로 자동 반복하지 않는다. 먼저 서버 snapshot을 조회해 기존 요청의 적용 여부를 확인한다.

각인·임무/업적·출정은 `UIScreenRequestSessionLogic`의 방문별 operation/actionId 매칭과 12초 만료를 사용한다. 만료 후 자동 조회는 `UIScreenRequestSessionLogic.AutomaticRecoveryReadLimit`(2회)까지만 복구하며, 실패가 지속되면 오류/재진입 상태로 멈춘다. 정상 snapshot을 확인하기 전에는 변경 입력을 허용하지 않는다. 출정은 조회 ID 외에 `DISPATCH_OVERVIEW`/`DISPATCH_MEMBERS` 범위도 검증한다. 화면 닫기는 응답 소유권을 끝내며 이미 시작한 서버 작업을 취소하지 않는다.

## 7. 탐험 권위

- 수동 명령 한 번은 다음 사용자 선택, replay, 미니게임, 조우, 정산 중 하나의 정지점까지 진행한다.
- 자동 탐험은 출전 시 고정한 소대·던전·경쟁 소대 snapshot으로 전체 진행을 계산한다.
- 다른 소대는 공개 사용자 snapshot과 생성 snapshot을 섞어 구성한다.
- 전투와 이동 판정은 Client frame, 애니메이션 완료, UI 버튼 상태에 의존하지 않는다.

### 7.1 공통 저장 진단 관측

`DiagnosticLogLogic.BeginStorageObservation`의 `DIAGNOSTIC_STORAGE_BUCKET_LIMIT`는 일반·`OTHER` 버킷을 합친 총수에 적용한다(기본 128, 적용 범위 16~256). 새 버킷의 할당 경계에서 상한을 확인하므로 지원 메서드 종류가 overflow 예약 수를 넘어도 총수가 증가하지 않는다. 상한에 도달하면 새 관측은 `nil`이며 기존 버킷의 관측은 계속 누적한다. `FinishStorageObservation`은 `nil`을 허용하며 실제 저장 호출·결과·재시도·입장 정책은 바꾸지 않는다. 관측은 메모리 내 추정치로서 실제 플랫폼 잔액을 주장하지 않고, 저장 형식·키·영수증을 변경하지 않는다.

## 8. 검증 기준

- 다른 사용자가 Player Bridge를 호출했을 때 상태가 변하지 않는지 확인한다.
- 같은 action 재전송과 stale version이 이중 진행·이중 지급을 만들지 않는지 확인한다.
- 수동 1개 제한과 소대별 자동 탐험이 동시에 올바르게 적용되는지 확인한다.
- live 자동 작업 취소 후 슬롯이 해제되고 시작 에너지가 환불되지 않는지 확인한다. 저장 실패 시 체크포인트가 보존되어야 한다. 기존 비-live 작업의 취소 호환은 유지한다.
- result payload와 로그에 ProfileCode, seed, 전체 저장 JSON이 없는지 확인한다.

치료 즉시완료는 `RequestInstantCompleteClinicJob(bridge, jobId, clientActionId)` → `FacilityJobApplicationLogic.InstantCompleteClinicJob`을 사용한다. 비용·시각은 서버 권위이며 별도 요청 제한을 적용한다.
