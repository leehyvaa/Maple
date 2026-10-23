# 장비 드롭·노드 전리품·영혼석 계획 (2026-10-22)

## 0. 확정된 결정 (사용자 지시)

| 항목 | 결정 |
|---|---|
| 몬스터 패퇴(ROUTED) 시 드롭 | 가방 첫 칸(보존 칸)은 기존대로 들고 귀환. 나머지 가방 칸과 대원 3명의 장착 장비는 패퇴한 노드에 떨어진다. |
| 드롭 예외 | 영혼석만 예외. 직업별 기본 장비·스타터 패키지 무기 등 모든 장비가 드롭된다. 스타터 패키지는 판매를 중지한다. |
| NPC 탐험대 | NPC도 패퇴하면 가방·장비를 떨어뜨리고, 드롭 노드에 도착하면 줍는다. 플레이어가 주운 NPC 장비는 정산에서 실제 계정 장비가 된다. |
| 탐험가방 | 최대 12칸. 같은 종류는 한 칸에 겹치고(수량 무제한), 장비는 1개당 1칸, 골드·광석 등 회수 자원도 종류별 1칸. 가득 찬 상태에서 얻는 것은 현재 노드에 떨어진다. |
| 던전 내 장비 교체 | 맵 화면 좌측 초상화 클릭 → 대원 장비창(무기·방어구·장신구). 가방 아이템을 드래그(또는 우클릭)해 장착·교체. 벗긴 장비는 가방으로, 가방이 차 있으면 노드로. |
| 영혼석 | 붉은(무기 자리)·푸른(방어구 자리)·녹색(장신구 자리) 3종. 대원마다 색별 1개씩 장착. 죽어도 드롭되지 않는 영구 아이템. 정비하기에서 갈아끼운다. 효과는 기존 마법각인과 같다. |
| 각인 이전 | 라이브 계정의 각인된 장비는 접속 시 각인을 같은 색의 **장착 해제된** 영혼석으로 옮긴다. |
| 창고 | 6탭 → 영혼석 포함 7탭. |
| 각인 탭 | 장비 각인 → 영혼석 각인. 주문서·정제석을 영혼석에 사용. 옵션 풀·티어·수치는 기존 장비 각인 그대로. |
| 빈 영혼석 | 제작소에서 제작. |

플레이어 탐험대는 런마다 하나(`manual.playerPartyId`)라서, 플레이어가 패퇴하면 런이 끝나 자기 드롭을 다시 줍지 못한다.
떨어진 플레이어 장비는 같은 런의 NPC가 주울 수 있고, 그 NPC를 약탈하면 되찾는다. 런이 끝나면 노드 전리품은 사라진다.

## 1. 현재 구조 요약 (조사 결과)

- 장비: `Inventory` 도메인(`PlayerInventoryComponent`, schemaVersion 2, `growthDataVersion` ≤ 3).
  `items[itemInstanceId]`(`EquipmentCatalogLogic:BuildInventoryItem`), `equippedByCharacter[characterId]={weapon,armor,accessory}`.
- 각인: `item.engravingSockets[1..3]={socketIndex,optionType,tier,value,occupied}`. 수치는 `optionType`+`tier`만으로 정해진다
  (`SkillEconomyCatalogLogic:ResolveValue`) — 장비 레벨과 무관하므로 영혼석으로 그대로 옮길 수 있다.
  계정 필드: `pendingEngravingChoice`, `inheritanceReceipts`, `legacyEngravingScrolls`.
- 전투 반영: `GetEquippedStatBonuses`(STAT_*) → 캐릭터 스탯, `BuildEquippedCombatBonuses`(나머지·각인 전투력) → `snapshot.equipmentBonuses`.
- 런 대원은 출발 시 스냅샷(`equipmentBonuses`)을 들고 간다. 장비는 `runLockId`·`CheckExplorationEquipmentReservation`으로 런 중 잠긴다.
- 탐험가방: `party.recoveredResources`·`party.recoveredItems.rows`·`cargoOrder`. 칸 상한 없음(UI만 최소 12칸 표시).
  보상 재계산은 `appliedDropKeys`로 중복을 막는다 — 노드로 넘긴 드롭도 키는 파티에 남겨야 한다.
- 패퇴: `ApplyForcedRoutExit` → `FORCED_ROUTED`, 가방은 정산에서 첫 칸만 보존(`failureCargoMode="TOP_SLOT"`). 노드에 남는 것은 없다.
- 노드 공유 상태: `run.nodeStates[nodeId]`(schemaVersion 3). 도착 훅: `ManualExplorationPartyDomainLogic:AfterPartyRelocated`.
- 오아시스 표시: `NodePrefab/RestMark`(raycast 꺼짐). 노드 배지 개별 클릭 처리는 아직 없다.
- 초상화: `PartyStatusHudUI`의 `Member1..3`(다른 UI 그룹, 클릭 처리 없음). UI 우클릭 처리는 프로젝트에 없다.

## 2. 데이터 설계

### 2.1 영혼석 (Inventory, soulStoneDataVersion 1)

```
soulStones = { schemaVersion = 1,
  [soulStoneId] = { soulStoneId, color = "RED"|"BLUE"|"GREEN", slot = "WEAPON"|"ARMOR"|"ACCESSORY",
                    engravingSockets = {...3칸, 기존 형식 그대로...}, origin = "MIGRATED"|"CRAFTED", sourceItemInstanceId } }
equippedSoulStonesByCharacter = { schemaVersion = 1, [characterId] = { red = "", blue = "", green = "" } }
soulStoneMigration = { schemaVersion = 1, items = { [itemInstanceId] = { templateId, slot, sockets(원본 복사) } } }
```

- 색 ↔ 슬롯: RED=WEAPON, BLUE=ARMOR, GREEN=ACCESSORY. 옵션 풀은 기존 `EngravingOptionPoolData`의 slot을 그대로 쓴다.
- 이전 규칙(`growthDataVersion` 3 유지 + `soulStoneDataVersion = 1` 표식, 계정 로드 시 1회, 재실행 안전):
  - 점유 소켓이 하나라도 있는 장비마다 영혼석 1개를 만든다. id는 결정적 `soul-migrated:<itemInstanceId>`라 재실행해도 중복되지 않는다.
  - 장비의 소켓은 빈 3칸으로 비우고, 원본 소켓은 `soulStoneMigration.items`에 보관한다.
  - 영혼석은 장착 해제 상태로 만든다.
  - `pendingEngravingChoice`의 대상이 장비면 대상을 새 영혼석으로 바꾼다. 받은 영수증·남은 주문서는 손대지 않는다.
- 호환 게이트(2026-10-23 개정): 이전 표식은 `growthDataVersion`이 아니라 별도 루트 필드 `soulStoneDataVersion = 1`이다.
  라이브 24652947a는 growthDataVersion 0~3만 읽으므로 3을 유지해야 롤백 서버가 계정을 연다. `SoulStonePolicyLogic:IsMigrated`는
  표식 1 또는 구 growthDataVersion 4를 이전 완료로 본다. 10-23 이전 빌드가 growthDataVersion 4로 저장한 계정은 이전을 다시
  돌리지 않고 3 + 표식으로 1회 정규화한다. `GetPayloadCompatibilityCode`는 growth 4를 정규화용으로만 받고, 표식이 1이 아니면
  `INVENTORY_SOUL_STONE_SCHEMA_UNSUPPORTED`로 저장을 막는다.
- 롤백(후보 → 24652947a → 후보): 라이브는 루트 표식·`soulStones`·`equippedSoulStonesByCharacter`·`soulStoneMigration`·`tg_*`
  stackable을 모르지만 거부하지 않고, 전체 payload를 디코드해 다시 인코드하므로 저장 때 그대로 남는다. 후보로 돌아오면 이전은
  재실행되지 않는다(`storage/soul_stone_live_rollback_regression.py`가 라이브 커밋의 실제 인벤토리 코드로 검증).
  롤백 기간의 의미 차이(데이터 손실 아님): 라이브 전투력에 영혼석 각인이 빠진다. `tg_*`는 라이브 원장에 없어 보이지 않는다.
  보류 중인 영혼석 각인 선택은 라이브에서 적용할 수 없고, 유지(KEEP_PREVIOUS)를 고르면 후보 하나가 사라진다.
  라이브에서 장비에 새로 각인하면 후보 복귀 뒤 그 장비 소켓은 집계되지 않는다(데이터는 장비에 남음, 미해결).
- 호환 회귀: `synthetic_account_corpus.json`의 저장본은 출시된 v3 형식 그대로 두고, Inventory 기대값만 이전 후 형식(새 분기 2개,
  growthDataVersion 3 + `soulStoneDataVersion` 1, 기존 계정 dataVersion +1)으로 옮겼다. v3 로드 → 이전 → 정상 저장 → 콜드 재로드 일치를 확인한다.
- 형식 수집 계약: `storage_shape_contract.json`과 `ResilienceShapeLogic.ContractJson`에 `soulStones`,
  `equippedSoulStonesByCharacter`, `soulStoneMigration`, `soulStoneDataVersion` 경로를 넣었다. 2026-10-23 확인 기준 운영 collector(d9eb7a13)에는
  형식 reader(`storage_shapes.py`·계약 JSON)가 아직 배포되지 않았고 보고 문서를 검증 없이 보관하므로, 이번 업데이트로 할
  서버 작업은 없다. 나중에 reader를 배포할 때 저장소의 현재 계약 JSON을 함께 올리면 된다(`Release_Runbook.md` 수집기 절차).
  코퍼스에 `STARTER_RESAVED_CURRENT_V1`(v3 계정 → 로그인 이전 → 정상 저장 결과)을 추가해, 업데이트 뒤 수집한 이전 후 Inventory
  형식도 지원 recipe에 대응한다(지원 형식 36 → 37). 이 recipe는 재로그인 때 다시 이전하지 않고 값이 그대로인지도 검증한다.
- 전투: 장비 소켓 대신 장착 영혼석 소켓을 같은 매핑으로 합산한다(STAT_* 포함). 스냅샷에는 `soulStoneBonuses`로 따로 싣고,
  `equipmentBonuses`에서는 소켓 합산을 뺀다. 결과 수치는 이전 직후 영혼석을 다시 장착하면 이전과 같다.

### 2.2 런 장비 (ActiveRun, 파티 필드)

구현된 형식(2026-10-23):

```
party.memberEquipment = { schemaVersion = 1, startItemIds = { 출발 계정 장비 id... },
  members = { [characterId] = { schemaVersion = 1, WEAPON|ARMOR|ACCESSORY = { templateId, itemLevel, sourceItemId, optimizedCharacterId } } } }
```

- 출발 시 대원의 계정 장착 장비를 기록한다(`PlayerInventoryComponent:BuildDungeonEquipmentView`). 계정 아이템은 런 잠금 상태로 남는다.
- 가방의 계정 장비 행은 `EQUIPMENT_ITEM:<sourceItemId>` 키로 개체마다 한 칸이며 `sourceItemId`·`optimizedCharacterId`를 유지한다.
- 장착·교체(`EQUIP_ITEM`/`UNEQUIP_ITEM`) 시 `CreateEquipmentOverrideHandle` + `CharacterDataComponent:BuildCombatantSnapshot`으로 스냅샷을 다시 만들고, 체력 비율·부상·편의 효과 같은 런 상태는 이전 스냅샷 값을 유지한다. 재계산이 실패하면 아무것도 바꾸지 않는다.
- 정산: `cargo.dungeonEquipment`를 화물에 얼리고 `SupportGrantInventoryData`가 정산 op의 `appliedOps` 영수증으로 1회 처리한다.
  - 최종 착용 장비를 장착한다. 던전에서 얻은 장비는 `<op>:worn:<characterId>:<slot>` 새 인스턴스로 만든다.
  - 가방으로 가져온 출발 장비는 장착 해제 상태로 남는다.
  - 착용도 반출도 안 된 출발 장비는 삭제한다(그 런 대원에게 장착됐거나 미장착인 것만, 다른 대원에게 옮겨진 것은 건드리지 않는다).
  - 별도 `lostInDungeon` 원본 보관은 두지 않았다(런 RAM의 기록과 정산 화물이 근거).
- 구버전 진행 중 런: `memberEquipment`가 없으면 장비 교체·장비 드롭을 하지 않고 기존 정산을 그대로 쓴다.

### 2.3 노드 전리품 (ActiveRun, 런 공유)

구현된 형식(2026-10-23): `manual.nodeLoot[nodeId] = { recoveredResources, recoveredItems = { rows }, cargoOrder }` — 가방과 같은 형식이라 같은 합치기·키 규칙을 쓴다. 신규 런에는 `manual.nodeLootRuleVersion = 1`이 붙고 이 값이 없는 런은 기존 규칙으로 끝난다.

- 들어오는 경우: 가방이 찬 상태의 획득, 패퇴 드롭(첫 칸 제외 + 장착 장비), 장비창에서 벗긴 장비가 들어갈 칸이 없을 때, 가방→전리품 창으로 끌어 놓기.
- 나가는 경우: 같은 노드에 있는 파티가 가져간다. 플레이어는 드래그로, NPC는 도착 시 가치순으로 빈 칸만큼.
- 가방 12칸 상한은 `AddRecoveredItem`·자원 추가·`MaterializePendingRewards`·약탈 이전·줍기에 공통 적용한다.
  넘친 것은 노드로 가지만 `appliedDropKeys`는 파티에 기록한다.
- 구버전 런에서 이미 12칸을 넘긴 가방은 그대로 두고, 12칸 아래로 내려가기 전까지 새 칸만 막는다(강제 드롭 없음).

## 3. 단계

| 단계 | 내용 | 검증 |
|---|---|---|
| P1 | 영혼석 데이터·이전(`soulStoneDataVersion` 1)·전투 합산·각인 서버 경로를 영혼석으로 전환. 계승 기능은 종료(`ENGRAVING_INHERIT_RETIRED`). | 각인 장비 계정 사본 이전·재실행·저장 후 재로드·보류 선택 대상 전환 회귀 |
| P2 | 정비하기 영혼석 장착·교체, 창고 7탭, 각인 탭 영혼석 대상, 제작소 빈 영혼석 레시피, 스타터 패키지 판매 중지 | Navigate 진입·로그, 제작 영수증 회귀 |
| P3 | 가방 12칸 상한·노드 전리품·패퇴 드롭·NPC 줍기/드롭(수동·자동 탐험, 리그 제외) | 상한·드롭·중복 키·약탈 회귀 |
| P4 | 런 장비(`memberEquipment`)·던전 내 장착/해제 명령·스냅샷 재계산·정산 장비 정리 | 장착 교체·패퇴 손실·정산 영수증 재실행 회귀 |
| P5 | UI: 노드 주머니 배지(클릭), 우측 전리품 창(드래그 → 가방), 초상화 → 장비창(드래그·우클릭) | Maker Play, 빌드 오류 0 |
| P6 | 문서(GDD·부록·Architecture·StateMachine·DATA_EDIT_HERE)·전체 회귀·Maker 확인 | |

진행(2026-10-23): P1~P5 코드·UI 구현, 회귀(`economy/soul_stone_regression.py`·`exploration/node_loot_regression.py`·`exploration/dungeon_equipment_regression.py`) 통과, P6 문서 반영. 우클릭은 UI 이벤트가 아니라 `InputService`의 `KeyDownEvent`(`KeyboardKey.Mouse1`) + 커서 위치 히트 테스트로 구현했고, 모바일용으로 탭 선택 + `장착` 버튼도 둔다. 원정대 개척 패키지는 이미 판매 중지(`enabled=false`) 상태다.

## 4. 기본값으로 정한 세부 (필요하면 조정)

- 라이벌에게 진 경우(약탈)는 지금 규칙대로 가방만 넘어가고 장비는 드롭하지 않는다. 승자의 가방이 넘치면 그 노드에 떨어진다.
- 차원 침식 노드 실패(`invasionCargoLost`)는 기존대로 가방 전부 소멸(노드에 남기지 않음).
- 리그 경기는 드롭·장비 교체를 적용하지 않는다.
- 빈 영혼석 제작 비용은 `TacticalGearData`와 같은 4종 비용 열을 쓰는 새 레시피 표로 두고, 초기값은 밸런스 상수 문서에 기록한다.
- 우클릭은 엔진 UI 이벤트 지원을 Maker에서 먼저 확인하고, 안 되면 탭 선택 후 "장착" 버튼으로 대신한다.

## 5. 코드 리뷰 후 수정 (2026-10-23)

- 리그 경기는 §4대로 `nodeLootRuleVersion` 없이 시작한다(수동 `SupportStartRun`, 자동 `SupportPersistAutoJob`). 이전에는 모든 런에
  규칙이 붙어, 점수 전용 정산(`cargo.items = nil`)에서 가방에 넣어 온 계정 장비가 삭제될 수 있었다. 점수 전용 정산은
  `cargo.dungeonEquipment`도 지워 계정 장비를 바꾸지 않는다.
- 가방 순서: 노드에서 주운 종류는 가방 맨 뒤로 들어간다(이전에는 빈 순서 목록에 들어가 첫 칸이 됐다). 칸 상한 점검마다 순서를
  고정(`PinBagOrder`)해, 넘칠 때 가장 나중에 얻은 종류가 노드로 간다.
- 패퇴 시 남기는 칸은 리타이어 정산(`BuildFailureBagSelection`)과 같은 첫 칸이다. 첫 칸이 던전 전용이면 열쇠 외에 남기지 않는다.
- 던전 장비 명령: 요청 슬롯을 WEAPON/ARMOR/ACCESSORY로 검사(`schemaVersion` 키 오류 방지), 겹친 장비를 착용해 칸이 남을 때
  벗겨진 장비의 칸이 없으면 `BAG_FULL`. 비어서 저장된 `members`/`startItemIds`도 처리한다(정산 영수증 포함).
- 탐험 중인 대원이 낀 영혼석은 각인·정제·카오스 확정을 거절한다(`CHARACTER_RUN_LOCKED`). 던전 장비 교체가 계정 데이터로
  스냅샷을 다시 만들기 때문이다.
- 확인한 설계 그대로인 부분: 이전 영혼석은 미장착으로 만들어져, 첫 접속 뒤 장착하기 전까지 각인 능력치가 빠진다.
  (탐험 포기·침식 손실의 가방 전체 소실은 §6에서 바뀌었다.)

## 6. 정상 탈출이 아닌 종료 = 그 노드에서 쓰러짐 (2026-10-23, 사용자 결정)

- 정상 탈출(포트·중앙 게이트·보스)이 아닌 종료는 모두 같다. 몬스터·라이벌 패퇴, 보급품 고갈 퇴각, 타임아웃, 보스·충돌 패배,
  탐험 포기 모두 해당한다. 자물쇠 칸(첫 칸)만 가지고 나오고, 나머지 가방·남은 보급품·착용 장비는 그 노드에 떨어진다.
  `DungeonEquipmentDomainLogic.DropDeadParties`가 수동 명령·자동 STEP 경계(가방 상한 직전)마다 돌고, 다시 돌려도 떨어뜨릴 것이 없다.
- 침식 노드 실패는 따로 처리하지 않는다(`ApplyFailureLoss`는 노드 전리품 런에서 표식을 남기지 않는다). 탐험 포기도
  `UsesTopSlotFailureCargo`에 들어간다. 경험치·메소 보존율은 기존 값 그대로다(포기 0%).
- 라이벌 자동 약탈은 없앴다. `BuildRivalPlunderPlan`이 아이템·보물 열쇠·비율 보급 이전을 0으로 계획하고, 승패 고정 보급(+50/−20)만 남는다.
  진 쪽이 패퇴하면 그 노드에 떨어진 것을 주워 간다.
- 보급품 드롭: 노드 저장소 `store.supply`. 전리품 창에는 `S:supply` 한 칸으로 보이고, 가져오면 가방 칸 없이 게이지로 들어간다
  (최대치까지, 남은 양은 노드에 남는다). AI 자동 줍기도 같은 규칙이다.
- 보물 열쇠는 노드에 놓을 수 없어 쓰러진 탐험대와 함께 사라진다.
- 기존 런(노드 전리품 규칙 없이 시작)과 리그는 이전 규칙 그대로다.
