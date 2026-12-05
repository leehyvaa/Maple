# 부록 15. 던전 마스터 데이터와 노드맵 계약

> 기술 구현 최우선 계약: [부록 18](18_Technical_Design_Document.md)
> 이 문서는 현재 던전 정적 데이터의 제품 계약을 정의한다. 행 수와 참조 무결성은 실제 UserDataSet 감사로 확인한다.

## 1. 정적 데이터 권위

사람이 수정하는 라이브 던전 정본은 `master/live_dungeon_catalog.json`이다. `generate_content_datasets.cjs`가 이 정본으로 `DungeonCatalogData`와 `DungeonHiddenBossPoolData`를 만든다. 지원 등급은 LOWER·INTERMEDIATE·UPPER·HIGHEST이고, 그 밖 등급은 거절한다. 같은 등급·테마의 추가 던전은 코드의 던전 목록을 수정하지 않는다. A/B 봉인 이벤트는 폐기했다. 런타임 `session-role-shuffle-v3-altar` 배치는 EVENT 1개를 ALTAR로 교체하므로 노드·통로 총수는 유지되고 EVENT 수만 1 감소한다. 2026-10-11~10-19 런의 `session-role-shuffle-v4-random` 배치는 제단 배치 뒤 MONSTER·ELITE·EVENT·FARMING(봉인 상자 자리 제외) 좌석을 모두 `RANDOM`으로 접었다. 현재 신규 런의 `session-role-shuffle-v5-half-random` 배치는 그 좌석 수의 절반(내림)을 MONSTER·ELITE·FARMING 명시 좌석으로 남기고 나머지(EVENT 전부 포함)를 `RANDOM`으로 접으며, 원래 역할·조우·자원 종류를 노드의 `randomOrigin`에 보관한다. 랜덤 노드 도착 시 발동 역할은 이 원래 역할 개수 비율로 추첨한다(부록 10 "랜덤 노드"). 동결 레이아웃 검증과 조우 참조 수집은 `randomOrigin.encounterId`도 포함한다. 버전 문자열이 없는 기존 런·스냅샷은 저장된 배치를 그대로 쓴다. 진행 중 탐험의 기본 정책은 `LAYOUT_FROZEN_UNRESOLVED_LIVE_V1`이다. 출발 때 확정된 배치·결과는 저장값을 쓰고, 아직 고르지 않은 다음 후보는 현재 검증된 카탈로그를 조회한다. 정의가 없으면 다른 던전이나 기본 몬스터로 대체하지 않는다. 비어 있지 않은 미지원 `patchPolicyId`는 `nodeLayoutVersion` 유무와 무관하게 `PlayerRunStateComponent:MigrateToCurrent`가 `RestorePayload` 전에 `UNSUPPORTED_PATCH_POLICY`로 거절한다. nil이 아닌 비문자열 `patchPolicyId`도 같은 코드로 거절한다. 읽기 허용은 nil, 빈 값, `LEGACY_UNKNOWN`, `LAYOUT_FROZEN_UNRESOLVED_LIVE_V1`뿐이다. `nodeLayoutVersion`이 없고 정책이 비었거나 `LEGACY_UNKNOWN`인 구형 run의 기존 이관과 `layoutRecoveryRequired`는 유지한다.

던전 데이터는 같은 basename의 `.userdataset + .csv` 파일 쌍으로 관리한다.

| 논리 DataSet | 책임 |
|---|---|
| DungeonCatalogData | 등급, 테마, 권장 전투력, 그래프 규모, 자동 탐험 시간 |
| DungeonNodeData | 노드 종류, UI 좌표, 시작 슬롯, encounter 참조 |
| DungeonEdgeData | 연결 노드, 이동 비용, 폐쇄 가능 여부 |
| DungeonEncounterData | 노드 처리 종류와 보급·지식·흔적 변화 |
| MonsterData / MonsterVisualData | 몬스터 능력치, 등급·테마 출현 조건, 표현 asset |
| EventData / EventChoiceData | 사건, 선택지와 결과 |
| RewardData | 전투·채집·정산 보상 규칙 |

- Server는 `_DataService:GetTable(name)`으로 읽고 변환·참조 검증 후 cache한다.
- 모든 CSV cell은 string이므로 숫자와 boolean을 명시적으로 변환한다.
- 정적 데이터 전체를 UserDataStorage에 복제하지 않는다.
- Run 시작 시 필요한 rule version과 최소 snapshot만 고정한다.
- Client에는 발견·해금된 view만 보낸다.

## 2. 던전 카탈로그

출정 목록은 2026-10-24부터 통합 던전 15개(3등급×5테마, `DUN_NLOW_/NMID_/NUP_<테마>`)다. 통합 던전은 같은 테마의 두 등급 원본을 바깥·안쪽으로 묶고 73노드 원형 그래프 `GRAPH_73_MERGED`(총 8소대: 선발대 5·후발대 3)를 공유한다(상세 `Docs/plan/Dungeon_Merge_Waves_20261024.md`). 아래 4등급×5테마 20개 원본 던전은 카탈로그에 남아(`dispatchable=false`) 통합 던전의 콘텐츠 원본, 진행 중 판, 리그·변이 기준으로 쓰인다.

| 등급 | 테마 | 노드 수 | 총 탐험 소대 |
|---|---|---:|---:|
| 하급 | 숲·용암·설원·고대 유적·협곡 | 13 | 4 |
| 중급 | 숲·용암·설원·고대 유적·협곡 | 18 | 6 |
| 상급 | 숲·용암·설원·고대 유적·협곡 | 21 | 8 |
| 최상급 | 숲·용암·설원·고대 유적·협곡 | 21 | 8 |
총 탐험 소대 수에는 플레이어 소대가 포함된다. 다른 자리는 공개 가능한 사용자 snapshot을 우선 사용하고 부족분은 생성 소대로 채운다.

DungeonCatalogData의 필수 열:

| 열 | 타입 | 설명 |
|---|---|---|
| dungeonId | string | 전역 고유 ID |
| grade / gradeOrder | enum / integer | 등급과 정렬 순서 |
| themeId | enum | 숲, 용암, 설원 |
| displayName | string 또는 locale key | 표시 이름 |
| recommendedPower | integer | 추천 전투력 |
| nodeMapId / nodeCount | string / integer | 그래프 규모 |
| durationMs | integer | 자동 탐험 기본 시간 |
| environmentSummary | string 또는 locale key | 테마 설명 |
| enabled | boolean | 신규 출전 허용 여부 |
| outerSourceDungeonId / innerSourceDungeonId | string | 통합 던전의 바깥·안쪽 원본. 원본 던전은 빈 값 |
| dispatchable | boolean | 출정 목록·해금 사슬 포함 여부. 빈 값은 true, 원본 20행은 false |

## 3. 노드 그래프

기준 21노드 그래프는 외곽 시작점 8개, 중간·내부 활동 노드, 중앙 보스 노드로 구성한다. 소형·중형 그래프는 같은 계약에서 필요한 시작점과 노드만 활성화한다.

| nodeType | 역할 |
|---|---|
| START | 외곽 소대 시작점 |
| MONSTER | 일반 몬스터 전투 |
| ELITE | 강화 몬스터 전투 |
| FARMING | 자원 지대 탐색과 채집 (광맥은 '광맥', 1회성 유적지는 '유적지'로 표시) |
| PORT | 회복·보급·정비 선택 (휴식 및 탈출 포트) |
| EVENT | 사건 연출과 선택 |
| ALTAR | EVENT 할당량 1개를 교체한 제단. 꽃 1개 또는 결정 5개를 바친 뒤 15틱 후 소환 |
| TREASURE | 열쇠 필요 보물 상자 |
| BOSS | 중앙 결전 |

`TRAP`은 노드 종류가 아니다. 함정은 FARMING 활동에서 대원이 자원 위치로 이동하는 동안 발생하는 하위 사건이다.

DungeonNodeData의 필수 열:

| 열 | 타입 | 설명 |
|---|---|---|
| nodeId | string | 그래프 내 고유 ID |
| nodeType | enum | 위 허용 종류 |
| x / y | number | 1920×1080 중앙 원점 UI 좌표 |
| startSlot | integer | 외곽 시작점 순서, 일반 노드는 0 |
| encounterId | string | 처리 규칙 참조 |
| resourceSiteKind | enum | ORE(광맥, 재사용 가능) / SEALED_CHEST(유적지, 1회성 소모) / NONE |

DungeonEdgeData의 필수 열:

| 열 | 타입 | 설명 |
|---|---|---|
| edgeId | string | 그래프 내 고유 ID |
| fromNodeId / toNodeId | string | 연결 노드 |
| cost | integer | 이동·보급 비용 계산 입력 |
| closeable | boolean | 사건에 의해 폐쇄될 수 있는지 여부 |

## 4. 위치와 렌더링 규칙

- node 좌표는 UI `anchoredPosition`이며 map01 월드 좌표가 아니다.
- 연결 관계가 다른 노드에 가려져 오인되지 않도록 가까운 노드끼리 적절히 분산한다.
- 간선은 항상 노드보다 먼저 그려 노드 뒤로 지나가게 한다.
- 긴 간선이 중간 노드와 겹치지 않도록 좌표·경로를 조정한다.
- 이동 가능한 간선, 감지한 위험 간선, 확인한 간선을 색과 선 굵기로 구분한다.
- 현재 위치 노드는 전용 색상과 대원 marker로 표시한다.
- 방문해 확인한 자원·몬스터·휴식·사건 정보는 노드 아이콘으로 남긴다.
- 대원 marker는 선택한 간선을 따라 이동한 뒤 도착 노드 활동을 시작한다.

## 5. 몬스터 풀

- 각 등급·테마 조합에는 등장 가능한 몬스터를 최소 3종 등록한다.
- MONSTER와 ELITE 노드는 해당 dungeonId에 허용된 풀에서 여러 마리를 구성한다.
- 몬스터 종류, 수, 배치는 서버 seed와 고정 snapshot으로 결정한다.
- 같은 encounter에 단일 몬스터 한 마리만 고정하지 않는다.
- asset 누락은 데이터 검증 오류이며 그림자처럼 보이는 임의 대체 renderer로 숨기지 않는다.

## 6. 활동과 미니게임 연결

| 상황 | 활동 계약 |
|---|---|
| 자원 광맥 | 대원이 자원으로 이동·채집 모션 → 채광 게이지 미니게임 |
| 유적·봉인 상자 | 자물쇠 열기 미니게임 |
| 채집 중 함정, 감각 성공 | 정찰 대원이 정지·해체 후 채집 재개 |
| 채집 중 함정, 감각 실패 | 쇠창살 피하기 또는 화살 피하기 |
| 사건 노드 | 사건 팝업, 애니메이션·로그, 선택 처리 후 지도 복귀 |

활동 결과의 보상과 피해는 서버가 확정한다. Client 미니게임은 허용된 입력과 점수만 보내고 최종 보상량을 보내지 않는다.

## 7. 다른 탐험 소대

- 각 소대는 서로 다른 외곽 START에서 시작한다.
- 13·18·21노드 규모에 따라 총 4·6·8소대를 만든다.
- 다른 사용자 소대는 익명화된 공개 snapshot으로 복사한다.
- 부족한 수는 등급에 맞춘 생성 소대로 채운다.
- Run 시작 뒤 경쟁 roster는 고정하며 공유 저장소를 매 행동 다시 조회하지 않는다.
- 같은 노드에 도착하면 전투개시·협력·후퇴 처리와 정보 공개 단계를 서버가 계산한다.

## 8. 서버 검증

Run 시작 전 다음을 검사한다.

- dungeonId, nodeId, edgeId 중복 없음
- 모든 간선 양 끝 노드 존재
- 활성 그래프의 시작점 수가 총 소대 수 이상
- 중앙 BOSS 존재와 모든 활성 START에서의 도달 가능성
- nodeType과 encounter handler 일치
- 등급·테마별 몬스터 최소 3종
- Event 선택지와 Reward 참조 무결성
- 숫자·boolean 변환 성공

검증 실패 시 신규 출전을 막고 오류를 기록한다. 잘못된 행을 임의 기본값으로 조용히 보정하지 않는다.

## 9. Client view와 보안

Client view에는 현재 Run에서 공개 가능한 값만 포함한다.

```text
runId, runVersion, currentNodeId
nodes: id, type, display, position, discovery state
edges: endpoints, discovery state, movement availability
rivals: 익명 표시 이름, 출처 종류, 공개 단계
availableActions
```

ProfileCode, 원본 userId, seed, 미발견 노드 결과, 다른 소대의 전체 스킬·장비는 보내지 않는다.
