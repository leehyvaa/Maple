# 부록 15. 던전 노드맵 UserDataSet 계약

> **MSW 기술 구현 최우선 계약:** [18_Technical_Design_Document.md](18_Technical_Design_Document.md)
>
> 충돌 시 부록 18의 MSW/mLua 계약을 우선한다. 이 문서는 그 계약을 구체화하는 던전 정적 데이터 명세다.

> 플랫폼: MapleStory Worlds / CoreVersion 26.5.0.0
> 현재 제품 계약: **던전당 21노드 이상**, 수동/자동 공용 고정 그래프
> `START → MONSTER → EXIT` 3노드·2간선은 완료된 M1 회귀 fixture이며 제품 UI와 신규 Run에서 사용하지 않는다.
> 현재 카탈로그: `M2DungeonCatalogData` 12행(4등급 × 수풀·용암·설원), `M2DungeonNodeData` 21행, `M2DungeonEdgeData` 44행

---

## 1. MSW 정적 데이터 권위

던전 정의는 다음 네 UserDataSet 파일 쌍으로 관리한다.

~~~text
RootDesk/MyDesk/Data/Dungeon/
├─ DungeonMapData.userdataset
├─ DungeonMapData.csv
├─ DungeonNodeData.userdataset
├─ DungeonNodeData.csv
├─ DungeonEdgeData.userdataset
├─ DungeonEdgeData.csv
├─ DungeonEncounterData.userdataset
└─ DungeonEncounterData.csv
~~~

- .userdataset은 EntryKey, runtime name, serveronly 같은 메타데이터를 가진다.
- 실제 열과 행은 같은 basename의 UTF-8 CSV sidecar에 둔다.
- 생성·삭제·열 변경은 Maker DataSet UI를 우선한다.
- 서버는 _DataService:GetTable(name)으로 읽고 한 번 검증한 뒤 메모리에 캐시한다.
- 모든 셀은 string이므로 숫자는 tonumber, 불리언은 공통 parser로 변환한다.
- 빈 셀은 nil 또는 빈 문자열일 수 있다.
- 네 DataSet은 serveronly=true로 두고 클라이언트에는 현재 Run의 정제된 scalar view만 보낸다.
- Markdown 예시 자체를 런타임에서 파싱하지 않는다.

## 2. DataSet 행 계약

### 2.1 DungeonMapData

| 열 | 변환 타입 | 필수 | 설명 |
|---|---|:---:|---|
| mapId | string | O | 전역 고유 맵 ID |
| displayNameKey | string | O | LocaleDataSet key |
| ruleVersion | string | O | Run 시작 스냅샷 버전 |
| startNodeId | string | O | 시작 노드 |
| exitNodeId | string | O | 정상 종료 노드 |
| timeoutTick | integer | O | 전략 진행 안전 상한 |
| enabledPhase | string | O | M1 또는 POST_M1 |
| active | boolean | O | 배포 활성 여부 |

~~~csv
mapId,displayNameKey,ruleVersion,startNodeId,exitNodeId,timeoutTick,enabledPhase,active
map_forest_m1,dungeon.forest_m1.name,DUNGEON_RULE_1,N01,N03,60,M1,true
~~~

### 2.2 DungeonNodeData

| 열 | 변환 타입 | 필수 | 설명 |
|---|---|:---:|---|
| mapId | string | O | DungeonMapData.mapId |
| nodeId | string | O | 맵 내부 고유 ID |
| nodeType | enum string | O | START, MONSTER, EXIT 또는 post-M1 타입 |
| displayNameKey | string | O | LocaleDataSet key |
| uiX, uiY | number | O | 1920×1080 중앙 원점 UI 좌표 |
| zone | string | O | OUTER, MIDDLE, INNER, CENTER |
| terrain | string | O | 논리 태그이며 월드 물리가 아님 |
| encounterId | string | 조건부 | 조우 정의 참조 |
| sortOrder | integer | O | 안정적인 순서 |
| enabledPhase | string | O | M1 또는 POST_M1 |
| tags | string | - | 세로줄 구분 태그 |

~~~csv
mapId,nodeId,nodeType,displayNameKey,uiX,uiY,zone,terrain,encounterId,sortOrder,enabledPhase,tags
map_forest_m1,N01,START,dungeon.node.start,-360,0,OUTER,SAFE,,1,M1,start
map_forest_m1,N02,MONSTER,dungeon.node.monster,0,0,MIDDLE,FOREST,enc_m1_forest_01,2,M1,combat
map_forest_m1,N03,EXIT,dungeon.node.exit,360,0,OUTER,SAFE,,3,M1,exit
~~~

uiX/uiY는 노드맵 UI의 anchoredPosition 입력이다. map01의 Foothold·월드 좌표가 아니다. 실제 map01은 TileMapMode=0 MapleTile presentation이다.

### 2.3 DungeonEdgeData

| 열 | 변환 타입 | 필수 | 설명 |
|---|---|:---:|---|
| mapId | string | O | 맵 ID |
| edgeId | string | O | 맵 내부 고유 ID |
| fromNodeId, toNodeId | string | O | 양 끝 노드 |
| bidirectional | boolean | O | 양방향 여부 |
| supplyCost | integer | O | M1은 0 |
| blockedByDefault | boolean | O | 초기 잠금 |
| enabledPhase | string | O | 구현 단계 |
| tags | string | - | 세로줄 구분 태그 |

~~~csv
mapId,edgeId,fromNodeId,toNodeId,bidirectional,supplyCost,blockedByDefault,enabledPhase,tags
map_forest_m1,E01,N01,N02,false,0,false,M1,main_route
map_forest_m1,E02,N02,N03,false,0,false,M1,main_route
~~~

### 2.4 DungeonEncounterData

| 열 | 변환 타입 | 필수 | 설명 |
|---|---|:---:|---|
| encounterId | string | O | 전역 고유 조우 ID |
| monsterPoolId | string | O | MonsterPoolData 참조 |
| combatRuleId | string | O | CombatFormulaData 참조 |
| rewardProfileId | string | O | RewardProfileData 참조 |
| maxCombatSecond | integer | O | headless 전투 제한 |
| enabledPhase | string | O | 구현 단계 |

~~~csv
encounterId,monsterPoolId,combatRuleId,rewardProfileId,maxCombatSecond,enabledPhase
enc_m1_forest_01,pool_m1_slime,combat_m1_default,reward_m1_first_clear,90,M1
~~~

반복 항목은 한 셀에 중첩하지 않는다. MonsterPoolEntryData, RewardProfileEntryData처럼 별도 행 DataSet으로 평탄화한다.

## 3. 정적 정의와 Run 상태 분리

UserDataSet에는 변하지 않는 정의만 둔다. 다음 사용자별 값은 ServerOnly 메모리와 UserDataStorage(ProfileCode)의 stable key ActiveRun payload에 둔다. runId는 payload 내부 필드다.

- 현재 노드와 방문·해결 상태
- NPC 소대 HP, 보급, 전투 결과
- runVersion과 최근 clientActionId
- 보상·정산 진행 단계
- Run 시작 때 복사한 ruleVersion과 필요한 밸런스 값

공유 Static Map의 map-root Component는 사용자별 Run 상태를 소유하지 않는다.

## 4. 서버 로딩·검증

1. DungeonDataLogic이 최초 요청 때 네 DataSet을 읽어 캐시한다.
2. Run 시작 전에 활성 mapId의 전체 참조를 검증한다.
3. Run 진행 중 매 행동마다 DataSet을 다시 읽지 않는다.
4. Run에 필요한 행은 RunSnapshot에 복사한다.
5. 클라이언트에는 발견·해금된 노드와 가능한 행동만 보낸다.

필수 검증:

- (mapId, nodeId), (mapId, edgeId)는 중복될 수 없다.
- 모든 간선 양 끝은 같은 맵의 노드여야 한다.
- startNodeId와 exitNodeId가 존재해야 한다.
- 활성 M1 맵은 START 1개, MONSTER 1개, EXIT 1개다.
- M1의 유일한 경로는 N01 → N02 → N03이다.
- MONSTER의 encounterId가 DungeonEncounterData에 존재해야 한다.
- 필수 셀 누락, 변환 실패, 미지원 enum은 Run 시작을 차단하고 log_error를 남긴다.
- 오류를 임의 기본값으로 조용히 보정하지 않는다.

클라이언트 view:

~~~text
RunMapView
  runId
  runVersion
  currentNodeId
  nodes[]: nodeId, nodeType, displayNameKey, uiX, uiY, state
  edges[]: edgeId, fromNodeId, toNodeId, state
  availableActions[]
~~~

서버는 문장 대신 displayNameKey를 보내고 번역은 ClientOnly _LocalizationService가 수행한다.

## 5. M1 수직 슬라이스

~~~text
N01 START
  → RequestChooseNode(runId, N02, expectedVersion, clientActionId)
  → N02 MONSTER: ServerOnly headless 20 Hz 전투 1회
      ├─ 패배 → Result 실패
      └─ 승리 → RequestChooseNode(runId, N03, expectedVersion, clientActionId)
                  → N03 EXIT → Result 성공·보상
~~~

M1 제외:

- 8개 시작 지점과 AI 소대
- 파밍·함정·휴식·이벤트·보스
- 분기·역주행·폐쇄 간선·보급 비용
- 다른 유저 조우, 협력, PvP
- Instance Room presentation

승인 기준:

- 네 DataSet 파일 쌍이 Maker Refresh 후 _DataService에서 조회된다.
- 서버가 정확히 3노드·2간선을 캐시한다.
- 잘못된 참조 행은 Run 시작을 차단한다.
- 같은 runId·expectedVersion·clientActionId 재전송이 상태를 두 번 진행시키지 않는다.
- 재접속하면 ProfileCode의 ActiveRun에서 runId와 진행 상태가 복구된다.
- UI 좌표가 월드 좌표로 사용되지 않는다.

## 6. post-M1 21노드 참고 설계

아래 원안은 확장 참고로 보존한다. M1 DataSet에는 넣지 않거나 enabledPhase=POST_M1, active=false로 둔다.

### 6.1 노드 21개

| ID | 타입 | 구형 UI 좌표 | zone/terrain | 역할·참조 |
|---|---|---:|---|---|
| N01 | START | 800,70 | outer/safe | start candidate 1 |
| N02 | START | 1260,170 | outer/safe | start candidate 2 |
| N03 | START | 1510,500 | outer/safe | start candidate 3 |
| N04 | START | 1260,830 | outer/safe | start candidate 4 |
| N05 | START | 800,930 | outer/safe | start candidate 5 |
| N06 | START | 340,830 | outer/safe | start candidate 6 |
| N07 | START | 90,500 | outer/safe | start candidate 7 |
| N08 | START | 340,170 | outer/safe | start candidate 8 |
| N09 | MONSTER | 800,210 | middle/forest | pool_forest_low_normal_a |
| N10 | FARMING_TRAP | 1120,290 | middle/forest | farm_low_forest, trap_forest_low |
| N11 | REST | 1320,500 | middle/safe | PORT_N11, open 20, HP 30%, supply 40 |
| N12 | MONSTER | 1120,710 | middle/forest | pool_forest_low_normal_b |
| N13 | EVENT | 800,790 | middle/forest | event_pool_forest_low |
| N14 | FARMING_TRAP | 480,710 | middle/swamp | farm_low_forest, trap_forest_low |
| N15 | REST | 280,500 | middle/safe | PORT_N15, open 20, HP 30%, supply 40 |
| N16 | MONSTER | 480,290 | middle/forest | pool_forest_low_normal_a |
| N17 | MONSTER | 800,350 | inner/rough | pool_forest_low_inner, hard |
| N18 | FARMING_TRAP | 980,500 | inner/forest | farm_low_forest_rich, trap_forest_low |
| N19 | MONSTER | 800,650 | inner/rough | pool_forest_low_normal_b, hard |
| N20 | EVENT | 620,500 | inner/forest | event_pool_forest_low |
| N21 | BOSS | 800,500 | center/forest | boss_ancient_treant, NPC party cap 3 |

구형 좌표는 원안 보존용이다. 승격 시 1920×1080 중앙 원점 uiX/uiY로 변환하고 UIBuilder preview로 확인한다.

### 6.2 간선 44개

~~~text
E01 N01↔N09 safe/8         E02 N01↔N16 normal/default
E03 N02↔N09 normal/default E04 N02↔N10 normal/default
E05 N03↔N10 normal/default E06 N03↔N11 safe/8
E07 N04↔N11 safe/8         E08 N04↔N12 normal/default
E09 N05↔N12 normal/default E10 N05↔N13 normal/default
E11 N06↔N13 normal/default E12 N06↔N14 rough/12
E13 N07↔N14 rough/12       E14 N07↔N15 safe/8
E15 N08↔N15 safe/8         E16 N08↔N16 normal/default
E17 N09↔N10 normal/default E18 N10↔N11 normal/default
E19 N11↔N12 normal/default E20 N12↔N13 normal/default
E21 N13↔N14 rough/12       E22 N14↔N15 rough/12
E23 N15↔N16 normal/default E24 N16↔N09 normal/default
E25 N09↔N17 rough/12       E26 N10↔N17 normal/default
E27 N10↔N18 normal/default E28 N11↔N18 safe/8
E29 N12↔N18 normal/default E30 N12↔N19 rough/12
E31 N13↔N19 normal/default E32 N14↔N19 rough/12
E33 N14↔N20 normal/default E34 N15↔N20 safe/8
E35 N16↔N20 normal/default E36 N16↔N17 rough/12
E37 N17↔N18 normal/default E38 N18↔N19 normal/default
E39 N19↔N20 normal/default E40 N20↔N17 normal/default
E41 N17↔N21 rough/12       E42 N18↔N21 normal/default
E43 N19↔N21 rough/12       E44 N20↔N21 normal/default
~~~

승격 조건:

- 21노드·44간선을 현재 UserDataSet 열로 평탄화한다.
- 8개 시작점 배정은 ServerOnly deterministic PRNG를 쓴다.
- 풀·보상·보스 참조가 별도 UserDataSet 행으로 해석된다.
- 연결성, 보스 최단 거리, 휴식 노드 간 거리를 mLua TestRunner로 검증한다.
- 다른 유저 소대가 아니라 서버 소유 NPC 소대만 시뮬레이션한다.
- 확장이 부록 18의 Run ownership, DataStorage, mLua RPC 계약을 바꾸지 않는다.

## 7. 금지 사항

- CSV 셀에 임의 중첩 구조를 저장하지 않는다.
- 클라이언트가 encounterId, 보상, 다음 노드의 권위를 결정하지 않는다.
- UserDataSet 전체를 DataStorage에 복제하지 않는다.
- DataStorage를 OnUpdate나 headless 20 Hz 스텝에서 호출하지 않는다.
- UI 좌표를 map01 월드 좌표로 사용하지 않는다.
- .userdataset과 .csv 중 하나만 생성하지 않는다.
- 자동 생성 .codeblock과 읽기 전용 Global/, Environment/를 수정하지 않는다.
