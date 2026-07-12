# 부록 01. M1 수직 슬라이스 범위

> 관련 본문: `1. 게임 개요`, `2. 핵심 플레이 루프`, `4. 소대와 던전 탐험`, `5. 전투와 결과 정산`
> 최종 수정: 2026-07-11
> Stage: M1 playable vertical slice Maker 검증 완료 · 제작자 최종 시각/손맛 확인 대기
> MSW 기술 최우선 계약: [부록 18](18_Technical_Design_Document.md)
> **보존 상태:** 이 문서는 완료된 M1 기술 검증 기록이다. 현재 제품 범위·진입 동선·던전 데이터 계약으로 사용하지 않는다. 현재 탐험 구현은 부록 10·15·16·17·18의 21노드 이상 다중 던전 계약을 따른다.

이 문서는 전체 게임의 최종 범위가 아니라 **첫 번째 구현 마일스톤 M1**에서 반드시 완주할 단일 수직 슬라이스를 정의합니다. 전체 기획의 성장·수집·경쟁·소셜 시스템은 보존하되, M1에서는 “소유한 고정 3인 소대로 3노드 던전을 완주하고 재화 1종을 저장한다”는 한 바퀴만 검증합니다.

이 문서와 다른 부록이 충돌하면 M1 포함·제외 범위는 이 문서가 우선하고, MSW 실행 공간·mLua·저장·RPC·UI·검증 방식은 부록 18이 우선합니다.

## 1. M1 목표

M1의 목표는 다음 핵심 루프가 MSW Server 권위 구조로 처음부터 끝까지 한 번 동작하는지 검증하는 것입니다.

```text
Player 입장과 저장 데이터 로드
→ 고정 캐릭터 3명 확인
→ 고정 3인 소대 1개 확인
→ M1 던전 시작
→ Start 노드
→ Monster 노드에서 ServerOnly 20Hz 전투 시뮬레이션
→ Client 전투 이벤트 재생
→ Exit 노드
→ 결과 확인과 재화 1종 정산
→ DataStorage 저장
→ 재접속 후 결과 유지 확인
```

M1은 콘텐츠 양이나 장기 성장성을 평가하지 않습니다. **소유권·권위·상태 전이·결정적 전투·결과 재생·중복 없는 정산·영구 저장**이 하나의 작은 흐름에서 연결되는지를 평가합니다.

## 2. 고정 결정

| 항목 | M1 결정 | 구현 영향 |
|------|---------|-----------|
| 맵 | `map/map01.map`, `TileMapMode = 0` MapleTile | 월드 동적 Entity가 필요하면 `RigidbodyComponent` 사용. 노드 그래프는 물리 맵이 아니라 ClientOnly UI |
| 플레이 인원 | 유저 1명, 실유저 상대 없음 | M1의 모든 적과 자동 행동 주체는 NPC-only |
| 캐릭터 | 튜토리얼 고정 캐릭터 정확히 3명 | MSW 기본 Body + Hair/Face/Coat 또는 Longcoat/Pants/Shoes/Weapon avatar item으로 조립. Squad에서는 전신, Home에서는 동일 조립체의 얼굴 crop을 표시 |
| 소대 | 고정 3인 소대 정확히 1개 | 편성 저장·조회만 검증하며 여러 프리셋과 자유 편집은 후순위 |
| 던전 | `Start → Monster → Exit` 3노드, 간선 2개 | 분기·우회·휴식·보급·함정·이벤트·보스 없음 |
| 적 | 일반 NPC 몬스터 1종 | 엘리트·보스·상대 소대 없음 |
| 보상 | M1 테스트 재화 1종 | 경험치, 장비, 스킬석, 부상 없음 |
| 전투 권위 | ServerOnly 순수 mLua, 18.0 unit, 20Hz 고정 step | 기본 HP·공격·이동·타기팅·승패와 compact event만 구현 |
| 전투 표시 | 서버가 확정한 event를 Client가 재생 | 역할별 평타 모션, 주기적 스킬 VFX, 피격·사망, HP bar를 표시. 일시정지·배속·건너뛰기는 권위 결과를 바꾸지 않음 |
| 통신 | Player Entity의 Bridge mLua RPC | 모든 mutation에 `clientActionId`, Run mutation에 `expectedVersion` 사용 |
| 영구 저장 | `GetUserDataStorage(PlayerComponent.UserId)` | `ProfileCode`는 Run 소유권에만 사용; 최소 key load/cache/dirty/save |
| 정적 데이터 | `UserDataSet`의 `.userdataset + .csv` | 외부 파일 서버나 관계형 저장소를 런타임 원본으로 사용하지 않음 |
| UI | Home, Squad, Node, Result 4개 | `.ui`는 UIBuilder, UI Logic은 ClientOnly |

## 3. Run 소유권과 권위

- Player Entity의 `PlayerComponent.UserId`와 `ProfileCode`를 서버에서 얻습니다.
- Run의 소유권 key는 **`ownerProfileCode + runId`**입니다. `runId`만으로 접근을 허용하지 않습니다.
- Player Bridge의 Server RPC는 `senderUserId == PlayerComponent.UserId`인지 먼저 확인합니다.
- 서버는 `PlayerComponent.ProfileCode`에서 `ownerProfileCode`를 직접 도출해 현재 Run 소유자와 대조하고, 상태, `expectedVersion`, `clientActionId`를 검증합니다. Client payload에서는 `ownerProfileCode`를 받지 않습니다.
- Client는 피해, 승패, 보상량, 현재 node, Run version을 확정하지 않습니다.
- 다른 ProfileCode가 Run을 조회·행동·정산하려 하면 상태 변화 없이 거절합니다.

## 4. M1 포함 범위

| 영역 | 포함 기능 | 비고 |
|------|-----------|------|
| 계정 bootstrap | 최초 정상 load에서 고정 캐릭터 3명과 고정 소대 1개 생성 | 재접속이나 중복 요청으로 다시 생성하지 않음 |
| 캐릭터 | ID, 이름, 역할 표시, 6대 스탯, MaxHP/HP, 기본 공격값 | 레벨업·부상·성격 효과는 계산하지 않음 |
| 소대 | 3명 순서와 소대 ID 저장·조회 | 정확히 1개 |
| 노드 Run | Start에서 시작해 Monster를 거쳐 Exit로 이동 | 현재 node와 version을 서버가 저장 |
| 전투 | 몬스터 1종과 기본공격 중심 headless 전투 | 최대 tick 예산과 결정적 tie-break 포함 |
| Client replay | spawn/move/attack/damage/death/end cue를 조립형 avatar와 슬라임 animationclip로 재생 | swingO1/shoot1/swingO2, 역할별 skill effect, hit/dead, HP bar. 표현 실패가 정산을 바꾸지 않음 |
| 결과 | 승패, 핵심 원인 1~3개, 획득 재화 표시 | 전체 타임라인·개선 추천은 후순위 |
| 정산 | 승리 또는 정의된 완료 조건에서 재화 1종 지급 | 같은 `clientActionId`와 `runId`로 중복 지급하지 않음 |
| 저장 | PlayerCore, Characters, Squads, ActiveRun, Resources 최소 상태 | `UserId` 기반 UserDataStorage, `ProfileCode` 기반 도메인 소유권 |
| UI | Home, Squad, Node, Result | Maple font와 blue window kit 기반. 전신 편성, 얼굴 초상, Node 내부 replay stage, loading/ready/error/submitting 상태 보유 |

## 5. M1 정적 데이터와 저장 단위

### 5.1 UserDataSet 최소 행

| DataSet | M1 행 수 | 역할 |
|---------|--------:|------|
| `M1CharacterData` | 3 | 고정 캐릭터 스탯과 표시 key |
| `M1DungeonNodeData` | 3 | Start, Monster, Exit |
| `M1DungeonEdgeData` | 2 | Start→Monster, Monster→Exit |
| `M1MonsterData` | 1 | NPC 몬스터 HP·공격·속도·표시 resource key |
| `M1RewardData` | 1 | 완료 시 지급할 재화 ID와 양 |

모든 CSV cell은 string으로 읽은 뒤 서버에서 명시적으로 숫자·boolean·ID를 검증합니다. Run 시작 시 필요한 행은 snapshot에 복사하여 진행 중 데이터 변경의 영향을 받지 않게 합니다.

### 5.2 DataStorage 최소 key

| Key | M1 내용 |
|-----|---------|
| `PlayerCore` | schemaVersion, initialized, version |
| `Characters` | schemaVersion, 고정 캐릭터 3명 |
| `Squads` | schemaVersion, 고정 소대 1개와 멤버 순서 |
| `ActiveRun` | schemaVersion, ownerProfileCode, runId, state, version, nodeId, snapshot, rngState |
| `Resources` | schemaVersion, 재화 1종 잔액과 최근 적용 operation ID |

## 6. M1 mLua RPC

| RPC | canonical 인수 | 목적 |
|-----|----------------|------|
| `RequestLoad` | `string requestId` | load gate 통과 후 M1 5-key compact server cache snapshot 반환. DataStorage를 다시 읽거나 bootstrap을 수행하지 않음 |
| `RequestSetSquad` | `string firstCharacterId, string secondCharacterId, string thirdCharacterId, integer expectedVersion, string clientActionId` | 고정 캐릭터 3명의 소대 순서 저장 |
| `RequestStartRun` | `integer expectedVersion, string clientActionId` | 고정 소대와 M1 3노드 snapshot으로 Run 시작 |
| `RequestChooseNode` | `string runId, string targetNodeId, integer expectedVersion, string clientActionId` | 연결, 소유권, 상태, version 검증 후 이동·전투·종료 처리 |
| `RequestClaimResult` | `string runId, integer expectedVersion, string clientActionId` | 완료된 Run의 재화 1종을 한 번만 지급 |
| `ReceiveM1Result` | `string operation, boolean ok, string code, string messageKey, string payloadJson, integer currentVersion` | 대상 Client에 공통 operation 결과 반환 |

모든 mutation은 `clientActionId`를 포함하고, Run mutation은 `expectedVersion`을 추가로 포함합니다. UI Entity에는 Server RPC나 Sync를 두지 않고 Player Entity의 Bridge를 호출합니다.

## 7. M1 제외 또는 후순위

| 영역 | 후순위 사유 |
|------|-------------|
| 자동 탐험 | 수동 3노드 Run과 영구 저장이 검증된 뒤 같은 pure core를 재사용 |
| 스카우트 영입 | 장기 획득·작업 시스템으로 핵심 수직 슬라이스 밖 |
| 교관 | 은퇴·전승·배정 규칙 전체를 M1 이후 구현 |
| 치료·부상 | job deadline, 비용, claim까지 필요한 별도 흐름 |
| 승급·레벨업·성장방침 | 성장 루프는 Run·정산 기반이 안정된 뒤 구현 |
| 전체 장비·인벤토리·마법각인 | M1 전투는 고정 snapshot만 사용 |
| 전체 일반/고유/전승 스킬 | M1은 기본공격 중심 최소 전투만 사용 |
| 전체 몬스터·엘리트·보스·이벤트 | M1은 NPC 몬스터 1종만 사용 |
| 하급 숲 21노드/44 edge 전체 | M1은 3노드/2 edge만 사용 |
| 경쟁 소대 7팀 | M1에는 상대 소대 자체가 없음 |
| 실유저 상대·비동기 PvP·매칭 | 타 유저 snapshot pool과 운영 정책이 필요 |
| 나머지 13개 UI | M1은 Home/Squad/Node/Result 4개만 구현 |
| native `AttackComponent → HitComponent → HitEvent` 전투 | M1 권위 전투는 headless pure mLua. 실시간 월드 전투는 후속 마일스톤 |
| 캐릭터 직접 조작·발판·사다리·낙하 판정 | Client는 확정 event만 재생 |
| 보상 충전·연습 모드 | 재화 1종의 중복 없는 정산을 먼저 검증 |
| 연맹 시스템/연맹 대항전 | 소셜/대규모 콘텐츠라 핵심 루프 검증 후 구현 |
| 챔피언스 리그 | 공정 경쟁/대회 구조는 밸런스 로그 축적 후 필요 |
| 주간 변이 던전 | 기본 던전 반복성이 확인된 뒤 추가 |
| 히든보스 | 이벤트 노드/보스 공략 안정화 후 추가 |
| 개인 거점 꾸미기 | 핵심 성장 루프와 직접 관련이 낮음 |
| 외형 커스터마이징/스킨 | BM 및 감성 요소 |
| 고급 2D 전투 연출 | 기본 event 재생 검증 후 카메라·타격 연출 확장 |
| 결제/상점 실결제 | 경제 밸런스와 정책 검토 후 구현 |

## 8. M1 구현 체크리스트

> 상태: ⬜ 미구현 · 🟡 구현했으나 미검증 · ✅ 구현 및 검증 완료. 구현 세션은 각 항목을 실제 상태에 맞춰 즉시 갱신합니다.

- ✅ M1 UserDataSet 5종과 참조 ID 검증
- ✅ UserId 기반 load gate와 최초 고정 데이터 생성
- ✅ Home/Squad/Node/Result 4개 UI와 Player Bridge 연결
- ✅ `ownerProfileCode + runId` 소유 Run과 guarded state transition
- ✅ Start→Monster→Exit 이동과 `expectedVersion` 검증
- ✅ 몬스터 1종 20Hz headless 전투와 동일 seed 회귀 테스트
- ✅ compact combat event의 Client replay와 평타·스킬·피격·사망·HP 시각화
- ✅ 조립형 MSW avatar 3종의 Squad 전신·Home 얼굴 초상 표시
- ✅ 재화 1종 정산과 settlementId 기반 중복 claim no-op
- ✅ DataStorage 저장 후 재접속 복구
- ✅ Maker refresh/build/play/input/logs 검증
- ✅ 최종 clean restart/stop 검증 (runtime Error 0, `map01` edit mode 복귀)
- 🟡 제작자 화면 가독성·replay 속도·손맛 확인

## 9. M1 완료 기준

- 최초 입장한 Player에게 고정 캐릭터가 정확히 3명, 고정 소대가 정확히 1개 생성됩니다.
- 재접속하거나 초기화 RPC를 재시도해도 캐릭터·소대가 중복 생성되지 않습니다.
- Home에서 Run을 시작하고 Node 화면에서 Start→Monster→Exit 순서로만 진행할 수 있습니다.
- Monster 진입 시 서버가 20Hz headless 전투를 끝까지 계산하고 Client는 확정 event를 역할별 avatar 평타·스킬·피격·사망·HP 변화로 순서대로 재생합니다.
- 같은 snapshot, simRuleVersion, seed로 실행한 전투 결과와 핵심 event 순서가 같습니다.
- Client 재생의 일시정지·배속·건너뛰기가 서버의 승패·HP·보상에 영향을 주지 않습니다.
- Exit에서 Result 화면으로 이동하고 재화 1종을 정확히 한 번 받습니다.
- 같은 `clientActionId` 재요청은 재화를 중복 지급하지 않습니다.
- 낡은 `expectedVersion` 요청은 Run 상태를 바꾸지 않고 최신 version을 반환합니다.
- 다른 Player/ProfileCode가 Run에 행동하거나 정산할 수 없습니다.
- 종료 또는 재접속 후 `ActiveRun`과 `Resources`가 payload 내부 `schemaVersion`을 기준으로 마지막 확정 상태로 복구됩니다.
- Home/Squad/Node/Result가 loading, ready, error 상태를 구분합니다.
- `refresh → build logs → play → positive runtime logs → stop` 검증을 통과합니다.
- Maker 입력 기준 화면 전환과 replay 완료는 검증했으며, 화면 가독성·전투 재생 속도와 손맛의 주관적 평가는 사용자 확인 전까지 🟡 상태로 남깁니다.

M1은 위 체크리스트와 완료 기준이 모두 충족되어야 완료입니다. 제외 항목은 M1의 완료 조건으로 끌어오지 않습니다.
