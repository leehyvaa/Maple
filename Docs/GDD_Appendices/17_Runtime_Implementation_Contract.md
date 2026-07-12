# 부록 17. MSW 런타임 구현 계약

> **MSW 기술 구현 최우선 계약:** [18_Technical_Design_Document.md](18_Technical_Design_Document.md)
>
> 충돌 시 부록 18의 MSW/mLua 계약을 우선한다. 이 문서는 정식 다중 던전 Run ownership, headless combat, Client replay와 저장 경계를 구체화한다.

> 계약 버전: MSW_RUNTIME_DUNGEON_2
> 물리 presentation: map01, TileMapMode=0 MapleTile
> 전투 판정: ServerOnly headless 20 Hz
> 동시 수동 Run: ProfileCode당 ActiveRun 하나. 사용자 선택 `dungeonId`와 3인 snapshot을 Run에 고정한다.
> 자동 Run: `PendingJobs.AUTO`에 `dungeonId`, 등급, 테마, 완료 UTC, 지침, 출전 snapshot을 저장하고 완료 버튼 시 전체 시뮬레이션한다.
> 제품 진입: `OPEN_DUNGEON_EXPEDITION → RequestSetSquad → RequestStartRun(dungeonId)` 또는 `RequestStartAutoExploration(dungeonId, directive)`
> 3노드 `RequestChooseNode` 경로는 구버전 저장 호환과 회귀 fixture에만 남기며 신규 UI에서 호출하지 않는다.

---

## 1. 구현 우선순위

| 순위 | 권위 | 역할 |
|---:|---|---|
| 1 | 부록 18 TDD | 전체 MSW 기술 계약 |
| 2 | UserDataSet 파일 쌍 | 정적 규칙·밸런스·노드 정의 |
| 3 | UserDataStorage(ProfileCode)의 ActiveRun | 사용자별 내구 Run 상태 |
| 4 | ServerOnly mLua cache·simulation | 현재 세션 권위 상태와 판정 |
| 5 | Player Bridge mLua RPC | 검증된 명령과 Client 표시 전달 |

- 다른 기획 문서는 규칙 의도와 post-M1 참고자료다.
- 런타임은 Markdown을 파싱하지 않는다.
- 정적 데이터는 .userdataset + .csv 행으로 읽고 모든 셀을 명시적으로 변환한다.
- 사용자별 진행은 Global storage나 공유 map entity에 두지 않는다.

## 2. 실행 topology

### 2.1 map01과 Static Room

- map01은 TileMapMode=0 MapleTile, RigidbodyComponent + FootholdComponent 계열의 공유 presentation 공간이다.
- map01은 IsInstanceMap=false인 Static Map이다.
- 공유 map-root Component가 사용자별 runId, runVersion, RNG, NPC HP, 보상, 정산 상태를 소유해서는 안 된다.
- map-root는 배경, spawn anchor, 공용 연출, map-scoped cleanup만 담당할 수 있다.
- 같은 Static Room의 두 사용자가 동시에 플레이해도 서로의 ActiveRun cache를 보거나 덮어쓰지 않는다.

### 2.2 Player와 Run ownership

M1 Run 소유권은 다음 두 값의 조합이다.

~~~text
ownerProfileCode = PlayerComponent.ProfileCode
runId = 서버가 만든 GUID
~~~

- Client는 ProfileCode를 명령 인수로 보내거나 바꾸지 않는다.
- GameRequestBridgeComponent는 senderUserId가 PlayerComponent.UserId와 같은지 확인한다.
- ActiveRun.ownerProfileCode와 현재 Player의 ProfileCode가 같은지 확인한다.
- 서버 cache key는 내부적으로 profileCode + runId 조합을 사용할 수 있으나 내구 저장 key는 ActiveRun 하나다.
- M1은 ProfileCode당 진행 중 Run 하나만 허용한다.
- post-M1에서 다중 동시 Run이 승인될 때에만 per-run key와 index migration을 별도 설계한다.

### 2.3 Instance Room

- M1에서는 Instance Room을 사용하지 않는다.
- post-M1에서 격리 전투나 협동 연출이 필요할 때 presentation 용도로만 허용한다.
- room key는 runId에서 파생할 수 있다.
- Room, RoomSharedMemory, WorldInstanceSharedMemory는 내구 Run 원본이 아니다.
- Room이 사라져도 ActiveRun을 UserDataStorage에서 복구할 수 있어야 한다.

## 3. NPC-only 계약

- M1 소대원 세 명은 서버 simulation record로 관리하는 NPC다.
- 몬스터와 추가 AI 소대도 NPC다.
- Player avatar는 명령 주체와 관찰자이며 전투 unit이 아니다.
- 다른 User Entity를 아군, 적, 소유자, target으로 사용하지 않는다.
- M1에는 다른 사용자 조우, PvP, 협동 전투, shared loot이 없다.
- formationSlot과 entityId는 NPC snapshot 내부의 결정적 ID다.

## 4. ActiveRun 내구 상태

UserDataStorage(ProfileCode)의 stable key ActiveRun payload는 최소 다음 값을 가진다.

~~~text
schemaVersion
simRuleVersion
runId
ownerProfileCode
runVersion
status
mapId
currentNodeId
squadSnapshot
runSnapshot
combatSummary
settlement
recentClientActionIds
updatedAtUtcMs
~~~

- 첫 로그인은 NotFound를 정상 신규 상태로 처리한다.
- 로그인 때 PlayerDBManager가 다른 사용자 데이터와 함께 한 번 BatchGet한다.
- load가 모두 성공한 뒤 IsLoadSuccess gate를 연다.
- setter는 dirty flag와 SaveGeneration을 올린다.
- 평시 300초 flush는 BatchSetAsync를 사용한다.
- UserLeaveEvent의 마지막 저장은 BatchSetAndWait를 사용한다.
- successKeys와 per-save generation이 모두 일치할 때만 dirty를 해제한다.
- DataStorage errorCode와 PartialFailure를 무시하지 않는다.
- ActiveRun payload는 작은 단위로 유지하며 정적 UserDataSet 전체를 복사하지 않는다.
- DataStorage는 전투 step, OnUpdate, 짧은 timer에서 호출하지 않는다.

## 5. Player Bridge 명령 계약

대표 명령:

~~~text
RequestChooseNode(
  runId,
  targetNodeId,
  expectedVersion,
  clientActionId
)
~~~

이 method는 Player Entity의 GameRequestBridgeComponent에 두고 ExecSpace Server를 사용한다.

서버 검증 순서:

1. senderUserId가 대상 Player의 UserId와 같은지 확인한다.
2. Player data load gate를 확인한다.
3. ActiveRun.runId와 요청 runId를 확인한다.
4. ownerProfileCode와 Player ProfileCode를 확인한다.
5. recentClientActionIds에서 중복을 확인한다.
6. expectedVersion과 runVersion을 확인한다.
7. 현재 state에서 targetNodeId 이동이 가능한지 검증한다.
8. ServerOnly 상태를 진행한다.
9. runVersion과 SaveGeneration을 증가시킨다.
10. 소유 사용자에게 Client result를 보낸다.

중복 clientActionId는 상태를 재적용하지 않고 기존 result 의미를 반환한다. stale version은 현재 snapshot을 다시 보내며 Client가 선택을 다시 만든다.

공통 Client result:

~~~text
ReceiveM1Result(
  operation,
  ok,
  code,
  messageKey,
  payloadJson,
  currentVersion
)
~~~

서버는 messageKey를 보내고 ClientOnly LocalizationService가 번역한다.

## 6. M1 던전 진행

M1 고정 경로:

~~~text
N01 START
  → MOVE N02
  → N02 MONSTER headless combat
      ├─ DEFEAT → Result
      └─ VICTORY → MOVE N03
                    → N03 EXIT → Claim → Result
~~~

유효한 명령 하나를 받으면 서버는 다음 중 처음 발생하는 지점까지 진행한다.

1. 사용자에게 다음 행동권이 돌아온다.
2. Client replay 또는 명시적 선택을 보여 줘야 한다.
3. 성공·실패·취소로 Run이 종료된다.
4. 전략 처리 상한 500 tick에 도달한다.

- 입력이 없으면 수동 Run은 진행하지 않는다.
- Client animation 진행도는 권위 상태가 아니다.
- 재접속하면 ActiveRun의 마지막 확정 runVersion과 pending state를 반환한다.

## 7. Headless combat

### 7.1 고정 전장

| 항목 | 값 |
|---|---:|
| logical battlefield | 18.0 unit |
| fixed rate | 20 Hz |
| fixed step | 0.05 sec |
| normal timeout | 90 sec |
| NPC squad size | 3 |

초기 x:

| slot | ally | enemy |
|---:|---:|---:|
| 1 | 3.2 | 14.8 |
| 2 | 2.0 | 16.0 |
| 3 | 0.8 | 17.2 |

- 전투는 ServerOnly table·Struct 상태를 제한 loop로 계산한다.
- native MapleTile physics, Foothold, ladder, y 좌표, Client frame rate는 판정에 관여하지 않는다.
- airborne은 논리 tag이며 실제 점프가 아니다.
- 좌표는 0.0~18.0으로 제한한다.
- 같은 편 NPC끼리는 통과할 수 있다.

### 7.2 결정성

- 같은 RunSnapshot, command sequence, simRuleVersion, seed는 같은 결과를 내야 한다.
- 전투 전용 custom PRNG state를 사용하고 math.randomseed 전역 상태를 공유하지 않는다.
- 비교와 tie-break는 안정적인 integer/fixed-point 값과 entityId 순서를 사용한다.
- 결정성 보장은 같은 simRuleVersion의 pure simulation 범위에 한정한다.
- native physics와 VFX frame을 replay checksum에 넣지 않는다.

### 7.3 한 step 처리 순서

1. 이전 step의 예약 사망·이탈을 확정한다.
2. 상태 지속시간과 cooldown을 감소시킨다.
3. 행동 가능한 NPC가 target과 action을 결정한다.
4. 논리 x 이동을 적용한다.
5. 완료된 공격·skill을 effect queue에 넣는다.
6. logical projectile을 이동하고 도달 효과를 queue에 넣는다.
7. shield, damage, heal, status를 안정 순서로 계산한다.
8. 같은 step 효과를 합산하고 HP를 clamp한다.
9. 사망을 확정하고 미발사 action을 취소한다.
10. 승패·timeout을 검사하고 replay cue를 기록한다.

같은 step 시작 때 생존한 target은 그 step의 damage와 유효 heal을 함께 정산한다. effect 순서는 resolveTick, sourceEntityId, actionSequence, effectIndex 오름차순이다.

### 7.4 target과 timeout

- 기본 target은 생존한 FRONTMOST_ENEMY다.
- 동점은 거리, formationSlot, entityId 순으로 푼다.
- skill의 selector가 있으면 SELF, NEAREST, BACKMOST, LOWEST_HP_RATE, ALL, RADIUS 같은 명시 enum만 사용한다.
- resolve 때 target이 무효면 retargetOnResolve가 true인 경우에만 한 번 재탐색한다.
- 아군 전멸, 적 전멸, 90초 도달 중 먼저 발생한 조건으로 끝낸다.
- 같은 step 양측 전멸은 M1 PvE 사용자 패배다.

## 8. Client replay

- 서버가 combat을 끝까지 확정한 뒤 summary와 순서가 고정된 compact replayCues를 보낸다.
- ReplayDirectorLogic은 ClientOnly다.
- pause, speed, skip은 cue 재생 시간만 바꾼다.
- Client가 damage, target, RNG, reward를 다시 계산하지 않는다.
- replay가 유실되거나 version이 맞지 않으면 authoritative summary와 ActiveRun snapshot을 다시 요청한다.
- map01 sprite, animation, SFX, hit effect는 presentation이며 결과 권위가 아니다.

## 9. 보안·성능

- PlayerEntityAuthorityCheck를 true로 설정한다.
- 모든 mutation은 sender, ownership, version, idempotency, legality를 검사한다.
- seed, ProfileCode, 전체 save payload를 Client나 log에 노출하지 않는다.
- 한 command의 simulation step 상한과 replay cue 크기 상한을 둔다.
- DataSet은 시작 전에 캐시하고 combat loop에서 다시 조회하지 않는다.
- Static map-root와 UI entity는 사용자별 authoritative state를 갖지 않는다.

## 10. M1 승인 기준

- ProfileCode당 ActiveRun 하나만 생성된다.
- ActiveRun 내부 runId가 서버 생성 값이며 Client가 바꿀 수 없다.
- N01 → N02 combat → N03가 ServerOnly로 진행된다.
- headless step이 20 Hz, 0.05초 순서를 따른다.
- 같은 snapshot과 seed의 결과·summary가 같다.
- Client replay pause·speed·skip이 결과를 바꾸지 않는다.
- 중복 clientActionId가 상태를 두 번 진행시키지 않는다.
- stale expectedVersion이 snapshot 복구로 이어진다.
- 재접속 뒤 ActiveRun이 복구된다.
- 같은 Static Map의 두 사용자가 서로 다른 ActiveRun을 유지한다.
- map-root, UI entity, Room memory에 사용자별 Run 권위 상태가 없다.
- DataStorage 호출이 combat loop와 OnUpdate에 없다.

문서 변경만으로 runtime PASS를 주장하지 않는다. 구현 시 refresh, build log, play, positive runtime log, stop 순으로 검증한다.
