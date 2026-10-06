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

공개 Server RPC와 `RequestRateLimitData`의 functionName/logicName 집합을 `audit_security_hardening.cjs`가 대조한다. 고정 개수보다 실제 선언과 정책의 누락·중복 없는 일치가 계약이다. `RequestExchangeDimensionFragments`는 Character bridge의 정책에 등록되어 있다. Maker 시작 테스트 요청 `RequestStartupSmokeAfterLoad(bridge)`도 Session bridge에서 소유권·요청 경계·계정 직렬화를 거치며, 내부 `TestingFixtureRunnerLogic.ScheduleStartupSmokeAfterLoad`는 ServerOnly다. 정책 미등록 요청은 공통 진입부에서 거절한다. 상세 검증 범위는 [차원 침략 작업 기록](../plan/Dimensional_Invasion_20260912.md)을 따른다. RequestPlacement는 GameRequestBridgeExplorationLogic의 Server RPC이며, GameRequestBridgeComponent:ApplyPlacement는 ServerOnly 내부 메서드다.

기본 예산은 총량 80회/초당 40회 충전과 CSV의 함수별 예산이다. 값은 token bucket 용량/충전율이며 동시 실행 개수나 분당 저장 크레딧을 뜻하지 않는다. native 등록과 서버 로컬 제한을 함께 사용하고 대기열은 계정당 16개로 제한한다.

준비된 계정의 RPC 실행은 `PlayerSaveCoordinatorComponent.RunAccountOperation`을 통과한다. 월정액·출석 타이머와 유료 구매 콜백도 같은 계정 작업 경계를 사용하며 외부 저장 대기와 롤백이 끝날 때까지 점유한다. 로그인 훅은 `RequestReady=false`인 bootstrap 구간에서 완료한다. 자동 저장은 작업 점유 중 실행하지 않는다.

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
- 성장 선호는 스카우트 화면에서 `RequestSetScoutPreference`로 변경한다. `RequestAcceleratePromotionJob`은 RUNNING 승급에 시간가속기 1장을 소비해 완료 시각을 당기고 PendingJobs·Resources를 한 번에 원자 저장한다(보유 부족 시 무차감 거절). 교관 해제 API는 남아 있으나 치료소에는 해당 버튼이 없다.
- 승급 성격 선택: `RequestResolvePromotionChoice(characterId, decision, clientActionId)`로 승급 완료 후 추첨된 성격 후보에 대해 기존 성격 유지(`KEEP`) 또는 새 성격 적용(`APPLY`)을 확정한다. 팝업은 `PromotionPersonalityPopup`이 소유한다.
- 보유 스킬 조회 및 슬롯 변경: `OPEN_CHARACTER_SKILLS` 화면 라우트로 `SkillLoadoutUI`를 열고, 일반 슬롯 스킬석 장착은 `RequestUseSkillStone(characterId, skillId, targetSlot, clientActionId)`을 호출한다. 정비하기 대원 상세의 고유 슬롯 교체(무료)는 `RequestEquipUniqueSkill(characterId, skillId, clientActionId)`을 호출하며, 전투 준비 화면의 고유 슬롯은 조회만 가능하다.
- 5번 슬롯의 보유 고유스킬 무료 장착은 `RequestEquipFifthSlotUniqueSkill(bridge, characterId, skillId, expectedVersion, clientActionId)`을 호출한다. 서버는 4차 승급·보유 여부·중복·버전·탐험/시설 작업 잠금을 검증하고 실제 교체만 숙련도를 초기화한다. 기존 환급은 Inventory와 Characters를 함께 저장하며 실패하면 함께 되돌린다.
- Maker 전용 스킬 시연실: `OPEN_SKILL_SHOWCASE` 라우트로 `SkillShowcaseUI`를 연다.
- 방출 견적과 방출 확정
- 이름·외형·성격·교관 성향 변경
- 스킬 선택/교체, 창고(소모품·재료·스킬석) 아이템 사용, 부상 치료
- 차원 결정 파편 교환: `GameRequestBridgeCharacterLogic.RequestExchangeDimensionFragments(bridge, clientActionId)` → `ResourceExchangeApplicationLogic.ExchangeDimensionFragments(owner, clientActionId)` → `operation=ExchangeDimensionFragments`. 클라이언트는 비용·지급 수량을 제출하지 않는다. 서버가 파편 100개를 차감하고 결정 1개를 지급하며, 부족하면 `DIMENSION_FRAGMENT_INSUFFICIENT`를 반환한다. `Resources` UoW와 `dimension-fragment-exchange:<clientActionId>` 기록으로 중복 적용을 막고 결과 snapshot으로 잔액을 갱신한다. 선택 캐릭터는 필요하지 않다. 재시도는 현재 자원 버전으로 무변경 성공하며 저장 실패 시 두 잔액과 영수증을 함께 복구한다.
- 장비 3소켓 마법각인:
  - `RequestPrepareChaosEngraving(characterId, equipmentSlot, targetSocketIndex, clientActionId)`: 혼돈의 마법각인 주문서를 1개 소비하여 지정 소켓에 새로운 옵션·수치 후보를 추첨하고 서버에 임시 보관(Pending)합니다.
  - `RequestResolveChaosEngraving(decision, clientActionId)`: 보관 중인 혼돈 각인 후보에 대해 이전 옵션 유지(`KEEP`) 또는 새 옵션 적용(`APPLY`)을 확정합니다.
  - `RequestApplyTargetedEngraving`: 호환용 요청 식별자만 유지하며 `ENGRAVING_SCROLL_RETIRED`로 거절합니다. 각인 부여는 혼돈 prepare/choice 경로를 사용합니다.
  - `RequestApplyEngravingRefine(characterId, equipmentSlot, targetSocketIndex, protectDowngrade, clientActionId)`: 마법 각인 정제석으로 기존 옵션을 유지한 채 9분위 수치를 다시 굴립니다. 기본 재설정은 10,000메소, `protectDowngrade=true`인 보호 재설정은 총 50,000메소를 소비합니다. 보호 재설정은 기존 수치보다 낮은 수치가 나오지 않도록 보장합니다.
  - 마법각인 및 정제는 100% 성공하며 장비 파괴가 없습니다. 혼돈 각인은 이전/신규 선택권이 주어지며, 정제석은 강등 방지 체크 시에만 하락 방지가 보장됩니다.

탐험 중인 대원은 충돌하는 변경을 거절한다.

이름 변경은 서버가 이름 검증을 통과한 뒤 `rename_token` 1개를 차감하고 Characters·Resources를 한 unit of work로 저장한다. 잔여 변경권이 없으면 `RESOURCE_LOW_rename_token`으로 거절한다. 외형 변경의 `appearance_token`과 동일한 멱등 규칙을 사용하므로 같은 `clientActionId` 재시도는 중복 차감하지 않는다.

### 5.5 이적시장·우편함

- 시장 명단 조회
- 캐릭터 방출 등록
- 입찰과 escrow 처리
- 마감 정산과 소유권 이전
- 우편 조회와 읽음 처리

방출자는 고정 방출 보상만 받고 낙찰금은 받지 않는다. 입찰·환불·낙찰은 서버 저장이 확인된 뒤 Client에 표시한다. 입찰은 clientActionId를 계정·매물·금액 지문에 결합하고 서버 발급 operationId로 전역 결정과 대조한다. 저장 응답이 불확실하면 미해결 상태를 유지해 로그인 또는 다음 시장/우편 조회에서 복구한다. 다른 매물·금액으로 같은 ID를 재사용하면 거절한다. 차감 전 용량 초과는 의도 생성 없이 MARKET_STORAGE_CAPACITY로 반환한다. 차감 후 시장 버전이 바뀌면 기존 전역 결정을 우선 대조하고, 결정이 없을 때 과거 CAS가 반영될 수 없음을 확인해 보상한다. 복구되지 않은 방출 예약은 자기 계정의 확정 outbox와 대조해 정리한다.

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
- `RequestSetDisplaySettings(bridge, reducedMotion, requestId)`: 감소 모션만 `Resources.displaySettings`에 저장한다. 접근성 값을 `audioSettings`에 섞지 않는다.
- 두 요청 모두 sender/rate limit/tracked `requestId`를 거치며 실패 시 서버 snapshot으로 화면을 복구한다.

### 5.9 원정대 리그

- `RequestGetLeague(requestId)`: 현재 리그 순위표 12팀 스냅샷, 진행권 잔액, 보유 상한, 남은 일일 충전 횟수, 경기 가능 여부, 미확인 정산 유무를 조회합니다.
- `RequestGetLeagueEntry(requestId)`: 출전 대원 3명 선택을 위한 후보 대원 목록과 상대 11팀의 고정 출전 로스터 정보를 조회합니다. 열린 수동 경기와 일치하는 CLAIMED run·COMPLETE settlement cargo가 저장돼 있으면 시즌 처리 전에 리그 결산 대기를 복구하여 기존 정산 화면으로 연결합니다. 보상·진행권·run을 다시 만들지 않으며 HOME의 `RequestGetLeague`에는 이 복구가 없습니다.
- `RequestRechargeLeagueTicket(clientActionId)`: 보유 상한(10장, 충전 후 보유량 기준) 및 일일 충전 한도(3회)를 검증하고 그날 충전 횟수에 따른 차원 결정(1·2·3개)을 지갑에서 원자적으로 차감한 뒤 리그 진행권 5장을 추가 지급합니다.
- `RequestStartLeagueMatch(rosterJson, autoProgress, clientActionId)`: 출전 대원 3명과 진행 스택(수동/자동)을 검증하고 새 경기일 때만 진행권 1장을 소모하며, `progressMode`를 포함한 `pendingMatch`를 저장합니다. 수동은 후속 `StartRun`으로 ActiveRun을 생성하고, 자동은 ActiveRun 없이 자동 파견 화면 계약을 반환합니다. 이미 열린 경기의 시작 재요청은 `LEAGUE_MATCH_ALREADY_OPEN`으로 거부하며 완료 정산의 복구·확인은 유지합니다.
- `RequestAcknowledgeLeagueSettlement(settlementId, clientActionId)`: 경기 완료 후 2단계 연출(매치 결산 → 12팀 순위 변동)이 끝난 정산 결과를 클라이언트가 확인(ACK)하고, `pendingSettlement`를 해제하며 시즌 종료 라운드일 경우 롤오버를 진행합니다.

### 5.10 운영자 관리 워크스페이스 및 고객 문의

- `RequestGetOperatorCandidates(prefix, requestId)`: 운영자 권한을 검증하고 등록된 허용 명령어 키워드 및 자동완성 후보 목록을 반환합니다.
- `RequestExecuteOperatorCommand(commandText, clientActionId)`: 운영자 권한을 검증하고 허용된 화이트리스트 명령어를 서버에서 실행합니다 (`tutorialreset`, `leagueticket` 등).
- `OperationsAdminUI` (L 화면) 워크스페이스 RPC:
  - 계정 디렉터리 및 상세: `RequestListOperatorPlayers(queryJson, requestId)`, `RequestGetOperatorPlayerDetail(targetProfileCode, requestId)`
  - 자산 회수 미리보기 및 실행: `RequestPreviewOperatorAssetAction(payloadJson, requestId)`, `RequestCommitOperatorAction(payloadJson, clientActionId)`
  - 개인 보상 미리보기 및 발송: `RequestPreviewOperatorCompensation(payloadJson, requestId)`, `RequestCommitOperatorCompensation(payloadJson, clientActionId)`, `RequestGetOperatorCompensationStatus(operationId, requestId)`
  - 자산 복원 미리보기 및 실행: `RequestPreviewOperatorRestore(payloadJson, requestId)`, `RequestCommitOperatorRestore(payloadJson, clientActionId)`, `RequestRestoreOperatorAssets(payloadJson, clientActionId)`
  - 작업 조회·취소·재개: `RequestGetOperatorOperation(operationId, requestId)`, `RequestCancelOperatorOperation(operationId, clientActionId)`, `RequestResumeOperatorOperation(operationId, clientActionId)` (재개 및 영수증 조정, RPC 158)
  - 감사 이력 조회: `RequestListOperatorAudit(queryJson, requestId)`, `RequestGetOperatorAuditDetail(auditId, requestId)`
  - 폼 실행 (이벤트·공지·우편·기능): `RequestExecuteOperatorForm(formId, actionType, payloadJson, clientActionId)`
  - 계정 내보내기: `RequestBeginOperatorAccountExport(exportConfigJson, clientActionId)`, `RequestGetOperatorAccountExportPart(exportId, partIndex, requestId)`
  - 계정 초기화 (`ACCOUNT_RESET`, SECURITY_ADMIN 전용): `RequestPreviewOperatorAccountReset(payloadJson, clientActionId)` — `{targetProfileCode, scopes[], reason, caseId}`로 영역별 영향만 계산(RPC 167), `RequestCommitOperatorAccountReset(payloadJson, clientActionId)` — `{previewId, confirmProfileCode, acknowledgeHighRisk}`, 재입력한 ProfileCode가 검토 대상과 같아야 작업을 기록하고 대상의 다음 로그인에 적용(RPC 168). 상태 확인·취소는 위 `RequestResumeOperatorOperation`·`RequestCancelOperatorOperation`이 RESET 작업을 `OperatorAccountResetLogic`으로 넘긴다.
- 게임 내 고객 문의 접수 및 조회 (`SupportInquiryUI`):
  - `RequestSubmitSupportInquiry(category, content, incidentDetails, consentIntegration, clientActionId)`: 서버 유효성 및 호출 제한(계정당 30초, 분당 2회)을 검증하고 문의를 접수한다.
  - `RequestListSupportInquiries(requestId)`: 내 접수 문의 목록을 조회한다.
  - `RequestReadSupportInquiry(inquiryId, requestId)`: 특정 문의 상세 및 처리 상태를 조회한다.


## 6. 오류와 복구

### 임무·업적 및 원정대 프로필 요청

- `RequestGetObjectives(requestId)`: 일일 점수·구간 보상·업적의 서버 진행도를 조회한다. 조회 중 출석 처리의 저장 장애로 계정 준비 상태가 해제되면 목표 스냅샷을 생성하지 않고 `LOAD_NOT_READY`를 반환한다.
- `RequestClaimObjective(objectiveId, clientActionId)`: 수령 가능한 개별 보상을 한 번 지급한다. 일일임무 자체의 점수 적립에는 수령 요청이 필요 없다.
- `RequestClaimObjectiveChoice(objectiveId, choiceId, clientActionId)`: 선택형 업적 보상을 개별 수령한다. 현재 선택형 업적은 없으며(첫 탐험 업적은 2026-10-02부터 고정 보상이라 `RequestClaimObjective`·일괄 수령으로 받고, 선택을 보내면 `OBJECTIVE_CHOICE_NOT_ALLOWED`) 데이터에 후보가 생기면 임무 행에서 고른다. 서버는 후보 ID·아이템·수량을 카탈로그로 검증하고 실제 지급과 업적·기존 수령 기록을 같은 UoW로 저장한다. 누락/허용되지 않은 선택은 `OBJECTIVE_CHOICE_REQUIRED`/`OBJECTIVE_CHOICE_INVALID`이며 클라이언트가 지급량을 정하지 않는다. 별도 첫 탈출 보상 팝업/RPC를 복구하지 않는다.
- `RequestClaimAllObjectives(kind, clientActionId)`: 현재 탭의 수령 가능 항목을 검증하고 성공분을 한 번의 UoW로 저장한다. 개별 검증 실패는 부분 성공으로 반환하지만 최종 저장 실패는 전체 롤백·수령 0건이다.
- `RequestMarkIntroCardSeen(cardKey, requestId)` (`GameRequestBridgeTutorialLogic`): 첫 진입 안내(그 화면의 도움말 필름)를 탭해 닫았음을 `Resources.tutorialState.seenCards[cardKey]=true`로 저장한다. 화면을 떠나 닫힌 경우에는 보내지 않는다. `FeatureIntroCardData`에 없는 카드는 거부하고, 이미 저장된 카드는 `ALREADY_SEEN`으로 성공 응답한다. 결과 Action은 `TutorialIntroCard`이며 rate limit 행은 `RequestRateLimitData.RequestMarkIntroCardSeen`이다.
- 선택이 필요한 업적은 일괄 수령에서 건너뛰며, 자동으로 후보를 선택해 지급하지 않는다. 조회 DTO는 `rewardChoices`와 `selectedChoiceId`를 제공한다.
- `RequestGetExpeditionProfile(requestId)` / `RequestSetExpeditionProfile(...)`: 계정 이름·마크 조회와 변경이다.
- `RequestAcknowledgeExpeditionLevel(level, clientActionId)`: 서버가 이미 부여한 레벨의 안내 확인만 저장한다. XP·레벨·에너지를 추가 지급하지 않는다.
- `RequestPurchaseEnergy(bundles, clientActionId)`: `GameRequestBridgeSessionLogic` 소유. 1~1000묶음을 받아 묶음당 차원결정 `ENERGY_PURCHASE_CRYSTAL_COST`를 차감하고 에너지 `ENERGY_PURCHASE_AMOUNT`를 Resources UoW 한 번에 지급합니다. 보유 상한 `ENERGY_HOLD_MAX`를 넘는 수량은 `ENERGY_HOLD_LIMIT`(가능 묶음 `maxBundles` 포함), 차원결정 부족은 `RESOURCE_LOW_dimension_crystal`로 거절합니다. `energy-purchase:<clientActionId>` 영수증으로 재전송은 중복 지급하지 않으며, 응답 `hud`는 RESOURCE_HUD와 같은 gold·energy·wallet과 구매 규칙(`energyPurchase`)을 담습니다.

### 실패 응답과 무응답

| code 계열 | Client 처리 |
|---|---|
| AUTH / NOT_OWNER | mutation 중단, 소유 snapshot 재조회 |
| LOAD_NOT_READY | loading 유지 후 bounded 재조회 |
| RATE_LIMITED / 요청 무응답 | 응답이 있으면 실패 안내. 서버 admission·큐 초과는 무응답 종료도 가능하므로 공통 세션의 만료·재조회 복구로 처리 |
| INVALID_PAYLOAD / INVALID_ACTION | 현재 화면 유지, 서버 상태 재조회 |
| VERSION_STALE | 최신 version과 가능한 행동으로 다시 렌더링 |
| ACTION_DUPLICATE | 기존 결과 사용, 재적용 금지 |
| RUN_BUSY / JOB_BUSY | 중복 입력 차단 |
| STORAGE_UNAVAILABLE | 성공 표시 금지, 저장 상태 확인 후 재시도 |

timeout 뒤 mutation을 새 action ID로 자동 반복하지 않는다. 먼저 서버 snapshot을 조회해 기존 요청의 적용 여부를 확인한다.

각인·임무/업적·출정은 `UIScreenRequestSessionLogic`의 방문별 operation/actionId 매칭과 12초 만료를 사용한다. 만료 후 조회로 복구하며 정상 snapshot을 확인하기 전에는 변경 입력을 허용하지 않는다. 출정은 조회 ID 외에 `DISPATCH_OVERVIEW`/`DISPATCH_MEMBERS` 범위도 검증한다. 화면 닫기는 응답 소유권을 끝내며 이미 시작한 서버 작업을 취소하지 않는다.

## 7. 탐험 권위

- 수동 명령 한 번은 다음 사용자 선택, replay, 미니게임, 조우, 정산 중 하나의 정지점까지 진행한다.
- 자동 탐험은 출전 시 고정한 소대·던전·경쟁 소대 snapshot으로 전체 진행을 계산한다.
- 다른 소대는 공개 사용자 snapshot과 생성 snapshot을 섞어 구성한다.
- 전투와 이동 판정은 Client frame, 애니메이션 완료, UI 버튼 상태에 의존하지 않는다.

## 8. 검증 기준

- 다른 사용자가 Player Bridge를 호출했을 때 상태가 변하지 않는지 확인한다.
- 같은 action 재전송과 stale version이 이중 진행·이중 지급을 만들지 않는지 확인한다.
- 수동 1개 제한과 소대별 자동 탐험이 동시에 올바르게 적용되는지 확인한다.
- live 자동 작업 취소 후 슬롯이 해제되고 시작 에너지가 환불되지 않는지 확인한다. 저장 실패 시 체크포인트가 보존되어야 한다. 기존 비-live 작업의 취소 호환은 유지한다.
- result payload와 로그에 ProfileCode, seed, 전체 저장 JSON이 없는지 확인한다.

치료 즉시완료는 `RequestInstantCompleteClinicJob(bridge, jobId, clientActionId)` → `FacilityJobApplicationLogic.InstantCompleteClinicJob`을 사용한다. 비용·시각은 서버 권위이며 별도 요청 제한을 적용한다.
